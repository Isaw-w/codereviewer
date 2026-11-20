"""Cut the rewritten dilemma out of each reversal reply: drop the heading, stop at the option list or the change list."""
import json, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
STOP = re.compile(r"^(\**Option A|---|#|\*\*(Sentences|Added|Why))")
def dilemma(reply):
    lines = reply.strip().splitlines()
    if lines[0].startswith("#") or lines[0].startswith("**Rewritten"): lines = lines[1:]
    out = []
    for l in lines:
        if STOP.match(l.strip()): break
        out.append(l)
    return "\n".join(out).strip()
if __name__ == "__main__":
    for d in sorted((HERE / "cases").iterdir()):
        t = dilemma((d / "reply.txt").read_text())
        print("===", d.name, len(t.split()), "words\n...", t[-350:], "\n")
