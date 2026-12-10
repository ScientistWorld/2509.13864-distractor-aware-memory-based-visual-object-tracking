#!/bin/bash
# Check: reference method (DAM4SAM on SAM2.1-Tiny) rerun with seeds 0, 1, 2.
# Each seed is written as its own method (DAM4SAM_T_seed<k>) next to the reference
# runs, then the visible train evaluation and the hidden test run as shipped.
# Needs a GPU (the vendored tracker hard-codes cuda:0).
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/ref_seeds
mkdir -p "$HERE/logs"
rt_require_reference_runs || exit 1

for seed in 0 1 2; do
    for s in "${SCENARIOS[@]}"; do
        python "$RT/lib/run_variant.py" --scenario "$s" --seed "$seed" \
            --run-subdir "rt_ref_seed$seed" --method-name "DAM4SAM_T_seed$seed" \
            > "$HERE/logs/seed${seed}_$s.log" 2>&1 || { echo "tracker failed seed=$seed $s"; exit 1; }
    done
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
for seed in 0 1 2; do rt_remove_runs "rt_ref_seed$seed"; done
rt_restore_scoring
exit "$rc"
