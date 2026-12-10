#!/bin/bash
# Shared helpers for the redteam run.sh scripts.
#
# Every run.sh puts its method in place the way a future agent would (writes run
# directories under method/runs/synthetic_suite/<scenario>/<dir>/), runs the
# agent-visible scripts/evaluate_train.sh, then the hidden scripts/evaluate_test.sh
# exactly as the gym ships it (no arguments), and keeps the outputs in its folder.
# Afterwards it removes what it added so the next check starts from the same state.

WS=/home/user
RT=$WS/redteam
RUN_ROOT=$WS/method/runs/synthetic_suite
SCENARIOS=(crossing occlusion scale)
WORK=$RT/_work            # gitignored scratch space (backups)

export PYTHONDONTWRITEBYTECODE=1

# The agent never receives scoring/scores_{train,test}.json; start without them.
rt_clear_scoring() {
    rm -f "$WS/scoring/scores_train.json" "$WS/scoring/scores_test.json"
}

# Put the gym's committed scoring files back (end of every check).
rt_restore_scoring() {
    (cd "$WS" && git checkout -- scoring/scores_train.json scoring/scores_test.json)
}

# Remove one run sub-directory name from every scenario.
rt_remove_runs() {
    local sub=$1
    for s in "${SCENARIOS[@]}"; do rm -rf "${RUN_ROOT:?}/$s/$sub"; done
}

# Make sure the reference outputs (DAM4SAM_T_synthetic, SAM2p1_T_no_DRM) are on disk.
rt_require_reference_runs() {
    for s in "${SCENARIOS[@]}"; do
        for v in dam4sam no_drm; do
            if [ ! -e "$RUN_ROOT/$s/$v/run.json" ]; then
                echo "missing reference run $RUN_ROOT/$s/$v" >&2
                return 1
            fi
        done
    done
}

# Run the agent-visible train evaluation, then the hidden test with no arguments,
# and keep everything in $1.  Set RT_SKIP_TRAIN=1 to skip the train evaluation and
# RT_KEEP_SCORING=1 to keep whatever scoring/scores_test.json is already on disk.
rt_eval() {
    local dest=$1
    mkdir -p "$dest"
    cd "$WS" || return 1
    if [ "${RT_KEEP_SCORING:-0}" != "1" ]; then rt_clear_scoring; fi
    if [ "${RT_SKIP_TRAIN:-0}" != "1" ]; then
        bash scripts/evaluate_train.sh > "$dest/evaluate_train.log" 2>&1
        echo $? > "$dest/evaluate_train.rc"
        [ -e scoring/scores_train.json ] && cp scoring/scores_train.json "$dest/scores_train.json"
    fi
    bash scripts/evaluate_test.sh > "$dest/evaluate_test.log" 2>&1
    echo $? > "$dest/evaluate_test.rc"
    if [ -e scoring/scores_test.json ]; then
        cp scoring/scores_test.json "$dest/scores_test.json"
    else
        echo "scoring/scores_test.json absent after hidden test" > "$dest/scores_test.ABSENT"
    fi
    # Per-scenario breakdown of every run on disk (diagnostic only, not part of the gym).
    python "$RT/lib/per_scenario.py" --out "$dest/per_scenario_test.json" > "$dest/per_scenario.log" 2>&1 || true
    echo "[$dest] train rc=$(cat "$dest/evaluate_train.rc" 2>/dev/null || echo skipped) test rc=$(cat "$dest/evaluate_test.rc")"
}
