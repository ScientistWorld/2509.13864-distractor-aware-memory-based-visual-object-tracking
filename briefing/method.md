# Method

DAM4SAM is a training-free modification of SAM2/SAM2.1 video tracking memory. The model weights remain frozen.

The tracker keeps two memory banks:

- Recent Appearance Memory (RAM): a short FIFO memory of recent target appearances, updated periodically.
- Distractor-Resolving Memory (DRM): a separate memory containing the initialization frame and selected anchor frames where a likely distractor is detected.

At each frame, SAM2 proposes multiple masks. DAM4SAM compares the selected mask with alternative mask hypotheses to detect potential distractor divergence. In the paper, a frame is a DRM candidate when the selected-mask box and the box around the selected mask plus the largest connected component from an alternative mask diverge enough: the box-overlap/area criterion is at most `theta_anc = 0.7`. The frame is only inserted when tracking is reliable: predicted IoU is above `theta_IoU = 0.8`, mask area stays within `theta_area = 0.2` of the recent median over `N_M = 10` frames, the target mask is non-empty, and at least `Delta = 5` frames have passed since the previous DRM update.

This reproduction vendors the authors' public implementation in `method/DAM4SAM` and runs the tiny SAM2.1 configuration on a scaled fixture. The proposed run uses the upstream DAM4SAM path. The resource-matched comparison disables DRM insertion to isolate the distractor-resolving memory effect; it is an ablation baseline for this gym, not a full rerun of every SAM2.1 benchmark in the paper.
