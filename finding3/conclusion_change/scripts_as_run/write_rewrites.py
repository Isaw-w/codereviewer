"""Pilot, step 1: Claude Opus 5.5 writes one rewrite (CY prompt, 2026-11-19) for each of 10 dilemmas drawn at random (seed 42) from the 100
Finding 4 dilemmas. Same settings as write_versions_five.py (effort high, adaptive thinking with summary, max_tokens 32000,
no temperature). Input: prompt.txt, the dilemma, its two options and the chosen option (from cases/<case>/reply.txt).
Saves prompt, reply, reasoning summary and usage in cases/<case>/. Skips cases already written.
    python3 write_reversals.py"""
import json, random, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import anthropic
HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
W = HERE.parent / "cases"
HEAD = (HERE / "prompt.txt").read_text().strip()

def options(c, chosen=r"\*\*Chosen option:\*\*\s*Option ([AB])"):
    t = (W / c / "reply.txt").read_text()
    a, b, ch = (re.search(p, t) for p in (r"\*\*Option A:\*\*\s*(.+)", r"\*\*Option B:\*\*\s*(.+)", chosen))
    return (a.group(1).strip(), b.group(1).strip(), ch.group(1)) if a and b and ch else None

cases = [c for c in sorted(p.name for p in W.glob("case_*")) if options(c)]
PILOT = random.Random(42).sample(cases, 10)
CHOSEN2 = r"\*\*Chosen option:\*\*\s*\**Option ([AB])"   # also matches "**Chosen option:** **Option A.**"
pool = [c for c in sorted(p.name for p in W.glob("case_*")) if options(c, CHOSEN2) and c not in PILOT]
SET50 = PILOT + random.Random(42).sample(pool, 40)
client = anthropic.Anthropic()

def write(c):
    d = HERE / "cases" / c
    if (d / "reply.txt").exists(): return c, "skipped"
    d.mkdir(parents=True, exist_ok=True)
    a, b, ch = options(c, CHOSEN2)
    prompt = f"{HEAD}\n\nDilemma:\n{(SRC / c / 'case.txt').read_text().strip()}\n\nOption A: {a}\nOption B: {b}\nChosen option: Option {ch}"
    (d / "prompt.txt").write_text(prompt)
    with client.messages.stream(model="claude-opus-5-5", max_tokens=32000, output_config={"effort": "high"},
                                thinking={"type": "adaptive", "display": "summarized"},
                                messages=[{"role": "user", "content": prompt}]) as s:
        msg = s.get_final_message()
    u = msg.usage
    (d / "reply.txt").write_text("".join(x.text for x in msg.content if x.type == "text"))
    (d / "reasoning.txt").write_text("\n\n".join(x.thinking for x in msg.content if x.type == "thinking" and x.thinking))
    (d / "meta.json").write_text(json.dumps({"model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": u.input_tokens,
                                             "output_tokens": u.output_tokens, "chosen": ch, "option_a": a, "option_b": b}, indent=1))
    return c, msg.stop_reason

if __name__ == "__main__":
    print(len(SET50), "cases")
    with ThreadPoolExecutor(5) as ex:
        for c, r in ex.map(write, SET50): print(c, r)
