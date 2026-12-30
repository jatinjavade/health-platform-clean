import os
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

engine_kwargs = {}
if settings.DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 3600

engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    **engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables and seed default category configuration."""
    from app.models import schema
    Base.metadata.create_all(bind=engine)
    
    # Seed default category config
    db = SessionLocal()
    try:
        existing = db.query(schema.CategoryConfig).first()
        if not existing:
            default_categories = [
                schema.CategoryConfig(
                    category_key="lipids",
                    name="Lipids",
                    icon="❤️",
                    weight=25.0,
                    marker="LDL Cholesterol",
                    unit="mg/dL",
                    industry_benchmark_abnormal_pct=20.0
                ),
                schema.CategoryConfig(
                    category_key="diabetes",
                    name="Diabetes",
                    icon="🩸",
                    weight=25.0,
                    marker="HbA1c",
                    unit="%",
                    industry_benchmark_abnormal_pct=10.0
                ),
                schema.CategoryConfig(
                    category_key="liver",
                    name="Liver",
                    icon="🫁",
                    weight=15.0,
                    marker="ALT / SGPT",
                    unit="U/L",
                    industry_benchmark_abnormal_pct=10.0
                ),
                schema.CategoryConfig(
                    category_key="kidney",
                    name="Kidney",
                    icon="🫘",
                    weight=15.0,
                    marker="Creatinine",
                    unit="mg/dL",
                    industry_benchmark_abnormal_pct=4.5
                ),
                schema.CategoryConfig(
                    category_key="hemoglobin",
                    name="Hemoglobin",
                    icon="🩺",
                    weight=10.0,
                    marker="Hemoglobin",
                    unit="g/dL",
                    industry_benchmark_abnormal_pct=5.5
                ),
                schema.CategoryConfig(
                    category_key="thyroid",
                    name="Thyroid",
                    icon="🦋",
                    weight=10.0,
                    marker="TSH",
                    unit="mIU/L",
                    industry_benchmark_abnormal_pct=7.0
                ),
            ]
            db.add_all(default_categories)
            db.commit()

        # Seed default company if none exists
        default_company = db.query(schema.Company).first()
        if not default_company:
            comp = schema.Company(
                id="c0000000-0000-0000-0000-000000000001",
                name="Horizon Finance",
                industry="BFSI"
            )
            db.add(comp)
            db.commit()

        # Seed master clinical parameters reference table if empty
        param_count = db.query(schema.ClinicalParameter).count()
        if param_count == 0:
            seed_file = os.path.join(os.path.dirname(__file__), "clinical_parameters_seed.json")
            if os.path.exists(seed_file):
                with open(seed_file, "r", encoding="utf-8") as f:
                    params_data = json.load(f)
                for item in params_data:
                    db.add(schema.ClinicalParameter(**item))
                db.commit()

    finally:
        db.close()
