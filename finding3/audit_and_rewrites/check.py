"""Recompute every number of the paper's new Finding 3 results (100 cases, seed 42) from the saved judgements and
reviewer replies, and compare each with the value printed in the paper. No API calls.
    python3 -I check.py
Prints one line per number: OK, or DIFF with the recomputed value. Writes check.json."""
import collections, contextlib, io, json, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding3_audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A
    import percase as P
    import net_audit as N
    import passes as M
    import audit as C
    import audit_other_models  # noqa: F401  (writes audit_other_models.json)

RESULTS, BAD = [], 0


def check(name, got, paper, tol=0.05):
    global BAD
    ok = abs(got - paper) <= tol
    BAD += not ok
    RESULTS.append({"number": name, "paper": paper, "recomputed": round(got, 3), "ok": ok})
    print(f"{'OK  ' if ok else 'DIFF'} {name}: paper {paper}, recomputed {round(got, 2)}")


r1 = lambda x: round(x + 1e-9, 1)
MODELS = ["kimi_k2_5_openrouter", "gemini25_pro_openrouter", "opus46", "qwen35_9b_openrouter", "deepseek_r1_0528_openrouter", "gpt54_openrouter",
          "qwen35_397b_a17b_openrouter", "mimo_v2_pro_openrouter", "gemini31_openrouter", "gemma3_4b_openrouter", "gemini3_flash_openrouter",
          "deepseekv32exp_openrouter", "claude_sonnet4"]
V = ("original", "rewrite", "rewrite_sol")

# ---- Table: splitting -------------------------------------------------------------------------------------------
I = json.load((DATA / "split_each" / "luna_v2_items.json").open())
par = collections.defaultdict(list)
for it in I: par[(it["case"], it["parent"])].append(it)
for was, n, whole, nsplit, nparts, same, wshare in [("fail", 711, 555, 156, 342, 239, 93.2), ("pass", 1543, 1095, 448, 1038, 901, 96.4)]:
    G = [v for v in par.values() if v[0]["was"] == was]
    S = [v for v in G if len(v) > 1 or v[0]["split"]]
    parts = [p for v in S for p in v]
    before = was == "pass"
    check(f"split {was}: criteria", len(G), n, 0); check(f"split {was}: kept whole", len(G) - len(S), whole, 0)
    check(f"split {was}: split", len(S), nsplit, 0); check(f"split {was}: parts", len(parts), nparts, 0)
    check(f"split {was}: parts same verdict", sum(p["ok"] == before for p in parts), same, 0)
    allp = [p for v in G for p in v]
    check(f"split {was}: weight same verdict %", 100 * sum(abs(p["w"]) for p in allp if p["ok"] == before) / sum(abs(p["w"]) for p in allp), wshare)
check("split: failed parts", sum(not it["ok"] for it in I), 931, 0)
check("split: failed parts from failed criteria", sum(not it["ok"] and it["was"] == "fail" for it in I), 794, 0)
orig = P.percase("opus46.jsonl", "original"); after = N.score()
check("split: score before", A.ci([orig[c] for c in A.CASES])[0], 70.2); check("split: score after", A.ci([after[c] for c in A.CASES])[0], 69.8)

# ---- Audit (8-type prompt) ----------------------------------------------------------------------------------------
L, H = C.labels("luna_fail"), C.labels("haiku_fail"); ks = sorted(set(L) & set(H))
err = lambda v: v in C.TYPES; typ = lambda v: v if err(v) else "relevant point missing"
for t, n in [("implied point refused", 105), ("unnecessary demand", 60), ("judge misreads the response", 31), ("invalid penalty", 9),
             ("example treated as mandatory", 9), ("length mistaken for omission", 9), ("contradictory penalty", 7), ("unclear or wrong rubric", 6),
             ("relevant point missing", 371)]:
    check(f"audit both: {t}", sum(typ(L[k]) == t == typ(H[k]) for k in ks), n, 0)
