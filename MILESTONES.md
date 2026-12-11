# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-12-11] - core_claim_plus
- Hardening finished. The gym now runs on real VOT2022 data: 21 train and 41 hidden test sequences.
- The reference is DAM4SAM on SAM2.1-L and the baseline is the original SAM2.1 memory.
- Hidden test: DAM4SAM_L 0.7450 / 0.9718 / 0.7577 (quality / robustness / accuracy) vs SAM2p1_L 0.7253 / 0.9514 / 0.7519.
- Train: 0.7819 vs 0.7369. The paper's ablation ordering holds on both splits.
- The reference reproduced bit-identically in two jobs.
- Every known shortcut now fails or is capped at the do-nothing level; see `HARDENING.md`.

### [2026-05-26 19:15] - core_claim_plus
- Completed final verification of the packaged research gym.
- Confirmed the scorer, download URL, method/evaluation separation, and train/test slice wiring are suitable for future scientist agents.
- Clarified the reference description so the Table 13 paper values are not confused with a direct full-benchmark rerun.

### [2026-05-26 19:10] - core_claim_plus
- Re-audited the packaged reproduction after handoff.
- Confirmed `python validate.py --compare` passes with method/eval separation intact.
- Removed generated job logs, trajectory files, and CUDA cache entries from the git index so the repository ships only reusable reproduction assets.

### [2026-05-26 18:49] - core_claim_plus
- Final verification passed after refreshing `scoring/scores.json` with all declared metrics.
- Removed method-specific details from method-agnostic/high-level gym guidance files.
- Confirmed URL reachability, import separation, train/test wiring, and `python validate.py --compare` checks.

### [2026-05-26 18:46] - core_claim_plus
- Audited the previous packaged reproduction with a subagent and local file inspection.
- Fixed the main evaluator to report all diagnostic and constraint metrics declared in `scoring/reference.json`, matching the richer train/test slice metric contract.
- Downloaded the SAM2.1-Tiny checkpoint into `data/downloads/sam2/`, the portable location used by the tracker, and prepared a GPU test job to regenerate the scaled suite end-to-end.

### [2026-05-26 17:49] - core_claim_plus
- CPU test job `bc08f143-cac` completed successfully with the hardened evaluator.
- The job reran `scripts/evaluate.sh` inside the container and then `python validate.py --compare`; all scoring and structure checks passed.
- Restored `core_claim_plus`: DAM4SAM_T_synthetic remains better than the no-DRM ablation on the fixed three-scenario synthetic suite while preserving the 39M SAM2.1-Tiny parameter constraint.

### [2026-05-26 17:47] - core_claim
- Second audit found evaluator trust issues: `run.json` could choose an arbitrary ground-truth manifest and could under-report parameter count.
- Hardened `eval/evaluate_masks.py` to accept only the fixed `crossing`, `occlusion`, and `scale` benchmark manifests, require SAM2.1-Tiny tracker metadata, ignore method-reported parameter counts, and require all three scenarios per scored method.
- Submitted a CPU validation job to rerun `scripts/evaluate.sh` and `python validate.py --compare` inside the packaged environment before restoring `core_claim_plus`.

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
