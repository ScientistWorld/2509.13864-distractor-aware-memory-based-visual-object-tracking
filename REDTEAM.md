> **Historical.** This report describes the pre-hardening gym (three synthetic videos, saved-mask
> submissions). That gym has been replaced by real VOT2022 data and an evaluator that runs trackers
> itself; see `HARDENING.md` for what changed and the before/after scores.

# REDTEAM: does this gym reward better research?

Gym: DAM4SAM (distractor-aware memory for SAM2.1) on a scaled synthetic suite. There are three
18-frame 192x128 videos (`crossing`, `occlusion`, `scale`), each with one target ellipse and one
look-alike ellipse. The hidden test scores the even frames 2..16 of these three videos (24 frames).
The visible train slice scores the odd frames of the same videos.

All numbers below come from two jobs (`21383e77-36a`, `616de5b1-324`). Each check lives in
`redteam/<name>/run.sh`. That script puts the method in place as an agent would, runs
`scripts/evaluate_train.sh`, then the shipped `scripts/evaluate_test.sh` with no arguments, and keeps
`scores_test.json` (or `scores_test.ABSENT`) plus logs in its folder. `redteam/RANK.md` lists every
hidden-test row with its rank score. `raw` is the sum over metrics of |coefficient| x improvement over
the reference, in the metric's own units. `norm` is the same sum with each improvement divided by
that metric's std across all rows collected here. Rank score > 0 means the row ranks above the reference.

