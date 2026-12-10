# Are LLMs Bad at Moral Reasoning?

Code for the paper. Data: [`forreview43/ai-vs-human-rubric-companion-data`](https://huggingface.co/datasets/forreview43/ai-vs-human-rubric-companion-data) on Hugging Face.

```bash
pip install -r requirements.txt
./get_data.sh                                    # data into data/
python3 check/check_paper_numbers.py             # Finding 1 and the matched pairs of Finding 2
python3 finding1/human_check/score_foil.py data/paper_release/human_labels/finding1_matching
python3 finding1/human_check/score_candidates.py
python3 finding2/audit_and_rewrites/check.py
python3 finding3/weighing/check.py               # Finding 3, Section 6.1 and the human checks
```

None of these calls a model. Scripts that do need an OpenRouter key in `LAB_OPENROUTER_KEY`.

| Code | Paper | Data in `data/paper_release/` |
| :-- | :-- | :-- |
| `morebench/` | MoReBench's code and its 500 public dilemmas | `inputs/`, `rubrics/` |
| `setup/` | Setup: models write rubrics and analyses; the judge scores them | `rubrics/` |
| `finding1/capture/` | Finding 1 | `finding1/` |
| `finding1/human_check/` | Finding 1, human check | `human_labels/finding1_matching/` |
| `finding2/matched_pairs/` | Finding 2, matched pairs | `finding2/matched_pairs/` |
| `finding2/audit_and_rewrites/` | Finding 2, splitting, reviewers, "What is a good rubric" | `finding2/audit_and_rewrites/`, `human_labels/finding2_*` |
| `finding3/weighing/` | Finding 3 | `finding3/weighing/`, `human_labels/finding3_*` |
| `finding3/conclusion_change/` | Section 6.1, "Changing the conclusion" | `finding3/conclusion_change/`, `human_labels/finding3_conclusions/` |
| `human_checks/` | The labelling page | |
| `figures/` | Figures 1 and 2 | |
| `check/` | The number check and a leak scan | |
| `extras/` | Not in the paper | |

Each folder in `human_labels/` holds `items.json` (what the annotator saw), `key.json` (where each item came from) and
`labels.jsonl` (`id` and `label`).

Licence: MIT. MoReBench keeps its own licence (`morebench/`).

New rubric scoring experiments: see `extras/rubric_generation/hundred_cases/README.md`.
