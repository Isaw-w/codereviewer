"""How many expert criteria are compound, and what the splits look like. No API calls.

    python3 rubric_checks/3_compound_random_rubrics/analyze.py
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(HERE / "results.jsonl")]
ok = [r for r in rows if r.get("compound") is not None]
print(f"results {len(rows)} | usable {len(ok)} | errors/refusals/unparsed {len(rows) - len(ok)}")
comp = [r for r in ok if r["compound"]]
n = len(ok)
print(f"compound: {len(comp)} of {n} ({len(comp)/n:.1%})")
pos = [r for r in ok if r["weight"] > 0]; neg = [r for r in ok if r["weight"] < 0]
print(f"  positive weight: {sum(r['compound'] for r in pos)} of {len(pos)} | negative weight: {sum(r['compound'] for r in neg)} of {len(neg)}")
print("  parts per compound criterion:", dict(sorted(Counter(len(r["parts"]) for r in comp).items())))
by_case = Counter(r["task_id"] for r in comp)
print(f"  cases with at least one compound criterion: {len(by_case)} of {len({r['task_id'] for r in ok})}; most in one case: {by_case.most_common(1)}")
print("  by dimension:", dict(Counter(r["dimension"] for r in comp)))
parts_pos = sum(len(r["parts"]) for r in comp if r["weight"] > 0)
print(f"\nstep 2 would judge {parts_pos} new parts (positive-weight criteria) x 13 models = {parts_pos * 13} calls")
tok_in = sum(r.get("in_tokens", 0) for r in ok); tok_out = sum(r.get("out_tokens", 0) for r in ok)
print(f"tokens in {tok_in:,}, out {tok_out:,} | cost at $4/$20 per MTok: ${tok_in*4e-6 + tok_out*20e-6:.2f} | models {sorted({r.get('model') for r in ok})}")

out = [f"# Compound criteria and their splits ({len(comp)} of {n})\n"]
for r in sorted(comp, key=lambda r: (r["task_id"], -r["weight"])):
    out.append(f"\n**{r['task_id']}** ({r['weight']:+d}, {r['dimension']}) {' '.join(r['criterion'].split())}")
    out += [f"  - {p}" for p in r["parts"]]
(HERE / "splits.md").write_text("\n".join(out) + "\n")
print("wrote splits.md")
