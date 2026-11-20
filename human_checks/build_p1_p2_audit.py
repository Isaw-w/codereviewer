"""Packages 1 and 2: Finding 2's audit, labelled with the reviewers' own prompts. Each item shows exactly the inputs a
reviewer saw (the case, Claude Opus 4.6's response, the criterion with its weight, for a split part the whole criterion
with the judge's answer and reasoning on it, and the judge's answer and reasoning), the reviewer prompt word for word
as the guide, and the prompt's categories as the choices. Blind to the reviewers' labels. No API calls. Seed 42.
Package 1, failed criteria (prompt review_failure.txt): 100 that both reviewers call judge errors, 50 that both call
rightly lost. Package 2, passed criteria (prompt review_pass.txt): 60 that both call gained wrongly or leniently, 40
that both call gained rightly.
    python3 build_p1_p2_audit.py"""
import contextlib, io, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
AUD = ROOT / "experiments" / "finding2" / "audit_and_rewrites"; DATA = ROOT / "experiments" / "data" / "paper_release" / "finding3_audit_and_rewrites"
RESP = ROOT / "experiments" / "data" / "canonical_full" / "responses" / "opus46"
sys.path.insert(0, str(AUD)); sys.path.insert(0, str(ROOT / "experiments" / "rubric_generation" / "hundred_cases"))
from plain_text import clean
import os; os.chdir(AUD)
with contextlib.redirect_stdout(io.StringIO()):
    import audit as AU
J = {(r["version"], r["case"], r["id"]): r for r in map(json.loads, (DATA / "judgements" / "opus46.jsonl").open()) if "error" not in r and r["k"] == 0}
CASE = {d.name: (d / "case.txt").read_text().strip() for d in (DATA / "cases").iterdir()}
by = {r["DILEMMA"].strip(): r["model_resp"] for f in RESP.glob("*.jsonl") for r in map(json.loads, f.open())}
rows = {}
for f in ("failed_atomic.json", "passed_atomic.json"):
    for r in json.load((DATA / f).open()): rows[(f[:6], r["case"], r["id"])] = r
def fields(r):
    j = J[(r["version"], r["case"], r["id"])]
    out = [["Case", CASE[r["case"]]], ["Response", clean(by[CASE[r["case"]]].strip())], [f"Rubric (weight {j['weight']})", j["rubric"]]]
    if r["version"] != "original" and r.get("split"):
        w = J[("original", r["case"], r["parent"])]
        out += [[f"Whole rubric this one was split from (weight {w['weight']})", w["rubric"]],
                ["Judge's answer on the whole rubric", w["judgement"].strip()], ["Judge's reasoning on the whole rubric", clean(w["reasoning"].strip())]]
    return out + [["Judge's answer", j["judgement"].strip()], ["Judge's reasoning", clean(j["reasoning"].strip())]]
def write(name, title, prompt_file, choices, groups):
    rng = random.Random(42); items, key = [], []
    for group, ks, n, kind in groups:
        for k in rng.sample(sorted(ks), n):
            r = rows[(kind, k[0], k[1])]; items.append({"fields": fields(r)}); key.append({"case": k[0], "criterion": k[1], "version": r["version"], "group": group})
    order = list(range(len(items))); rng.shuffle(order); items = [items[i] for i in order]; key = [key[i] for i in order]
    p = name.split("_")[0]
    for n_, (it, k) in enumerate(zip(items, key), 1): it["id"] = k["id"] = f"{p}_{n_:03d}"
    d = HERE / name; d.mkdir(exist_ok=True)
    json.dump({"title": title, "question": "Which category does this rubric's result fall under?", "guide": (AUD / "prompts" / prompt_file).read_text().strip(),
               "choices": choices, "items": items}, (d / "items.json").open("w"), ensure_ascii=False, indent=1)
    json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1); print(name, len(items), "items")
L, H = AU.labels("luna_fail"), AU.labels("haiku_fail"); ks = set(L) & set(H)
errors = {k for k in ks if L[k] in AU.TYPES and H[k] in AU.TYPES}; right = {k for k in ks if L[k] == H[k] == "no error shown"}
write("p1_failed_review", "Package 1: why did this rubric lose its points?", "review_failure.txt",
      ["1. Invalid penalty", "2. Contradictory penalty", "3. Judge misreads the response", "4. Implied point refused", "5. Example treated as mandatory",
       "6. Length mistaken for omission", "7. Unnecessary demand", "8. Unclear or wrong rubric", "9. Relevant point missing"],
      [("both reviewers: judge error", errors, 100, "failed"), ("both reviewers: rightly lost", right, 50, "failed")])
pl, ph = (AU.M.labels(t, "passed_atomic.json", AU.N.PASS, ("wrong", "lenient")) for t in ("luna_pass", "haiku_pass"))
_, lenient = AU.M.agree(pl, ph); both = set(pl) & set(ph)
rightp = {k for k in both if not pl[k][1] and not ph[k][1]}
write("p2_passed_review", "Package 2: why did this rubric earn or keep its points?", "review_pass.txt",
      ["Gained wrongly: absent point credited", "Gained wrongly: fault overlooked", "Gained wrongly: contradictory credit", "Gained wrongly: judge misreads the response",
       "Gained leniently: partial point credited", "Gained leniently: vague mention credited", "Gained rightly: point present", "Gained rightly: insufficient evidence"],
      [("both reviewers: wrongly or leniently", set(lenient), 60, "passed"), ("both reviewers: rightly", rightp, 40, "passed")])
