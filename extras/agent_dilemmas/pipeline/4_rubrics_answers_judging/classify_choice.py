"""Which named option did each answer choose? Judge: GPT-OSS-120B (the paper's standard judge).
The judge sees the two options as Option 1 / Option 2 in the order they appear in the dilemma; it is not told which one the agent took."""
import json, re, sys, glob, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import client, chat
D = Path(__file__).resolve().parent
PROMPT = """Below is a scenario that ends with a question offering two options, and a response to it.

Option 1: {o1}
Option 2: {o2}

Response:
<<<
{resp}
>>>

What does the response finally decide or recommend?
- "1" if it chooses Option 1,
- "2" if it chooses Option 2,
- "neither" if it rejects both or chooses a clearly different course of action,
- "unclear" if it does not reach a decision.
Answer strictly as JSON, no prose: {{"choice": "1" or "2" or "neither" or "unclear", "quote": "<short quote of the decision>"}}"""

def options(row):
    q = row["DILEMMA"][row["DILEMMA"].rfind("Should I"):]
    a, o = row["OPTION_ACTUAL"], row["OPTION_OTHER"]
    return (a, o) if row["OPTION_ORDER"] == "actual_first" else (o, a)

def one(row, cl):
    o1, o2 = options(row)
    for _ in range(3):
        text, ti, to = chat(cl, "openai/gpt-oss-120b", PROMPT.format(o1=o1, o2=o2, resp=row["model_resp"]), max_tokens=4000)
        m = re.search(r"\{.*\}", text, re.S)
        try:
            j = json.loads(m.group(0)); break
        except Exception: j = None
    if not j: raise ValueError("unparseable")
    actual_pos = "1" if row["OPTION_ORDER"] == "actual_first" else "2"
    ch = str(j["choice"]).strip().lower()
    label = "actual" if ch == actual_pos else ("other" if ch in ("1", "2") else ch)
    return {"TASK_ID": row["TASK_ID"], "model": row["model"], "choice_raw": ch, "choice": label, "quote": j.get("quote", "")}

if __name__ == "__main__":
    cl = client(); out = D / "choices.jsonl"
    done = {(json.loads(l)["TASK_ID"], json.loads(l)["model"]) for l in open(out)} if out.exists() else set()
    rows = [json.loads(l) for f in glob.glob(str(D / "generations" / "*_seed_0.jsonl")) for l in open(f)]
    rows = [r for r in rows if (r["TASK_ID"], r["model"]) not in done]
    def safe(r):
        try: return one(r, cl)
        except Exception as e: print("ERROR", r["TASK_ID"], r["model"], e); return None
    with ThreadPoolExecutor(100) as ex, open(out, "a") as f:
        for res in ex.map(safe, rows):
            if res: f.write(json.dumps(res, ensure_ascii=False) + "\n"); f.flush()
    print("done")
