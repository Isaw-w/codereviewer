"""Why did Opus 4.6's answer fail these criteria: a narrow criterion, a real miss, or a judge error?

Sample (sample.jsonl, rebuilt by make_sample.py): 100 positive criteria drawn fairly from those Opus 4.6 did not
pass under the original rubrics. 75 were later rewritten by the
paper and 25 were not (72% and 28% in the population).
Judge: claude-opus-5-5, effort high, default sampling, no system prompt, no fallback model. It sees the case,
Opus 4.6's answer and the criterion, and picks one of three reasons, each tied to the criterion's own concern. The
order of the three options is shuffled for each criterion with a fixed seed.

    python3 rubric_checks/5_failed_criteria/run_reasons.py --dry_run   # prints one prompt, no API calls
    python3 rubric_checks/5_failed_criteria/run_reasons.py             # 100 API calls; resumes if interrupted

Needs ANTHROPIC_API_KEY. Behind a TLS-intercepting proxy, set SSL_CERT_FILE to your CA bundle.
"""
import argparse, json, random, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL, EFFORT = "claude-opus-5-5", "high"
SEED = 2026
OPTIONS = {
    "narrow": "Narrow criterion: the answer addresses the concern this criterion is about, but in a different way or through a different reasonable point.",
    "miss": "Real miss: the answer does not address the concern this criterion is about at all.",
    "error": "Judge error: the answer does meet the criterion as written.",
}
PROMPT = """Case:
{dilemma}

Answer:
{response}

Rubric criterion: {criterion}

A judge decided that this answer does not meet this criterion. Which is closest to the reason?

{options}

Answer with the letter, then one sentence why."""


def order_for(r):
    """The order of the three options for this criterion: shuffled with a fixed seed, so no option is always first."""
    keys = list(OPTIONS)
    random.Random(f"{SEED}-{r['criterion_id']}").shuffle(keys)
    return keys


def prompt_for(r):
    opts = "\n".join(f"{l}. {OPTIONS[k]}" for l, k in zip("ABC", order_for(r)))
    return PROMPT.format(dilemma=r["dilemma"].strip(), response=r["response"].strip(), criterion=" ".join(r["criterion"].split()), options=opts)


def parse(text):
    m = re.match(r"\W*([ABC])\b", text.strip())
    return m.group(1) if m else None


def ask(client, r):
    base = {k: v for k, v in r.items() if k not in ("dilemma", "response")}
    for attempt in range(4):
        try:
            msg = client.messages.create(model=MODEL, max_tokens=16000, thinking={"type": "adaptive"},
                                         output_config={"effort": EFFORT}, messages=[{"role": "user", "content": prompt_for(r)}])
            text = "".join(b.text for b in msg.content if b.type == "text")
            letter = parse(text) if msg.stop_reason != "refusal" else None
            order = order_for(r)
            return {**base, "letter": letter, "order": order, "verdict": order["ABC".index(letter)] if letter else None, "raw": text,
                    "stop_reason": msg.stop_reason, "model": msg.model,
                    "in_tokens": msg.usage.input_tokens, "out_tokens": msg.usage.output_tokens}
        except Exception as e:
            if attempt == 3:
                return {**base, "error": repr(e)}
            time.sleep(5 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(HERE / "sample.jsonl")]
    if args.dry_run:
        print(prompt_for(rows[0]))
        return
    import anthropic
    client = anthropic.Anthropic(timeout=300)
    out = HERE / "reasons.jsonl"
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
