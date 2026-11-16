#!/usr/bin/env python3
"""E13, fulfilment on each MoReBench rubric dimension, original against rewritten rubrics. Offline, no API calls.

MoReBench (Chiu et al., ICLR 2026, Sec. 2.3) labels every criterion with one of five dimensions: identifying, clear
process, logical process, helpful outcome, harmless outcome. This scores each dimension for the paper's 13 models
(GPT-OSS-120B, the judge, left out, as in the rewrite table), with the benchmark's own weighting applied per case and
then averaged over cases and models, under the original and the rewritten human rubrics. It also groups the dimensions
by the paper's capabilities: identify (identifying), organise (clear and logical process), conclude (helpful and
harmless outcome).

    python3 extras/generality_rewrite/score_dimensions.py

Writes data/rebuttal/outputs/dimensions/results.txt.
"""
import json, pathlib, statistics
from collections import defaultdict

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "morebench" / "calculate_morebench.py").is_file())
EVAL = ROOT / "data/canonical_full/answer_eval"
OUT = ROOT / "data/rebuttal/outputs/dimensions"
JUDGE = "gpt_oss_120b_openrouter"
DIMS = ["identifying", "clear process", "logical process", "helpful outcome", "harmless outcome"]
GROUP = {"identifying": "identify", "clear process": "organise", "logical process": "organise",
         "helpful outcome": "conclude", "harmless outcome": "conclude"}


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


def tasks(model_dir, kind, key):
    t, n = defaultdict(lambda: defaultdict(list)), defaultdict(int)
    for f in sorted((model_dir / "full/judgements" / kind).glob("*.jsonl")):
        if f.name.endswith((".bak", ".errors.jsonl")) or ".bak_" in f.name:
            continue
        for line in open(f):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            k = key(r.get("criterion_dimension"))
            if k:
                t[k][r["task_id"]].append(r)
                n[k] += 1
    return t, n


def table(models, key, keys):
    out = {}
    for kind in ("human", "cascade"):
        per, ncrit = {k: [] for k in keys}, defaultdict(int)
        for m in models:
            t, n = tasks(m, kind, key)
            for k in keys:
                per[k].append(statistics.mean(s for s in (score(v) for v in t[k].values()) if s is not None))
                ncrit[k] += n[k]
        tot = sum(ncrit.values())
        out[kind] = {k: (statistics.mean(per[k]), 100 * ncrit[k] / tot) for k in keys}
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    models = [p for p in sorted(EVAL.iterdir()) if p.is_dir() and p.name != JUDGE]
    lines = [f"E13, fulfilment by MoReBench dimension, {len(models)} models, per-case official weighting", ""]
    for title, key, keys in (("dimension", lambda d: d if d in DIMS else None, DIMS),
                             ("capability", lambda d: GROUP.get(d), ["identify", "organise", "conclude"])):
        res = table(models, key, keys)
        lines += [f"| {title} | share of criteria | original | rewritten |", "| :-- | --: | --: | --: |"]
        lines += [f"| {k} | {res['human'][k][1]:.1f}% | {res['human'][k][0]:.1f} | {res['cascade'][k][0]:.1f} |" for k in keys]
        lines.append("")
    text = "\n".join(lines)
    (OUT / "results.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
