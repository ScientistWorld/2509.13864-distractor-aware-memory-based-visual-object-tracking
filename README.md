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

At each frame, SAM2 proposes multiple masks. DAM4SAM compares the selected mask with alternative mask hypotheses to detect potential distractor divergence. If the prediction is reliable, based on predicted IoU and recent mask area consistency, the frame can be added as a DRM anchor. Future tracking uses the additional DRM memory to reduce identity switches under distractors.

This reproduction vendors the authors' public implementation in `method/DAM4SAM` and runs the tiny SAM2.1 configuration on a scaled fixture.

---

# Evaluation

The paper reports VOTS-style tracking metrics:

- `quality`: average mask overlap over the sequence.
- `accuracy`: average overlap over frames where the tracker is considered active.
- `robustness`: fraction of frames with nonzero overlap.
- `param_count_M`: model parameter count in millions, included as a constraint because the method is intended to improve tracking without training a larger model.

The current executable benchmark uses deterministic synthetic distractor scenarios for a scaled reproduction. It scores submitted run artifacts with the same mask-overlap metrics through `scripts/evaluate.sh`.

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


---

# Reproduction Milestones

**Current: core_claim**

## Stop Justification
- Completed at milestone `core_claim`.
