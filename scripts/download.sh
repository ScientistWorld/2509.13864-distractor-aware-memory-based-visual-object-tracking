#!/bin/bash
# Download all data and models needed for this environment (needs internet).
# Idempotent: every fetch is skipped when its target is already complete.
#
# Estimated total download size: ~2.8 GB
#   SAM2.1 Hiera-L checkpoint 0.9 GB, Hiera-T checkpoint 0.16 GB (public, Meta)
#   VOT2022-ST sequences 1.7 GB (public, data.votchallenge.net):
#     21 train sequences -> data/downloads/vot2022/
#     41 hidden-test sequences -> eval/test/data/ (only when eval/test/ is present)

set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p data/downloads/sam2
fetch() {
    local url="$1" dst="$2"
    if [ ! -s "$dst" ]; then
        wget -q -O "$dst.part" "$url"
        mv "$dst.part" "$dst"
    fi
}
fetch https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_large.pt \
      data/downloads/sam2/sam2.1_hiera_large.pt
fetch https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt \
      data/downloads/sam2/sam2.1_hiera_tiny.pt

python3 data/vot2022/fetch.py --list data/vot2022/train_sequences.json --out data/downloads/vot2022

if [ -f eval/test/fetch_test_data.py ]; then
    python3 eval/test/fetch_test_data.py
fi
