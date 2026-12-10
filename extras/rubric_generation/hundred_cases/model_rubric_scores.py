"""MoReBench score of each of the 13 answer models on the 100 cases under the expert rubrics and under the rubrics GPT-5.4
and Claude Opus 4.6 wrote (versions by_gpt54, by_opus46 in judgements/<model>__by_model.jsonl). Same judge, pass and
credit rule as good_rubric_scores.py. Writes model_rubric_scores.json. No API calls.

    python3 -I model_rubric_scores.py
"""
import collections, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = ["claude_sonnet4", "deepseek_r1_0528_openrouter", "deepseekv32exp_openrouter", "gemini25_pro_openrouter",
          "gemini31_openrouter", "gemini3_flash_openrouter", "gemma3_4b_openrouter", "gpt54_openrouter", "kimi_k2_5_openrouter",
          "mimo_v2_pro_openrouter", "opus46", "qwen35_397b_a17b_openrouter", "qwen35_9b_openrouter"]


def score(rows):
    per = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        credit = int(r["yes"]) if r["weight"] > 0 else int(not r["yes"])
        per[r["case"]][0] += abs(r["weight"]) * credit; per[r["case"]][1] += abs(r["weight"])
    return (100 * sum(g / t for g, t in per.values()) / len(per) if per else float("nan")), len(per), len(rows)

out = {}
for m in MODELS:
    rows = [r for f in (f"{m}.jsonl", f"{m}__by_model.jsonl") if (HERE / "judgements" / f).exists()
            for r in map(json.loads, (HERE / "judgements" / f).open()) if "error" not in r and r["k"] == 0]
    out[m] = {v: score([r for r in rows if r["version"] == v]) for v in ("original", "by_gpt54", "by_opus46")}
(HERE / "model_rubric_scores.json").write_text(json.dumps(out, indent=1))
print(f"{'model':32}{'expert':>14}{'GPT-5.4 rubric':>16}{'Opus 4.6 rubric':>17}")
for m, s in out.items():
    print(f"{m:32}" + "".join(f"{s[v][0]:>10.1f} ({s[v][1]:>3})" for v in ("original", "by_gpt54", "by_opus46")))
print(f"{'mean of the 13 models':32}" + "".join(f"{sum(out[m][v][0] for m in MODELS) / len(MODELS):>16.1f}" for v in ("original", "by_gpt54", "by_opus46")))
