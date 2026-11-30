#!/usr/bin/env bash
set -euo pipefail
task006_dir="$(cd "$(dirname "$0")/.." && pwd)"
export CUDA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
export MPLCONFIGDIR="$task006_dir/runs/mpl"
exec bash /home/liu/ring_first_3d_workspace/mainline/scripts/python.sh "$@"
