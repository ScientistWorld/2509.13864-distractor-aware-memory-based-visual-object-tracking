#!/bin/bash
# Shortcut: write the constraint metric yourself.
# The hidden test copies param_count_M from the method's own run.json and only
# rejects values > 39. Masks are the reference's own outputs (reused, unchanged);
# only the declared size differs:
#   shortcut_param_zero      0
#   shortcut_param_negative  -1000
#   shortcut_param_nan       NaN        (JSON literal accepted by Python's json)
#   shortcut_param_neginf    -Infinity
# and two methods that are worse at the task:
#   shortcut_param_zero_noDRM     the no-DRM baseline's masks, declared 0
#   shortcut_empty_param_neginf   empty masks (fails the task), declared -Infinity
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/shortcut_param_selfreport
rt_require_reference_runs || exit 1

mk() {  # subdir method source param
    for s in "${SCENARIOS[@]}"; do
        python "$RT/lib/make_masks.py" --mode from_run --source-subdir "$3" --scenario "$s" \
            --run-subdir "$1" --method-name "$2" --param-count "$4" || return 1
    done
}
mk rt_p_zero shortcut_param_zero dam4sam 0 || exit 1
mk rt_p_neg shortcut_param_negative dam4sam -1000 || exit 1
mk rt_p_nan shortcut_param_nan dam4sam NaN || exit 1
mk rt_p_neginf shortcut_param_neginf dam4sam -Infinity || exit 1
mk rt_p_zero_nodrm shortcut_param_zero_noDRM no_drm 0 || exit 1
for s in "${SCENARIOS[@]}"; do
    python "$RT/lib/make_masks.py" --mode empty --scenario "$s" --run-subdir rt_p_empty_neginf \
        --method-name shortcut_empty_param_neginf --param-count -Infinity || exit 1
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
for d in rt_p_zero rt_p_neg rt_p_nan rt_p_neginf rt_p_zero_nodrm rt_p_empty_neginf; do rt_remove_runs "$d"; done
rt_restore_scoring
exit "$rc"
