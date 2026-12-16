import json
from llm_classifier import parse_response, classify, build_prompt

DOC = "LABORATORY REPORT\nPatient: Rosa Shah\nGlucose: 120 mg/dL"

def test_valid_response_with_cited_evidence():
    raw = json.dumps({"label": "lab_report", "confidence": 0.94, "evidence": ["LABORATORY REPORT"]})
    r = parse_response(raw, DOC)
    assert r == {"label": "lab_report", "confidence": 0.94, "evidence": ["LABORATORY REPORT"]}

def test_unknown_label_gets_zero_confidence():
    r = parse_response('{"label": "invoice", "confidence": 0.99, "evidence": ["LABORATORY REPORT"]}', DOC)
    assert r["label"] is None and r["confidence"] == 0.0

def test_made_up_evidence_is_dropped_and_confidence_capped():
    r = parse_response('{"label": "lab_report", "confidence": 0.99, "evidence": ["Discharge diagnosis"]}', DOC)
    assert r["evidence"] == [] and r["confidence"] == 0.5

def test_garbage_response():
    assert parse_response("sorry, I cannot help", DOC)["error"] == "no JSON in response"

def test_classify_with_injected_client():
    seen = {}
    def fake(prompt):
        seen["prompt"] = prompt
        return 'Here you go: {"label": "lab_report", "confidence": 0.8, "evidence": ["Glucose: 120 mg/dL"]}'
    r = classify(DOC, client=fake)
    assert r["label"] == "lab_report" and r["confidence"] == 0.8
    assert "Allowed labels" in seen["prompt"] and DOC in seen["prompt"]

def test_prompt_truncates_long_documents():
    assert len(build_prompt("x" * 10000)) < 4600
