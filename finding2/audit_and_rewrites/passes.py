"""Passes the two reviewers flag: a pass counts as flagged when both reviewers (GPT-6 Luna, Claude Haiku 5.5) put it under
"Gained wrongly" or "Gained leniently" (prompts/review_pass.txt). labels() reads one reviewer, agree() compares the two. No API calls."""
import collections, contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import net_audit as N
A = N.A


def labels(tag, items, names, err):
    a = {r["i"]: r for r in map(json.loads, (DATA / "failure_reason" / f"{tag}.jsonl").open())}
    F = {r["i"]: r for r in json.load((DATA / items).open())}
    return {(F[i]["case"], F[i]["id"]): (N.name(a[i]["reply"], names), names.get(N.name(a[i]["reply"], names), "right") in err) for i in a}


def agree(la, lb):
    ks = [k for k in la if k in lb]; x = [la[k][1] for k in ks]; y = [lb[k][1] for k in ks]; n = len(ks)
    p0 = sum(u == v for u, v in zip(x, y)) / n; pa, pb = sum(x) / n, sum(y) / n; pe = pa * pb + (1 - pa) * (1 - pb)
    both = {k for k in ks if la[k][1] and lb[k][1]}
    return {"n": n, "a": sum(x), "b": sum(y), "both": len(both), "agree": round(p0, 3), "kappa": round((p0 - pe) / (1 - pe), 3)}, both
