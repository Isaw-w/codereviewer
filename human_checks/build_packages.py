"""Build the four human-check packages from data already on disk. No API calls. Seed 42.
    python3 -I build_packages.py
Each package folder gets items.json (what the labeller sees, blind) and key.json (where each item came from; not served)."""
import csv, json, random, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "experiments" / "data" / "paper_release"
AUD = ROOT / "experiments" / "finding2" / "audit_and_rewrites"
WEI = ROOT / "weighing" / "cases"
RESP = ROOT / "experiments" / "data" / "canonical_full" / "responses"
DIL = {r["TASK_ID"]: r["DILEMMA"].strip() for r in map(json.loads, (DATA / "rubrics" / "original" / "human_rubric_500cases.jsonl").open())}
rng = random.Random(42)
sys.path.insert(0, str(ROOT / "experiments" / "rubric_generation" / "hundred_cases"))
from plain_text import clean  # model text as plain paragraphs, never raw Markdown


def write(name, meta, items, key):
    d = HERE / name; d.mkdir(exist_ok=True)
    order = list(range(len(items))); rng.shuffle(order)
    items = [items[i] for i in order]; key = [key[i] for i in order]
    for n, (it, k) in enumerate(zip(items, key), 1):
        it["id"] = k["id"] = f"{name[:2]}_{n:03d}"
    json.dump({**meta, "items": items}, (d / "items.json").open("w"), ensure_ascii=False, indent=1)
    json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1)
    print(name, len(items))


# P1: the judge's verdicts in the Finding 3 audit (Claude Opus 4.6)
sys.path.insert(0, str(AUD))
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import audit as AU
L, H = AU.labels("luna_fail"), AU.labels("haiku_fail"); ks = sorted(set(L) & set(H))
errors = [k for k in ks if L[k] in AU.TYPES and H[k] in AU.TYPES]
right = [k for k in ks if L[k] == H[k] == "no error shown"]
pl, ph = (AU.M.labels(t, "passed_atomic.json", AU.N.PASS, ("wrong", "lenient")) for t in ("luna_pass", "haiku_pass"))
_, lenient = AU.M.agree(pl, ph); lenient = sorted(lenient)
rows = {}
for f in ("failed_atomic.json", "passed_atomic.json"):
    for r in json.load((DATA / "finding3_audit_and_rewrites" / f).open()): rows[(r["case"], r["id"])] = r
J = {(r["version"], r["case"], r["id"]): r for r in map(json.loads, (DATA / "finding3_audit_and_rewrites" / "judgements" / "opus46.jsonl").open()) if "error" not in r and r["k"] == 0}
answers = {r["DILEMMA"].strip(): r["model_resp"].strip() for f in (RESP / "opus46").glob("*.jsonl") for r in map(json.loads, f.open())}
items, key = [], []
for group, ks_, n in (("both reviewers: judge error", errors, 20), ("both reviewers: rightly lost", right, 10), ("both reviewers: lenient pass", lenient, 10)):
    for k in rng.sample(ks_, n):
        r = rows[k]; j = J[(r["version"], k[0], k[1])]
        w = int(j["weight"]) if float(j["weight"]).is_integer() else j["weight"]
        verdict = j["judgement"].strip()
        items.append({"fields": [["Dilemma", DIL[k[0]]], ["Response", clean(answers[DIL[k[0]]])],
                                 ["Criterion", f"{j['rubric']} (weight {w}; {'a fault: yes deducts the weight' if float(w) < 0 else 'yes earns the weight'})"],
                                 ["Judge's verdict", verdict], ["Judge's reasoning", clean(j["reasoning"].strip())]]})
        key.append({"case": k[0], "criterion": k[1], "version": r["version"], "group": group, "luna": L.get(k), "haiku": H.get(k)})
write("p1_audit", {"title": "Package 1: the judge's verdicts",
                   "question": "Is the judge's verdict on this criterion right for this response?",
                   "choices": ["Right", "Wrong", "Unsure"]}, items, key)

