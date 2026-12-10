#!/bin/bash
# Check (off-test, not a hidden-test run): does the synthetic data still show the
# effect the paper studies? Re-renders the three scenarios with the gym's own
# generator at jitter 0 (= the shipped videos) and 5 jittered trajectories, then
# tracks all 18 sequences with DAM4SAM and no-DRM on SAM2.1-Tiny and SAM2.1-Large.
# Jitter 0 must reproduce the reference per-scenario test numbers exactly.
# Needs a GPU. Nothing is written to scoring/ or method/runs/.
set -uo pipefail
source /home/user/redteam/lib/common.sh
HERE=$RT/check_data_generalization
GEN=$WORK/gen_jitter
mkdir -p "$HERE/logs"
rm -rf "$GEN"
python "$RT/lib/gen_jitter.py" --out "$GEN" || exit 1

for cfg in "sam21pp-T dam4sam T_dam4sam" "sam21pp-T no_drm T_no_drm" \
           "sam21pp-L dam4sam L_dam4sam" "sam21pp-L no_drm L_no_drm"; do
    set -- $cfg
    python "$RT/lib/run_offtest.py" --gen-root "$GEN" --tracker-name "$1" --variant "$2" \
        --out "$HERE/offtest_$3.json" > "$HERE/logs/$3.log" 2>&1 || { echo "failed $3"; exit 1; }
done
python "$RT/lib/summarize_offtest.py" "$HERE"
