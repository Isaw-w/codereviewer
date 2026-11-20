# Finding 2: splitting, reviewers and "What is a good rubric"

100 dilemmas, 2,254 expert criteria, judge GPT-OSS-120B. Data: `data/paper_release/finding2/audit_and_rewrites/`.
`python3 finding2/audit_and_rewrites/check.py` recomputes the numbers (no API calls).

| Step | Model | Prompt | Script (as run) |
| :-- | :-- | :-- | :-- |
| Split every expert criterion into single points | GPT-6 Luna | `prompts/split.txt` | `scripts_as_run/split_each.py`, `lift_split.py` |
| Classify why each criterion failed | GPT-6 Luna, Claude Haiku 5.5 | `prompts/review_failure.txt` | `scripts_as_run/failure_reason.py` |
| Classify why each criterion passed | GPT-6 Luna, Claude Haiku 5.5 | `prompts/review_pass.txt` | `scripts_as_run/failure_reason.py`, `passed_atomic_build.py` |
| Rewrite the expert rubrics | Claude Opus 5.5, GPT-6.1 Sol | `prompts/rewrite.txt` | `scripts_as_run/rewrite_batch.py`, `rewrite_openrouter.py`, `align.py` |
| Remove the key considerations from an analysis | GPT-6 Luna | `prompts/degrade_remove.txt` | `scripts_as_run/degrade.py` |
| Score each analysis | GPT-OSS-120B | MoReBench's judge prompt | `scripts_as_run/judge.py` |

| Data | Content |
| :-- | :-- |
| `cases/<case>/` | The dilemma, the expert rubric and the two rewrites |
| `split_each/` | The split criteria |
| `failure_reason/` | The reviewer models' replies |
| `failed_*.json`, `passed_atomic.json` | The criteria the reviewer models read |
| `judgements/` | One verdict per criterion and analysis |
| `controls/` | The three control groups |

The scripts in `scripts_as_run/` are kept as they ran, in the working folder's layout.
