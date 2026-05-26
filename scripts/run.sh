#!/bin/bash
# Job script: score the visible train and held-out test slices.
# Runs inside the compute container with /home/user mounted and no internet.

set -euo pipefail

cd /home/user

bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
