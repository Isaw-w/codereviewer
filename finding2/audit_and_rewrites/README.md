# Finding 2: splitting, audit, fair rubrics, controls and a stronger judge

The Finding 2 results after matching. 100 MoReBench cases (seed 42), 2,254 human criteria, 13 answer models, judge GPT-OSS-120B
(one pass) unless stated. Data: `data/paper_release/finding2/audit_and_rewrites/`.

## Recompute (no API calls)

```bash
python3 finding2/audit_and_rewrites/check.py   # every number of Finding 2 against the paper (222 numbers)
```

## Paper part → script → data

| Paper part | Script | Data |
| :-- | :-- | :-- |
| Splitting the rubrics (table "Splitting") | `check.py` (section "splitting"), `net_audit.py` (`score`) | `split_each/luna_v2_items.json`, `judgements/opus46.jsonl` |
| Failure reasons (8 types, both reviewers) | `audit.py` | `failure_reason/{luna,haiku}_fail.jsonl`, `failed_atomic.json` |
| Passes flagged in both directions | `passes.py` (`labels`, `agree`) | `failure_reason/{luna,haiku}_pass.jsonl`, `passed_atomic.json` |
| Corrected scores, strictest to loosest rule | `check.py` (section "audit") | as above |
| Claude Sonnet 4 and Gemma 3 4B | `audit_other_models.py` | `failure_reason/*_fail_<model>.jsonl`, `failed_<model>.json` |
| Fair rubrics: 13 models, gains, intervals | `percase.py` | `judgements/<model>.jsonl` (versions `original`, `rewrite`, `rewrite_sol`) |
| Parts of reasoning | `check.py` (section "parts of reasoning") | `judgements/<model>.jsonl` (field `dimension`) |
| Controls (off-topic, template, a weakened answer) | `check.py` (section "controls") | `judgements/control_*.jsonl`, `controls/` |
| Stronger judge (GPT-6 Luna with the dilemma) | `check.py` (section "stronger judge") | `judgements/<model>__luna_case.jsonl` |
| Model order, same family, length | `check.py` | `lengths.json` |

`analysis.py` holds the shared pieces: the 100 cases, the credit rule and the bootstrap (2,000 resamples, seed 0).
Results are written to `results/`.

## Who did what

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Split every criterion into single points | GPT-6 Luna | `prompts/split.txt` | `scripts_as_run/split_each.py`, `lift_split.py` |
| Review each failure | GPT-6 Luna, Claude Haiku 5.5 | `prompts/review_failure.txt` | `scripts_as_run/failure_reason.py` |
| Review each pass | GPT-6 Luna, Claude Haiku 5.5 | `prompts/review_pass.txt` | `scripts_as_run/failure_reason.py`, `passed_atomic_build.py` |
| Rewrite each rubric | Claude Opus 5.5, GPT-6.1 Sol | `prompts/rewrite.txt` | `scripts_as_run/rewrite_batch.py`, `rewrite_openrouter.py`, `align.py` |
| Weaken an analysis | GPT-6 Luna | `prompts/degrade_remove.txt` (`degrade_unjustified.txt`: a second weakening, no longer in the paper) | `scripts_as_run/degrade.py` |
| Judge every version | GPT-OSS-120B; GPT-6 Luna (`--with_case`) | MoReBench judge prompt | `scripts_as_run/judge.py` |

The scripts in `scripts_as_run/` are kept exactly as they ran, in the working folder's layout; they call models and
need an OpenRouter key (`LAB_OPENROUTER_KEY`) or an Anthropic key.

## Data files

| File | Content |
| :-- | :-- |
| `cases/<case>/` | `case.txt` (dilemma), `human.txt` (human rubric), `reply.txt` (Opus 5.5 rewrite), `reply_sol.txt` (Sol rewrite) |
| `aligned.json`, `aligned_sol.json` | Each human criterion paired with its rewrite |
| `judgements/` | One row per criterion and answer: verdict, judge's reasoning, weight, dimension |
| `split_each/` | The split (`luna_v2*.jsonl`) and one row per single-point criterion (`luna_v2_items.json`) |
| `failure_reason/` | Each reviewer's reply, with quotations and reasoning summary |
| `failed_*.json`, `passed_atomic.json` | The criteria the reviewers read |
| `controls/` | The off-topic, template and weakened answers |
| `lengths.json` | Mean words per answer, per model |
