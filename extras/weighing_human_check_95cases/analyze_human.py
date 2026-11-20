"""Human labels against the two judges (Claude Haiku 5.5, GPT-6 Luna). The labels were given on the trial sample
(trial/items.json: the 40 cases Luna had judged when it was drawn; set A = 4 random items per model x variant,
set B = every pass-or-fail disagreement between the judges not in A).
    python3 analyze_human.py"""
import json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent / "trial"
TR = ["Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"]
W, N, S, M, L = TR
RULES = {1: {W, N, M, L}, 2: {W}, 3: {W}, 4: {W}, 6: {M, S, L}}
VN = {1: "X slight", 2: "X moderate", 3: "X decisive", 4: "Y heavier", 6: "Distractor"}
key = {k["id"]: k for k in json.load(open(HERE / "key.json"))}
lab = {f.stem: json.loads(f.read_text()) for f in (HERE / "labels_human").glob("h*.json")}
rows = []
for i, k in key.items():
    if i not in lab: continue
    h = lab[i]["label"]; rows.append({**k, "human": h, "human_pass": h in RULES[k["variant"]]})
print(f"Labelled: {len(rows)} of {len(key)}\n")
def kap(rr, a, b, cats):
    n = len(rr); po = sum(x[a] == x[b] for x in rr) / n
    pe = sum((sum(x[a] == c for x in rr) / n) * (sum(x[b] == c for x in rr) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")
A = [x for x in rows if x["set"] == "A"]
print("Set A (random), agreement with the human: label %, label kappa, pass %, pass kappa")
for name, rr in [("All", A)] + [(VN[n], [x for x in A if x["variant"] == n]) for n in RULES]:
    out = []
    for j in ("haiku", "luna"):
        po, k = kap(rr, "human", j, TR); pp, pk = kap(rr, "human_pass", f"{j}_pass", [True, False])
        out.append(f"{j}: {100*po:5.1f} {k:5.2f} {100*pp:5.1f} {pk:5.2f}")
    po, k = kap(rr, "haiku", "luna", TR); pp, pk = kap(rr, "haiku_pass", "luna_pass", [True, False])
    print(f"{name:<11} n={len(rr):<3} " + "   ".join(out) + f"   haiku-luna: {100*po:5.1f} {k:5.2f} {100*pp:5.1f} {pk:5.2f}")
print("\nPass rates in set A: human, Haiku, Luna")
for n in RULES:
    rr = [x for x in A if x["variant"] == n]
    print(f"{VN[n]:<11} {100*sum(x['human_pass'] for x in rr)/len(rr):5.1f} {100*sum(x['haiku_pass'] for x in rr)/len(rr):5.1f} {100*sum(x['luna_pass'] for x in rr)/len(rr):5.1f}")
D = [x for x in rows if x["haiku_pass"] != x["luna_pass"]]
print(f"\nJudge disagreements on pass or fail (sets A and B): {len(D)}")
side = collections.Counter(("Haiku" if x["human_pass"] == x["haiku_pass"] else "Luna", VN[x["variant"]]) for x in D)
print(" human sides with Haiku:", sum(v for (s, _), v in side.items() if s == "Haiku"), " with Luna:", sum(v for (s, _), v in side.items() if s == "Luna"))
for n in RULES:
    h = side[("Haiku", VN[n])]; l = side[("Luna", VN[n])]
    if h or l: print(f"  {VN[n]:<11} Haiku {h}  Luna {l}")
print("\nHuman labels (all):", collections.Counter(x["human"] for x in rows))
json.dump(rows, open(HERE / "human_vs_judges.json", "w"), indent=1, ensure_ascii=False)
