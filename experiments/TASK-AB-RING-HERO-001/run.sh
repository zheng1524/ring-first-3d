#!/usr/bin/env bash
set -euo pipefail
TASK_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$TASK_DIR/local_results/mpl"
export TMPDIR="$TASK_DIR/local_results/tmp"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
mkdir -p "$MPLCONFIGDIR" "$TMPDIR"
PYTHON_BIN="${AB_HERO_PYTHON:-/home/liu/polyp_research/ring_anchor_3d/.venv/bin/python}"
case "${1:-all}" in
  test) "$PYTHON_BIN" -m pytest -q -o cache_dir="$TASK_DIR/local_results/pytest_cache" "$TASK_DIR/tests" ;;
  replay|controls|pose_render|audit) "$PYTHON_BIN" "$TASK_DIR/code/run.py" "${1}" ;;
  report) "$PYTHON_BIN" "$TASK_DIR/code/report.py" ;;
  poses) "$PYTHON_BIN" "$TASK_DIR/code/sift_pose.py" ;;
  all)
    "$PYTHON_BIN" "$TASK_DIR/code/run.py" replay
    "$PYTHON_BIN" "$TASK_DIR/code/run.py" controls
    "$PYTHON_BIN" "$TASK_DIR/code/sift_pose.py"
    "$PYTHON_BIN" "$TASK_DIR/code/run.py" pose_render
    "$PYTHON_BIN" "$TASK_DIR/code/run.py" audit
    "$PYTHON_BIN" "$TASK_DIR/code/report.py" ;;
  *) echo 'Use test|replay|controls|poses|pose_render|audit|all'; exit 2 ;;
esac
