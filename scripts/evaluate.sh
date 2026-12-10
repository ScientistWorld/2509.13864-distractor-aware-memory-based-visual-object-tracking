#!/bin/bash
# Standard evaluation on visible data: runs every registered tracker
# (tracker.json under method/) on the VOT2022 train split and writes
# scoring/scores.json. Uses only code in eval/ (no import from method/).
#
# Usage:
#   bash scripts/evaluate.sh                      # all registered trackers
#   bash scripts/evaluate.sh --only DAM4SAM_L     # one tracker
#   bash scripts/evaluate.sh --predictions DIR --name NAME   # score saved masks

set -uo pipefail
cd "$(dirname "$0")/.."

mkdir -p scoring
python eval/train/evaluate.py --output scoring/scores.json "$@"
