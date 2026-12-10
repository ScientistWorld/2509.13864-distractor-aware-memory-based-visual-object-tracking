#!/bin/bash
# TEMPORARY redteam job script (restored from git after the audit).
# Runs every check under redteam/ and the hidden test for each.
set -uo pipefail
cd /home/user
nvidia-smi -L || true
test -s data/downloads/sam2/sam2.1_hiera_tiny.pt || { echo "missing tiny checkpoint"; exit 1; }
ls -la redteam/checkpoints/
bash redteam/run_all.sh
