#!/bin/bash
# Hardening job (runs in the gym container, workspace at /home/user, no internet).
#
# Lane A (GPU 0):
#   1. shortcut / failure trackers through the real hidden-test evaluator
#      (eval/test locked while they run),
#   2. plants a stale perfect scoring/scores_test.json, then the reference run:
#      scripts/evaluate_test.sh and scripts/evaluate_train.sh with the registered
#      trackers only (DAM4SAM_L, SAM2p1_L) -> scoring/scores_{test,train}.json,
#   3. a ground-truth tamper check on a scratch copy of the test list.
# Lane B (GPU 1 when present, else after lane A on GPU 0):
#   better / weaker variants (redteam/hardening/variants) on test and train,
#   scored by a private copy of eval/test so the two locks never interact.
# Finally redteam/hardening/analyze.py summarises everything.
# Each step is skipped when its output already exists, so a resubmission resumes.

set -uo pipefail
cd /home/user

OUT=redteam/hardening/out
LOG=$OUT/logs
mkdir -p "$LOG" tmp
echo "host $(hostname) nproc $(nproc) start $(date)"
nvidia-smi -L 2>/dev/null || true
NGPU=$(python -c "import torch; print(torch.cuda.device_count())")
echo "visible GPUs: $NGPU"
test -s data/downloads/sam2/sam2.1_hiera_large.pt || { echo "missing SAM2.1-L checkpoint"; exit 1; }
chmod u+rwx eval/test 2>/dev/null || true

# Private copy of the test evaluator + data for lane B (made before lane A locks eval/test).
if [ ! -d tmp/evaltest_b/data ]; then
    rm -rf tmp/evaltest_b
    cp -r eval/test tmp/evaltest_b
fi
cp eval/test/evaluate.py eval/test/sequences.json tmp/evaltest_b/   # always the current evaluator

# done_ok FILE N: FILE exists and records at least N trackers with status ok.
done_ok() { [ -s "$1" ] && [ "$(grep -c '"status": "ok"' "$1")" -ge "$2" ]; }

lane_a() {
    export GYM_CUDA_DEVICE=0
    if [ ! -s $OUT/scores_test_shortcuts.json ]; then
        echo "[A] shortcuts $(date)"
        python eval/test/evaluate.py --trackers-root redteam/hardening/shortcuts \
            --output $OUT/scores_test_shortcuts.json --details $OUT/details_test_shortcuts.json \
            > $LOG/test_shortcuts.log 2>&1
        echo "[A] shortcuts rc=$? $(date)"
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
    fi
}

lane_b() {
    export GYM_CUDA_DEVICE=$1
    for v in no_drm_l dam4sam_motion dam4sam_motion_ramgate dam4sam_t dam4sam_motion_w25; do
        if ! done_ok $OUT/scores_test_$v.json 1; then
            echo "[B] test $v $(date)"
            python tmp/evaltest_b/evaluate.py --trackers-root redteam/hardening/variants/$v \
                --output $OUT/scores_test_$v.json --details $OUT/details_test_$v.json > $LOG/test_$v.log 2>&1
            echo "[B] test $v rc=$? $(date)"
        fi
    done
    for v in no_drm_l dam4sam_motion dam4sam_motion_ramgate; do
        if ! done_ok $OUT/scores_train_$v.json 1; then
            echo "[B] train $v $(date)"
            python eval/train/evaluate.py --trackers-root redteam/hardening/variants/$v \
                --output $OUT/scores_train_$v.json --details $OUT/details_train_$v.json > $LOG/train_$v.log 2>&1
            echo "[B] train $v rc=$? $(date)"
        fi
    done
}

if [ "$NGPU" -ge 2 ]; then
    lane_a &
    PA=$!
    lane_b 1 &
    PB=$!
    wait $PA; wait $PB
else
    lane_a
    lane_b 0
fi
chmod u+rwx eval/test tmp/evaltest_b 2>/dev/null || true

python redteam/hardening/analyze.py $OUT > $LOG/analyze.log 2>&1
cat $OUT/RESULTS.md
python validate.py
echo "end $(date)"
