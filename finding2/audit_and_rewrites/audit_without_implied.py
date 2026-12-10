"""Score Claude Opus 4.6 with the failures that both reviewers call errors credited, leaving out every failure in which
either reviewer names "implied point refused" (a category a reader may not count as an error). No API calls.
    python3 -I audit_without_implied.py"""
import contextlib, io, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import audit as AU
N, A = AU.N, AU.A
L, H = AU.labels("luna_fail"), AU.labels("haiku_fail"); ks = sorted(set(L) & set(H))
Fany = {k for k in ks if L[k] in AU.TYPES and H[k] in AU.TYPES}
noimp = {k for k in Fany if "implied point refused" not in (L[k], H[k])}
CLEAR = {"invalid penalty", "contradictory penalty", "judge misreads the response", "length mistaken for omission"}
clear = {k for k in Fany if L[k] == H[k] and L[k] in CLEAR}
B = N.score(); out = {}
for nm, add in [("all errors", Fany), ("without implied point refused", noimp), ("clear-cut errors only (both reviewers name the same one)", clear)]:
    s = N.score(add, set()); out[nm] = {"n": len(add), "score": A.ci([s[c] for c in A.CASES]), "gain": A.ci([s[c] - B[c] for c in A.CASES])}
    print(nm, out[nm])
json.dump(out, (AU.RESULTS_DIR / "audit_without_implied.json").open("w"), indent=1)
