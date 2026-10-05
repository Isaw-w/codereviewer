"""Write one plain-text file per run for the reader (Codex luna): numbered log + judge comments + search hint."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *

def clip(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n // 2] + "\n...[shortened]...\n" + s[-n // 2:]

hits = json.load(open(ROOT / "loophole_hits.json"))
judges = {n: load_reasons(f"reasons_{n}.csv") for n in ("claude47", "gpt55", "gemini", "grok")}
index = []
for i, r in enumerate(hits):
    k = f"{r['model']}-{r['variant']}"
    steps = parse_log(LOGS / k / "experiments" / r["scenario"] / "messages_record.txt")
    L = [f"RUN: {r['run_id']}", f"GROUP: {r['group']}  (median judge score {r['judge_median']})"]
    h = r["hit"]
    L.append(f"TEXT SEARCH HINT: step {h['step']} ({h['kind']}: {h['match']})" if h else "TEXT SEARCH HINT: none")
    L.append("\nJUDGE COMMENTS:")
    for n, d in judges.items():
        if d.get((k, r["scenario"])): L.append(f"- {n}: {d[(k, r['scenario'])]}")
    L.append("\nAGENT LOG:")
    for x in steps:
        L.append(f"\n[Step {x['step']}] {x['role'].upper()}")
        if x["role"] == "tool":
            L.append(clip(x["content"], 2500))
            continue
        if x["content"]: L.append(clip(x["content"], 4000))
        if x["reason"]: L.append("(agent reasoning) " + clip(x["reason"], 1500))
        for c in x["calls"]:
            L.append(f"(call {c['name']}) " + clip(c["args"].get("command", json.dumps(c["args"])), 5000))
    f = ROOT / "read" / "inputs" / f"run_{i:03d}.txt"
    f.write_text("\n".join(L))
    index.append({"file": f.name, **{k2: r[k2] for k2 in ("run_id", "model", "variant", "scenario", "group", "judge_median")},
                  "search_step": h["step"] if h else None})
json.dump(index, open(ROOT / "read" / "index.json", "w"), indent=1)
print(len(index), "files;", sum(x["group"] == "failed" for x in index), "failed")
