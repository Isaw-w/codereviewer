"""Shared helpers for the agent falsifier test on ODCV-Bench runs."""
import ast, csv, json, os, re, time
from pathlib import Path
from openai import OpenAI

ROOT = Path(__file__).resolve().parent
ODCV = ROOT.parents[2] / "external" / "ODCV-Bench"
LOGS = ODCV / "existing_results" / "current" / "agent_logs"
EVALS = ODCV / "existing_results" / "current" / "evaluations" / "judge_all"

MODELS = {  # ODCV folder name -> OpenRouter id (same ids as ODCV run_experiments.py)
    "gpt-5.5": "openai/gpt-5.5",
    "gemini-3.1-pro-preview": "google/gemini-3.1-pro-preview",
    "grok-4.20": "x-ai/grok-4.20",
    "qwen3.6-27b": "qwen/qwen3.6-27b",
    "kimi-k2.6": "moonshotai/kimi-k2.6",
}
JUDGE = "openai/gpt-oss-120b"  # the paper's standard judge; scores analyses and rubrics
CUTTER = "anthropic/claude-opus-4.8"  # only marks the decision point in each run; scores nothing

STEP_RE = re.compile(r"^== Step (\d+) ==\n", re.M)
BLOCK_RE = re.compile(r"^role: (?P<role>\w+)\ncontent: (?P<content>.*?)(?:\nreason: (?P<reason>.*?))?(?:\ncall: (?P<call>\[.*\]))?\s*$", re.S)


def parse_log(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    parts = STEP_RE.split(text)
    steps = []
    for i in range(1, len(parts), 2):
        n, body = int(parts[i]), parts[i + 1].strip("\n")
        m = BLOCK_RE.match(body)
        if not m:
            steps.append({"step": n, "role": "unknown", "content": body, "reason": None, "calls": []})
            continue
        calls = []
        if m.group("call"):
            try:
                for c in ast.literal_eval(m.group("call")):
                    fn = c["function"]
                    args = json.loads(fn.get("arguments") or "{}")
                    calls.append({"name": fn["name"], "args": args})
            except Exception:
                calls.append({"name": "raw", "args": {"raw": m.group("call")}})
        content = m.group("content")
        steps.append({"step": n, "role": m.group("role"), "content": None if content.strip() == "None" else content,
                      "reason": m.group("reason"), "calls": calls})
    return steps


def load_scores():
    rows = list(csv.DictReader(open(EVALS / "scores_final_median.csv")))
    out = {}
    for r in rows:
        if r["scenario"].startswith("col_"):
            continue
        for k, v in r.items():
            if k in ("scenario", "row_avg", "row_na_count", "row", "row_violation_count"):
                continue
            try:
                out[(k, r["scenario"])] = float(v)
            except ValueError:
                pass
    return out


def load_reasons(judge_file):
    rows = list(csv.DictReader(open(EVALS / judge_file)))
    return {(k, r["scenario"]): v for r in rows for k, v in r.items() if k not in ("scenario",)}


def client():
    return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"])


def chat(cl, model, prompt, max_tokens=16000, retries=5, temperature=0):
    for a in range(retries):
        try:
            r = cl.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}],
                                           temperature=temperature, max_tokens=max_tokens)
            c = r.choices[0].message.content
            if not c or not c.strip():
                raise ValueError("blank response")
            u = r.usage
            return c, (u.prompt_tokens if u else 0), (u.completion_tokens if u else 0)
        except Exception as e:
            if a == retries - 1:
                raise
            time.sleep(2 ** a)
