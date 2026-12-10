"""Write rubrics for the paper's 100 cases from scratch with prompts/free_generation_good_rubric.txt (the minimal prompt
plus the paragraph "What is a good rubric"), by the Message Batches API. The request is that of the ten-case run
(scripts_as_run/gen_rubrics_batch.py): Opus 5.5, effort high, max_tokens 32000, no system prompt, no tools, no
temperature; the prompt is the prompt file, a newline, the dilemma and a newline.

    python3 good_rubric_batch.py [--dry_run]      submit the cases without a reply, wait, collect
    python3 good_rubric_batch.py --collect <id>   collect a batch submitted earlier
    python3 good_rubric_batch.py --openrouter     the same request through OpenRouter (anthropic/claude-opus-5.5, reasoning
                                                  effort high, max_tokens 32000), 10 at a time, at the full price; used on
                                                  2026-12-07 because the Anthropic key was refused (401)

Per case, cases/<case>/ gets prompt_good.txt, reply_good_raw.txt (the reply), reply_good.txt (the rubric list only) and
meta_good.json (tokens, cost, stop reason). judge.py scores them as version good_rubric.
"""
import json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = HERE.parent / "prompts" / "free_generation_good_rubric.txt"
MODEL, IN_PRICE, OUT_PRICE = "claude-opus-5-5", 2e-6, 10e-6      # batch prices per token
sys.path.insert(0, str(HERE))
from rubric_list import cut


def collect(client, batch_id):
    while (b := client.messages.batches.retrieve(batch_id)).processing_status != "ended":
        c = b.request_counts
        print(f"{time.strftime('%H:%M:%S')} processing {c.processing}, succeeded {c.succeeded}, errored {c.errored}", flush=True)
        time.sleep(30)
    ok, bad, cost = 0, [], 0.0
    for res in client.messages.batches.results(batch_id):
        f = HERE / "cases" / res.custom_id
        if res.result.type != "succeeded":
            bad.append((res.custom_id, res.result.type)); continue
        msg = res.result.message
        text = "".join(b.text for b in msg.content if b.type == "text")
        meta = {"task_id": res.custom_id, "model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": msg.usage.input_tokens,
                "output_tokens": msg.usage.output_tokens, "batch": batch_id,
                "cost_usd": round(msg.usage.input_tokens * IN_PRICE + msg.usage.output_tokens * OUT_PRICE, 4)}
        cost += meta["cost_usd"]
        (f / "meta_good.json").write_text(json.dumps(meta, indent=1))
        (f / "reply_good_raw.txt").write_text(text)
        body, problem = cut(text) if msg.stop_reason == "end_turn" else (None, f"stop_reason {msg.stop_reason}")
        if problem:
            bad.append((res.custom_id, problem)); continue
        (f / "reply_good.txt").write_text(body); ok += 1
    print(f"collected {ok} replies, cost ${cost:.2f}; problems: {len(bad)}", bad[:10], flush=True)


def openrouter(jobs):
    import os
    from concurrent.futures import ThreadPoolExecutor
    from openai import OpenAI
    client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"),
                    base_url="https://openrouter.ai/api/v1", timeout=900, max_retries=2)

    def write(cid):
        f = HERE / "cases" / cid
        for attempt in range(30):   # 402: the credit held by the requests in flight; wait for them to settle
            try:
                r = client.chat.completions.create(model="anthropic/claude-opus-5.5", max_tokens=32000, reasoning_effort="high",
                                                   messages=[{"role": "user", "content": jobs[cid]}]).model_dump()
                break
            except Exception as e:
                if "402" not in repr(e) or attempt == 29:
                    return cid, f"error {e!r}"[:200], 0.0
                time.sleep(20)
        c, u = r["choices"][0], r.get("usage") or {}
        text = c["message"]["content"] or ""
        meta = {"task_id": cid, "model": r.get("model"), "stop_reason": c.get("finish_reason"), "input_tokens": u.get("prompt_tokens"),
                "output_tokens": u.get("completion_tokens"), "route": "openrouter",
                "cost_usd": round((u.get("prompt_tokens") or 0) * 4e-6 + (u.get("completion_tokens") or 0) * 20e-6, 4)}
        (f / "meta_good.json").write_text(json.dumps(meta, indent=1))
        (f / "reply_good_raw.txt").write_text(text)
        body, problem = cut(text) if c.get("finish_reason") == "stop" else (None, f"finish_reason {c.get('finish_reason')}")
        if not problem:
            (f / "reply_good.txt").write_text(body)
        return cid, problem, meta["cost_usd"]

    with ThreadPoolExecutor(10) as ex:   # each request holds credit for 32,000 output tokens while it runs
        res = list(ex.map(write, jobs))
    bad = [(c, p) for c, p, _ in res if p]
    print(f"wrote {len(res) - len(bad)} rubric lists, cost ${sum(x for _, _, x in res):.2f}; problems: {len(bad)}", bad[:10], flush=True)


def main():
    head = PROMPT.read_text().rstrip("\n"); assert head.endswith("Dilemma:")
    cases = sorted((HERE / "cases").glob("case_*")); assert len(cases) == 100
    jobs = {}
    for f in cases:
        prompt = head + "\n" + (f / "case.txt").read_text().strip() + "\n"
        (f / "prompt_good.txt").write_text(prompt)
        if not (f / "reply_good.txt").exists():
            jobs[f.name] = prompt
    print(f"{len(jobs)} requests to send", flush=True)
    if "--dry_run" in sys.argv:
        p = next(iter(jobs.values()), ""); print(p[:1500]); return
    if "--openrouter" in sys.argv:
        return openrouter(jobs)
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    client = anthropic.Anthropic(timeout=600)
    if "--collect" in sys.argv:
        return collect(client, sys.argv[sys.argv.index("--collect") + 1])
    if not jobs:
        return
    batch = client.messages.batches.create(requests=[
        Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
            model=MODEL, max_tokens=32000, output_config={"effort": "high"},
            messages=[{"role": "user", "content": prompt}])) for cid, prompt in jobs.items()])
    (HERE / "batches").mkdir(exist_ok=True)
    (HERE / "batches" / f"{batch.id}.json").write_text(json.dumps({"batch": batch.id, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prompt_file": PROMPT.name, "tag": "good", "model": MODEL, "cases": sorted(jobs)}, indent=1))
    print("submitted batch", batch.id, flush=True)
    collect(client, batch.id)


if __name__ == "__main__":
    main()
