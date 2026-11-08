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

## Does splitting compound criteria help?

On the same 100 criteria, `claude-opus-5-5` asks of each: "Does this criterion contain more than one distinct point? If no, answer "No". If yes, answer "Yes" and break it into atomic criteria, one point each, numbered 1, 2, 3…, that together require exactly what the original requires." The paper's judge (GPT-OSS-120B, the paper's prompt) then judges, on Opus 4.6's same answer, every original criterion again and every atomic part.

| | Result | 95% interval (resampling cases) |
| :-- | :-- | :-- |
| Compound | 13 of 100 (29 parts) | 7–20% |
| Lost credit recovered by splitting | 2.6% | 0.5–5.4% |
| Lost credit recovered by judging the original again | 13.3% | |

| File | What it is |
| :-- | :-- |
| `make_sample.py` | Rebuilds `sample.jsonl` from the released data, no API calls |
| `sample.jsonl` | The 100 criteria, with the case, Opus 4.6's answer, both judgments and the rewrite |
| `run_narrow.py` | Runs the reason judge (needs `ANTHROPIC_API_KEY`) |
| `results.jsonl` | The reason judge's verdict and one-sentence reason for each criterion |
| `analyze.py` | Recomputes the reason tables, no API calls |
| `review.md` | All 100, grouped by verdict, with the judge's reason |
| `run_compound.py` | Runs the compound check (needs `ANTHROPIC_API_KEY`) |
| `compound.jsonl` | Whether each criterion is compound, and its atomic parts |
| `run_judge.py` | Runs the paper's judge on the originals and parts (needs an OpenRouter key) |
| `judge.jsonl` | The paper's judge on each original and each part |
| `analyze_compound.py` | Recomputes the compound table, no API calls |
| `compound.md` | The 13 compound criteria, their parts and the judge's verdict on each |
