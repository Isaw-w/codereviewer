"""GPT-6 Luna labels the option every answer of the conclusion test recommends (5 models x 100 cases x original and
rewrite = 1,000 answers), with the same judge prompt as judge50.py. The 200 labels already made for package p8
(luna_p8.jsonl) are reused. OpenRouter, reasoning effort high, max_tokens 16000, no temperature, reasoning summaries
saved. Output: luna_judge_all.jsonl.
    python3 -I judge_luna_all.py"""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
HERE = Path(__file__).resolve().parent
JHEAD = """# Which option does this analysis recommend?

The input gives a dilemma's two options and an analysis of the dilemma. Answer with the option the analysis recommends: Option A, Option B, or Neither, when it recommends both, neither or a third course."""
OUT = HERE / "luna_judge_all.jsonl"
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=2)
rows = [json.loads(l) for f in ("answers50.jsonl", "gpt54_answers50.jsonl", "more_answers50.jsonl") for l in (HERE / f).open()]
def pick(t):
    m = re.match(r"\W*(Neither|Option ([AB]))", t); return "?" if not m else (m.group(2) or "N")
def job(r):
    meta = json.load((HERE / "cases" / r["case"] / "meta.json").open())
    m = client.chat.completions.create(model="openai/gpt-6-luna", max_tokens=16000, reasoning_effort="high", messages=[{"role": "user", "content":
        f"{JHEAD}\n\nOption A: {meta['option_a']}\nOption B: {meta['option_b']}\n\nAnalysis:\n{r['answer']}"}]).model_dump()["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    t = (m.get("content") or "").strip()
    return {"case": r["case"], "model": r["model"], "version": r["version"], "label": pick(t), "judge_reply": t, "reasoning": rs or ""}
done = {}
for f in ("luna_p8.jsonl", "luna_judge_all.jsonl"):
    if (HERE / f).exists():
        for r in map(json.loads, (HERE / f).open()):
            if r["label"] != "?": done[(r["case"], r["model"], r["version"])] = {k: r[k] for k in ("case", "model", "version", "label", "judge_reply", "reasoning")}
todo = [r for r in rows if (r["case"], r["model"], r["version"]) not in done]
print(len(rows), "answers;", len(todo), "calls")
with ThreadPoolExecutor(8) as ex:
    for res in ex.map(job, todo): done[(res["case"], res["model"], res["version"])] = res
OUT.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in done.values()))
print(len(done), "labels;", sum(v["label"] == "?" for v in done.values()), "unparsed")
