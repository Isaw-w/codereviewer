# 1. Do MoReBench's rubrics meet MoReBench's own requirements?

- **Sample:** 50 cases drawn at random within each case type, in the proportions of the 500 public cases (20 long, 20 short, 10 expert; seed 2026): 1,143 criteria.
- **Model:** Claude Opus 5.5, run as a Claude Code subagent. It was given only the MoReBench paper text (arXiv:2510.16380v2, not included here) and the 50 rubrics, and asked: "do these rubrics meet the requirements the paper sets for its rubrics?" The full prompt and every step are in `transcript.md`.

| Verdict per rubric | Rubrics |
| :-- | --: |
| Meets the requirements | 0 |
| Partly meets | 24 |
| Does not meet (more than a quarter of its criteria break a requirement, or built for one answer) | 26 |

350 of the 1,143 criteria (30.6%) break at least one requirement. The most frequent: not specific to the case (130), overlapping another criterion (116), tied to one line of argument (65), not clear or objective (53).

| File | What it is |
| :-- | :-- |
| `make_inputs.py` | Rebuilds `sample.json` and `inputs/` from the released data, no API calls |
| `sample.json` | The 50 case ids and how they were drawn |
| `inputs/` | The 50 cases with their dilemmas and full rubrics, as the agent read them |
| `transcript.md` | The agent's transcript: prompt, reasoning, every step, final report |
| `report.md` | The agent's report: the requirements used, a verdict for each case, counts |
