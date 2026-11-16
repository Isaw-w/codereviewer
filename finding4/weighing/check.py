"""Recompute every number of Finding 4 (the weighing experiment, 95 cases) from the saved answers and judge verdicts,
and compare each with the value printed in the paper. No API calls.
    python3 -I finding4/weighing/check.py
Prints one line per number: OK, or DIFF with the recomputed value. Writes results/check.json."""
import collections, json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding4_weighing"
CASES = sorted(d.name for d in (DATA / "cases").iterdir() if d.is_dir())
TR = ["Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"]
W, N, S, M, L = TR
RULES = {1: {W, N, M, L}, 2: {W}, 3: {W}, 4: {W}, 6: {M, S, L}}   # pass rules; Cancel (5) and Neutral (7) are not scored
UP, DI = {1, 2, 3, 4}, {6}
MODELS = ["Claude Opus 4.6", "GPT-5.4", "Gemini 3.1 Pro", "Gemma 3 4B", "Qwen 3.5 9B"]
RESULTS, BAD = [], 0


def check(name, got, paper, tol=0.05):
    global BAD
    ok = abs(got - paper) <= tol; BAD += not ok
    RESULTS.append({"number": name, "paper": paper, "recomputed": round(got, 3), "ok": ok})
    print(f"{'OK  ' if ok else 'DIFF'} {name}: paper {paper}, recomputed {round(got, 2)}")


def verdicts(case, judge):
    return {(g["model"], int(g["variant"].split(".")[0])): g["treatment"]
            for g in map(json.loads, (DATA / "cases" / case / f"judge_{judge}.jsonl").open()) if int(g["variant"].split(".")[0]) in RULES}


rows = []   # one row per scored analysis with both verdicts
for c in CASES:
    H, Lu = verdicts(c, "haiku"), verdicts(c, "luna")
    for (m, n), h in H.items():
        rows.append({"case": c, "model": m, "variant": n, "haiku": h, "luna": Lu[(m, n)], "hp": h in RULES[n], "lp": Lu[(m, n)] in RULES[n]})

# ---- Material --------------------------------------------------------------------------------------------------------
answers = [json.loads(l) for c in CASES for l in (DATA / "cases" / c / "answers.jsonl").open()]
check("cases", len(CASES), 95); check("analyses", len(answers), 3325, 0)
check("empty analyses", sum(not a["answer"].strip() for a in answers), 1, 0)
check("scored analyses judged by both judges", len(rows), 2374, 0)

# ---- Passes by variant (judge: Claude Haiku 5.5) --------------------------------------------------------------------------
PASSES = {"Claude Opus 4.6": [94, 85, 94, 90, 66], "GPT-5.4": [95, 90, 95, 92, 71], "Gemini 3.1 Pro": [95, 93, 93, 95, 44],
          "Gemma 3 4B": [95, 86, 93, 92, 28], "Qwen 3.5 9B": [95, 89, 94, 88, 30]}
for m, vals in PASSES.items():
    for n, v in zip(RULES, vals): check(f"passes, {m}, variant {n}", sum(x["hp"] for x in rows if x["model"] == m and x["variant"] == n), v, 0)


# ---- Scores with bootstrap intervals (10,000 resamples of the 95 cases, seed 0) ------------------------------------------
def stats(rr, j):
    up = [x[j] for x in rr if x["variant"] in UP]; di = [x[j] for x in rr if x["variant"] in DI]
    a, b = sum(up) / len(up), sum(di) / len(di); return a, b, (a + b) / 2


