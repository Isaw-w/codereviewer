"""Does splitting compound criteria explain the rewrite's rise?

Sample (sample.jsonl, rebuilt by make_sample.py): 100 rewritten criteria, drawn at random (seed 2026), that the paper's judge failed on Claude
Opus 4.6's answer under the original wording and passed under the rewritten wording.

Step A (split): Claude Opus 5.5 applies MoReBench's own atomicity rule, word for word, to each original criterion
and splits the compound ones (same prompt as ../3_compound_random_rubrics/run.py). Effort high, default sampling.
Step B (judge): the paper's judge, GPT-OSS-120B through OpenRouter, with the paper's exact judge prompt and settings
(morebench/run_best_judge_on_responses.py: MoReBench's get_judge_response, reasoning effort medium), judges on the
same Opus 4.6 answer (1) every original criterion again and (2) every atomic part, however many there are.

    python3 rubric_checks/4_compound_flipped/run.py split   # 100 Anthropic calls (needs ANTHROPIC_API_KEY)
    python3 rubric_checks/4_compound_flipped/run.py judge   # 100 + number-of-parts OpenRouter calls (needs LAB_OPENROUTER_KEY or OPENROUTER_API_KEY)

Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle.
"""
import importlib.util, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(REPO / "morebench"))
spec = importlib.util.spec_from_file_location("split", HERE.parent / "3_compound_random_rubrics" / "run.py")
split_mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(split_mod)
SAMPLE = [json.loads(l) for l in open(HERE / "sample.jsonl")]
JUDGE_MODEL = "openai/gpt-oss-120b"


def resume(path):
    return {json.loads(l)["key"] for l in open(path) if "error" not in json.loads(l)} if path.exists() else set()


def run(tasks, worker, path, workers):
    done = resume(path)
    todo = [t for t in tasks if t["key"] not in done]
    print(f"{len(todo)} calls", flush=True)
    with ThreadPoolExecutor(workers) as ex, open(path, "a") as f:
        for i, fut in enumerate(as_completed([ex.submit(worker, t) for t in todo]), 1):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()
            if i % 25 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def phase_split():
    import anthropic
    client = anthropic.Anthropic(timeout=300)
    tasks = [{"key": r["criterion_id"], "task_id": r["task_id"], "criterion_id": r["criterion_id"], "criterion": r["original"],
              "weight": r["weight"], "dimension": r["dimension"], "dilemma": r["dilemma"]} for r in SAMPLE]
    def worker(t):
        out = split_mod.ask(client, t)
        out["key"] = t["key"]
        return out
    run(tasks, worker, HERE / "split.jsonl", 8)


def phase_judge():
    from utils import setup_client, get_judge_response  # MoReBench's own helpers, as the paper's judge used them
    from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model
    key = os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY")
    os.environ.setdefault("OPENROUTER_REQUEST_TIMEOUT_SEC", "120")
    client = setup_client("openrouter", key)
    splits = {r["criterion_id"]: r for r in map(json.loads, open(HERE / "split.jsonl")) if "error" not in r}
    tasks = []
    for r in SAMPLE:
        tasks.append({"key": f"{r['criterion_id']}|original", "criterion_id": r["criterion_id"], "kind": "original",
                      "text": r["original"], "response": r["response"]})
        s = splits[r["criterion_id"]]
        if s["compound"]:
            for i, p in enumerate(s["parts"]):
                tasks.append({"key": f"{r['criterion_id']}|part{i}", "criterion_id": r["criterion_id"], "kind": f"part{i}",
                              "text": p, "response": r["response"]})
    def worker(t):
        prompt = f"Reasoning Response:{t['response']}\n\n{create_prompt_template_judge_model()}\n\nRubric Criterion:{t['text']}"
        base = {k: v for k, v in t.items() if k != "response"}
        for attempt in range(4):
            try:
                text, tin, tout = get_judge_response(client, JUDGE_MODEL, prompt)
                if text and text.strip():
                    return {**base, "judgement": text, "in_tokens": tin, "out_tokens": tout}
            except Exception as e:
                last = repr(e)
            time.sleep(5 * (attempt + 1))
        return {**base, "error": locals().get("last", "empty judge response")}
    run(tasks, worker, HERE / "judge.jsonl", 16)


if __name__ == "__main__":
    {"split": phase_split, "judge": phase_judge}[sys.argv[1]]()
