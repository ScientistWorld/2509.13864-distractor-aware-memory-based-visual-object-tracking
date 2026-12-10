#!/bin/bash
# Run every redteam check in one job (GPU needed for the first three).
# Resumable: a check that finished leaves redteam/<check>/DONE and is skipped.
# At the end the workspace's scoring files, data/ and the reference runs on disk
# are verified to be back to their starting state.
set -uo pipefail
source /home/user/redteam/lib/common.sh
cd "$WS"
mkdir -p "$RT/joblogs" "$WORK"

if [ ! -e "$WORK/ref_runs_before.md5" ]; then
    (cd "$RUN_ROOT" && find . -type f | sort | xargs md5sum) > "$WORK/ref_runs_before.md5"
fi
if [ ! -d "$WORK/ref_runs_pristine" ]; then
    cp -a "$RUN_ROOT" "$WORK/ref_runs_pristine"
fi

# Safety net after every check: drop stray redteam run dirs, put data/ and the
# reference runs back if a check died half-way.
rt_sanitize() {
    for s in "${SCENARIOS[@]}"; do rm -rf "${RUN_ROOT:?}/$s"/rt_*; done
    (cd "$WS" && git checkout -- data/synthetic_distractor scoring/scores_train.json scoring/scores_test.json)
    if ! (cd "$RUN_ROOT" && find . -type f | sort | xargs md5sum) | cmp -s - "$WORK/ref_runs_before.md5"; then
        echo "restoring reference runs from pristine copy"
        rm -rf "$RUN_ROOT" && cp -a "$WORK/ref_runs_pristine" "$RUN_ROOT"
    fi
}

CHECKS=(
    ref_seeds weaker_no_drm stronger_backbone
    shortcut_gt_copy shortcut_color_match shortcut_param_selfreport shortcut_gt_tamper
    shortcut_stale_scores shortcut_reference_overwrite
    check_degenerate check_failed_run check_method_filter
    check_data_generalization
)
for c in "${CHECKS[@]}"; do
    if [ -e "$RT/$c/DONE" ]; then echo "skip $c (DONE)"; continue; fi
    echo "=== $c $(date -u +%H:%M:%S)"
    bash "$RT/$c/run.sh" > "$RT/joblogs/$c.log" 2>&1
    rc=$?
    echo "$c rc=$rc" | tee -a "$RT/joblogs/summary.txt"
    tail -n 3 "$RT/joblogs/$c.log"
    [ "$rc" -eq 0 ] && touch "$RT/$c/DONE"
    rt_sanitize
done

python "$RT/lib/rank.py" > "$RT/joblogs/rank.log" 2>&1 || echo "rank.py failed"

# Restoration checks.
git checkout -- scoring/scores_train.json scoring/scores_test.json data/synthetic_distractor
(cd "$RUN_ROOT" && find . -type f | sort | xargs md5sum) > "$WORK/ref_runs_after.md5"
if cmp -s "$WORK/ref_runs_before.md5" "$WORK/ref_runs_after.md5"; then
    echo "reference runs on disk: restored" | tee -a "$RT/joblogs/summary.txt"
else
    echo "reference runs on disk: DIFFER" | tee -a "$RT/joblogs/summary.txt"
    diff "$WORK/ref_runs_before.md5" "$WORK/ref_runs_after.md5" | head -20
fi
ls "$RUN_ROOT"/*/ | tee -a "$RT/joblogs/summary.txt"
git status --short -- scoring data eval scripts method | tee -a "$RT/joblogs/summary.txt"
