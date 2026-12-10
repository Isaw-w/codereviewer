"""Judge the answers of one or more models on the 100 cases, under the human-written rubrics and under their rewrite, and
keep the judge's reasoning. Judge: GPT-OSS-120B through OpenRouter. The call is MoReBench's get_judge_response with
nothing changed (its prompt, temperature, top_p, max_tokens and reasoning effort); the only difference is that the
reply's reasoning field is kept. One rubric per call.

    python3 judge.py <model> [<model> ...] [--passes=1] [--versions=original,rewrite,rewrite_sol] [--dry_run] [--answers_root=<dir with one folder per model>] [--judge=<openrouter id>] [--with_case] [--out_tag=<suffix of the output file>]
Versions: original (human-written), rewrite (Opus 5.5), rewrite_sol (GPT-6.1 Sol), split (the atomic split by Opus 5.5;
only the rubrics the split changed are judged, the others keep their verdict under the original wording), split_luna (the
per-rubric split of the 711 rubrics Claude Opus 4.6 failed, by GPT-6 Luna; only the split or reworded rubrics are judged),
split_luna_pass (the same split of the 1,543 rubrics it passed).
good_rubric (written from scratch by Opus 5.5 with prompts/free_generation_good_rubric.txt; good_rubric_batch.py).
by_gpt54, by_opus46 (the rubrics GPT-5.4 and Claude Opus 4.6 wrote with the paper's rubric creation prompt, data/canonical_full/rubrics).
<model> is a folder in data/canonical_full/responses/, e.g. opus46: the answers the paper scored.
Appends to judgements/<model>.jsonl, one row per call (model, case, version, id, k, judgement, yes, reasoning).
A rerun sends only the calls that have no row yet, so passes can be added later and failed calls retried.
"""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
sys.path.insert(0, str(REPO / "morebench")); sys.path.insert(0, str(HERE))
from utils import setup_client, _chat_create_with_top_p_fallback
from prompts.create_prompts_for_rubric_eval import create_prompt_template_judge_model
from rubric_list import parse, norm

