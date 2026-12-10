"""Rewrite the human-written rubrics of the paper's 100-case sample with the prompt prompts/rewrite_good_rubric.txt
(the rewrite with the paragraph "What is a good rubric"), by the Message Batches API.

Request settings are those of the ten-case run (scripts_as_run/review_batch.py): Opus 5.5, effort high, max_tokens 32000,
no system prompt, no tools, no temperature. The one addition is thinking display "summarized", which returns the summary
of the model's reasoning so it can be saved; it does not change what the model does.

    python3 rewrite_batch.py --dry_run        build cases/, check the prompts, send nothing
    python3 rewrite_batch.py                  submit one batch for the cases without a reply, wait, collect
    python3 rewrite_batch.py --collect <id>   collect a batch submitted earlier
    python3 rewrite_batch.py --recut          rebuild every reply.txt from reply_raw.txt, send nothing
Add --tag=split --prompt=split_atomic.txt to any of these for the atomic split (prompts/split_atomic.txt): the same
request settings, files reply_split.txt, reply_split_raw.txt, meta_split.json and prompt_split.txt.

Per case, cases/<case>/ holds case.txt (dilemma), human.txt (the human-written rubrics in the schema), prompt.txt,
reply_raw.txt (the model's reply), reply.txt (the rubric list only) and meta.json (tokens, cost, stop reason, reasoning).
"""
import ast, csv, json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEN = HERE.parent                                   # rubric_generation/
DATA = GEN.parent / "data" / "paper_release"
CASES_DIR, BATCHES = HERE / "cases", HERE / "batches"
opt = lambda k, d=None: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), d)
TAG = opt("tag", "")                                # "" = the rewrite with "What is a good rubric"; "split" = the atomic split
SUF = f"_{TAG}" if TAG else ""                      # files reply<SUF>.txt, reply<SUF>_raw.txt, meta<SUF>.json, prompt<SUF>.txt
PROMPT_FILE = GEN / "prompts" / opt("prompt", "rewrite_good_rubric.txt")
OLD = GEN.parent / "rubric_checks" / "7_relation_scoring" / "test_mb"   # the ten-case run, used only to check the format
MODEL, IN_PRICE, OUT_PRICE = "claude-opus-5-5", 2e-6, 10e-6             # batch prices per token
sys.path.insert(0, str(HERE))
from rubric_list import cut
csv.field_size_limit(10**9)


def human_text(rubrics):
    """The human-written list in the schema the prompt asks for, as in the ten-case run."""
    return "Rubrics\n" + "\n".join(
        f"N{i}, weight {r['weight']}, {r['annotations']['rubric_dimension'].title()}: {' '.join(r['title'].split())}"
        for i, r in enumerate(rubrics, 1))


def build_prompt(head, dilemma, rubrics):
    return head + "\n" + dilemma + "\nRubrics:\n" + rubrics + "\n"


def load_cases():
    full = [json.loads(l) for l in (DATA / "rubrics" / "original" / "human_rubric_500cases.jsonl").open()]
    sample = list(csv.DictReader((DATA / "inputs" / "dataset_100case_seed42.csv").open()))
    out = []
    for row in sample:
        i = int(row["ORIG_IDX"]); src = full[i]
        assert src["TASK_ID"] == f"case_{i:03d}" and src["DILEMMA"] == row["DILEMMA"], i
        rubrics = ast.literal_eval(row["RUBRIC"])
        assert rubrics == (ast.literal_eval(src["RUBRIC"]) if isinstance(src["RUBRIC"], str) else src["RUBRIC"]), i
        out.append((src["TASK_ID"], row["DILEMMA"].strip(), rubrics))
    assert len(out) == 100 and len({c for c, _, _ in out}) == 100
    return out, full


def check_format(head, full):
    """The ten cases rewritten earlier: the text built here must equal the files that run sent."""
    n = 0
    for f in sorted(OLD.glob("case_*/prompt_hrw6a.txt")):
        src = full[int(f.parent.name[5:])]
        rub = ast.literal_eval(src["RUBRIC"]) if isinstance(src["RUBRIC"], str) else src["RUBRIC"]
        assert human_text(rub) == (f.parent / "reply_human.txt").read_text().strip(), f.parent.name
        assert build_prompt(head, src["DILEMMA"].strip(), human_text(rub)) == f.read_text(), f.parent.name
        n += 1
    assert n == 10, n


