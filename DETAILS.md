# Overview

This workspace is a research gym for "Distractor-Aware Memory-Based Visual
Object Tracking" (DAM4SAM). The paper proposes a training-free memory structure
and update rule for SAM2.1 trackers that reduces drift to look-alike objects
and improves re-detection, without changing model size.

The gym runs trackers on real VOT2022 short-term segmentation sequences: 21
visible train sequences and 41 hidden test sequences. The hidden test runs each
registered tracker itself on inputs only `eval/test/` holds, and scores the
masks it writes. The reference is DAM4SAM on SAM2.1 Hiera-L; the paper's
SAM2.1 baseline is registered alongside it.

---

# Problem Definition

Single-object visual object tracking by segmentation. A tracker receives the
first frame of a video and a binary mask of the target in that frame, then must
output the target's mask in every later frame, causally (frame t may use frames
0..t only) and without any further supervision.

The hard cases are videos with distractors: other objects that look like the
target (other fish, players, birds, ants, ...), occlusions and target re-entry.
A good tracker keeps following the initialised object instance through these
events instead of drifting to a look-alike, while still segmenting it
accurately.

Data are real 30 fps sequences from the VOT2022 short-term segmentation
benchmark, annotated with a target mask in every frame (a few frames have the
target fully absent). 21 sequences are visible for development
(`data/downloads/vot2022/`, fetched by `scripts/download.sh`); 41 other
sequences from the same benchmark form the hidden test.

Constraints: the tracker may use at most the parameters of the frozen SAM2.1
Hiera-L checkpoint (224.45M tensor elements) and no training or fine-tuning; see
`scoring/CONSTRAINTS.md`.

---

# Method

DAM4SAM is a training-free modification of SAM2/SAM2.1 video tracking memory.
The model weights remain frozen.

The tracker keeps two memory parts (7 frames in total, as in SAM2.1):

- Recent Appearance Memory (RAM): FIFO of recent target appearances, updated
  every Delta = 5 frames plus always the most recent frame, skipping frames where
  the predicted mask is empty; temporal encodings are kept.
- Distractor-Resolving Memory (DRM): the initialisation frame plus up to 3
  anchor frames, no temporal encoding.

At each frame SAM2 proposes three masks. A frame is a DRM anchor candidate when
the box of the selected mask and the box of the selected mask united with the
largest connected component of an alternative mask overlap by at most
theta_anc = 0.7. It is inserted only when tracking is reliable: predicted IoU
above theta_IoU = 0.8, mask area within theta_area = 0.2 of the median of the last
N_M = 10 frames, target non-empty, and at least Delta = 5 frames since the last
DRM update.

## In this gym

- `method/DAM4SAM/` vendors the authors' implementation; `method/track.py` is
  the gym entry point (runs under `torch.inference_mode()` and fp16 autocast, as
  the authors' `run_on_didi.py` / VOT wrapper do).
- `method/trackers/dam4sam_l/tracker.json`: DAM4SAM on SAM2.1 Hiera-L (the
  paper's main model) - the reference.
- `method/trackers/sam21_l/tracker.json`: the paper's baseline, the original
  SAM2.1 memory (init frame + 6 most recent frames, updated every frame) on the
  same weights (`vanilla_memory` mode in `sam2/modeling/sam2_base.py`).
- `python method/track.py --variant no_drm` gives the SAM2.1_{Delta=5} ablation
  (DAM's RAM regime, no DRM insertion).
- `sam2_base.py` also exposes two optional hooks that are off for all of the
  above: `hypothesis_selector` (choose the output hypothesis) and `ram_min_iou`
  (skip low-confidence RAM frames).

---

# Evaluation

## Interface

A tracker is registered by a manifest named `tracker.json` anywhere under
`method/` (any depth):

```json
{
  "name": "MyTracker",
  "command": ["python", "method/my_tracker.py", "--some-option", "x"],
  "weights": ["data/downloads/sam2/sam2.1_hiera_large.pt"]
}
```

The evaluator runs `command + ["--input", IN, "--output", OUT]` from the
workspace root. `IN` contains one directory per sequence:

```
IN/<seq>/sequence.json   {"name", "frames": [file names], "width", "height", "init_mask"}
IN/<seq>/frames/00000001.jpg ...
IN/<seq>/init_mask.png   first-frame target mask (0/255)
```

The tracker must write `OUT/<seq>/<frame stem>.png` (same size as the frame,
non-zero = target) for every frame after the first, as regular files. Sequence
names are opaque; on the hidden test they are anonymised. The command must
process frames causally and must not read anything outside `IN` that depends on
the test sequences. `IN` is a read-only copy: treat it as read-only (no writes,
no permission changes, no new files).

Each command has a wall-clock limit of 2 hours per evaluation run
(`--tracker-timeout SECONDS` changes it). When the command returns, or the
limit is reached, every process it started in its session is killed; masks are
read only after that.

`weights` lists every learned-weight file the tracker loads. The evaluator counts
their tensor elements itself (`.pt/.pth/.ckpt/.bin` via `torch.load`,
`.safetensors` via the header). Above 224,446,898 (the SAM2.1 Hiera-L
checkpoint) the tracker is not run and is scored as failed.

## Scripts

- `scripts/evaluate_train.sh`: runs every registered tracker on the 21 visible
  train sequences, writes `scoring/scores_train.json`. Development flags:
  `--only NAME`, `--keep-predictions DIR`, `--predictions DIR --name NAME`
  (score saved masks without running anything), `--details FILE`.
- `scripts/evaluate_test.sh` (no arguments): runs every registered tracker on the
  41 hidden test sequences, writes `scoring/scores_test.json`. Test inputs are
  copied to a temporary directory and the test answers are unreadable while
  trackers run.
- `scripts/evaluate.sh`: same as the train evaluation, writes `scoring/scores.json`.

The SAM2-based trackers need a GPU (about 15-30 min per tracker for the test
split on one A100).

## Metrics (per sequence over all frames after the first, then averaged over sequences)

- `quality` (primary, coefficient 1.0): average overlap. Per-frame mask IoU with
  the ground truth; a frame without the target counts 1 if the prediction is
  empty and 0 otherwise.
- `robustness` (0.5): fraction of target-present frames that are tracked,
  i.e. IoU >= 0.1 (the VOT failure threshold).
- `accuracy` (0.25): mean IoU over the tracked frames.

All three are higher-is-better and lie in [0, 1].

## Failures

A tracker whose manifest is invalid, whose declared weights are missing or over
the budget, whose command exits non-zero or runs past the time limit, that
changes its inputs, or that leaves any frame without a valid mask (missing
file, wrong size, symlink) gets the worst value (0) for every metric. Other
trackers are still scored. On the hidden test, a tracker that changes the
evaluator's directory (`eval/test/`, e.g. its permissions) while running is
failed, and the trackers after it in that run are not evaluated (they could
read whatever it exposed) and also get the worst values.

The score file is rewritten after every tracker; trackers not evaluated yet are
listed as failed with worst values, and `metadata.complete` becomes `true` only
when the run finished. Each tracker's status, measured parameter count and
runtime are recorded under `status` in the score files; only `results` is
ranked.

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

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 45m | **GPU**: 2.8h
- **Jobs**: 6 total (5 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
