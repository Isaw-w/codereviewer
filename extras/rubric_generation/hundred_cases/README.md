# Rubric scoring

Download the data with `./get_data.sh`, then run:

```bash
cp -R data/paper_release/finding2/new_scoring/. extras/rubric_generation/hundred_cases/
python3 extras/rubric_generation/hundred_cases/good_rubric_scores.py
python3 extras/rubric_generation/hundred_cases/model_rubric_scores.py
```
