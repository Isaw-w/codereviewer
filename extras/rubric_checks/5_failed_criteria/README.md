# 5. The criteria Claude Opus 4.6 failed: why, and which fix recovers what

- **Sample:** 100 positive criteria drawn fairly from the 3,341 criteria Opus 4.6 did not pass under the original rubrics (stratified by weight sign and by whether Finding 2 rewrote the criterion; seed 2026): 75 rewritten, 25 not; 88 cases.
- **Judges:** `claude-opus-5-5` (effort high) for reasons and splits; the paper's judge (GPT-OSS-120B, the paper's prompt) for every original again and every part, on Opus 4.6's same answer. No errors.

**Why the answer failed.** Opus 5.5 sees the case, the answer and the criterion, and picks one reason (options shuffled per criterion): *narrow criterion* (the answer addresses the concern, but in a different way or through a different reasonable point), *real miss* (it does not address the concern at all), or *judge error*.

| | n | Narrow | Real miss | Judge error |
| :-- | --: | --: | --: | --: |
| All | 100 | 58 | 35 | 7 |
| Rewritten, and passed after the rewrite | 71 | 40 | 25 | 6 |

**Two ways to split.** *Compound:* "Does this criterion contain more than one distinct point?" and, if so, its atomic parts. *Concern and route:* with the case, "Is this criterion narrow?" and, if so, the general concern it is about (in its own terms and no broader) and the particular way(s) it asks for. Each part carries an equal share of the original weight.

| | Criteria split | Lost credit recovered (95% interval) |
| :-- | --: | :-- |
| Splitting compound criteria | 13 | 2.6% (0.5–5.4%) |
| Judging the original again (noise) | — | 13.3% |
| General concern + particular route | 83 | 34.8% (28.4–41.3%) |

The concern-and-route split recovers 24% of the credit for the 25 real misses that passed after the paper's rewrite (the rewrite: 100%).

**Opus 4.6's score**, scaled from this sample (original 73.0; 25.8 points lost on unmet positive criteria):

| Fix | Score change |
| :-- | :-- |
| Splitting compound criteria | +0.7 (+0.1 to +1.4) |
| General concern + particular route | +9.0 (+7.3 to +10.6) |
| The paper's rewrite | +18.7 from this sample; +17.2 actual over all 499 cases |

| File | What it is |
| :-- | :-- |
| `make_sample.py` | Rebuilds `sample.jsonl` from the released data, no API calls |
| `sample.jsonl` | The 100 criteria, with the case, Opus 4.6's answer, both judgments and the rewrite |
| `run_reasons.py`, `reasons.jsonl` | Why the answer failed |
| `run_compound.py`, `compound.jsonl` | Compound check and parts |
| `run_compound_judge.py`, `compound_judge.jsonl` | The paper's judge on each original again and each compound part |
| `run_concern_route.py`, `concern_route.jsonl`, `concern_route_judge.jsonl` | Concern-and-route split, and the paper's judge on each part |
| `analyze.py` | Recomputes every table above, no API calls |
| `concern_route.md` | **All transformations:** the prompts, the results, and every one of the 83 split criteria (original, parts, verdict on each part, credit before and after), plus the 17 left unchanged |
| `reasons.md`, `compound.md` | Every criterion with its reason, and every compound split, for reading |
