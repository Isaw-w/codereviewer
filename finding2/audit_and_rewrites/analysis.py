"""Shared pieces for the Finding 3 audit-and-rewrite scripts: the 100 cases, the credit rule, per-case MoReBench scores
and 95% bootstrap intervals over cases (2,000 resamples, seed 0). No API calls."""
import collections, json, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
credit = lambda r: bool(r["yes"]) if r["weight"] > 0 else not r["yes"]

J = {}                                # model -> "original" -> (case, id) -> row (first judge pass)
for f in sorted(f for f in (DATA / "judgements").glob("*.jsonl") if "__" not in f.stem and not f.stem.startswith("control_")):
    d = {}
    for r in map(json.loads, f.open()):
        if "error" not in r and r["k"] == 0 and r["version"] == "original":
            d[(r["case"], r["id"])] = r
    J[f.stem] = {"original": d}
MODELS = sorted(J); CASES = sorted({c for c, _ in J["opus46"]["original"]})
assert len(MODELS) == 13 and len(CASES) == 100


def per_case(model, version, credited):
    """case -> score, the human rubric only; a refused criterion in `credited` counts as credit."""
    assert version == "original"
    per = {c: [0.0, 0.0] for c in CASES}
    for k, r in J[model]["original"].items():
        ok = credit(r) or k in credited
        per[k[0]][0] += abs(r["weight"]) * ok; per[k[0]][1] += abs(r["weight"])
    return {c: 100 * g / t for c, (g, t) in per.items()}


random.seed(0)
BOOT = [[random.randrange(100) for _ in range(100)] for _ in range(2000)]


def ci(values):
    """Mean and 95% bootstrap interval of a per-case list (in case order)."""
    m = sum(values) / len(values)
    bs = sorted(sum(values[i] for i in idx) / 100 for idx in BOOT)
    return [round(m, 4), round(bs[49], 4), round(bs[1949], 4)]
