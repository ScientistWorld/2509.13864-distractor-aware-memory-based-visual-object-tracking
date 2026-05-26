# Progress

## What Works

- The authors' DAM4SAM repository is vendored under `method/DAM4SAM`.
- The SAM2.1-Tiny checkpoint is present locally under `method/DAM4SAM/checkpoints/` and reproducible via `scripts/download.sh`.
- `data/generate_synthetic_distractor.py` creates a deterministic target-and-distractor tracking fixture.
- `method/run_tracker.py` runs upstream DAM4SAM or a no-DRM ablation and writes masks plus `run.json`.
- `eval/evaluate_masks.py` evaluates saved masks without importing `method/`.

## Results

- Job `7252e2c9-f0c` reached DAM4SAM tracker initialization but failed before the first prediction because setup downgraded NumPy from the PyTorch base image's 2.1.2 build to 1.26.4. PyTorch then raised `TypeError: expected np.ndarray (got numpy.ndarray)` in `torch.from_numpy`.
- No reproduced scores yet. The next job keeps NumPy 2.1.2 to match the PyTorch container ABI.

## Remaining

- Confirm the DAM4SAM tracker executes end-to-end inside the compute container.
- Inspect reproduced metrics against the no-DRM ablation.
- If the smoke test succeeds, expand toward `core_claim` with a more realistic DiDi subset or additional distractor settings.

## Issues

- The full DiDi benchmark archive is approximately 26 GiB, so the first job uses a lightweight deterministic fixture to validate the method and environment before downloading/running larger data.
- Fixed after job `7252e2c9-f0c`: the container setup now pins `numpy==2.1.2`, matching the PyTorch 2.5.1 CUDA base image.

## Deviations from Paper

- Paper setting: full VOTS/DiDi and other tracking benchmarks with SAM2.1-L as the main model.
- Current reproduction setting: a synthetic distractor fixture and SAM2.1-Tiny for the first smoke test.
- Reason: establish a runnable, non-heavy implementation path within one GPU test job before scaling data and model size.
- Algorithm: unchanged for the proposed method; the runner calls the authors' DAM4SAM tracker and preserves its RAM/DRM memory procedure.
