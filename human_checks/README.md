# Human checks of Findings 2 and 3

`server.py` and `index.html` are the labelling page: one item at a time, the question, the guide and the choices. The
`build_*.py` scripts built the items as run, in the working folder's layout. The labels are in
`data/paper_release/human_labels/`, one folder per check:

| Folder | Built by | Items | Paper |
| :-- | :-- | :-- | :-- |
| `finding2_failed_review` | `build_p1_p2_audit.py` | 150 failed criteria | Finding 2, audit |
| `finding2_passed_review` | `build_p1_p2_audit.py` | 100 passed criteria | Finding 2, audit |
| `finding2_rewrite_fidelity` | `build_p4_fidelity.py` | 100 rewritten criteria | Finding 2, rewrites |
| `finding3_distractor_check` | `build_packages.py` | 20 dilemmas (X decisive and distractor) | Finding 3, variants |
| `finding3_analysis_change` | `build_p5.py` | 18 dilemma and model pairs | Finding 3, analyses |
| `finding3_fact_treatment` | `build_p9.py` | 241 analyses | Finding 3, judges |
| `finding3_conclusions` | `build_p8.py` | 160 analyses | Section 6.1 |

Items for Gemini 3.1 Pro, which is not in Finding 3 of the paper, are left out of the data.
