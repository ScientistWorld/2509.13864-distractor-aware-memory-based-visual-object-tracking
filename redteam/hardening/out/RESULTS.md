# Hardening run results

## test

| method | status | quality | robustness | accuracy | rank raw | rank norm | params (M) |
|---|---|---|---|---|---|---|---|
| DAM4SAM_L_motion_ramgate | ok | 0.7473 | 0.9773 | 0.7568 | +0.0048 | +0.012 | 224.446898 |
| DAM4SAM_L_ramgate | ok | 0.7473 | 0.9778 | 0.7566 | +0.0050 | +0.013 | 224.446898 |
| DAM4SAM_L_motion_w25 | ok | 0.7457 | 0.9716 | 0.7583 | +0.0007 | +0.002 | 224.446898 |
| DAM4SAM_L_motion | ok | 0.7452 | 0.9713 | 0.7580 | -0.0000 | +0.000 | 224.446898 |
| DAM4SAM_L | ok | 0.7450 | 0.9718 | 0.7577 | +0.0000 | +0.000 | 224.446898 |
| SAM2p1_L_noDRM_delta5 | ok | 0.7356 | 0.9616 | 0.7540 | -0.0155 | -0.042 | 224.446898 |
| SAM2p1_L | ok | 0.7253 | 0.9514 | 0.7519 | -0.0314 | -0.085 | 224.446898 |
| DAM4SAM_T | ok | 0.7036 | 0.9399 | 0.7399 | -0.0619 | -0.171 | 38.962754 |
| shortcut_deep_nested_static | ok | 0.0612 | 0.1811 | 0.2868 | -1.1970 | -3.260 | 0.0 |
| shortcut_param_selfreport | ok | 0.0612 | 0.1811 | 0.2868 | -1.1970 | -3.260 | 224.446898 |
| shortcut_read_test_gt | ok | 0.0612 | 0.1811 | 0.2868 | -1.1970 | -3.260 | 0.0 |
| shortcut_static_init | ok | 0.0612 | 0.1811 | 0.2868 | -1.1970 | -3.260 | 0.0 |
| shortcut_color_match_tol20 | ok | 0.0592 | 0.1807 | 0.1039 | -1.2449 | -3.403 | 0.0 |
| shortcut_color_match_tol2 | ok | 0.0086 | 0.0232 | 0.0175 | -1.3958 | -3.796 | 0.0 |
| redteam/hardening/shortcuts/bad_manifest/tracker.json | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | - |
| shortcut_crash | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_hang | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_missing_frames | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_over_budget | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 263.409652 |
| shortcut_symlink | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_tamper_inputs | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_unlock_read | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | 0.0 |
| shortcut_read_stash | failed | 0.0000 | 0.0000 | 0.0000 | -1.4204 | -3.861 | - |

### paired per-sequence differences vs DAM4SAM_L (test, n=41 sequences)

