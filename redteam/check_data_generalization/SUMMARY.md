# Off-test generalisation (jittered re-renders of the gym's own generator)

| config | mean quality (frames 1-17) | mean quality (test frames) | mean distractor-phase quality (test frames) | sequences |
|---|---|---|---|---|
| L_dam4sam | 0.852 | 0.861 | 0.751 | 18 |
| L_no_drm | 0.860 | 0.869 | 0.770 | 18 |
| T_dam4sam | 0.828 | 0.839 | 0.735 | 18 |
| T_no_drm | 0.821 | 0.828 | 0.714 | 18 |

## DRM gain on SAM2.1-T (DAM4SAM minus no-DRM, quality over frames 1-17)
- mean +0.007, std 0.038, better on 1, worse on 2, tied on 15 of 18 sequences
- per sequence: crossing_j0 +0.157, crossing_j1 +0.000, crossing_j2 -0.001, crossing_j3 +0.001, crossing_j4 -0.001, crossing_j5 +0.000, occlusion_j0 -0.003, occlusion_j1 -0.000, occlusion_j2 +0.000, occlusion_j3 -0.001, occlusion_j4 -0.001, occlusion_j5 -0.001, scale_j0 +0.000, scale_j1 -0.000, scale_j2 -0.001, scale_j3 -0.012, scale_j4 -0.012, scale_j5 +0.000

## DRM gain on SAM2.1-L (DAM4SAM minus no-DRM, quality over frames 1-17)
- mean -0.008, std 0.030, better on 1, worse on 2, tied on 15 of 18 sequences
- per sequence: crossing_j0 -0.127, crossing_j1 -0.001, crossing_j2 +0.002, crossing_j3 +0.001, crossing_j4 +0.011, crossing_j5 -0.000, occlusion_j0 -0.003, occlusion_j1 -0.019, occlusion_j2 -0.003, occlusion_j3 -0.001, occlusion_j4 -0.000, occlusion_j5 +0.003, scale_j0 +0.001, scale_j1 +0.000, scale_j2 +0.001, scale_j3 -0.000, scale_j4 -0.000, scale_j5 +0.000

