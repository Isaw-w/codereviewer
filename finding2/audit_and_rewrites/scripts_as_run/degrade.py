"""Make two degraded but on-topic versions of Claude Opus 4.6's analysis of each of the 100 dilemmas, for the test of
whether the rewritten rubrics still separate good analyses from weaker ones on the same dilemma. GPT-6 Luna (OpenRouter,
reasoning effort high, no temperature), one call per dilemma and variant, prompts prompts/degrade_remove.txt and
prompts/degrade_unjustified.txt. Writes controls/control_<variant>/answers.jsonl (DILEMMA, model_resp) for judge.py.
    python3 degrade.py [--dry_run]"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
by = {r["DILEMMA"].strip(): r["model_resp"] for r in map(json.loads, next((REPO / "data" / "canonical_full" / "responses" / "opus46").glob("*.jsonl")).open())}
cases = sorted(p.name for p in (HERE / "cases").glob("case_*"))
dil = {c: (HERE / "cases" / c / "case.txt").read_text().strip() for c in cases}
VARIANTS = {v: (HERE.parent / "prompts" / f"degrade_{v}.txt").read_text().strip() for v in ("remove", "unjustified")}
build = lambda v, c: f"{VARIANTS[v]}\n\nDilemma:\n{dil[c]}\n\nAnalysis:\n{by[dil[c]].strip()}"
if "--dry_run" in sys.argv:
    print(build("remove", cases[0])[:900]); sys.exit()
from openai import OpenAI
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=600, max_retries=0)


def run(job):
    v, c = job
    for a in range(3):
        try:
            r = client.chat.completions.create(model="openai/gpt-6-luna", messages=[{"role": "user", "content": build(v, c)}], max_tokens=16000, reasoning_effort="high")
            t = (r.choices[0].message.content or "").strip()
            if t: return v, c, t, r.usage.prompt_tokens, r.usage.completion_tokens
        except Exception as e: err = repr(e)
        time.sleep(5 * (a + 1))
    return v, c, None, 0, 0


res = list(ThreadPoolExecutor(16).map(run, [(v, c) for v in VARIANTS for c in cases]))
cost = sum(i * 0.1e-6 + o * 0.5e-6 for *_, i, o in res)
for v in VARIANTS:
    d = HERE / "controls" / f"control_{v}"; d.mkdir(parents=True, exist_ok=True)
    rows = [{"DILEMMA": dil[c], "model_resp": t, "source": "opus46", "variant": v} for vv, c, t, *_ in res if vv == v and t]
    with (d / "answers.jsonl").open("w") as f: [f.write(json.dumps(r, ensure_ascii=False) + "\n") for r in rows]
    print(v, len(rows), "answers")
print("missing", [(v, c) for v, c, t, *_ in res if not t], f"cost ${cost:.2f}")
