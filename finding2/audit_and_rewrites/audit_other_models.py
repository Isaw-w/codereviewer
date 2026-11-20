"""8-type audit (prompts/review_failure.txt) of the failed original rubrics of Claude Sonnet 4 and Gemma 3 4B, reviewers
GPT-6 Luna and Claude Haiku 5.5 (failure_reason/{luna,haiku}_fail_<model>.jsonl). A failure is credited when both reviewers
call it an error. Writes audit_other_models.json. No API calls.
    python3 -I audit_other_models.py"""
import contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import net_audit as N
    import audit as C
A = N.A


def labels(tag, model):
    a = {r["i"]: r for r in map(json.loads, (DATA / "failure_reason" / f"{tag}_{model}.jsonl").open())}
    F = {r["i"]: r for r in json.load((DATA / f"failed_{model}.json").open())}
    return {(F[i]["case"], F[i]["id"]): N.name(a[i]["reply"], C.NAMES) for i in a}


out = {}
for m in ("claude_sonnet4", "gemma3_4b_openrouter"):
    L, H = labels("luna_fail", m), labels("haiku_fail", m); ks = sorted(set(L) & set(H))
    err = lambda v: v in C.TYPES
    both = {k for k in ks if err(L[k]) and err(H[k])}
    base = A.per_case(m, "original", set()); fixed = A.per_case(m, "original", both)
    out[m] = {"n": len(ks), "both_error": len(both), "error_vs_not": C.kappa([err(L[k]) for k in ks], [err(H[k]) for k in ks]),
              "as_judged": A.ci([base[c] for c in A.CASES]), "credited": A.ci([fixed[c] for c in A.CASES]),
              "gain": A.ci([fixed[c] - base[c] for c in A.CASES])}
    print(m, out[m])
json.dump(out, (RESULTS_DIR / "audit_other_models.json").open("w"), indent=1)
