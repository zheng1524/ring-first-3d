#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source experiments/TASK-022-FROZEN-HEAD-STALK-PILOT/env.sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
exec "$TASK022_PYTHON" experiments/TASK-023B-FAST-STAGED-UPDATE/code/worker.py
