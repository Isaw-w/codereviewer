"""The 100-case rewrite with GPT-6.1 Sol through OpenRouter: the prompt rewrite_batch.py built for each case
(cases/<case>/prompt.txt, the same text Opus 5.5 received), one direct call per case. Request settings are those of the
ten-case run (scripts_as_run/review_openrouter.py): reasoning effort high, max_tokens 32000, no system prompt, no tools,
no temperature. The reply's reasoning field is kept when the API returns one.

    python3 rewrite_openrouter.py [--dry_run | --recut]
Writes cases/<case>/reply_sol_raw.txt (the reply), reply_sol.txt (the rubric list only) and meta_sol.json; skips cases
already done. --recut rebuilds every reply_sol.txt from reply_sol_raw.txt and sends nothing.
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rubric_list import cut

MODEL, IN, OUT = "openai/gpt-6.1-sol", 2e-6, 10e-6
folders = sorted((HERE / "cases").glob("case_*")); assert len(folders) == 100
if "--recut" in sys.argv:
    bad = []
    for f in folders:
        body, problem = cut((f / "reply_sol_raw.txt").read_text())
        if problem: bad.append((f.name, problem)); (f / "reply_sol.txt").unlink(missing_ok=True)
        else: (f / "reply_sol.txt").write_text(body)
    print(f"recut {len(folders) - len(bad)} replies; problems: {len(bad)}", bad); sys.exit()
jobs = [f for f in folders if not (f / "reply_sol.txt").exists()]
print(f"{len(jobs)} calls to {MODEL}", flush=True)
if "--dry_run" in sys.argv or not jobs:
    sys.exit()
from openai import OpenAI
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=900, max_retries=0)


def run(f):
    last = None
    for attempt in range(3):
        try:
            r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": (f / "prompt.txt").read_text()}],
                                               max_tokens=32000, reasoning_effort="high")
            m = r.choices[0].message; text = m.content
            assert text and text.strip(), "empty reply"
            d = m.model_dump(); det = d.get("reasoning_details") or []
            reasoning = d.get("reasoning") or " ".join(str(x.get("text") or x.get("summary") or "") for x in det if isinstance(x, dict)).strip()
            u = r.usage
            (f / "reply_sol_raw.txt").write_text(text)
            (f / "meta_sol.json").write_text(json.dumps({"task_id": f.name, "model": r.model, "requested_model": MODEL, "route": "openrouter",
                "reasoning_effort": "high", "stop_reason": r.choices[0].finish_reason, "input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens,
                "cost_usd": round(u.prompt_tokens * IN + u.completion_tokens * OUT, 4), "reasoning": reasoning or ""}, indent=1, ensure_ascii=False))
            if r.choices[0].finish_reason != "stop":
                return (f.name, f"finish_reason {r.choices[0].finish_reason}")
            body, problem = cut(text)
            if problem:
                return (f.name, problem)
            (f / "reply_sol.txt").write_text(body)
            return None
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"; time.sleep(5 * (attempt + 1))
    return (f.name, last)


with ThreadPoolExecutor(8) as ex:
    bad = [b for b in ex.map(run, jobs) if b]
cost = sum(json.loads(p.read_text())["cost_usd"] for p in (HERE / "cases").glob("case_*/meta_sol.json"))
print(f"written {len(jobs) - len(bad)}; problems {len(bad)}", bad[:10], f"; cost ${cost:.2f}", flush=True)
