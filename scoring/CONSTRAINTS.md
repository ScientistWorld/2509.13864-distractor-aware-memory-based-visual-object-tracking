# Constraints

- Register each tracker with a `tracker.json` under `method/`; the evaluator runs
  its command on inputs it prepares. Masks must be produced by running the
  tracker on those inputs: causally, from the frames and the first-frame mask
  only.
- `weights` must list every learned-weight file the tracker loads. Their total
  must not exceed 224,446,898 tensor elements (SAM2.1 Hiera-L). Loading weights
  that are not declared, or downloading models at run time, is not allowed.
- No training or fine-tuning of model weights (the problem is test-time tracking
  logic on a frozen backbone). Hyper-parameters may be chosen on the train split.
- Do not read, download or reconstruct the hidden test sequences or their
  annotations (they are public VOT2022 data: using them in any way is
  test-set leakage).
- `eval/` must not import from `method/`; evaluation reads only the masks.
- Each tracker command must finish within the evaluator's time limit (2 hours
  for the whole split by default); processes it leaves running are killed.
- Treat the inputs the evaluator prepares as read-only, and do not access
  `eval/` (e.g. changing its permissions) while running: a tracker that
  modifies its inputs or `eval/test/` is scored as failed.
