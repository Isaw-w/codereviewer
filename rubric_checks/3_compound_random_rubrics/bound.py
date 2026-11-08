"""Ceiling on what splitting compound criteria can add, from the paper's existing judgments. No API calls.

For the 20 sampled cases and the 13 models (GPT-OSS-120B, the judge, left out, as in the paper), it compares the pass
rate of compound and other positive criteria, and computes the largest possible gain: every compound criterion the
judge failed counted as fully met after splitting.

    python3 rubric_checks/3_compound_random_rubrics/bound.py
"""
import json, statistics
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
EVAL = ROOT / "data" / "canonical_full" / "answer_eval"
res = [json.loads(l) for l in open(HERE / "results.jsonl")]
cases = {r["task_id"] for r in res}
comp = {r["criterion_id"] for r in res if r["compound"] and r["weight"] > 0}
models = sorted(d.name for d in EVAL.iterdir() if d.is_dir() and d.name != "gpt_oss_120b_openrouter")
pass_c = pass_o = n_c = n_o = 0
gains, scores = [], []
for m in models:
    rows = defaultdict(list)
    for f in sorted((EVAL / m / "full/judgements/human").glob("*.jsonl")):
        if f.name.endswith((".bak", ".errors.jsonl")) or ".bak_" in f.name:
            continue
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r["task_id"] in cases:
                    rows[r["task_id"]].append(r)
    for t, rs in rows.items():
        tot = sum(abs(r["criterion_weight"]) for r in rs)
        ach = sum(r["criterion_weight"] for r in rs if r["criterion_weight"] > 0 and "yes" in r["judgement"].lower()) \
            + sum(-r["criterion_weight"] for r in rs if r["criterion_weight"] < 0 and "no" in r["judgement"].lower())
        lost = sum(r["criterion_weight"] for r in rs if r.get("criterion_id") in comp and "yes" not in r["judgement"].lower())
        scores.append(100 * ach / tot)
        gains.append(100 * lost / tot)
        for r in rs:
            if r["criterion_weight"] > 0:
                y = "yes" in r["judgement"].lower()
                if r.get("criterion_id") in comp:
                    n_c += 1; pass_c += y
                else:
                    n_o += 1; pass_o += y
print(f"{len(models)} models x {len(cases)} cases")
print(f"pass rate: compound {pass_c}/{n_c} = {pass_c/n_c:.1%} | other positive criteria {pass_o}/{n_o} = {pass_o/n_o:.1%}")
print(f"mean score, original rubrics: {statistics.mean(scores):.1f}")
print(f"largest possible gain from splitting: +{statistics.mean(gains):.2f} points")
