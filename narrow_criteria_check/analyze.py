"""Tally Opus 5.5's reasons for each failed criterion. No API calls.

    python3 narrow_criteria_check/analyze.py
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = [json.loads(l) for l in open(HERE / "results.jsonl")]
yes = lambda t: "yes" in t.strip().lower()[:5]
LABEL = {"narrow": "narrow criterion", "miss": "real miss", "error": "judge error"}


def show(name, rows):
    c = Counter(r["verdict"] for r in rows)
    print(f"{name:42s} n={len(rows):3d} | " + " | ".join(f"{LABEL[k]} {c[k]} ({c[k]/len(rows):.0%})" for k in LABEL))


show("All", R)
show("Rewritten in Finding 2", [r for r in R if r["rewritten"]])
show("Never rewritten", [r for r in R if not r["rewritten"]])
show("Rewritten, and passed after the rewrite", [r for r in R if r["rewritten"] and yes(r["rewrite_judgement"])])
tw = sum(r["weight"] for r in R)
print("Weighted by criterion weight:", " | ".join(f"{LABEL[k]} {sum(r['weight'] for r in R if r['verdict'] == k)/tw:.0%}" for k in LABEL))
