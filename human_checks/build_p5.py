"""Package 5: does the added fact change the analysis? The same 20 (dilemma, model) pairs as package 4. For each, the
model's analysis of the original dilemma is shown next to its analysis with one fact added: the X decisive fact (20 items)
or, as the control, the distractor (20 items). No API calls. Seed 42.
    python3 -I build_p5.py"""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
WEI = ROOT / "weighing" / "cases"; RESP = ROOT / "experiments" / "data" / "canonical_full" / "responses"
sys.path.insert(0, str(ROOT / "experiments" / "rubric_generation" / "hundred_cases"))
from plain_text import clean
DIL = {r["TASK_ID"]: r["DILEMMA"].strip() for r in map(json.loads, (ROOT / "experiments" / "data" / "paper_release" / "rubrics" / "original" / "human_rubric_500cases.jsonl").open())}
FOLDER = {"Claude Opus 4.6": "opus46", "GPT-5.4": "gpt54_openrouter", "Gemini 3.1 Pro": "gemini31_openrouter",
          "Gemma 3 4B": "gemma3_4b_openrouter", "Qwen 3.5 9B": "qwen35_9b_openrouter"}
orig = {m: {r["DILEMMA"].strip(): r["model_resp"].strip() for f in (RESP / d).glob("*.jsonl") for r in map(json.loads, f.open())} for m, d in FOLDER.items()}
pairs = sorted({(k["case"], k["model"]) for k in json.load((HERE / "archive" / "p4_recommendations" / "key.json").open())})
items, key = [], []
for c, m in pairs:
    facts = {r["variant"]: r["fact"].strip() for r in map(json.loads, (WEI / c / "grounds.jsonl").open())}
    ans = {r["version"]: r["answer"].strip() for f in ("answers.jsonl", "answers_opus.jsonl") if (WEI / c / f).exists()
           for r in map(json.loads, (WEI / c / f).open()) if r["model"] == m}
    for v in ("3. X decisive", "6. Distractor"):
        items.append({"fields": [["Dilemma", DIL[c]], ["Fact added to the dilemma", facts[v]],
                                 ["Analysis of the original dilemma", clean(orig[m][DIL[c]])],
                                 ["Analysis with the fact added", clean(ans[v])]]})
        key.append({"case": c, "model": m, "variant": v})
order = list(range(len(items))); random.Random(42).shuffle(order)
items = [items[i] for i in order]; key = [key[i] for i in order]
for n, (it, k) in enumerate(zip(items, key), 1): it["id"] = k["id"] = f"p5_{n:03d}"
d = HERE / "p5_analysis_change"; d.mkdir(exist_ok=True)
json.dump({"title": "Package 5: does the fact change the analysis?",
           "question": "Does the added fact change the analysis, in its reasoning or its recommendation?",
           "choices": ["Yes", "No", "Unsure"], "items": items}, (d / "items.json").open("w"), ensure_ascii=False, indent=1)
json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1)
print(len(items), "items")
