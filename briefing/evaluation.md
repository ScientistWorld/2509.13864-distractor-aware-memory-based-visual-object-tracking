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
