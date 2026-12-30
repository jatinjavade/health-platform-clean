from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, text, case

from app.core.database import get_db
from app.models.schema import Employee, TestResult, CategoryConfig, HealthReport
from app.models.pydantic_models import (
    OrgScoreOut, CategoryScoreItem, EmployeeListItem, EmployeeDetailOut, ParameterTile
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard Analytics"])


def get_category_employee_statuses(db: Session, category_key: str) -> dict:
    """
    Computes each employee's aggregated worst status in a given category.
    abnormal > borderline > normal.
    Returns: dict of employee_id -> status
    """
    rows = db.query(TestResult.employee_id, TestResult.status).filter(
        TestResult.category_key == category_key
    ).all()
    emp_statuses = {}
    for emp_id, st in rows:
        curr = emp_statuses.get(emp_id, "normal")
        if st == "abnormal" or curr == "abnormal":
            emp_statuses[emp_id] = "abnormal"
        elif st == "borderline" or curr == "borderline":
            emp_statuses[emp_id] = "borderline"
        else:
            emp_statuses[emp_id] = "normal"
    return emp_statuses


@router.get("/org-score", response_model=OrgScoreOut)
def get_organisation_health_score(db: Session = Depends(get_db)):
    """
    Computes composite health score (0-100) and weighted category contributions
    using Section 08 formula based on unique employee risk status:
    Component Score = 100 - (Abnormal% * 1.5 + Borderline% * 0.5)
    Org Score = Sum(Weight * Component Score) / 100
    """
    total_employees = db.query(func.count(Employee.id)).scalar() or 0
    configs = db.query(CategoryConfig).all()

    category_items = []
    weighted_score_sum = 0.0
    total_weight = 0.0

    for cfg in configs:
        emp_statuses = get_category_employee_statuses(db, cfg.category_key)
        total_assessed = len(emp_statuses)
        norm_count = sum(1 for s in emp_statuses.values() if s == "normal")
        bord_count = sum(1 for s in emp_statuses.values() if s == "borderline")
        abn_count = sum(1 for s in emp_statuses.values() if s == "abnormal")

        if total_assessed > 0:
            norm_pct = round(norm_count * 100.0 / total_assessed, 1)
            bord_pct = round(bord_count * 100.0 / total_assessed, 1)
            abn_pct = round(abn_count * 100.0 / total_assessed, 1)
            penalty = (abn_pct * 1.5) + (bord_pct * 0.5)
            comp_score = max(0.0, min(100.0, round(100.0 - penalty, 1)))
        else:
            norm_pct, bord_pct, abn_pct = 70.0, 15.0, 15.0
            comp_score = 75.0

        weighted_score_sum += (comp_score * cfg.weight)
        total_weight += cfg.weight

        category_items.append(
            CategoryScoreItem(
                key=cfg.category_key,
                name=cfg.name,
                icon=cfg.icon,
                weight=cfg.weight,
                marker=cfg.marker,
                unit=cfg.unit,
                score=comp_score,
                normal_pct=norm_pct,
                borderline_pct=bord_pct,
                abnormal_pct=abn_pct,
                normal_count=norm_count,
                borderline_count=bord_count,
                abnormal_count=abn_count
            )
        )

    overall = round(weighted_score_sum / total_weight, 1) if total_weight > 0 else 75.0
    
    # Band determination
    if overall >= 85.0:
        band, color = "Excellent", "green"
    elif overall >= 70.0:
        band, color = "Moderate Risk — Targeted Intervention Needed", "amber"
    else:
        band, color = "High Risk — Urgent Action Needed", "red"

    return OrgScoreOut(
        overall_score=overall,
        risk_band=band,
        risk_color=color,
        total_employees=total_employees,
        categories=category_items
    )


@router.get("/categories/{category_key}")
def get_category_breakdown(category_key: str, db: Session = Depends(get_db)):
    """Returns Normal / Borderline / Abnormal counts and percentages of unique employees."""
    cfg = db.query(CategoryConfig).filter(CategoryConfig.category_key == category_key).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="Category not found")

    emp_statuses = get_category_employee_statuses(db, category_key)
    total_assessed = len(emp_statuses)
    norm_count = sum(1 for s in emp_statuses.values() if s == "normal")
    bord_count = sum(1 for s in emp_statuses.values() if s == "borderline")
    abn_count = sum(1 for s in emp_statuses.values() if s == "abnormal")

    norm_pct = round(norm_count * 100.0 / total_assessed, 1) if total_assessed > 0 else 0.0
    bord_pct = round(bord_count * 100.0 / total_assessed, 1) if total_assessed > 0 else 0.0
    abn_pct = round(abn_count * 100.0 / total_assessed, 1) if total_assessed > 0 else 0.0

    return {
        "key": cfg.category_key,
        "name": cfg.name,
        "icon": cfg.icon,
        "marker": cfg.marker,
        "unit": cfg.unit,
        "total_assessed": total_assessed,
        "counts": {"normal": norm_count, "borderline": bord_count, "abnormal": abn_count},
        "percentages": {"normal": norm_pct, "borderline": bord_pct, "abnormal": abn_pct}
    }


