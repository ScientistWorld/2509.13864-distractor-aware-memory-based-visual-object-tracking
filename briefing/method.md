# Method

DAM4SAM is a training-free modification of SAM2/SAM2.1 video tracking memory. The model weights remain frozen.

The tracker keeps two memory banks:

- Recent Appearance Memory (RAM): a short FIFO memory of recent target appearances, updated periodically.
- Distractor-Resolving Memory (DRM): a separate memory containing the initialization frame and selected anchor frames where a likely distractor is detected.

At each frame, SAM2 proposes multiple masks. DAM4SAM compares the selected mask with alternative mask hypotheses to detect potential distractor divergence. If the prediction is reliable, based on predicted IoU and recent mask area consistency, the frame can be added as a DRM anchor. Future tracking uses the additional DRM memory to reduce identity switches under distractors.

This reproduction vendors the authors' public implementation in `method/DAM4SAM` and runs the tiny SAM2.1 configuration on a scaled fixture.
