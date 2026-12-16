from classify_extract import extract, ICD10_REF

TEXT = """HEALTH INSURANCE CLAIM FORM
Patient Name: Omar Davis
Member ID: M61780050
Date of Service: 11/12/2026
Rendering Provider NPI: 1180440569
Diagnosis Code (ICD-10): 110 Hypertension
Total Charge: $1039.63"""

def test_core_fields_with_evidence():
    f = extract(TEXT)
    assert f["member_id"]["value"] == "M61780050"
    assert f["npi"]["value"] == "1180440569"
    assert f["date"]["value"] == "11/12/2026"
    assert f["amount"]["value"] == "$1039.63"
    assert f["patient_name"]["value"] == "Omar Davis"
    assert "M61780050" in f["member_id"]["evidence"]

def test_icd10_ocr_digit_fix():
    # OCR read the letter I as the digit 1
    assert extract(TEXT)["icd10"]["value"] == "I10"

def test_icd10_missing_letter_is_not_guessed():
    f = extract(TEXT.replace("110 Hypertension", "11.9 Type 2 diabetes"))
    assert "icd10" not in f

def test_reference_set_contains_demo_codes():
    assert {"I10", "E11.9", "F41.1"} <= ICD10_REF
