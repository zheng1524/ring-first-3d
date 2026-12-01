#!/usr/bin/env bash
set -euo pipefail
TASK019_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
TASK019_ROOT=$(git -C "$TASK019_DIR" rev-parse --show-toplevel)
source "$TASK019_DIR/env.sh"
cd "$TASK019_ROOT"
export PYTHONPATH="$TASK019_ROOT/src:$PYTHONPATH"
"$TASK019_PYTHON" -m unittest discover -s "$TASK019_DIR/tests" -p 'test_contracts019.py' -v
"$TASK019_PYTHON" -m unittest discover -s tests -p 'test_harness_contracts.py' -v
if [[ ${1:-} == --verify ]]; then
  "$TASK019_PYTHON" "$TASK019_DIR/code/verify019.py" --run "$TASK019_DIR/run"
  exit 0
fi
if [[ $# != 1 || -e "$1" ]]; then
  echo 'Usage: bash reproduce.sh --verify | /absolute/path/to/NEW-output-root' >&2
  exit 2
fi
TASK019_NEW=$(realpath -m -- "$1")
mkdir -p -- "$TASK019_NEW"
TASK019_RUN="$TASK019_NEW/run"
"$TASK019_PYTHON" "$TASK019_DIR/code/capture019.py" --out "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/run019.py" body --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/run019.py" connections --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/run019.py" freeze --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/evaluate019.py" --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/figures019.py" --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/audit019.py" --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/verify019.py" --run "$TASK019_RUN"
"$TASK019_PYTHON" "$TASK019_DIR/code/report019.py" --run "$TASK019_RUN" --dest "$TASK019_NEW"
printf 'Review: %s/INDEX.html\n' "$TASK019_NEW"
