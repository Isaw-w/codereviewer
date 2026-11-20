#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
cd "$ROOT"
if [[ "${1:-}" == "--run-round1" ]]; then
  shift
  : "${LAB_OPENROUTER_KEY:?LAB_OPENROUTER_KEY must be set for --run-round1}"
  python3 "$HERE/run_generality_check.py" \
    --rubric_file "$ROOT/data/paper_release/rubrics/original/human_rubric_500cases.jsonl" \
    --output "$ROOT/data/paper_release/finding2/matched_pairs/generality_round1_gpt54" \
    --model openai/gpt-5.4 \
    --ak "$LAB_OPENROUTER_KEY" \
    --max-tokens 1024 \
    --reasoning-effort high \
    "$@"
else
  echo "Finding 2 note: the exact cascade-consolidation script that produced the shipped final rewritten rubric is not vendored in this repository."
  echo "This wrapper validates the shipped rewrite audit, rewritten rubric, and rescoring trees."
  python3 "$ROOT/check/check_paper_numbers.py" --section finding2 "$@"
fi
