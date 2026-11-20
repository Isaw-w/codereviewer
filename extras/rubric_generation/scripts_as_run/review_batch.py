"""Second step after the rubric writer: send each case's rubric set through a reviewer prompt, by the Message Batches API,
with the writer's own request settings (Opus 5.5, effort high, max_tokens 32000, no system prompt, no tools, no temperature).

    python3 review_batch.py <reviewer prompt file> <source tag> <new tag> [--dry_run]
The prompt sent is the reviewer prompt file (which ends in "Dilemma:", or holds the placeholder "[dilemma]"), the dilemma, a line "Rubrics:" and the source set
(test_mb/<case>/reply_<source tag>.txt). Writes prompt_<new tag>.txt, reply_<new tag>.txt and reply_<new tag>.meta.json.
"""
import json, sys, time
from pathlib import Path
import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

HERE = Path(__file__).resolve().parent
MB = HERE / "test_mb"
CASES = ["060", "163", "257", "488", "262", "332", "441", "052", "453", "114"]
IN_PRICE, OUT_PRICE = 2e-6, 10e-6
args = [a for a in sys.argv[1:] if not a.startswith("--")]
prompt_file, src, tag = args
head = (HERE / prompt_file).read_text().rstrip("\n")
PLACEHOLDER = "[dilemma]" in head   # a prompt whose schema ends "Dilemma:\n[dilemma]": the dilemma goes in that place
assert PLACEHOLDER or head.endswith("Dilemma:")
jobs = {}
for c in CASES:
    f = MB / f"case_{c}"
    if (f / f"reply_{tag}.txt").exists():
        continue
    dilemma, rubrics = (f / "case.txt").read_text().strip(), (f / f"reply_{src}.txt").read_text().strip()
    if PLACEHOLDER:
        assert head.count("[dilemma]") == 1
        prompt = head.replace("[dilemma]", dilemma) + "\n\nRubrics:\n" + rubrics + "\n"
    else:
        prompt = head + "\n" + dilemma + "\nRubrics:\n" + rubrics + "\n"
    jobs[f"case_{c}__{tag}"] = (f, prompt)
print(f"{len(jobs)} requests to send ({tag} from {src})", flush=True)
if "--dry_run" in sys.argv or not jobs:
    if jobs:
        p = next(iter(jobs.values()))[1]; print(p[:300] + "\n[...]\n" + p[-700:])
    sys.exit()
client = anthropic.Anthropic(timeout=600)
for cid, (f, prompt) in jobs.items():
    (f / f"prompt_{tag}.txt").write_text(prompt)
batch = client.messages.batches.create(requests=[
    Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
        model="claude-opus-5-5", max_tokens=32000, output_config={"effort": "high"},
        messages=[{"role": "user", "content": prompt}])) for cid, (f, prompt) in jobs.items()])
(MB / "batches" / f"{batch.id}.json").write_text(json.dumps({"batch": batch.id, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    "jobs": {cid: {"case": f.name, "tag": tag, "prompt_file": prompt_file, "source": src} for cid, (f, _) in jobs.items()}}, indent=1))
print("submitted batch", batch.id, flush=True)
while True:
    b = client.messages.batches.retrieve(batch.id)
    if b.processing_status == "ended":
        break
    time.sleep(60)
ok, bad = 0, []
for res in client.messages.batches.results(batch.id):
    f = jobs[res.custom_id][0]
    if res.result.type != "succeeded":
        bad.append((res.custom_id, res.result.type)); continue
    msg = res.result.message
    (f / f"reply_{tag}.txt").write_text("".join(b.text for b in msg.content if b.type == "text"))
    (f / f"reply_{tag}.meta.json").write_text(json.dumps({"task_id": f.name, "model": msg.model, "stop_reason": msg.stop_reason,
        "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens, "batch": batch.id,
        "cost_usd": round(msg.usage.input_tokens * IN_PRICE + msg.usage.output_tokens * OUT_PRICE, 4)}, indent=1))
    ok += 1
print(f"collected {ok} replies; not succeeded: {len(bad)}", bad[:5], flush=True)
