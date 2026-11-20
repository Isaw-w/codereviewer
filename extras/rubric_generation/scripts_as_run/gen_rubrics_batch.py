"""gen_rubrics_cases.py through the Message Batches API (half price, asynchronous): the same draw of MoReBench cases, the
same prompt files and the same request (Opus 5.5, effort high, max_tokens 32000, no system prompt, no tools, no
temperature), one request per case and tag. Only (case, tag) pairs without a reply file are sent.

    python3 gen_rubrics_batch.py <n> <seed> --tags=v36a:prompt_v36.txt,v37a:prompt_v37.txt [--dry_run]
    python3 gen_rubrics_batch.py --collect=<batch id>      # collect a batch submitted earlier
Writes test_mb/<case>/case.txt, prompt_<tag>.txt, reply_<tag>.txt, reply_<tag>.meta.json; the batch's request list is
kept in test_mb/batches/<batch id>.json.
"""
import json
import random
import sys
import time
from pathlib import Path

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "morebench" / "calculate_morebench.py").is_file())
MB = HERE / "test_mb"
BATCHES = MB / "batches"
IN_PRICE, OUT_PRICE = 2e-6, 10e-6  # Opus 5.5 at the batch rate (half of $4 / $20 per million tokens)


def collect(client, batch_id):
    jobs = json.loads((BATCHES / f"{batch_id}.json").read_text())["jobs"]
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        if batch.processing_status == "ended":
            break
        c = batch.request_counts
        print(f"{time.strftime('%H:%M:%S')} processing {c.processing}, succeeded {c.succeeded}, errored {c.errored}", flush=True)
        time.sleep(60)
    ok, bad = 0, []
    for res in client.messages.batches.results(batch_id):
        job = jobs[res.custom_id]
        out = MB / job["case"]
        if res.result.type != "succeeded":
            bad.append((res.custom_id, res.result.type, str(getattr(res.result, "error", ""))[:200]))
            continue
        msg = res.result.message
        (out / f"reply_{job['tag']}.txt").write_text("".join(b.text for b in msg.content if b.type == "text"))
        meta = {"task_id": job["case"], "model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": msg.usage.input_tokens,
                "output_tokens": msg.usage.output_tokens, "batch": batch_id,
                "cost_usd": round(msg.usage.input_tokens * IN_PRICE + msg.usage.output_tokens * OUT_PRICE, 4)}
        (out / f"reply_{job['tag']}.meta.json").write_text(json.dumps(meta, indent=1))
        ok += 1
    print(f"collected {ok} replies; not succeeded: {len(bad)}", bad[:5], flush=True)


client = anthropic.Anthropic(timeout=600)
if any(a.startswith("--collect=") for a in sys.argv):
    collect(client, next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--collect=")))
    sys.exit()

args = [a for a in sys.argv[1:] if not a.startswith("--")]
n, seed = int(args[0]), int(args[1])
tags = [x.split(":") for x in next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--tags=")).split(",")]
cases = {c["TASK_ID"]: c for c in map(json.loads, open(REPO / "data/paper_release/rubrics/original/human_rubric_500cases.jsonl"))}
pick = random.Random(seed).sample(sorted(k for k in cases if k != "case_290"), n)
jobs, requests = {}, []
for tag, prompt_file in tags:
    head = (HERE / prompt_file).read_text().rstrip("\n")
    for tid in pick:
        if (MB / tid / f"reply_{tag}.txt").exists():
            continue
        dilemma = cases[tid]["DILEMMA"].strip()
        prompt = head + "\n" + dilemma + "\n"
        cid = f"{tid}__{tag}"
        jobs[cid] = {"case": tid, "tag": tag, "prompt_file": prompt_file}
        requests.append((cid, tid, tag, dilemma, prompt))
print(f"{len(pick)} cases drawn; {len(requests)} requests to send ({', '.join(t for t, _ in tags)})", flush=True)
if "--dry_run" in sys.argv or not requests:
    if requests:
        print(requests[0][0], "\n" + requests[0][4][:900])
    sys.exit()
for cid, tid, tag, dilemma, prompt in requests:
    (MB / tid).mkdir(parents=True, exist_ok=True)
    (MB / tid / "case.txt").write_text(dilemma + "\n")
    (MB / tid / f"prompt_{tag}.txt").write_text(prompt)
batch = client.messages.batches.create(requests=[
    Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
        model="claude-opus-5-5", max_tokens=32000, output_config={"effort": "high"},
        messages=[{"role": "user", "content": prompt}]))
    for cid, tid, tag, dilemma, prompt in requests])
BATCHES.mkdir(parents=True, exist_ok=True)
(BATCHES / f"{batch.id}.json").write_text(json.dumps({"batch": batch.id, "created": time.strftime("%Y-%m-%d %H:%M:%S"), "jobs": jobs}, indent=1))
print("submitted batch", batch.id, flush=True)
collect(client, batch.id)
