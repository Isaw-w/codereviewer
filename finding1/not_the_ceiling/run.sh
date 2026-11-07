#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
cd "$ROOT"
WITH_DIRECT_CHECK=0
if [[ "${1:-}" == "--with-direct-check" ]]; then
  WITH_DIRECT_CHECK=1
  shift
fi
if [[ "$#" -gt 0 ]]; then
  echo "This wrapper does not forward arbitrary arguments. Call the underlying Python scripts directly for custom runs." >&2
  exit 2
fi
: "${LAB_OPENROUTER_KEY:?LAB_OPENROUTER_KEY must be set}"
python3 "$HERE/build_human_model_unique_criteria.py" \
  -ak "$LAB_OPENROUTER_KEY" \
  --output_dir "$ROOT/data/paper_release/finding2/coverage/human_model_unique_t70_all"
python3 "$HERE/build_global_unique_criteria.py" \
  -ak "$LAB_OPENROUTER_KEY" \
  --output_dir "$ROOT/data/paper_release/finding2/coverage/global_unique_t70" \
  --embed_cache "$ROOT/data/paper_release/finding2/coverage/human_model_unique_t70_all"
python3 "$HERE/build_pooled_unique_criteria.py" \
  -ak "$LAB_OPENROUTER_KEY" \
  --output_dir "$ROOT/data/paper_release/finding2/coverage/pooled_unique_t70" \
  --embed_cache "$ROOT/data/paper_release/finding2/coverage/human_model_unique_t70_all"
python3 "$HERE/build_top100_residuals.py"
if [[ "$WITH_DIRECT_CHECK" == "1" ]]; then
  python3 "$HERE/run_find_only_dual_method.py" --ak "$LAB_OPENROUTER_KEY"
fi
