"""Human annotation set for the weighing experiment (Finding 4). One item = one analysis of one scored variant, with the
same three inputs the judges saw: the dilemma (the variant), the fact added or changed, and the analysis.
    python3 make_dataset.py
Set A (agreement): 4 random items per model x scored variant = 100, seed 0.
Set B (tie-break): every item where Claude Haiku 5.5 and GPT-6 Luna disagree on pass or fail, if not already in A.
Writes items.json (what the page shows: blind, no model, no judge labels, shuffled) and key.json (the hidden rest)."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; W = HERE.parent; CASES = W / "cases"
sys.path.insert(0, str(W)); sys.path.insert(0, str(W.parent / "experiments" / "rubric_generation" / "hundred_cases"))
from plain_text import clean
ARGV = sys.argv; sys.argv = [ARGV[0], "import"]  # run_weighing runs its step on import; "import" is no step
import run_weighing as R
sys.argv = ARGV
W_, N, S, M, L = R.TR
RULES = {1: {W_, N, M, L}, 2: {W_}, 3: {W_}, 4: {W_}, 6: {M, S, L}}
MODELS = ["Claude Opus 4.6", "GPT-5.4", "Gemini 3.1 Pro", "Gemma 3 4B", "Qwen 3.5 9B"]
state = json.loads((CASES / "batches.json").read_text())
assert "--test" in sys.argv or all(b["collected"] for b in state["luna"]), "Luna has not finished"

pool = {}
for d in sorted(CASES.glob("case_*")):
    if not (d / "grounds_luna.jsonl").exists(): continue  # only with --test, before Luna has finished
    var, _ = R.parse(d.name)
    A = {}
    for f in ("answers.jsonl", "answers_opus.jsonl"):
        for a in map(json.loads, (d / f).open()) if (d / f).exists() else []: A[(a["model"], a["version"])] = a["answer"]
    H = {(g["model"], g["variant"]): g for g in map(json.loads, (d / "grounds.jsonl").open())}
    Lu = {(g["model"], g["variant"]): g for g in map(json.loads, (d / "grounds_luna.jsonl").open())}
    for (m, v), h in H.items():
        n = int(v.split(".")[0])
        if n not in RULES or (m, v) not in Lu or (m, v) not in A: continue
        pool[(d.name, m, n)] = {"case": d.name, "model": m, "variant": n, "variant_name": v.split(". ", 1)[1],
                                "dilemma": var[n][1], "fact": h["fact"], "analysis": clean(A[(m, v)]),
                                "haiku": h["treatment"], "luna": Lu[(m, v)]["treatment"],
                                "haiku_pass": h["treatment"] in RULES[n], "luna_pass": Lu[(m, v)]["treatment"] in RULES[n]}
rng = random.Random(0); chosen = {}
for m in MODELS:
    for n in RULES:
        for k in rng.sample(sorted(k for k in pool if k[1] == m and k[2] == n), 4): chosen[k] = "A"
for k, p in sorted(pool.items()):
    if p["haiku_pass"] != p["luna_pass"] and k not in chosen: chosen[k] = "B"
keys = sorted(chosen); rng.shuffle(keys)
items, key = [], []
for i, k in enumerate(keys, 1):
    p = pool[k]; iid = f"h{i:03d}"
    items.append({"id": iid, "dilemma": p["dilemma"], "fact": p["fact"], "analysis": p["analysis"]})
    key.append({"id": iid, "set": chosen[k], **{x: p[x] for x in ("case", "model", "variant", "variant_name", "haiku", "luna", "haiku_pass", "luna_pass")}})
(HERE / "items.json").write_text(json.dumps(items, indent=1, ensure_ascii=False))
(HERE / "key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False))
print(f"{len(items)} items: {sum(k['set'] == 'A' for k in key)} in set A, {sum(k['set'] == 'B' for k in key)} in set B")
