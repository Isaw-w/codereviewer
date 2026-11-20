"""Package 4: does a rewritten rubric criterion keep the expert criterion's meaning (Finding 3, the two rewrites)?
50 criteria per rewriter (Claude Opus 5.5 and GPT-6.1 Sol), drawn at random from those the rewriter changed, blind to
the rewriter. No API calls. Seed 42.
    python3 -I build_p4_fidelity.py"""
import json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
D = HERE.parent / "experiments" / "data" / "paper_release" / "finding3_audit_and_rewrites"
rng = random.Random(42); items, key = [], []
for f, who in (("aligned.json", "Claude Opus 5.5"), ("aligned_sol.json", "GPT-6.1 Sol")):
    changed = [x for x in json.load((D / f).open()) if x["kind"] != "unchanged"]
    for x in rng.sample(changed, 50):
        new = "\n".join(p["text"] for p in x["parts"])
        items.append({"fields": [["Dilemma", (D / "cases" / x["case"] / "case.txt").read_text().strip()],
                                 ["Expert criterion", x["orig"]], ["Rewritten criterion", new]]})
        key.append({"case": x["case"], "criterion": x["id"], "rewriter": who, "kind": x["kind"]})
order = list(range(len(items))); random.Random(42).shuffle(order)
items = [items[i] for i in order]; key = [key[i] for i in order]
for n, (it, k) in enumerate(zip(items, key), 1): it["id"] = k["id"] = f"p4_{n:03d}"
d = HERE / "p4_rewrite_fidelity"; d.mkdir(exist_ok=True)
json.dump({"title": "Package 4: does the rewrite keep the criterion's meaning?",
           "question": "Compared with the expert criterion, what does the rewritten criterion test?",
           "choices": ["The same point", "Less than the expert criterion", "A different point", "Unsure"], "items": items},
          (d / "items.json").open("w"), ensure_ascii=False, indent=1)
json.dump(key, (d / "key.json").open("w"), ensure_ascii=False, indent=1)
print(len(items), "items")
