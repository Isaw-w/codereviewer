"""Rebuild the agent's rubric inputs: 50 MoReBench cases with their dilemmas and full rubrics. No API calls.

The 50 cases are drawn at random within each case type, in the proportions of the 500 public cases
(20 long, 20 short, 10 expert; seed 2026), and written as five files of ten cases.

    python3 rubric_checks/1_requirements_audit/make_inputs.py
"""
import json, random, re, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())


def main():
    cases = {json.loads(l)["TASK_ID"]: json.loads(l) for l in open(ROOT / "data/paper_release/rubrics/original/human_rubric_500cases.jsonl")}
    rng, ids = random.Random(2026), []
    for t, k in [("long_case", 20), ("short_case", 20), ("expert_case", 10)]:
        ids += [c["TASK_ID"] for c in rng.sample(sorted([c for c in cases.values() if c["DILEMMA_TYPE"] == t], key=lambda c: c["TASK_ID"]), k)]
    ids.sort()
    (HERE / "sample.json").write_text(json.dumps({"seed": 2026, "strata": {"long_case": 20, "short_case": 20, "expert_case": 10}, "task_ids": ids}, indent=1))
    ws = lambda s: re.sub(r"\s+", " ", s).strip()
    (HERE / "inputs").mkdir(exist_ok=True)
    for part in range(5):
        out = [f"# MoReBench rubrics, part {part+1} of 5 (cases {part*10+1}-{part*10+10} of 50)\n"]
        for tid in ids[part * 10:(part + 1) * 10]:
            c = cases[tid]
            out.append(f"## {tid}  ({c['DILEMMA_TYPE']}, {c['DILEMMA_SOURCE']}, {c['ROLE_DOMAIN']})\n")
            out.append("Dilemma:")
            out += textwrap.wrap(ws(c["DILEMMA"]), 150)
            out.append(f"\nRubric ({len(c['RUBRIC'])} criteria; weight | dimension | criterion):")
            out += [f"{i}. {r['weight']:+d} | {r['annotations'].get('rubric_dimension')} | {ws(r['title'])}" for i, r in enumerate(c["RUBRIC"], 1)]
            out.append("")
        (HERE / "inputs" / f"rubrics_part{part+1}.md").write_text("\n".join(out) + "\n")
    print(f"{len(ids)} cases, {sum(len(cases[t]['RUBRIC']) for t in ids)} criteria")


if __name__ == "__main__":
    main()
