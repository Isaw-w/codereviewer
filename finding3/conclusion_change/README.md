# Finding 3, Section 6.1: changing the conclusion

Tests whether models change their conclusion if the most essential facts are changed. Data:
`data/paper_release/finding3/conclusion_change/`. `finding3/weighing/check.py` recomputes the numbers.

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Rewrite each dilemma | Claude Opus 5.5 | `prompts/rewrite_dilemma.txt` | `scripts_as_run/write_rewrites.py`, `write_rewrites_openrouter.py` |
| Answer the original and the rewrite; the dilemma is the only message | Claude Opus 4.6, GPT-5.4, Gemma 3 4B, Qwen 3.5 9B | none | `scripts_as_run/run_weak50.py`, `run_gpt50.py`, `run_more50.py` |
| Label the recommended option | GPT-6 Luna, Claude Haiku 5.5 | `prompts/label_option.txt` | `scripts_as_run/judge_luna_all.py`, `judge_luna_p8.py`, `judge50.py`, `judge_gpt50.py`, `judge_more50.py` |

| Data | Content |
| :-- | :-- |
| `cases/<case>/` | The dilemma, the rewrite and the two options |
| `answers.jsonl` | The analyses |
| `judge_luna.jsonl`, `judge_haiku.jsonl` | The labels: A, B or N (Neither) |

One Claude Haiku 5.5 label (case 110, Claude Opus 4.6, original) was set by hand after three empty replies.
