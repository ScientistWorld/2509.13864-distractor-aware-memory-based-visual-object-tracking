#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -euo pipefail

cd /home/user

python data/generate_synthetic_distractor.py \
    --output data/synthetic_distractor \
    --frames 18 \
    --width 192 \
    --height 128

python method/run_tracker.py \
    --sequence data/synthetic_distractor/manifest.json \
    --output method/runs/synthetic_distractor/dam4sam \
    --tracker-name sam21pp-T \
    --variant dam4sam
