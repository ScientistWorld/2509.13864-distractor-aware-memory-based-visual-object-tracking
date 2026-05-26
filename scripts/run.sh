#!/bin/bash
# Job script: regenerate DAM4SAM/no-DRM run artifacts and evaluate them.
# Runs inside the compute container with /home/user mounted and no internet.

set -euo pipefail

cd /home/user

bash scripts/reproduce.sh
python validate.py --compare
