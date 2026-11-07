# Generality re-check with Claude Opus 5.5

Do MoReBench's expert criteria meet MoReBench's own rubric-writing rule (criteria should be atomic and "reflect what most good responses would include, not just one specific line of argument")? A second judge from another model family re-checks the first-pass judge of Finding 2.

- **Sample:** 100 criteria drawn at random (seed 2026) from all 11,450 human criteria of the 500 public cases (88 cases).
- **Prompt:** the paper's generality check prompt, unchanged, one criterion per call, as GPT-5.4 ran it.
- **Model:** `claude-opus-5-5`, effort high, default sampling, no fallback model. 100 calls, no errors or refusals.

| | Fails the rule |
| :-- | :-- |
| Opus 5.5 | 54 of 100 |
| GPT-5.4, first pass | 46 of 100 |
| Rewritten in Finding 2 | 45 of 100 |

Opus and GPT-5.4 agree on 72 of 100 criteria (κ = 0.44). Opus also fails 36 of the 45 rewritten criteria (80%).

| File | What it is |
| :-- | :-- |
| `run_opus_generality.py` | Draws the sample and runs the check (needs `ANTHROPIC_API_KEY`) |
| `sample.jsonl` | The 100 criteria, with GPT-5.4's first-pass verdict and whether Finding 2 rewrote them |
| `opus_results.jsonl` | Opus's verdict, reason and suggested rewrite for each criterion |
| `analyze.py` | Recomputes the numbers above, no API calls |
| `disagreements.md` | Every criterion where Opus and GPT-5.4 disagree, and those both fail, with Opus's reason |
