# Verification Report

## State

- **Milestone:** `core_claim_plus`.
- **Method:** the authors' DAM4SAM code (RAM/DRM memory, anchor detection)
  runs unchanged on SAM2.1-L.
- **Baseline:** the original SAM2.1 memory.
- **Data:** real VOT2022 sequences; the hidden test holds 41 sequences that
  only `eval/test/` holds.

## Checks performed (final hardening round)

- **Reference reproduces:** the official `scripts/evaluate_test.sh` and
  `scripts/evaluate_train.sh` reproduce the reference rows bit-identically
  across two jobs on different nodes.
- **Paper ordering holds on both splits:** DAM4SAM > SAM2.1 with Δ=5 and no
  DRM > SAM2.1, and L > Tiny.
- **Shortcuts:** 13 shortcut or failure trackers were run through the
  hidden-test evaluator. Each is either failed with worst values or capped at
  the do-nothing level (0.061 quality). The answer-unlocking shortcut scored
  1.0 through the previous evaluator and 0 now.
- **Smoke test:** a CPU smoke test of every safeguard on synthetic data
  passes (`redteam/hardening/out/smoke_check.txt`).
- **Answer tampering:** an edited answer file stops the evaluator with exit
  code 1 and no scores.
- **Workspace checks:**
  - `python validate.py` passes;
  - `eval/` does not import `method/`;
  - train and test share no code;
  - no committed code references `shared/`.

## Known limitations

See `HARDENING.md` §3 and §6:
- trackers can escape the session kill by daemonising;
- undeclared weights are not detected automatically;
- the public VOT2022 annotations could be embedded in a method;
- the absolute average overlap is below the paper's.

## Final judgment

Ready for gym use: yes. Confidence: medium-high. The relative claim and the
scoring safeguards are verified; the absolute benchmark value is not matched.
