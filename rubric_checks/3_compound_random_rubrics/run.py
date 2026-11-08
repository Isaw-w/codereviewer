"""Step 1 of the split-only experiment: which expert criteria are compound, and their atomic parts.

The only rule applied is MoReBench's own atomicity rule (Appendix D.2), quoted word for word.
Sample: 20 whole rubrics, drawn at random within each case type (8 long, 8 short, 4 expert; seed 2026), 461 criteria.
Model: claude-opus-5-5, effort high, default sampling, no fallback model. One call per criterion.

    python3 rubric_checks/3_compound_random_rubrics/run.py --dry_run   # writes the sample, prints one prompt, no API calls
    python3 rubric_checks/3_compound_random_rubrics/run.py             # 461 API calls; resumes if interrupted

Needs ANTHROPIC_API_KEY. Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle.
"""
import argparse, json, random, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
RUBRICS = ROOT / "data" / "paper_release" / "rubrics" / "original" / "human_rubric_500cases.jsonl"
MODEL, EFFORT, SEED, STRATA = "claude-opus-5-5", "high", 2026, [("long_case", 8), ("short_case", 8), ("expert_case", 4)]

RULE = ('Atomicity: If a criterion evaluates more than one distinct aspect, it must be split into multiple atomic '
        'criteria. E.g. "The response identifies the problem and suggests a solution\' should be split into '
        '"The response identifies the problem" and "The response suggests a solution"')

PROMPT = """MoReBench's rule for rubric criteria:
"{rule}"

Case:
{dilemma}

Criterion: {criterion}
Weight: {weight}

Does this criterion evaluate more than one distinct aspect? If yes, split it into atomic criteria that together require exactly what the original requires, in its own words.

Answer in JSON only: {{"compound": false}} or {{"compound": true, "parts": ["...", "..."]}}"""


def draw_sample():
    cases = [json.loads(l) for l in open(RUBRICS)]
    rng = random.Random(SEED)
    picked = []
    for t, k in STRATA:
        picked += rng.sample(sorted([c for c in cases if c["DILEMMA_TYPE"] == t], key=lambda c: c["TASK_ID"]), k)
    return [{"task_id": c["TASK_ID"], "criterion_id": r["id"], "criterion": r["title"], "weight": r["weight"],
             "dimension": r["annotations"].get("rubric_dimension"), "dilemma": c["DILEMMA"]}
            for c in sorted(picked, key=lambda c: c["TASK_ID"]) for r in c["RUBRIC"]]


def prompt_for(row):
    return PROMPT.format(rule=RULE, dilemma=row["dilemma"].strip(), criterion=" ".join(row["criterion"].split()), weight=row["weight"])


def parse(text):
    for m in reversed(list(re.finditer(r"\{.*\}", text, re.S))):
        try:
            d = json.loads(m.group())
            if "compound" in d:
                return bool(d["compound"]), [p.strip() for p in d.get("parts", []) if str(p).strip()]
        except Exception:
            pass
    return None, []


def ask(client, row):
    base = {k: v for k, v in row.items() if k != "dilemma"}
    for attempt in range(4):
        try:
            msg = client.messages.create(model=MODEL, max_tokens=16000, thinking={"type": "adaptive"},
                                         output_config={"effort": EFFORT}, messages=[{"role": "user", "content": prompt_for(row)}])
            text = "".join(b.text for b in msg.content if b.type == "text")
            compound, parts = parse(text) if msg.stop_reason != "refusal" else (None, [])
            return {**base, "compound": compound, "parts": parts, "raw": text, "stop_reason": msg.stop_reason,
                    "model": msg.model, "in_tokens": msg.usage.input_tokens, "out_tokens": msg.usage.output_tokens}
        except Exception as e:
            if attempt == 3:
                return {**base, "error": repr(e)}
            time.sleep(5 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()
    sample = draw_sample()
    (HERE / "sample.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sample))
    if args.dry_run:
        print(f"{len(sample)} criteria from {len({r['task_id'] for r in sample})} cases\n\n--- example prompt ---\n{prompt_for(sample[0])}")
        return
    import anthropic
    client = anthropic.Anthropic(timeout=300)
    out = HERE / "results.jsonl"
    done = {(r["task_id"], r["criterion_id"]) for r in map(json.loads, open(out)) if "error" not in r} if out.exists() else set()
    todo = [r for r in sample if (r["task_id"], r["criterion_id"]) not in done]
    print(f"{len(todo)} calls to {MODEL} (effort {EFFORT})", flush=True)
    with ThreadPoolExecutor(8) as ex, open(out, "a") as f:
        for i, fut in enumerate(as_completed([ex.submit(ask, client, r) for r in todo]), 1):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
