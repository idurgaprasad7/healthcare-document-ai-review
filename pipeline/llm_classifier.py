"""LLM document classifier with confidence scoring and evidence citation.

Works with any OpenAI-compatible chat endpoint, including a Databricks Model Serving
endpoint (set LLM_BASE_URL to https://<workspace>/serving-endpoints and LLM_MODEL to the
endpoint name). The client is injectable so the logic is unit-tested without network calls.
"""
import json, os, re, urllib.request

LABELS = ["claim", "prior_auth", "lab_report", "referral", "discharge_summary"]

PROMPT = """You classify scanned healthcare documents.
Allowed labels: {labels}.
Return only JSON: {{"label": <one allowed label>, "confidence": <0..1>, "evidence": [<short quotes copied exactly from the text>]}}.
Use only the document text. If unsure, lower the confidence.

Document text:
\"\"\"{text}\"\"\""""


def build_prompt(text, max_chars=4000):
    return PROMPT.format(labels=", ".join(LABELS), text=text[:max_chars])


def http_client(prompt):
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    body = json.dumps({"model": os.environ.get("LLM_MODEL", ""), "temperature": 0,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body, headers={
        "Authorization": f"Bearer {os.environ['LLM_API_KEY']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def parse_response(raw, text):
    """Validate the model output: label must be allowed, confidence in [0,1],
    and evidence quotes must actually appear in the document (otherwise dropped)."""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return {"label": None, "confidence": 0.0, "evidence": [], "error": "no JSON in response"}
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return {"label": None, "confidence": 0.0, "evidence": [], "error": "invalid JSON"}
    label = d.get("label") if d.get("label") in LABELS else None
    try:
        conf = min(max(float(d.get("confidence", 0)), 0.0), 1.0)
    except (TypeError, ValueError):
        conf = 0.0
    norm = " ".join(text.split()).lower()
    evidence = [q for q in d.get("evidence", []) if isinstance(q, str) and " ".join(q.split()).lower() in norm]
    if label is None:
        conf = 0.0
    if not evidence:
        conf = min(conf, 0.5)  # uncited answers can never auto-approve
    return {"label": label, "confidence": round(conf, 3), "evidence": evidence}


def classify(text, client=None):
    client = client or http_client
    return parse_response(client(build_prompt(text)), text)
