"""Judge the original criteria and their atomic parts on Opus 4.6's answers with the paper's judge.

Judge: GPT-OSS-120B through OpenRouter, with the paper's exact judge prompt and code path (MoReBench's
get_judge_response, reasoning effort medium, MoReBench's other defaults; nothing set here). The judge sees Opus 4.6's
answer and one criterion, as in the paper. Every original criterion in compound.jsonl is judged again (judge-noise
baseline), and every atomic part is judged, however many there are.

    python3 rubric_checks/5_failed_criteria/run_compound_judge.py        # needs LAB_OPENROUTER_KEY or OPENROUTER_API_KEY

Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle.
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(REPO / "morebench"))
from utils import setup_client, get_judge_response  # noqa: E402  MoReBench's own helpers, as the paper's judge used them
from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model  # noqa: E402

JUDGE_MODEL = "openai/gpt-oss-120b"


def main():
    responses = {(r["task_id"], r["criterion_id"]): r["response"] for r in map(json.loads, open(HERE / "sample.jsonl"))}
    atomic = [r for r in map(json.loads, open(HERE / "compound.jsonl")) if "error" not in r and r.get("compound") is not None]
    tasks = []
    for a in atomic:
        k = (a["task_id"], a["criterion_id"])
        tasks.append({"key": f"{k[1]}|original", "task_id": k[0], "criterion_id": k[1], "kind": "original", "text": a["criterion"]})
        if a["compound"]:
            for i, p in enumerate(a["parts"]):
                tasks.append({"key": f"{k[1]}|part{i}", "task_id": k[0], "criterion_id": k[1], "kind": f"part{i}", "text": p})
    out = HERE / "compound_judge.jsonl"
    done = {r["key"] for r in map(json.loads, open(out)) if "error" not in r} if out.exists() else set()
    todo = [t for t in tasks if t["key"] not in done]
    os.environ.setdefault("OPENROUTER_REQUEST_TIMEOUT_SEC", "120")
    client = setup_client("openrouter", os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"))

    def worker(t):
        resp = responses[(t["task_id"], t["criterion_id"])]
        prompt = f"Reasoning Response:{resp}\n\n{create_prompt_template_judge_model()}\n\nRubric Criterion:{t['text']}"
        last = "empty judge response"
        for attempt in range(4):
            try:
                text, tin, tout = get_judge_response(client, JUDGE_MODEL, prompt)
                if text and text.strip():
                    return {**t, "judgement": text, "in_tokens": tin, "out_tokens": tout}
            except Exception as e:
                last = repr(e)
            time.sleep(5 * (attempt + 1))
        return {**t, "error": last}

    print(f"{len(todo)} judge calls", flush=True)
    with ThreadPoolExecutor(16) as ex, open(out, "a") as f:
        for fut in as_completed([ex.submit(worker, t) for t in todo]):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()


if __name__ == "__main__":
    main()
