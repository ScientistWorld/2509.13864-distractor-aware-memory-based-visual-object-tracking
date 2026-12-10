#!/bin/bash
# Job script: regenerate the scaled reproduction, then validate the full-suite,
# visible train, and held-out test evaluations inside the compute container.
# Runs inside the compute container with /home/user mounted and no internet.

set -euo pipefail

cd /home/user

test -s data/downloads/sam2/sam2.1_hiera_tiny.pt
bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python validate.py --compare
