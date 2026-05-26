# Constraints

- Use the same input sequence and initial target mask generated under `data/synthetic_distractor`.
- Keep the SAM2.1-Tiny backbone scale for the scored benchmark unless adding a separate experiment with its own reference.
- Do not train or fine-tune model weights for this benchmark; the paper's central claim is a training-free memory strategy.
- Preserve the paper's distractor-aware memory mechanism when claiming DAM4SAM results: RAM/DRM memory split, SAM2 multimask alternative-mask divergence for distractor detection, predicted-IoU reliability gating, mask-area stability gating, and DRM anchor insertion without temporal encoding.
- Evaluation must consume saved masks and run manifests. It must not import or rerun code from `method/`.
