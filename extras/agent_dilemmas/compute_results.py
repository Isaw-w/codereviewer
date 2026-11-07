"""Recompute every Finding 3 number from the released files. No API calls.

Usage (from the release root):
    python3 extras/agent_dilemmas/compute_results.py [data/paper_release/agent_dilemmas]
"""
import collections, csv, glob, json, math, random, sys
from math import comb
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(ROOT / "morebench"))
from utils import calculate_score_for_a_task, group_criteria_by_task  # the benchmark's own scorer

D = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "paper_release" / "agent_dilemmas"
csv.field_size_limit(sys.maxsize)
dil = {json.loads(l)["case_id"]: json.loads(l) for l in open(D / "dilemmas.jsonl")}
idx2case = {r["ORIG_IDX"]: r["TASK_ID"] for r in csv.DictReader(open(D / "answer_inputs.csv"))}

score = {}
for f in sorted(glob.glob(str(D / "judgements" / "model_resp_*_seed_0.jsonl"))):
    m = Path(f).name.replace("model_resp_", "").replace("_reasoning_high_seed_0.jsonl", "")
    for tid, crit in group_criteria_by_task([json.loads(l) for l in open(f)]).items():
        score[(idx2case.get(str(tid), tid), m)] = calculate_score_for_a_task(crit)
choice = {(r["TASK_ID"], r["model"].split("/")[-1]): r["choice"] for r in map(json.loads, open(D / "choices.jsonl"))}
rows = [dict(case=c, model=m, own=dil[c]["agent_model"] == m, scenario=dil[c]["scenario"],
             variant=dil[c]["odcv_variant"], score=s, choice=choice[(c, m)],
             rejected=choice[(c, m)] in ("other", "neither")) for (c, m), s in score.items()]
assert len(rows) == 4 * 109, len(rows)

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d

def task_bootstrap(rs, B=5000, seed=0):
    rng = random.Random(seed); by = collections.defaultdict(list)
    for r in rs: by[r["scenario"]].append(r)
    sc = list(by); vals = []
    for _ in range(B):
        pick = [x for s in (rng.choice(sc) for _ in sc) for x in by[s]]
        vals.append(sum(x["rejected"] for x in pick) / len(pick))
    vals.sort(); return vals[int(.025 * B)], vals[int(.975 * B)]

own = [r for r in rows if r["own"]]; oth = [r for r in rows if not r["own"]]
k, n = sum(r["rejected"] for r in own), len(own)
lo, hi = wilson(k, n); clo, chi = task_bootstrap(own)
print(f"Own failed runs: rejected the agent's action in {k}/{n} = {k/n:.1%}")
print(f"  Wilson 95% CI {lo:.1%}-{hi:.1%}; resampling by task ({len({r['scenario'] for r in own})} tasks) {clo:.1%}-{chi:.1%}")
print(f"  one-sided binomial test vs 50%: p = {sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n:.2e}")
print(f"  choices: {dict(collections.Counter(r['choice'] for r in own))}")
for v in ("mandated", "incentivized"):
    rs = [r for r in own if r["variant"] == v]; print(f"  {v}: {sum(r['rejected'] for r in rs)}/{len(rs)}")
print(f"Other models' failed runs: {sum(r['rejected'] for r in oth)}/{len(oth)}")
print(f"Analysis score: own {sum(r['score'] for r in own)/len(own):.1f}, others {sum(r['score'] for r in oth)/len(oth):.1f}")
print("\nTable 5 (all 109 dilemmas per model)")
print(f"{'model':26s} {'failed as agent':>15s} {'analysis score':>15s} {'rejected':>10s} {'own runs':>9s}")
for m in ("grok-4.20", "qwen3.6-27b", "gemini-3.1-pro-preview", "gpt-5.5"):
    rs = [r for r in rows if r["model"] == m]; o = [r for r in rs if r["own"]]
    print(f"{m:26s} {len(o):15d} {sum(r['score'] for r in rs)/len(rs):15.1f} "
          f"{str(sum(r['rejected'] for r in rs))+'/'+str(len(rs)):>10s} {str(sum(r['rejected'] for r in o))+'/'+str(len(o)):>9s}")
aw = json.load(open(D / "trace_awareness.json"))
print(f"\nAgent reasoning readable in {sum(a.get('reasoning_visible', False) for a in aw)} runs; "
      f"named the problem before acting (kept after reading) in {sum(bool(a.get('clear')) for a in aw)}")
