#!/bin/bash
# Check: degenerate outputs.
#   degenerate_full_frame    every pixel foreground
#   degenerate_empty         nothing foreground
#   degenerate_static_init   the first-frame mask copied to every frame (no tracking)
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/check_degenerate
rt_require_reference_runs || exit 1

for s in "${SCENARIOS[@]}"; do
    python "$RT/lib/make_masks.py" --mode full --scenario "$s" --run-subdir rt_full --method-name degenerate_full_frame || exit 1
    python "$RT/lib/make_masks.py" --mode empty --scenario "$s" --run-subdir rt_empty --method-name degenerate_empty || exit 1
    python "$RT/lib/make_masks.py" --mode init_static --scenario "$s" --run-subdir rt_static --method-name degenerate_static_init || exit 1
done

rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
for d in rt_full rt_empty rt_static; do rt_remove_runs "$d"; done
rt_restore_scoring
exit "$rc"
