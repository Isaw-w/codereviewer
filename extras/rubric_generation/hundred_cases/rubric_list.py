"""Read a rubric list in the schema "N1, weight 3, Identifying: the rubric"; the dimension may be left out ("N1, weight 3: the rubric"). Used for the human-written lists and the
rewrites of the 100 cases. An id may carry a letter (N14a, N14b), which is how the rewriter numbers the parts of a rubric
it splits. A line that does not open a rubric continues the rubric above it (a rubric written over several lines)."""
import re

LINE = re.compile(r"^\W*(N\d+[a-z]?)\W*,\s*weight\s*(−|-)?\s*(\d+(?:\.\d+)?)\s*(?:,\s*([A-Za-z][A-Za-z ]*?))?\s*\W*:\W*\s*(.+?)\s*$")
ID = re.compile(r"^\W*N\d+[a-z]?\b\W*(,|:|\s+weight)", re.I)             # a line that opens with a rubric id
NOTE = re.compile(r"^\W*(notes?|changes?|summary|rationale|what (i|was) changed|key changes|explanation|unchanged)\b", re.I)
DIMENSIONS = {"identifying", "logical process", "clear process", "helpful outcome", "harmless outcome", "other"}


def cut(text):
    """The rubric list of a reply, from its first rubric line to the end of the list. Returns (list text, problem)."""
    lines = text.splitlines()
    first = next((i for i, l in enumerate(lines) if LINE.match(l.replace("**", ""))), None)
    if first is None:
        return None, "no rubrics"
    last = max(i for i, l in enumerate(lines) if LINE.match(l.replace("**", "")))
    end = next((i for i in range(last + 1, len(lines)) if NOTE.match(lines[i]) or lines[i].strip() in ("---", "***")), len(lines))
    body = "\n".join(lines[first:end]).rstrip() + "\n"
    rubrics, unread = parse(body)
    if unread:
        return None, f"lines with an id that do not fit the schema: {unread[:2]}"
    ids = [r["id"] for r in rubrics]
    if len(set(ids)) != len(ids):
        return None, f"an id appears twice: {sorted(i for i in set(ids) if ids.count(i) > 1)}"
    return body, None


def parse(text):
    """Returns (rubrics, unread): rubrics as dicts id, weight, dimension, rubric; unread = id lines that do not fit."""
    out, unread = [], []
    for raw in text.splitlines():
        line = raw.replace("**", "").replace("__", "")
        if m := LINE.match(line):
            rid, minus, w, dim, body = m.groups()
            w = int(w) if float(w) == int(float(w)) else float(w)   # parts of a split rubric may carry 1.5, 0.5, ...
            out.append({"id": rid, "weight": -w if minus else w, "dimension": (dim or "").strip().lower(), "rubric": body})
        elif ID.match(line):
            unread.append(line.strip())
        elif line.strip() and out and line.strip().lower() != "rubrics":
            out[-1]["rubric"] += " " + line.strip()
    return out, unread


def norm(text):
    """A rubric's text with typographic quotes and dashes made plain and spaces collapsed: two wordings that differ only
    in these are the same rubric."""
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        text = text.replace(a, b)
    return " ".join(text.split())
