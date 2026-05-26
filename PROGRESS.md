# Progress

## What Works

- The authors' DAM4SAM repository is vendored under `method/DAM4SAM`.
- The SAM2.1-Tiny checkpoint is present locally under `method/DAM4SAM/checkpoints/` and reproducible via `scripts/download.sh`.
- `data/generate_synthetic_distractor.py` creates a deterministic target-and-distractor tracking fixture.
- `method/run_tracker.py` runs upstream DAM4SAM or a no-DRM ablation and writes masks plus `run.json`.
- `eval/evaluate_masks.py` evaluates saved masks without importing `method/`.

## Results

- No completed compute-node results yet. The next submitted job runs the smoke-test reproduction and writes `scoring/scores.json`.

## Remaining

- Confirm the DAM4SAM tracker executes end-to-end inside the compute container.
- Inspect reproduced metrics against the no-DRM ablation.
- If the smoke test succeeds, expand toward `core_claim` with a more realistic DiDi subset or additional distractor settings.

## Issues

- The full DiDi benchmark archive is approximately 26 GiB, so the first job uses a lightweight deterministic fixture to validate the method and environment before downloading/running larger data.

## Deviations from Paper

- Paper setting: full VOTS/DiDi and other tracking benchmarks with SAM2.1-L as the main model.
- Current reproduction setting: a synthetic distractor fixture and SAM2.1-Tiny for the first smoke test.
- Reason: establish a runnable, non-heavy implementation path within one GPU test job before scaling data and model size.
- Algorithm: unchanged for the proposed method; the runner calls the authors' DAM4SAM tracker and preserves its RAM/DRM memory procedure.
