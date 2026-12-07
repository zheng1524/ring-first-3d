#!/usr/bin/env bash
set -euo pipefail
TASK_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export MPLCONFIGDIR="$TASK_DIR/local_results/mpl" TMPDIR="$TASK_DIR/local_results/tmp"
mkdir -p "$MPLCONFIGDIR" "$TMPDIR"
exec /home/liu/polyp_research/ring_anchor_3d/.venv/bin/python "$TASK_DIR/code/visualize.py"
