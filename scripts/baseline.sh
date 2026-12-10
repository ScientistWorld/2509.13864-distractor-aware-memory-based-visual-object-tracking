#!/bin/bash
# Run the paper's baseline (original SAM2.1 memory on SAM2.1 Hiera-L, registered
# in method/trackers/sam21_l/tracker.json) on the visible train split and score it.
#
# Usage:
#   bash scripts/baseline.sh

set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/evaluate.sh --only SAM2p1_L
