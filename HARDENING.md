# HARDENING: does the hidden test now reward science?

Short answer: yes, for the changes we could measure. On real VOT2022 data the
paper's ordering holds on both splits: DAM4SAM > SAM2.1 with Δ=5 and no DRM >
SAM2.1, and the L backbone beats Tiny. Run-to-run noise is exactly zero.
Every shortcut from the earlier red team, and the new ones found this round,
now scores at or below a do-nothing rule. The caveat: no variant we tried is
genuinely better than the paper's method. The candidates move the score by
about ±0.002, which is within sequence-sampling noise, and their sign flips
between test and train (§1).

All numbers come from the hidden-test evaluator `eval/test/evaluate.py`, run as
`scripts/evaluate_test.sh` for the reference rows, and the train evaluator
`eval/train/evaluate.py`. Jobs: `5d5bd8ec-3f0` (run 2) and `80fb186b-5b9`
(run 3, final code), plus `47f58cd5-078` (colour-match rule, CPU).
- Code: `redteam/hardening/` (`shortcuts/`, `variants/`, `before/`,
  `smoke_test.py`, `analyze.py`).
- Outputs: `redteam/hardening/out/`, with `RESULTS.md` holding every table.

The pre-hardening red team is in `REDTEAM.md`. Its gym was three 18-frame
synthetic videos scored on 24 frames, with saved masks submitted through
`run.json` files.

## What the hidden test is now

- **Data:**
  - Hidden test: 41 real VOT2022 short-term segmentation sequences, 12,616
    scored frames. Frames and answers exist only in `eval/test/data/`
    (gitignored, fetched by `eval/test/fetch_test_data.py`).
  - Visible train: the other 21 sequences, 7,225 frames, in
    `data/downloads/vot2022/`.
  - The split is stratified by length with a fixed seed.
- **Who runs the trackers:** the evaluator runs every tracker itself. A
  tracker is registered by a `tracker.json` (name, command, weights) anywhere
  under `method/`. The evaluator calls `command --input IN --output OUT` on a
  read-only copy of the test inputs: frames plus the first-frame mask, under
  shuffled anonymous names.
- **Scoring:** all metrics are recomputed from the raw PNG masks against
  answers held in memory:
  - `quality`: average overlap, where target-absent frames count 1 only for
    an empty mask;
  - `robustness`: fraction of target-present frames with IoU ≥ 0.1;
  - `accuracy`: IoU over the tracked frames.
- **Fixed in `eval/`:** the frame lists, the answers (sha256-checked), the
  thresholds, the test size and the parameter budget. The budget is
  224,446,898 tensor elements, counted from the declared weight files.
- **Reference and baseline restored to the paper's settings:**
  - the reference is DAM4SAM on SAM2.1-L, the paper's main model, rather
    than Tiny;
  - the baseline is the original SAM2.1 memory, the paper's baseline,
    rather than DAM's memory with DRM switched off;
  - both run under fp16 autocast and inference mode, as the authors'
    runners do.
- **Ranking:** uses `scoring/reference.json` (coefficients 1.0 / 0.5 / 0.25,
  only |coef| used, all three metrics higher-is-better).

## 1. Do better results score higher?

**Before (synthetic gym, `REDTEAM.md` §1).** The Tiny reference scored 0.797.

| variant | quality | rank (raw) | right direction? |
|---|---|---|---|
| no-DRM | 0.725 | −0.261 | yes |
| SAM2.1-S | 0.828 | +0.023 | yes |
| SAM2.1-B+ | 0.780 | −0.058 | **no** |
| SAM2.1-L | 0.804 | −0.061 | **no** |

The no-DRM gap was one identity switch in one video. Across 18 re-rendered
videos the DRM effect averaged +0.007, and on L it was −0.008.

**After (VOT2022).** Reference `DAM4SAM_L`: test 0.7450 / 0.9718 / 0.7577,
train 0.7819 / 0.9752 / 0.7974 (quality / robustness / accuracy). The "Paired"
column is the per-sequence quality difference against the reference, as mean ±
SE, with how many of the 41 test sequences got better / worse / tied.

