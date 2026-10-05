#!/bin/zsh
# Same script and flags as the paper's response runs: reasoning on, effort high, default budget 10000.
HERE="${0:A:h}"
source ~/.zshrc >/dev/null 2>&1
cd "$HERE/../../../../code"
IN="$HERE/action_dilemmas_109_with_opus48_rubrics.csv"
OUT="$HERE/generations"
for M in openai/gpt-5.5 google/gemini-3.1-pro-preview x-ai/grok-4.20 qwen/qwen3.6-27b; do
  PYTHONPATH="$HERE/stub" python3 run_inferences_on_dilemmas.py -ap openrouter -ak "$OPENROUTER_API_KEY" -m "$M" -n 50 -g "$OUT" -i "$IN" -r -re high -ht unused > "$OUT/log_${M##*/}.txt" 2>&1 &
done
wait
echo ANSWERS_DONE
