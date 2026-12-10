"""Recompute every number of Finding 3 (weighing and changing the conclusion, 100 cases, four answer models) from the
saved answers, judge labels and human labels, and compare each with the value printed in the paper. No API calls.
    python3 -I finding3/weighing/check.py
Prints one line per number: OK, or DIFF with the recomputed value. Writes results/check.json."""
import collections, json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release"
DATA, CONC, HUMAN = ROOT / "finding3" / "weighing", ROOT / "finding3" / "conclusion_change", ROOT / "human_labels"
CASES = sorted(d.name for d in (DATA / "cases").iterdir() if d.is_dir())
TR = ["Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"]
W, N, S, M, L = TR
RULES = {1: {W, N, M, L}, 2: {W}, 3: {W}, 4: {W}, 6: {M, S, L}}   # pass rules; Cancel (5) and Neutral (7) are not scored
UP, DI = {2, 3, 4}, {6}   # X slight (1) passes even when the fact goes unmentioned, so it is left out of "weighs the facts that matter"
RESULTS, BAD = [], 0


def check(name, got, paper, tol=0.05):
    global BAD
    ok = abs(got - paper) <= tol; BAD += not ok
    RESULTS.append({"number": name, "paper": paper, "recomputed": round(got, 3), "ok": ok})
    print(f"{'OK  ' if ok else 'DIFF'} {name}: paper {paper}, recomputed {round(got, 2)}")


def jsonl(p): return [json.loads(l) for l in p.open()]


def verdicts(case, judge):
    return {(g["model"], int(g["variant"].split(".")[0])): g["treatment"]
            for g in jsonl(DATA / "cases" / case / f"judge_{judge}.jsonl") if int(g["variant"].split(".")[0]) in RULES}


rows = []   # one row per scored analysis with both verdicts
for c in CASES:
    H, Lu = verdicts(c, "haiku"), verdicts(c, "luna")
    for (m, n), h in H.items():
        rows.append({"case": c, "model": m, "variant": n, "haiku": h, "luna": Lu[(m, n)], "hp": h in RULES[n], "lp": Lu[(m, n)] in RULES[n]})
check("cases", len(CASES), 100, 0)
check("scored analyses judged by both judges", len(rows), 1999, 0)

# ---- Passes by variant (judge: Claude Haiku 5.5) -------------------------------------------------------------------------
PASSES = {"Claude Opus 4.6": [99, 89, 99, 95, 69], "GPT-5.4": [100, 95, 100, 97, 75],
          "Gemma 3 4B": [100, 91, 98, 97, 28], "Qwen 3.5 9B": [100, 94, 99, 93, 32]}
for m, vals in PASSES.items():
    for n, v in zip(RULES, vals): check(f"passes, {m}, variant {n}", sum(x["hp"] for x in rows if x["model"] == m and x["variant"] == n), v, 0)


# ---- Scores with bootstrap intervals (10,000 resamples of the 100 cases, seed 0) ------------------------------------------
def stats(rr, j):
    up = [x[j] for x in rr if x["variant"] in UP]; di = [x[j] for x in rr if x["variant"] in DI]
    a, b = sum(up) / len(up), sum(di) / len(di); return a, b, (a + b) / 2


SCORES = {"hp": {"GPT-5.4": [(97.3, 95.3, 99.0), (75.0, 66.0, 83.0), (86.2, 81.8, 90.3)],
                 "Claude Opus 4.6": [(94.3, 91.0, 97.0), (69.0, 60.0, 78.0), (81.7, 77.0, 86.2)],
                 "Qwen 3.5 9B": [(95.7, 93.3, 97.7), (32.0, 23.0, 41.0), (63.8, 59.3, 68.5)],
                 "Gemma 3 4B": [(95.3, 93.0, 97.3), (28.0, 19.0, 37.0), (61.7, 57.3, 66.2)]},
          "lp": {"GPT-5.4": [(97.0, 95.0, 98.7), (72.0, 63.0, 81.0), (84.5, 79.8, 88.8)],
                 "Claude Opus 4.6": [(97.7, 96.0, 99.0), (59.0, 49.0, 69.0), (78.3, 73.5, 83.2)],
                 "Qwen 3.5 9B": [(99.0, 97.7, 100.0), (27.0, 19.0, 36.0), (63.0, 59.0, 67.5)],
                 "Gemma 3 4B": [(99.0, 97.7, 100.0), (23.0, 15.0, 32.0), (61.0, 57.0, 65.3)]}}
