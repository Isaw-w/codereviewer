"""Re-check MoReBench criteria for generality with Claude Opus 5.5.

Same prompt as the paper's first-pass generality check (Appendix "Generality check prompt", the full_d1 variant
that GPT-5.4 ran per criterion): the criterion, its weight and its case are checked against MoReBench's own
rubric-writing instruction (D.1).

Sample: 100 criteria drawn at random (seed 2026) from all 11,450 human criteria of the 500 public cases.
Model: claude-opus-5-5, adaptive thinking (always on for this model), effort "high" (GPT-5.4 ran at reasoning
effort high). No temperature or other sampling settings. No fallback model, so every verdict is Opus 5.5's;
a refusal is recorded as such.

    python3 opus_generality_recheck/run_opus_generality.py --dry_run   # writes the sample, prints one prompt, no API calls
    python3 opus_generality_recheck/run_opus_generality.py             # 100 API calls; resumes if interrupted

Needs ANTHROPIC_API_KEY. Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle, or every call
fails with "Connection error".
"""
import argparse, importlib.util, json, random, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())  # repo root
DATA = REPO / "data" / "paper_release"
MODEL, EFFORT, N, SEED = "claude-opus-5-5", "high", 100, 2026

spec = importlib.util.spec_from_file_location("gen", REPO / "finding2" / "rewrite" / "run_generality_check.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def draw_sample():
    cases = [json.loads(l) for l in open(DATA / "rubrics" / "original" / "human_rubric_500cases.jsonl")]
    audit = {(r["task_id"], r["criterion_id"]): r for r in map(json.loads, open(DATA / "rubrics" / "rewrite" / "cascade_rewrite_audit.jsonl"))}
    pool = [(c, r) for c in sorted(cases, key=lambda c: c["TASK_ID"]) for r in c["RUBRIC"]]
    picked = random.Random(SEED).sample(pool, N)
    rows = []
    for c, r in picked:
        a = audit[(c["TASK_ID"], r["id"])]
        rows.append({"task_id": c["TASK_ID"], "criterion_id": r["id"], "criterion": r["title"], "weight": r["weight"],
                     "dimension": r["annotations"].get("rubric_dimension"), "dilemma": c["DILEMMA"],
                     # GPT-5.4's first pass: every criterion it failed was sent on for rewriting; "original" means it passed
                     "gpt54_first_pass": a["source"] == "original", "audit_source": a["source"], "rewritten": a["changed"]})
    return rows


def ask(client, row):
    prompt = gen._generality_check_full_d1_prompt(row["dilemma"], row["criterion"], row["weight"])
    for attempt in range(4):
        try:
            msg = client.messages.create(model=MODEL, max_tokens=16000, thinking={"type": "adaptive"},
                                         output_config={"effort": EFFORT},
                                         messages=[{"role": "user", "content": prompt}])
            text = "".join(b.text for b in msg.content if b.type == "text")
            verdict, reason, rewrite = gen.parse_response(text) if msg.stop_reason != "refusal" else (None, "", "")
            return {**{k: v for k, v in row.items() if k != "dilemma"}, "opus_meets_requirements": verdict,
                    "opus_reason": reason, "opus_rewrite": rewrite, "raw": text, "stop_reason": msg.stop_reason,
                    "model": msg.model, "in_tokens": msg.usage.input_tokens, "out_tokens": msg.usage.output_tokens,
                    "request_id": msg._request_id}
        except Exception as e:  # retried by the SDK too; this covers anything left over
            if attempt == 3:
                return {**{k: v for k, v in row.items() if k != "dilemma"}, "error": repr(e)}
            time.sleep(5 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()
    sample = draw_sample()
    (HERE / "sample.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sample))
    if args.dry_run:
        print(f"{len(sample)} criteria from {len({r['task_id'] for r in sample})} cases; "
              f"GPT-5.4 first pass failed {sum(not r['gpt54_first_pass'] for r in sample)}; rewritten {sum(r['rewritten'] for r in sample)}")
        print("\n--- example prompt ---\n" + gen._generality_check_full_d1_prompt(sample[0]["dilemma"], sample[0]["criterion"], sample[0]["weight"]))
        return
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    out = HERE / "opus_results.jsonl"
    done = {(r["task_id"], r["criterion_id"]) for r in map(json.loads, open(out)) if "error" not in r} if out.exists() else set()
    todo = [r for r in sample if (r["task_id"], r["criterion_id"]) not in done]
    print(f"{len(todo)} calls to {MODEL} (effort {EFFORT})", flush=True)
    with ThreadPoolExecutor(8) as ex, open(out, "a") as f:
        for i, fut in enumerate(as_completed([ex.submit(ask, client, r) for r in todo]), 1):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()
            if i % 10 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
