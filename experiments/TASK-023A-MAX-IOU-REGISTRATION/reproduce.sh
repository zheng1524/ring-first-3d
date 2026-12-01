#!/usr/bin/env bash
set -euo pipefail
task023_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
task023_root="$(cd "$task023_dir/../.." && pwd)"
source "$task023_root/experiments/TASK-022-FROZEN-HEAD-STALK-PILOT/env.sh"
case "${1:-verify}" in
 verify)
  "$TASK022_PYTHON" -m unittest discover -s "$task023_dir/tests"
  "$TASK022_PYTHON" "$task023_dir/code/verify023.py";;
 figures) "$TASK022_PYTHON" "$task023_dir/code/figures023.py";;
 search) OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 "$TASK022_PYTHON" "$task023_dir/code/register023.py";;
 *) echo 'usage: reproduce.sh [verify|figures|search]';exit 2;;
esac