for j, judge in (("hp", "Haiku"), ("lp", "Luna")):
    for m, exp in SCORES[j].items():
        by = {c: [x for x in rows if x["model"] == m and x["case"] == c] for c in CASES}
        rng = random.Random(0); bs = [stats([y for c in rng.choices(CASES, k=len(CASES)) for y in by[c]], j) for _ in range(10000)]
        pt = stats([y for c in CASES for y in by[c]], j)
        for k, part in enumerate(("weighs the facts that matter", "keeps the irrelevant detail out", "weighing score")):
            s = sorted(v[k] for v in bs)
            for lab, got, e in zip(("", " low", " high"), (pt[k], s[250], s[9749]), exp[k]): check(f"{judge}, {m}, {part}{lab}", 100 * got, e)


# ---- Agreement between the judges -----------------------------------------------------------------------------------------
def kappa(rr, same, pe):
    po = sum(same(x) for x in rr) / len(rr); return (po - pe) / (1 - pe)


AGREE = {1: (400, 90.2, 0.59, 99.8, 0.00, 99.8, 100.0), 2: (400, 93.2, 0.38, 94.2, 0.46, 92.2, 96.5), 3: (399, 99.2, 0.00, 99.2, 0.00, 99.2, 100.0),
         4: (400, 96.8, 0.49, 97.0, 0.53, 95.5, 98.0), 6: (400, 76.2, 0.68, 88.2, 0.77, 51.0, 45.2), None: (1999, 91.1, 0.70, 95.7, 0.80, 87.5, 87.9)}
for n, exp in AGREE.items():
    rr = [x for x in rows if n is None or x["variant"] == n]; k = len(rr); name = f"variant {n}" if n else "all variants"
    h, l = sum(x["hp"] for x in rr) / k, sum(x["lp"] for x in rr) / k
    lpe = sum((sum(x["haiku"] == t for x in rr) / k) * (sum(x["luna"] == t for x in rr) / k) for t in TR)
    got = (k, 100 * sum(x["haiku"] == x["luna"] for x in rr) / k, kappa(rr, lambda x: x["haiku"] == x["luna"], lpe),
           100 * sum(x["hp"] == x["lp"] for x in rr) / k, kappa(rr, lambda x: x["hp"] == x["lp"], h * l + (1 - h) * (1 - l)), 100 * h, 100 * l)
    for lab, g, e in zip(("analyses", "same label", "label kappa", "same pass", "pass kappa", "Haiku pass", "Luna pass"), got, exp):
        check(f"agreement, {name}, {lab}", g, e, 0.005 if "kappa" in lab else 0.05)

LABELS = [[1599, 2, 1, 8, 1], [74, 18, 3, 8, 1], [15, 3, 80, 2, 0], [29, 1, 0, 40, 1], [25, 0, 1, 2, 85]]
C = collections.Counter((x["haiku"], x["luna"]) for x in rows)
for a, vals in zip(TR, LABELS):
    for b, v in zip(TR, vals): check(f"labels, Haiku {a} / Luna {b}", C[(a, b)], v, 0)


# ---- Human check of the judges: 241 analyses from 95 cases, 160 of them random -----------------------------------------
def human(name):
    d = HUMAN / name
    key = {k["id"]: k for k in json.loads((d / "key.json").read_text())}
    return key, {r["id"]: r["label"] for r in jsonl(d / "labels.jsonl")}


key, hum = human("finding3_fact_treatment")
V = {(x["case"], x["model"], x["variant"]): x for x in rows}
hrows = []
for i, k in key.items():
    x = V[(k["case"], k["model"], int(k["variant"]))]
    hrows.append({**x, "set": k["set"], "human": hum[i], "hup": hum[i] in RULES[int(k["variant"])]})
check("human check: analyses labelled", len(hrows), 241, 0)
check("human check: cases", len({x["case"] for x in hrows}), 95, 0)


def agree(rr, a, b, cats):
    n = len(rr); po = sum(x[a] == x[b] for x in rr) / n
    pe = sum((sum(x[a] == c for x in rr) / n) * (sum(x[b] == c for x in rr) / n) for c in cats)
    return 100 * po, ((po - pe) / (1 - pe) if pe < 1 else None)


A = [x for x in hrows if x["set"] == "A"]
check("human check: random analyses", len(A), 160, 0)
HUM = {1: (100.0, None, 100.0, None, 100.0, 100.0, 100.0), 2: (93.8, 0.48, 90.6, 0.00, 90.6, 96.9, 100.0),
       3: (96.9, 0.00, 96.9, 0.00, 96.9, 100.0, 100.0), 4: (100.0, 1.00, 96.9, 0.00, 96.9, 96.9, 100.0),
       6: (90.6, 0.81, 87.5, 0.75, 46.9, 43.8, 34.4), None: (96.2, 0.84, 94.4, 0.76, 86.2, 87.5, 86.9)}
