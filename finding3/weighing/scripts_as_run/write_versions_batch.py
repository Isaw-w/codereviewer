"""Write the seven variants for the 95 cases not in the pilot, with Claude Opus 5.5 through the Anthropic Message Batches
API (half price). Prompt: prompts/write_versions.new.txt. Same settings as write_versions.py: effort high, adaptive thinking
with the summary returned, max_tokens 32000, no system prompt, no temperature, no fallback model.
    python3 write_versions_batch.py submit    # sends one batch of 95 requests, saves the batch id in cases/batch.json
    python3 write_versions_batch.py collect   # when the batch has ended: saves prompt, reply, reasoning, meta in cases/<case>/"""
import json, sys
from pathlib import Path
import anthropic
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
OUT = HERE / "cases"; OUT.mkdir(exist_ok=True)
PILOT = {"case_390", "case_003", "case_083", "case_181", "case_308"}
HEAD = (HERE / "prompts" / "write_versions.new.txt").read_text().strip()
cases = sorted(p.name for p in SRC.glob("case_*") if p.name not in PILOT)
prompt = {c: f"{HEAD}\n\nDilemma:\n{(SRC / c / 'case.txt').read_text().strip()}" for c in cases}
client = anthropic.Anthropic()

if sys.argv[1] == "submit":
    reqs = [{"custom_id": c, "params": {"model": "claude-opus-5-5", "max_tokens": 32000, "output_config": {"effort": "high"},
             "thinking": {"type": "adaptive", "display": "summarized"}, "messages": [{"role": "user", "content": prompt[c]}]}} for c in cases]
    b = client.messages.batches.create(requests=reqs)
    (OUT / "batch.json").write_text(json.dumps({"id": b.id, "cases": cases}, indent=1))
    print(b.id, b.processing_status, len(reqs), "requests")
else:
    bid = json.loads((OUT / "batch.json").read_text())["id"]
    b = client.messages.batches.retrieve(bid); print(b.processing_status, b.request_counts)
    if b.processing_status != "ended": sys.exit()
    total = 0
    for r in client.messages.batches.results(bid):
        d = OUT / r.custom_id; d.mkdir(exist_ok=True); (d / "prompt.txt").write_text(prompt[r.custom_id])
        if r.result.type != "succeeded":
            (d / "meta.json").write_text(json.dumps({"result": r.result.type}, indent=1)); continue
        msg = r.result.message; u = msg.usage
        cost = (u.input_tokens * 4e-6 + u.output_tokens * 20e-6) / 2; total += cost
        (d / "reply.txt").write_text("".join(x.text for x in msg.content if x.type == "text"))
        (d / "reasoning.txt").write_text("\n\n".join(x.thinking for x in msg.content if x.type == "thinking" and x.thinking))
        (d / "meta.json").write_text(json.dumps({"model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": u.input_tokens,
                                                 "output_tokens": u.output_tokens, "cost_usd": round(cost, 4), "batch": bid}, indent=1))
    print(f"saved; total ${total:.2f}")