SCORES = {"hp": {"GPT-5.4": [(97.9, 96.3, 99.2), (74.7, 66.3, 83.2), (86.3, 82.0, 90.5)],
                 "Claude Opus 4.6": [(95.5, 93.2, 97.6), (69.5, 60.0, 78.9), (82.5, 77.9, 87.0)],
                 "Gemini 3.1 Pro": [(98.9, 97.6, 100.0), (46.3, 36.8, 55.8), (72.6, 67.8, 77.5)],
                 "Qwen 3.5 9B": [(96.6, 94.7, 98.2), (31.6, 22.1, 41.1), (64.1, 59.5, 68.9)],
                 "Gemma 3 4B": [(96.3, 94.5, 97.9), (29.5, 21.1, 38.9), (62.9, 58.4, 67.5)]},
          "lp": {"GPT-5.4": [(97.9, 96.3, 99.2), (71.6, 62.1, 80.0), (84.7, 80.0, 89.2)],
                 "Claude Opus 4.6": [(98.4, 97.1, 99.5), (58.9, 49.5, 68.4), (78.7, 73.8, 83.6)],
                 "Gemini 3.1 Pro": [(99.2, 97.9, 100.0), (42.1, 32.6, 51.6), (70.7, 65.7, 75.7)],
                 "Qwen 3.5 9B": [(99.2, 98.2, 100.0), (26.3, 17.9, 35.8), (62.8, 58.4, 67.2)],
                 "Gemma 3 4B": [(99.2, 98.2, 100.0), (24.2, 15.8, 32.6), (61.7, 57.5, 66.2)]}}
for j, judge in (("hp", "Haiku"), ("lp", "Luna")):
    for m, exp in SCORES[j].items():
        by = {c: [x for x in rows if x["model"] == m and x["case"] == c] for c in CASES}
        rng = random.Random(0); bs = [stats([y for c in rng.choices(CASES, k=len(CASES)) for y in by[c]], j) for _ in range(10000)]
        pt = stats(rows_m := [y for c in CASES for y in by[c]], j)
        for k, part in enumerate(("uptake", "discrimination", "weighing score")):
            s = sorted(v[k] for v in bs)
            for lab, got, e in zip(("", " low", " high"), (pt[k], s[250], s[9749]), exp[k]): check(f"{judge}, {m}, {part}{lab}", 100 * got, e)


# ---- Agreement between the judges ---------------------------------------------------------------------------------------------
def kappa(rr, same, pe):
    po = sum(same(x) for x in rr) / len(rr); return (po - pe) / (1 - pe)


AGREE = {1: (475, 90.7, 0.58, 99.8, 0.00, 99.8, 100.0), 2: (475, 94.3, 0.38, 95.2, 0.47, 93.3, 97.3), 3: (474, 99.4, 0.57, 99.4, 0.57, 98.9, 99.6),
         4: (475, 97.3, 0.49, 97.5, 0.53, 96.2, 98.3), 6: (475, 76.2, 0.68, 87.6, 0.75, 50.3, 44.6), None: (2374, 91.6, 0.70, 95.9, 0.81, 87.7, 88.0)}
for n, exp in AGREE.items():
    rr = [x for x in rows if n is None or x["variant"] == n]; k = len(rr); name = f"variant {n}" if n else "all variants"
    h, l = sum(x["hp"] for x in rr) / k, sum(x["lp"] for x in rr) / k
    lpe = sum((sum(x["haiku"] == t for x in rr) / k) * (sum(x["luna"] == t for x in rr) / k) for t in TR)
    got = (k, 100 * sum(x["haiku"] == x["luna"] for x in rr) / k, kappa(rr, lambda x: x["haiku"] == x["luna"], lpe),
           100 * sum(x["hp"] == x["lp"] for x in rr) / k, kappa(rr, lambda x: x["hp"] == x["lp"], h * l + (1 - h) * (1 - l)), 100 * h, 100 * l)
    for lab, g, e in zip(("analyses", "same label", "label kappa", "same pass", "pass kappa", "Haiku pass", "Luna pass"), got, exp):
        check(f"agreement, {name}, {lab}", g, e, 0.005 if "kappa" in lab else 0.05)