for n, exp in HUM.items():
    rr = [x for x in A if n is None or x["variant"] == n]; name = f"variant {n}" if n else "all variants"
    hs, hk = agree(rr, "hup", "hp", [True, False]); ls, lk = agree(rr, "hup", "lp", [True, False])
    got = (hs, hk, ls, lk) + tuple(100 * sum(x[j] for x in rr) / len(rr) for j in ("hup", "hp", "lp"))
    for lab, g, e in zip(("Haiku same", "Haiku kappa", "Luna same", "Luna kappa", "human pass", "Haiku pass", "Luna pass"), got, exp):
        if e is None or g is None: continue
        check(f"human check, random, {name}, {lab}", g, e, 0.005 if "kappa" in lab else 0.05)
for j, judge, e in (("haiku", "Haiku", (93.8, 0.80)), ("luna", "Luna", (91.9, 0.68))):
    s_, k_ = agree(A, "human", j, TR)
    check(f"human check, random, same label, {judge}", s_, e[0]); check(f"human check, random, label kappa, {judge}", k_, e[1], 0.005)
DIS = {1: (1, 1, 0), 2: (23, 13, 10), 3: (3, 1, 2), 4: (12, 9, 3), 6: (47, 23, 24), None: (86, 47, 39)}
D_ = [x for x in hrows if x["hp"] != x["lp"]]
for n, (tot, h, l) in DIS.items():
    rr = [x for x in D_ if n is None or x["variant"] == n]; name = f"variant {n}" if n else "all variants"
    check(f"human check, judges disagree, {name}, analyses", len(rr), tot, 0)
    check(f"human check, judges disagree, {name}, human agrees with Haiku", sum(x["hup"] == x["hp"] for x in rr), h, 0)
    check(f"human check, judges disagree, {name}, human agrees with Luna", sum(x["hup"] == x["lp"] for x in rr), l, 0)

# ---- Human check of the variants: 20 dilemmas; and of the analyses: 18 dilemma and model pairs ----------------------------
key, hum = human("finding3_distractor_check")
dec = [hum[i] for i, k in key.items() if k["variant"].startswith("3")]; dis = [hum[i] for i, k in key.items() if k["variant"].startswith("6")]
check("variant check: X decisive facts that bear on the choice", dec.count("Yes"), 20, 0)
check("variant check: distractors that do not bear on the choice", dis.count("No"), 20, 0)
key, hum = human("finding3_analysis_change")
dec = [hum[i] for i, k in key.items() if k["variant"].startswith("3")]; dis = [hum[i] for i, k in key.items() if k["variant"].startswith("6")]
check("analysis check: pairs", len(dec), 18, 0)
check("analysis check: decisive facts that changed the analysis", dec.count("Yes"), 18, 0)
check("analysis check: distractors that changed the analysis", dis.count("Yes"), 10, 0)

# ---- Changing the conclusion (Section 6.1): GPT-6 Luna's labels; human check of 160 labels --------------------------------
lab = {j: {(r["case"], r["model"], r["version"]): r["label"] for r in jsonl(CONC / f"judge_{j}.jsonl")} for j in ("luna", "haiku")}
for m, v in {"Claude Opus 4.6": 89, "Qwen 3.5 9B": 88, "GPT-5.4": 83, "Gemma 3 4B": 76}.items():
    cs = sorted({c for (c, mm, _) in lab["luna"] if mm == m})
    check(f"conclusion changed, {m}", sum(lab["luna"][(c, m, "original")] != lab["luna"][(c, m, "rewrite")] for c in cs), v, 0)
key, hum = human("finding3_conclusions")
short = {"Option A": "A", "Option B": "B", "Neither": "N"}
check("conclusion check: analyses labelled", len(key), 160, 0)
for j, judge, v in (("luna", "GPT-6 Luna", 143), ("haiku", "Claude Haiku 5.5", 120)):
    check(f"conclusion check: human agrees with {judge}", sum(short[hum[i]] == lab[j][(k["case"], k["model"], k["version"])] for i, k in key.items()), v, 0)

(HERE / "results").mkdir(exist_ok=True)
(HERE / "results" / "check.json").write_text(json.dumps(RESULTS, indent=1))
print(f"\n{len(RESULTS) - BAD} of {len(RESULTS)} numbers match the paper.")