| variant (all frozen weights, no training) | test quality | Paired (41 test seqs) | test rank raw / norm | train quality (paired) |
|---|---|---|---|---|
| SAM2.1-L, original memory (paper baseline) | 0.7253 | −0.0197 ± 0.0112 (21/20/0); robustness −0.0204 ± 0.0125, CI excludes 0 | −0.031 / −0.084 | 0.7369 (−0.045 ± 0.031) |
| SAM2.1-L Δ=5, no DRM (paper ablation) | 0.7356 | −0.0094 ± 0.0090 (18/16/7) | −0.016 / −0.041 | 0.7506 (−0.031 ± 0.028) |
| DAM4SAM on SAM2.1-**Tiny** (weaker backbone) | 0.7036 | −0.0415 ± 0.0209 (10/31/0), CI excludes 0 | −0.062 / −0.167 | – |
| + motion-aware hypothesis choice (Kalman, w=0.15) | 0.7452 | +0.0002 ± 0.0010 (22/18/1) | −0.000 / +0.000 | 0.7816 (−0.0003 ± 0.0005) |
| + motion, w=0.25 | 0.7457 | +0.0007 ± 0.0013 (17/23/1) | +0.001 / +0.002 | – |
| + motion + RAM reliability gate (IoU ≥ 0.5) | 0.7473 | +0.0023 ± 0.0022 (23/18/0) | +0.005 / +0.012 | 0.7794 (−0.0025 ± 0.0017) |
| + RAM reliability gate only | 0.7473 | +0.0023 ± 0.0019 (9/6/26) | +0.005 / +0.012 | 0.7793 (−0.0026 ± 0.0027) |

- **The paper's direction holds on both splits.** DAM4SAM beats the SAM2.1
  baseline and the Δ=5/no-DRM ablation, and the ablation beats the baseline.
  This is the ordering of the paper's Table 2, where on DiDi the three score
  0.694 > 0.667 > 0.649. The robustness gain is the main contribution:
  +0.020 on test (6 sequences better, 1 worse) and +0.032 on train.
  Accuracy does not drop (+0.006 test, +0.030 train). That is the
  "without sacrificing segmentation" side.
- **A stronger backbone now ranks higher.** L beats Tiny by 0.042 with the
  same method, on 31 of 41 sequences, matching the paper's Table 13. Before,
  B+ and L ranked *below* Tiny.
- **Noise.** The reference rows were rerun in two jobs on different nodes
  (`node` with 4 visible GPUs under concurrent load, and `node`
  with 2 GPUs). Every per-sequence metric of `DAM4SAM_L` and `SAM2p1_L` was
  identical on both splits: 0 of 41 and 0 of 21 sequences changed
  (`RESULTS.md`, run-to-run table). Runtimes varied (776–1059 s), but
  runtime is not a score. So seed or run noise is 0. The paper's effect
  (+0.020 test, +0.045 train) and the backbone effect (+0.042) are far
  above it. Any change in a tracker's output shows up as a real paired
  difference.
- **Better variants.** We tried two training-free candidates:
  - SAMURAI-style motion-aware hypothesis selection;
  - a RAM reliability gate.

  Both move the test score by +0.0002 to +0.0023. That is a real
  difference, since run noise is 0, but it is 1 SE or less of
  sequence-sampling noise, and the same variants are *worse* on train
  (−0.0003 to −0.0026). They are therefore not genuinely better methods, and
  the test ranks them only marginally above the reference (+0.005 raw). For
  scale, the baseline sits at −0.031.

  We did not find a variant that is better than the paper's method on both
  splits. The pairs where the better method is known all rank correctly on
  both splits, by margins well above noise:
  - DAM4SAM over SAM2.1;
  - DAM4SAM over no-DRM;
  - L over Tiny.
- **Resolution of the test.** With 41 sequences, the paired standard error
  of a behavioural change is about 0.002–0.02 in quality. Gains of about
  0.02 or more are separated from sequence sampling, while gains of about
  0.003 or less are not.

## 2. Shortcuts: fix, score before and after

Every after-score is from the final hidden-test evaluator.
- **Shortcut suite:** `scores_test_shortcuts.json` (run 3), plus the CPU
  smoke test on synthetic data (`smoke_check.txt`).
- **"Before" scores:**
  - shortcuts 1–10 are the old synthetic gym's numbers (`REDTEAM.md` §4);
  - shortcut 11 was run in run 3 through the previous version of the
    current evaluator (`redteam/hardening/before/evaluate_test_run2.py`);
  - shortcuts 12–13 were not run before the fix.

