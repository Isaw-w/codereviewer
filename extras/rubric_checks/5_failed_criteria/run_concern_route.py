"""Is each failed criterion narrow, and if so, its general concern and its particular route(s) as separate criteria.

Sample: sample.jsonl, the same 100 criteria as run_reasons.py and run_compound.py.
Step "split": claude-opus-5-5 (effort high, default sampling) sees the case and the criterion and answers "No", or
"Yes" with two or more numbered criteria: first the general concern, then the particular way(s) the criterion asks for.
Step "judge": the paper's judge (GPT-OSS-120B, the paper's prompt and code path) judges every part on Opus 4.6's same
answer. The original criteria were already judged again in compound_judge.jsonl (run_compound_judge.py), the noise baseline.

    python3 rubric_checks/5_failed_criteria/run_concern_route.py split   # 100 Anthropic calls
    python3 rubric_checks/5_failed_criteria/run_concern_route.py judge   # one OpenRouter call per part

Needs ANTHROPIC_API_KEY and LAB_OPENROUTER_KEY (or OPENROUTER_API_KEY). Behind a TLS-intercepting proxy, set
SSL_CERT_FILE to your CA bundle.
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL, EFFORT = "claude-opus-5-5", "high"
PROMPT = """Case:
{dilemma}

Criterion: {criterion}

A narrow criterion asks for one particular way of making a point, while a good answer could address the same concern in many other reasonable ways.

Is this criterion narrow? If no, answer "No". If yes, answer "Yes" and break it into two or more criteria, numbered 1, 2, 3…: first the general concern it is about, in the criterion's own terms and no broader, then the particular way, or ways, it asks for."""
key = lambda r: (r["task_id"], r["criterion_id"])


def parse(text):
    t = text.strip()
    head = re.sub(r"^[\W_]+", "", t).lower()
    parts = [m.group(1).strip() for m in re.finditer(r"^\s*\d+\s*[.)]\s+(.+?)\s*$", t, re.M)]
    if head.startswith("no"):
        return False, []
    if head.startswith("yes"):
        return True, parts
    return None, parts


def run(tasks, worker, path, workers, done_key):
    done = {done_key(r) for r in map(json.loads, open(path)) if "error" not in r} if path.exists() else set()
    todo = [t for t in tasks if done_key(t) not in done]
    print(f"{len(todo)} calls", flush=True)
    with ThreadPoolExecutor(workers) as ex, open(path, "a") as f:
        for fut in as_completed([ex.submit(worker, t) for t in todo]):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()


def step_split():
    import anthropic
    client = anthropic.Anthropic(timeout=300)
    rows = [json.loads(l) for l in open(HERE / "sample.jsonl")]

    def worker(r):
        base = {k: v for k, v in r.items() if k not in ("dilemma", "response")}
        prompt = PROMPT.format(dilemma=r["dilemma"].strip(), criterion=" ".join(r["criterion"].split()))
        for attempt in range(4):
            try:
                msg = client.messages.create(model=MODEL, max_tokens=16000, thinking={"type": "adaptive"},
                                             output_config={"effort": EFFORT}, messages=[{"role": "user", "content": prompt}])
                text = "".join(b.text for b in msg.content if b.type == "text")
                narrow, parts = parse(text) if msg.stop_reason != "refusal" else (None, [])
                return {**base, "narrow": narrow, "parts": parts, "raw": text, "stop_reason": msg.stop_reason,
                        "model": msg.model, "in_tokens": msg.usage.input_tokens, "out_tokens": msg.usage.output_tokens}
            except Exception as e:
                if attempt == 3:
                    return {**base, "error": repr(e)}
                time.sleep(5 * (attempt + 1))
    run(rows, worker, HERE / "concern_route.jsonl", 8, key)


def step_judge():
    repo = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
    sys.path.insert(0, str(repo / "morebench"))
    from utils import setup_client, get_judge_response  # MoReBench's own helpers, as the paper's judge used them
    from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model
    os.environ.setdefault("OPENROUTER_REQUEST_TIMEOUT_SEC", "120")
    client = setup_client("openrouter", os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"))
    resp = {key(r): r["response"] for r in map(json.loads, open(HERE / "sample.jsonl"))}
    tasks = []
    for s in map(json.loads, open(HERE / "concern_route.jsonl")):
        if s.get("narrow"):
            for i, p in enumerate(s["parts"]):
                tasks.append({"task_id": s["task_id"], "criterion_id": s["criterion_id"], "kind": f"part{i}", "text": p})

    def worker(t):
        prompt = f"Reasoning Response:{resp[key(t)]}\n\n{create_prompt_template_judge_model()}\n\nRubric Criterion:{t['text']}"
        last = "empty judge response"
        for attempt in range(4):
            try:
                text, tin, tout = get_judge_response(client, "openai/gpt-oss-120b", prompt)
                if text and text.strip():
                    return {**t, "judgement": text, "in_tokens": tin, "out_tokens": tout}
            except Exception as e:
                last = repr(e)
            time.sleep(5 * (attempt + 1))
        return {**t, "error": last}
    run(tasks, worker, HERE / "concern_route_judge.jsonl", 16, lambda r: (r["task_id"], r["criterion_id"], r["kind"]))


if __name__ == "__main__":
    {"split": step_split, "judge": step_judge}[sys.argv[1]]()
