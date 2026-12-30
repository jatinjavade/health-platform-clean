import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Date, DateTime, 
    ForeignKey, Text, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Company(Base):
    __tablename__ = "companies"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    industry = Column(String(100), default="BFSI")
    created_at = Column(DateTime, default=datetime.utcnow)

    employees = relationship("Employee", back_populates="company", cascade="all, delete-orphan")
    batches = relationship("BatchJob", back_populates="company", cascade="all, delete-orphan")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True)
    employee_code = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    gender = Column(String(1), nullable=True)  # 'M' or 'F'
    age = Column(Integer, nullable=True)
    department = Column(String(100), nullable=True, default="General")
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="employees")
    reports = relationship("HealthReport", back_populates="employee", cascade="all, delete-orphan")
    results = relationship("TestResult", back_populates="employee", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_employees_dept", "department"),
        Index("idx_employees_gender_age", "gender", "age"),
    )


class HealthReport(Base):
    __tablename__ = "health_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    patient_name = Column(String(255), nullable=True)  # Name as printed on the PDF
    report_date = Column(Date, nullable=False)
    lab_name = Column(String(255), nullable=True)
    filename = Column(String(255), nullable=True)
    extraction_method = Column(String(50), nullable=True, default="LOCAL_OCR")
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("Employee", back_populates="reports")
    results = relationship("TestResult", back_populates="report", cascade="all, delete-orphan")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    health_report_id = Column(String(36), ForeignKey("health_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    test_date = Column(Date, nullable=False)

    category_key = Column(String(50), nullable=False, index=True)     # 'lipids', 'diabetes', 'liver', 'kidney', etc.
    category_name = Column(String(100), nullable=False)               # 'Lipids', 'Diabetes', etc.
    marker_name = Column(String(100), nullable=False)                 # 'LDL Cholesterol', 'HbA1c', etc.
    canonical_key = Column(String(100), nullable=False)               # 'ldl_cholesterol', 'hba1c', etc.
    
    value = Column(Float, nullable=False)                             # 168.0
    unit = Column(String(50), nullable=True)                          # 'mg/dL'
    reference_range = Column(String(100), nullable=True)              # '< 100'
    status = Column(String(20), nullable=False, index=True)           # 'normal', 'borderline', 'abnormal'
    created_at = Column(DateTime, default=datetime.utcnow)

    report = relationship("HealthReport", back_populates="results")
    employee = relationship("Employee", back_populates="results")

    __table_args__ = (
        Index("idx_tr_cat_status", "category_key", "status"),
    )


class BatchJob(Base):
    __tablename__ = "batch_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True)
    total_files = Column(Integer, nullable=False, default=0)
    processed_count = Column(Integer, nullable=False, default=0)
    failed_count = Column(Integer, nullable=False, default=0)
    status = Column(String(50), nullable=False, default="PROCESSING")  # 'QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED'
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    company = relationship("Company", back_populates="batches")
    files = relationship("BatchFile", back_populates="batch", cascade="all, delete-orphan")


class BatchFile(Base):
    __tablename__ = "batch_files"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    batch_id = Column(String(36), ForeignKey("batch_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="PENDING")     # 'PENDING', 'PROCESSING', 'COMPLETED', 'FAILED'
    error_message = Column(Text, nullable=True)
    health_report_id = Column(String(36), nullable=True)
    processed_at = Column(DateTime, nullable=True)

    batch = relationship("BatchJob", back_populates="files")

    __table_args__ = (
        Index("idx_batch_files_lookup", "batch_id", "status"),
    )


class CategoryConfig(Base):
    __tablename__ = "category_config"

    category_key = Column(String(50), primary_key=True)               # 'lipids'
    name = Column(String(100), nullable=False)                        # 'Lipids'
    icon = Column(String(10), nullable=False)                         # '❤️'
    weight = Column(Float, nullable=False)                            # 25.0
    marker = Column(String(100), nullable=False)                      # 'LDL Cholesterol'
    unit = Column(String(50), nullable=False)                         # 'mg/dL'
    industry_benchmark_abnormal_pct = Column(Float, nullable=False)   # 20.0


class ClinicalParameter(Base):
    __tablename__ = "clinical_parameters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canonical_key = Column(String(100), unique=True, nullable=False, index=True)
    category_key = Column(String(50), nullable=False, index=True)
    category_name = Column(String(100), nullable=False)
    parameter_name = Column(String(150), nullable=False)
    normal_range = Column(String(100), nullable=False)
    borderline_range = Column(String(100), nullable=True)
    abnormal_range = Column(String(100), nullable=False)
    unit = Column(String(50), nullable=False)
    clinical_guideline = Column(String(150), nullable=True)
    synonyms_sample = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

