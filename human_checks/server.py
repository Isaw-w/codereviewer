"""Local labelling page for the human-check packages.
    python3 server.py            # http://127.0.0.1:8812
Each labeller has a separate set: a label is saved as <package>/labels/<labeller>/<item id>.json, without any time
stamp, and every save is also appended to <package>/labels/log.jsonl. key.json is never served. Standard library only."""
import json, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
HERE = Path(__file__).resolve().parent
PKGS = sorted(p.name for p in HERE.glob("p[0-9]_*") if (p / "items.json").exists())
SAFE = re.compile(r"^p\d_\d{3}$")
def folder(who): return re.sub(r"[^A-Za-z0-9_-]", "_", who.strip()[:80])


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, ctype="application/json; charset=utf-8"):
        data = data.encode() if isinstance(data, str) else data
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if parts == [""] or parts == ["index.html"]: return self.send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if parts == ["api", "packages"]:
            return self.send(200, json.dumps([{"name": p, "title": json.load((HERE / p / "items.json").open())["title"]} for p in PKGS]))
        if len(parts) == 3 and parts[0] == "api" and parts[1] in PKGS:
            if parts[2] == "items": return self.send(200, (HERE / parts[1] / "items.json").read_bytes())
            if parts[2] == "labels":
                who = folder(parse_qs(urlsplit(self.path).query).get("who", [""])[0])
                lab = HERE / parts[1] / "labels" / who
                return self.send(200, json.dumps({f.stem: json.loads(f.read_text()) for f in sorted(lab.glob("p*.json"))} if who and lab.exists() else {}))
        self.send(404, "{}")

    def do_PUT(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if len(parts) != 4 or parts[:1] != ["api"] or parts[1] not in PKGS or parts[2] != "labels" or not SAFE.match(parts[3]): return self.send(400, "{}")
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        choices = json.load((HERE / parts[1] / "items.json").open())["choices"]
        if body.get("choice") not in choices or not str(body.get("labeller", "")).strip(): return self.send(400, "{}")
        rec = {"item": parts[3], "choice": body["choice"], "note": str(body.get("note", ""))[:2000],
               "labeller": str(body["labeller"]).strip()[:80]}
        lab = HERE / parts[1] / "labels"; (lab / folder(rec["labeller"])).mkdir(parents=True, exist_ok=True)
        (lab / folder(rec["labeller"]) / f"{parts[3]}.json").write_text(json.dumps(rec, ensure_ascii=False))
        with (lab / "log.jsonl").open("a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.send(200, json.dumps(rec))

    def log_message(self, *a): pass


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8812), Handler).serve_forever()