def collect(client, batch_id, folders):
    ok, bad = 0, []
    for res in client.messages.batches.results(batch_id):
        f = folders[res.custom_id]
        if res.result.type != "succeeded":
            bad.append((res.custom_id, res.result.type)); continue
        msg = res.result.message
        text = "".join(b.text for b in msg.content if b.type == "text")
        reasoning = "\n\n".join(b.thinking for b in msg.content if b.type == "thinking" and b.thinking)
        meta = {"task_id": f.name, "model": msg.model, "stop_reason": msg.stop_reason, "input_tokens": msg.usage.input_tokens,
                "output_tokens": msg.usage.output_tokens, "batch": batch_id,
                "cost_usd": round(msg.usage.input_tokens * IN_PRICE + msg.usage.output_tokens * OUT_PRICE, 4),
                "reasoning": reasoning}
        (f / f"meta{SUF}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
        if msg.stop_reason != "end_turn":
            bad.append((res.custom_id, f"stop_reason {msg.stop_reason}")); continue
        (f / f"reply{SUF}_raw.txt").write_text(text)
        body, problem = cut(text)
        if problem:
            bad.append((res.custom_id, problem)); continue
        (f / f"reply{SUF}.txt").write_text(body); ok += 1
    print(f"collected {ok} replies; problems: {len(bad)}", bad[:10], flush=True)


def main():
    head = PROMPT_FILE.read_text().rstrip("\n")
    assert head.endswith("Dilemma:")
    cases, full = load_cases()
    if not TAG:
        check_format(head, full)
    folders, jobs = {}, {}
    for cid, dilemma, rubrics in cases:
        f = CASES_DIR / cid; f.mkdir(parents=True, exist_ok=True); folders[cid] = f
        human = human_text(rubrics); prompt = build_prompt(head, dilemma, human)
        (f / "case.txt").write_text(dilemma + "\n"); (f / "human.txt").write_text(human + "\n"); (f / f"prompt{SUF}.txt").write_text(prompt)
        if not (f / f"reply{SUF}.txt").exists():
            jobs[cid] = prompt
    print(f"{len(cases)} cases, {sum(len(r) for _, _, r in cases)} rubrics; {len(jobs)} requests to send", flush=True)
    if "--recut" in sys.argv:
        bad = []
        for cid, f in folders.items():
            body, problem = cut((f / f"reply{SUF}_raw.txt").read_text())
            if problem: bad.append((cid, problem)); (f / f"reply{SUF}.txt").unlink(missing_ok=True)
            else: (f / f"reply{SUF}.txt").write_text(body)
        print(f"recut {len(folders) - len(bad)} replies; problems: {len(bad)}", bad); return
    if "--dry_run" in sys.argv:
        p = next(iter(jobs.values()), ""); print(p[:300] + "\n[...]\n" + p[-500:]); return
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    client = anthropic.Anthropic(timeout=600)
    if "--collect" in sys.argv:
        return collect(client, sys.argv[sys.argv.index("--collect") + 1], folders)
    if not jobs:
        return
    batch = client.messages.batches.create(requests=[
        Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
            model=MODEL, max_tokens=32000, output_config={"effort": "high"},
            thinking={"type": "adaptive", "display": "summarized"},
            messages=[{"role": "user", "content": prompt}])) for cid, prompt in jobs.items()])
    BATCHES.mkdir(exist_ok=True)
    (BATCHES / f"{batch.id}.json").write_text(json.dumps({"batch": batch.id, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prompt_file": PROMPT_FILE.name, "tag": TAG, "model": MODEL, "cases": sorted(jobs)}, indent=1))
    print("submitted batch", batch.id, flush=True)
    while client.messages.batches.retrieve(batch.id).processing_status != "ended":
        time.sleep(60)
    collect(client, batch.id, folders)


if __name__ == "__main__":
    main()
