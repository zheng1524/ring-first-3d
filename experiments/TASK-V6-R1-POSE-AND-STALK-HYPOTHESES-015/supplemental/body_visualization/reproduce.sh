#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export MPLBACKEND=Agg
export PYTHONPATH=/home/liu/ring_first_3d_workspace/runtime/task013_packages:/home/liu/ring_first_3d_workspace/runtime/extra_packages
exec /home/liu/miniconda3/envs/vpo/bin/python "$(dirname "$0")/render_bodies.py"
