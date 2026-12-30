from datetime import datetime
from sqlalchemy.orm import Session
from app.models.schema import Employee, HealthReport, TestResult
from app.models.pydantic_models import ReportExtracted
from app.pipeline.classifier import classify_biomarker, normalize_marker_name


def ingest_report_data(
    db: Session,
    company_id: str,
    extracted: ReportExtracted,
    filename: str
) -> dict:
    """
    Atomically ingests the extracted report into PostgreSQL/SQLite:
    1. Upserts Employee (by employee_code)
    2. Inserts HealthReport record
    3. Classifies and inserts each TestResult
    Zero JSON files written.
    """
    # 1. Parse report date
    try:
        rep_date = datetime.strptime(extracted.report_date, "%Y-%m-%d").date()
    except Exception:
        rep_date = datetime.utcnow().date()

    # 2. Upsert Employee
    emp = db.query(Employee).filter(Employee.employee_code == extracted.employee_code).first()
    if not emp:
        emp = Employee(
            company_id=company_id,
            employee_code=extracted.employee_code,
            full_name=extracted.patient_name,
            gender=extracted.gender or "M",
            age=extracted.age or 35,
            department=extracted.department or "General"
        )
        db.add(emp)
        db.flush()
    else:
        # Update existing profile if newly available
        if extracted.patient_name and extracted.patient_name.strip():
            emp.full_name = extracted.patient_name.strip()
        if extracted.age: emp.age = extracted.age
        if extracted.department: emp.department = extracted.department
        db.flush()

    # 3. Create HealthReport
    method = getattr(extracted, "extraction_method", "LOCAL_OCR") or "LOCAL_OCR"
    report = HealthReport(
        employee_id=emp.id,
        patient_name=extracted.patient_name,
        report_date=rep_date,
        lab_name=extracted.lab_name or "Diagnostic Lab",
        filename=filename,
        extraction_method=method
    )
    db.add(report)
    db.flush()

    # 4. Classify & Insert Test Results
    for item in extracted.tests:
        # Normalize category & key
        canon_key, cat_key, cat_name = normalize_marker_name(item.marker_name)
        if item.canonical_key and item.canonical_key != "string":
            canon_key = item.canonical_key
        if item.category_key and item.category_key != "string":
            cat_key = item.category_key
        if item.category_name and item.category_name != "string":
            cat_name = item.category_name

        # 100% automated deterministic classification
        status = classify_biomarker(canon_key, item.value, emp.gender)

        result_row = TestResult(
            health_report_id=report.id,
            employee_id=emp.id,
            test_date=rep_date,
            category_key=cat_key,
            category_name=cat_name,
            marker_name=item.marker_name,
            canonical_key=canon_key,
            value=item.value,
            unit=item.unit or "",
            reference_range=item.reference_range or "",
            status=status
        )
        db.add(result_row)

    db.commit()
    db.refresh(report)

    return {
        "status": "SUCCESS",
        "employee_id": emp.id,
        "employee_code": emp.employee_code,
        "report_id": report.id,
        "tests_count": len(extracted.tests)
    }
