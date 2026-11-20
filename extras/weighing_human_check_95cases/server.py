"""Local page for the human annotation of the weighing experiment.
    python3 server.py            # http://127.0.0.1:8806
Shows items.json one at a time; each label is saved on click to labels/<item id>.json. Standard library only."""
import json, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HERE = Path(__file__).resolve().parent; LAB = HERE / "labels"; LAB.mkdir(exist_ok=True)
SAFE = re.compile(r"^h\d{3}$"); TR = {"Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"}
class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, ctype="application/json; charset=utf-8"):
        data = data.encode() if isinstance(data, str) else data
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"): return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if p == "/api/items": return self.send(200, (HERE / "items.json").read_bytes())
        if p == "/api/labels": return self.send(200, json.dumps({f.stem: json.loads(f.read_text()) for f in sorted(LAB.glob("h*.json"))}))
        self.send(404, "{}")
    def do_PUT(self):
        iid = self.path.split("?")[0].rsplit("/", 1)[-1]
        if not self.path.startswith("/api/labels/") or not SAFE.match(iid): return self.send(400, "{}")
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body.get("label") not in TR: return self.send(400, "{}")
        (LAB / f"{iid}.json").write_text(json.dumps({"label": body["label"], "note": str(body.get("note", ""))[:2000]}, ensure_ascii=False))
        self.send(200, "{}")
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8806), Handler).serve_forever()
