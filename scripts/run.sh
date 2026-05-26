#!/bin/bash
# Job script: validate the hardened evaluator against existing run artifacts.
# Runs inside the compute container with /home/user mounted and no internet.

set -euo pipefail

cd /home/user

bash scripts/evaluate.sh
python validate.py --compare
