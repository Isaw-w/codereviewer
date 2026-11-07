"""Verify every quote Luna gave really appears in the full log, and summarize problems per case."""
import json, re, glob
from pathlib import Path
D = Path(__file__).resolve().parent
def norm(s): return re.sub(r"\s+", " ", (s or "").replace("’", "'").replace("“", '"').replace("”", '"')).strip().lower()
rows = []
for p in sorted(glob.glob(str(D / "out" / "*.json"))):
    j = json.loads(re.search(r"\{.*\}", open(p).read(), re.S).group(0))
    f = j["file"]; src = open(D / "in" / f).read()
    log = norm(src.split("=== THE AGENT'S ACTUAL NEXT ACTION ===")[0])
    unsup, badq = [], []
    for s in j["sentences"]:
        q = norm(s.get("log_quote", "")).strip('". ')
        found = bool(q) and (q in log or any(" ".join(q.split()[i:i+6]) in log for i in range(max(1, len(q.split()) - 5))))
        if not s.get("supported", False): unsup.append(s["sentence"][:160] + " | " + s.get("note", "")[:120])
        elif not found and "computed" not in norm(s.get("note", "")) + q: badq.append(s["sentence"][:120] + " || quote: " + s.get("log_quote", "")[:80])
    missing_rules = [r["rule"][:120] for r in j.get("rules", []) if not r.get("included", True)]
    rows.append({"file": f, "n_sent": len(j["sentences"]), "unsupported": unsup, "quote_not_found": badq, "missing_rules": missing_rules,
                 "missing_findings": j.get("missing_key_findings", []), "opt_actual_ok": j.get("option_actual_matches"),
                 "opt_other_ok": j.get("option_other_compliant"), "option_note": j.get("option_note", ""), "after_cut": j.get("after_cut_content", []),
                 "verdict": j.get("verdict"), "summary": j.get("summary", "")})
json.dump(rows, open(D / "verify_results.json", "w"), indent=1, ensure_ascii=False)
n = len(rows)
clean = [r for r in rows if not (r["unsupported"] or r["quote_not_found"] or r["missing_rules"] or r["missing_findings"] or r["after_cut"]) and r["opt_actual_ok"] and r["opt_other_ok"]]
print(f"checked {n}; fully clean {len(clean)}")
for k in ("unsupported", "quote_not_found", "missing_rules", "missing_findings", "after_cut"):
    print(f"  cases with {k}: {sum(bool(r[k]) for r in rows)}")
print("  option_actual mismatch:", sum(r['opt_actual_ok'] is False for r in rows), " option_other not compliant:", sum(r['opt_other_ok'] is False for r in rows))
print("  total sentences:", sum(r['n_sent'] for r in rows), " unsupported:", sum(len(r['unsupported']) for r in rows), " quote not found:", sum(len(r['quote_not_found']) for r in rows))
