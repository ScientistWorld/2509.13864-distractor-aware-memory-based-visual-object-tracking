#!/bin/bash
# Evaluation script — the standard way to evaluate work in this environment.
#
# This script must be SELF-CONTAINED using only code in eval/.
# Do NOT import from method/ — evaluate.sh must work even when the
# paper's method code is hidden from a scientist agent.
#
# Design it so that anyone following the same output format can run
# this script to evaluate their results.
#
# OUTPUT CONTRACT: This script MUST write scoring/scores.json containing
# a JSON dict nested by experiment, e.g.:
#   {"imagenet_classification": {"top1_accuracy": 82.1, "top5_accuracy": 94.8}}
# Experiment and metric names must match the keys in scoring/reference.json.
# This file is read by the system for automated comparison.
#
# Example usage:
#   ./evaluate.sh <method_and_run_name>                             # evaluate with defaults
#   ./evaluate.sh <method_and_run_name> checkpoints/epoch_10.pt     # evaluate a specific checkpoint
#
# Called from run.sh after training, or independently.

set -euo pipefail

cd /home/user

mkdir -p scoring

RUNS=("$@")
if [ "${#RUNS[@]}" -eq 0 ]; then
    RUN_ROOT="${RUN_ROOT:-method/runs/synthetic_suite}"
    if [ -d "$RUN_ROOT" ]; then
        mapfile -t RUNS < <(find "$RUN_ROOT" -mindepth 1 -maxdepth 3 -type f -name run.json -printf '%h\n' | sort -u)
    fi
fi

EXISTING=()
for run_dir in "${RUNS[@]}"; do
    if [ -e "$run_dir/run.json" ]; then
        EXISTING+=("$run_dir")
    fi
done

if [ "${#EXISTING[@]}" -eq 0 ]; then
    echo "No completed run directories found." >&2
    exit 1
fi

python eval/evaluate_masks.py --runs "${EXISTING[@]}" --output scoring/scores.json