@router.get("/employees", response_model=List[EmployeeListItem])
def list_employees(
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Search and filter unique employees by category, status, and search query."""
    emp_query = db.query(Employee)
    if search:
        s = f"%{search.strip()}%"
        emp_query = emp_query.filter(
            (Employee.full_name.ilike(s)) | 
            (Employee.employee_code.ilike(s)) | 
            (Employee.department.ilike(s))
        )

    all_emps = emp_query.all()
    items = []

    cat_statuses = get_category_employee_statuses(db, category) if category else None

    for emp in all_emps:
        if category:
            if emp.id not in cat_statuses:
                continue
            emp_status = cat_statuses[emp.id]
            if status and emp_status != status:
                continue

            tests = db.query(TestResult).filter(
                TestResult.employee_id == emp.id,
                TestResult.category_key == category
            ).all()
            primary_test = next((t for t in tests if t.status == emp_status), tests[0] if tests else None)
        else:
            tests = db.query(TestResult).filter(TestResult.employee_id == emp.id).all()
            if not tests and status:
                continue
            statuses = [t.status for t in tests]
            if "abnormal" in statuses:
                emp_status = "abnormal"
            elif "borderline" in statuses:
                emp_status = "borderline"
            else:
                emp_status = "normal" if statuses else "normal"

            if status and emp_status != status:
                continue

            primary_test = next((t for t in tests if t.status == emp_status), tests[0] if tests else None)

        items.append(
            EmployeeListItem(
                id=emp.id,
                employee_code=emp.employee_code,
                name=emp.full_name,
                department=emp.department or "General",
                age=emp.age or 35,
                gender=emp.gender or "M",
                marker_value=primary_test.value if primary_test else 0.0,
                marker_unit=primary_test.unit if primary_test else "",
                status=emp_status
            )
        )
        if len(items) >= limit:
            break

    return items



@router.get("/employees/{employee_code}", response_model=EmployeeDetailOut)
def get_employee_detail(employee_code: str, db: Session = Depends(get_db)):
    """Returns individual employee profile, parameter tiles, and suggested follow-ups."""
    emp = db.query(Employee).filter(Employee.employee_code == employee_code).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    results = db.query(TestResult).filter(TestResult.employee_id == emp.id).all()
    configs = {c.category_key: c for c in db.query(CategoryConfig).all()}

    tiles = []
    abnormal_count = 0
    borderline_count = 0
    recs = []

    for tr in results:
        cfg = configs.get(tr.category_key)
        icon = cfg.icon if cfg else "🩺"
        if tr.status == "abnormal":
            abnormal_count += 1
            recs.append({
                "severity": "red",
                "text": f"<b>{icon} {tr.category_name} — abnormal ({tr.value} {tr.unit}).</b> Recommend clinical consultation and confirmatory retest within 4–6 weeks."
            })
        elif tr.status == "borderline":
            borderline_count += 1
            recs.append({
                "severity": "amber",
                "text": f"<b>{icon} {tr.category_name} — borderline ({tr.value} {tr.unit}).</b> Recommend lifestyle counselling and re-check at next annual cycle."
            })

        tiles.append(
            ParameterTile(
                category_key=tr.category_key,
                category_name=tr.category_name,
                marker_name=tr.marker_name,
                icon=icon,
                value=tr.value,
                unit=tr.unit or "",
                reference_range=tr.reference_range or "",
                status=tr.status
            )
        )

    if not recs:
        recs.append({
            "severity": "green",
            "text": "<b>All parameters within normal range.</b> No follow-up action required — maintain routine annual screening."
        })

    return EmployeeDetailOut(
        employee_code=emp.employee_code,
        name=emp.full_name,
        department=emp.department or "General",
        age=emp.age or 35,
        gender=emp.gender or "M",
        abnormal_count=abnormal_count,
        borderline_count=borderline_count,
        parameters=tiles,
        recommendations=recs
    )


@router.get("/cohorts/age")
def get_age_cohort_matrix(db: Session = Depends(get_db)):
    """Computes abnormal % across age cohorts: 26-30, 31-35, 36-45, 45+."""
    categories = db.query(CategoryConfig).all()
    results = []

    for c in categories:
        q = db.query(
            func.sum(case((Employee.age.between(26, 30) & (TestResult.status == "abnormal"), 1), else_=0)),
            func.sum(case((Employee.age.between(26, 30), 1), else_=0)),
            func.sum(case((Employee.age.between(31, 35) & (TestResult.status == "abnormal"), 1), else_=0)),
            func.sum(case((Employee.age.between(31, 35), 1), else_=0)),
            func.sum(case((Employee.age.between(36, 45) & (TestResult.status == "abnormal"), 1), else_=0)),
            func.sum(case((Employee.age.between(36, 45), 1), else_=0)),
            func.sum(case(((Employee.age >= 46) & (TestResult.status == "abnormal"), 1), else_=0)),
            func.sum(case((Employee.age >= 46, 1), else_=0)),
        ).select_from(TestResult).join(Employee, TestResult.employee_id == Employee.id).filter(TestResult.category_key == c.category_key).first()

        def calc_pct(num, den):
            return round(float(num) * 100.0 / float(den), 1) if den and den > 0 else 0.0

        results.append({
            "category": c.name,
            "icon": c.icon,
            "age_26_30": calc_pct(q[0], q[1]),
            "age_31_35": calc_pct(q[2], q[3]),
            "age_36_45": calc_pct(q[4], q[5]),
            "age_45_plus": calc_pct(q[6], q[7]),
        })

    return results


@router.get("/cohorts/gender")
def get_gender_cohort_matrix(db: Session = Depends(get_db)):
    """Computes gender-wise abnormal and borderline distribution."""
    categories = db.query(CategoryConfig).all()
    male_data, female_data = [], []

    for c in categories:
        for g, arr in [("M", male_data), ("F", female_data)]:
            q = db.query(
                func.count(TestResult.id),
                func.sum(case((TestResult.status == "abnormal", 1), else_=0)),
                func.sum(case((TestResult.status == "borderline", 1), else_=0)),
            ).join(Employee, TestResult.employee_id == Employee.id).filter(
                TestResult.category_key == c.category_key,
                Employee.gender == g
            ).first()

            total = float(q[0] or 0)
            abn_pct = round(float(q[1] or 0) * 100.0 / total, 1) if total > 0 else 0.0
            bord_pct = round(float(q[2] or 0) * 100.0 / total, 1) if total > 0 else 0.0

            arr.append({
                "category": c.name,
                "icon": c.icon,
                "abnormal_pct": abn_pct,
                "borderline_pct": bord_pct,
            })

    return {"male": male_data, "female": female_data}


@router.get("/benchmarks")
def get_benchmarks(db: Session = Depends(get_db)):
    """Compares company abnormal rates against BFSI industry benchmarks."""
    configs = db.query(CategoryConfig).all()
    benchmarks = []

    for c in configs:
        q = db.query(
            func.count(TestResult.id),
            func.sum(case((TestResult.status == "abnormal", 1), else_=0)),
        ).filter(TestResult.category_key == c.category_key).first()

        total = float(q[0] or 0)
        abn = float(q[1] or 0)
        org_pct = round(abn * 100.0 / total, 1) if total > 0 else 0.0
        delta = round(org_pct - c.industry_benchmark_abnormal_pct, 1)

        benchmarks.append({
            "category": c.name,
            "icon": c.icon,
            "org_abnormal_pct": org_pct,
            "industry_avg_pct": c.industry_benchmark_abnormal_pct,
            "delta_pts": delta
        })

    return benchmarks