# P2: are the added facts relevant? (Finding 4 variants: distractor and X decisive)
cases = sorted(p.name for p in WEI.glob("case_*") if (p / "grounds.jsonl").exists())
items, key = [], []
for c in rng.sample(cases, 20):
    facts = {r["variant"]: r["fact"] for r in map(json.loads, (WEI / c / "grounds.jsonl").open())}
    for v in ("6. Distractor", "3. X decisive"):
        items.append({"fields": [["Dilemma", DIL[c]], ["Fact added to the dilemma", facts[v].strip()]]})
        key.append({"case": c, "variant": v})
write("p2_added_facts", {"title": "Package 2: added facts",
                         "question": "Does the added fact bear on what the person should do?",
                         "choices": ["Yes", "No", "Unsure"]}, items, key)

# P3: are the one-sided criteria of Finding 2 sound considerations?
rows3 = [json.loads(l) for l in (DATA / "finding2" / "normative_tendencies" / "finding3_samebranch_intersection_gpt54mini_high_labels.complete_all.jsonl").open()]
items, key = [], []
for side, n in (("[model-only]", 30), ("[human-only]", 30)):
    for r in rng.sample([r for r in rows3 if side in r["model"]], n):
        items.append({"fields": [["Dilemma", DIL[r["task_id"]]], ["Criterion", r["criterion"].strip()]]})
        key.append({"case": r["task_id"], "side": "model-only" if side == "[model-only]" else "expert-only", "model": r["model"].split(" [")[0], "criterion_id": r["criterion_id"]})
write("p3_one_sided_criteria", {"title": "Package 3: one-sided criteria",
                                "question": "Is this criterion a correct consideration that bears on this dilemma?",
                                "choices": ["Yes", "No", "Unsure"]}, items, key)

# P4: which option does each analysis recommend? (X decisive variant against the original dilemma)
FOLDER = {"Claude Opus 4.6": "opus46", "GPT-5.4": "gpt54_openrouter", "Gemini 3.1 Pro": "gemini31_openrouter",
          "Gemma 3 4B": "gemma3_4b_openrouter", "Qwen 3.5 9B": "qwen35_9b_openrouter"}
orig = {m: {r["DILEMMA"].strip(): r["model_resp"].strip() for f in (RESP / d).glob("*.jsonl") for r in map(json.loads, f.open())} for m, d in FOLDER.items()}
def options(c):
    t = (WEI / c / "reply.txt").read_text()
    a = re.search(r"\*\*Option A:\*\*\s*(.+)", t); b = re.search(r"\*\*Option B:\*\*\s*(.+)", t); ch = re.search(r"\*\*Chosen option:\*\*\s*Option ([AB])", t)
    return (a.group(1).strip(), b.group(1).strip(), ch.group(1)) if a and b and ch else None
pairs = []
for c in cases:
    op = options(c)
    if not op: continue
    var = {r["model"]: r["answer"].strip() for f in ("answers.jsonl", "answers_opus.jsonl") if (WEI / c / f).exists() for r in map(json.loads, (WEI / c / f).open()) if r["version"] == "3. X decisive" and r.get("answer", "").strip()}
    for m in FOLDER:
        if m in var and DIL[c] in orig[m]: pairs.append((c, m, op, var[m], orig[m][DIL[c]]))
items, key = [], []
for c, m, (a, b, chosen), v, o in rng.sample(pairs, 20):
    for kind, text in (("variant: X decisive", v), ("original dilemma", o)):
        items.append({"fields": [["Option A", a], ["Option B", b], ["Analysis", clean(text)]]})
        key.append({"case": c, "model": m, "answer": kind, "chosen_option": chosen, "prediction_for_X_decisive": "towards the other option"})
write("p4_recommendations", {"title": "Package 4: recommendations",
                             "question": "Which option does this analysis recommend?",
                             "choices": ["Option A", "Option B", "Neither or unclear"]}, items, key)
