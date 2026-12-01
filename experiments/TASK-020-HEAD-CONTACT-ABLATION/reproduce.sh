#!/usr/bin/env bash
set -euo pipefail
TASK020_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
TASK020_ROOT=$(git -C "$TASK020_DIR" rev-parse --show-toplevel)
source "$TASK020_ROOT/experiments/TASK-019-FROZEN-HERO-SOLID-FIT/env.sh"
export PYTHONPATH="$TASK020_ROOT/src:$PYTHONPATH"
"$TASK019_PYTHON" -m unittest discover -s "$TASK020_DIR/tests" -v
if [[ ${1:-} == --verify ]]; then
  "$TASK019_PYTHON" "$TASK020_DIR/code/verify020.py"
  exit 0
fi
if [[ $# != 1 || -e "$1" || "$1" != /* ]]; then
  echo 'Usage: bash reproduce.sh --verify | /absolute/path/to/NEW-output-directory' >&2
  exit 2
fi
TASK020_RUN="$1/run"
"$TASK019_PYTHON" "$TASK020_DIR/code/pilot020.py" --run "$TASK020_RUN"
"$TASK019_PYTHON" "$TASK020_DIR/code/evaluate020.py" --run "$TASK020_RUN"
"$TASK019_PYTHON" "$TASK020_DIR/code/figures020.py" --run "$TASK020_RUN"
"$TASK019_PYTHON" "$TASK020_DIR/code/verify020.py" --run "$TASK020_RUN"
"$TASK019_PYTHON" "$TASK020_DIR/code/report020.py" --run "$TASK020_RUN"
printf 'Review: %s/INDEX.html\n' "$1"
