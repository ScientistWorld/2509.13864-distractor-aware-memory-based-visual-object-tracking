# Progress

## What Works

- The authors' DAM4SAM repository is vendored under `method/DAM4SAM`.
- The SAM2.1-Tiny checkpoint is present locally under `method/DAM4SAM/checkpoints/` and reproducible via `scripts/download.sh`.
- `data/generate_synthetic_distractor.py` creates a deterministic target-and-distractor tracking fixture.
- `method/run_tracker.py` runs upstream DAM4SAM or a no-DRM ablation and writes masks plus `run.json`.
- `eval/evaluate_masks.py` evaluates saved masks without importing `method/`.
- Audit on 2026-05-26 19:10 confirmed `python validate.py --compare` passes, removed generated job logs, trajectory files, and CUDA cache entries from the git index, and clarified the briefing with the exact DAM update thresholds and ablation-baseline scope.

## Results

- Final verification on 2026-05-26 18:49 passed after refreshing `scoring/scores.json` with the full metric set:
  - no-DRM ablation: quality 0.748, distractor-phase quality 0.542, accuracy 0.791, robustness 0.944, normalized center error 0.019, area-ratio error 0.229, 39M parameters
  - DAM4SAM: quality 0.797, distractor-phase quality 0.651, accuracy 0.797, robustness 1.000, normalized center error 0.013, area-ratio error 0.194, 39M parameters
- Current turn audit on 2026-05-26 18:46 found that the main `scripts/evaluate.sh` path did not emit all diagnostic and constraint metrics declared in `scoring/reference.json`, although the train/test slice evaluators did. `eval/evaluate_masks.py` now emits `distractor_phase_quality`, `normalized_center_error`, and `area_ratio_error` in addition to quality, accuracy, robustness, and parameter count.
- The SAM2.1-Tiny checkpoint has been downloaded into the portable `data/downloads/sam2/` location used by the tracker path. A GPU test job is being submitted to regenerate the scaled synthetic suite end-to-end from `scripts/reproduce.sh`, rerun all evaluators, and validate with `python validate.py --compare` inside the packaged container.
- CPU validation job `bc08f143-cac` completed successfully after evaluator hardening. It reran `scripts/evaluate.sh` in the container and `python validate.py --compare` passed with the same reproduced metrics:
  - no-DRM ablation: quality 0.748, accuracy 0.791, robustness 0.944, 39M parameters
  - DAM4SAM: quality 0.797, accuracy 0.797, robustness 1.000, 39M parameters
- The hardened evaluation restores `core_claim_plus`: the method improves quality and robustness over the no-DRM ablation across the fixed crossing, occlusion, and scale scenarios while enforcing the fixed SAM2.1-Tiny parameter constraint.
- Second continuation audit on 2026-05-26 17:47 found evaluator trust gaps, so the current milestone is held at `core_claim` until the hardened evaluator is validated in-container.
- Continuation audit on 2026-05-26 17:45 restored `core_claim_plus`: the implementation is the upstream DAM4SAM tracker with the paper's RAM/DRM memory mechanism, evaluation reads saved masks independently of `method/`, and `python validate.py --compare` passes.
- Continuing-agent audit on 2026-05-26 confirmed `python validate.py --compare` passes and that saved run artifacts exist for all three synthetic scenarios (`crossing`, `occlusion`, and `scale`) for both DAM4SAM and the no-DRM ablation.
- Job `16fb20a9-c06` completed successfully after the audit fixes:
  - no-DRM ablation: quality 0.748, accuracy 0.791, robustness 0.944, 39M parameters
  - DAM4SAM: quality 0.797, accuracy 0.797, robustness 1.000, 39M parameters
  - `scripts/reproduce.sh` regenerated run artifacts under `method/runs/synthetic_suite`, and `python validate.py --compare` passed.
- Job `7252e2c9-f0c` reached DAM4SAM tracker initialization but failed before the first prediction because setup downgraded NumPy from the PyTorch base image's 2.1.2 build to 1.26.4. PyTorch then raised `TypeError: expected np.ndarray (got numpy.ndarray)` in `torch.from_numpy`.
- Job `2b2e13c5-284` completed successfully:
  - no-DRM ablation: quality 0.645, accuracy 0.774, robustness 0.833, 39M parameters
  - DAM4SAM: quality 0.793, accuracy 0.793, robustness 1.000, 39M parameters
