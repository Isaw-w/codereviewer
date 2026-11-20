"""Split the failures that both reviewers call errors (audit.py) by where the error lies: in the judge's reading of the
response, or in the rubric. Judge errors: contradictory penalty, judge misreads the response, implied point refused,
length mistaken for omission. Rubric errors: invalid penalty, unnecessary demand, unclear or wrong rubric. "Example treated
as mandatory" can be either, so a failure counts for one side only when both reviewers name a type from that side.
Prints counts and Claude Opus 4.6's score with each set credited. No API calls.
    python3 -I audit_by_source.py"""
import contextlib, io, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import audit as AU
N, A = AU.N, AU.A
JUDGE = {"contradictory penalty", "judge misreads the response", "implied point refused", "length mistaken for omission"}
RUBRIC = {"invalid penalty", "unnecessary demand", "unclear or wrong rubric"}
L, H = AU.labels("luna_fail"), AU.labels("haiku_fail"); ks = sorted(set(L) & set(H))
Fany = {k for k in ks if L[k] in AU.TYPES and H[k] in AU.TYPES}
J = {k for k in Fany if L[k] in JUDGE and H[k] in JUDGE}
R = {k for k in Fany if L[k] in RUBRIC and H[k] in RUBRIC}
M = Fany - J - R
B = N.score(); out = {}
for nm, add in [("as judged", set()), (f"all errors ({len(Fany)})", Fany), (f"judge errors ({len(J)})", J), (f"rubric errors ({len(R)})", R), (f"mixed or either ({len(M)})", M)]:
    s = N.score(add, set()); out[nm] = {"n": len(add), "score": A.ci([s[c] for c in A.CASES]), "gain": A.ci([s[c] - B[c] for c in A.CASES])}
    print(nm, out[nm])
json.dump(out, (AU.RESULTS_DIR / "audit_by_source.json").open("w"), indent=1)
