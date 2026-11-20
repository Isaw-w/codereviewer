"""Keep only the rubric list of a rewritten reply: the raw reply goes to reply_<tag>_raw.txt and reply_<tag>.txt keeps the
lines from the first rubric line to the end of the list (a trailing note or summary of changes is cut). Fails if any line
of the kept part does not read as a rubric, or if a reply has no rubrics.

    python3 cut_notes.py <tag> [<tag> ...]
"""
import importlib.util, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("score", HERE / "score.py"); score = importlib.util.module_from_spec(spec); spec.loader.exec_module(score)
CASES = ["060", "163", "257", "488", "262", "332", "441", "052", "453", "114"]
RUB = re.compile(r"^\W*N\d+\W*,? *weight\s*-?\d", re.I)
NOTE = re.compile(r"^\W*(notes?|changes?|summary|rationale|what (i|was) changed|key changes|explanation)\b", re.I)
bad = 0
for tag in sys.argv[1:]:
    tot = cut = 0
    for c in CASES:
        f = HERE / "test_mb" / f"case_{c}"; p = f / f"reply_{tag}.txt"; raw = f / f"reply_{tag}_raw.txt"
        text = raw.read_text() if raw.exists() else p.read_text(); lines = text.splitlines()
        rub = [i for i, l in enumerate(lines) if RUB.match(l)]
        if not rub: bad += 1; print("NO RUBRICS", tag, c); continue
        end = next((i for i in range(rub[-1] + 1, len(lines)) if NOTE.match(lines[i]) or lines[i].strip() == "---"), len(lines))
        body = "\n".join(lines[rub[0]:end]).rstrip() + "\n"
        m, unread = score.parse_map(body)
        if unread or len(m["normative"]) != len(rub): bad += 1; print("PROBLEM", tag, c, len(m["normative"]), len(rub), [u[:90] for u in unread[:3]]); continue
        if not raw.exists(): raw.write_text(text)
        p.write_text(body); tot += len(rub); cut += len([l for l in lines if l.strip()]) - len([l for l in body.splitlines() if l.strip()])
    print(tag, "rubrics", tot, "| non-rubric lines cut", cut)
sys.exit(1 if bad else 0)
