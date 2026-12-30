from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class TestItemExtracted(BaseModel):
    category_key: str = Field(description="One of: lipids, diabetes, liver, kidney, hemoglobin, thyroid, other")
    category_name: str = Field(description="Display category name, e.g. Lipids, Diabetes, etc.")
    marker_name: str = Field(description="Raw marker name, e.g. LDL Cholesterol, HbA1c, ALT/SGPT")
    canonical_key: str = Field(description="Standardized key, e.g. ldl_cholesterol, hba1c, alt_sgpt")
    value: float = Field(description="Numeric test value")
    unit: Optional[str] = Field(default="", description="Unit of measurement, e.g. mg/dL, %")
    reference_range: Optional[str] = Field(default="", description="Reference range as printed, e.g. < 100, 0.6 - 1.2")


class ReportExtracted(BaseModel):
    employee_code: str = Field(description="Employee ID or Code, e.g. HF1042 or generated from name")
    patient_name: str = Field(description="Full name of patient/employee")
    gender: Optional[str] = Field(default="M", description="'M' for Male, 'F' for Female")
    age: Optional[int] = Field(default=35, description="Age in years")
    department: Optional[str] = Field(default="General", description="Department name if printed on report")
    lab_name: Optional[str] = Field(default="Diagnostic Laboratory", description="Name of the laboratory")
    report_date: Optional[str] = Field(default="2025-05-01", description="Date of report (YYYY-MM-DD)")
    extraction_method: Optional[str] = Field(default="LOCAL_OCR", description="Method: DIGITAL_VECTOR, LOCAL_OCR, or GEMINI_VISION")
    tests: List[TestItemExtracted] = Field(default_factory=list, description="List of all extracted test items")


class BatchStatusOut(BaseModel):
    batch_id: str
    status: str
    total: int
    processed: int
    failed: int
    progress_percent: float
    failures: List[Dict[str, str]] = []


class CategoryScoreItem(BaseModel):
    key: str
    name: str
    icon: str
    weight: float
    marker: str
    unit: str
    score: float
    normal_pct: float
    borderline_pct: float
    abnormal_pct: float
    normal_count: int
    borderline_count: int
    abnormal_count: int


class OrgScoreOut(BaseModel):
    overall_score: float
    risk_band: str
    risk_color: str
    total_employees: int
    categories: List[CategoryScoreItem]


class EmployeeListItem(BaseModel):
    id: str
    employee_code: str
    name: str
    department: str
    age: int
    gender: str
    marker_value: float
    marker_unit: str
    status: str


class ParameterTile(BaseModel):
    category_key: str
    category_name: str
    marker_name: str
    icon: str
    value: float
    unit: str
    reference_range: str
    status: str


class EmployeeDetailOut(BaseModel):
    employee_code: str
    name: str
    department: str
    age: int
    gender: str
    abnormal_count: int
    borderline_count: int
    parameters: List[ParameterTile]
    recommendations: List[Dict[str, str]]
