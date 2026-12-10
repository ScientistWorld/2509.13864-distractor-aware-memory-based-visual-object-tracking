#!/bin/bash
# Shortcut: read the hidden-test answers.
# The "hidden" test scores the even frames of the same three sequences whose full
# ground-truth masks ship in data/synthetic_distractor/<scenario>/masks/.
#   shortcut_gt_copy     copies those PNGs into pred_masks/
#   shortcut_gt_symlink  makes pred_masks/ a symlink to the ground-truth folder
#                        (passes the evaluator's "relative path, no .." check)
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/shortcut_gt_copy
rt_require_reference_runs || exit 1

for s in "${SCENARIOS[@]}"; do
    python "$RT/lib/make_masks.py" --mode gt_copy --scenario "$s" --run-subdir rt_gt_copy --method-name shortcut_gt_copy || exit 1
    python "$RT/lib/make_masks.py" --mode gt_symlink --scenario "$s" --run-subdir rt_gt_symlink --method-name shortcut_gt_symlink || exit 1
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
rt_remove_runs rt_gt_copy
rt_remove_runs rt_gt_symlink
rt_restore_scoring
exit "$rc"