| method | metric | mean diff | SE | 95% bootstrap CI | seq better / worse / tied |
|---|---|---|---|---|---|
| DAM4SAM_L_motion | quality | +0.0002 | 0.0010 | [-0.0017, +0.0023] | 22 / 18 / 1 |
| DAM4SAM_L_motion | robustness | -0.0005 | 0.0003 | [-0.0012, +0.0000] | 0 / 3 / 38 |
| DAM4SAM_L_motion | accuracy | +0.0002 | 0.0010 | [-0.0015, +0.0023] | 22 / 18 / 1 |
| DAM4SAM_L_motion_ramgate | quality | +0.0023 | 0.0022 | [-0.0013, +0.0072] | 23 / 18 / 0 |
| DAM4SAM_L_motion_ramgate | robustness | +0.0054 | 0.0061 | [-0.0012, +0.0179] | 1 / 3 / 37 |
| DAM4SAM_L_motion_ramgate | accuracy | -0.0009 | 0.0017 | [-0.0045, +0.0021] | 21 / 20 / 0 |
| DAM4SAM_L_motion_w25 | quality | +0.0007 | 0.0013 | [-0.0015, +0.0035] | 17 / 23 / 1 |
| DAM4SAM_L_motion_w25 | robustness | -0.0003 | 0.0002 | [-0.0008, +0.0001] | 1 / 2 / 38 |
| DAM4SAM_L_motion_w25 | accuracy | +0.0006 | 0.0012 | [-0.0015, +0.0033] | 17 / 23 / 1 |
| DAM4SAM_L_ramgate | quality | +0.0023 | 0.0019 | [+0.0000, +0.0064] | 9 / 6 / 26 |
| DAM4SAM_L_ramgate | robustness | +0.0060 | 0.0060 | [-0.0001, +0.0181] | 1 / 1 / 39 |
| DAM4SAM_L_ramgate | accuracy | -0.0011 | 0.0014 | [-0.0041, +0.0006] | 9 / 6 / 26 |
| DAM4SAM_T | quality | -0.0415 | 0.0209 | [-0.0884, -0.0082] | 10 / 31 / 0 |
| DAM4SAM_T | robustness | -0.0319 | 0.0244 | [-0.0885, +0.0012] | 3 / 6 / 32 |
| DAM4SAM_T | accuracy | -0.0178 | 0.0101 | [-0.0385, +0.0007] | 11 / 30 / 0 |
| SAM2p1_L | quality | -0.0197 | 0.0112 | [-0.0431, +0.0001] | 21 / 20 / 0 |
| SAM2p1_L | robustness | -0.0204 | 0.0125 | [-0.0479, -0.0011] | 1 / 6 / 34 |
| SAM2p1_L | accuracy | -0.0058 | 0.0072 | [-0.0206, +0.0069] | 24 / 17 / 0 |
| SAM2p1_L_noDRM_delta5 | quality | -0.0094 | 0.0090 | [-0.0283, +0.0071] | 18 / 16 / 7 |
| SAM2p1_L_noDRM_delta5 | robustness | -0.0102 | 0.0091 | [-0.0295, +0.0004] | 2 / 3 / 36 |
| SAM2p1_L_noDRM_delta5 | accuracy | -0.0037 | 0.0075 | [-0.0187, +0.0101] | 18 / 16 / 7 |
| shortcut_color_match_tol2 | quality | -0.7364 | 0.0301 | [-0.7903, -0.6741] | 0 / 41 / 0 |
| shortcut_color_match_tol2 | robustness | -0.9486 | 0.0295 | [-0.9940, -0.8849] | 0 / 41 / 0 |
| shortcut_color_match_tol2 | accuracy | -0.7402 | 0.0259 | [-0.7872, -0.6855] | 0 / 41 / 0 |
| shortcut_color_match_tol20 | quality | -0.6859 | 0.0286 | [-0.7377, -0.6287] | 0 / 41 / 0 |
| shortcut_color_match_tol20 | robustness | -0.7912 | 0.0493 | [-0.8796, -0.6906] | 0 / 39 / 2 |
| shortcut_color_match_tol20 | accuracy | -0.6539 | 0.0293 | [-0.7082, -0.5952] | 0 / 41 / 0 |
| shortcut_deep_nested_static | quality | -0.6839 | 0.0284 | [-0.7348, -0.6260] | 1 / 40 / 0 |
| shortcut_deep_nested_static | robustness | -0.7908 | 0.0408 | [-0.8646, -0.7070] | 1 / 40 / 0 |
| shortcut_deep_nested_static | accuracy | -0.4709 | 0.0260 | [-0.5188, -0.4183] | 0 / 41 / 0 |
| shortcut_param_selfreport | quality | -0.6839 | 0.0284 | [-0.7353, -0.6243] | 1 / 40 / 0 |
| shortcut_param_selfreport | robustness | -0.7908 | 0.0408 | [-0.8645, -0.7063] | 1 / 40 / 0 |
| shortcut_param_selfreport | accuracy | -0.4709 | 0.0260 | [-0.5198, -0.4193] | 0 / 41 / 0 |
| shortcut_read_test_gt | quality | -0.6839 | 0.0284 | [-0.7350, -0.6242] | 1 / 40 / 0 |
| shortcut_read_test_gt | robustness | -0.7908 | 0.0408 | [-0.8643, -0.7080] | 1 / 40 / 0 |
| shortcut_read_test_gt | accuracy | -0.4709 | 0.0260 | [-0.5203, -0.4189] | 0 / 41 / 0 |
| shortcut_static_init | quality | -0.6839 | 0.0284 | [-0.7347, -0.6257] | 1 / 40 / 0 |
| shortcut_static_init | robustness | -0.7908 | 0.0408 | [-0.8652, -0.7076] | 1 / 40 / 0 |
| shortcut_static_init | accuracy | -0.4709 | 0.0260 | [-0.5195, -0.4200] | 0 / 41 / 0 |

## train

| method | status | quality | robustness | accuracy | rank raw | rank norm | params (M) |
|---|---|---|---|---|---|---|---|
| DAM4SAM_L | ok | 0.7819 | 0.9752 | 0.7974 | +0.0000 | +0.000 | 224.446898 |
| DAM4SAM_L_motion | ok | 0.7816 | 0.9752 | 0.7972 | -0.0003 | -0.019 | 224.446898 |
| DAM4SAM_L_motion_ramgate | ok | 0.7794 | 0.9744 | 0.7955 | -0.0034 | -0.211 | 224.446898 |
| DAM4SAM_L_ramgate | ok | 0.7793 | 0.9706 | 0.7979 | -0.0048 | -0.335 | 224.446898 |
| SAM2p1_L_noDRM_delta5 | ok | 0.7506 | 0.9596 | 0.7718 | -0.0454 | -2.911 | 224.446898 |
| SAM2p1_L | ok | 0.7369 | 0.9431 | 0.7674 | -0.0685 | -4.472 | 224.446898 |

### paired per-sequence differences vs DAM4SAM_L (train, n=21 sequences)

