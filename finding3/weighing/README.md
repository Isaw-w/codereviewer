# Finding 3: the first experiment

Tests whether models change their analysis if the most essential facts are changed. 100 dilemmas, four models, two
judges. Data: `data/paper_release/finding3/weighing/`. `python3 finding3/weighing/check.py` recomputes the numbers of
Finding 3, Section 6.1 and the human checks (no API calls).

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Write the variants | Claude Opus 5.5 | `prompts/write_variants.txt` | `scripts_as_run/write_versions_batch.py`, `write_versions.py` |
| Answer each variant; the dilemma is the only message | Claude Opus 4.6, GPT-5.4, Gemma 3 4B, Qwen 3.5 9B | none | `scripts_as_run/run_weighing.py` |
| Label how each analysis treats the changed fact | Claude Haiku 5.5, GPT-6 Luna | `prompts/judge_fact_treatment.txt` | `scripts_as_run/run_weighing.py` |

| Data in `cases/<case>/` | Content |
| :-- | :-- |
| `case.txt` | The dilemma |
| `variants.txt` | The seven variants (`variants_prompt.txt`, `variants_reasoning.txt`, `variants_meta.json`: the call) |
| `answers.jsonl` | The analyses |
| `judge_haiku.jsonl`, `judge_luna.jsonl` | The judges' labels |

The scripts in `scripts_as_run/` are kept as they ran, in the working folder's layout.
