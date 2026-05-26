# Targets

## synthetic_distractor_tracking

Optimize `quality`, the mean target-mask IoU across the sequence. Improvements should also preserve or improve `robustness`, because the claim is about avoiding distractor-induced tracking failures.

Constraint metric: `param_count_M` must remain fixed at the SAM2.1-Tiny scale for this benchmark. A higher score from a larger backbone is not a valid improvement for this target.
