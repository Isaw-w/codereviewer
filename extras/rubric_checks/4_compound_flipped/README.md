# 4. Does splitting explain the criteria that flipped from fail to pass?

- **Sample:** 100 of the 2,181 rewritten criteria that Claude Opus 4.6's answer failed under the original wording and passed under the rewrite (seed 2026; 84 cases).
- **Split:** `claude-opus-5-5` applies MoReBench's atomicity rule word for word (same prompt as check 3).
- **Judge:** the paper's judge (GPT-OSS-120B, the paper's prompt) judges, on the same Opus 4.6 answer, every original again and every part. 100 + 110 calls, no errors.

| On the same answer | Criteria |
| :-- | --: |
| Not compound, original still fails | 86 |
| Not compound, original now passes (judge noise) | 9 |
| Compound, no part met | 3 |
| Compound, some parts met | 2 |
| Compound, all parts met | 0 |

Splitting recovers 1.5% of the credit the rewrite gave; judging the original again recovers 10.4%.

| File | What it is |
| :-- | :-- |
| `make_sample.py` | Rebuilds `sample.jsonl` from the released data, no API calls |
| `sample.jsonl` | The 100 criteria, with the case, Opus 4.6's answer, the original and the rewrite |
| `run.py` | Runs the split (`split`) and the judge (`judge`) |
| `split.jsonl` | Whether each criterion is compound, and its parts |
| `judge.jsonl` | The paper's judge on each original and each part |
| `analyze.py` | Recomputes the table, no API calls |
| `flipped.md` | All 100: original, parts, rewrite, and the judge's verdicts |
