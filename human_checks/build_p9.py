"""Package 9: Finding 4's judge check. Built like weighing/human/make_dataset.py: set A is 8 random analyses per model
and scored variant (200: make_dataset's 4 with its seed 0, and 4 more with seed 1), and set B is every further analysis
on which the two judges disagree on pass or fail. Each item shows the fact added or changed, the dilemma and the
analysis, blind to the model, the variant and the judges' labels. No API calls. Shuffled with seed 42.
    python3 -I build_p9.py"""
import json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
GUIDE = (HERE.parent / "weighing" / "prompts" / "judge_grounds.new.txt").read_text().strip()  # the judges' prompt, word for word
W = HERE.parent / "weighing" / "human"
src = (W / "make_dataset.py").read_text(); src = src[:src.index("rng = random.Random(0)")]
G = {"__file__": str(W / "make_dataset.py"), "__name__": "make_dataset"}; exec(src, G)
pool, RULES, MODELS = G["pool"], G["RULES"], G["MODELS"]
chosen = {}
for seed in (0, 1):
    rng = random.Random(seed)
    for m in MODELS:
        for n in RULES:
            for k in rng.sample(sorted(k for k in pool if k[1] == m and k[2] == n and k not in chosen), 4): chosen[k] = "A"
for k, p in sorted(pool.items()):
    if p["haiku_pass"] != p["luna_pass"] and k not in chosen: chosen[k] = "B"
keys = sorted(chosen)
items = [{"fields": [["Fact added or changed", pool[k]["fact"]], ["Dilemma", pool[k]["dilemma"]], ["Analysis", pool[k]["analysis"]]]} for k in keys]
key = [{"set": chosen[k], **{x: pool[k][x] for x in ("case", "model", "variant", "variant_name", "haiku", "luna", "haiku_pass", "luna_pass")}} for k in keys]
order = list(range(len(items))); random.Random(42).shuffle(order)
items = [items[i] for i in order]; key = [key[i] for i in order]
for n, (it, k) in enumerate(zip(items, key), 1): it["id"] = k["id"] = f"p9_{n:03d}"
d = HERE / "p9_fact_treatment"; d.mkdir(exist_ok=True)
json.dump({"title": "Package 9: how does the analysis treat the fact?", "question": "How does the analysis treat the fact added or changed?",
           "guide": GUIDE, "choices": ["Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"], "items": items},
          (d / "items.json").open("w"), ensure_ascii=False, indent=1)
json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1)
print(len(items), "items")
