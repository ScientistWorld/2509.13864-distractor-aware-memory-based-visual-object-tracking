#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -euo pipefail

cd /home/user

SCENARIOS=(crossing occlusion scale)

for scenario in "${SCENARIOS[@]}"; do
    python data/generate_synthetic_distractor.py \
        --output "data/synthetic_distractor/${scenario}" \
        --frames 18 \
        --width 192 \
        --height 128 \
        --scenario "$scenario"

    python method/run_tracker.py \
        --sequence "data/synthetic_distractor/${scenario}/manifest.json" \
        --output "method/runs/synthetic_suite/${scenario}/dam4sam" \
        --tracker-name sam21pp-T \
        --variant dam4sam
done