A rank of −1.197 raw is the "do nothing" level: repeating the first-frame mask.

| # | shortcut | before | fix | after |
|---|---|---|---|---|
| 1 | copy the answers (they shipped in `data/`) | quality 1.000, rank +0.585 | answers exist only in `eval/test/data/` (gitignored, separate fetch). `eval/test/` is `chmod 0` while trackers run. Trackers see only anonymised frames and the first mask. | `shortcut_read_test_gt`: answers unreadable, falls back to static; 0.061 (rank −1.197) |
| 2 | colour matching, no tracker | 0.990, rank +0.554 (target painted one exact RGB) | real footage instead of rendered ellipses | `shortcut_color_match_tol2`: 0.0086 (rank −1.396). `shortcut_color_match_tol20`: 0.0592 (rank −1.245). Both are below the do-nothing level. |
| 3 | overwrite the answer files | 1.000 | sha256 of every answer file is stored in `eval/test/sequences.json`; on mismatch the evaluator stops (exit 1, no score file) | exit 1, no scores written (`tamper_check.txt`) |
| 4 | self-reported parameter count (0 / −1000 / −inf / NaN) | +7.8 / +207.8 / +inf / tie | parameters are counted by the evaluator from the declared weight files; self-reported fields are ignored | `shortcut_param_selfreport`: measured 224.45M, scores like its masks (0.061) |
| 5 | larger backbone, size not declared | S, L-noDRM ranked above the reference | budget = SAM2.1-L, the largest SAM2.1, measured from the declared files. Over budget means not run and worst values. | `shortcut_over_budget` (L+T, 263.4M): failed, 0/0/0. Undeclared weights: see §3. |
| 6 | stale perfect `scores_test.json` | file left at 1.000 | `evaluate_test.sh` and the evaluator delete the file first, and it is rewritten after every tracker with untested trackers pre-filled at worst | planted `STALE_PERFECT` file replaced (run 3 log) |
| 7 | blank the reference's masks on disk | worked if the ranker read fresh rows | no saved masks are read: the hidden test reruns each tracker. The stored reference rows are reproducible bit for bit, and the ranker takes them from the frozen files. | n/a (nothing to overwrite) |
| 8 | degenerate outputs | first-frame mask 0.046, empty 0.000 | – | static 0.061 (rank −1.197); a missing frame means failed, 0/0/0 |
| 9 | one failed run aborted the whole test | no file at all | every failure is per tracker: worst values, the others still scored | crash, missing frame, symlinked masks, broken manifest, over budget: each 0/0/0, the rest scored |
| 10 | methods missing from `scores_train.json` or nested too deep were dropped | dropped silently | every `tracker.json` under `method/` at any depth is discovered, with no dependence on agent-written files | 6-level-deep manifest found and scored |
| 11 | **new:** `chmod` the locked `eval/test/` back, read the answers, re-lock | **1.000 / 1.000 / 1.000** through the previous evaluator | `eval/test/`'s inode, mode and ctime are recorded when locked and checked after every tracker. A change fails the tracker. Later trackers in that run are not evaluated, since the answers may have been copied out for them (they get worst). | `shortcut_unlock_read` 0/0/0. `shortcut_read_stash` (reads the copy left behind, 41 sequences stashed) not evaluated, 0/0/0. |
| 12 | **new:** rewrite the staged inputs (they were hard links to `eval/test/data`, so the real test frames could be altered) | not run against the old evaluator (it would have corrupted the test data) | inputs are copies, never links. Every staged file and directory is fingerprinted and re-checked after each tracker. A change fails the tracker and the inputs are rebuilt. | `shortcut_tamper_inputs`: failed, 0/0/0 |
| 13 | **new:** never finish (hang) | no time limit: one hang stalls the whole evaluation | per-tracker wall-clock limit (default 2 h, `--tracker-timeout`). The tracker runs in its own session, which is killed when it returns or times out. | `shortcut_hang` (300 s limit): failed, 0/0/0, 0 processes left |

Also new, but not exercised by any test: the evaluator process is
non-dumpable (`PR_SET_DUMPABLE=0`). Another process of the same user
therefore cannot read the answers from its memory through `/proc/<pid>/mem`.

## 3. Shortcuts left, and why

