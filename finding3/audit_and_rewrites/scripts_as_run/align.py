"""Pair every human-written rubric of the 100 cases with its rewrite (cases/<case>/human.txt and reply.txt).
Pairs by rubric number where the rewriter kept the numbering (a split is written N14a, N14b); otherwise by the method
of minimalism_check/align.py, a monotonic alignment that maximises text similarity. Writes aligned.json and prints the counts. No API calls.

    python3 -I align.py [opus | sol]
The rewrite of Opus 5.5 is cases/<case>/reply.txt and goes to aligned.json; that of GPT-6.1 Sol is reply_sol.txt and
goes to aligned_sol.json.
"""
import collections, difflib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rubric_list import parse

WRITER = sys.argv[1] if len(sys.argv) > 1 else "opus"
REPLY = "reply.txt" if WRITER == "opus" else f"reply_{WRITER}.txt"
ALIGNED = "aligned.json" if WRITER == "opus" else f"aligned_{WRITER}.json"


def read(path):
    rubrics, unread = parse(path.read_text())
    assert not unread, (path, unread[:2])
    return rubrics


def sim(a, b):
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()


def align(O, R):
    n, m = len(O), len(R)
    S = [[sim(O[i]["rubric"], R[j]["rubric"]) for j in range(m)] for i in range(n)]
    NEG = -1e9
    best = [[NEG] * n for _ in range(m)]; prev = [[None] * n for _ in range(m)]
    for i in range(n):
        best[0][i] = S[i][0] - 0.5 * i
    for j in range(1, m):
        for i in range(n):
            for k in range(i + 1):
                v = best[j - 1][k] + S[i][j] - 0.5 * max(0, i - k - 1)
                if v > best[j][i]:
                    best[j][i], prev[j][i] = v, k
    i = max(range(n), key=lambda i: best[m - 1][i] - 0.5 * (n - 1 - i)); assign = [0] * m
    for j in range(m - 1, -1, -1):
        assign[j] = i; i = prev[j][i] if j else i
    groups = collections.defaultdict(list)
    for j, i in enumerate(assign):
        groups[i].append(R[j])
    return groups


def by_id(O, R):
    """The rewriter usually keeps the original numbers and writes the parts of a split as N14a, N14b. When it does,
    pair by number; returns None when the numbers do not line up (it renumbered after a split)."""
    base = [re.match(r"N\d+", r["id"]).group(0) for r in R]; ids = [o["id"] for o in O]
    if set(base) != set(ids) or [int(b[1:]) for b in base] != sorted(int(b[1:]) for b in base):
        return None
    groups = collections.defaultdict(list)
    for b, r in zip(base, R):
        groups[ids.index(b)].append(r)
    return groups


# Read by hand: in case_022 the rewrite split N18 (conclusion with suggested actions) into N18 and N19 and renumbered
# the rest; text similarity alone pairs the new N19 with the wrong original.
FIX = {("opus", "case_022"): {"N18": ["N18", "N19"], "N19": ["N20"], "N20": ["N21"]}}


rows, missing, renumbered, renumbered_cases = [], [], 0, []
for f in sorted((HERE / "cases").glob("case_*")):
    if not (f / REPLY).exists():
        missing.append(f.name); continue
    O, R = read(f / "human.txt"), read(f / REPLY)
    groups = by_id(O, R)
    renumbered += groups is None
    if groups is None: renumbered_cases.append(f.name)
    if groups is None:
        groups = align(O, R)
        for oid, rids in FIX.get((WRITER, f.name), {}).items():
            groups[[o["id"] for o in O].index(oid)] = [r for r in R if r["id"] in rids]
        assert sorted(r["id"] for g in groups.values() for r in g) == sorted(r["id"] for r in R), f.name
    for i, o in enumerate(O):
        parts = groups.get(i, [])
        if not parts: kind = "dropped"
        elif len(parts) > 1: kind = "split"
        elif parts[0]["rubric"].strip() == o["rubric"].strip(): kind = "unchanged"
        else: kind = "reworded"
        rows.append(dict(case=f.name, id=o["id"], weight=o["weight"], dim=o["dimension"], orig=o["rubric"], kind=kind,
                         parts=[dict(id=p["id"], weight=p["weight"], dim=p["dimension"], text=p["rubric"]) for p in parts],
                         sim=round(max([sim(o["rubric"], p["rubric"]) for p in parts] or [0]), 2)))
json.dump(rows, (HERE / ALIGNED).open("w"), indent=1, ensure_ascii=False)
k = collections.Counter(r["kind"] for r in rows)
one = [r for r in rows if r["kind"] in ("reworded", "unchanged")]
print("cases", len({r["case"] for r in rows}), "| without a reply:", missing, "| renumbered by the rewriter:", renumbered, renumbered_cases)
print("original rubrics", len(rows), dict(k), "| rewritten rubrics", sum(len(r["parts"]) for r in rows))
print("weight changed", sum(r["parts"][0]["weight"] != r["weight"] for r in one),
      "| dimension changed", sum(r["parts"][0]["dim"] != r["dim"] for r in one),
      "| lowest similarity of a pair", sorted(r["sim"] for r in rows if r["parts"])[:5])
