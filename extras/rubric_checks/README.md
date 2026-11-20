# Rubric checks

Checks of MoReBench's expert rubrics, and of fixes to them, run after the paper. Each folder has its own README, scripts, data and results. The numbers in checks 2–5 can be recomputed without API calls (`python3 rubric_checks/<folder>/analyze.py`); check 1 is an agent's report, with its full transcript.

| Folder | Question | Result |
| :-- | :-- | :-- |
| `1_requirements_audit/` | Do the rubrics meet MoReBench's own requirements? (50 rubrics) | None fully meets them; 30.6% of criteria break at least one |
| `2_generality_recheck/` | Do criteria meet the generality rule? A second judge (100 criteria) | Opus 5.5 fails 54, GPT-5.4 failed 46, Finding 2 rewrote 45 |
| `3_compound_random_rubrics/` | How many criteria are compound? (20 rubrics, 461 criteria) | 6.7%; splitting could add at most +1.6 points |
| `4_compound_flipped/` | Does splitting explain the criteria that flipped after the rewrite? (100) | Splitting recovers 1.5% of the rewrite's credit |
| `5_failed_criteria/` | Why does Opus 4.6 fail criteria, and which fix recovers what? (100) | 58% narrow, 35% real miss, 7% judge error; splitting compound criteria +0.7 points, splitting concern from route +9.0, the paper's rewrite +17.2 |

Models: `claude-opus-5-5` (effort high, default sampling) for audits, classifications and splits; the paper's judge (GPT-OSS-120B, the paper's prompt) for every new judgment of an answer. Samples are drawn with seed 2026 before any model call.
