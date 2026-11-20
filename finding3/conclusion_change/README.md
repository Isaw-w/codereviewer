# Finding 3, Section 6.1: changing the conclusion

Each of the 100 dilemmas is rewritten so that a sound analysis would clearly reach a different conclusion. The four
answer models answer the original and the rewrite, and a judge labels the option each analysis recommends.
Data: `data/paper_release/finding3/conclusion_change/`. The numbers are recomputed by `finding3/weighing/check.py`.

## Who did what

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Rewrite the dilemma | Claude Opus 5.5 (23 cases through the Anthropic API, 77 through OpenRouter) | `prompts/rewrite_dilemma.txt` | `scripts_as_run/write_rewrites.py`, `write_rewrites_openrouter.py` |
| Answer the original and the rewrite, the dilemma as the only message | Claude Opus 4.6, GPT-5.4, Gemma 3 4B, Qwen 3.5 9B | none | `scripts_as_run/run_weak50.py`, `run_gpt50.py`, `run_more50.py` |
| Label the recommended option | GPT-6 Luna (reported), Claude Haiku 5.5 | `prompts/label_option.txt` | `scripts_as_run/judge_luna_all.py`, `judge_luna_p8.py`, `judge50.py`, `judge_gpt50.py`, `judge_more50.py` |

All calls: reasoning effort high (none for Gemma 3 4B), no temperature, reasoning summaries saved. `extract.py` reads
the dilemma and its options. One Claude Haiku 5.5 label (case 110, Claude Opus 4.6, original) was set by hand after
three empty replies; its `judge_reply` is empty.

## Data files

| File | Content |
| :-- | :-- |
| `cases/<case>/case.txt` | The original dilemma |
| `cases/<case>/rewrite_prompt.txt`, `rewrite.txt`, `rewrite_reasoning.txt` | The rewriter's prompt, reply and reasoning summary |
| `cases/<case>/options.json` | Options A and B, the option the rewriter chose for the original, and how the call was routed |
| `answers.jsonl` | One row per case, model and version (original or rewrite) |
| `judge_luna.jsonl`, `judge_haiku.jsonl` | One label per answer: A, B or N (Neither) |
| `human_labels/finding3_conclusions/` | Human check: 160 analyses, 40 per model, half on the originals |
