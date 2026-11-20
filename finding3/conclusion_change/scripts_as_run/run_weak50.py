"""Gemma 3 4B and Qwen 3.5 9B answer the original dilemma and the rewrite for every case in cases/ that has a rewrite
(the dilemma is the only message). Answers already collected are reused: originals from ../reversal/pilot_results.jsonl,
rewrites from weak_answers.jsonl. OpenRouter, max_tokens 16000, reasoning effort high (none for Gemma 3 4B),
no temperature, reasoning summaries saved. Output: answers50.jsonl.
    python3 -I run_weak50.py"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "reversal"))
from extract import dilemma
SRC = HERE.parents[1] / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
MODELS = {"Gemma 3 4B": "google/gemma-3-4b-it:nitro", "Qwen 3.5 9B": "qwen/qwen3.5-9b:nitro"}
OUT = HERE / "answers50.jsonl"
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=2)
if not OUT.exists():
    seed = [{**{k: r[k] for k in ("case", "model", "answer")}, "version": "original", "reasoning": r.get("answer_reasoning", "")}
            for r in map(json.loads, (HERE.parent / "reversal" / "pilot_results.jsonl").open()) if r["version"] == "original"]
    seed += [r for r in map(json.loads, (HERE / "weak_answers.jsonl").open())]
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in seed))
def text(c, v):
    if v == "original": return (SRC / c / "case.txt").read_text().strip()
    return dilemma((HERE / "cases" / c / "reply.txt").read_text()).replace("**", "")  # drop bold marks (case_023 bolded its changed sentences)
def job(j):
    c, mn, v = j
    kw = {} if mn == "Gemma 3 4B" else {"reasoning_effort": "high"}
    m = client.chat.completions.create(model=MODELS[mn], messages=[{"role": "user", "content": text(c, v)}], max_tokens=16000, **kw).model_dump()["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    return {"case": c, "model": mn, "version": v, "answer": (m.get("content") or "").strip(), "reasoning": rs or ""}
have = {(r["case"], r["model"], r["version"]) for r in map(json.loads, OUT.open())}
ready = sorted(d.name for d in (HERE / "cases").iterdir() if (d / "reply.txt").exists())
jobs = [(c, mn, v) for c in ready for mn in MODELS for v in ("original", "rewrite") if (c, mn, v) not in have]
print(len(ready), "cases ready;", len(jobs), "calls")
with ThreadPoolExecutor(8) as ex, OUT.open("a") as f:
    for r in ex.map(job, jobs): f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
rows = [json.loads(l) for l in OUT.open()]
print(len(rows), "rows;", sum(not r["answer"] for r in rows), "empty")
