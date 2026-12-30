import zipfile
import io
import os
import asyncio
from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schema import BatchJob, BatchFile, Company
from app.models.pydantic_models import BatchStatusOut
from app.pipeline.batch_processor import run_batch_pipeline

router = APIRouter(prefix="/batches", tags=["Batch Processing"])


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED)
async def bulk_upload_reports(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    company_id: str = None,
    db: Session = Depends(get_db)
):
    """
    Accepts 100 to 500 PDFs or a single .ZIP archive.
    Returns immediately with batch_id for non-blocking UI tracking.
    """
    # 1. Resolve default company if not specified
    if not company_id:
        comp = db.query(Company).first()
        company_id = comp.id if comp else "c0000000-0000-0000-0000-000000000001"

    # 2. Extract valid PDF files
    valid_files = []  # list of (filename, bytes)
    for upload in files:
        data = await upload.read()
        fname = upload.filename.lower()
        if fname.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for zname in z.namelist():
                    if zname.lower().endswith(".pdf") and not zname.startswith("__MACOSX"):
                        valid_files.append((os.path.basename(zname), z.read(zname)))
        elif fname.endswith(".pdf"):
            valid_files.append((upload.filename, data))

    if not valid_files:
        raise HTTPException(status_code=400, detail="No valid PDF files detected.")

    # 3. Create Batch Record
    batch = BatchJob(company_id=company_id, total_files=len(valid_files))
    db.add(batch)
    db.commit()
    db.refresh(batch)

    # 4. Register BatchFiles
    files_data = []
    for fname, pdf_bytes in valid_files:
        # Optional: Uncomment to archive uploaded PDFs to AWS S3 (requires boto3 & S3_BUCKET_NAME)
        # import boto3
        # if settings.S3_BUCKET_NAME:
        #     boto3.client("s3").put_object(
        #         Bucket=settings.S3_BUCKET_NAME,
        #         Key=f"reports/{batch.id}/{fname}",
        #         Body=pdf_bytes,
        #         ServerSideEncryption="AES256",
        #     )
        bf = BatchFile(batch_id=batch.id, filename=fname, status="PENDING")
        db.add(bf)
        db.commit()
        db.refresh(bf)
        files_data.append((bf.id, fname, pdf_bytes))

    # 5. Dispatch background task pool
    background_tasks.add_task(
        run_batch_pipeline,
        batch_id=batch.id,
        company_id=company_id,
        files_data=files_data
    )

    return {
        "batch_id": batch.id,
        "total_files": len(valid_files),
        "status": "PROCESSING",
        "message": f"Successfully queued {len(valid_files)} reports for processing."
    }


@router.get("/{batch_id}/status", response_model=BatchStatusOut)
def get_batch_status(batch_id: str, db: Session = Depends(get_db)):
    batch = db.query(BatchJob).filter(BatchJob.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    failures = db.query(BatchFile).filter(
        BatchFile.batch_id == batch_id,
        BatchFile.status == "FAILED"
    ).all()

    total = batch.total_files or 1
    done = batch.processed_count + batch.failed_count
    pct = round(done * 100.0 / total, 1)

    return BatchStatusOut(
        batch_id=batch.id,
        status=batch.status,
        total=batch.total_files,
        processed=batch.processed_count,
        failed=batch.failed_count,
        progress_percent=min(100.0, pct),
        failures=[{"filename": f.filename, "error": f.error_message or "Unknown error"} for f in failures]
    )
