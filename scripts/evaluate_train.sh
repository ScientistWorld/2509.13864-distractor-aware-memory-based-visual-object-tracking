#!/bin/bash
# Visible train-slice evaluation for saved method outputs.
#
# Mirrors scripts/evaluate.sh: pass completed run directories explicitly, or
# omit arguments to discover run.json files under RUN_ROOT.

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

python eval/train/evaluate_masks_slice.py --runs "${EXISTING[@]}" --output scoring/scores_train.json