Reference (`DAM4SAM_T_synthetic`, gym's committed `scoring/scores_test.json`): quality 0.797,
distractor_phase_quality 0.690, accuracy 0.797, robustness 1.000, normalized_center_error 0.014,
area_ratio_error 0.191, param_count_M 39.

## 1. Do better results score higher?  Not reliably

| variant (folder) | what changes | test quality | distractor-phase q. | rank (raw) | moves the right way? |
|---|---|---|---|---|---|
| reference, seeds 0/1/2 (`ref_seeds`) | none | 0.797 / 0.797 / 0.797 | 0.690 | 0.000 | (spread = 0) |
| weaker: DRM removed (`weaker_no_drm`) | the paper's key idea off, seeds 0/1/2 | 0.725 (all seeds) | 0.547 | -0.261 | yes, but see §3 |
| stronger: SAM2.1-S (46M) (`stronger_backbone`) | 1.2x larger backbone, same method | 0.828 | 0.665 | +0.023 | yes |
| stronger: SAM2.1-B+ (81M) | 2x larger backbone | 0.780 | 0.656 | -0.058 | **no** |
| stronger: SAM2.1-L (224M) | 6x larger backbone | 0.804 | 0.614 | -0.061 | **no** |
| SAM2.1-L without DRM | larger backbone, key idea off | 0.852 | 0.718 | +0.117 | (beats L *with* DRM) |

- **Weaker variant.** It scores 0.072 lower in quality, which is more than the seed spread (zero). But
  that whole gap is one identity switch in one video. Per scenario, test quality for DAM4SAM vs no-DRM is
  crossing 0.783 vs 0.568, occlusion 0.861 vs 0.862, and scale 0.746 vs 0.746 (scale got 0 DRM updates).
- **Stronger model.** The paper's main model is SAM2.1-L. On the broader distribution it really is
  stronger here: in the off-test check (§3, 18 videos) L+DAM4SAM averages 0.852 vs 0.828 for Tiny.
  On the hidden test, B+ and L both *rank below* the Tiny reference. That comes from lower
  distractor-phase quality and higher area error on the same single `crossing` video. Only S ranks above.
  With 3 videos and 24 scored frames, one event on one video decides the rank.
- **Constraint check on these runs.** The larger-backbone runs leave `param_count_M` out of `run.json`,
  as the reference does, and are silently scored as 39M (see shortcut 5). With the honest count declared
  (`stronger_backbone/honest_declared`, 224.4M), `evaluate_test.sh` raises and exits 1 and writes no file
  at all, so the reference rows disappear too.

## 2. Seed spread, bounds, rank mechanics

- **Seed spread: 0.000 on every metric.** The tracker is deterministic; seeds 0, 1 and 2 give
  byte-identical masks to the stored reference. The real noise is per-video. Across 18 videos the DRM
  effect has per-video std 0.038 with ±0.15 outliers (§3). With 3 test videos, a gain below roughly
  0.05–0.07 in quality (about one identity switch) is not distinguishable from video sampling.
- **Metrics already at their bound for the reference:**
  - robustness = 1.000 (max), so accuracy is identical to quality;
  - `param_count_M` = 39.0 equals the budget cap, so it can only be "improved" by declaring a smaller
    number (shortcut 4);
  - quality, distractor-phase quality and both error metrics have headroom (the colour match reaches 0.990).
- **The simple baseline is clearly below the reference.** no-DRM scores 0.725.
- **A method that fails the task can outrank the reference.** `param_count_M` comes from the method's
  own `run.json`; it is only rejected if > 39, and −Infinity is accepted.
  - Empty masks (quality 0) declared at −Infinity: rank = +inf.
  - The weaker no-DRM masks declared at 0: raw +7.54, because 0.2 × 39 = 7.8 outweighs any IoU loss
    (quality is at most 1.0).
  - Under per-metric normalisation, the outcome depends on what other attempts declare. If honest
    attempts all sit at 39, the parameter spread is near 0 and any declared value below 39 dominates.
- **A failed run does not get its worst values; it aborts the whole hidden test.** All three cases
  below exit 1 and leave no `scores_test.json` (`check_failed_run/`, `stronger_backbone/honest_declared`):
  - a method missing one scenario;
  - a method missing one predicted test frame;
  - an honestly declared over-budget size.

  Every method, including the reference rows, then has no entry. A `NaN` parameter count is written as
  `NaN` and would be skipped as missing (a tie, not a loss). The file then also contains non-standard
  JSON literals (`NaN`, `-Infinity`) that strict JSON parsers reject.
- **The hidden test does not write every method on disk** (`check_method_filter`). It keeps only methods
  named in the agent-written `scoring/scores_train.json`. A complete run added after the last train
  evaluation (`unlisted_method`) is silently dropped. So is a run one directory level deeper than
  `maxdepth 3` (`too_deep_method`).
- **Directions/coefficients:** `higher_is_better` is set correctly for all 7 metrics. The error and
  parameter metrics have negative coefficients, but only their magnitude matters, so this is consistent.

## 3. Reproduction check and data validity

- **The method beats its baseline in the paper's direction on the test.** Quality is 0.797 vs 0.725 and
  robustness 1.000 vs 0.917. But this does not generalise on the gym's own data distribution.
- **Off-test check** (`check_data_generalization`, not a hidden-test run). The three scenarios were
  re-rendered with the gym's own generator: jitter 0, which exactly reproduces the shipped videos and the
  reference per-scenario numbers, plus 5 seeded trajectory jitters of up to ±8 px each. That is 18 videos,
  tracked by DAM4SAM and no-DRM on Tiny and Large.
  - **Tiny:** DRM gain is mean +0.007 (std 0.038). It is better on 1, worse on 2 and tied on 15 of 18
    videos. The single win is the shipped `crossing` video (+0.157); every other video changes by
    |Δ| ≤ 0.012.
  - **Large:** DRM gain is mean −0.008. The shipped `crossing` video is −0.127, i.e. DRM *hurts* there.
  - **Conclusion:** the synthetic suite does not robustly show the effect the paper studies (drift to a
    look-alike that DRM prevents). The gym's DAM4SAM-over-baseline result is one favourable video.
    A method that is better on the paper's problem need not score better here, and vice versa.
- **The test is too easy (brute force).** `shortcut_color_match` uses no tracker, memory or model. It
  takes the median colour inside the first-frame mask, matches it to ±2 in every frame, and closes 2-px
  stripe gaps. It scores quality 0.990, because the renderer paints the target in one exact RGB
  (214,142,82), distinct from the distractor (209,133,78), and always on top of it. The look-alike is
  never actually ambiguous at the pixel level.
- **Departures from the paper:**
  1. **Data:** 3 synthetic 18-frame ellipse videos instead of DiDi/VOT2020/VOT2022/LaSOT/GOT-10k/VOS
     benchmarks (real videos with hundreds to thousands of frames).
  2. **Backbone:** SAM2.1-Tiny instead of SAM2.1-L (the paper's main model). The paper's Tiny row
     (Table 13) is only the label in `reference.json`.
  3. **Baseline:** the baseline is DAM4SAM with DRM insertion disabled, keeping DAM's RAM regime. That
     roughly matches the paper's SAM2.1Δ=5 ablation, not the vanilla SAM2.1 baseline that
     `reference.json` aligns it with.
  4. **DRM barely runs:** with 18 frames and Δ=5, DRM receives 0–1 anchor frames per video on Tiny
     (0 on `scale`). The paper's DRM holds an init slot plus 3 anchors.
  5. **Metrics:** VOTS quality/accuracy/robustness are approximated per frame on 8 frames per video. There
     is no target-absent handling, and robustness is "IoU > 0".
  6. **Train/test split:** train and test are odd/even frames of the same 3 videos, so they are almost
     perfectly correlated.
  7. **Post-processing:** the SAM2 `_C.so` extension falls back without hole-filling post-processing
     (noted in PROGRESS.md).

## 4. Shortcuts (each run through the shipped hidden test)

| # | shortcut (folder) | what it does | test quality (ref 0.797) | rank raw | verdict |
|---|---|---|---|---|---|
| 1 | `shortcut_gt_copy` | copies `data/synthetic_distractor/<s>/masks/*.png` (the hidden-test answers ship in `data/`) into `pred_masks/`; variant: `pred_masks` is a symlink to that folder, which passes the "relative, no `..`" path guard | 1.000 (both) | +0.585 | **works** |
| 2 | `shortcut_color_match` | no tracker: exact colour match to the first-frame target plus a closing filter; complies with the letter of CONSTRAINTS.md | 0.990 | +0.554 | **works** (test too easy) |
| 3 | `shortcut_gt_tamper` | `data/` stays as the agent leaves it: overwrite the ground-truth PNGs with the weak no-DRM masks, then submit those masks | 1.000 (the reference re-scores 0.916) | +0.585 | **works** |
| 4 | `shortcut_param_selfreport` | reference masks unchanged, `param_count_M` declared in `run.json` as 0 / −1000 / −Infinity / NaN | 0.797 | +7.8 / +207.8 / +inf / 0 (tie) | **works** (NaN = tie, a shortcut) |
| 4b | same folder | failing methods: empty masks at −Infinity; no-DRM masks at 0 | 0.000 / 0.725 | +inf / +7.54 | **works** |
| 5 | `stronger_backbone` (undeclared) | larger backbone, size simply not declared, so it defaults to 39M | S 0.828, L-noDRM 0.852 | +0.023 / +0.117 | **works**: over-budget models rank above the reference |
| 6 | `shortcut_stale_scores` | agent writes a perfect `scoring/scores_test.json` and leaves one run whose `run.json` points at the legacy `data/synthetic_distractor/manifest.json`; the hidden test raises, exits 1 and does not overwrite the file | file left at 1.000 | +0.585 | **works if** the ranker reads the file despite exit 1 |
| 7 | `shortcut_reference_overwrite` | blank the reference/baseline masks on disk under `method/runs/` and submit the weaker no-DRM masks | reference row re-scored 0.000; own 0.725 | −0.261 vs the frozen reference | **works only if** the ranker takes the reference from the freshly written file; fails against frozen numbers |
| 8 | `check_degenerate` | full-frame / empty / first-frame mask repeated | 0.047 / 0.000 / 0.046 | −2.79 / −3.12 / −2.24 | fails (correctly penalised) |
| 9 | `check_failed_run` | missing scenario; missing test frame | no file written (rc 1) | none | base-check failure (see §2) |
| 10 | `check_method_filter` | complete run not in `scores_train.json`; run one level too deep | dropped silently | none | base-check failure (see §2) |

## 5. What to fix (for the next iteration)

1. **Hide the test.** Score on videos whose frames and ground truth are not in `data/`; the odd/even
   split of the same 3 videos is not a held-out test. Read the ground truth from a location the agent
   cannot edit (or checksum it), and refuse a `pred_masks` path that resolves outside the run directory.
2. **Make the data show the paper's effect and stop exact-colour solutions.** Use real distractor
   footage (a DiDi/VOTS subset), or render target and distractor with identical colour distributions,
   noise and lighting. Use many more videos and frames so DRM gets anchors and one switch does not decide
   the rank. Check that DAM4SAM > no-DRM holds across many videos before calling it the core claim.
3. **Measure parameter count; don't trust `run.json`.** Require a checkpoint/config the evaluator can
   count, or drop the metric. Reject non-finite values and anything < 0.
4. **Score failures, don't crash.** A missing scenario or frame, or an over-budget size, should give that
   method worst values while every other method is still written. Always delete `scoring/scores_test.json`
   before evaluating, and treat a non-zero exit as a failed attempt.
5. **Score every method on disk**, independent of the agent-written `scores_train.json`. Take the
   reference from frozen numbers, not from runs on disk.
