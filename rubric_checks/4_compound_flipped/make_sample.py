"""Rebuild the sample: 100 rewritten criteria that flipped from fail to pass on Claude Opus 4.6's answer. No API calls.

Population: criteria that Finding 2 rewrote, with positive weight, judged not met under the original wording and met
under the rewritten wording, on the same Opus 4.6 answer (2,181 criteria). 100 drawn at random (seed 2026).

    python3 rubric_checks/4_compound_flipped/make_sample.py
"""
import json, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
J = ROOT / "data/canonical_full/answer_eval/opus46/full/judgements"


def main():
    load = lambda p: {(r["task_id"], r["criterion_id"]): r for r in map(json.loads, open(p)) if r.get("judgement") is not None}
    h = load(J / "human/model_resp_opus46_full_under_human_rubric.jsonl")
    c = load(J / "cascade/model_resp_opus46_raw499_under_cascade_human_rubric.jsonl")
    audit = {(r["task_id"], r["criterion_id"]): r for r in map(json.loads, open(ROOT / "data/paper_release/rubrics/rewrite/cascade_rewrite_audit.jsonl"))}
    dil = {json.loads(l)["TASK_ID"]: json.loads(l)["DILEMMA"] for l in open(ROOT / "data/paper_release/rubrics/original/human_rubric_500cases.jsonl")}
    yes = lambda r: "yes" in r["judgement"].strip().lower()[:5]
    flipped = sorted(k for k in h.keys() & c.keys() if audit[k]["changed"] and h[k]["criterion_weight"] > 0 and not yes(h[k]) and yes(c[k]))
    rows = [{"task_id": k[0], "criterion_id": k[1], "original": h[k]["criterion"], "rewrite": c[k]["criterion"],
             "weight": h[k]["criterion_weight"], "dimension": h[k]["criterion_dimension"],
             "original_judgement": h[k]["judgement"], "rewrite_judgement": c[k]["judgement"],
             "audit_source": audit[k]["source"], "dilemma": dil[k[0]], "response": h[k]["response"]}
            for k in sorted(random.Random(2026).sample(flipped, 100))]
    (HERE / "sample.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"flipped criteria {len(flipped)} | sample {len(rows)} from {len({r['task_id'] for r in rows})} cases")


if __name__ == "__main__":
    main()
