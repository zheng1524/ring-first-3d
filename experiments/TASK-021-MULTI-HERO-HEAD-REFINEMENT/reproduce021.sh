#!/usr/bin/env bash
set -euo pipefail
task021_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$task021_dir/env.sh"
task021_out="${1:?Usage: bash reproduce021.sh /absolute/new/output/run}"
test ! -e "$task021_out" || { echo 'Output exists: refusing to overwrite frozen results'; exit 2; }
"$TASK021_PYTHON" "$task021_dir/code/capture021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/register021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/heads021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/evaluate021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/audit021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/figures021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/report021.py" --run "$task021_out"
"$TASK021_PYTHON" "$task021_dir/code/verify021.py" --run "$task021_out"
