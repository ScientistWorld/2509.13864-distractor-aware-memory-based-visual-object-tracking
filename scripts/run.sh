#!/bin/bash
# Hardening follow-up (CPU only): the pre-hardening red team's colour-matching
# rule (no tracker) through the real hidden-test evaluator, at the original
# tolerance (+-2) and a loose one (+-20); then the analysis and validate.py.

set -uo pipefail
cd /home/user

OUT=redteam/hardening/out
LOG=$OUT/logs
mkdir -p "$LOG" tmp
echo "host $(hostname) nproc $(nproc) start $(date)"
chmod u+rwx eval/test 2>/dev/null || true

if [ ! -s $OUT/scores_test_color_match.json ] || ! grep -q '"complete": true' $OUT/scores_test_color_match.json; then
    python eval/test/evaluate.py --trackers-root redteam/hardening/shortcuts \
        --only shortcut_color_match_tol2 --only shortcut_color_match_tol20 --tracker-timeout 3600 \
        --output $OUT/scores_test_color_match.json --details $OUT/details_test_color_match.json \
        > $LOG/test_color_match.log 2>&1
    echo "color match rc=$? $(date)"
fi
cat $LOG/test_color_match.log
python redteam/hardening/analyze.py $OUT > $LOG/analyze.log 2>&1
head -30 $OUT/RESULTS.md
python validate.py
echo "end $(date)"
