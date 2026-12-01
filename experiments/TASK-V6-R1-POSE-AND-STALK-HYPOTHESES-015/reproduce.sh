#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 MPLBACKEND=Agg
export PYTHONPATH=/home/liu/ring_first_3d_workspace/runtime/task013_packages:/home/liu/ring_first_3d_workspace/runtime/p3d:/home/liu/ring_first_3d_workspace/runtime/p3d_packages:/home/liu/ring_first_3d_workspace/runtime/fcl_packages:/home/liu/ring_first_3d_workspace/runtime/extra_packages
cd "$(dirname "$0")"
exec /home/liu/miniconda3/envs/vpo/bin/python qa/strict_entry015.py "$@"
