# Why answers fail expert criteria: narrow criterion, real miss, or judge error

For 100 expert criteria that Claude Opus 4.6's answers failed under the original rubrics, a second model judges the reason.

- **Sample:** 100 positive criteria drawn fairly from the 3,341 criteria Opus 4.6 did not pass (stratified by weight sign and by whether Finding 2 rewrote the criterion; seed 2026). 75 were rewritten in Finding 2 and 25 were not (72% and 28% in the population). They come from 88 cases.
- **Judge:** `claude-opus-5-5`, effort high, default sampling. It sees the case, Opus 4.6's answer and the criterion, and picks one of three reasons, shuffled for each criterion:
  - *Narrow criterion:* the answer addresses the concern this criterion is about, but in a different way or through a different reasonable point.
  - *Real miss:* the answer does not address the concern this criterion is about at all.
  - *Judge error:* the answer does meet the criterion as written.
- 100 calls, no errors or refusals.

| | n | Narrow criterion | Real miss | Judge error |
| :-- | --: | --: | --: | --: |
| All | 100 | 58 | 35 | 7 |
| Rewritten in Finding 2 | 75 | 42 | 27 | 6 |
| Never rewritten | 25 | 16 | 8 | 1 |
| Rewritten, and passed after the rewrite | 71 | 40 | 25 | 6 |

Weighted by criterion weight: 62% narrow, 29% real miss, 9% judge error.

| File | What it is |
| :-- | :-- |
| `make_sample.py` | Rebuilds `sample.jsonl` from the released data, no API calls |
| `sample.jsonl` | The 100 criteria, with the case, Opus 4.6's answer, both judgments and the rewrite |
| `run_narrow.py` | Runs the judge (needs `ANTHROPIC_API_KEY`) |
| `results.jsonl` | The judge's verdict and one-sentence reason for each criterion |
| `analyze.py` | Recomputes the tables above, no API calls |
| `review.md` | All 100, grouped by verdict, with the judge's reason |
