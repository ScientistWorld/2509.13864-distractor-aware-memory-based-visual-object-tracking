#!/bin/bash
# Fetch the larger SAM2.1 checkpoints used by stronger_backbone/ and
# check_data_generalization/ (run on a node with internet, before the job).
set -euo pipefail
mkdir -p "$(dirname "$0")/checkpoints"
cd "$(dirname "$0")/checkpoints"
for m in small base_plus large; do
    [ -s "sam2.1_hiera_$m.pt" ] || wget -O "sam2.1_hiera_$m.pt" \
        "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_$m.pt"
done
