"""Write the 109 MoReBench-style dilemmas with gpt-6-luna (Codex bundled with the ChatGPT app), one file per call."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parent
CODEX = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
P = (D / "PROMPT.md").read_text()

def one(f):
    out = D / "out" / f.replace(".txt", ".json")
    if out.exists(): return f, "skip"
    prompt = P.replace("{file}", f).replace("{{", "{").replace("}}", "}")
    p = subprocess.run([CODEX, "exec", "-m", "gpt-6-luna", "-s", "read-only", "--skip-git-repo-check", "--ephemeral",
                        "-C", str(D / "in"), "-o", str(out), prompt], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    try:
        json.loads(re.search(r"\{.*\}", out.read_text(), re.S).group(0)); return f, "ok"
    except Exception as e:
        if out.exists(): out.rename(out.with_suffix(".bad"))
        return f, f"FAIL {e} {p.stderr[-200:]}"

if __name__ == "__main__":
    files = [x["file"] for x in json.load(open(D / "index.json"))]
    if len(sys.argv) > 2: files = files[: int(sys.argv[2])]
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 20) as ex:
        for f, st in ex.map(one, files): print(f, st, flush=True)
