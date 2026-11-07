# MoReBench

The benchmark the paper evaluates on: Chiu et al., *MoReBench: Evaluating Procedural and Pluralistic Moral Reasoning in Language Models, More than Outcomes*, ICLR 2026 ([arXiv:2510.16380](https://arxiv.org/abs/2510.16380)).

| Here | What | Source | Licence |
| :-- | :-- | :-- | :-- |
| `data/morebench_public.jsonl` | The 500 public cases, each with its expert rubric | [`morebench/morebench`](https://huggingface.co/datasets/morebench/morebench), `morebench_public.csv` | CC BY 4.0 |
| `*.py`, `prompts/` | MoReBench's code for answers, judging and scoring | [`morebench/morebench`](https://github.com/morebench/morebench), commit `71eaf71` | MIT (`LICENSE`) |

The data file is identical, field by field, to the official CSV. The scripts read the same file from `../data/paper_release/inputs/morebench_test.jsonl`.

## What we changed in the code

| File | Change |
| :-- | :-- |
| `calculate_morebench.py`, `prompts/` | None |
| `run_inferences_on_dilemmas.py` | Reasoning effort defaults to high (the paper's setting); reads the cases from a local file when given one; stops on an empty answer |
| `run_best_judge_on_responses.py` | Resumable runs with timeouts; the API key can come from the environment; adds the rubric-as-response prompt used in Finding 1 and a criterion-weight filter |
| `utils.py` | Passes the reasoning effort to the judge; retries without `top_p` when a provider rejects setting it together with `temperature`; when resuming, redoes rows whose answer or verdict is empty |
