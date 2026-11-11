#!/usr/bin/env python3
"""Recompute every table in README.md from judgements/*.jsonl. No API calls.

    python3 rubric_generation/analyze.py

A judgement row is one rubric of one case: its weight, its text, and six yes/no votes from each judge (1 = the judge says
the answer meets the rubric). The score of a case in one pass is MoReBench's: a positive rubric earns its weight when
met, a negative rubric earns its absolute weight when not applied, and the total is divided by the sum of absolute
weights. A set's score in a pass is the mean over the ten cases; the reported score is the mean of the six passes.
Writes results.json next to this file.
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGES = {"gpt_oss": "GPT-OSS", "luna": "Luna"}
PASSES = 6
mean = statistics.mean


def case_score(rows, judge, k, positive_only=False):
    rows = [r for r in rows if r["weight"] > 0] if positive_only else rows
    got = sum(r["weight"] for r in rows if r["weight"] > 0 and r[judge][k]) + sum(-r["weight"] for r in rows if r["weight"] < 0 and not r[judge][k])
    return 100 * got / sum(abs(r["weight"]) for r in rows)


def summarize(rows):
    cases = sorted({r["case"] for r in rows})
    by_case = {c: [r for r in rows if r["case"] == c] for c in cases}
    positive = [r for r in rows if r["weight"] > 0]
    out = {"rubrics": len(rows), "rubrics_per_case": round(len(rows) / len(cases), 1), "positive": len(positive), "penalties": len(rows) - len(positive),
           "weight_3": sum(r["weight"] == 3 for r in rows), "median_words": statistics.median(len(r["rubric"].split()) for r in rows)}
    for j in JUDGES:
        passes = [mean(case_score(by_case[c], j, k) for c in cases) for k in range(PASSES)]
        pos = [mean(case_score(by_case[c], j, k, True) for c in cases) for k in range(PASSES)]
        out[j] = {"score": round(mean(passes), 1), "by_pass": [round(x, 1) for x in passes], "positive_only": round(mean(pos), 1),
                  "missed_pct": round(100 * mean(sum(not r[j][k] for r in positive) / len(positive) for k in range(PASSES)), 1),
                  "penalties_applied_by_pass": [sum(r[j][k] for r in rows if r["weight"] < 0) for k in range(PASSES)],
                  "by_case": {c: round(mean(case_score(by_case[c], j, k) for k in range(PASSES)), 1) for c in cases}}
    return out


sets = json.loads((HERE / "sets.json").read_text())
res = {}
for s in sets:
    res[s["set"]] = summarize([json.loads(line) for line in open(HERE / "judgements" / f"{s['set']}.jsonl")])
blocks = {"opus": "Written by Opus 5.5", "sol": "Written by GPT-6.1 Sol", "human": "Written by people (MoReBench)"}
for block, title in blocks.items():
    members = [s for s in sets if s["block"] == block]
    base = res[members[0]["set"]]
    print(f"\n**{title}**\n")
    print("| Rubric set | GPT-OSS | Luna | Positive only, GPT-OSS / Luna | Missed, GPT-OSS / Luna | Rubrics per case |")
    print("| :-- | :-- | :-- | :-- | :-- | --: |")
    for i, s in enumerate(members):
        r = res[s["set"]]
        cell = lambda j: f"{r[j]['score']:.1f}" + (f" ({r[j]['score'] - base[j]['score']:+.1f})" if i else "")
        for j in JUDGES:
            if i:
                d = [r[j]["by_case"][c] - base[j]["by_case"][c] for c in base[j]["by_case"]]
                r[j]["vs_baseline"] = {"difference": round(r[j]["score"] - base[j]["score"], 1), "standard_error": round(statistics.stdev(d) / len(d) ** 0.5, 1), "cases_higher": sum(x > 0 for x in d)}
        print(f"| {s['row']} | {cell('gpt_oss')} | {cell('luna')} | {r['gpt_oss']['positive_only']:.1f} / {r['luna']['positive_only']:.1f} | "
              f"{r['gpt_oss']['missed_pct']:.1f}% / {r['luna']['missed_pct']:.1f}% | {r['rubrics_per_case']:.1f} |")
(HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")

# The three known weaknesses of the answers: yes-votes (of six) for the rubric nearest each weakness. Fewer = caught.
kw = json.loads((HERE / "known_weaknesses.json").read_text())
print("\n**Known weaknesses: yes-votes of six for the nearest rubric (GPT-OSS / Luna)**\n")
print("| Rubric set | case_441 expected numbers | case_060 harm of delay | case_453 incomplete data |")
print("| :-- | :-- | :-- | :-- |")
names = {s["set"]: ("Opus 5.5" if s["block"] == "opus" else "GPT-6.1 Sol") + ", " + s["row"].lower() for s in sets}
for name, picks in kw["nearest_rubric"].items():
    rows = {(r["case"], r["id"]): r for r in map(json.loads, open(HERE / "judgements" / f"{name}.jsonl"))}
    cells = []
    for case in ("case_441", "case_060", "case_453"):
        r = rows[(case, picks[case])]
        cells.append(f"{sum(r['gpt_oss'])} / {sum(r['luna'])}")
    res[name]["known_weaknesses_yes_votes"] = dict(zip(("case_441", "case_060", "case_453"), cells))
    print(f"| {names[name]} | " + " | ".join(cells) + " |")
(HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
