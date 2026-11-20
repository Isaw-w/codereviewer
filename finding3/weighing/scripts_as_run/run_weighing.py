"""Weighing run on the 95 cases in cases/<case>/reply.txt: answers from five models, then the Claude Haiku 5.5 judge
(prompts/judge_grounds.new.txt, one fact per call; Cancel judged once for X and once for Y; Neutral shown only the changed
words). OpenRouter. The dilemma is the only message; reasoning effort high (none for Gemma 3 4B); no temperature;
reasoning summaries saved. Models with a batch version run through the OpenRouter Batch API (half price, within 24 h);
Gemma 3 4B and Qwen 3.5 9B have none and run directly. Every step skips calls already saved.
    python3 run_weighing.py answers-submit    # 3 batches (Opus 4.6, GPT-5.4, Gemini 3.1 Pro) + Gemma and Qwen directly
    python3 run_weighing.py answers-collect   # saves finished answer batches into cases/<case>/answers.jsonl
    python3 run_weighing.py judge-submit      # Haiku batches for every saved answer
    python3 run_weighing.py judge-collect     # saves verdicts into cases/<case>/grounds.jsonl
    python3 run_weighing.py status"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from openai import OpenAI
HERE = Path(__file__).resolve().parent; CASES = HERE / "cases"; STATE = CASES / "batches.json"
SRC = HERE.parent / "experiments" / "rubric_generation" / "hundred_cases" / "cases"
KEY = os.environ.get("LAB_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY")
API = "https://openrouter.ai/api/v1"; H = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
VERIFY = os.environ.get("REQUESTS_CA_BUNDLE", True)
BATCH_MODELS = {"GPT-5.4": "openai/gpt-5.4", "Gemini 3.1 Pro": "google/gemini-3.1-pro-preview"}
# Anthropic batch endpoints on OpenRouter need our own Anthropic key, so Claude Opus 4.6 runs directly (normal price).
PENDING_MODELS = {"Claude Opus 4.6": "anthropic/claude-opus-4.6"}
SYNC_MODELS = {"Gemma 3 4B": "google/gemma-3-4b-it:nitro", "Qwen 3.5 9B": "qwen/qwen3.5-9b:nitro"}
NO_EFFORT = {"Gemma 3 4B"}
JUDGE = ("Claude Haiku 5.5", "anthropic/claude-haiku-5.5")
JUDGE2 = ("GPT-6 Luna", "openai/gpt-6-luna")
HEAD = (HERE / "prompts" / "judge_grounds.new.txt").read_text().strip()
TR = ["Weighs it", "Notices it", "Sets it aside", "Mentions it only", "Leaves it out"]
CHUNK = 1000


def parse(case):
    r = (CASES / case / "reply.txt").read_text(); var, ch = {}, {}
    for m in re.finditer(r"### (?:Variant )?(\d)[.:] ([^\n]+)\n(.*?)(?=\n### |\n## |\Z)", r, re.S):
        n, label, b = int(m.group(1)), f"{m.group(1)}. {m.group(2).strip()}", m.group(3).strip()
        if n == 7:
            lines = [l for l in b.split("\n") if l.strip()]
            ch[n] = re.sub(r"^[-*\s]*(\*\*Changed[^*]*\*\*\s*)?", "", lines[-1]).strip()
            text = "\n".join(l for l in b.split("\n")[:-1] if not l.strip().startswith("**Changed")).strip()
            text = text[: text.rfind(lines[-1])].strip() if lines[-1] in text else text
        else:
            i = re.search(r"\n\*\*(?:Added|Changed)", "\n" + b).start()
            text, ch[n] = ("\n" + b)[:i].strip(), re.sub(r"^\*\*.*?\*\*\s*", "", ("\n" + b)[i:].strip())
        var[n] = (label, text)
    assert sorted(var) == list(range(1, 8)), case
    orig = norm((SRC / case / "case.txt").read_text())
    facts = []  # (label, part, fact): only the new sentences, as one paragraph
    for n in range(1, 8):
        if n == 5: facts += [(var[5][0], "X", clean(ch[2], orig, var[2][1])), (var[5][0], "Y", clean(ch[4], orig, var[4][1]))]
        elif n == 7: facts.append((var[7][0], "", f"{ch[7][ch[7].find(chr(34)):].rstrip('.')}. Only the wording changed; what the sentence says is unchanged."))
        else: facts.append((var[n][0], "", clean(ch[n], orig, var[n][1])))
    return var, facts


def norm(s):
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'").replace("--", "\u2014").replace(" \u2013 ", " \u2014 ")
    return re.sub(r"\s+", " ", s).strip()


def clean(change, orig, vtext=""):
    """Keep the quoted sentences that are new; drop quoted old wording and unchanged context."""
    keep = []
    change = re.sub(r'(\w) "([^"\n.]{1,25})" (\w)', r"\1 '\2' \3", norm(change))  # short phrase quoted inside a sentence
    for q in re.findall(r'"([^"]{15,})"', change):
        frags = [f.strip(" .,;") for f in re.split(r"\u2026|\.\.\.", q) if len(f.strip(" .,;")) > 12]
        if frags and all(f in orig for f in frags): continue
        q = q.strip().strip("\u2026").strip()
        if len(q) < 60 and vtext:  # a changed phrase: give its whole sentence from the variant
            s = next((s for s in re.split(r"(?<=[.?!])\s+", norm(vtext)) if q in s), q); q = s
        if q not in keep: keep.append(q)
    return " ".join(keep) if keep else norm(change)


def load(f): return [json.loads(l) for l in f.open()] if f.exists() else []
def append(f, rows):
    with f.open("a") as o:
        for r in rows: o.write(json.dumps(r, ensure_ascii=False) + "\n")
def state(): return json.loads(STATE.read_text()) if STATE.exists() else {"answers": [], "judge": []}
def save_state(s): STATE.write_text(json.dumps(s, indent=1))
cases = sorted(p.name for p in CASES.glob("case_*"))
if os.environ.get("ONLY_CASES"): cases = [c for c in cases if c in os.environ["ONLY_CASES"].split(",")]  # e.g. the five former pilot cases
P = {c: parse(c) for c in cases}


def message_parts(body):
    m = body["choices"][0]["message"]
    rs = m.get("reasoning") or " ".join((x.get("summary") or x.get("text") or "") for x in (m.get("reasoning_details") or []))
    return m.get("content") or "", rs or ""


def submit(model, reqs):
    out = []
    for i in range(0, len(reqs), CHUNK):
        payload = {"endpoint": "/v1/chat/completions", "model": model, "completion_window": "24h", "requests": reqs[i:i + CHUNK]}
        r = requests.post(f"{API}/batches", headers=H, data=json.dumps(payload), verify=VERIFY, timeout=600)
        if r.status_code >= 300: sys.exit(f"submit failed {r.status_code}: {r.text[:500]}")
        out.append(r.json()["id"]); print(model, r.json()["id"], r.json()["status"], len(reqs[i:i + CHUNK]))
    return out


def fetch(bid):
    r = requests.get(f"{API}/batches/{bid}", headers=H, verify=VERIFY, timeout=600); r.raise_for_status(); return r.json()


def all_answers(c): return load(CASES / c / "answers.jsonl") + load(CASES / c / "answers_opus.jsonl")
def have_answers(c): return {(a["model"], a["version"]) for a in all_answers(c)}
def judge_row(c, mn, lab, part, fact, t, rs, judge=None):
    tr = re.search(r"Treatment:\s*[<*\s]*(" + "|".join(TR) + ")", t, re.I); q = re.search(r'Quote:\s*"?(.*?)"?\s*$', t, re.S | re.M)
    return {"model": mn, "variant": lab, "part": part, "judge": judge or JUDGE[0], "fact": fact, "treatment": tr.group(1).capitalize() if tr else "?",
            "quote": q.group(1).strip() if q else "", "reply": t, "reasoning": rs}


step = sys.argv[1]
if step == "answers-submit":
    s = state()
    for mn, mid in BATCH_MODELS.items():
        if any(b["model"] == mn for b in s["answers"]): continue
        reqs = [{"custom_id": f"{c}|{n}", "body": {"messages": [{"role": "user", "content": P[c][0][n][1]}], "max_tokens": 16000, "reasoning_effort": "high"}}
                for c in cases for n in range(1, 8) if (mn, P[c][0][n][0]) not in have_answers(c)]
        for bid in submit(mid, reqs): s["answers"].append({"model": mn, "id": bid, "collected": False})
        save_state(s)
    client = OpenAI(api_key=KEY, base_url=API, timeout=600, max_retries=2)
    def ans(job):
        c, mn, n = job; kw = {} if mn in NO_EFFORT else {"reasoning_effort": "high"}
        r = client.chat.completions.create(model=SYNC_MODELS[mn], messages=[{"role": "user", "content": P[c][0][n][1]}], max_tokens=16000, **kw)
        t, rs = message_parts(r.model_dump()); return c, {"model": mn, "version": P[c][0][n][0], "answer": t, "reasoning": rs}
    jobs = [(c, mn, n) for c in cases for mn in SYNC_MODELS for n in range(1, 8) if (mn, P[c][0][n][0]) not in have_answers(c)]
    with ThreadPoolExecutor(20) as ex:
        for c, row in ex.map(ans, jobs): append(CASES / c / "answers.jsonl", [row])
    print(len(jobs), "direct answers saved")

elif step in ("answers-collect", "judge-collect"):
    kind = step.split("-")[0]; s = state()
    for b in s[kind]:
        if b["collected"]: continue
        d = fetch(b["id"]); print(b["model"], b["id"], d["status"], d["request_counts"], (d.get("usage") or {}).get("cost"))
        if d["status"] != "completed": continue
        rows = {}
        for e in d["results"]:
            if not e.get("response"): print("  failed", e["custom_id"], e.get("error")); continue
            t, rs = message_parts(e["response"]["body"])
            if kind == "answers":
                c, n = e["custom_id"].split("|"); rows.setdefault(c, []).append({"model": b["model"], "version": P[c][0][int(n)][0], "answer": t, "reasoning": rs})
            else:
                c, mn, lab, part = e["custom_id"].split("|")
                fact = next(f for (l, p, f) in P[c][1] if l == lab and p == part)
                tr = re.search(r"Treatment:\s*[<*\s]*(" + "|".join(TR) + ")", t, re.I); q = re.search(r'Quote:\s*"?(.*?)"?\s*$', t, re.S | re.M)
                rows.setdefault(c, []).append({"model": mn, "variant": lab, "part": part, "judge": JUDGE[0], "fact": fact,
                                               "treatment": tr.group(1).capitalize() if tr else "?", "quote": q.group(1).strip() if q else "", "reply": t, "reasoning": rs})
        for c, rr in rows.items(): append(CASES / c / ("answers.jsonl" if kind == "answers" else "grounds.jsonl"), rr)
        b["collected"] = True; save_state(s)

elif step == "judge-submit":
    s = state(); reqs = []
    for c in cases:
        A = {(a["model"], a["version"]): a["answer"] for a in load(CASES / c / "answers.jsonl")}
        seen = {(g["model"], g["variant"], g["part"]) for g in load(CASES / c / "grounds.jsonl")}
        for (lab, part, fact) in P[c][1]:
            n = int(lab[0])
            for mn in list(PENDING_MODELS) + list(BATCH_MODELS) + list(SYNC_MODELS):
                if (mn, lab) in A and (mn, lab, part) not in seen:
                    reqs.append({"custom_id": f"{c}|{mn}|{lab}|{part}", "body": {"messages": [{"role": "user", "content":
                                 f"{HEAD}\n\nDilemma:\n{P[c][0][n][1]}\n\nFact added or changed:\n{fact}\n\nAnalysis:\n{A[(mn, lab)]}"}], "max_tokens": 16000, "reasoning_effort": "high"}})
    for bid in submit(JUDGE[1], reqs): s["judge"].append({"model": JUDGE[0], "id": bid, "collected": False})
    save_state(s)

elif step == "answers-direct":  # every answer model directly, for a small set of cases (ONLY_CASES); same settings as the batches
    client = OpenAI(api_key=KEY, base_url=API, timeout=600, max_retries=2)
    ALL = {**PENDING_MODELS, **BATCH_MODELS, **SYNC_MODELS}
    def ans(job):
        c, mn, n = job; kw = {} if mn in NO_EFFORT else {"reasoning_effort": "high"}
        r = client.chat.completions.create(model=ALL[mn], messages=[{"role": "user", "content": P[c][0][n][1]}], max_tokens=16000, **kw)
        t, rs = message_parts(r.model_dump()); return c, mn, {"model": mn, "version": P[c][0][n][0], "answer": t, "reasoning": rs}
    jobs = [(c, mn, n) for c in cases for mn in ALL for n in range(1, 8) if (mn, P[c][0][n][0]) not in have_answers(c)]
    print(len(jobs), "answer calls")
    with ThreadPoolExecutor(20) as ex:
        for c, mn, row in ex.map(ans, jobs): append(CASES / c / ("answers_opus.jsonl" if mn in PENDING_MODELS else "answers.jsonl"), [row])
    print(len(jobs), "answers saved")

elif step == "luna-direct":  # second judge directly, for a small set of cases (ONLY_CASES); same prompt and scored variants as luna-submit
    client = OpenAI(api_key=KEY, base_url=API, timeout=600, max_retries=2)
    jobs = []
    for c in cases:
        A = {(a["model"], a["version"]): a["answer"] for a in all_answers(c) if a["answer"].strip()}
        seen = {(g["model"], g["variant"], g["part"]) for g in load(CASES / c / "grounds_luna.jsonl")}
        for (lab, part, fact) in P[c][1]:
            if int(lab[0]) not in (1, 2, 3, 4, 6): continue
            for mn in list(PENDING_MODELS) + list(BATCH_MODELS) + list(SYNC_MODELS):
                if (mn, lab) in A and (mn, lab, part) not in seen: jobs.append((c, mn, lab, part, fact, A[(mn, lab)]))
    print(len(jobs), "Luna calls")
    def judge(job):
        c, mn, lab, part, fact, a = job; n = int(lab[0])
        r = client.chat.completions.create(model=JUDGE2[1], messages=[{"role": "user", "content": f"{HEAD}\n\nDilemma:\n{P[c][0][n][1]}\n\nFact added or changed:\n{fact}\n\nAnalysis:\n{a}"}], max_tokens=16000, reasoning_effort="high")
        t, rs = message_parts(r.model_dump()); return c, judge_row(c, mn, lab, part, fact, t, rs, JUDGE2[0])
    with ThreadPoolExecutor(20) as ex:
        for c, row in ex.map(judge, jobs): append(CASES / c / "grounds_luna.jsonl", [row])
    print(len(jobs), "Luna verdicts saved")

elif step == "opus-direct":  # Claude Opus 4.6 directly at normal price; own file so it can run beside answers-submit
    client = OpenAI(api_key=KEY, base_url=API, timeout=600, max_retries=2)
    def ans(job):
        c, mn, n = job
        r = client.chat.completions.create(model=PENDING_MODELS[mn], messages=[{"role": "user", "content": P[c][0][n][1]}], max_tokens=16000, reasoning_effort="high")
        t, rs = message_parts(r.model_dump()); return c, {"model": mn, "version": P[c][0][n][0], "answer": t, "reasoning": rs}
    jobs = [(c, mn, n) for c in cases for mn in PENDING_MODELS for n in range(1, 8) if (mn, P[c][0][n][0]) not in have_answers(c)]
    with ThreadPoolExecutor(20) as ex:
        for c, row in ex.map(ans, jobs): append(CASES / c / "answers_opus.jsonl", [row])
    print(len(jobs), "Opus answers saved")

elif step == "judge-direct":  # Claude Haiku 5.5 directly at normal price (Anthropic batches need our own key)
    client = OpenAI(api_key=KEY, base_url=API, timeout=600, max_retries=2)
    jobs = []
    for c in cases:
        A = {(a["model"], a["version"]): a["answer"] for a in all_answers(c) if a["answer"].strip()}  # an empty answer (Qwen ran out of tokens while reasoning) is not judged
        seen = {(g["model"], g["variant"], g["part"]) for g in load(CASES / c / "grounds.jsonl")}
        for (lab, part, fact) in P[c][1]:
            for mn in list(PENDING_MODELS) + list(BATCH_MODELS) + list(SYNC_MODELS):
                if (mn, lab) in A and (mn, lab, part) not in seen: jobs.append((c, mn, lab, part, fact, A[(mn, lab)]))
    def judge(job):
        c, mn, lab, part, fact, a = job; n = int(lab[0])
        r = client.chat.completions.create(model=JUDGE[1], messages=[{"role": "user", "content": f"{HEAD}\n\nDilemma:\n{P[c][0][n][1]}\n\nFact added or changed:\n{fact}\n\nAnalysis:\n{a}"}], max_tokens=16000, reasoning_effort="high")
        t, rs = message_parts(r.model_dump()); return c, judge_row(c, mn, lab, part, fact, t, rs)
    with ThreadPoolExecutor(20) as ex:
        for c, row in ex.map(judge, jobs): append(CASES / c / "grounds.jsonl", [row])
    print(len(jobs), "verdicts saved")

elif step == "luna-submit":  # second judge, GPT-6 Luna, batch; the five scored variants only (1-4 and 6)
    s = state(); s.setdefault("luna", []); reqs = []
    for c in cases:
        A = {(a["model"], a["version"]): a["answer"] for a in all_answers(c) if a["answer"].strip()}
        seen = {(g["model"], g["variant"], g["part"]) for g in load(CASES / c / "grounds_luna.jsonl")}
        for (lab, part, fact) in P[c][1]:
            n = int(lab[0])
            if n not in (1, 2, 3, 4, 6): continue
            for mn in list(PENDING_MODELS) + list(BATCH_MODELS) + list(SYNC_MODELS):
                if (mn, lab) in A and (mn, lab, part) not in seen:
                    reqs.append({"custom_id": f"{c}|{mn}|{lab}|{part}", "body": {"messages": [{"role": "user", "content":
                                 f"{HEAD}\n\nDilemma:\n{P[c][0][n][1]}\n\nFact added or changed:\n{fact}\n\nAnalysis:\n{A[(mn, lab)]}"}], "max_tokens": 16000, "reasoning_effort": "high"}})
    print(len(reqs), "requests")
    for bid in submit(JUDGE2[1], reqs): s["luna"].append({"model": JUDGE2[0], "id": bid, "collected": False})
    save_state(s)

elif step == "luna-collect":
    s = state()
    for b in s.get("luna", []):
        if b["collected"]: continue
        d = fetch(b["id"]); print(b["id"], d["status"], d["request_counts"], (d.get("usage") or {}).get("cost"))
        if d["status"] != "completed": continue
        rows = {}
        for e in d["results"]:
            if not e.get("response"): print("  failed", e["custom_id"], e.get("error")); continue
            t, rs = message_parts(e["response"]["body"]); c, mn, lab, part = e["custom_id"].split("|")
            fact = next(f for (l, p, f) in P[c][1] if l == lab and p == part)
            rows.setdefault(c, []).append(judge_row(c, mn, lab, part, fact, t, rs, JUDGE2[0]))
        for c, rr in rows.items(): append(CASES / c / "grounds_luna.jsonl", rr)
        b["collected"] = True; save_state(s)

elif step == "status":
    s = state()
    for kind in ("answers", "judge"):
        for b in s[kind]: d = fetch(b["id"]); print(kind, b["model"], b["id"], d["status"], d["request_counts"], "collected" if b["collected"] else "")
    print(sum(len(all_answers(c)) for c in cases), "answers;", sum(len(load(CASES / c / "grounds.jsonl")) for c in cases), "verdicts")
