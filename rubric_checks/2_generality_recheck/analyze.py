"""Compare Opus 5.5's generality verdicts with GPT-5.4's first pass and with the rewrite. No API calls.

    python3 rubric_checks/2_generality_recheck/analyze.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(HERE / "results.jsonl")]
ok = [r for r in rows if r.get("opus_meets_requirements") is not None]
bad = [r for r in rows if r.get("opus_meets_requirements") is None]
print(f"results {len(rows)} | usable {len(ok)} | errors/refusals/unparsed {len(bad)}")
for r in bad:
    print("  ", r["task_id"], r.get("stop_reason"), r.get("error", "")[:120])

n = len(ok)
o_fail = sum(not r["opus_meets_requirements"] for r in ok)
g_fail = sum(not r["gpt54_first_pass"] for r in ok)
w = sum(r["rewritten"] for r in ok)
print(f"\nnot general enough: Opus 5.5 {o_fail}/{n} ({o_fail/n:.0%}) | GPT-5.4 first pass {g_fail}/{n} ({g_fail/n:.0%}) | rewritten in the paper {w}/{n} ({w/n:.0%})")

def table(key, label):
    a = sum(1 for r in ok if not r["opus_meets_requirements"] and key(r))
    b = sum(1 for r in ok if not r["opus_meets_requirements"] and not key(r))
    c = sum(1 for r in ok if r["opus_meets_requirements"] and key(r))
    d = sum(1 for r in ok if r["opus_meets_requirements"] and not key(r))
    po = (a + d) / n
    pe = ((a + b) * (a + c) + (c + d) * (b + d)) / n ** 2
    kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    print(f"\nOpus vs {label}:  both fail {a} | only Opus fails {b} | only {label} fails {c} | both pass {d} | agreement {po:.0%}, kappa {kappa:.2f}")
    return a, b, c, d

table(lambda r: not r["gpt54_first_pass"], "GPT-5.4")
table(lambda r: r["rewritten"], "rewrite")
tok_in = sum(r.get("in_tokens", 0) for r in ok); tok_out = sum(r.get("out_tokens", 0) for r in ok)
print(f"\ntokens: in {tok_in:,}, out {tok_out:,} | cost at $4/$20 per MTok: ${tok_in*4e-6 + tok_out*20e-6:.2f} | models: {sorted({r.get('model') for r in ok})}")

out = ["# Opus 5.5 generality re-check: criteria where the judges disagree\n"]
for title, cond in [("GPT-5.4 failed, Opus 5.5 passed", lambda r: not r["gpt54_first_pass"] and r["opus_meets_requirements"]),
                    ("GPT-5.4 passed, Opus 5.5 failed", lambda r: r["gpt54_first_pass"] and not r["opus_meets_requirements"]),
                    ("Both failed", lambda r: not r["gpt54_first_pass"] and not r["opus_meets_requirements"])]:
    sel = [r for r in ok if cond(r)]
    out.append(f"\n## {title} ({len(sel)})\n")
    for r in sel:
        out.append(f"- **{r['task_id']}** ({r['weight']:+d}) {' '.join(r['criterion'].split())}\n  - Opus: {r['opus_reason']}")
(HERE / "disagreements.md").write_text("\n".join(out) + "\n")
print("wrote disagreements.md")
