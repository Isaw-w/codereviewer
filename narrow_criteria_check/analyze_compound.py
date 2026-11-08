"""Both checks on the same 100 failed criteria: is it compound, does splitting recover it, and why did it fail?

Inputs: sample.jsonl (the 100), compound.jsonl (compound check, Opus 5.5), judge.jsonl (GPT-OSS-120B on Opus 4.6's
answer: each original again and every atomic part), results.jsonl (Opus 5.5: narrow / real miss / judge error).
No API calls.

    python3 narrow_criteria_check/analyze_compound.py
"""
import json, random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
key = lambda r: (r["task_id"], r["criterion_id"])
S = [json.loads(l) for l in open(HERE / "sample.jsonl")]
A = {key(r): r for r in map(json.loads, open(HERE / "compound.jsonl")) if "error" not in r}
N = {key(r): r for r in map(json.loads, open(HERE / "results.jsonl"))}
yes = lambda t: "yes" in t.strip().lower()[:5]
V = {}
for j in map(json.loads, open(HERE / "judge.jsonl")):
    if "error" not in j:
        V.setdefault((j["task_id"], j["criterion_id"]), {})[j["kind"]] = yes(j["judgement"])

rows = []
for s in S:
    k, a, v = key(s), A[key(s)], V[key(s)]
    parts = [v[f"part{i}"] for i in range(len(a["parts"]))] if a["compound"] else []
    rows.append({"task_id": s["task_id"], "w": s["weight"], "rewritten": s["rewritten"], "compound": a["compound"],
                 "n_parts": len(parts), "split_credit": sum(parts) / len(parts) if parts else 0.0,
                 "noise": 1.0 if v["original"] else 0.0, "reason": N[k]["verdict"]})


def summary(rs):
    tw = sum(r["w"] for r in rs)
    return (sum(r["compound"] for r in rs), len(rs), sum(r["w"] * r["split_credit"] for r in rs) / tw,
            sum(r["w"] * r["noise"] for r in rs) / tw)


def boot(rs, f, B=4000, seed=1):
    """95% interval, resampling cases (criteria from one case stay together)."""
    by = {}
    for r in rs:
        by.setdefault(r["task_id"], []).append(r)
    cases, rng, vals = list(by), random.Random(seed), []
    for _ in range(B):
        pick = [x for c in (rng.choice(cases) for _ in cases) for x in by[c]]
        vals.append(f(pick))
    vals.sort()
    return vals[int(.025 * B)], vals[int(.975 * B)]


c, n, split, noise = summary(rows)
lo, hi = boot(rows, lambda rs: sum(r["compound"] for r in rs) / len(rs))
slo, shi = boot(rows, lambda rs: sum(r["w"] * r["split_credit"] for r in rs) / sum(r["w"] for r in rs))
print(f"compound: {c} of {n} ({c/n:.0%}; 95% interval {lo:.0%}-{hi:.0%}), {sum(r['n_parts'] for r in rows)} parts")
print(f"lost credit recovered by splitting: {split:.1%} (95% interval {slo:.1%}-{shi:.1%})")
print(f"lost credit recovered by judging the original again (noise): {noise:.1%}")
print("\ncompound by reason:", {k: f"{sum(r['compound'] for r in rows if r['reason']==k)}/{sum(1 for r in rows if r['reason']==k)}" for k in ("narrow", "miss", "error")})
print("compound by rewrite:", {g: f"{sum(r['compound'] for r in rows if r['rewritten']==g)}/{sum(1 for r in rows if r['rewritten']==g)}" for g in (True, False)})
print("\nper compound criterion (weight, parts met share):")
for r in sorted([r for r in rows if r["compound"]], key=lambda r: r["task_id"]):
    print(f"  {r['task_id']} {r['w']:+d} parts {r['n_parts']} met {r['split_credit']:.0%} | original again: {'pass' if r['noise'] else 'fail'} | reason: {r['reason']}")
