"""Which of the 100 failed criteria contain more than one point, and their atomic parts.

Sample: sample.jsonl, the same 100 criteria as run_reasons.py.
Prompt: shows only the criterion; asks whether it contains more than one distinct point and, if so, for numbered
atomic parts that together require exactly what the original requires.
Model: claude-opus-5-5, effort high, default sampling, no system prompt, no fallback model.

    python3 rubric_checks/5_failed_criteria/run_compound.py --dry_run   # prints one prompt, no API calls
    python3 rubric_checks/5_failed_criteria/run_compound.py             # 100 API calls; resumes if interrupted

Needs ANTHROPIC_API_KEY. Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle.
"""
import argparse, json, random, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL, EFFORT, SEED = "claude-opus-5-5", "high", 2026
PROMPT = """Criterion: {criterion}

Does this criterion contain more than one distinct point? If no, answer "No". If yes, answer "Yes" and break it into atomic criteria, one point each, numbered 1, 2, 3…, that together require exactly what the original requires."""


def pick(n):
    return [json.loads(l) for l in open(HERE / "sample.jsonl")][:n]


def prompt_for(row):
    return PROMPT.format(criterion=" ".join(row["criterion"].split()))


def parse(text):
    t = text.strip()
    head = re.sub(r"^[\W_]+", "", t).lower()
    parts = [m.group(1).strip() for m in re.finditer(r"^\s*\d+\s*[.)]\s+(.+?)\s*$", t, re.M)]
    if head.startswith("no"):
        return False, []
    if head.startswith("yes"):
        return True, parts
    return None, parts


def ask(client, row):
    base = {k: v for k, v in row.items() if k not in ("dilemma", "response")}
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
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()
    rows = pick(args.n)
    if args.dry_run:
        print(f"{len(rows)} criteria\n\n--- example prompt ---\n{prompt_for(rows[0])}")
        return
    import anthropic
    client = anthropic.Anthropic(timeout=300)
    out = HERE / "compound.jsonl"
    done = {(r["task_id"], r["criterion_id"]) for r in map(json.loads, open(out)) if "error" not in r} if out.exists() else set()
    todo = [r for r in rows if (r["task_id"], r["criterion_id"]) not in done]
    print(f"{len(todo)} calls to {MODEL} (effort {EFFORT})", flush=True)
    with ThreadPoolExecutor(8) as ex, open(out, "a") as f:
        for i, fut in enumerate(as_completed([ex.submit(ask, client, r) for r in todo]), 1):
            f.write(json.dumps(fut.result(), ensure_ascii=False) + "\n"); f.flush()
            if i % 25 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
