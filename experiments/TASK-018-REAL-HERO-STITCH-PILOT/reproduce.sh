#!/usr/bin/env bash
set -euo pipefail
TASK018_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$TASK018_DIR/env.sh"
TASK018_OUT=${1:?Usage: bash reproduce.sh /absolute/new/output/directory}
if [[ -e "$TASK018_OUT" ]]; then echo 'Output exists; frozen runs are never overwritten' >&2; exit 2; fi
export PYTHONPATH="$PYTHONPATH:$TASK018_DIR/code:$TASK018_DIR/../../src"
"$TASK018_PYTHON" -m unittest discover -s "$TASK018_DIR/tests" -v
"$TASK018_PYTHON" "$TASK018_DIR/qa/strict_sources018.py" --out "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/predict018.py" --run "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/evaluate018.py" --run "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/finalize018.py" --run "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/figures018.py" --run "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/verify018.py" --run "$TASK018_OUT"
"$TASK018_PYTHON" "$TASK018_DIR/code/package018.py" --run "$TASK018_OUT" --dest "$TASK018_OUT/TASK-018_RESULTS.zip"
