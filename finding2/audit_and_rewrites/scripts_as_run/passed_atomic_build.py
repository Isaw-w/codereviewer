"""List the 2,099 atomic rubrics Claude Opus 4.6 passes after GPT-6 Luna's split of all rubrics (the mirror of
failed_atomic.json), for the audit of passes. Writes passed_atomic.json: i, case, id, parent, weight, split, was, text, version.
    python3 -I passed_atomic_build.py"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
I = json.load((HERE / "split_each" / "luna_v2_items.json").open())
J = {}
for r in map(json.loads, (HERE / "judgements" / "opus46.jsonl").open()):
    if "error" not in r and r["k"] == 0 and r["version"] in ("original", "split_luna", "split_luna_pass"): J[(r["version"], r["case"], r["id"])] = r
rows = []
for it in I:
    if not it["ok"]: continue
    v = ("split_luna" if it["was"] == "fail" else "split_luna_pass") if it["split"] else "original"
    r = J[(v, it["case"], it["id"])]
    rows.append({"i": len(rows), "case": it["case"], "id": it["id"], "parent": it["parent"], "weight": r["weight"], "split": it["split"], "was": it["was"], "text": r["rubric"], "version": v})
json.dump(rows, (HERE / "passed_atomic.json").open("w"), indent=1, ensure_ascii=False)
print(len(rows), "passed atomic rubrics")
