# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-05-26 17:45] - core_claim_plus
- Audited the existing continuation workspace and restored `core_claim_plus`.
- Confirmed the method code runs the vendored DAM4SAM tracker with its RAM/DRM memory procedure, not a surrogate predictor.
- Confirmed the evaluator reads saved mask artifacts from `method/runs/synthetic_suite` without importing or rerunning code from `method/`.
- Re-ran `python validate.py --compare`; reproduced scores remain plausible and show DAM4SAM_T_synthetic quality 0.797 / robustness 1.000 versus no-DRM quality 0.748 / robustness 0.944 at fixed 39M parameter count.

### [2026-05-26 17:42] - core_claim_plus
- Verified the packaged reproduction with `python validate.py --compare`.
- Confirmed saved scores for the three-scenario synthetic distractor suite: DAM4SAM_T_synthetic quality 0.797 / robustness 1.000 versus no-DRM quality 0.748 / robustness 0.944, at the same 39M-parameter SAM2.1-Tiny scale.
- Confirmed the canonical DiDi dataset URL is live and redirects to Zenodo `didi.zip` (26.2 GiB), leaving full-DiDi evaluation as the next expansion rather than a blocker for the scaled core claim.

## Stop Justification
- Completed at milestone `core_claim_plus`.
