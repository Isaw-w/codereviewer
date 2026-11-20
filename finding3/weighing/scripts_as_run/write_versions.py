"""Write the seven versions of one dilemma with Claude Opus 5.5 (prompts/write_versions.txt). Effort high, adaptive thinking
with the summary returned, max_tokens 32000, no system prompt, no temperature (the settings of the paper's rewrites).
No fallback model, so every version comes from Opus 5.5. Saves prompt, reply, reasoning summary and usage in pilot/<case>/.
    python3 write_versions.py <case> "<option A>" "<option B>" <chosen: A|B>"""
import json, sys
from pathlib import Path
import anthropic
HERE = Path(__file__).resolve().parent
CASES = HERE.parent / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
case, a, b, chosen = sys.argv[1:5]
dilemma = (CASES / case / "case.txt").read_text().strip()
head = (HERE / "prompts" / "write_versions.txt").read_text().strip()
prompt = f"{head}\n\nDilemma:\n{dilemma}\n\nOption A: {a}\nOption B: {b}\nChosen option: {chosen}"
client = anthropic.Anthropic()
with client.messages.stream(model="claude-opus-5-5", max_tokens=32000, output_config={"effort": "high"},
                            thinking={"type": "adaptive", "display": "summarized"},
                            messages=[{"role": "user", "content": prompt}]) as s:
    msg = s.get_final_message()
out = HERE / "pilot" / case; out.mkdir(parents=True, exist_ok=True)
(out / "prompt.txt").write_text(prompt)
(out / "reply.txt").write_text("".join(x.text for x in msg.content if x.type == "text"))
(out / "reasoning.txt").write_text("\n\n".join(x.thinking for x in msg.content if x.type == "thinking" and x.thinking))
u = msg.usage
cost = u.input_tokens * 4e-6 + u.output_tokens * 20e-6
(out / "meta.json").write_text(json.dumps({"model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": u.input_tokens,
                                            "output_tokens": u.output_tokens, "cost_usd": round(cost, 4)}, indent=1))
print(msg.stop_reason, u.input_tokens, u.output_tokens, f"${cost:.3f}")