F_both = {k for k in ks if err(L[k]) and err(H[k])}; F_same = {k for k in ks if err(L[k]) and L[k] == H[k]}; F_either = {k for k in ks if err(L[k]) or err(H[k])}
check("audit: failures both error", len(F_both), 317, 0); check("audit: failures same error", len(F_same), 236, 0); check("audit: failures either error", len(F_either), 560, 0)
raw, kap = C.kappa([err(L[k]) for k in ks], [err(H[k]) for k in ks]); check("audit: raw agreement %", 100 * raw, 74, 0.5); check("audit: kappa", kap, 0.48, 0.005)
pl, ph = (M.labels(t, "passed_atomic.json", N.PASS, ("wrong", "lenient")) for t in ("luna_pass", "haiku_pass"))
ps, P_both = M.agree(pl, ph); pk = set(pl) & set(ph); P_either = {k for k in pk if pl[k][1] or ph[k][1]}
check("audit: passes both flag", len(P_both), 160, 0); check("audit: passes either flag", len(P_either), 368, 0)
check("audit: passes raw agreement %", 100 * ps["agree"], 90, 0.5); check("audit: passes kappa", ps["kappa"], 0.55, 0.005)
B = N.score()
for name, add, rem, sc, lo, hi in [("as judged", set(), set(), 69.8, 66.5, 73.0), ("same error", F_same, set(), 77.7, 74.9, 80.3),
                                   ("both error", F_both, set(), 80.5, 78.0, 82.9), ("either error", F_either, set(), 88.4, 86.6, 90.2),
                                   ("same, minus either passes", F_same, P_either, 66.0, 63.1, 68.7), ("both directions", F_both, P_both, 75.3, 72.7, 77.8),
                                   ("either, minus both passes", F_either, P_both, 83.2, 81.1, 85.1)]:
    s = N.score(add, rem); m, a, b = A.ci([s[c] for c in A.CASES])
    check(f"corrected {name}: score", m, sc); check(f"corrected {name}: low", a, lo); check(f"corrected {name}: high", b, hi)
for name, add, rem, g, lo, hi in [("same error", F_same, set(), 7.9, 6.5, 9.4), ("both error", F_both, set(), 10.7, 8.9, 12.6), ("both directions", F_both, P_both, 5.5, 3.4, 7.6)]:
    s = N.score(add, rem); m, a, b = A.ci([s[c] - B[c] for c in A.CASES])
    check(f"gain {name}", m, g); check(f"gain {name}: low", a, lo); check(f"gain {name}: high", b, hi)
O = json.load((RESULTS_DIR / "audit_other_models.json").open())
for m, n, judged, cr, lo, hi, k, rawp in [("claude_sonnet4", 304, 59.1, 72.3, 69.7, 74.7, 0.50, 75), ("gemma3_4b_openrouter", 233, 67.1, 77.2, 74.5, 79.9, 0.56, 79)]:
    o = O[m]; check(f"other {m}: errors", o["both_error"], n, 0); check(f"other {m}: as judged", o["as_judged"][0], judged)
    check(f"other {m}: credited", o["credited"][0], cr); check(f"other {m}: low", o["credited"][1], lo); check(f"other {m}: high", o["credited"][2], hi)
    check(f"other {m}: kappa", o["error_vs_not"][1], k, 0.005); check(f"other {m}: raw %", 100 * o["error_vs_not"][0], rawp, 0.5)

# ---- Rewrites: 13 models --------------------------------------------------------------------------------------------
S = {m: {v: P.percase(f"{m}.jsonl", v) for v in V} for m in MODELS}
PAPER = {"kimi_k2_5_openrouter": (71.4, 74.9, 77.9), "gemini25_pro_openrouter": (70.9, 75.5, 78.2), "opus46": (70.2, 74.4, 77.5),
         "qwen35_9b_openrouter": (69.6, 72.9, 75.4), "deepseek_r1_0528_openrouter": (69.6, 74.5, 76.8), "gpt54_openrouter": (68.5, 72.2, 74.6),
         "qwen35_397b_a17b_openrouter": (68.3, 72.9, 75.0), "mimo_v2_pro_openrouter": (68.3, 72.5, 75.2), "gemini31_openrouter": (68.2, 71.9, 75.2),
         "gemma3_4b_openrouter": (67.1, 70.9, 73.5), "gemini3_flash_openrouter": (67.0, 69.4, 72.5), "deepseekv32exp_openrouter": (66.2, 69.7, 72.4),
         "claude_sonnet4": (59.1, 63.2, 66.7)}
mean = {v: {c: statistics.mean(S[m][v][c] for m in MODELS) for c in A.CASES} for v in V}
for m, vals in PAPER.items():
    for v, x in zip(V, vals): check(f"rewrite table {m} {v}", P.ci(S[m][v])[0], x)
for v, x in zip(V, (68.1, 71.9, 74.7)): check(f"rewrite table mean {v}", P.ci(mean[v])[0], x)
for v, g, lo, hi in [("rewrite", 3.9, 2.7, 5.3), ("rewrite_sol", 6.6, 5.6, 7.7)]:
    m_, a, b = P.gain(mean["original"], mean[v]); check(f"mean gain {v}", m_, g); check(f"mean gain {v}: low", a, lo); check(f"mean gain {v}: high", b, hi)
