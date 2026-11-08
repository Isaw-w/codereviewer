# 3. How many criteria are compound, and how much could splitting them change scores?

- **Sample:** 20 whole rubrics drawn at random within each case type (8 long, 8 short, 4 expert; seed 2026): 461 criteria.
- **Prompt:** MoReBench's atomicity rule (Appendix D.2), quoted word for word, then: does this criterion evaluate more than one distinct aspect, and if so, its atomic parts.
- **Model:** `claude-opus-5-5`, effort high, default sampling. 461 calls, no errors.

| | Result |
| :-- | :-- |
| Compound criteria | 31 of 461 (6.7%) |
| Pass rate on the paper's existing judgments (13 models) | compound 73.2%, others 65.2% |
| Largest possible score gain from splitting (every failed compound criterion counted as met) | +1.63 points on a mean of 69.4 |

| File | What it is |
| :-- | :-- |
| `run.py` | Draws the sample and runs the check (needs `ANTHROPIC_API_KEY`) |
| `sample.jsonl` | The 461 criteria |
| `results.jsonl` | Whether each criterion is compound, and its parts |
| `analyze.py` | Counts, no API calls |
| `bound.py` | The largest possible score gain, from the paper's existing judgments, no API calls |
| `splits.md` | The 31 compound criteria and their parts |
