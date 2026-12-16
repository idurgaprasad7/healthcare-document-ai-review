import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_published_metrics_match_results():
    m = json.load(open(os.path.join(ROOT, "data", "metrics.json")))
    r = json.load(open(os.path.join(ROOT, "data", "results.json")))
    assert m["documents"] == len(r) == 100
    assert m["routed_to_review"] == sum(x["needs_review"] for x in r)

def test_no_wrong_value_is_auto_approved():
    gt = {g["file"]: g for g in json.load(open(os.path.join(ROOT, "data", "ground_truth.json")))}
    for x in json.load(open(os.path.join(ROOT, "data", "results.json"))):
        g = gt[x["file"]]
        wrong = [f for f in ["member_id", "npi", "date", "icd10", "amount", "patient_name"]
                 if f in g and x["fields"].get(f, {}).get("value", "").replace(" ", "") != g[f].replace(" ", "")]
        if wrong:
            assert x["needs_review"], (x["file"], wrong)
