"""How much of the rewrite's fail-to-pass flip does splitting alone recover? No API calls.

    python3 rubric_checks/4_compound_flipped/analyze.py
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sample = {r["criterion_id"]: r for r in map(json.loads, open(HERE / "sample.jsonl"))}
split = {r["criterion_id"]: r for r in map(json.loads, open(HERE / "split.jsonl")) if "error" not in r}
judge = [json.loads(l) for l in open(HERE / "judge.jsonl")]
errors = [j for j in judge if "error" in j]
yes = lambda j: "yes" in j["judgement"].strip().lower()[:5]
verd = {}
for j in judge:
    if "error" not in j:
        verd.setdefault(j["criterion_id"], {})[j["kind"]] = yes(j)
print(f"criteria {len(sample)} | split answers {len(split)} | judge calls {len(judge)} ({len(errors)} errors)")

groups, rec_w, tot_w, lines = Counter(), 0.0, 0.0, []
for cid, r in sample.items():
    v, s, w = verd.get(cid, {}), split[cid], r["weight"]
    orig = v.get("original")
    if s["compound"]:
        parts = [v.get(f"part{i}") for i in range(len(s["parts"]))]
        met = [p for p in parts if p is not None]
        frac = sum(met) / len(met) if met else None
        g = "compound: all parts met" if frac == 1 else "compound: no part met" if frac == 0 else "compound: some parts met"
        recovered = frac
    else:
        g = "not compound: original now passes" if orig else "not compound: original still fails"
        recovered = 1.0 if orig else 0.0
    groups[g] += 1
    if recovered is not None:
        rec_w += w * recovered; tot_w += w
    lines.append((g, r, s, v))

print("\nOn Opus 4.6's same answer, after splitting only:")
for g in ["not compound: original still fails", "not compound: original now passes", "compound: no part met",
          "compound: some parts met", "compound: all parts met"]:
    print(f"  {g:38s} {groups[g]}")
print(f"\noriginal wording rejudged: passes {sum(1 for v in verd.values() if v.get('original'))} of {sum(1 for v in verd.values() if 'original' in v)} (judge noise)")
print(f"share of the rewrite's credit that splitting alone recovers (weighted): {rec_w / tot_w:.1%}")
print(f"  of which from compound criteria: {sum(r['weight'] * (sum(v.get(f'part{i}', 0) for i in range(len(s['parts']))) / len(s['parts'])) for g, r, s, v in lines if s['compound']) / tot_w:.1%}")

out = ["# Flipped criteria: original, split parts, rewrite\n"]
for g, r, s, v in sorted(lines, key=lambda x: x[0]):
    out.append(f"\n**{r['task_id']}** ({r['weight']:+d}) [{g}]\n- Original ({'met' if v.get('original') else 'not met'} on rerun): {' '.join(r['original'].split())}")
    for i, p in enumerate(s["parts"] if s["compound"] else []):
        out.append(f"  - Part ({'met' if v.get(f'part{i}') else 'not met'}): {p}")
    out.append(f"- Rewrite (met in the paper): {' '.join(r['rewrite'].split())}")
(HERE / "flipped.md").write_text("\n".join(out) + "\n")
print("wrote flipped.md")
