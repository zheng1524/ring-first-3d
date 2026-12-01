#!/usr/bin/env bash
set -euo pipefail
TASK022_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$TASK022_ROOT/env.sh"
case "${1:-verify}" in
 verify) "$TASK022_PYTHON" "$TASK022_ROOT/code/verify022.py" ;;
 parts) "$TASK022_PYTHON" "$TASK022_ROOT/code/parts_descriptors022.py"; "$TASK022_PYTHON" "$TASK022_ROOT/code/parts022.py" ;;
 connected)
  : "${2:?Supply a new run directory inside this task directory}"
  TASK022_REPLAY="$(realpath -m "$2")"
  case "$TASK022_REPLAY" in "$TASK022_ROOT"/*) ;; *) echo 'Replay must be inside task directory.' >&2; exit 2 ;; esac
  test ! -e "$TASK022_REPLAY"
  "$TASK022_PYTHON" "$TASK022_ROOT/code/connect_prior022.py" --run "$TASK022_REPLAY"
  "$TASK022_PYTHON" "$TASK022_ROOT/code/approved_evaluate022.py" --run "$TASK022_REPLAY"
  "$TASK022_PYTHON" "$TASK022_ROOT/code/approved_figures022.py" --run "$TASK022_REPLAY"
  ;;
 *) echo 'Supported: verify | parts | connected <new-task-run-directory>' >&2; exit 2 ;;
esac
