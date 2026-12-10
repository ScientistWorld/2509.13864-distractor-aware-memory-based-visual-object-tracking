# Overview

This workspace reproduces the core execution path of “Distractor-Aware Memory-Based Visual Object Tracking.” The paper proposes DAM4SAM, a training-free memory update strategy for SAM2/SAM2.1 trackers that improves robustness on distractor-heavy video object tracking benchmarks without increasing model size.

The runnable benchmark executes the upstream DAM4SAM tracker and a no-DRM ablation on deterministic distractor scenarios, then evaluates mask overlap with method-independent code. The packaged result reaches `core_claim_plus` on a scaled three-scenario suite.

---

# Problem Definition

The task is single-object visual object tracking in video. The tracker receives the first video frame and an initial target mask, then must predict the target mask in every later frame.

The hard cases emphasized by this paper are distractor-heavy sequences where objects with similar appearance enter the scene, overlap the target, or cause identity switches. A successful method should keep following the initialized object, not merely segment the most salient similar object.

The reusable evaluation interface expects each run to write one binary mask per frame plus a small `run.json` manifest. Evaluation code reads those artifacts and compares the masks to ground-truth masks without importing method code.

---

# Method

DAM4SAM is a training-free modification of SAM2/SAM2.1 video tracking memory. The model weights remain frozen.

The tracker keeps two memory banks:

- Recent Appearance Memory (RAM): a short FIFO memory of recent target appearances, updated periodically.
- Distractor-Resolving Memory (DRM): a separate memory containing the initialization frame and selected anchor frames where a likely distractor is detected.

At each frame, SAM2 proposes multiple masks. DAM4SAM compares the selected mask with alternative mask hypotheses to detect potential distractor divergence. In the paper, a frame is a DRM candidate when the selected-mask box and the box around the selected mask plus the largest connected component from an alternative mask diverge enough: the box-overlap/area criterion is at most `theta_anc = 0.7`. The frame is only inserted when tracking is reliable: predicted IoU is above `theta_IoU = 0.8`, mask area stays within `theta_area = 0.2` of the recent median over `N_M = 10` frames, the target mask is non-empty, and at least `Delta = 5` frames have passed since the previous DRM update.

This reproduction vendors the authors' public implementation in `method/DAM4SAM` and runs the tiny SAM2.1 configuration on a scaled fixture. The proposed run uses the upstream DAM4SAM path. The resource-matched comparison disables DRM insertion to isolate the distractor-resolving memory effect; it is an ablation baseline for this gym, not a full rerun of every SAM2.1 benchmark in the paper.

---

# Evaluation

The paper reports VOTS-style tracking metrics:

- `quality`: average mask overlap over the sequence.
- `accuracy`: average overlap over frames where the tracker is considered active.
- `robustness`: fraction of frames with nonzero overlap.
- `param_count_M`: model parameter count in millions, included as a constraint because the method is intended to improve tracking without training a larger model.

The paper also reports benchmark-specific metrics: EAO for VOT2020/VOT2022, AUC or AO for standard box tracking datasets, and `J&F` for video object segmentation datasets.

The current executable benchmark uses deterministic synthetic distractor scenarios for a scaled reproduction. It scores submitted run artifacts with the same mask-overlap metrics through `scripts/evaluate.sh`, plus distractor-phase quality and geometric error diagnostics. Evaluation reads saved masks and run manifests only; it does not import the method implementation.

---

# Reproduction Log

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 3 total (2 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 4 total (3 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 5 total (4 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 5 total (4 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 25m | **GPU**: 0.0h
- **Jobs**: 5 total (4 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 7m | **GPU**: 0.0h
- **Jobs**: 5 total (4 completed, 1 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 11m | **GPU**: 0.2h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
