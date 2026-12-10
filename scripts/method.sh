#!/bin/bash
# Run the paper's method (DAM4SAM on SAM2.1 Hiera-L, registered in
# method/trackers/dam4sam_l/tracker.json) on the visible train split and score it.
#
# Usage:
#   bash scripts/method.sh

set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/evaluate.sh --only DAM4SAM_L
