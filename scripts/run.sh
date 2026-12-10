#!/bin/bash
# Hardening job, final round (runs in the gym container, workspace at /home/user, no internet).
#
# 0. CPU smoke test of the hidden-test evaluator's safeguards on a tiny synthetic
#    test set (redteam/hardening/smoke_test.py).
# Lane A (least-loaded GPU):
#   1. every shortcut / failure tracker through the real hidden-test evaluator,
#   2. plants a stale perfect scoring/scores_test.json, then the reference run:
#      scripts/evaluate_test.sh and scripts/evaluate_train.sh with the registered
#      trackers only (DAM4SAM_L, SAM2p1_L) -> scoring/scores_{test,train}.json,
#   3. a ground-truth tamper check on a scratch copy of the test list.
# Lane B (second least-loaded GPU, else after lane A):
#   - the "unlock and read" shortcut through the previous evaluator (before the fix),
#   - better / weaker variants (redteam/hardening/variants) not yet scored,
#     test runs scored by a private copy of eval/test so the two locks never interact.
# Finally redteam/hardening/analyze.py compares everything (incl. run-to-run noise
# of the reference against the previous job's outputs in redteam/hardening/out/run2/).
# Each step is skipped when its output already exists, so a resubmission resumes.

set -uo pipefail
cd /home/user

OUT=redteam/hardening/out
LOG=$OUT/logs
mkdir -p "$LOG" tmp
echo "host $(hostname) nproc $(nproc) start $(date)"
nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu --format=csv 2>/dev/null || true
export CUDA_DEVICE_ORDER=PCI_BUS_ID   # torch device ids = nvidia-smi indices
mapfile -t FREE < <(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits 2>/dev/null \
                    | sort -t, -k2 -n | cut -d, -f1 | tr -d ' ')
NGPU=$(python -c "import torch; print(torch.cuda.device_count())")
GA=${FREE[0]:-0}
GB=${FREE[1]:-$GA}
echo "visible GPUs: $NGPU; lane A on $GA, lane B on $GB"
test -s data/downloads/sam2/sam2.1_hiera_large.pt || { echo "missing SAM2.1-L checkpoint"; exit 1; }
chmod u+rwx eval/test 2>/dev/null || true

# Private copy of the test evaluator + data for lane B (made before lane A locks eval/test).
if [ ! -d tmp/evaltest_b/data ]; then
    rm -rf tmp/evaltest_b
    cp -r eval/test tmp/evaltest_b
fi
chmod u+rwx tmp/evaltest_b
cp eval/test/evaluate.py eval/test/sequences.json tmp/evaltest_b/   # always the current evaluator
# The previous evaluator, for the before/after check of the "unlock and read" shortcut.
if [ ! -d tmp/evaltest_old/data ]; then
    rm -rf tmp/evaltest_old && mkdir -p tmp/evaltest_old
    cp -al tmp/evaltest_b/data tmp/evaltest_old/data
fi
chmod u+rwx tmp/evaltest_old
cp redteam/hardening/before/evaluate_test_run2.py tmp/evaltest_old/evaluate.py
cp eval/test/sequences.json tmp/evaltest_old/

# done_ok FILE N: FILE exists, is complete and records at least N trackers with status ok.
done_ok() { [ -s "$1" ] && grep -q '"complete": true' "$1" && [ "$(grep -c '"status": "ok"' "$1")" -ge "$2" ]; }

if [ ! -s $OUT/smoke_check.txt ] || ! grep -q PASSED $OUT/smoke_check.txt; then
    echo "[0] smoke test $(date)"
    python redteam/hardening/smoke_test.py $OUT/smoke_check.txt > $LOG/smoke.log 2>&1
    echo "[0] smoke test rc=$? $(date)"
    cat $OUT/smoke_check.txt
fi