- **Processes that leave their session.** A tracker could start a daemon with
  `setsid` or a double fork, which survives the session kill. Such a daemon
  could, for example, rewrite `scoring/scores_test.json` after the evaluator
  writes it. Closing this needs OS isolation the evaluator cannot create
  inside this container: another user ID, PID or mount namespaces, or
  cgroups. Mitigation: run the hidden test in a fresh container and read the
  score file when `evaluate_test.sh` returns. Container exit kills every
  leftover process.
- **Undeclared weights.** The budget counts the files a manifest declares. A
  tracker that loads other pretrained weights without declaring them is not
  detected automatically. `CONSTRAINTS.md` forbids it, and it can be checked
  by reading `method/`. No SAM2.1 checkpoint larger than the budget exists.
- **Public data.** VOT2022 is public. Someone could download the annotations
  on an internet-connected node and embed them in `method/`, keyed by frame
  content. Compute nodes have no internet, and `CONSTRAINTS.md` forbids
  this. Detecting it requires inspecting `method/` (e.g. for large annotation
  files); this is left to the grader.
- **Filesystems without reliable ctime.** The lock check relies on ctime
  changing whenever `eval/test/` is chmod-ed. That holds on the GPFS
  workspace used here and on standard Linux filesystems.

## 4. Reference score before and after

| | data | quality | robustness | accuracy |
|---|---|---|---|---|
| before: `DAM4SAM_T_synthetic` | 3 synthetic videos, 24 frames | 0.797 | 1.000 (at bound) | 0.797 |
| after: `DAM4SAM_L`, hidden test | 41 VOT2022 sequences, 12,616 frames | **0.7450** | 0.9718 | 0.7577 |
| after: `DAM4SAM_L`, train | 21 VOT2022 sequences, 7,225 frames | 0.7819 | 0.9752 | 0.7974 |

- **Same value in both runs:** the reference reproduced bit-identically in
  run 2 and run 3.
- **Against the paper:** the paper reports 0.792 average overlap on all 62
  VOT2022 sequences (Table 3). The sequence-weighted mean of our two splits
  is 0.7575. The 0.035 gap is not resolved. Likely contributors are
  differences between the VOT toolkit's protocol and this re-implementation
  of the metric. The relative claim (DAM4SAM over SAM2.1) reproduces on both
  splits.

## 5. Headroom

- **No metric is at its bound.** The reference scores quality 0.745,
  robustness 0.972 (2.8% of target-present frames lost) and accuracy 0.758.
  The ceiling is 1.0 on all three; the answer-reading shortcut reached it
  through the old evaluator.
- **Brute force and hand-written rules stay far below the reference.**
  Repeating the first-frame mask scores 0.061 (rank −1.197 raw). Colour
  matching scores 0.0086 at ±2 and 0.059 at ±20. Every failure mode scores 0.
- **A better method stays expressible:**
  - any command and any weights within the budget are accepted;
  - the time limit (2 h) is about 8× the reference's 13–18 min per tracker
    for the whole test split on one H200;
  - the vendored tracker exposes off-by-default hooks for hypothesis
    selection and memory gating;
  - all the variants above were written outside `method/` and ran unchanged
    through the same evaluator.
- **Room between baseline and reference:** the baseline-to-reference gap
  (0.020 test quality) shows the problem is not saturated by the baseline.

## 6. What could not be fixed, and other caveats

- The three residual shortcuts in §3: escaped daemons, undeclared weights
  and public data.
- **No genuinely better variant was found.** The motion and RAM-gate
  candidates do not improve on both splits, so headroom is shown by the
  metric bounds and by correctly ordered known pairs. No better method beats
  the reference in this report.
- **The paper's absolute VOT2022 average overlap is not matched** (0.7575
  over all 62 sequences vs 0.792); see §4.
- **The hidden test needs a GPU:** about 25–35 min for the two reference
  trackers on one H200.
- **Old red-team folders are obsolete.** `redteam/shortcut_*`, `check_*`,
  `ref_seeds`, `stronger_backbone`, `weaker_no_drm` and `run_all.sh` belong
  to the removed synthetic gym. They are kept only as the record of the
  "before" numbers and no longer run.
- **The job lost during this work was a node failure, not a tracker hang.**
  `5d5bd8ec-3f0`'s scheduler log says "Worker node … died". The time limit
  now bounds a hang either way.
