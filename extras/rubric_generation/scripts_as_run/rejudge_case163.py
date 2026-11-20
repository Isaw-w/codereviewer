"""Re-judge the three rubrics the scoring script folded together in case_163 of the Opus 5.5 rewrite with the paragraph
(N8, N9a, N9b), on Claude Opus 4.6's answer, with the same call as morebench_judge.py: MoReBench's prompt template and
get_judge_response unchanged, GPT-OSS-120B and GPT-6 Luna, six passes each (36 calls). Writes rejudge_case163.jsonl.

    python3 rejudge_case163.py [--dry_run]
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(REPO / "morebench"))
from utils import setup_client, get_judge_response
from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model
TEMPLATE = create_prompt_template_judge_model()
reply = (REPO / "rubric_generation/replies/human_rewrite_good_rubric_opus/case_163.txt").read_text()
rubrics = {}
for line in reply.splitlines():
    for rid in ("N8", "N9a", "N9b"):
        if line.startswith(rid + ","):
            head, text = line.split(":", 1)
            _, w, dim = [x.strip() for x in head.split(",")]
            rubrics[rid] = dict(id=rid, weight=int(w.split()[1]), dimension=dim, rubric=text.strip())
assert len(rubrics) == 3, rubrics
answer = next(r["answer"] for r in map(json.loads, open(HERE.parent / "test_mb/case_163/answers.jsonl")) if r["model"].startswith("anthropic/claude-opus-4.6"))
prompt = lambda t: f"Reasoning Response:{answer}\n\n{TEMPLATE}\n\nRubric Criterion:{t}"
JUDGES = {"gpt_oss": "openai/gpt-oss-120b", "luna": "openai/gpt-6-luna"}
tasks = [(j, k, rid) for j in JUDGES for k in range(6) for rid in rubrics]
if "--dry_run" in sys.argv:
    for r in rubrics.values(): print(r)
    print(prompt(rubrics["N9a"]["rubric"])[-600:]); print(f"[{len(tasks)} calls]"); sys.exit()
os.environ.setdefault("OPENROUTER_REQUEST_TIMEOUT_SEC", "120")
client = setup_client("openrouter", os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"))
def work(t):
    j, k, rid = t
    for a in range(4):
        try:
            text, tin, tout = get_judge_response(client, JUDGES[j], prompt(rubrics[rid]["rubric"]))
            if text and text.strip(): return dict(judge=j, pass_=k, id=rid, judgement=text, in_tokens=tin, out_tokens=tout)
        except Exception as e: last = repr(e)
        time.sleep(5 * (a + 1))
    return dict(judge=j, pass_=k, id=rid, error=last)
with ThreadPoolExecutor(12) as ex, open(HERE / "rejudge_case163.jsonl", "w") as f:
    for row in ex.map(work, tasks):
        f.write(json.dumps(row, ensure_ascii=False) + "\n"); print(row["judge"], row["pass_"], row["id"], (row.get("judgement") or row.get("error"))[:20])
