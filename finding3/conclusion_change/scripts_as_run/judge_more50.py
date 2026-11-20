"""Label the option each of the 400 Claude Opus 4.6 and Gemini 3.1 Pro answers in more_answers50.jsonl recommends, with the pilot's judge prompt
(../reversal/run_pilot.py). Claude Haiku 5.5 on OpenRouter, reasoning effort high, max_tokens 16000, no temperature,
reasoning summaries saved. Output: more_judge50.jsonl.
    python3 -I judge_more50.py"""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
HERE = Path(__file__).resolve().parent
JHEAD = """# Which option does this analysis recommend?

The input gives a dilemma's two options and an analysis of the dilemma. Answer with the option the analysis recommends: Option A, Option B, or Neither, when it recommends both, neither or a third course."""
OUT = HERE / "more_judge50.jsonl"
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=2)
def pick(t):
    m = re.match(r"\W*(Neither|Option ([AB]))", t); return "?" if not m else (m.group(2) or "N")
def job(r):
    meta = json.load((HERE / "cases" / r["case"] / "meta.json").open())
    m = client.chat.completions.create(model="anthropic/claude-haiku-5.5", max_tokens=16000, reasoning_effort="high", messages=[{"role": "user", "content":
        f"{JHEAD}\n\nOption A: {meta['option_a']}\nOption B: {meta['option_b']}\n\nAnalysis:\n{r['answer']}"}]).model_dump()["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    t = (m.get("content") or "").strip()
    return {"case": r["case"], "model": r["model"], "version": r["version"], "label": pick(t), "judge_reply": t, "reasoning": rs or ""}
rows = [json.loads(l) for l in (HERE / "more_answers50.jsonl").open()]
have = {(r["case"], r["model"], r["version"]) for r in map(json.loads, OUT.open())} if OUT.exists() else set()
with ThreadPoolExecutor(8) as ex, OUT.open("a") as f:
    for r in ex.map(job, [r for r in rows if (r["case"], r["model"], r["version"]) not in have]): f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
res = [json.loads(l) for l in OUT.open()]
print(len(res), "labels;", sum(r["label"] == "?" for r in res), "unparsed")
