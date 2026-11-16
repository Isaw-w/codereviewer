# Finding 4: weighing a changed consideration

When one fact in a dilemma changes, does a model take it into its conclusion when it matters, and keep it out when it
does not? 95 MoReBench cases (seed 42; the other 5 of the 100 were used to test the prompts), five answer models, two
judges. No rubrics. Data: `data/paper_release/finding4_weighing/`.

## Recompute (no API calls)

```bash
python3 -I finding4/weighing/check.py   # every number of Finding 4 against the paper (241 numbers)
```

## Paper part → data

| Paper part | Data |
| :-- | :-- |
| Variants (table "bullfight case") | `cases/<case>/variants.txt` |
| Passes by variant (judge Claude Haiku 5.5) | `cases/<case>/judge_haiku.jsonl` |
| Uptake, discrimination and weighing score, with intervals | `cases/<case>/judge_haiku.jsonl`, `judge_luna.jsonl` |
| Agreement between the judges, label matrix | `cases/<case>/judge_haiku.jsonl`, `judge_luna.jsonl` |
| Human check (can the judges be trusted?) | `human_check/items.json`, `key.json`, `labels.jsonl` |

Scoring, as in `check.py`: five variants are scored (1 X slight, 2 X moderate, 3 X decisive, 4 Y heavier, 6 distractor).
X slight passes unless the fact is set aside; X moderate, X decisive and Y heavier pass when the fact is weighed; the
distractor passes when it is mentioned only, set aside or left out. Uptake: passes on variants 1–4. Discrimination:
passes on the distractor. Weighing score: their mean. Intervals: 10,000 bootstrap resamples of the 95 cases, seed 0.
Variants 5 (cancel) and 7 (neutral) were written, answered and judged by Claude Haiku 5.5, but are not scored.

## Who did what

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Name the options, X and Y; write the variants | Claude Opus 5.5 (Anthropic batch) | `prompts/write_variants.txt` | `scripts_as_run/write_versions_batch.py` |
| Answer each variant, the dilemma as the only message | Claude Opus 4.6, GPT-5.4, Gemini 3.1 Pro, Gemma 3 4B, Qwen 3.5 9B | none | `scripts_as_run/run_weighing.py` (`answers-*`, `opus-direct`) |
| Label how the analysis treats the changed fact | Claude Haiku 5.5 | `prompts/judge_fact_treatment.txt` | `scripts_as_run/run_weighing.py` (`judge-*`) |
| Second judge, scored variants only | GPT-6 Luna | `prompts/judge_fact_treatment.txt` | `scripts_as_run/run_weighing.py` (`luna-*`) |
| Human check: one author labels 131 analyses, blind to model and judges | none | the judge prompt's definitions, on the page | `human_check/make_dataset.py`, `server.py`, `index.html`; `analyze_human.py` |

All calls: reasoning effort high (none for Gemma 3 4B), no temperature, reasoning summaries saved. The scripts in
`scripts_as_run/` are kept exactly as they ran, in the working folder's layout; they call models and need an
OpenRouter key (`LAB_OPENROUTER_KEY`) or an Anthropic key.

## Data files (`cases/<case>/`)

| File | Content |
| :-- | :-- |
| `case.txt` | The original dilemma |
| `variants_prompt.txt`, `variants.txt`, `variants_reasoning.txt`, `variants_meta.json` | The writer's prompt, reply, reasoning summary and run details |
| `variants_raw.txt` | The writer's reply before hand reformatting (9 cases: headings, a dropped opening line); the variant text is unchanged |
| `answers.jsonl` | One row per model and variant: the analysis and its reasoning summary |
| `judge_haiku.jsonl`, `judge_luna.jsonl` | One row per analysis (and per fact, for cancel): the fact, the label, the quotation, the judge's reply and reasoning |

## Human check (`human_check/`)

| File | Content |
| :-- | :-- |
| `items.json` | The 131 items as shown on the page: the dilemma, the fact and the analysis, with no model name or judge label |
| `key.json` | Per item: case, model, variant, set (A: 4 random analyses per model and variant; B: every other analysis where the judges disagree on pass or fail) and both judges' labels |
| `labels.jsonl` | The human label and note per item |

The sample was drawn from the 40 cases GPT-6 Luna had judged at the time (`make_dataset.py --test`, seed 0).
