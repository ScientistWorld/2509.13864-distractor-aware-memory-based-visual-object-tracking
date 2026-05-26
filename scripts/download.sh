#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: 0.15 GB
# Estimated disk usage after extraction: 0.15 GB
#
# This script writes only to workspace-local paths so a fresh clone can
# recreate the required assets without depending on machine-local caches.

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p method/DAM4SAM/checkpoints

CKPT=method/DAM4SAM/checkpoints/sam2.1_hiera_tiny.pt
if [ ! -e "$CKPT" ]; then
    wget -O "$CKPT" \
        https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt
fi
