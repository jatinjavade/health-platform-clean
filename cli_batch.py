import os
import sys
import argparse
import asyncio
from app.core.database import init_db, SessionLocal
from app.models.schema import Company, BatchJob, BatchFile
from app.pipeline.batch_processor import run_batch_pipeline


def find_all_pdfs(target_folder: str) -> list[str]:
    pdf_paths = []
    for root, _, files in os.walk(target_folder):
        for f in files:
            if f.lower().endswith(".pdf") and not f.startswith("."):
                pdf_paths.append(os.path.join(root, f))
    return pdf_paths


async def main_async(folder: str, max_files: int = 500):
    print("=" * 70)
    print("  AUTOMATED HEALTH REPORT BATCH INGESTION (Free Vision AI Tier)")
    print("=" * 70)

    # Initialize DB
    init_db()
    db = SessionLocal()
    
    comp = db.query(Company).first()
    company_id = comp.id if comp else "c0000000-0000-0000-0000-000000000001"

    pdf_files = find_all_pdfs(folder)[:max_files]
    if not pdf_files:
        print(f"No PDF files found in folder: {folder}")
        return

    print(f"Found {len(pdf_files)} PDF reports to process in: {folder}")
    
    # 1. Create BatchJob
    batch = BatchJob(company_id=company_id, total_files=len(pdf_files))
    db.add(batch)
    db.commit()
    db.refresh(batch)

    # 2. Register files
    files_data = []
    for path in pdf_files:
        fname = os.path.basename(path)
        with open(path, "rb") as f:
            content = f.read()

        bf = BatchFile(batch_id=batch.id, filename=fname, status="PENDING")
        db.add(bf)
        db.commit()
        db.refresh(bf)
        files_data.append((bf.id, fname, content))

    batch_id = str(batch.id)
    db.close()

    print(f"Batch registered (ID: {batch_id}). Starting parallel worker extraction...\n")

    # 3. Run Pipeline
    start_time = asyncio.get_event_loop().time()
    await run_batch_pipeline(batch_id=batch_id, company_id=company_id, files_data=files_data)
    elapsed = asyncio.get_event_loop().time() - start_time

    # 4. Report summary
    db = SessionLocal()
    final_job = db.query(BatchJob).filter(BatchJob.id == batch_id).first()
    print("\n" + "=" * 70)
    print(f"  BATCH PROCESSING COMPLETE in {elapsed:.1f}s")
    print(f"  Total Reports: {final_job.total_files}")
    print(f"  Successful:    {final_job.processed_count}")
    print(f"  Failed:        {final_job.failed_count}")
    print("=" * 70)
    print("\nStart the web dashboard to view live analytics:")
    print("  python run.py")
    print("  Open: http://127.0.0.1:8080\n")
    db.close()


def main():
    parser = argparse.ArgumentParser(description="Bulk Health Report Ingestion CLI")
    parser.add_argument("--folder", type=str, default="./samples",
                        help="Path to folder containing PDF reports (default: ./samples)")
    parser.add_argument("--max", type=int, default=500, help="Maximum number of files to process")
    args = parser.parse_args()

    asyncio.run(main_async(args.folder, args.max))


if __name__ == "__main__":
    main()
