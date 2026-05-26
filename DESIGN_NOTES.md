# Design Notes

Checked the train/test split, both evaluation shell wrappers, the slice evaluators, and `scoring/reference.json`.

Changes made:

- Added late distractor-phase quality to both slices. This keeps the paper's main IoU-style signal but emphasizes the frames most likely to expose drift or failed re-detection.
- Added `normalized_center_error` and `area_ratio_error` to both slices. These catch shortcuts that preserve some overlap by predicting oversized masks or drifting toward the wrong similar object.
- Removed the hard lock on `tracker_name == "sam21pp-T"` from train/test evaluation. A future method still has to use the same run manifest and mask-output contract, and it is rejected if a declared `param_count_M` exceeds the 39M tiny-model budget, but it is no longer forced to advertise this exact tracker name.
- Added required metric descriptions, directions, and coefficients in `scoring/reference.json`.

Checks performed:

- `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` both pass `bash -n`.
- `evaluate_test.sh` invokes `eval/test/evaluate_masks_slice.py` and writes `scoring/scores_test.json`; `evaluate_train.sh` invokes `eval/train/evaluate_masks_slice.py` and writes `scoring/scores_train.json`.
- No `scoring/scores_train.json` or `scoring/scores_test.json` files exist.
- Grep found no train/test cross-imports and no paper-agreement metric names in the train/test split or reference schema.

Runtime concerns for the runner iteration:

- I did not run either evaluator or recompute scores, per this iteration's constraints.
- `jq` is not installed on the login node, so JSON validation was by inspection after editing.
- The new metric definitions are in `reference.json`, but the legacy all-frame `scripts/evaluate.sh` path was intentionally left untouched because this iteration is scoped to the train/test split. If the next stage still uses `scripts/evaluate.sh` as an authoritative scorer, it should align `eval/evaluate_masks.py` with the same metric set or document that only `evaluate_train.sh` and `evaluate_test.sh` are used for the split.
