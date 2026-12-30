# Employee Health Intelligence Platform (Clean Production Build)

An enterprise-grade, zero-touch medical document processing and clinical analytics platform. Ingests bulk employee annual health checkup lab reports (PDFs), extracts biomarker values via a 3-tier multimodal extraction engine, deterministically classifies them against international clinical guidelines (AHA, ADA, ACG, KDIGO, WHO, ICSH, ATA), and renders real-time corporate health dashboards.

---

## 📁 Clean Project Directory Structure

```
health-platform-clean/
├── .env                              # MySQL connection string, Gemini API key, rate limits
├── requirements.txt                  # Pinned production Python dependencies
├── run.py                            # Single-command application runner
├── cli_batch.py                      # CLI tool for terminal-based batch processing
├── README.md                         # Project documentation and quick start guide
├── samples/                          # Sample lab PDF reports for immediate testing
│   ├── Lab1.pdf
│   ├── Lab8.pdf
│   └── Lab12.pdf
└── app/
    ├── __init__.py
    ├── main.py                       # FastAPI application & static mounts
    ├── core/
    │   ├── __init__.py
    │   ├── config.py                 # Pydantic environment configuration
    │   ├── database.py              # SQLAlchemy engine, sessionmaker & auto-seeding
    │   └── clinical_parameters_seed.json # 51 standard clinical parameters reference seed
    ├── models/
    │   ├── __init__.py
    │   ├── schema.py                 # Clean MySQL ORM models (8 tables, zero JSON)
    │   └── pydantic_models.py        # Request/response validation schemas
    ├── api/
    │   ├── __init__.py               # API route aggregator
    │   ├── batches.py                # Bulk upload (PDF/ZIP) and tracking endpoints
    │   └── dashboard.py              # Executive score, drilldown & employee snapshots
    ├── pipeline/
    │   ├── __init__.py
    │   ├── batch_processor.py        # Asynchronous worker pool with concurrency control
    │   ├── vision_extractor.py       # Google Gemini 2.5 Flash Vision AI extractor
    │   ├── digital_extractor.py      # PyMuPDF vector extractor + local OCR fallback
    │   ├── classifier.py             # Deterministic clinical rules engine & normalizer
    │   ├── ingest.py                 # Direct relational SQL atomic persistence
    │   └── renderer.py               # In-memory PDF page to PNG rendering
    └── static/
        ├── index.html                # Interactive Corporate Health Intelligence Dashboard
        └── report.html               # Full Executive Board Health Report
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
* **Python 3.10+**
* **MySQL 8.0+** running locally or remotely
* Optional: **Tesseract OCR** (for offline scanned OCR)

### 2. Set Up Virtual Environment & Install Dependencies
```bash
# Navigate to the project directory
cd "C:\Users\Javade Jatin\Desktop\health-platform-clean"

# Create a virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On Windows CMD:
.\.venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure `.env`
Edit the `.env` file to verify your database credentials and Gemini API key:
```ini
DATABASE_URL="mysql+pymysql://health_admin:health_password_2026@127.0.0.1:3306/health_platform_db?charset=utf8mb4"
GEMINI_API_KEY="your-gemini-api-key-here"
GEMINI_MODEL="gemini-flash-latest"
GEMINI_RPM_LIMIT=15
```

### 4. Run the Application
Launch the server with a single command:
```bash
python run.py
```
* **Interactive Dashboard**: [http://127.0.0.1:8080](http://127.0.0.1:8080)
* **Executive Board Report**: [http://127.0.0.1:8080/report](http://127.0.0.1:8080/report)
* **Interactive API Docs (Swagger)**: [http://127.0.0.1:8080/docs](http://127.0.0.1:8080/docs)
* **Health Check**: [http://127.0.0.1:8080/health](http://127.0.0.1:8080/health)

---

## 📊 How to Upload & Process Reports

### Method A: Through the Web Dashboard (Recommended)
1. Open [http://127.0.0.1:8080](http://127.0.0.1:8080) in your browser.
2. Click the **"Upload Reports"** button in the top navigation bar.
3. Drag and drop individual PDF files, multiple PDFs at once, or a single `.zip` file containing hundreds of PDFs (sample PDFs are located in `./samples`).
4. Watch real-time batch progress as the worker pool extracts values and updates health scores immediately.

### Method B: Through the CLI Tool
To process PDFs from the command line:
```bash
# Process default samples directory
python cli_batch.py

# Or process a custom folder of PDFs
python cli_batch.py --folder "C:\path\to\pdf\reports" --max 100
```

---

## 🗄️ Relational Database Schema (`health_platform_db`)

The system stores all extracted entities directly into relational MySQL tables with composite indexes:

1. **`companies`**: Organization profiles and industry classification.
2. **`employees`**: Employee demographic records (ID, name, age, gender, department).
3. **`health_reports`**: Metadata for each processed PDF report.
4. **`test_results`**: Extracted biomarker values, units, reference ranges, and clinical status (`normal`, `borderline`, `abnormal`).
5. **`clinical_parameters`**: Master reference table of 51 parameters, official normal/borderline/abnormal ranges, units, and clinical guidelines.
6. **`category_config`**: Configuration of 6 organ categories with weights and industry benchmarks.
7. **`batch_jobs`**: Job tracking for bulk uploads.
8. **`batch_files`**: Per-file status and error logs within each batch.

---

## 🧬 Medical Guidelines & Clinical Categories

Every extracted biomarker is evaluated with 0% hallucination via strict mathematical boundaries:

| Category | Key Marker | Clinical Guideline | Normal Threshold |
| :--- | :--- | :--- | :--- |
| **Lipids** | LDL Cholesterol | NCEP ATP III / AHA | $< 100\text{ mg/dL}$ |
| **Diabetes** | HbA1c | ADA 2024 Standards | $< 5.7\%$ |
| **Liver** | ALT / SGPT | ACG Guidelines | $< 40\text{ U/L}$ |
| **Kidney** | Serum Creatinine | KDIGO 2024 Guidelines| $0.6 - 1.2\text{ mg/dL}$ |
| **Hemoglobin** | Hemoglobin | ICSH / WHO | $\ge 13.0\text{ (M)} / \ge 12.0\text{ (F) g/dL}$ |
| **Thyroid** | TSH | ATA Guidelines | $0.4 - 4.2\text{ uIU/mL}$ |
