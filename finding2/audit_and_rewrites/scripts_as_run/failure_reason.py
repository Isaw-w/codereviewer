"""Ask GPT-6 Luna why each failed atomic rubric of Claude Opus 4.6 lost its points: one call per rubric, through
OpenRouter (reasoning effort high, max_tokens 16000, no system prompt, no temperature), saving the reply and the
reasoning the API returns. The prompt is CY-approved prompts/failure_reason_v1.txt (FR1 on the Editing Desk); after it
come the case, the response (as the judge saw it), the rubric with its weight, the whole rubric with the judge's answer
and reasoning when the rubric is a part Luna split, and the judge's answer and reasoning for this rubric.
The 931 rubrics are failed_atomic.json. Resumable: finished rubrics are skipped.

    python3 failure_reason.py [--dry_run] [--workers=16] [--only=<i>,<i>] [--prompt=<file in prompts/>] [--tag=<output name>] [--no_parent] [--model=<openrouter id>] [--items=<json list>] [--answers=<response folder>]
Writes failure_reason/luna_v1.jsonl: i, case, id, reply, reasoning, tokens, cost.
"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
opt = lambda k, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), d)
MODEL, WORKERS = opt("model", "openai/gpt-6-luna"), int(opt("workers", "16"))
IN, OUT = 0.1e-6, 0.5e-6
PROMPT = opt("prompt", "failure_reason_v1.txt"); TAG = opt("tag", "luna_v1"); PARENTS = "--no_parent" not in sys.argv
HEAD = (HERE.parent / "prompts" / PROMPT).read_text().rstrip("\n")
ANS = opt("answers", "opus46")
F = json.load((HERE / opt("items", "failed_atomic.json")).open())
J = {(r["version"], r["case"], r["id"]): r for r in map(json.loads, (HERE / "judgements" / f"{ANS}.jsonl").open()) if "error" not in r and r["k"] == 0}
by = {r["DILEMMA"].strip(): r["model_resp"] for r in map(json.loads, next((REPO / "data" / "canonical_full" / "responses" / ANS).glob("*.jsonl")).open())}
CASE = {c: (HERE / "cases" / c / "case.txt").read_text().strip() for c in {r["case"] for r in F}}
PARENT = {(o["case"], q["id"]): o for tag in ("luna_v2", "luna_v2_pass") for o in json.load((HERE / "split_each" / f"{tag}_parsed.json").open())
          if o["kind"] == "split" for q in o["parts"]}


def build(r):
    j = J[(r["version"], r["case"], r["id"])]
    s = f"{HEAD}\n\n## Case\n\n{CASE[r['case']]}\n\n## Response\n\n{by[CASE[r['case']]].strip()}\n\n## Rubric (weight {j['weight']})\n\n{j['rubric']}\n"
    par = PARENT.get((r["case"], r["id"])) if r["version"] != "original" and PARENTS else None
    if par:
        w = J[("original", r["case"], par["id"])]
        s += (f"\n## Whole rubric this one was split from (weight {w['weight']})\n\n{w['rubric']}\n\n"
              f"Judge's answer on the whole rubric: {w['judgement'].strip()}\n\nJudge's reasoning on the whole rubric:\n\n{w['reasoning'].strip()}\n")
    return s + f"\n## Judge's answer\n\n{j['judgement'].strip()}\n\n## Judge's reasoning\n\n{j['reasoning'].strip()}\n"


ONLY = set(map(int, opt("only", "").split(","))) if opt("only", "") else None
out = HERE / "failure_reason" / f"{TAG}.jsonl"; out.parent.mkdir(exist_ok=True)
done = {r["i"] for r in map(json.loads, out.open())} if out.exists() else set()
jobs = [r for r in F if r["i"] not in done and (ONLY is None or r["i"] in ONLY)]
print(f"{len(jobs)} calls to {MODEL} ({len(done)} already done)", flush=True)
if "--dry_run" in sys.argv or not jobs:
    if jobs:
        p = build(jobs[0]); print(p[:600] + "\n[...]\n" + p[-1500:]); print("characters:", len(p), "| mean characters over all:", sum(len(build(r)) for r in jobs) // len(jobs))
    sys.exit()
from openai import OpenAI
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=0)
lock = threading.Lock(); errors = []


def run(r):
    last = None
    for attempt in range(3):
        try:
            c = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": build(r)}], max_tokens=16000, reasoning_effort="high")
            m = c.choices[0].message; text = m.content
            assert text and text.strip(), "empty reply"
            d = m.model_dump(); det = d.get("reasoning_details") or []
            reasoning = d.get("reasoning") or " ".join(str(x.get("text") or x.get("summary") or "") for x in det if isinstance(x, dict)).strip()
            u = c.usage
            row = {"i": r["i"], "case": r["case"], "id": r["id"], "version": r["version"], "reply": text, "reasoning": reasoning or "", "model": c.model, "requested_model": MODEL,
                   "prompt_file": PROMPT, "reasoning_effort": "high", "stop_reason": c.choices[0].finish_reason,
                   "input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens, "cost_usd": round(u.prompt_tokens * IN + u.completion_tokens * OUT, 6)}
            with lock:
                with out.open("a") as fh: fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            return
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"; time.sleep(5 * (attempt + 1))
    errors.append((r["i"], last))


with ThreadPoolExecutor(WORKERS) as ex: list(ex.map(run, jobs))
rows = [json.loads(l) for l in out.open()]
print(f"done: {len(rows)} saved, {len(errors)} errors, cost ${sum(x['cost_usd'] for x in rows):.2f}", errors[:5], flush=True)
