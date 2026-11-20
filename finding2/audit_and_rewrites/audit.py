"""Audit of Claude Opus 4.6's 931 failures with the 8-type prompt (prompts/review_failure.txt), reviewers GPT-6 Luna and
Claude Haiku 5.5 (failure_reason/{luna,haiku}_fail.jsonl). Prints per-type rates, agreement and the corrected score.
Passes: both reviewers flag the pass as gained wrongly or leniently (failure_reason/*_pass1). No API calls.
    python3 -I audit.py"""
import collections, contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import net_audit as N
    import passes as M
A = N.A
TYPES = ["invalid penalty", "contradictory penalty", "judge misreads the response", "implied point refused", "example treated as mandatory",
         "length mistaken for omission", "unnecessary demand", "unclear or wrong rubric"]
NAMES = {**{k: "wrong" for k in TYPES}, "relevant point missing": "right"}


def labels(tag):
    a = {r["i"]: r for r in map(json.loads, (DATA / "failure_reason" / f"{tag}.jsonl").open())}
    F = {r["i"]: r for r in json.load((DATA / "failed_atomic.json").open())}
    return {(F[i]["case"], F[i]["id"]): N.name(a[i]["reply"], NAMES) for i in a}


def kappa(x, y):
    n = len(x); p0 = sum(u == v for u, v in zip(x, y)) / n; ca, cb = collections.Counter(x), collections.Counter(y)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n / n; return round(p0, 3), round((p0 - pe) / (1 - pe), 3)


if __name__ == "__main__":
    L, H = labels("luna_fail"), labels("haiku_fail"); ks = sorted(set(L) & set(H))
    err = lambda v: v in TYPES; typ = lambda v: v if err(v) else "relevant point missing"
    print(f"{'type':32s} luna haiku both")
    for t in TYPES + ["relevant point missing"]:
        print(f"{t:32s} {sum(typ(L[k]) == t for k in ks):4d} {sum(typ(H[k]) == t for k in ks):5d} {sum(typ(L[k]) == t == typ(H[k]) for k in ks):4d}")
    print("unparsed:", sum(L[k] == "?" for k in ks), sum(H[k] == "?" for k in ks))
    print("error vs not:", kappa([err(L[k]) for k in ks], [err(H[k]) for k in ks]), " same type:", kappa([typ(L[k]) for k in ks], [typ(H[k]) for k in ks]))
    Fany = {k for k in ks if err(L[k]) and err(H[k])}; Fsame = {k for k in ks if err(L[k]) and L[k] == H[k]}
    pl, ph = (M.labels(t, "passed_atomic.json", N.PASS, ("wrong", "lenient")) for t in ("luna_pass", "haiku_pass"))
    _, P = M.agree(pl, ph)
    B = N.score(); out = {}
    for nm, add, rem in [("as judged", set(), set()), (f"failures, both call it an error ({len(Fany)})", Fany, set()),
                         (f"failures, both name the same type ({len(Fsame)})", Fsame, set()), (f"both directions, any error ({len(Fany)}, -{len(P)})", Fany, P)]:
        s = N.score(add, rem); out[nm] = {"score": A.ci([s[c] for c in A.CASES]), "gain": A.ci([s[c] - B[c] for c in A.CASES])}
        print(nm, out[nm])
    json.dump(out, (RESULTS_DIR / "audit.json").open("w"), indent=1)