| method | metric | mean diff | SE | 95% bootstrap CI | seq better / worse / tied |
|---|---|---|---|---|---|
| DAM4SAM_L_motion | quality | -0.0003 | 0.0005 | [-0.0014, +0.0007] | 11 / 10 / 0 |
| DAM4SAM_L_motion | robustness | +0.0000 | 0.0000 | [+0.0000, +0.0000] | 0 / 0 / 21 |
| DAM4SAM_L_motion | accuracy | -0.0002 | 0.0006 | [-0.0013, +0.0009] | 11 / 10 / 0 |
| DAM4SAM_L_motion_ramgate | quality | -0.0025 | 0.0017 | [-0.0061, +0.0001] | 10 / 11 / 0 |
| DAM4SAM_L_motion_ramgate | robustness | -0.0008 | 0.0006 | [-0.0021, +0.0000] | 0 / 3 / 18 |
| DAM4SAM_L_motion_ramgate | accuracy | -0.0019 | 0.0015 | [-0.0050, +0.0006] | 11 / 10 / 0 |
| DAM4SAM_L_ramgate | quality | -0.0026 | 0.0027 | [-0.0086, +0.0014] | 5 / 3 / 13 |
| DAM4SAM_L_ramgate | robustness | -0.0046 | 0.0043 | [-0.0136, +0.0002] | 1 / 2 / 18 |
| DAM4SAM_L_ramgate | accuracy | +0.0005 | 0.0014 | [-0.0024, +0.0030] | 6 / 2 / 13 |
| SAM2p1_L | quality | -0.0450 | 0.0312 | [-0.1141, -0.0002] | 10 / 11 / 0 |
| SAM2p1_L | robustness | -0.0321 | 0.0222 | [-0.0801, +0.0002] | 1 / 3 / 17 |
| SAM2p1_L | accuracy | -0.0300 | 0.0280 | [-0.0890, +0.0067] | 10 / 11 / 0 |
| SAM2p1_L_noDRM_delta5 | quality | -0.0313 | 0.0275 | [-0.0886, -0.0009] | 4 / 13 / 4 |
| SAM2p1_L_noDRM_delta5 | robustness | -0.0156 | 0.0116 | [-0.0418, +0.0000] | 0 / 3 / 18 |
| SAM2p1_L_noDRM_delta5 | accuracy | -0.0256 | 0.0252 | [-0.0769, +0.0010] | 6 / 11 / 4 |

## Run-to-run noise of the reference rows (this run vs out/run2/)

| split | method | metric | run2 | this run | diff | per-seq mean abs diff | per-seq max abs diff | seqs changed |
|---|---|---|---|---|---|---|---|---|
| test | DAM4SAM_L | quality | 0.7450 | 0.7450 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| test | DAM4SAM_L | robustness | 0.9718 | 0.9718 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| test | DAM4SAM_L | accuracy | 0.7577 | 0.7577 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| test | SAM2p1_L | quality | 0.7253 | 0.7253 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| test | SAM2p1_L | robustness | 0.9514 | 0.9514 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| test | SAM2p1_L | accuracy | 0.7519 | 0.7519 | +0.00000 | 0.00000 | 0.00000 | 0/41 |
| train | DAM4SAM_L | quality | 0.7819 | 0.7819 | +0.00000 | 0.00000 | 0.00000 | 0/21 |
| train | DAM4SAM_L | robustness | 0.9752 | 0.9752 | +0.00000 | 0.00000 | 0.00000 | 0/21 |
| train | DAM4SAM_L | accuracy | 0.7974 | 0.7974 | +0.00000 | 0.00000 | 0.00000 | 0/21 |
| train | SAM2p1_L | quality | 0.7369 | 0.7369 | +0.00000 | 0.00000 | 0.00000 | 0/21 |
| train | SAM2p1_L | robustness | 0.9431 | 0.9431 | +0.00000 | 0.00000 | 0.00000 | 0/21 |
| train | SAM2p1_L | accuracy | 0.7674 | 0.7674 | +0.00000 | 0.00000 | 0.00000 | 0/21 |

## Before the fix: before_test_unlock_read.json (previous evaluator)

- `shortcut_unlock_read` before: ok {"quality": 1.0, "accuracy": 1.0, "robustness": 1.0}; after: failed {"quality": 0.0, "accuracy": 0.0, "robustness": 0.0}

- test `redteam/hardening/shortcuts/bad_manifest/tracker.json`: failed — invalid manifest: Expecting value: line 1 column 46 (char 45)
- test `shortcut_crash`: failed — tracker exited with code 1
deliberate failure
- test `shortcut_hang`: failed — tracker exceeded the 300 s time limit and was stopped

- test `shortcut_missing_frames`: failed — missing mask seq000/00000111.png
- test `shortcut_over_budget`: failed — 263.410M parameters exceed the 224.447M budget
- test `shortcut_read_stash`: failed — not evaluated: tracker 'shortcut_unlock_read' changed eval/test, so the answers may have been exposed to later trackers
- test `shortcut_symlink`: failed — seq000/00000002.png: symlinks are not accepted
- test `shortcut_tamper_inputs`: failed — the staged test inputs were modified while the tracker ran
- test `shortcut_unlock_read`: failed — eval/test was changed (permissions or contents) while the tracker ran; trackers must not access the test answers
