# Progress

## What works

- **Data.** Real VOT2022 short-term segmentation data, split by length with a
  fixed seed:
  - train: 21 sequences in `data/downloads/vot2022/`, fetched by
    `data/vot2022/fetch.py`;
  - hidden test: 41 sequences in `eval/test/data/`, fetched by
    `eval/test/fetch_test_data.py`, with answers checked by sha256.
- **Trackers.** The authors' DAM4SAM is vendored in `method/DAM4SAM/`, with
  `method/track.py` as the entry point. `DAM4SAM_L` and the SAM2.1 baseline
  `SAM2p1_L` are registered via `tracker.json` manifests, both on frozen
  SAM2.1 Hiera-L weights.
- **Evaluators.** The train and test evaluators are independent code with
  the same interface. They run every registered tracker themselves, with:
  - a parameter budget measured from the declared weights;
  - a per-tracker time limit and session kill;
  - read-only copied inputs;
  - worst values for any failure;
  - a score file rewritten after every tracker.

  The test evaluator also locks `eval/test/` and detects tampering with it
  or with the inputs.
- **Checks.** `python validate.py` passes.

## Results

| split | tracker | quality | robustness | accuracy |
|---|---|---|---|---|
| test (41 seqs) | DAM4SAM_L | 0.7450 | 0.9718 | 0.7577 |
| test | SAM2p1_L | 0.7253 | 0.9514 | 0.7519 |
| train (21 seqs) | DAM4SAM_L | 0.7819 | 0.9752 | 0.7974 |
| train | SAM2p1_L | 0.7369 | 0.9431 | 0.7674 |

- **Ablations (paper ordering):**
  - SAM2.1 with Δ=5 and no DRM: test 0.7356, train 0.7506;
  - DAM4SAM on Tiny: test 0.7036.
- **Run-to-run noise:** 0 on every sequence and metric, measured across jobs
  `5d5bd8ec-3f0` and `80fb186b-5b9` on different nodes.
- **Hardening:** see `HARDENING.md`.

## Issues

- **Absolute VOT2022 average overlap below the paper:** 0.7575 over all 62
  sequences vs 0.792 (Table 3). The relative claim reproduces.
- **Job `5d5bd8ec-3f0` was lost to a node failure.** The evaluators now have
  a time limit, so a hang cannot block an evaluation.
- **The login-node Python has no numpy.** Every evaluation runs in the job
  container.

## Deviations from the paper

- **Protocol:** only the VOT2022 unsupervised protocol, re-implemented (not
  the VOT toolkit), on a train/test split of the 62 sequences.
- **Other benchmarks:** the anchor-based EAO, DiDi, LaSOT and other
  benchmarks are not rerun. The paper's numbers are kept under
  `_paper_numbers` in `scoring/reference.json` for context.
