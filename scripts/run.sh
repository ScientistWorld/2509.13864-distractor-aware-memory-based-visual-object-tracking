#!/bin/bash
# Reproduce the gym's reference end to end (runs in the gym container, no internet;
# needs one GPU and the files fetched by scripts/download.sh).
#   1. visible train split: every registered tracker (DAM4SAM_L, SAM2p1_L)
#      -> scoring/scores_train.json (copied to scoring/scores.json)
#   2. hidden test: every registered tracker -> scoring/scores_test.json
#   3. python validate.py
# About 45 min on one H200. The hardening checks (shortcuts, variants, smoke
# test) live in redteam/hardening/; see HARDENING.md.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "host $(hostname) start $(date)"
nvidia-smi -L 2>/dev/null || true
test -s data/downloads/sam2/sam2.1_hiera_large.pt || { echo "missing SAM2.1-L checkpoint: run scripts/download.sh"; exit 1; }
bash scripts/reproduce.sh
echo "end $(date)"
