#!/usr/bin/env bash
set -euo pipefail
# Full recomputation requires this machine's immutable scientific dependencies.
# An explicit fresh output directory prevents overwriting any frozen run.
task016_source_dir="$(cd "$(dirname "$0")" && pwd)"
if [ "$#" -ne 1 ]; then
  echo 'Usage: bash reproduce_all.sh /absolute/path/to/new_TASK016_replay_directory' >&2
  exit 2
fi
task016_replay_dir="$1"
case "$task016_replay_dir" in /*) ;; *) echo 'Output must be an absolute path' >&2; exit 2;; esac
if [ -e "$task016_replay_dir" ]; then echo 'Output already exists; frozen results will not be overwritten' >&2; exit 2; fi
mkdir -p "$task016_replay_dir"
cp -r "$task016_source_dir/code" "$task016_source_dir/handoff" "$task016_replay_dir/"
cp "$task016_source_dir/reproduce.sh" "$task016_replay_dir/"
task016_run() { bash "$task016_replay_dir/reproduce.sh" "$@"; }
task016_run inventory
task016_run generate-controls
task016_run audit-controls
for task016_case in BODY_IP88_PLUS BODY_IP88_MINUS STALK_IP88_A STALK_IP88_B VIRTUAL_IP12; do task016_run control --case "$task016_case"; done
for task016_case in BODY_IP88_PLUS BODY_IP88_MINUS; do task016_run body-ablation --case "$task016_case"; done
task016_run freeze
task016_run replay --index 5
task016_run replay --index 6
task016_run policy
task016_run selection-replay
for task016_case in BODY_IP88_PLUS BODY_IP88_MINUS STALK_IP88_A STALK_IP88_B; do task016_run inject --case "$task016_case"; done
task016_run evaluate
task016_run figures
task016_run collect
task016_run verify
