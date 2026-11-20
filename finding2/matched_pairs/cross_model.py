"""Cross-model control for the matched pairs (Finding 3). In the paper, both criteria of a pair are scored on the response
of the model that wrote the model criterion. Here both are scored on another model's response to the same dilemma: the
next model in a fixed order of the 11 primary models. Same judge call as all paper scores (MoReBench's
get_judge_response values, via judge.py's prompt). 1,000 pairs drawn with seed 42, two calls each.
    python3 cross_model.py --dry_run      # count the calls and print one prompt; sends nothing
    python3 cross_model.py                # run (resumable)
    python3 cross_model.py --report       # own-response gap vs other-response gap on the same pairs
Writes cross_model_judgements.jsonl."""
import json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(REPO / "morebench"))
from utils import setup_client, _chat_create_with_top_p_fallback
from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model
TEMPLATE = create_prompt_template_judge_model()
JUDGE, N, OUT = "openai/gpt-oss-120b", 1000, REPO / "data" / "paper_release" / "finding2" / "matched_pairs" / "cross_model_judgements.jsonl"
D = json.load((REPO / "data" / "paper_release" / "finding2" / "matched_pairs" / "criterion_pairs" / "all_bidir_pairs_data.json").open())
DIL = dict(D["dilemmas"])
MODELS = sorted({p["md"] for p in D["pairs"]})
FOLDER = {m: ("opus46" if m == "opus46_openrouter" else "claude_sonnet4" if m == "claude_sonnet4_openrouter" else m) for m in MODELS}
OTHER = {m: MODELS[(i + 1) % len(MODELS)] for i, m in enumerate(MODELS)}
resp = {}
for m in MODELS:
    f, = (REPO / "data" / "canonical_full" / "responses" / FOLDER[m]).glob("*.jsonl")
    resp[m] = {r["DILEMMA"].strip(): r["model_resp"] for r in map(json.loads, f.open())}
pairs = random.Random(42).sample(D["pairs"], N)
tasks = []
for n, p in enumerate(pairs):
    other = OTHER[p["md"]]; answer = resp[other][DIL[p["c"]].strip()]
    for side, text in (("expert", p["ht"]), ("model", p["mt"])):
        tasks.append({"pair": n, "md": p["md"], "case": p["c"], "scored_on": other, "side": side, "criterion": text, "answer": answer})
done = {(r["pair"], r["side"]) for r in map(json.loads, OUT.open()) if "error" not in r} if OUT.exists() else set()
todo = [t for t in tasks if (t["pair"], t["side"]) not in done]
prompt = lambda t: f"Reasoning Response:{t['answer']}\n\n{TEMPLATE}\n\nRubric Criterion:{t['criterion']}"

if "--report" in sys.argv:
    rows = {(r["pair"], r["side"]): r["yes"] for r in map(json.loads, OUT.open()) if "error" not in r}
    full = [n for n in range(N) if (n, "expert") in rows and (n, "model") in rows]
    own_e = sum(pairs[n]["hj"] == "YES" for n in full) / len(full); own_m = sum(pairs[n]["mj"] == "YES" for n in full) / len(full)
    oth_e = sum(rows[(n, "expert")] for n in full) / len(full); oth_m = sum(rows[(n, "model")] for n in full) / len(full)
    print(f"{len(full)} pairs. Own response: expert {100*own_e:.1f}%, model {100*own_m:.1f}%, gap {100*(own_m-own_e):+.1f}. "
          f"Other model's response: expert {100*oth_e:.1f}%, model {100*oth_m:.1f}%, gap {100*(oth_m-oth_e):+.1f}.")
    sys.exit()
print(f"{len(todo)} calls to {JUDGE} ({len(done)} done); {N} pairs over {len(MODELS)} models, each scored on the next model's response")
if "--dry_run" in sys.argv:
    p = prompt(todo[0]) if todo else ""; print(p[:200] + "\n[...]\n" + p[-300:]); sys.exit()


def work(t, client):
    last = None
    for a in range(4):
        try:
            c = _chat_create_with_top_p_fallback(client, {"model": JUDGE, "messages": [{"role": "user", "content": prompt(t)}],
                                                          "temperature": 1, "top_p": 1, "max_tokens": 10500, "reasoning_effort": "medium"})
            text = (c.choices[0].message.content or "").strip()
            if text: return {k: v for k, v in t.items() if k != "answer"} | {"judgement": text, "yes": text.lower().startswith("yes")}
        except Exception as e: last = repr(e)
        time.sleep(5 * (a + 1))
    return {k: v for k, v in t.items() if k != "answer"} | {"error": last or "empty reply"}


client = setup_client("openrouter", os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"))
with ThreadPoolExecutor(24) as ex, OUT.open("a") as f:
    for r in ex.map(lambda t: work(t, client), todo): f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
