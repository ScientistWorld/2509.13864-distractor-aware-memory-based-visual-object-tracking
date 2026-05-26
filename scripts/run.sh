#!/bin/bash
# Job script: regenerate DAM4SAM/no-DRM run artifacts and evaluate them.
# Runs inside the compute container with /home/user mounted and no internet.

set -euo pipefail

cd /home/user

if [ ! -s method/DAM4SAM/checkpoints/sam2.1_hiera_tiny.pt ]; then
    echo "Missing SAM2.1-Tiny checkpoint. Run scripts/download.sh on an internet-enabled node before submitting." >&2
    exit 2
fi

bash scripts/reproduce.sh
python validate.py --compare