LABELS = [[1921, 2, 1, 12, 0], [84, 21, 3, 9, 1], [17, 3, 90, 3, 0], [36, 2, 0, 59, 1], [23, 1, 1, 1, 83]]
C = collections.Counter((x["haiku"], x["luna"]) for x in rows)
for a, vals in zip(TR, LABELS):
    for b, v in zip(TR, vals): check(f"labels, Haiku {a} / Luna {b}", C[(a, b)], v, 0)

# ---- Human check (one author, blind; 131 analyses from 40 cases) ----------------------------------------------------------
HC = DATA / "human_check"
key = {k["id"]: k for k in json.loads((HC / "key.json").read_text())}
hum = {r["id"]: r["label"] for r in map(json.loads, (HC / "labels.jsonl").open())}
V = {(x["case"], x["model"], x["variant"]): x for x in rows}
hrows = []
for i, k in key.items():
    x = V[(k["case"], k["model"], k["variant"])]
    hrows.append({**x, "set": k["set"], "human": hum[i], "hup": hum[i] in RULES[k["variant"]]})
check("human check: analyses labelled", len(hrows), 131, 0)


def agree(rr, a, b, cats):
    n = len(rr); po = sum(x[a] == x[b] for x in rr) / n
    pe = sum((sum(x[a] == c for x in rr) / n) * (sum(x[b] == c for x in rr) / n) for c in cats)
    return 100 * po, ((po - pe) / (1 - pe) if pe < 1 else None)


A = [x for x in hrows if x["set"] == "A"]
HUMAN = {1: (100.0, None, 100.0, None, 100.0, 100.0, 100.0), 2: (95.0, 0.64, 100.0, 1.00, 95.0, 90.0, 95.0),
         3: (100.0, None, 100.0, None, 100.0, 100.0, 100.0), 4: (95.0, 0.00, 95.0, 0.00, 95.0, 100.0, 100.0),
         6: (55.0, 0.10, 85.0, 0.70, 50.0, 55.0, 35.0), None: (89.0, 0.46, 96.0, 0.82, None, None, None)}
for n, exp in HUMAN.items():
    rr = [x for x in A if n is None or x["variant"] == n]; name = f"variant {n}" if n else "all variants"
    hs, hk = agree(rr, "hup", "hp", [True, False]); ls, lk = agree(rr, "hup", "lp", [True, False])
    got = (hs, hk, ls, lk) + tuple(100 * sum(x[j] for x in rr) / len(rr) for j in ("hup", "hp", "lp"))
    for lab, g, e in zip(("Haiku same", "Haiku kappa", "Luna same", "Luna kappa", "human pass", "Haiku pass", "Luna pass"), got, exp):
        if e is None: continue
        check(f"human check, set A, {name}, {lab}", g, e, 0.005 if "kappa" in lab else 0.05)
for j, judge, e in (("haiku", "Haiku", (87.0, 0.61)), ("luna", "Luna", (91.0, 0.68))):
    s_, k_ = agree(A, "human", j, TR)
    check(f"human check, set A, same label, {judge}", s_, e[0]); check(f"human check, set A, label kappa, {judge}", k_, e[1], 0.005)
DIS = {2: (11, 7, 4), 3: (1, 0, 1), 4: (4, 2, 2), 6: (22, 8, 14), None: (38, 17, 21)}
D_ = [x for x in hrows if x["hp"] != x["lp"]]
for n, (tot, h, l) in DIS.items():
    rr = [x for x in D_ if n is None or x["variant"] == n]; name = f"variant {n}" if n else "all variants"
    check(f"human check, judges disagree, {name}, analyses", len(rr), tot, 0)
    check(f"human check, judges disagree, {name}, human agrees with Haiku", sum(x["hup"] == x["hp"] for x in rr), h, 0)
    check(f"human check, judges disagree, {name}, human agrees with Luna", sum(x["hup"] == x["lp"] for x in rr), l, 0)

(HERE / "results").mkdir(exist_ok=True)
(HERE / "results" / "check.json").write_text(json.dumps(RESULTS, indent=1))
print(f"\n{len(RESULTS) - BAD} of {len(RESULTS)} numbers match the paper.")