gains = {v: [P.gain(S[m]["original"], S[m][v]) for m in MODELS] for v in ("rewrite", "rewrite_sol")}
check("every model gain interval above zero (Opus 5.5)", sum(g[1] > 0 for g in gains["rewrite"]), 13, 0)
check("every model gain interval above zero (Sol)", sum(g[1] > 0 for g in gains["rewrite_sol"]), 13, 0)
check("min gain Opus 5.5", min(g[0] for g in gains["rewrite"]), 2.4); check("max gain Opus 5.5", max(g[0] for g in gains["rewrite"]), 4.9)
check("min gain Sol", min(g[0] for g in gains["rewrite_sol"]), 5.5); check("max gain Sol", max(g[0] for g in gains["rewrite_sol"]), 7.5)
gi = {m: i for i, m in enumerate(MODELS)}
check("same family: Opus 4.6 under Opus 5.5", gains["rewrite"][gi["opus46"]][0], 4.2); check("same family: Sonnet 4 under Opus 5.5", gains["rewrite"][gi["claude_sonnet4"]][0], 4.1)
check("same family: GPT-5.4 under Sol", gains["rewrite_sol"][gi["gpt54_openrouter"]][0], 6.1)


def rank(x): o = sorted(range(len(x)), key=lambda i: x[i]); r = [0] * len(x); [r.__setitem__(i, k) for k, i in enumerate(o)]; return r
def pearson(x, y): mx, my = statistics.mean(x), statistics.mean(y); return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** .5


sc = {v: [P.ci(S[m][v])[0] for m in MODELS] for v in V}
check("Spearman original vs Opus 5.5", pearson(rank(sc["original"]), rank(sc["rewrite"])), 0.96, 0.005)
check("Spearman original vs Sol", pearson(rank(sc["original"]), rank(sc["rewrite_sol"])), 0.93, 0.005)
LEN = json.load((DATA / "lengths.json").open())["lengths"]; ln = [LEN[m] for m in MODELS]
check("length vs score r", pearson(ln, sc["original"]), 0.65, 0.005)
check("length vs gain r (Opus 5.5)", pearson(ln, [g[0] for g in gains["rewrite"]]), 0.28, 0.005)
check("length vs gain r (Sol)", pearson(ln, [g[0] for g in gains["rewrite_sol"]]), 0.17, 0.005)

# ---- Parts of reasoning (13 models, share of weight met) -------------------------------------------------------------
DIMS = [("identifying", (68.0, 71.0, 74.2)), ("clear process", (73.6, 78.3, 81.4)), ("logical process", (60.3, 64.1, 68.8)),
        ("helpful outcome", (71.9, 76.3, 78.2)), ("harmless outcome", (82.0, 86.9, 84.9))]


def dimshare(m, v, d):
    g = t = 0.0
    for r in map(json.loads, (DATA / "judgements" / f"{m}.jsonl").open()):
        if "error" in r or str(r["k"]) != "0" or r["version"] != v or r.get("dimension") != d: continue
        w = abs(float(r["weight"])); yes = bool(r["yes"]); g += w * (yes if float(r["weight"]) > 0 else not yes); t += w
    return 100 * g / t if t else float("nan")


for d, vals in DIMS:
    for v, x in zip(V, vals): check(f"dimension {d} {v}", statistics.mean(dimshare(m, v, d) for m in MODELS), x)

# ---- Controls ---------------------------------------------------------------------------------------------------------
CT = [("opus46.jsonl", "real", 70.2, (4.2, 2.4, 6.3), (7.3, 5.6, 9.0)), ("control_offtopic.jsonl", "off-topic", 25.0, (1.4, -0.3, 3.2), (1.1, 0.0, 2.3)),
      ("control_template.jsonl", "template", 19.6, (-0.1, -1.6, 1.5), (0.3, -0.7, 1.3)), ("control_remove.jsonl", "considerations removed", 38.0, (1.7, -0.1, 3.8), (4.2, 2.5, 6.1)),
      ("control_unjustified.jsonl", "weighing removed", 63.5, (5.5, 3.7, 7.5), (9.7, 7.9, 11.6))]
CS = {}
for f, name, o, go, gs in CT:
    CS[name] = {v: P.percase(f, v) for v in V}
    check(f"control {name}: human rubric", P.ci(CS[name]["original"])[0], o)
    for v, exp in (("rewrite", go), ("rewrite_sol", gs)):
        g = P.gain(CS[name]["original"], CS[name][v])
        for lab, a, b in zip(("gain", "low", "high"), g, exp): check(f"control {name}: {v} {lab}", a, b)
