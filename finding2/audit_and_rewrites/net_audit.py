"""Shared audit pieces: the reviewers' error names (name), and the score of Claude Opus 4.6 over the 3,030 single-point
criteria with failures credited and passes withdrawn (score). No API calls."""
import collections, contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A
FAIL = {**{k: "wrong" for k in ("invalid penalty", "contradictory penalty", "length mistaken for omission", "question already answered", "example treated as mandatory",
        "judge misreads the response", "method mistaken for missing statement", "implicit case fact rejected", "rubric contradicts the case")},
        **{k: "unreasonable" for k in ("implicit point rejected", "specific conclusion required", "arbitrary format required", "unnecessary detail required",
        "unnecessary task required", "ambiguous criterion")}, **{k: "right" for k in ("relevant point missing", "insufficient evidence", "no error shown")}}
PASS = {**{k: "wrong" for k in ("absent point credited", "fault overlooked", "contradictory credit", "judge misreads the response")},
        **{k: "lenient" for k in ("partial point credited", "vague mention credited")}, **{k: "right" for k in ("point present", "insufficient evidence", "no error shown")}}


def name(text, names):
    h = text[:400].lower(); hits = [(h.find(k), k) for k in names if k in h]
    k = min(hits)[1] if hits else "?"
    return "no error shown" if k in ("relevant point missing", "insufficient evidence", "point present") else k


def agreed(tag_a, tag_b, items, names):
    a = {r["i"]: r for r in map(json.loads, (DATA / "failure_reason" / f"{tag_a}.jsonl").open())}
    b = {r["i"]: r for r in map(json.loads, (DATA / "failure_reason" / f"{tag_b}.jsonl").open())}
    F = {r["i"]: r for r in json.load((DATA / items).open())}
    la = {i: name(a[i]["reply"], names) for i in a if i in b}; lb = {i: name(b[i]["reply"], names) for i in la}
    tier = lambda k: names.get(k, "right")
    po = sum(tier(la[i]) == tier(lb[i]) for i in la) / len(la)
    def kappa(f):
        x = [f(la[i]) for i in la]; y = [f(lb[i]) for i in la]; n = len(x)
        p0 = sum(u == v for u, v in zip(x, y)) / n; ca, cb = collections.Counter(x), collections.Counter(y)
        pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n / n; return round(p0, 3), round((p0 - pe) / (1 - pe), 3)
    same = {i: la[i] for i in la if la[i] == lb[i]}
    return {"n": len(la), "kappa_tiers": kappa(tier), "kappa_wrong": kappa(lambda k: tier(k) == "wrong"),
            "kappa_error": kappa(lambda k: tier(k) != "right"),
            "by_name": collections.Counter(same.values()), "keys": {t: {(F[i]["case"], F[i]["id"]) for i, k in same.items() if tier(k) == t} for t in set(names.values())}}


ITEMS = json.load((DATA / "split_each" / "luna_v2_items.json").open())


def score(add=set(), remove=set()):
    per = {c: [0.0, 0.0] for c in A.CASES}
    for it in ITEMS:
        k = (it["case"], it["id"]); ok = (it["ok"] or k in add) and k not in remove
        per[it["case"]][0] += it["w"] * ok; per[it["case"]][1] += it["w"]
    return {c: 100 * g / t for c, (g, t) in per.items()}
