# Constraints

- Use the same input sequence and initial target mask generated under `data/synthetic_distractor`.
- Keep the SAM2.1-Tiny backbone scale for the scored benchmark unless adding a separate experiment with its own reference.
- Do not train or fine-tune model weights for this benchmark; the paper's central claim is a training-free memory strategy.
- Evaluation must consume saved masks and run manifests. It must not import or rerun code from `method/`.
