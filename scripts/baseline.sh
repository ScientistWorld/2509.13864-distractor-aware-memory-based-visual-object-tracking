#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh <name>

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
        --output "method/runs/synthetic_suite/${scenario}/no_drm" \
        --tracker-name sam21pp-T \
        --variant no_drm
done
