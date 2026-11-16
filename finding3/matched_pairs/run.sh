#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
cd "$ROOT"
echo "Finding 2 note: the exact upstream pair-consolidation script is not vendored in this repository."
echo "This wrapper validates the shipped authoritative pair artifact instead."
python3 "$ROOT/check/check_paper_numbers.py" --section finding2 "$@"
