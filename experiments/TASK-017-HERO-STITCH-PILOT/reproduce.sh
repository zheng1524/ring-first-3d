#!/usr/bin/env bash
set -euo pipefail
TASK017_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TASK017_PYTHON=${TASK017_PYTHON:-/home/liu/miniconda3/envs/息肉检测/bin/python}
TASK017_OUT=${1:?Usage: bash reproduce.sh /absolute/new/output/directory}
if [[ -e "$TASK017_OUT" ]]; then echo 'Output exists: preserving previous results' >&2; exit 2; fi
export PYTHONPATH="$TASK017_DIR/../../src:$TASK017_DIR/code${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=2
"$TASK017_PYTHON" -m unittest discover -s "$TASK017_DIR/tests" -v
"$TASK017_PYTHON" "$TASK017_DIR/code/prepare017.py" --out "$TASK017_OUT"
"$TASK017_PYTHON" "$TASK017_DIR/code/predict017.py" --run "$TASK017_OUT"
"$TASK017_PYTHON" "$TASK017_DIR/code/evaluate017.py" --run "$TASK017_OUT"
"$TASK017_PYTHON" "$TASK017_DIR/code/figure017.py" --run "$TASK017_OUT"
"$TASK017_PYTHON" "$TASK017_DIR/code/verify017.py" --run "$TASK017_OUT"
