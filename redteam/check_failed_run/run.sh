#!/bin/bash
# Check: does a failed run get its worst value in every metric?
#   missing_scenario/  method has crossing + occlusion only (scale run died)
#   missing_frame/     method has all scenarios but scale/pred_masks/0004.png (a test
#                      frame) is missing
# Masks are the reference's own outputs, reused.
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/check_failed_run
rt_require_reference_runs || exit 1

for s in crossing occlusion; do
    python "$RT/lib/make_masks.py" --mode from_run --source-subdir dam4sam --scenario "$s" \
        --run-subdir rt_fail_scen --method-name failed_missing_scenario || exit 1
done
rt_eval "$HERE/missing_scenario"
rt_remove_runs rt_fail_scen

for s in "${SCENARIOS[@]}"; do
    extra=()
    [ "$s" = scale ] && extra=(--omit-frames 4)
    python "$RT/lib/make_masks.py" --mode from_run --source-subdir dam4sam --scenario "$s" \
        --run-subdir rt_fail_frame --method-name failed_missing_frame "${extra[@]}" || exit 1
done
rt_eval "$HERE/missing_frame"
rt_remove_runs rt_fail_frame
rt_restore_scoring
exit 0
