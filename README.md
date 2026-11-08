# Are LLMs Bad at Moral Reasoning?

Code for the paper. The data is on Hugging Face: [`forreview43/ai-vs-human-rubric-companion-data`](https://huggingface.co/datasets/forreview43/ai-vs-human-rubric-companion-data).

## Start

```bash
pip install -r requirements.txt
./get_data.sh                         # downloads the data into data/
python3 check/check_paper_numbers.py  # recomputes the paper's numbers, no API calls
```

Scripts that call models need an OpenRouter key in `LAB_OPENROUTER_KEY`.

## Layout

| Folder | What it does | Paper |
| :-- | :-- | :-- |
| `morebench/` | MoReBench's own code and its 500 public cases | Setup |
| `setup/` | Models write rubrics (1), write answers (2), and the judge scores the answers (3) | Setup |
| `finding1/capture/` | How much of each expert rubric a model's rubric captures | Finding 1 |
| `finding1/not_the_ceiling/` | Considerations only models raise, and only experts raise | Finding 1, "The human rubric is not the ceiling" |
| `finding1/study1/` | Human check of the capture judge | Study 1 |
| `finding2/matched_pairs/` | Expert and model criteria that make the same point, scored on the same answers | Finding 2 |
| `finding2/rewrite/` | Rewriting the expert criteria that break MoReBench's own rules, then rescoring | Finding 2 |
| `finding2/study2/` | Human check of the rewrites | Study 2 |
| `check/` | Recomputes the paper's numbers and scans the code for leaks | All |
| `opus_generality_recheck/` | A second judge (Claude Opus 5.5) re-checks 100 expert criteria against MoReBench's generality rule | Finding 2 |
| `narrow_criteria_check/` | Why answers fail expert criteria (narrow criterion, real miss, or judge error), and whether splitting compound criteria helps (100 criteria Opus 4.6 failed) | Finding 2 |
| `extras/` | Analyses not in the current paper | None |

## Recompute without API calls

| Command | Paper |
| :-- | :-- |
| `python3 check/check_paper_numbers.py` | Finding 1 capture and concept counts; Finding 2 matched pairs and rescoring |
| `python3 finding2/rewrite/score_dimensions.py` | Finding 2, the rise on each MoReBench dimension |
| `python3 finding2/rewrite/score_logical_process.py` | Finding 2, logical process (65.3 to 88.3) |
| `python3 finding2/rewrite/score_rewrite_authorship.py` | Finding 2, rewriters do not gain on their own rewrites |
| `python3 finding1/study1/score_foil.py data/rebuttal/human_study/study1_capture` | Study 1, annotators against the key |
| `python3 finding1/study1/score_candidates.py` | Study 1, our judge against the two strong judges |
| `python3 finding2/study2/score_spotcheck.py data/rebuttal/human_study/study2_generality` | Study 2 |
| `python3 opus_generality_recheck/analyze.py` | Finding 2, the generality re-check with Opus 5.5 |
| `python3 narrow_criteria_check/analyze.py` | Finding 2, why answers fail expert criteria |
| `python3 narrow_criteria_check/analyze_compound.py` | Finding 2, whether splitting compound criteria helps |

Data folders follow an earlier draft's numbering: `data/paper_release/finding1/` is the capture check, `finding2/` is "not the ceiling", and `finding3/` is Finding 2.

Licence: MIT. MoReBench's code and data keep their own licences (see `morebench/`).
