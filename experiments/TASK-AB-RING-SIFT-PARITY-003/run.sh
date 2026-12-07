#!/usr/bin/env bash
set -euo pipefail
TASK_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export MPLCONFIGDIR="$TASK_DIR/local_results/mpl" TMPDIR="$TASK_DIR/local_results/tmp"
export HF_HOME="$TASK_DIR/local_results/hf" TORCH_HOME="$TASK_DIR/local_results/torch" XDG_CACHE_HOME="$TASK_DIR/local_results/cache"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p "$MPLCONFIGDIR" "$TMPDIR"
PYTHON_BIN="${AB_HERO_PYTHON:-/home/liu/polyp_research/ring_anchor_3d/.venv/bin/python}"
stage="${1:-all}";if [ "$#" -gt 0 ];then shift;fi
case "$stage" in
 test) "$PYTHON_BIN" -m pytest -q -o cache_dir="$TASK_DIR/local_results/pytest_cache" "$TASK_DIR/tests" ;;
 freeze|hero_worker|render|report|display|registration|audit|export_small) "$PYTHON_BIN" "$TASK_DIR/code/$stage.py" "$@" ;;
 all)
  "$PYTHON_BIN" "$TASK_DIR/code/freeze.py"
  "$PYTHON_BIN" "$TASK_DIR/code/hero_worker.py" --resume
  "$PYTHON_BIN" "$TASK_DIR/code/render.py"
  "$PYTHON_BIN" "$TASK_DIR/code/report.py"
  "$PYTHON_BIN" "$TASK_DIR/code/display.py"
  "$PYTHON_BIN" "$TASK_DIR/code/registration.py" freeze
  "$PYTHON_BIN" "$TASK_DIR/code/registration.py" infer
  "$PYTHON_BIN" "$TASK_DIR/code/registration.py" draw
  "$PYTHON_BIN" "$TASK_DIR/code/report.py"
  "$PYTHON_BIN" "$TASK_DIR/code/audit.py"
  "$PYTHON_BIN" "$TASK_DIR/code/export_small.py"
  "$PYTHON_BIN" -m pytest -q -o cache_dir="$TASK_DIR/local_results/pytest_cache" "$TASK_DIR/tests" ;;
 *) echo 'Use freeze|hero_worker|render|report|display|registration|audit|test|all';exit 2 ;;
esac
