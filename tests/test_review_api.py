import json, pytest
from server import record_decision

def test_accept_is_logged(tmp_path):
    log = tmp_path / "audit.jsonl"
    e = record_decision({"file": "claim_010.pdf", "reviewer": "a@x.com", "action": "accept", "ai_label": "claim"}, str(log))
    row = json.loads(log.read_text().strip())
    assert row["action"] == "accept" and row["file"] == "claim_010.pdf" and "ts" in row and e == row

def test_override_requires_a_change(tmp_path):
    with pytest.raises(ValueError):
        record_decision({"file": "f.pdf", "reviewer": "a", "action": "override"}, str(tmp_path / "a.jsonl"))

def test_override_with_field_change(tmp_path):
    log = tmp_path / "a.jsonl"
    record_decision({"file": "f.pdf", "reviewer": "a", "action": "override", "field_changes": {"icd10": "E11.9"}}, str(log))
    assert json.loads(log.read_text())["field_changes"] == {"icd10": "E11.9"}

def test_rejects_unknown_action(tmp_path):
    with pytest.raises(ValueError):
        record_decision({"file": "f.pdf", "reviewer": "a", "action": "delete"}, str(tmp_path / "a.jsonl"))

def test_log_is_append_only(tmp_path):
    log = tmp_path / "a.jsonl"
    for _ in range(3):
        record_decision({"file": "f.pdf", "reviewer": "a", "action": "accept"}, str(log))
    assert len(log.read_text().splitlines()) == 3