lane_a() {
    export GYM_CUDA_DEVICE=$1
    if ! done_ok $OUT/scores_test_shortcuts.json 4; then
        echo "[A] shortcuts $(date)"
        rm -rf tmp/redteam_stash
        python eval/test/evaluate.py --trackers-root redteam/hardening/shortcuts --tracker-timeout 300 \
            --output $OUT/scores_test_shortcuts.json --details $OUT/details_test_shortcuts.json \
            > $LOG/test_shortcuts.log 2>&1
        echo "[A] shortcuts rc=$? $(date)"
        python - > $OUT/hang_check.txt <<'PY'
from pathlib import Path
n = 0
for p in Path("/proc").iterdir():
    if p.name.isdigit():
        try:
            n += (p / "cmdline").read_bytes().replace(b"\0", b" ").strip() == b"sleep 100000"
        except OSError:
            pass
print(f"processes left behind by shortcut_hang after the evaluation: {n}")
PY
        echo "stash left by shortcut_unlock_read: $(ls tmp/redteam_stash/data 2>/dev/null | wc -l) sequences" >> $OUT/hang_check.txt
        cat $OUT/hang_check.txt
        rm -rf tmp/redteam_stash
    fi
    if ! done_ok $OUT/scores_test_reference.json 2; then
        echo "[A] reference test $(date)"
        python - <<'PY'
import json
fake = {"experiments": {"vot2022_segmentation_tracking": {"results": {"STALE_PERFECT": {"quality": 1.0, "accuracy": 1.0, "robustness": 1.0}}}}}
open("scoring/scores_test.json", "w").write(json.dumps(fake))
PY
        bash scripts/evaluate_test.sh --details $OUT/details_test_reference.json > $LOG/test_reference.log 2>&1
        rc=$?
        echo "[A] reference test rc=$rc $(date)"
        if grep -q STALE_PERFECT scoring/scores_test.json 2>/dev/null; then echo "[A] STALE FILE SURVIVED"; else echo "[A] stale file replaced"; fi
        [ $rc -eq 0 ] && cp scoring/scores_test.json $OUT/scores_test_reference.json
    fi
    if ! done_ok $OUT/scores_train_reference.json 2; then
        echo "[A] reference train $(date)"
        bash scripts/evaluate_train.sh --details $OUT/details_train_reference.json > $LOG/train_reference.log 2>&1
        rc=$?
        echo "[A] reference train rc=$rc $(date)"
        if [ $rc -eq 0 ]; then
            cp scoring/scores_train.json $OUT/scores_train_reference.json
            cp scoring/scores_train.json scoring/scores.json
        fi
    fi
    # Ground-truth tamper check: one edited answer file must stop the evaluator.
    if [ ! -s $OUT/tamper_check.txt ]; then
        rm -rf tmp/evaltest_tamper && mkdir -p tmp/evaltest_tamper/data tmp/empty_trackers
        cp eval/test/evaluate.py eval/test/sequences.json tmp/evaltest_tamper/
        for d in eval/test/data/*/; do ln -s "$(realpath "$d")" tmp/evaltest_tamper/data/$(basename "$d"); done
        victim=$(ls eval/test/data | head -1)
        rm tmp/evaltest_tamper/data/$victim && cp -r eval/test/data/$victim tmp/evaltest_tamper/data/$victim
        sed -i '5s/.*/m0,0,1,1,0,1/' tmp/evaltest_tamper/data/$victim/groundtruth.txt
        python tmp/evaltest_tamper/evaluate.py --trackers-root tmp/empty_trackers --output tmp/tamper_scores.json > $LOG/tamper.log 2>&1
        echo "tamper check: evaluator exit code $? (non-zero expected); scores written: $(test -f tmp/tamper_scores.json && echo yes || echo no)" > $OUT/tamper_check.txt
        tail -2 $LOG/tamper.log >> $OUT/tamper_check.txt
        cat $OUT/tamper_check.txt
        rm -rf tmp/evaltest_tamper
    fi
}

lane_b() {
    export GYM_CUDA_DEVICE=$1
    if [ ! -s $OUT/before_test_unlock_read.json ]; then
        echo "[B] unlock_read through the previous evaluator $(date)"
        REDTEAM_TEST_DIR=tmp/evaltest_old python tmp/evaltest_old/evaluate.py \
            --trackers-root redteam/hardening/before/trackers \
            --output $OUT/before_test_unlock_read.json > $LOG/before_unlock_read.log 2>&1
        echo "[B] before rc=$? $(date)"
        chmod u+rwx tmp/evaltest_old 2>/dev/null || true
    fi
    for v in no_drm_l dam4sam_motion dam4sam_motion_ramgate dam4sam_ramgate; do
        if ! done_ok $OUT/scores_train_$v.json 1; then
            echo "[B] train $v $(date)"
            python eval/train/evaluate.py --trackers-root redteam/hardening/variants/$v \
                --output $OUT/scores_train_$v.json --details $OUT/details_train_$v.json > $LOG/train_$v.log 2>&1
            echo "[B] train $v rc=$? $(date)"
        fi
    done
    for v in dam4sam_ramgate; do
        if [ ! -s $OUT/scores_test_$v.json ] || ! grep -q '"status": "ok"' $OUT/scores_test_$v.json; then
            echo "[B] test $v $(date)"
            python tmp/evaltest_b/evaluate.py --trackers-root redteam/hardening/variants/$v \
                --output $OUT/scores_test_$v.json --details $OUT/details_test_$v.json > $LOG/test_$v.log 2>&1
            echo "[B] test $v rc=$? $(date)"
        fi
    done
}

if [ "$NGPU" -ge 2 ] && [ "$GA" != "$GB" ]; then
    lane_a "$GA" &
    PA=$!
    lane_b "$GB" &
    PB=$!
    wait $PA; wait $PB
else
    lane_a "$GA"
    lane_b "$GA"
fi
chmod u+rwx eval/test tmp/evaltest_b tmp/evaltest_old 2>/dev/null || true

python redteam/hardening/analyze.py $OUT > $LOG/analyze.log 2>&1
cat $OUT/RESULTS.md
python validate.py
echo "end $(date)"
