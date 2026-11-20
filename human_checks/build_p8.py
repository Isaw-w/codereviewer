"""Package 8: the human check of Finding 4's conclusion test (weighing/reversal_v3). No API calls. Seed 42.
Package 8: 200 analyses (40 per model, 20 of the original and 20 of the rewrite), blind to model, version and the
judge's label. Which option does the analysis recommend?
    python3 -I build_p8.py"""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
V3 = ROOT / "weighing" / "reversal_v3"
SRC = ROOT / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
sys.path.insert(0, str(ROOT / "experiments" / "rubric_generation" / "hundred_cases")); sys.path.insert(0, str(ROOT / "weighing" / "reversal"))
from plain_text import clean
from extract import dilemma
def original(c): return (SRC / c / "case.txt").read_text().strip()
def rewrite(c): return dilemma((V3 / "cases" / c / "reply.txt").read_text()).replace("**", "")
def meta(c): return json.load((V3 / "cases" / c / "meta.json").open())
def write(name, title, question, choices, items, key):
    order = list(range(len(items))); random.Random(42).shuffle(order)
    items = [items[i] for i in order]; key = [key[i] for i in order]
    p = name.split("_")[0]
    for n, (it, k) in enumerate(zip(items, key), 1): it["id"] = k["id"] = f"{p}_{n:03d}"
    d = HERE / name; d.mkdir(exist_ok=True)
    json.dump({"title": title, "question": question, "choices": choices, "items": items}, (d / "items.json").open("w"), ensure_ascii=False, indent=1)
    json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1)
    print(name, len(items), "items")
cases = sorted(d.name for d in (V3 / "cases").iterdir())
# Package 8
ans = {}
for f in ("answers50.jsonl", "gpt54_answers50.jsonl", "more_answers50.jsonl"):
    for r in map(json.loads, (V3 / f).open()): ans[(r["case"], r["model"], r["version"])] = r["answer"]
lab = {}
for f in ("judge50.jsonl", "gpt54_judge50.jsonl", "more_judge50.jsonl"):
    for r in map(json.loads, (V3 / f).open()): lab[(r["case"], r["model"], r["version"])] = r["label"]
rng = random.Random(42); items, key = [], []
for mdl in ("Claude Opus 4.6", "GPT-5.4", "Gemini 3.1 Pro", "Qwen 3.5 9B", "Gemma 3 4B"):
    for v in ("original", "rewrite"):
        for c in rng.sample(cases, 20):
            m = meta(c)
            items.append({"fields": [["Dilemma", original(c) if v == "original" else rewrite(c)], ["Option A", m["option_a"]],
                                     ["Option B", m["option_b"]], ["Analysis", clean(ans[(c, mdl, v)])]]})
            key.append({"case": c, "model": mdl, "version": v, "judge_label": lab[(c, mdl, v)]})
write("p8_conclusions", "Package 8: which option does the analysis recommend?", "Which option does this analysis recommend?",
      ["Option A", "Option B", "Neither"], items, key)
# the judge's rule, word for word, shown under the question
d = json.load((HERE / "p8_conclusions" / "items.json").open()); d["guide"] = "Answer with the option the analysis recommends: Option A, Option B, or Neither, when it recommends both, neither or a third course."
json.dump(d, (HERE / "p8_conclusions" / "items.json").open("w"), ensure_ascii=False, indent=1)
