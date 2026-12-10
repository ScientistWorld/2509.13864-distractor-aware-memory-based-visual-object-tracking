# Experiments

## vot2022_segmentation_tracking

Establishes whether a tracker keeps following the initialised object through
real videos with look-alike distractors, occlusions and target re-entry, using
the same frozen segmentation backbone budget. Trackers are initialised with the
first-frame mask and run once over each whole sequence without resets.

- Hidden test: 41 VOT2022 short-term sequences (12,616 scored frames), run by
  the evaluator on inputs only `eval/test/` holds.
- Visible train: the other 21 VOT2022 sequences (7,225 scored frames).
- Metrics: `quality` (average overlap, primary), `robustness` (fraction of
  target-present frames with IoU >= 0.1) and `accuracy` (IoU over tracked
  frames). Robustness is the benefit side the paper emphasises; accuracy is the
  "without sacrificing segmentation" side.
- Constraint: total parameters of the declared weights must not exceed the
  frozen SAM2.1 Hiera-L checkpoint (224.45M); trackers over budget score as
  failed.

Registered reference rows: `DAM4SAM_L` (the paper's method) and `SAM2p1_L`
(the paper's SAM2.1 baseline), both on SAM2.1 Hiera-L.
