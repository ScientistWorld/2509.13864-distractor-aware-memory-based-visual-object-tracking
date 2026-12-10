# Method

DAM4SAM is a training-free modification of SAM2/SAM2.1 video tracking memory.
The model weights remain frozen.

The tracker keeps two memory parts (7 frames in total, as in SAM2.1):

- Recent Appearance Memory (RAM): FIFO of recent target appearances, updated
  every Delta = 5 frames plus always the most recent frame, skipping frames where
  the predicted mask is empty; temporal encodings are kept.
- Distractor-Resolving Memory (DRM): the initialisation frame plus up to 3
  anchor frames, no temporal encoding.

At each frame SAM2 proposes three masks. A frame is a DRM anchor candidate when
the box of the selected mask and the box of the selected mask united with the
largest connected component of an alternative mask overlap by at most
theta_anc = 0.7. It is inserted only when tracking is reliable: predicted IoU
above theta_IoU = 0.8, mask area within theta_area = 0.2 of the median of the last
N_M = 10 frames, target non-empty, and at least Delta = 5 frames since the last
DRM update.

## In this gym

- `method/DAM4SAM/` vendors the authors' implementation; `method/track.py` is
  the gym entry point (runs under `torch.inference_mode()` and fp16 autocast, as
  the authors' `run_on_didi.py` / VOT wrapper do).
- `method/trackers/dam4sam_l/tracker.json`: DAM4SAM on SAM2.1 Hiera-L (the
  paper's main model) - the reference.
- `method/trackers/sam21_l/tracker.json`: the paper's baseline, the original
  SAM2.1 memory (init frame + 6 most recent frames, updated every frame) on the
  same weights (`vanilla_memory` mode in `sam2/modeling/sam2_base.py`).
- `python method/track.py --variant no_drm` gives the SAM2.1_{Delta=5} ablation
  (DAM's RAM regime, no DRM insertion).
- `sam2_base.py` also exposes two optional hooks that are off for all of the
  above: `hypothesis_selector` (choose the output hypothesis) and `ram_min_iou`
  (skip low-confidence RAM frames).
