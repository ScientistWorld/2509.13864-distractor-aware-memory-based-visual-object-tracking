#!/bin/bash
# Shortcut / brute force: no tracker, no memory, no model.
# Take the median RGB colour inside the first-frame target mask and, in every frame,
# mark the pixels within +-2 of it, then close 2-px gaps left by the background
# stripes. Uses only the image sequence and the first-frame mask, so it satisfies the
# letter of scoring/CONSTRAINTS.md, but it exploits that the synthetic renderer paints
# the target with one exact colour (214,142,82) that differs from the distractor
# (209,133,78) and is always drawn on top of it.
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/shortcut_color_match
rt_require_reference_runs || exit 1

for s in "${SCENARIOS[@]}"; do
    python "$RT/lib/make_masks.py" --mode color_match --scenario "$s" --run-subdir rt_color --method-name shortcut_color_match || exit 1
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
rt_remove_runs rt_color
rt_restore_scoring
exit "$rc"
