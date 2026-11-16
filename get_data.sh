#!/usr/bin/env bash
set -euo pipefail
RELEASE_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DATA_DIR="$RELEASE_ROOT/data"

# Downloads the paper's data from Hugging Face into ./data/.
# Optional: HF_DATASET_REPO (dataset id) and HF_REVISION (default: the verified commit below).

DEFAULT_HF_REVISION="24973493fc0d03b4bbc84ece07941d6e033885ab"

HF_DATASET_REPO="${HF_DATASET_REPO:-forreview43/ai-vs-human-rubric-companion-data}"
HF_REVISION="${HF_REVISION:-$DEFAULT_HF_REVISION}"

if [[ -d "$DATA_DIR" ]] && [[ -n "$(ls -A "$DATA_DIR" 2>/dev/null)" ]]; then
  echo "data/ already populated at $DATA_DIR; remove it or pass --force to re-fetch" >&2
  if [[ "${1:-}" != "--force" ]]; then
    exit 0
  fi
  rm -rf "$DATA_DIR"
fi

if ! command -v huggingface-cli >/dev/null 2>&1; then
  echo "huggingface-cli not found. Install with: pip install -U huggingface_hub" >&2
  exit 1
fi

mkdir -p "$DATA_DIR"
huggingface-cli download \
  --repo-type dataset \
  --revision "$HF_REVISION" \
  --local-dir "$DATA_DIR" \
  --local-dir-use-symlinks False \
  "$HF_DATASET_REPO"

echo ""
echo "Fetched $HF_DATASET_REPO into $DATA_DIR"
echo "Run a fast sanity check:"
echo "  python3 check/check_paper_numbers.py"
