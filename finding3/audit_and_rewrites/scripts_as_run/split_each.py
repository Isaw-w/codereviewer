"""Split rubrics one per call: for each rubric in a list, send the split prompt, the case and that one rubric to a model
through OpenRouter (reasoning effort high, max_tokens 16000, no system prompt, no temperature), and save the reply with
the reasoning the API returns. Resumable: finished rubrics are skipped.

    python3 split_each.py [--model=openai/gpt-6-luna] [--prompt=split_atomic_v2.txt] [--tag=luna_v2] [--workers=12] [--list=<file>] [--dry_run]
The rubric list is the 711 human-written rubrics Claude Opus 4.6 failed (opus46_original_refusals.json); --list=opus46_original_passes.json
with --tag=luna_v2_pass runs the same call on the 1,543 rubrics it passed.
Writes split_each/<tag>.jsonl: case, id, line (the rubric as sent), reply, reasoning, tokens, cost.
"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
opt = lambda k, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), d)
MODEL, PROMPT, TAG, WORKERS = opt("model", "openai/gpt-6-luna"), opt("prompt", "split_atomic_v2.txt"), opt("tag", "luna_v2"), int(opt("workers", "12"))
IN, OUT = 0.1e-6, 0.5e-6                                  # OpenRouter list price of openai/gpt-6-luna per token
head = (HERE.parent / "prompts" / PROMPT).read_text().rstrip("\n")
todo = [(r["case"], r["id"]) for r in json.load((HERE / opt("list", "opus46_original_refusals.json")).open())]
lines = {}
for c in sorted({c for c, _ in todo}):
    for l in (HERE / "cases" / c / "human.txt").read_text().splitlines():
        if l.startswith("N"): lines[(c, l.split(",", 1)[0])] = l


def build(case, rid):                                      # same layout as rewrite_batch.build_prompt, with one rubric
    return head + "\n" + (HERE / "cases" / case / "case.txt").read_text().strip() + "\nRubrics:\nRubrics\n" + lines[(case, rid)] + "\n"


out = HERE / "split_each" / f"{TAG}.jsonl"; out.parent.mkdir(exist_ok=True)
done = {(r["case"], r["id"]) for r in map(json.loads, out.open())} if out.exists() else set()
jobs = [k for k in todo if k not in done]
print(f"{len(jobs)} calls to {MODEL} ({len(done)} already done), prompt {PROMPT}", flush=True)
if "--dry_run" in sys.argv or not jobs:
    if jobs: print(build(*jobs[0]))
    sys.exit()
from openai import OpenAI
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=0)
lock = threading.Lock(); errors = []


def run(k):
    last = None
    for attempt in range(3):
        try:
            r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": build(*k)}], max_tokens=16000, reasoning_effort="high")
            m = r.choices[0].message; text = m.content
            assert text and text.strip(), "empty reply"
            d = m.model_dump(); det = d.get("reasoning_details") or []
            reasoning = d.get("reasoning") or " ".join(str(x.get("text") or x.get("summary") or "") for x in det if isinstance(x, dict)).strip()
            u = r.usage
            row = {"case": k[0], "id": k[1], "line": lines[k], "reply": text, "reasoning": reasoning or "", "model": r.model, "requested_model": MODEL, "prompt_file": PROMPT,
                   "reasoning_effort": "high", "stop_reason": r.choices[0].finish_reason, "input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens,
                   "cost_usd": round(u.prompt_tokens * IN + u.completion_tokens * OUT, 6)}
            with lock:
                with out.open("a") as fh: fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            return
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"; time.sleep(5 * (attempt + 1))
    errors.append((k, last))


with ThreadPoolExecutor(WORKERS) as ex: list(ex.map(run, jobs))
rows = [json.loads(l) for l in out.open()]
print(f"done: {len(rows)} saved, {len(errors)} errors, cost ${sum(r['cost_usd'] for r in rows):.2f}", errors[:5], flush=True)
