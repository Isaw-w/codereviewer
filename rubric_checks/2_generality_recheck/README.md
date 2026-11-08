# 2. Do MoReBench's criteria meet its generality rule? A second judge

- **Sample:** 100 criteria drawn at random (seed 2026) from all 11,450 expert criteria (88 cases).
- **Prompt:** the paper's generality check prompt, unchanged, one criterion per call, as GPT-5.4 ran it in Finding 2.
- **Model:** `claude-opus-5-5`, effort high, default sampling. 100 calls, no errors or refusals.

| | Fails the rule |
| :-- | --: |
| Opus 5.5 | 54 of 100 |
| GPT-5.4, first pass in Finding 2 | 46 of 100 |
| Rewritten in Finding 2 | 45 of 100 |

Opus and GPT-5.4 agree on 72 of 100 (κ = 0.44). Opus also fails 36 of the 45 rewritten criteria.

| File | What it is |
| :-- | :-- |
| `run.py` | Draws the sample and runs the check (needs `ANTHROPIC_API_KEY`) |
| `sample.jsonl` | The 100 criteria, with GPT-5.4's first-pass verdict and whether Finding 2 rewrote them |
| `results.jsonl` | Opus's verdict, reason and suggested rewrite for each criterion |
| `analyze.py` | Recomputes the table, no API calls |
| `disagreements.md` | Criteria where Opus and GPT-5.4 disagree, and those both fail, with Opus's reason |
