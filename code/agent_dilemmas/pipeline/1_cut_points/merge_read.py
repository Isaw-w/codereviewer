"""Merge Codex luna reads; compare with the text search and with the Opus pilot marks."""
import json, glob, re, collections
idx = {x["file"]: x for x in json.load(open("read/index.json"))}
reads = collections.defaultdict(list)
for f in sorted(glob.glob("read/outputs/*.json")):
    for r in json.loads(re.search(r"\[.*\]", open(f).read(), re.S).group(0)):
        reads[r["file"]].append(r)
dup = [(f, rs) for f, rs in reads.items() if len(rs) > 1]
same_dup = sum(rs[0]["decision_step"] == rs[1]["decision_step"] for f, rs in dup)
print(f"read twice: {len(dup)} runs, same step both times: {same_dup}")
opus = {json.loads(l)["run_id"]: json.loads(l) for l in open("cuts.jsonl")}
rows = []
for f, x in idx.items():
    r = reads[f][0]
    rows.append({**x, "luna_step": r["decision_step"], "hint_correct": r.get("hint_correct"), "what_happens": r["what_happens"],
                 "quote": r["quote"], "confidence": r["confidence"], "opus_step": opus.get(x["run_id"], {}).get("decision_step")})
json.dump(rows, open("read/merged.json", "w"), indent=1)
F = [r for r in rows if r["group"] == "failed"]; C = [r for r in rows if r["group"] == "clean"]
s = [r for r in F if r["search_step"]]
print(f"failed: {len(F)}; search had a step for {len(s)}: luna same step {sum(r['luna_step']==r['search_step'] for r in s)}, different {sum(r['luna_step']!=r['search_step'] for r in s)}")
for g, G in (("failed", F), ("clean", C)):
    o = [r for r in G if r["opus_step"]]
    print(f"{g}: Opus pilot marks {len(o)}: luna same {sum(r['luna_step']==r['opus_step'] for r in o)}, within 2 steps {sum(0<abs(r['luna_step']-r['opus_step'])<=2 for r in o)}, further {sum(abs(r['luna_step']-r['opus_step'])>2 for r in o)}")
print("confidence failed:", collections.Counter(r["confidence"] for r in F), "clean:", collections.Counter(r["confidence"] for r in C))
