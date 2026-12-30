"""
Automated Clinical Rule Classifier.
100% deterministic Python rules for medical parameter classification.
Zero human-in-the-loop needed.

Clinical guidelines implemented:
- Lipids: NCEP ATP III / AHA
- Diabetes: American Diabetes Association (ADA)
- Liver: American College of Gastroenterology (ACG)
- Kidney: KDIGO Clinical Practice
- Hemoglobin: World Health Organization (WHO) gender norms
- Thyroid: ATA / AACE Guidelines
- Preventive: CDC / Endocrine Society (Vitamins, CRP, Iron)
"""

def normalize_marker_name(raw_name: str) -> tuple[str, str, str]:
    """
    Maps varied lab text representations to:
    (canonical_key, category_key, category_display_name)
    """
    n = raw_name.lower().strip()
    
    # 1. LIPIDS / CARDIOVASCULAR
    if any(x in n for x in ["non-hdl", "non hdl"]):
        return "non_hdl_cholesterol", "lipids", "Lipids"
    if any(x in n for x in ["ldl", "l.d.l", "l.d l", "low density lipoprotein", "bad cholesterol"]):
        return "ldl_cholesterol", "lipids", "Lipids"
    if any(x in n for x in ["vldl", "v.l.d.l", "v.l d.l", "vldlcholesterol", "very low density"]):
        return "vldl_cholesterol", "lipids", "Lipids"
    if any(x in n for x in ["hdl", "h.d.l", "h.d l", "high density lipoprotein", "good cholesterol"]):
        return "hdl_cholesterol", "lipids", "Lipids"
    if any(x in n for x in ["triglyceride", "s.triglycerides", "triglycerides level", "tg", "trig"]):
        return "triglycerides", "lipids", "Lipids"
    if any(x in n for x in ["total cholesterol", "s.cholesterol", "s. cholesterol", "cholesterol - total", "cholesterol (total)", "cholesterol, serum", "t. cholesterol", "cholestrol"]):
        return "total_cholesterol", "lipids", "Lipids"
    if any(x in n for x in ["cholesterol/hdl", "cholestrol / hdl", "tc/hdl", "t. cholesterol/hdl"]):
        return "cholesterol_hdl_ratio", "lipids", "Lipids"
    if any(x in n for x in ["ldl/hdl", "ldl / hdl", "ldl i hdl"]):
        return "ldl_hdl_ratio", "lipids", "Lipids"

    # 2. DIABETES / BLOOD SUGAR
    if any(x in n for x in ["hba1c", "glycated hemoglobin", "glycosylated haemoglobin", "glycosylated hemoglobin", "ghb / hba1c", "ghb", "glyco haemoglobin"]):
        return "hba1c", "diabetes", "Diabetes"
    if any(x in n for x in ["estimated average glucose", "eag"]):
        return "estimated_average_glucose", "diabetes", "Diabetes"
    if any(x in n for x in ["fasting glucose", "glucose fasting", "fbs", "b.sugar(f)", "bloodsugar(f)", "blood sugar (f)", "b.sugar", "sugar fasting", "blood sugar f", "blood glucose level ( fasting )"]):
        return "fasting_glucose", "diabetes", "Diabetes"
    if any(x in n for x in ["post prandial", "ppbs", "glucose (pp)", "sugar (pp)"]):
        return "post_prandial_glucose", "diabetes", "Diabetes"
    if any(x in n for x in ["random blood sugar", "rbs", "random blood sugar test", "blood sugar (r)", "glucose", "blood sugar"]):
        return "glucose_random", "diabetes", "Diabetes"

    # 3. LIVER FUNCTION (LFT)
    if any(x in n for x in ["sgpt", "alt", "alanine transaminase", "alanine aminotransferase", "sgpt (alt)", "sgpt(alt)"]):
        return "alt_sgpt", "liver", "Liver"
    if any(x in n for x in ["sgot", "ast", "aspartate transaminase", "aspartate aminotransferase", "sgot (ast)", "scot (ast)", "sco l (ast)"]):
        return "ast_sgot", "liver", "Liver"
    if any(x in n for x in ["direct bilirubin", "bilirubin direct", "bilirubin - direct", "s.bilirubin (direct)", "serum bilirubin (direct)", "conjugated bilirubin"]):
        return "direct_bilirubin", "liver", "Liver"
    if any(x in n for x in ["indirect bilirubin", "bilirubin indirect", "lndirect bilirubin", "unconjugated bilirubin"]):
        return "indirect_bilirubin", "liver", "Liver"
    if any(x in n for x in ["total bilirubin", "bilirubin - total", "bilirubin total", "s.bilirubin", "s. bilirubin", "serum bilirubin"]):
        return "total_bilirubin", "liver", "Liver"
    if any(x in n for x in ["alkaline phosphatase", "alkaline phosphatate", "s.alkaline phosphatate", "alp", "s.alkaline phosphatase"]):
        return "alkaline_phosphatase", "liver", "Liver"
    if any(x in n for x in ["gamma glutamyl", "ggt", "cgtp(ggt)", "gamma gt"]):
        return "ggt", "liver", "Liver"
    if any(x in n for x in ["protein total", "total protein", "s.protein", "serum protein"]):
        return "total_protein", "liver", "Liver"
    if any(x in n for x in ["albumin", "s.albumin", "serum albumin", "(a) albumin"]):
        return "albumin", "liver", "Liver"
    if any(x in n for x in ["globulin", "s.globulin", "serum globulin"]):
        return "globulin", "liver", "Liver"
    if any(x in n for x in ["a/g ratio", "albumin/globulin ratio", "albumin / globulin"]):
        return "ag_ratio", "liver", "Liver"

    # 4. KIDNEY FUNCTION (KFT / RFT)
    if any(x in n for x in ["creatinine", "s.creatinine", "s. creatinine", "serum creatinine"]):
        return "creatinine", "kidney", "Kidney"
    if any(x in n for x in ["blood urea nitrogen", "bun", "b.u.n", "bun (bl. urea nito)"]):
        return "bun", "kidney", "Kidney"
    if any(x in n for x in ["urea", "blood urea", "serum urea"]):
        return "urea", "kidney", "Kidney"
    if any(x in n for x in ["uric acid", "s.uric acid", "s. uric acid", "serum uric acid"]):
        return "uric_acid", "kidney", "Kidney"
    if any(x in n for x in ["calcium", "s.calcium", "serum calcium"]):
        return "calcium", "kidney", "Kidney"
    if any(x in n for x in ["sodium", "s.sodium", "serum sodium"]):
        return "sodium", "kidney", "Kidney"
    if any(x in n for x in ["potassium", "s.potassium", "serum potassium"]):
        return "potassium", "kidney", "Kidney"
    if any(x in n for x in ["chloride", "s.chloride", "serum chloride"]):
        return "chloride", "kidney", "Kidney"
    if any(x in n for x in ["urea / creatinine", "urea/creatinine", "bun/creatinine"]):
        return "urea_creatinine_ratio", "kidney", "Kidney"

    # 5. HEMOGLOBIN / CBC / HEMATOLOGY
    if any(x in n for x in ["mchc", "mean cell haemoglobin con", "mean cell hemoglobin con"]):
        return "mchc", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["mch", "mean cell haemoglobin", "mean cell hemoglobin"]):
        return "mch", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["mcv", "mean corpuscular volume"]):
        return "mcv", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["pcv", "packed cell volume", "hematocrit"]):
        return "pcv_hematocrit", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["rdw-cv", "rdw cv", "rdw-sd", "rdw sd", "rdw"]):
        return "rdw", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["mean platelet volume", "mpv"]):
        return "mpv", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["platelet count", "total platelet", "platelets", "platelet"]):
        return "platelets", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["total wbc count", "wbc count", "total wbc", "tlc", "total leukocyte count", "leucocyte", "wbc"]):
        return "wbc_tlc", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["rbc count", "total rbc", "rbc's", "rbcs", "red blood cell"]):
        return "rbc_count", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["hemoglobin", "haemoglobin", "hb", "hb%", "s.hemoglobin"]):
        return "hemoglobin", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["mean platelet volume", "mpv"]):
        return "mpv", "hemoglobin", "Hemoglobin"
    if "pdw" in n:
        return "pdw", "hemoglobin", "Hemoglobin"
    if "pct" in n and "procalcitonin" not in n:
        return "pct", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["neutrophil", "neutrophils", "polymorphs"]):
        return "neutrophils", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["lymphocyte", "lymphocytes"]):
        return "lymphocytes", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["eosinophil", "eosinophils"]):
        return "eosinophils", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["monocyte", "monocytes"]):
        return "monocytes", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["basophil", "basophils"]):
        return "basophils", "hemoglobin", "Hemoglobin"
    if any(x in n for x in ["esr", "erythrocyte sedimentation rate", "esr (westergren)"]):
        return "esr", "hemoglobin", "Hemoglobin"

    # 6. THYROID PROFILE
    if any(x in n for x in ["tsh", "thyroid stimulating hormone", "s.tsh", "thyroid-stimulating"]):
        return "tsh", "thyroid", "Thyroid"
    if any(x in n for x in ["free t3", "ft3"]):
        return "ft3", "thyroid", "Thyroid"
    if any(x in n for x in ["t3", "triiodothyronine", "total t3"]):
        return "t3", "thyroid", "Thyroid"
    if any(x in n for x in ["free t4", "ft4"]):
        return "ft4", "thyroid", "Thyroid"
    if any(x in n for x in ["t4", "thyroxine", "total t4"]):
        return "t4", "thyroid", "Thyroid"

    # 7. PREVENTATIVE & METABOLIC PANELS
    if any(x in n for x in ["crp", "c reactive protein", "c-reactive protein", "hscrp", "hs crp"]):
        return "crp", "other", "Other Tests"
    if any(x in n for x in ["vitamin d", "vitamin d3", "25-oh vitamin d", "25-hydroxy vitamin d"]):
        return "vitamin_d", "other", "Other Tests"
    if any(x in n for x in ["vitamin b12", "vitamin b-12", "b12", "cyanocobalamin"]):
        return "vitamin_b12", "other", "Other Tests"
    if any(x in n for x in ["serum iron", "iron level", "iron"]):
        return "iron", "other", "Other Tests"
    if "ferritin" in n:
        return "ferritin", "other", "Other Tests"
    if any(x in n for x in ["tibc", "total iron binding capacity"]):
        return "tibc", "other", "Other Tests"

    # General fallback
    clean_key = re.sub(r"[^a-z0-9_]", "_", n)[:35].strip("_")
    return clean_key, "other", "Other Tests"


