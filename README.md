# Are LLMs Bad at Moral Reasoning?

Code for the paper. The data is on Hugging Face: [`forreview43/ai-vs-human-rubric-companion-data`](https://huggingface.co/datasets/forreview43/ai-vs-human-rubric-companion-data).

## Start

```bash
pip install -r requirements.txt
./get_data.sh                         # downloads the data into data/
python3 check/check_paper_numbers.py  # recomputes the paper's numbers, no API calls
```

Scripts that call models need an OpenRouter key in `LAB_OPENROUTER_KEY`.

## Layout (follows the paper)

| Folder | What it does | Paper |
| :-- | :-- | :-- |
| `morebench/` | MoReBench's own code and its 500 public cases | Setup |
| `setup/` | Models write rubrics (1), write answers (2), and the judge scores the answers (3) | Setup |
| `finding1/capture/` | How much of each expert rubric a model's rubric captures | Finding 1 |
| `finding1/human_check/` | Three annotators and two strong judges check the capture judge | Finding 1, human check |
| `finding2/matched_pairs/` | Expert and model criteria that make the same point, scored on the same answers | Finding 2, matched pairs |
| `finding2/audit_and_rewrites/` | Splitting, the two-reviewer audit, the rewritten rubrics and the controls | Finding 2 |
| `finding3/weighing/` | Variants of each dilemma that change one fact; how each analysis treats it; two judges | Finding 3 |
| `finding3/conclusion_change/` | Dilemmas rewritten so that the conclusion should change; the option each analysis recommends | Finding 3, Section 6.1 |
| `human_checks/` | The labelling page and the scripts that built the human checks of Findings 2 and 3 | Findings 2 and 3 |
| `figures/` | Draws the paper's two charts from the numbers in its tables | Finding 2 |
| `check/` | Recomputes the paper's numbers and scans the code for leaks | All |
| `extras/` | Analyses no longer in the paper | None |

## Recompute without API calls

| Command | Paper |
| :-- | :-- |
| `python3 check/check_paper_numbers.py` | Finding 1 capture; Finding 2 matched pairs |
| `python3 finding1/human_check/score_foil.py data/paper_release/human_labels/finding1_matching` | Finding 1, annotators against the key |
| `python3 finding1/human_check/score_candidates.py` | Finding 1, our judge against the two strong judges |
| `python3 finding2/audit_and_rewrites/check.py` | Finding 2: splitting, audit, rewrites and controls (222 numbers) |
| `python3 finding3/weighing/check.py` | Finding 3 and Section 6.1, with all human checks (238 numbers) |

## Data folders

| Data folder | Paper |
| :-- | :-- |
| `data/paper_release/finding1/` | Finding 1, capture |
| `data/paper_release/finding2/matched_pairs/` | Finding 2, matched pairs |
| `data/paper_release/finding2/audit_and_rewrites/` | Finding 2, splitting, audit, rewrites and controls |
| `data/paper_release/finding3/weighing/` | Finding 3 |
| `data/paper_release/finding3/conclusion_change/` | Finding 3, Section 6.1 |
| `data/paper_release/human_labels/` | Every human check in the paper |

Each folder in `human_labels/` holds `items.json` (what the annotator saw), `key.json` (where each item came from) and
`labels.jsonl` (one line per item: `id` and `label`). Finding 1 has one label file per annotator.

Licence: MIT. MoReBench's code and data keep their own licences (see `morebench/`).
