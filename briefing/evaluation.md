# Evaluation

The paper reports VOTS-style tracking metrics:

- `quality`: average mask overlap over the sequence.
- `accuracy`: average overlap over frames where the tracker is considered active.
- `robustness`: fraction of frames with nonzero overlap.
- `param_count_M`: model parameter count in millions, included as a constraint because the method is intended to improve tracking without training a larger model.

The current executable benchmark uses a deterministic synthetic distractor sequence for a first smoke-test reproduction. It scores the proposed tracker and a no-distractor-memory ablation with the same mask-overlap metrics through `scripts/evaluate.sh`.
