# Design Notes

- **Real data instead of synthetic videos.** The earlier synthetic suite
  could be solved by exact colour matching, and one video decided the rank
  (`REDTEAM.md`). It was replaced by VOT2022 short-term segmentation
  sequences: real distractors, occlusions and absent-target frames.
- **The evaluator runs the trackers.** No saved masks or self-reported
  numbers are trusted. Trackers register through `tracker.json` (name,
  command, weights) anywhere under `method/`, and every metric is computed
  from the PNG masks they write during the evaluation.
- **Parameter budget = SAM2.1 Hiera-L** (224,446,898 tensor elements),
  counted from the declared weight files.
- **Metrics:**
  - quality (average overlap, coefficient 1.0), the paper's VOT2022 measure;
  - robustness (0.5), the paper's emphasis;
  - accuracy (0.25), the "without sacrificing segmentation" constraint.

  All three lie in [0, 1], higher is better, and the worst value is 0.
- **Failures are per tracker,** with worst values. The score file is
  rewritten after every tracker, so an interrupted evaluation leaves no
  better-than-worst value behind.
- **Test safeguards:**
  - `eval/test/` is locked, and any change to it is detected;
  - inputs are read-only copies with change detection;
  - sequence names are anonymised and shuffled;
  - answers are sha256-checked;
  - there is a per-tracker time limit with a session kill.

  See `HARDENING.md`.
