#!/usr/bin/env bash
set -euo pipefail
task005_dir="$(cd "$(dirname "$0")/.." && pwd)"
if [[ -f "$task005_dir/PREDICTION_FREEZE.json" && "${1:-}" == *run005.py ]]; then
  printf '%s\n' 'Predictions are frozen. Reproduce in a separate replay directory as documented in TECHNICAL_REPORT.md.' >&2
  exit 2
fi
export CUDA_VISIBLE_DEVICES=""
export MPLCONFIGDIR="$task005_dir/runs/mpl"
exec bash /home/liu/ring_first_3d_workspace/mainline/scripts/python.sh "$@"
