"""Finish the 50-case set through OpenRouter after the Anthropic credit ran out: Claude Opus 5.5
(anthropic/claude-opus-5.5), reasoning effort high, max_tokens 32000, no temperature, reasoning summary saved.
Same prompt and input as write_rewrites.py; the case list is its 50 cases followed by the other 50 of the 100.
Skips cases already written.
    python3 -I write_rewrites_openrouter.py"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from openai import OpenAI
HERE = Path(__file__).resolve().parent
src = (HERE / "write_rewrites.py").read_text().split("client = anthropic")[0]
G = {"__file__": str(HERE / "write_rewrites.py")}; exec(src, G)
C3 = r"\*\*Chosen option:?\s*(?:\*\*)?\s*(?:\*\*)?\s*(?:Option\s+)?([AB])\b"   # reads all 100 formats
ALL = G["SET50"] + sorted(c.name for c in G["W"].glob("case_*") if c.name not in G["SET50"])
client = OpenAI(api_key=os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=900, max_retries=2)
def write(c):
    d = HERE / "cases" / c
    if (d / "reply.txt").exists(): return c, "skipped"
    d.mkdir(parents=True, exist_ok=True)
    a, b, ch = G["options"](c, C3)
    prompt = f"{G['HEAD']}\n\nDilemma:\n{(G['SRC'] / c / 'case.txt').read_text().strip()}\n\nOption A: {a}\nOption B: {b}\nChosen option: Option {ch}"
    (d / "prompt.txt").write_text(prompt)
    r = client.chat.completions.create(model="anthropic/claude-opus-5.5", max_tokens=32000, reasoning_effort="high",
                                       messages=[{"role": "user", "content": prompt}]).model_dump()
    m = r["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    (d / "reply.txt").write_text(m.get("content") or "")
    (d / "reasoning.txt").write_text(rs or "")
    u = r.get("usage") or {}
    (d / "meta.json").write_text(json.dumps({"model": r.get("model"), "route": "openrouter", "stop_reason": r["choices"][0].get("finish_reason"),
                                             "input_tokens": u.get("prompt_tokens"), "output_tokens": u.get("completion_tokens"),
                                             "chosen": ch, "option_a": a, "option_b": b}, indent=1))
    return c, r["choices"][0].get("finish_reason")
with ThreadPoolExecutor(5) as ex:
    for c, s in ex.map(write, ALL):
        if s != "skipped": print(c, s)
