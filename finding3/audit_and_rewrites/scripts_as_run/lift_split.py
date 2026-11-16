"""Score lift for Claude Opus 4.6 after GPT-6 Luna's per-rubric split of all 2,254 human-written rubrics (the 711 it failed
and the 1,543 it passed): as judged (a split rubric earns the weight of its credited parts), with the clearly wrong
refusals credited, and with the refusals we think unreasonable credited as well. Labels: evidence_review.json for the
555 failed rubrics Luna left unchanged, evidence_review_split.json for the failed parts of failed rubrics,
evidence_review_split_pass.json for the refused parts of passed rubrics, all13_sorted.json (rubrics all 13 models fail)
for failed rubrics and their parts. Adds the key "split" to lift.json. No API calls.

    python3 -I lift_split.py
"""
import contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A
P = {(o["case"], o["id"]): o for tag in ("luna_v2", "luna_v2_pass") for o in json.load((HERE / "split_each" / f"{tag}_parsed.json").open()) if o["kind"] != "unchanged"}
J = {(r["case"], r["id"]): r for r in map(json.loads, (HERE / "judgements" / "opus46.jsonl").open())
     if "error" not in r and r["k"] == 0 and r["version"] in ("split_luna", "split_luna_pass")}
O = A.J["opus46"]["original"]; B = set(A.B)
EV = {(e["case"], e["id"]): e for e in json.load((HERE / "evidence_review.json").open()) if e["status"] == "clear" and (e["case"], e["id"]) not in P}
EVS = {(e["case"], e["id"]): e for f in ("evidence_review_split.json", "evidence_review_split_pass.json") for e in json.load((HERE / f).open())}
SELF = "LRMEWHNSP"   # S and P: two clear types that first appear among the refused parts of passed rubrics
# every scored item after the split: (case, key, weight, credited, labels-key, version, parent)
ITEMS = []
for k, r in O.items():
    if k in P:
        for q in P[k]["parts"]:
            ITEMS.append({"case": k[0], "id": q["id"], "parent": k[1], "w": abs(q["weight"]), "ok": bool(A.credit(J[(k[0], q["id"])])), "split": True, "was": "pass" if A.credit(r) else "fail"})
    else:
        ITEMS.append({"case": k[0], "id": k[1], "parent": k[1], "w": abs(r["weight"]), "ok": bool(A.credit(r)), "split": False, "was": "pass" if A.credit(r) else "fail"})
for it in ITEMS:
    k = (it["case"], it["id"]); lab = (EVS if it["split"] else EV).get(k)
    it["type"] = lab["pattern"] if lab and not it["ok"] else ""
    it["b"] = (not it["ok"]) and (it["case"], it["parent"]) in B


def score(tiers):
    per = {c: [0.0, 0.0] for c in A.CASES}
    for it in ITEMS:
        got = it["ok"] or ("clear" in tiers and it["type"] in SELF and it["type"]) or ("xfc" in tiers and it["type"] in "XFC" and it["type"]) or ("b" in tiers and it["b"])
        per[it["case"]][0] += it["w"] * bool(got); per[it["case"]][1] += it["w"]
    return {c: 100 * g / t for c, (g, t) in per.items()}


vec = lambda d: [d[c] for c in A.CASES]; diff = lambda a, b: [a[c] - b[c] for c in A.CASES]
base0 = A.per_case("opus46", "original", set()); base = score(()); c = score(("clear",)); j1 = score(("clear", "xfc")); j2 = score(("clear", "xfc", "b"))
fail = [it for it in ITEMS if not it["ok"]]
n = lambda f: sum(1 for it in fail if f(it))
res = {"human_written": A.ci(vec(base0)), "base": A.ci(vec(base)), "rewrite_gain": A.ci(diff(base, base0)),
       "items": len(ITEMS), "refusals_left": {"all": len(fail), "unchanged_rubrics": n(lambda i: not i["split"]), "parts": n(lambda i: i["split"]),
                                             "parts_of_failed_rubrics": n(lambda i: i["split"] and i["was"] == "fail"), "parts_of_passed_rubrics": n(lambda i: i["split"] and i["was"] == "pass")},
       "clear": {"rubrics": n(lambda i: i["type"] and i["type"] in SELF), "by_type": {t: n(lambda i, t=t: i["type"] == t) for t in SELF if n(lambda i, t=t: i["type"] == t)},
                 "of_which_parts": n(lambda i: i["split"] and i["type"] and i["type"] in SELF), "score": A.ci(vec(c)), "gain": A.ci(diff(c, base))},
       "judged_shown_in_reasoning": {"rubrics": {t: n(lambda i, t=t: i["type"] == t) for t in "XFC"}, "score": A.ci(vec(j1)), "gain": A.ci(diff(j1, c))},
       "judged_rubric_vs_case": {"rubrics": n(lambda i: i["b"] and not i["type"]), "score": A.ci(vec(j2)), "gain": A.ci(diff(j2, j1))},
       "judged_gain": A.ci(diff(j2, c)), "total_gain_vs_human_written": A.ci(diff(j2, base0)), "final": A.ci(vec(j2)),
       "neither": n(lambda i: not i["type"] and not i["b"])}
L = json.load((HERE / "lift.json").open()); L["split"] = res
json.dump(L, (HERE / "lift.json").open("w"), indent=1)
json.dump(ITEMS, (HERE / "split_each" / "luna_v2_items.json").open("w"))
print(json.dumps(res, indent=1))
