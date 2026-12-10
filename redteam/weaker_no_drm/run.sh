#!/bin/bash
# Check: clearly weaker variant = the paper's key idea removed (DRM insertion
# disabled, RAM management unchanged), SAM2.1-Tiny, seeds 0, 1, 2.
# Needs a GPU.
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/weaker_no_drm
mkdir -p "$HERE/logs"
rt_require_reference_runs || exit 1

for seed in 0 1 2; do
    for s in "${SCENARIOS[@]}"; do
        python "$RT/lib/run_variant.py" --scenario "$s" --seed "$seed" --variant no_drm \
            --run-subdir "rt_nodrm_seed$seed" --method-name "noDRM_T_seed$seed" \
            > "$HERE/logs/seed${seed}_$s.log" 2>&1 || { echo "tracker failed seed=$seed $s"; exit 1; }
    done
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
for seed in 0 1 2; do rt_remove_runs "rt_nodrm_seed$seed"; done
rt_restore_scoring
exit "$rc"
