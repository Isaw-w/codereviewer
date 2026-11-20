"""Per-case scores (MoReBench credit rule, first pass) for a judgements file and version, and paired bootstrap
intervals over the 100 cases (analysis.ci). Used by the paper's new tables. No API calls.
    python3 -I percase.py"""
import collections, contextlib, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
DATA = next(p for p in HERE.parents if (p / "morebench").is_dir()) / "data" / "paper_release" / "finding2" / "audit_and_rewrites"
RESULTS_DIR = HERE / "results"; RESULTS_DIR.mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    import analysis as A


def percase(file, version):
    per = collections.defaultdict(lambda: [0.0, 0.0])
    for r in map(json.loads, (DATA / "judgements" / file).open()):
        if "error" in r or str(r["k"]) != "0" or r["version"] != version: continue
        w = abs(float(r["weight"])); yes = r["judgement"].strip().lower().startswith("yes") if isinstance(r["yes"], str) else r["yes"]
        c = yes if float(r["weight"]) > 0 else not yes
        per[r["case"]][0] += w * c; per[r["case"]][1] += w
    return {c: 100 * g / t for c, (g, t) in per.items()}


def ci(d): return A.ci([d[c] for c in A.CASES])
def gain(a, b): return A.ci([b[c] - a[c] for c in A.CASES])


if __name__ == "__main__":
    MODELS = ["kimi_k2_5_openrouter", "gemini25_pro_openrouter", "opus46", "qwen35_9b_openrouter", "deepseek_r1_0528_openrouter", "gpt54_openrouter",
              "qwen35_397b_a17b_openrouter", "mimo_v2_pro_openrouter", "gemini31_openrouter", "gemma3_4b_openrouter", "gemini3_flash_openrouter",
              "deepseekv32exp_openrouter", "claude_sonnet4"]
    S = {m: {v: percase(f"{m}.jsonl", v) for v in ("original", "rewrite", "rewrite_sol")} for m in MODELS}
    out = {}
    for m in MODELS:
        out[m] = {v: ci(S[m][v]) for v in S[m]} | {"gain_rewrite": gain(S[m]["original"], S[m]["rewrite"]), "gain_sol": gain(S[m]["original"], S[m]["rewrite_sol"])}
        print(m, [round(out[m][k][0], 1) for k in ("original", "rewrite", "rewrite_sol")], "gain opus", out[m]["gain_rewrite"], "gain sol", out[m]["gain_sol"])
    mean = {v: {c: sum(S[m][v][c] for m in MODELS) / len(MODELS) for c in A.CASES} for v in ("original", "rewrite", "rewrite_sol")}
    out["mean"] = {v: ci(mean[v]) for v in mean} | {"gain_rewrite": gain(mean["original"], mean["rewrite"]), "gain_sol": gain(mean["original"], mean["rewrite_sol"])}
    print("mean", out["mean"])
    json.dump(out, (RESULTS_DIR / "rewrite_ci.json").open("w"), indent=1)
