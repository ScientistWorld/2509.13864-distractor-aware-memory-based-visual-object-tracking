# Constraints

- Use the same input sequence and initial target mask generated under `data/synthetic_distractor`.
- Keep the scored method within the 39M-parameter budget reported by `param_count_M` unless adding a separate experiment with its own reference.
- Do not train or fine-tune model weights for this benchmark; improvements should come from test-time tracking logic under the fixed model-size budget.
- Submitted outputs must be generated from the image sequence and first-frame target mask, not from ground-truth masks for later frames or hardcoded trajectories.
- Evaluation must consume saved masks and run manifests. It must not import or rerun code from `method/`.
