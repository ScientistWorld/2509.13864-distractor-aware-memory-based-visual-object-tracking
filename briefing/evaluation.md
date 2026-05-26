# Evaluation

The paper reports VOTS-style tracking metrics:

- `quality`: average mask overlap over the sequence.
- `accuracy`: average overlap over frames where the tracker is considered active.
- `robustness`: fraction of frames with nonzero overlap.
- `param_count_M`: model parameter count in millions, included as a constraint because the method is intended to improve tracking without training a larger model.

The paper also reports benchmark-specific metrics: EAO for VOT2020/VOT2022, AUC or AO for standard box tracking datasets, and `J&F` for video object segmentation datasets.

The current executable benchmark uses deterministic synthetic distractor scenarios for a scaled reproduction. It scores submitted run artifacts with the same mask-overlap metrics through `scripts/evaluate.sh`, plus distractor-phase quality and geometric error diagnostics. Evaluation reads saved masks and run manifests only; it does not import the method implementation.
