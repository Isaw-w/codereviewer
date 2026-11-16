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
| `finding1/capture/` | How much of each human rubric a model's rubric captures | Finding 1 |
| `finding1/study1/` | Human check of the capture judge | Finding 1, Study 1 |
| `finding2/not_the_ceiling/` | Considerations only models raise, and only humans raise | Finding 2 |
| `finding3/matched_pairs/` | Human and model criteria that make the same point, scored on the same answers | Finding 3, matched pairs |
| `finding3/audit_and_rewrites/` | Splitting, the two-reviewer audit, fair rubrics, controls and a stronger judge | Finding 3, new results |
| `finding4/weighing/` | Variants of each dilemma that change one fact; whether the analysis weighs it; two judges | Finding 4 |
| `figures/` | Draws the paper's two charts from the numbers in its tables | Finding 3 |
| `check/` | Recomputes the paper's numbers and scans the code for leaks | All |
| `extras/generality_rewrite/` | The earlier generality rewrite, no longer in the paper | None |
| `extras/study2/` | The human check of the generality rewrite, no longer in the paper | None |
| `extras/agent_dilemmas/`, `extras/neurips_rebuttal/` | Other analyses not in the paper | None |
| `rubric_checks/`, `rubric_generation/` | Checks and experiments run after the paper | None |

## Recompute without API calls

| Command | Paper |
| :-- | :-- |
| `python3 check/check_paper_numbers.py` | Finding 1 capture; Finding 2 concept counts; Finding 3 matched pairs |
| `python3 finding3/audit_and_rewrites/check.py` | Finding 3 new results (222 numbers) |
| `python3 finding4/weighing/check.py` | Finding 4, with the human check (241 numbers) |
| `python3 finding1/study1/score_foil.py data/rebuttal/human_study/study1_capture` | Study 1, annotators against the key |
| `python3 finding1/study1/score_candidates.py` | Study 1, our judge against the two strong judges |

## Data folders

The data on Hugging Face keeps an earlier draft's folder names:

| Data folder | Paper |
| :-- | :-- |
| `data/paper_release/finding1/` | Finding 1, capture |
| `data/paper_release/finding2/` | Finding 2, not the ceiling |
| `data/paper_release/finding3/` | Finding 3, matched pairs (and the earlier generality rewrite) |
| `data/paper_release/finding3_audit_and_rewrites/` | Finding 3, new results |
| `data/paper_release/finding4_weighing/` | Finding 4 |
| `data/rebuttal/human_study/study1_capture/` | Study 1 |

Licence: MIT. MoReBench's code and data keep their own licences (see `morebench/`).
