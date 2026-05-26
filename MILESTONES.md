# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-05-26 05:50] - method_runs
- Vendored the authors' DAM4SAM implementation and configured the SAM2.1-Tiny checkpoint.
- Ran the tracker end-to-end on a deterministic synthetic distractor sequence.

### [2026-05-26 05:51] - core_claim
- Compared DAM4SAM against a no-DRM ablation on the synthetic distractor fixture.
- DAM4SAM improved quality and robustness with the same parameter count.

### [2026-05-26 05:52] - core_claim_plus
- Expanded the scaled benchmark to crossing, occlusion, and scale-change distractor scenarios.
- DAM4SAM averaged quality 0.797 and robustness 1.000 versus no-DRM quality 0.748 and robustness 0.944, with both at 39M parameters.

### [2026-05-26 17:40] - core_claim_plus
- Continuing audit fixed evaluator generality and regenerated all run artifacts in job `16fb20a9-c06`.
- `scripts/reproduce.sh` and `python validate.py --compare` completed successfully inside the compute container.