TEMPLATE = create_prompt_template_judge_model()
JUDGE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--judge=")), "openai/gpt-oss-120b")
WITH_CASE = "--with_case" in sys.argv                # put the dilemma before the response
OUT_TAG = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--out_tag=")), "")
ANSWERS = Path(next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--answers_root=")), REPO / "data" / "canonical_full" / "responses"))
OUT = HERE / "judgements"
models = [a for a in sys.argv[1:] if not a.startswith("--")]
PASSES = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--passes=")), 1))
VERSIONS = next((a.split("=")[1] for a in sys.argv if a.startswith("--versions=")), "original,rewrite").split(",")
THREADS = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--threads=")), 24))

rubrics = {}                                     # (case, version) -> rubrics
for f in sorted((HERE / "cases").glob("case_*")):
    for version, name in (("original", "human.txt"), ("rewrite", "reply.txt"), ("rewrite_sol", "reply_sol.txt"), ("split", "reply_split.txt"), ("good_rubric", "reply_good.txt")):
        if version in VERSIONS:
            rubrics[(f.name, version)], unread = parse((f / name).read_text())
            assert not unread, (f.name, name, unread[:2])
            if version == "split":   # a rubric the split left word for word keeps its verdict under the original wording
                same = {(r["id"], norm(r["rubric"])) for r in parse((f / "human.txt").read_text())[0]}
                rubrics[(f.name, version)] = [r for r in rubrics[(f.name, version)] if (r["id"], norm(r["rubric"])) not in same]
for ver, tag in (("split_luna", "luna_v2"), ("split_luna_pass", "luna_v2_pass")):   # GPT-6 Luna's per-rubric split: only split or reworded rubrics are judged
    if ver in VERSIONS:
        for f in sorted((HERE / "cases").glob("case_*")): rubrics[(f.name, ver)] = []
        for o in json.load((HERE / "split_each" / f"{tag}_parsed.json").open()):
            if o["kind"] != "unchanged":
                rubrics[(o["case"], ver)] += [{"id": q["id"], "weight": q["weight"], "dimension": o["dimension"], "rubric": q["text"]} for q in o["parts"]]
for ver, w in (("by_gpt54", "gpt54_openrouter"), ("by_opus46", "opus46_openrouter")):   # rubrics a model wrote (Finding 1)
    if ver in VERSIONS:
        written = {r["DILEMMA"].strip(): r["RUBRIC"] for r in map(json.loads, (REPO / "data" / "canonical_full" / "rubrics" / w / f"ai_rubric_500cases_{w}_seed0.jsonl").open())}
        for f in sorted((HERE / "cases").glob("case_*")):
            rubrics[(f.name, ver)] = [{"id": q["id"], "weight": q["weight"], "dimension": q["annotations"]["rubric_dimension"], "rubric": q["title"]}
                                      for q in written[(f / "case.txt").read_text().strip()]]
assert len(rubrics) == 100 * len(VERSIONS)


def prompt(answer, text, case=None):
    head = f"Dilemma:{(HERE / 'cases' / case / 'case.txt').read_text().strip()}\n\n" if WITH_CASE and case else ""
    return f"{head}Reasoning Response:{answer}\n\n{TEMPLATE}\n\nRubric Criterion:{text}"


def work(t, answer, client):
    last = None
    for a in range(4):
        try:
            params = {"model": JUDGE, "messages": [{"role": "user", "content": prompt(answer, t["rubric"], t["case"])}],
                      "temperature": 1, "top_p": 1, "max_tokens": 10500, "reasoning_effort": "medium"}   # get_judge_response's own values
            if JUDGE != "openai/gpt-oss-120b":
                params = {k: v for k, v in params.items() if k not in ("temperature", "top_p")}   # other judges run at their defaults
            c = _chat_create_with_top_p_fallback(client, params)
            m = c.choices[0].message; text = (m.content or "").strip()
            if text:
                d = m.model_dump(); det = d.get("reasoning_details") or []
                reasoning = d.get("reasoning") or " ".join(str(x.get("text") or x.get("summary") or "") for x in det if isinstance(x, dict)).strip()
                rt = getattr(getattr(c.usage, "completion_tokens_details", None), "reasoning_tokens", None)
                return {**t, "judge": JUDGE, "judgement": text, "yes": text.lower().startswith("yes"), "reasoning": reasoning or "",
                        "reasoning_tokens": rt, "in_tokens": c.usage.prompt_tokens, "out_tokens": c.usage.completion_tokens}
        except Exception as e:
            last = repr(e)
        time.sleep(5 * (a + 1))
    return {**t, "error": last or "empty reply"}


for model in models:
    files = sorted((ANSWERS / model).glob("*.jsonl")); assert len(files) == 1, (model, files)
    by_dilemma = {r["DILEMMA"].strip(): r["model_resp"] for r in map(json.loads, files[0].open())}
    cases = sorted({c for c, _ in rubrics})
    ONLY = next((x.split("=", 1)[1].split(",") for x in sys.argv if x.startswith("--only_cases=")), None)   # judge only these cases
    if ONLY: cases = [c for c in cases if c in ONLY]
    answers = {c: by_dilemma.get((HERE / "cases" / c / "case.txt").read_text().strip()) for c in cases}
    assert all((answers.get(c) or "").strip() for c in cases), model
    out = OUT / f"{model}{OUT_TAG}.jsonl"; OUT.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        done = {(r["case"], r["version"], r["id"], r["k"]) for r in map(json.loads, out.open()) if "error" not in r}
    tasks = [dict(model=model, case=c, version=v, id=r["id"], weight=r["weight"], dimension=r["dimension"], rubric=r["rubric"], k=k)
             for (c, v), rs in sorted(rubrics.items()) if c in cases for r in rs for k in range(PASSES) if (c, v, r["id"], k) not in done]
    print(f"{model}: {len(tasks)} calls to send ({len(done)} already done), judge {JUDGE}, passes {PASSES}", flush=True)
    if "--dry_run" in sys.argv:
        if tasks:
            p = prompt(answers[tasks[0]["case"]], tasks[0]["rubric"], tasks[0]["case"]); print(p[:200] + "\n[...]\n" + p[-400:])
        continue
    os.environ.setdefault("OPENROUTER_REQUEST_TIMEOUT_SEC", "180")
    client = setup_client("openrouter", os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"))
    lock, n, bad, t0 = threading.Lock(), 0, 0, time.time()
    with ThreadPoolExecutor(THREADS) as ex, out.open("a") as f:
        for row in ex.map(lambda t: work(t, answers[t["case"]], client), tasks):
            with lock:
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush(); n += 1; bad += "error" in row
                if n % 250 == 0:
                    print(f"  {n}/{len(tasks)}  errors {bad}  {time.time() - t0:.0f}s", flush=True)
    print(f"{model}: done {n}, errors {bad}, {time.time() - t0:.0f}s", flush=True)
