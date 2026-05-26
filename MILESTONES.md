# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-05-26 05:34] - none
- Read the paper summary and identified the core method: DAM4SAM's training-free RAM/DRM memory update strategy for SAM2/SAM2.1 tracking.
- Vendored the authors' DAM4SAM implementation and downloaded the SAM2.1-Tiny checkpoint for a first GPU smoke test.
- Added a deterministic distractor sequence generator, method runner, no-DRM ablation, and method-independent mask-overlap evaluator.

### [2026-05-26 05:48] - none
- Job `7252e2c9-f0c` built the container and entered DAM4SAM initialization, but failed on a NumPy/PyTorch ABI mismatch before completing a run.
- Updated `environment/setup.sh` to keep NumPy aligned with the PyTorch 2.5.1 CUDA base image.

### [2026-05-26 05:55] - core_claim
- Job `2b2e13c5-284` ran the upstream DAM4SAM SAM2.1-Tiny tracker and the no-DRM ablation end to end on the synthetic distractor fixture.
- DAM4SAM improved quality from 0.645 to 0.793 and robustness from 0.833 to 1.000 at the same 39M parameter scale.
- The evaluator validated successfully and wrote `scoring/scores.json`.

### [2026-05-26 06:00] - core_claim_plus
- Job `f25e7a5d-3d2` completed the expanded synthetic suite with crossing, occlusion, and scale-change distractor scenarios.
- Averaged over the three scenarios, DAM4SAM improved quality from 0.748 to 0.797 and robustness from 0.944 to 1.000 at the same 39M parameter scale.
- `python validate.py --compare` passes with the updated `scoring/scores.json`.

## Stop Justification
- Stopping at `core_claim_plus`: the actual DAM4SAM algorithm runs end to end, beats the no-DRM ablation on multiple distractor settings, and the reusable environment is packaged with method-independent evaluation.
