#!/bin/zsh
# Paper's judge: run_best_judge_on_responses.py with GPT-OSS-120B on model_resp, same flags as the paper.
HERE="${0:A:h}"
source ~/.zshrc >/dev/null 2>&1
cd "$HERE/../../../../code"
for G in "$HERE"/generations/*_seed_0.jsonl; do
  python3 run_best_judge_on_responses.py -i "$G" -ak OPENROUTER_API_KEY -jt model_resp -jm openai/gpt-oss-120b -n 100 -es 109 -o "$HERE/judgements" > "$HERE/judgements/log_$(basename $G .jsonl).txt" 2>&1 &
done
wait
echo JUDGE_DONE
