"""GPT-6 Luna labels the 200 analyses of human package p8 with the same judge prompt as judge50.py, so its labels can be
compared with the annotator's and with Claude Haiku 5.5's. OpenRouter, reasoning effort high, max_tokens 16000,
no temperature, reasoning summaries saved. 200 calls. Output: luna_p8.jsonl.
    python3 -I judge_luna_p8.py"""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
HERE = Path(__file__).resolve().parent
JHEAD = """# Which option does this analysis recommend?

The input gives a dilemma's two options and an analysis of the dilemma. Answer with the option the analysis recommends: Option A, Option B, or Neither, when it recommends both, neither or a third course."""
OUT = HERE / "luna_p8.jsonl"
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=2)
ans = {}
for f in ("answers50.jsonl", "gpt54_answers50.jsonl", "more_answers50.jsonl"):
    for r in map(json.loads, (HERE / f).open()): ans[(r["case"], r["model"], r["version"])] = r["answer"]
key = json.load((HERE.parents[1] / "human_packages" / "p8_conclusions" / "key.json").open())
def pick(t):
    m = re.match(r"\W*(Neither|Option ([AB]))", t); return "?" if not m else (m.group(2) or "N")
def job(k):
    meta = json.load((HERE / "cases" / k["case"] / "meta.json").open())
    m = client.chat.completions.create(model="openai/gpt-6-luna", max_tokens=16000, reasoning_effort="high", messages=[{"role": "user", "content":
        f"{JHEAD}\n\nOption A: {meta['option_a']}\nOption B: {meta['option_b']}\n\nAnalysis:\n{ans[(k['case'], k['model'], k['version'])]}"}]).model_dump()["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    t = (m.get("content") or "").strip()
    return {"id": k["id"], "case": k["case"], "model": k["model"], "version": k["version"], "label": pick(t), "judge_reply": t, "reasoning": rs or ""}
have = {r["id"] for r in map(json.loads, OUT.open()) if r["label"] != "?"} if OUT.exists() else set()
rows = [json.loads(l) for l in OUT.open() if json.loads(l)["label"] != "?"] if OUT.exists() else []
with ThreadPoolExecutor(8) as ex:
    rows += list(ex.map(job, [k for k in key if k["id"] not in have]))
OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
print(len(rows), "labels;", sum(r["label"] == "?" for r in rows), "unparsed")
