#!/bin/bash
# Reproduce the gym's reference numbers end to end (needs a GPU and the files
# fetched by scripts/download.sh; ~1.5 h on one A100).
#   1. train split: DAM4SAM_L and SAM2p1_L  -> scoring/scores_train.json (+ scores.json)
#   2. hidden test: every registered tracker -> scoring/scores_test.json

set -euo pipefail
cd "$(dirname "$0")/.."

test -s data/downloads/sam2/sam2.1_hiera_large.pt
bash scripts/evaluate_train.sh
cp scoring/scores_train.json scoring/scores.json
if [ -f eval/test/evaluate.py ]; then
    bash scripts/evaluate_test.sh
fi
python validate.py
