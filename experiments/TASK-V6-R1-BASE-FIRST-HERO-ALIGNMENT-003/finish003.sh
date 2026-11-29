#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
while [[ ! -f evidence/FULL_BATCH.json ]]; do sleep 10; done
bash run_python.sh - <<'PY'
import json
r=json.load(open('evidence/FULL_BATCH.json'));assert r['groups']==39 and not any(x['returncode']for x in r['rows'])
PY
bash run_python.sh code/batch003.py --workers 2 --review > runtime/review_batch.log 2>&1
bash run_python.sh code/deliver003.py > runtime/delivery.log 2>&1
