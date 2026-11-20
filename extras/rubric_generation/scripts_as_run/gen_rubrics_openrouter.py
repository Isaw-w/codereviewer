"""The rubric writer with another model through OpenRouter: the same ten cases, the same prompt files and the same
prompt (the file, then the dilemma) as gen_rubrics_batch.py, one call per case and tag. Reasoning effort high, to match
the Opus 5.5 writer's effort high; max_tokens 32000; no system prompt, no tools, no temperature.

    python3 gen_rubrics_openrouter.py <model id> --tags=sol76a:prompt_v76.txt,sol78a:prompt_v78.txt [--dry_run]
Writes test_mb/<case>/prompt_<tag>.txt, reply_<tag>.txt, reply_<tag>.meta.json. Only (case, tag) pairs without a reply
file are sent. Prices for the cost line are read from the arguments --in_price= and --out_price= (dollars per token).
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI

HERE = Path(__file__).resolve().parent
MB = HERE / "test_mb"
CASES = ["060", "163", "257", "488", "262", "332", "441", "052", "453", "114"]
opt = lambda k, d=None: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), d)
model = [a for a in sys.argv[1:] if not a.startswith("--")][0]
tags = dict(t.split(":") for t in opt("tags").split(","))
IN, OUT = float(opt("in_price", 0)), float(opt("out_price", 0))
jobs = []
for tag, prompt_file in tags.items():
    head = (HERE / prompt_file).read_text().rstrip("\n")
    assert head.endswith("Dilemma:"), prompt_file
    for c in CASES:
        f = MB / f"case_{c}"
        if not (f / f"reply_{tag}.txt").exists():
            jobs.append((f, tag, head + "\n" + (f / "case.txt").read_text().strip() + "\n"))
print(f"{len(jobs)} calls to {model}", flush=True)
if "--dry_run" in sys.argv or not jobs:
    if jobs: print(jobs[0][2])
    sys.exit()
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=900, max_retries=0)


def run(job):
    f, tag, prompt = job
    last = None
    for attempt in range(3):
        try:
            r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}], max_tokens=32000, reasoning_effort="high")
            text = r.choices[0].message.content
            assert text and text.strip(), "empty reply"
            (f / f"prompt_{tag}.txt").write_text(prompt); (f / f"reply_{tag}.txt").write_text(text)
            u = r.usage
            (f / f"reply_{tag}.meta.json").write_text(json.dumps({"task_id": f.name, "model": r.model, "requested_model": model, "route": "openrouter", "reasoning_effort": "high",
                "stop_reason": r.choices[0].finish_reason, "input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens,
                "cost_usd": round(u.prompt_tokens * IN + u.completion_tokens * OUT, 4)}, indent=1))
            return None
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"; time.sleep(5 * (attempt + 1))
    return (f.name, tag, last)


with ThreadPoolExecutor(8) as ex:
    bad = [b for b in ex.map(run, jobs) if b]
cost = sum(json.loads(p.read_text())["cost_usd"] for tag in tags for p in MB.glob(f"case_*/reply_{tag}.meta.json"))
print(f"written {len(jobs) - len(bad)}; failed {len(bad)}", bad[:5], f"; cost ${cost:.2f}", flush=True)
