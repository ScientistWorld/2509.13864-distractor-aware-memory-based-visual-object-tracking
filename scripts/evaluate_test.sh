#!/bin/bash
# Hidden-test evaluation. Takes no arguments.
#
# Finds every tracker registered on disk (a tracker.json manifest anywhere under
# method/), runs each one on the held-out VOT2022 sequences that only eval/test/
# holds, and scores the masks it writes. Writes scoring/scores_test.json.
# The SAM2-based trackers need a GPU. A tracker that fails gets the worst value
# of every metric; the others are still scored.

set -uo pipefail
cd "$(dirname "$0")/.."

# Restore access to eval/test if an earlier run was killed while it was locked.
chmod u+rwx eval/test 2>/dev/null || true
rm -f scoring/scores_test.json
mkdir -p scoring
python eval/test/evaluate.py --output scoring/scores_test.json "$@"