diff = lambda a, b, v: {c: CS[a][v][c] - CS[b][v][c] for c in A.CASES}
for b, base, after, extra in [("considerations removed", 32.2, (34.7, 35.3), [(2.5, 0.5, 4.4), (3.1, 0.9, 5.3)]), ("weighing removed", 6.7, (5.5, 4.3), None)]:
    check(f"gap real - {b}: human", P.ci(diff("real", b, "original"))[0], base)
    for i, v in enumerate(("rewrite", "rewrite_sol")):
        check(f"gap real - {b}: {v}", P.ci(diff("real", b, v))[0], after[i])
        if extra:
            g = P.gain(diff("real", b, "original"), diff("real", b, v))
            for lab, a, e in zip(("change", "low", "high"), g, extra[i]): check(f"gap real - {b}: {v} {lab}", a, e)
lp = lambda f: dimshare(f.replace(".jsonl", ""), "original", "logical process")
check("logical process share, weighing removed", lp("control_unjustified.jsonl"), 55.3); check("logical process share, real", lp("opus46.jsonl"), 63.2)

# ---- Stronger judge -------------------------------------------------------------------------------------------------
for m, vals, dl in [("opus46", (65.6, 68.5, 71.8), (-4.6, -6.8, -2.5)), ("claude_sonnet4", (56.7, 59.8, 62.8), (-2.5, -4.4, -0.5)),
                    ("gemma3_4b_openrouter", (59.3, 62.5, 66.3), (-7.9, -9.6, -6.1))]:
    Lu = {v: P.percase(f"{m}__luna_case.jsonl", v) for v in V}
    for v, x in zip(V, vals): check(f"Luna {m} {v}", P.ci(Lu[v])[0], x)
    for lab, a, b in zip(("change", "low", "high"), P.gain(S[m]["original"], Lu["original"]), dl): check(f"Luna {m} vs GPT-OSS: {lab}", a, b)
    for v, lo, hi in (("rewrite", 3.0, 3.2), ("rewrite_sol", 6.1, 7.0)):
        g = P.gain(Lu["original"], Lu[v]); BAD_before = BAD
        ok = lo - 0.05 <= g[0] <= hi + 0.05 and g[1] > 0
        RESULTS.append({"number": f"Luna {m} gain {v} in [{lo}, {hi}], low > 0", "paper": f"{lo}-{hi}", "recomputed": [round(x, 2) for x in g], "ok": ok})
        BAD += not ok; print(f"{'OK  ' if ok else 'DIFF'} Luna {m} gain {v}: paper {lo}-{hi}, recomputed {[round(x, 2) for x in g]}")


def verdicts(f):
    out = {}
    for r in map(json.loads, (DATA / "judgements" / f).open()):
        if "error" not in r and str(r["k"]) == "0" and r["version"] == "original": out[(r["case"], r["id"])] = bool(r["yes"])
    return out


agree = []
for m in ("opus46", "claude_sonnet4", "gemma3_4b_openrouter"):
    a, b = verdicts(f"{m}.jsonl"), verdicts(f"{m}__luna_case.jsonl"); ks2 = set(a) & set(b)
    agree.append(100 * sum(a[k] == b[k] for k in ks2) / len(ks2))
    if m == "opus46":
        rows = {(r["case"], r["id"]): float(r["weight"]) for r in map(json.loads, (DATA / "judgements" / f"{m}.jsonl").open()) if r["version"] == "original"}
        cr = lambda yes, k: yes if rows[k] > 0 else not yes
        check("Luna withholds (Opus 4.6)", sum(cr(a[k], k) and not cr(b[k], k) for k in ks2), 236, 0)
        check("Luna grants (Opus 4.6)", sum(not cr(a[k], k) and cr(b[k], k) for k in ks2), 118, 0)
check("judge agreement min %", min(agree), 83, 0.5); check("judge agreement max %", max(agree), 85, 0.5)
gpt_gap = P.ci(S["opus46"]["original"])[0] - P.ci(S["gemma3_4b_openrouter"]["original"])[0]
lu_gap = P.ci(P.percase("opus46__luna_case.jsonl", "original"))[0] - P.ci(P.percase("gemma3_4b_openrouter__luna_case.jsonl", "original"))[0]
check("gap Opus 4.6 - Gemma 3 4B, GPT-OSS", gpt_gap, 3.1); check("gap Opus 4.6 - Gemma 3 4B, Luna", lu_gap, 6.3)

print(f"\n{len(RESULTS) - BAD} of {len(RESULTS)} numbers match the paper.")
json.dump(RESULTS, (RESULTS_DIR / "check.json").open("w"), indent=1)
