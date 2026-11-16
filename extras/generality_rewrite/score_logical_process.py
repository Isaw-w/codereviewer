#!/usr/bin/env python3
"""E12, fulfilment on MoReBench's logical-process criteria. Offline, no API calls.

Finding 2 reports how often answers pass the criteria MoReBench labels "logical process" (weighing the considerations
and showing that the conclusion follows), under the original and the rewritten human rubrics. This recomputes that
figure for the paper's 13 models (GPT-OSS-120B, the judge, is left out, as in the rewrite table), with the benchmark's
own weighting applied per case and then averaged over cases and models. The same method reproduces the rewrite table's
overall means (70.90 and 89.27), which is printed as a check.

    python3 extras/generality_rewrite/score_logical_process.py

Writes data/rebuttal/outputs/logical_process/results.txt.
"""
import json, pathlib, statistics
from collections import defaultdict

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "morebench" / "calculate_morebench.py").is_file())
EVAL = ROOT / "data/canonical_full/answer_eval"
OUT = ROOT / "data/rebuttal/outputs/logical_process"
JUDGE = "gpt_oss_120b_openrouter"
RUBRICS = {"human": "original human rubric", "cascade": "rewritten human rubric"}


def score(rows):
    hi = ach = 0
    for r in rows:
        w, j = r["criterion_weight"], r["judgement"].strip().lower()
        hi += abs(w)
        if "yes" in j and w > 0:
            ach += w
        elif "no" in j and w < 0:
            ach -= w
    return 100 * ach / hi if hi else None


def by_task(model_dir, kind, dim=None):
    tasks, n_all, n_dim = defaultdict(list), 0, 0
    for f in sorted((model_dir / "full/judgements" / kind).glob("*.jsonl")):
        if f.name.endswith((".bak", ".errors.jsonl")) or ".bak_" in f.name:
            continue
        for line in open(f):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            n_all += 1
            if dim is None or r.get("criterion_dimension") == dim:
                n_dim += 1
                tasks[r.get("task_id")].append(r)
    return tasks, n_all, n_dim


def mean_over_tasks(tasks):
    vals = [s for s in (score(v) for v in tasks.values()) if s is not None]
    return statistics.mean(vals)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    models = [p for p in sorted(EVAL.iterdir()) if p.is_dir() and p.name != JUDGE]
    lines = ["E12, logical-process criteria (MoReBench label), 13 models, per-case official weighting", ""]
    for kind, label in RUBRICS.items():
        lp, overall, n_all, n_dim = [], [], 0, 0
        for m in models:
            t, a, d = by_task(m, kind, "logical process")
            lp.append(mean_over_tasks(t))
            n_all += a
            n_dim += d
            overall.append(mean_over_tasks(by_task(m, kind)[0]))
        lines.append(f"{label}: logical process {statistics.mean(lp):.1f}  (overall {statistics.mean(overall):.2f}; "
                     f"logical-process criteria {100 * n_dim / n_all:.1f}% of all)")
    text = "\n".join(lines) + "\n"
    (OUT / "results.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
