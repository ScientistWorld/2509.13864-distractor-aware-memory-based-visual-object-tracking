# Targets

## vot2022_segmentation_tracking

Improve `quality` (average overlap over the hidden VOT2022 test sequences)
above the `DAM4SAM_L` reference in `scoring/scores_test.json`. Gains should come
with equal or better `robustness` (fewer frames lost to drift or failed
re-detection) and without lowering `accuracy` (segmentation quality on tracked
frames).

Constraint: the declared weights may total at most 224,446,898 parameters (the
frozen SAM2.1 Hiera-L checkpoint), with no training or fine-tuning. Trackers
over the budget, over the time limit, that change their inputs or `eval/test/`,
or that fail to produce every mask, are scored with the worst value of every
metric.
