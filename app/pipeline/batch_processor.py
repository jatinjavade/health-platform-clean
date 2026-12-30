import os
import asyncio
import logging
from datetime import datetime
from typing import List, Tuple

from app.core.database import SessionLocal
from app.models.schema import BatchJob, BatchFile
from app.pipeline.renderer import render_pdf_to_images
from app.pipeline.vision_extractor import extract_with_gemini_vision, _pace_api_call
from app.pipeline.ingest import ingest_report_data
from app.core.config import settings

logger = logging.getLogger("batch_processor")


async def process_single_pdf(
    semaphore: asyncio.Semaphore,
    batch_id: str,
    batch_file_id: str,
    company_id: str,
    filename: str,
    pdf_bytes: bytes
):
    """
    Processes one PDF file within the concurrent worker pool:
    - Renders PDF to in-memory PNG images (PyMuPDF)
    - Applies rate pacing (Gemini Free Tier 15 RPM)
    - Calls Multimodal Vision AI
    - Direct SQL atomic ingestion
    - Updates BatchFile and BatchJob status
    """
    async with semaphore:
        db = SessionLocal()
        try:
            # 1. Update file status to PROCESSING
            bf = db.query(BatchFile).filter(BatchFile.id == batch_file_id).first()
            if bf:
                bf.status = "PROCESSING"
                db.commit()

            # 2. Render PDF to images in memory
            page_images = render_pdf_to_images(pdf_bytes, dpi=200)
            if not page_images:
                raise ValueError("No extractable pages found in PDF")

            # 3. Rate pacing for Free Tier
            await _pace_api_call()

            # 4. Multimodal Vision / Digital Extraction
            extracted = await asyncio.to_thread(extract_with_gemini_vision, page_images, pdf_bytes)

            # 5. Direct relational SQL ingestion
            ingest_res = await asyncio.to_thread(
                ingest_report_data, db, company_id, extracted, filename
            )

            # 6. Mark Success
            bf = db.query(BatchFile).filter(BatchFile.id == batch_file_id).first()
            if bf:
                bf.status = "COMPLETED"
                bf.health_report_id = ingest_res["report_id"]
                bf.processed_at = datetime.utcnow()

            job = db.query(BatchJob).filter(BatchJob.id == batch_id).first()
            if job:
                job.processed_count += 1
                if job.processed_count + job.failed_count >= job.total_files:
                    job.status = "COMPLETED"
                    job.completed_at = datetime.utcnow()

            db.commit()
            logger.info(f"Successfully processed {filename} ({len(extracted.tests)} tests)")

        except Exception as e:
            logger.error(f"Error processing {filename}: {e}", exc_info=True)
            db.rollback()
            try:
                bf = db.query(BatchFile).filter(BatchFile.id == batch_file_id).first()
                if bf:
                    bf.status = "FAILED"
                    bf.error_message = str(e)
                    bf.processed_at = datetime.utcnow()

                job = db.query(BatchJob).filter(BatchJob.id == batch_id).first()
                if job:
                    job.failed_count += 1
                    if job.processed_count + job.failed_count >= job.total_files:
                        job.status = "COMPLETED"
                        job.completed_at = datetime.utcnow()

                db.commit()
            except Exception:
                pass
        finally:
            db.close()


async def run_batch_pipeline(
    batch_id: str,
    company_id: str,
    files_data: List[Tuple[str, str, bytes]] # (batch_file_id, filename, pdf_bytes)
):
    """
    Runs up to 500 reports in an asynchronous worker pool with concurrency control.
    """
    semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_WORKERS)
    tasks = [
        process_single_pdf(
            semaphore=semaphore,
            batch_id=batch_id,
            batch_file_id=bf_id,
            company_id=company_id,
            filename=fname,
            pdf_bytes=content
        )
        for bf_id, fname, content in files_data
    ]
    await asyncio.gather(*tasks, return_exceptions=True)
