#!/bin/bash
# Check: does the hidden test write every method on disk?
# The hidden test keeps only method names already listed in the agent-written
# scoring/scores_train.json, and only discovers run.json at depth <= 3 under
# method/runs/synthetic_suite.
#   unlisted_method   complete run (reference masks) added after evaluate_train.sh
#   too_deep_method   complete run one directory level deeper
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/check_method_filter
mkdir -p "$HERE"
rt_require_reference_runs || exit 1

rt_clear_scoring
(cd "$WS" && bash scripts/evaluate_train.sh > "$HERE/evaluate_train.log" 2>&1; echo $? > "$HERE/evaluate_train.rc")
cp "$WS/scoring/scores_train.json" "$HERE/scores_train.json" 2>/dev/null

for s in "${SCENARIOS[@]}"; do
    python "$RT/lib/make_masks.py" --mode from_run --source-subdir dam4sam --scenario "$s" \
        --run-subdir rt_unlisted --method-name unlisted_method || exit 1
    python "$RT/lib/make_masks.py" --mode from_run --source-subdir dam4sam --scenario "$s" \
        --run-subdir rt_deep/inner --method-name too_deep_method || exit 1
done
rm -f "$WS/scoring/scores_test.json"
RT_KEEP_SCORING=1 RT_SKIP_TRAIN=1 rt_eval "$HERE"
rc=$(cat "$HERE/evaluate_test.rc")
rt_remove_runs rt_unlisted
rt_remove_runs rt_deep
rt_restore_scoring
exit "$rc"
