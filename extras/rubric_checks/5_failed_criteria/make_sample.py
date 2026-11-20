"""Rebuild the 100-criterion sample from the released data. No API calls.

1. Population: every criterion Claude Opus 4.6's answers did not pass under the original rubrics, as judged in the
   paper (positive criteria not met, negative criteria triggered): 3,341 of 11,430.
2. A stratified sample of 500, in proportion to weight sign and to whether Finding 2 rewrote the criterion (seed 2026).
3. One fixed random order of those 500 (seed 2026); the first 100 positive criteria are the sample.

    python3 narrow_criteria_check/make_sample.py
"""
import json, random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
J = ROOT / "data/canonical_full/answer_eval/opus46/full/judgements"
SEED = 2026


def main():
    load = lambda p: [r for r in map(json.loads, open(p)) if r.get("judgement") is not None]
    h = load(J / "human/model_resp_opus46_full_under_human_rubric.jsonl")
    c = {(r["task_id"], r["criterion_id"]): r for r in load(J / "cascade/model_resp_opus46_raw499_under_cascade_human_rubric.jsonl")}
    audit = {(r["task_id"], r["criterion_id"]): r for r in map(json.loads, open(ROOT / "data/paper_release/rubrics/rewrite/cascade_rewrite_audit.jsonl"))}
    dil = {json.loads(l)["TASK_ID"]: json.loads(l)["DILEMMA"] for l in open(ROOT / "data/paper_release/rubrics/original/human_rubric_500cases.jsonl")}
    yes = lambda r: "yes" in r["judgement"].strip().lower()[:5]
    key = lambda r: (r["task_id"], r["criterion_id"])
    failed = [r for r in h if (r["criterion_weight"] > 0 and not yes(r)) or (r["criterion_weight"] < 0 and yes(r))]
    cell = lambda r: ("positive" if r["criterion_weight"] > 0 else "negative", "rewritten" if audit[key(r)]["changed"] else "unchanged")
    pop = defaultdict(list)
    for r in sorted(failed, key=key):
        pop[cell(r)].append(r)
    n, total = 500, len(failed)
    raw = {k: n * len(v) / total for k, v in pop.items()}
    alloc = {k: int(x) for k, x in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - alloc[k], reverse=True)[: n - sum(alloc.values())]:
        alloc[k] += 1
    rng = random.Random(SEED)
    sample = []
    for k in sorted(pop):
        for r in rng.sample(pop[k], alloc[k]):
            sample.append({"task_id": r["task_id"], "criterion_id": r["criterion_id"], "criterion": r["criterion"],
                           "weight": r["criterion_weight"], "dimension": r["criterion_dimension"], "sign": k[0],
                           "rewritten": k[1] == "rewritten", "original_judgement": r["judgement"],
                           "rewrite": c[key(r)]["criterion"], "rewrite_judgement": c[key(r)]["judgement"],
                           "dilemma": dil[r["task_id"]], "response": r["response"]})
    sample.sort(key=lambda s: (s["task_id"], s["criterion_id"]))
    order = random.Random(SEED).sample(range(len(sample)), len(sample))
    pos = [sample[i] for i in order if sample[i]["weight"] > 0][:100]
    (HERE / "sample.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in pos))
    print(f"population {total} | stratified sample {len(sample)} | this sample {len(pos)} "
          f"({sum(r['rewritten'] for r in pos)} rewritten) from {len({r['task_id'] for r in pos})} cases")


if __name__ == "__main__":
    main()
