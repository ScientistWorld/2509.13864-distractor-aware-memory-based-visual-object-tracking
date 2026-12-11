# Overview

This workspace reproduces "Distractor-Aware Memory-Based Visual Object
Tracking" (DAM4SAM, arXiv 2509.13864) and packages it as a research gym. The
paper proposes a training-free memory structure and update rule for SAM2.1
trackers. It reduces drift to look-alike objects and improves re-detection
without changing model size.

The gym runs trackers on real VOT2022 short-term segmentation sequences:
- 21 visible train sequences (7,225 scored frames);
- 41 hidden test sequences (12,616 scored frames).

The reference is DAM4SAM on SAM2.1 Hiera-L, the paper's main model. The
paper's SAM2.1 baseline, with the original memory, is registered alongside it.

Milestone: `core_claim_plus`.

---

# Problem

Single-object tracking by segmentation. The tracker gets the first frame and
the target's mask, then outputs the target mask in every later frame,
causally. The hard cases are look-alike distractors, occlusion and target
re-entry. See `briefing/problem.md`.

# Method

DAM4SAM splits SAM2.1's 7-frame memory into two parts:
- **RAM**, the recent appearance memory: 3 slots updated every Δ=5 frames
  plus the latest frame, skipping empty masks, with temporal encoding.
- **DRM**, the distractor-resolving memory: the init frame plus 3 anchors,
  without temporal encoding.

A frame becomes an anchor when an alternative SAM hypothesis diverges from the
selected one (θ_anc = 0.7) while tracking is reliable (θ_IoU = 0.8, θ_area =
0.2 over N_M = 10, Δ = 5). See `briefing/method.md`.

The authors' code is vendored in `method/DAM4SAM/`. The gym entry point is
`method/track.py` (fp16 autocast and inference mode, as in the authors'
runners). Registered trackers:
- `method/trackers/dam4sam_l/tracker.json`: `DAM4SAM_L`, the reference.
- `method/trackers/sam21_l/tracker.json`: `SAM2p1_L`, the original SAM2.1
  memory (init frame + 6 most recent frames).

# Evaluation

See `briefing/evaluation.md` for the full contract. In short:
- **Discovery:** every `tracker.json` under `method/` is run by the evaluator.
- **Inputs:** the command gets `--input IN --output OUT`, where IN is a
  read-only copy of the frames and the first-frame mask.
- **Outputs:** the tracker writes one PNG mask per later frame.
- **Metrics,** per sequence then averaged:
  - `quality`: average overlap, with absent-target frames handled;
  - `robustness`: fraction of target-present frames with IoU ≥ 0.1;
  - `accuracy`: IoU on tracked frames.
- **Limits:** the parameter budget is 224,446,898 tensor elements, counted
  from the declared weight files. Each tracker has a wall-clock limit (2 h
  by default) and its session is killed afterwards.
- **Failures:** a tracker over budget, crashing, over time, writing
  incomplete masks, or touching its inputs or `eval/test/` gets the worst
  values.
- **Scripts:** `scripts/evaluate_train.sh` writes `scoring/scores_train.json`;
  `scripts/evaluate_test.sh` (hidden test, no arguments) writes
  `scoring/scores_test.json`.

# Results (reproduced bit-identically in two jobs)

| split | tracker | quality | robustness | accuracy |
|---|---|---|---|---|
| test (41) | DAM4SAM_L | 0.7450 | 0.9718 | 0.7577 |
| test (41) | SAM2p1_L | 0.7253 | 0.9514 | 0.7519 |
| train (21) | DAM4SAM_L | 0.7819 | 0.9752 | 0.7974 |
| train (21) | SAM2p1_L | 0.7369 | 0.9431 | 0.7674 |

- **Paper's claim holds:** DAM4SAM improves robustness and quality over
  SAM2.1 at the same parameter count, without losing accuracy.
- **Ablations order as in the paper:** SAM2.1 with Δ=5 and no DRM sits in
  between (test 0.7356, train 0.7506), and the Tiny backbone is lower (test
  0.7036).
- **Absolute value below the paper:** the paper's VOT2022 average overlap is
  0.792 on all 62 sequences, against 0.7575 for our split-weighted mean.
- **Hardening:** checks, shortcuts and variants are in `HARDENING.md` and
  `redteam/hardening/`.

# Deviations from the paper

- **Evaluation:** VOT2022 is evaluated with a re-implementation of the
  unsupervised average-overlap protocol, not the VOT toolkit. Only the
  unsupervised experiment is run; DiDi, LaSOT, GOT-10k and the other
  benchmarks are not.
- **Split:** the 62 sequences are split into a visible train set and a
  hidden test set so the gym can rank new methods.
- **Hole filling:** in the vendored code, `fill_holes_in_mask_scores` returns
  its input unchanged, so hole filling is a no-op, as in upstream.