- This supports the core claim on the current scaled fixture: distractor-aware memory improves robustness and quality without increasing parameter count.
- Job `f25e7a5d-3d2` completed the expanded three-scenario suite:
  - no-DRM ablation: quality 0.748, accuracy 0.791, robustness 0.944, 39M parameters
  - DAM4SAM: quality 0.797, accuracy 0.797, robustness 1.000, 39M parameters
- This supports `core_claim_plus` on crossing, occlusion, and scale-change distractor scenarios.

## Remaining

- Higher milestones would require evaluating on a real DiDi/VOTS subset or reproducing additional paper tables beyond the scaled synthetic benchmark.
- The lowest-risk next expansion is a SAM2.1-S version of the same synthetic suite, but it requires adding the small checkpoint download/configuration and per-run parameter counting before it would provide new evidence.
- The canonical DiDi download was verified on 2026-05-26: `https://go.vicos.si/didi` redirects to Zenodo record `14236144` file `didi.zip`, about 26.2 GiB by HTTP `Content-Length`.

## Issues

- Final verification fixed method leakage in `scoring/CONSTRAINTS.md`, `scoring/DIRECTION.md`, `scoring/TARGETS.md`, and the synthetic data generator docstring so from-scratch agents see a method-safe task description.
- Local login-node Python is missing `numpy`, so the updated evaluator could not be rerun outside the container. The submitted GPU test job validates it in the reproducible container environment declared by `environment/setup.sh`.
- Fixed and validated after job `bc08f143-cac`: hardened evaluation no longer trusts arbitrary `run.json` sequence paths or method-reported parameter counts.
- Second continuation audit found that `eval/evaluate_masks.py` trusted `run.json` for the ground-truth sequence and parameter count. Fixed by restricting evaluation to the fixed synthetic benchmark manifests, requiring all three scenarios per scored method, requiring `tracker_name == "sam21pp-T"`, and reporting the fixed 39M parameter count from the benchmark contract rather than from method outputs. A CPU validation job is being submitted to rerun evaluation in the container.
- Job `aaa52d31-d99` failed before tracker initialization because the gitignored SAM2.1-Tiny checkpoint was missing from `method/DAM4SAM/checkpoints/` on the submitted workspace. Fixed by running `scripts/download.sh` on the internet-enabled node and adding a preflight check in `scripts/run.sh`.
- Continuing-agent audit found that `scoring/scores.json` existed but the corresponding `method/runs/synthetic_suite` run artifacts were absent, so `scripts/evaluate.sh` could not be rerun standalone from saved outputs. The next submitted job regenerates those artifacts through `scripts/reproduce.sh`.
- Continuing-agent audit found that `eval/evaluate_masks.py` was too tightly keyed to DAM4SAM-specific `variant` names. Fixed by making `run.json` carry a general `method_name` and making the evaluator fall back to legacy variant names only for old artifacts.
- The full DiDi benchmark archive is approximately 26 GiB, so the first job uses a lightweight deterministic fixture to validate the method and environment before downloading/running larger data.
- Fixed after job `7252e2c9-f0c`: the container setup now pins `numpy==2.1.2`, matching the PyTorch 2.5.1 CUDA base image.
- Job `2b2e13c5-284` emitted SAM2 extension warnings for `_C.so`; SAM2 falls back without mask-hole postprocessing and the run completes. This should be revisited before larger benchmark claims, but it does not block the current smoke-test evidence.
- The job result for `f25e7a5d-3d2` updated artifacts and scores, but stdout/stderr files were not present under the local `jobs/f25e7a5d-3d2` directory when inspected. Validation and scores were checked from workspace artifacts.

## Deviations from Paper

- Paper setting: full VOTS/DiDi and other tracking benchmarks with SAM2.1-L as the main model.
- Current reproduction setting: a synthetic distractor fixture and SAM2.1-Tiny for the first smoke test.
- Reason: establish a runnable, non-heavy implementation path within one GPU test job before scaling data and model size.
- Algorithm: unchanged for the proposed method; the runner calls the authors' DAM4SAM tracker and preserves its RAM/DRM memory procedure.
