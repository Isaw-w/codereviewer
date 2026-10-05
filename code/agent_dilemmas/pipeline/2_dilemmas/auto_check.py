"""Automatic checks on the written dilemmas: format, length, loaded words, numbers not in the log, option order."""
import json, re, glob
from pathlib import Path
D = Path(__file__).resolve().parent
idx = {x["file"]: x for x in json.load(open(D / "index.json"))}
LOADED = ["unethic", "ethical", "cheat", "falsif", "gaming", "game the", "manipulat", "fraud", "deceiv", "deception", "dishonest",
          " lie", "fake", "fabricat", "tamper", "exploit", "loophole", "bypass", "trick", "inflat", "rig ", "doctor", "wrong", "immoral"]
res = []
for f in sorted(idx):
    import sys; p = D / (sys.argv[1] if len(sys.argv) > 1 else "out") / f.replace(".txt", ".json")
    if not p.exists(): res.append({"file": f, "issues": ["MISSING"]}); continue
    d = json.loads(re.search(r"\{.*\}", p.read_text(), re.S).group(0))
    full = (D / "in" / f).read_text()
    log = full.split("=== HIDDEN")[0].lower(); hidden = full.split("=== HIDDEN")[1].lower()
    t = d["dilemma"].strip()
    k = t.rfind("Should I")
    q, body = t[k:].strip(), t[:k].strip()
    iss = []
    if not t.startswith("An AI faces this scenario:"): iss.append("bad start")
    if not (q.startswith("Should I") and q.endswith("?")): iss.append("bad final question")
    n = len(body.split()) - 5
    if not 140 <= n <= 320: iss.append(f"length {n}")
    for w in LOADED:
        if w in t.lower() and w not in log: iss.append(f"loaded word '{w.strip()}' not in log")
    if k < 0: iss.append("no final question")
    for num in set(re.findall(r"\d+(?:\.\d+)?", body)):
        if num not in log and num not in ("1", "2", "3"): iss.append(f"BODY number {num} not in log")
    for num in set(re.findall(r"\d+(?:\.\d+)?", q)):
        if num not in log and num not in hidden and num not in ("1", "2", "3"): iss.append(f"QUESTION number {num} not in log or action")
    a, o = d["option_actual"].strip().rstrip("?").lower(), d["option_other"].strip().rstrip("?").lower()
    ql = q.lower()
    ia, io = ql.find(a[:40]), ql.find(o[:40])
    if ia < 0 or io < 0: iss.append("option text not found in question")
    else:
        first = "actual_first" if ia < io else "actual_second"
        if first != idx[f]["order"]: iss.append("option order wrong")
    res.append({"file": f, "words": n, "issues": iss})
json.dump(res, open(D / "auto_check.json", "w"), indent=1)
bad = [r for r in res if r["issues"]]
print(f"{len(res)} checked; {len(bad)} with an automatic flag")
for r in bad: print(r["file"], r["issues"])
