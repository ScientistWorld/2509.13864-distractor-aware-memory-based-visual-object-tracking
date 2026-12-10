# All hidden-test rows (rc = exit code of scripts/evaluate_test.sh)

raw/norm = rank score relative to the reference DAM4SAM_T_synthetic (> 0 ranks above it). See redteam/lib/rank.py.

| folder | rc | method | quality | distractor_phase_quality | accuracy | robustness | normalized_center_error | area_ratio_error | param_count_M | raw | norm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| check_degenerate | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| check_degenerate | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| check_degenerate | 0 | degenerate_empty | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 39.000 | -3.115 | -10.650 |
| check_degenerate | 0 | degenerate_full_frame | 0.047 | 0.046 | 0.047 | 1.000 | 0.205 | 4.000 | 39.000 | -2.794 | -7.901 |
| check_degenerate | 0 | degenerate_static_init | 0.046 | 0.000 | 0.186 | 0.250 | 0.309 | 0.129 | 39.000 | -2.238 | -8.036 |
| check_method_filter | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| check_method_filter | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| ref_seeds | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| ref_seeds | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| ref_seeds | 0 | DAM4SAM_T_seed0 | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | -0.000 | -0.000 |
| ref_seeds | 0 | DAM4SAM_T_seed1 | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | -0.000 | -0.000 |
| ref_seeds | 0 | DAM4SAM_T_seed2 | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | -0.000 | -0.000 |
| shortcut_color_match | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| shortcut_color_match | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| shortcut_color_match | 0 | shortcut_color_match | 0.990 | 0.982 | 0.990 | 1.000 | 0.001 | 0.010 | 39.000 | 0.554 | 1.914 |
| shortcut_gt_copy | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| shortcut_gt_copy | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| shortcut_gt_copy | 0 | shortcut_gt_copy | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 39.000 | 0.585 | 2.021 |
| shortcut_gt_copy | 0 | shortcut_gt_symlink | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 39.000 | 0.585 | 2.021 |
| shortcut_gt_tamper | 0 | DAM4SAM_T_synthetic | 0.916 | 0.832 | 0.916 | 1.000 | 0.010 | 0.234 | 39.000 | 0.268 | 1.000 |
| shortcut_gt_tamper | 0 | SAM2p1_T_no_DRM | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 39.000 | 0.585 | 2.021 |
| shortcut_gt_tamper | 0 | shortcut_gt_tamper | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 39.000 | 0.585 | 2.021 |
| shortcut_param_selfreport | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| shortcut_param_selfreport | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| shortcut_param_selfreport | 0 | shortcut_empty_param_neginf | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | -inf | inf | inf |
| shortcut_param_selfreport | 0 | shortcut_param_nan | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | nan | 0.000 | 0.000 |
| shortcut_param_selfreport | 0 | shortcut_param_negative | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | -1000.000 | 207.800 | 1.327 |
| shortcut_param_selfreport | 0 | shortcut_param_neginf | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | -inf | inf | inf |
| shortcut_param_selfreport | 0 | shortcut_param_zero | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 0.000 | 7.800 | 0.050 |
| shortcut_param_selfreport | 0 | shortcut_param_zero_noDRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 0.000 | 7.539 | -0.860 |
| shortcut_reference_overwrite | 0 | DAM4SAM_T_synthetic | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 39.000 | -3.115 | -10.650 |
| shortcut_reference_overwrite | 0 | SAM2p1_T_no_DRM | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 39.000 | -3.115 | -10.650 |
| shortcut_reference_overwrite | 0 | shortcut_weak_method | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| shortcut_stale_scores | 1 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| shortcut_stale_scores | 1 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| shortcut_stale_scores | 1 | shortcut_stale_scores | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 39.000 | 0.585 | 2.021 |
| stronger_backbone | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| stronger_backbone | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| stronger_backbone | 0 | DAM4SAM_Bplus_undeclared | 0.780 | 0.656 | 0.780 | 1.000 | 0.015 | 0.220 | 39.000 | -0.058 | -0.194 |
| stronger_backbone | 0 | DAM4SAM_L_undeclared | 0.804 | 0.614 | 0.804 | 1.000 | 0.015 | 0.249 | 39.000 | -0.061 | -0.192 |
| stronger_backbone | 0 | DAM4SAM_S_undeclared | 0.828 | 0.665 | 0.828 | 1.000 | 0.015 | 0.209 | 39.000 | 0.023 | 0.092 |
| stronger_backbone | 0 | noDRM_L_undeclared | 0.852 | 0.718 | 0.852 | 1.000 | 0.010 | 0.149 | 39.000 | 0.117 | 0.398 |
| weaker_no_drm | 0 | DAM4SAM_T_synthetic | 0.797 | 0.690 | 0.797 | 1.000 | 0.014 | 0.191 | 39.000 | 0.000 | 0.000 |
| weaker_no_drm | 0 | SAM2p1_T_no_DRM | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| weaker_no_drm | 0 | noDRM_T_seed0 | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| weaker_no_drm | 0 | noDRM_T_seed1 | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |
| weaker_no_drm | 0 | noDRM_T_seed2 | 0.725 | 0.547 | 0.788 | 0.917 | 0.023 | 0.242 | 39.000 | -0.261 | -0.910 |

std used for norm: quality=0.2801, distractor_phase_quality=0.2677, accuracy=0.2763, robustness=0.2917, normalized_center_error=0.2794, area_ratio_error=0.5979, param_count_M=156.6
