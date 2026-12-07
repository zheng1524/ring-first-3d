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
 inventory) "$PYTHON_BIN" "$TASK_DIR/code/inventory.py" ;;
 regression) "$PYTHON_BIN" "$TASK_DIR/code/solve_batch.py" --regression ;;
 solve) "$PYTHON_BIN" "$TASK_DIR/code/solve_batch.py" --workers 2 ;;
 render) "$PYTHON_BIN" "$TASK_DIR/code/render_batch.py" ;;
 report) "$PYTHON_BIN" "$TASK_DIR/code/report.py" ;;
 display) "$PYTHON_BIN" "$TASK_DIR/code/display.py" ;;
 registration) "$PYTHON_BIN" "$TASK_DIR/code/registration.py" ;;
 audit) "$PYTHON_BIN" "$TASK_DIR/code/audit.py" ;;
 export) "$PYTHON_BIN" "$TASK_DIR/code/export_small.py" ;;
 verify)
  "$PYTHON_BIN" -m pytest -q -o cache_dir="$TASK_DIR/local_results/pytest_cache" "$TASK_DIR/tests"
  "$PYTHON_BIN" "$TASK_DIR/code/audit_reference46.py"
  "$PYTHON_BIN" "$TASK_DIR/code/audit.py" ;;
 all)
  "$PYTHON_BIN" "$TASK_DIR/code/inventory.py"
  "$PYTHON_BIN" "$TASK_DIR/code/solve_batch.py" --regression
  "$PYTHON_BIN" "$TASK_DIR/code/solve_batch.py" --workers 2
  "$PYTHON_BIN" "$TASK_DIR/code/audit_reference46.py"
  "$PYTHON_BIN" "$TASK_DIR/code/render_batch.py"
  "$PYTHON_BIN" "$TASK_DIR/code/report.py"
  "$PYTHON_BIN" "$TASK_DIR/code/display.py"
  "$PYTHON_BIN" "$TASK_DIR/code/registration.py"
  "$PYTHON_BIN" "$TASK_DIR/code/report.py"
  "$PYTHON_BIN" "$TASK_DIR/code/audit.py"
  "$PYTHON_BIN" "$TASK_DIR/code/export_small.py"
  "$PYTHON_BIN" -m pytest -q -o cache_dir="$TASK_DIR/local_results/pytest_cache" "$TASK_DIR/tests" ;;
 *) echo 'Use inventory|regression|solve|render|report|display|registration|audit|export|verify|test|all';exit 2 ;;
esac
