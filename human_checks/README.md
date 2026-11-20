# Human checks of Findings 2 and 3

`server.py` and `index.html` are the labelling page. The `build_*.py` scripts built the items, as run. The labels are in
`data/paper_release/human_labels/`.

| Labels | Built by | Paper |
| :-- | :-- | :-- |
| `finding2_failed_review`, `finding2_passed_review` | `build_p1_p2_audit.py` | Finding 2, 150 failed and 100 passed criteria |
| `finding2_rewrite_fidelity` | `build_p4_fidelity.py` | Finding 2, 50 criteria from each rewriter |
| `finding3_distractor_check` | `build_packages.py` | Finding 3, 20 dilemmas |
| `finding3_analysis_change` | `build_p5.py` | Finding 3, 18 dilemma and model pairs |
| `finding3_fact_treatment` | `build_p9.py` | Finding 3, 241 analyses |
| `finding3_conclusions` | `build_p8.py` | Section 6.1, 160 analyses |
