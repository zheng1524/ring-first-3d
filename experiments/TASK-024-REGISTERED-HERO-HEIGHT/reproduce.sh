#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source experiments/TASK-022-FROZEN-HEAD-STALK-PILOT/env.sh
TASK024=experiments/TASK-024-REGISTERED-HERO-HEIGHT
"$TASK022_PYTHON" "$TASK024/code/test_height.py"
"$TASK022_PYTHON" "$TASK024/code/run.py" predict
"$TASK022_PYTHON" "$TASK024/code/select_height.py"
"$TASK022_PYTHON" "$TASK024/code/run.py" evaluate
"$TASK022_PYTHON" "$TASK024/code/deliver.py"
"$TASK022_PYTHON" "$TASK024/code/verify.py"
