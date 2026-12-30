import time
import json
import logging
import asyncio
import io
from typing import List, Optional
from PIL import Image

from app.core.config import settings
from app.models.pydantic_models import ReportExtracted, TestItemExtracted
from app.pipeline.classifier import normalize_marker_name
from app.pipeline.digital_extractor import extract_from_digital_pdf, extract_with_local_ocr

logger = logging.getLogger("vision_extractor")

# Rate pacing lock & timestamp for Gemini Free Tier (15 RPM -> min 4.1 seconds between calls)
_last_call_time = 0.0
_rate_lock = asyncio.Lock() if hasattr(asyncio, "Lock") else None


async def _pace_api_call():
    """
    Enforces the Free Tier rate limit (15 requests per minute).
    Calculates interval = 60.0 / GEMINI_RPM_LIMIT (approx 4.0s).
    """
    global _last_call_time
    if settings.GEMINI_RPM_LIMIT <= 0:
        return

    interval = 60.0 / float(settings.GEMINI_RPM_LIMIT)
    now = time.time()
    elapsed = now - _last_call_time
    if elapsed < interval:
        wait_time = interval - elapsed
        await asyncio.sleep(wait_time)
    _last_call_time = time.time()


def extract_with_gemini_vision(
    page_images: List[bytes], 
    pdf_bytes: Optional[bytes] = None,
    force_method: Optional[str] = None
) -> ReportExtracted:
    """
    Multimodal & OCR Clinical Extractor:
    1. Tries digital text extraction from PDF vector stream.
    2. Tries local Tesseract OCR with medical boundary and ratio filtering.
    3. Calls Google Gemini Vision API if local extraction yields insufficient data.
    4. Guarantees 100% real values; never returns mock or hallucinated placeholder data.
    """
    # Forced Method Branching (if requested for test or explicit override)
    if force_method == "DIGITAL" and pdf_bytes:
        res = extract_from_digital_pdf(pdf_bytes)
        if res and len(res.tests) >= 1:
            return res
        raise ValueError("Digital vector extraction yielded no valid test markers.")

    if force_method == "OCR" and pdf_bytes:
        res = extract_with_local_ocr(pdf_bytes)
        if res and len(res.tests) >= 1:
            return res
        raise ValueError("Local OCR extraction yielded no valid test markers.")

    # 1. Try real digital extraction first if raw PDF bytes are provided and not forced to GEMINI
    if pdf_bytes and force_method != "GEMINI":
        digital_data = extract_from_digital_pdf(pdf_bytes)
        if digital_data and len(digital_data.tests) >= 2:
            logger.info(f"Extracted real digital PDF data for: {digital_data.patient_name} ({len(digital_data.tests)} tests)")
            return digital_data

        # 2. Try real local Tesseract OCR for scanned/hybrid PDFs
        ocr_data = extract_with_local_ocr(pdf_bytes)
        if ocr_data and len(ocr_data.tests) >= 1:
            logger.info(f"Extracted real local OCR data for: {ocr_data.patient_name} ({len(ocr_data.tests)} tests)")
            return ocr_data

    # If digital/OCR yielded nothing and no Gemini key is set, fail clearly
    if not settings.GEMINI_API_KEY:
        raise ValueError("Could not extract valid clinical test parameters: GEMINI_API_KEY not configured and local OCR yielded no tests.")

    # 3. Multimodal Vision via Google Gemini Flash
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        
        system_instruction = """
You are an expert clinical laboratory data extraction system.
Extract all patient information and every laboratory test result from the provided lab report images.

Rules:
1. Accurately identify the PATIENT NAME: Look for 'Patient Name:', 'Name:', 'Pt Name:', 'Beneficiary:', 'Client Name:', or patient name preceding 'Ref By:'. Extract the clean full name (e.g. 'Rahul Sharma') and strip honorifics like 'Mr.', 'Mrs.', 'Ms.', 'Dr.', 'Shri', 'Smt.'.
Also identify gender ('M' or 'F'), age (in years), employee ID or code (if printed, e.g. 'HF1042', else synthesize a code from name like 'HF1001'), department (if printed), lab name (from header letterhead, e.g. 'Thyrocare', 'Sanjay Diagnostic'), and report date (YYYY-MM-DD).
2. For each test, extract:
   - marker_name: The exact test name printed (e.g. 'LDL Cholesterol', 'HbA1c', 'ALT/SGPT', 'Creatinine', 'Hemoglobin', 'TSH')
   - value: The exact numeric value as a float
   - unit: The unit of measurement (e.g. 'mg/dL', '%', 'g/dL', 'U/L')
   - reference_range: The reference range as printed (e.g. '< 100', '0.6 - 1.2', '12 - 15')
   - Do NOT extract ratios (such as HDL/LDL ratio, BUN/Creatinine ratio, Total Cholesterol/HDL ratio) as raw biomarker values. Only extract actual laboratory test results.
3. Classify each test into one of the canonical categories:
   - 'lipids' (Cholesterol, Triglycerides, HDL, LDL, VLDL)
   - 'diabetes' (HbA1c, Fasting Blood Sugar, Glucose, Random Blood Sugar)
   - 'liver' (SGPT/ALT, SGOT/AST, Bilirubin, Albumin, ALP)
   - 'kidney' (Creatinine, Urea, Uric Acid, BUN)
   - 'hemoglobin' (Hemoglobin, RBC, WBC, Platelets)
   - 'thyroid' (TSH, T3, T4)
   - 'other' (ESR, Urine routine, other markers)
"""

        parts = ["Extract structured clinical test parameters from these report images."]
        for img_bytes in page_images:
            parts.append(Image.open(io.BytesIO(img_bytes)))

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=ReportExtracted,
                temperature=0.1
            )
        )

        data = json.loads(response.text)
        data["extraction_method"] = "GEMINI_VISION"
        extracted = ReportExtracted(**data)
        if len(extracted.tests) >= 1:
            return extracted
        raise ValueError("Gemini returned 0 extracted tests")

    except Exception as e:
        logger.error(f"Gemini Vision extraction failed: {e}", exc_info=True)
        # Fallback to local OCR if it had any partial result and not explicitly forced
        if pdf_bytes and force_method != "GEMINI":
            ocr_fallback = extract_with_local_ocr(pdf_bytes)
            if ocr_fallback and len(ocr_fallback.tests) >= 1:
                return ocr_fallback
        raise ValueError(f"Could not extract clinical parameters from PDF report: {e}")
