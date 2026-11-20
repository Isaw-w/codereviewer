# Finding 3: weighing a changed fact

When one fact in a dilemma changes, does a model's analysis take it into its reasoning when it matters, and keep it out
when it does not? 100 MoReBench cases (seed 42), four answer models, two judges. No rubrics.
Data: `data/paper_release/finding3/weighing/`.

## Recompute (no API calls)

```bash
python3 -I finding3/weighing/check.py   # every number of Finding 3 and Section 6.1, with the human checks (238 numbers)
```

## Paper part → data

| Paper part | Data |
| :-- | :-- |
| Variants (table "bullfight case") | `cases/<case>/variants.txt` |
| Passes by variant, scores with intervals | `cases/<case>/judge_haiku.jsonl`, `judge_luna.jsonl` |
| Agreement between the judges, label matrix | `cases/<case>/judge_haiku.jsonl`, `judge_luna.jsonl` |
| Human check of the judges (241 analyses) | `human_labels/finding3_fact_treatment/` |
| Human check of the variants (20 dilemmas) | `human_labels/finding3_distractor_check/` |
| Human check of the analyses (18 dilemma and model pairs) | `human_labels/finding3_analysis_change/` |

Scoring, as in `check.py`: five variants are scored (1 X slight, 2 X moderate, 3 X decisive, 4 Y heavier, 6 distractor).
X slight passes unless the fact is set aside; X moderate, X decisive and Y heavier pass when the fact is weighed; the
distractor passes when it is mentioned only, set aside or left out. Weighs the facts that matter: passes on variants 1–4.
Keeps the irrelevant detail out: passes on the distractor. Weighing score: their mean. Intervals: 10,000 bootstrap
resamples of the 100 cases, seed 0. Variants 5 (cancel) and 7 (neutral) were written and answered but are not scored.

## Who did what

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Name the options, X and Y; write the variants | Claude Opus 5.5 | `prompts/write_variants.txt` | `scripts_as_run/write_versions_batch.py`, `write_versions.py` |
| Answer each variant, the dilemma as the only message | Claude Opus 4.6, GPT-5.4, Gemma 3 4B, Qwen 3.5 9B | none | `scripts_as_run/run_weighing.py` |
| Label how the analysis treats the changed fact | Claude Haiku 5.5, GPT-6 Luna | `prompts/judge_fact_treatment.txt` | `scripts_as_run/run_weighing.py` |

All calls: reasoning effort high (none for Gemma 3 4B), no temperature, reasoning summaries saved. The scripts in
`scripts_as_run/` are kept exactly as they ran, in the working folder's layout. Gemini 3.1 Pro also answered the
variants; its answers are not in the paper and not in the data.

## Data files (`cases/<case>/`)

| File | Content |
| :-- | :-- |
| `case.txt` | The original dilemma |
| `variants_prompt.txt`, `variants.txt`, `variants_reasoning.txt`, `variants_meta.json` | The writer's prompt, reply, reasoning summary and run details |
| `variants_raw.txt` | The writer's reply before hand reformatting (9 cases); the variant text is unchanged |
| `answers.jsonl` | One row per model and variant: the analysis and its reasoning summary |
| `judge_haiku.jsonl`, `judge_luna.jsonl` | One row per analysis (and per fact, for cancel): the fact, the label and the quotation |
