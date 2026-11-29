#!/usr/bin/env bash
set -euo pipefail
export CUDA_VISIBLE_DEVICES=""
export MPLCONFIGDIR="$(cd "$(dirname "$0")/.." && pwd)/runs/mpl"
exec bash /home/liu/ring_first_3d_workspace/mainline/scripts/python.sh "$@"