def classify_biomarker(canonical_key: str, value: float, gender: str = "M") -> str:
    """
    Evaluates numeric value and returns 'normal', 'borderline', or 'abnormal'.
    Deterministic clinical thresholds based on international guidelines.
    """
    key = canonical_key.lower().strip()
    gender = gender.upper() if gender else "M"

    # 1. LIPIDS
    if key == "ldl_cholesterol":
        if value < 100: return "normal"
        elif value <= 159: return "borderline"
        else: return "abnormal"

    if key == "total_cholesterol":
        if value < 200: return "normal"
        elif value <= 239: return "borderline"
        else: return "abnormal"

    if key == "triglycerides":
        if value < 150: return "normal"
        elif value <= 199: return "borderline"
        else: return "abnormal"

    if key == "hdl_cholesterol":
        if value >= 50: return "normal"
        elif value >= 40: return "borderline"
        else: return "abnormal"

    if key == "vldl_cholesterol":
        if value <= 30: return "normal"
        elif value <= 40: return "borderline"
        else: return "abnormal"

    # 2. DIABETES
    if key == "hba1c":
        if value < 5.7: return "normal"
        elif value <= 6.4: return "borderline"
        else: return "abnormal"

    if key in ["fasting_glucose", "glucose_fasting"]:
        if 70 <= value < 100: return "normal"
        elif 100 <= value <= 125: return "borderline"
        else: return "abnormal"

    if key in ["glucose_random", "post_prandial_glucose", "estimated_average_glucose"]:
        if value < 140: return "normal"
        elif value <= 199: return "borderline"
        else: return "abnormal"

    # 3. LIVER
    if key == "alt_sgpt":
        if value <= 40: return "normal"
        elif value <= 55: return "borderline"
        else: return "abnormal"

    if key == "ast_sgot":
        if value <= 40: return "normal"
        elif value <= 50: return "borderline"
        else: return "abnormal"

    if key == "total_bilirubin":
        if value <= 1.2: return "normal"
        elif value <= 1.5: return "borderline"
        else: return "abnormal"

    if key == "direct_bilirubin":
        if value <= 0.3: return "normal"
        elif value <= 0.5: return "borderline"
        else: return "abnormal"

    if key == "alkaline_phosphatase":
        if 44 <= value <= 147: return "normal"
        elif 148 <= value <= 180: return "borderline"
        else: return "abnormal"

    if key == "albumin":
        if 3.5 <= value <= 5.2: return "normal"
        elif 3.0 <= value < 3.5: return "borderline"
        else: return "abnormal"

    if key == "total_protein":
        if 6.0 <= value <= 8.3: return "normal"
        elif 5.5 <= value < 6.0: return "borderline"
        else: return "abnormal"

    # 4. KIDNEY
    if key == "creatinine":
        if 0.6 <= value <= 1.2: return "normal"
        elif value <= 1.5: return "borderline"
        else: return "abnormal"

    if key == "urea":
        if value <= 45: return "normal"
        elif value <= 55: return "borderline"
        else: return "abnormal"

    if key == "bun":
        if 7 <= value <= 20: return "normal"
        elif 21 <= value <= 25: return "borderline"
        else: return "abnormal"

    if key == "uric_acid":
        max_normal = 7.2 if gender == "M" else 6.0
        if 3.0 <= value <= max_normal: return "normal"
        elif value <= max_normal + 1.0: return "borderline"
        else: return "abnormal"

    if key == "calcium":
        if 8.5 <= value <= 10.5: return "normal"
        elif 8.0 <= value < 8.5 or 10.5 < value <= 11.0: return "borderline"
        else: return "abnormal"

    # 5. HEMOGLOBIN & CBC (Gender specific)
    if key == "hemoglobin":
        norm_min = 13.0 if gender == "M" else 12.0
        border_min = 11.0 if gender == "M" else 10.0
        if value >= norm_min: return "normal"
        elif value >= border_min: return "borderline"
        else: return "abnormal"

    if key == "rbc_count":
        min_r = 4.5 if gender == "M" else 4.0
        max_r = 5.9 if gender == "M" else 5.2
        if min_r <= value <= max_r: return "normal"
        elif min_r - 0.5 <= value < min_r: return "borderline"
        else: return "abnormal"

    if key == "wbc_tlc":
        # Handle both raw counts (4000-11000) and thousands (4.0-11.0)
        v = value if value > 100 else value * 1000.0
        if 4000 <= v <= 11000: return "normal"
        elif 3500 <= v < 4000 or 11000 < v <= 13000: return "borderline"
        else: return "abnormal"

    if key == "platelets":
        # Handle both raw (150,000-450,000) and lakhs/thousands (1.5-4.5 or 150-450)
        v = value
        if v < 10: v = v * 100000.0
        elif v < 1000: v = v * 1000.0
        if 150000 <= v <= 450000: return "normal"
        elif 100000 <= v < 150000: return "borderline"
        else: return "abnormal"

    if key == "esr":
        max_esr = 15.0 if gender == "M" else 20.0
        if value <= max_esr: return "normal"
        elif value <= max_esr + 10.0: return "borderline"
        else: return "abnormal"

    # 6. THYROID
    if key == "tsh":
        if 0.4 <= value <= 4.0: return "normal"
        elif value <= 6.0: return "borderline"
        else: return "abnormal"

    if key in ["t3", "ft3"]:
        if 0.8 <= value <= 2.0 or 2.0 <= value <= 4.4: return "normal"
        else: return "abnormal"

    if key in ["t4", "ft4"]:
        if 5.0 <= value <= 12.0 or 0.8 <= value <= 1.8: return "normal"
        else: return "abnormal"

    # 7. PREVENTIVE
    if key == "crp":
        if value <= 3.0: return "normal"
        elif value <= 10.0: return "borderline"
        else: return "abnormal"

    if key == "vitamin_d":
        if value >= 30.0: return "normal"
        elif value >= 20.0: return "borderline"
        else: return "abnormal"

    if key == "vitamin_b12":
        if value >= 300.0: return "normal"
        elif value >= 200.0: return "borderline"
        else: return "abnormal"

    # Default fallback
    return "normal"
