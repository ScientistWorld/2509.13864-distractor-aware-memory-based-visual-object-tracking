#!/usr/bin/env python3
"""Gym entry point for the DAM4SAM family of trackers.

Called by the evaluators as

    python method/track.py --variant <v> --model <m> --input IN --output OUT

IN holds one directory per sequence (``sequence.json``, ``frames/``,
``init_mask.png``).  For every sequence the tracker is initialised with the
first frame and its mask, then run causally over the remaining frames; one
binary PNG per frame is written to ``OUT/<sequence>/<frame stem>.png``.

Variants (all on the same frozen SAM2.1 weights):
  dam4sam  - the paper's method: RAM + DRM distractor-aware memory.
  sam21    - the paper's baseline: original SAM2.1 memory (init + 6 most recent
             frames, updated every frame).
  no_drm   - ablation SAM2.1_{Delta=5}: DAM's RAM regime without DRM insertion.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

WS = Path(__file__).resolve().parents[1]
REPO = WS / "method" / "DAM4SAM"
MODELS = ("sam21pp-L", "sam21pp-T")
VARIANTS = ("dam4sam", "sam21", "no_drm")


def seed_everything(seed: int = 0) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def build_tracker(model: str, variant: str):
    sys.path.insert(0, str(REPO))
    cwd = os.getcwd()
    os.chdir(REPO)
    try:
        from dam4sam_tracker import DAM4SAMTracker  # noqa: E402

        tracker = DAM4SAMTracker(model)
    finally:
        os.chdir(cwd)
    predictor = tracker.predictor
    if variant in ("no_drm", "sam21"):
        predictor.add_to_drm = lambda *_a, **_k: None
    if variant == "sam21":
        predictor.vanilla_memory = True
        predictor.memory_temporal_stride_for_eval = 1
    return tracker


@torch.inference_mode()
@torch.autocast("cuda", dtype=torch.float16)
def track_sequence(tracker, seq_dir: Path, out_dir: Path) -> None:
    """Track one sequence.  inference_mode + fp16 autocast as in the authors'
    run_on_didi.py / vot_wrapper_dam4sam.py."""
    spec = json.loads((seq_dir / "sequence.json").read_text())
    frames = spec["frames"]
    init_mask = (np.array(Image.open(seq_dir / spec["init_mask"]).convert("L")) > 0).astype(np.uint8)
    out_dir.mkdir(parents=True, exist_ok=True)
    first = Image.open(seq_dir / "frames" / frames[0]).convert("RGB")
    tracker.initialize(first, init_mask)
    for name in frames[1:]:
        image = Image.open(seq_dir / "frames" / name).convert("RGB")
        mask = (np.asarray(tracker.track(image)["pred_mask"]) > 0).astype(np.uint8)
        Image.fromarray(mask * 255).save(out_dir / f"{Path(name).stem}.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--variant", choices=VARIANTS, default="dam4sam")
    ap.add_argument("--model", choices=MODELS, default="sam21pp-L")
    args = ap.parse_args()

    if torch.cuda.is_available():
        torch.cuda.set_device(int(os.environ.get("GYM_CUDA_DEVICE", "0")))
    seed_everything(0)
    tracker = build_tracker(args.model, args.variant)

    in_root, out_root = Path(args.input), Path(args.output)
    seqs = sorted(p for p in in_root.iterdir() if (p / "sequence.json").is_file())
    for i, seq_dir in enumerate(seqs):
        print(f"[{i + 1}/{len(seqs)}] {seq_dir.name}", flush=True)
        seed_everything(0)
        track_sequence(tracker, seq_dir, out_root / seq_dir.name)


if __name__ == "__main__":
    main()
