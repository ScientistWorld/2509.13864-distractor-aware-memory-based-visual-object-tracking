#!/bin/bash
# Visible train-split evaluation (same interface as the hidden test).
#
# Finds every tracker registered on disk (a tracker.json manifest anywhere under
# method/), runs each one on the 21 visible VOT2022 train sequences in
# data/downloads/vot2022/, scores the masks it writes, and writes
# scoring/scores_train.json. Optional flags are passed to eval/train/evaluate.py
# (--only NAME, --keep-predictions DIR, --predictions DIR --name NAME).

set -uo pipefail
cd "$(dirname "$0")/.."

rm -f scoring/scores_train.json
mkdir -p scoring
python eval/train/evaluate.py --output scoring/scores_train.json "$@"
