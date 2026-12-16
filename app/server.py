"""Review API: serves AI results to the review UI and records accept/override decisions
in an append-only audit log. Standard library only; runs locally or as a Databricks App."""
import json, os, datetime, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.environ.get("RESULTS_PATH", os.path.join(ROOT, "data", "results.json"))
AUDIT = os.environ.get("AUDIT_PATH", os.path.join(ROOT, "data", "audit_log.jsonl"))
UI_DIR = os.path.join(ROOT, "ui")
LOCK = threading.Lock()
VALID = {"accept", "override"}


def record_decision(d, audit_path=AUDIT):
    if d.get("action") not in VALID or not d.get("file") or not d.get("reviewer"):
        raise ValueError("file, reviewer and action (accept|override) are required")
    if d["action"] == "override" and not d.get("new_label") and not d.get("field_changes"):
        raise ValueError("override needs new_label or field_changes")
    entry = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(), **{k: d.get(k) for k in
             ("file", "reviewer", "action", "ai_label", "new_label", "field_changes", "comment")}}
    with LOCK, open(audit_path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=UI_DIR, **k)

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/results":
            return self._json(200, json.load(open(RESULTS)))
        if self.path == "/api/audit":
            rows = [json.loads(l) for l in open(AUDIT)] if os.path.exists(AUDIT) else []
            return self._json(200, rows)
        if self.path.startswith("/scan/"):
            name = os.path.basename(self.path)
            p = os.path.join(ROOT, "data", "scan", name)
            if os.path.exists(p):
                data = open(p, "rb").read()
                self.send_response(200); self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data))); self.end_headers(); return self.wfile.write(data)
            return self._json(404, {"error": "not found"})
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/decisions":
            return self._json(404, {"error": "not found"})
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            return self._json(201, record_decision(d))
        except (ValueError, json.JSONDecodeError) as e:
            return self._json(400, {"error": str(e)})


if __name__ == "__main__":
    port = int(os.environ.get("DATABRICKS_APP_PORT", os.environ.get("PORT", 8000)))
    print(f"Review app on http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
