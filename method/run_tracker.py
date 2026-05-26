#!/usr/bin/env python3
"""Run DAM4SAM-compatible trackers on a manifest-defined sequence."""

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


def load_mask(path: Path) -> np.ndarray:
    return (np.array(Image.open(path).convert("L")) > 127).astype(np.uint8)


def save_mask(path: Path, mask: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((mask.astype(np.uint8) * 255)).save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sequence", default="data/synthetic_distractor/manifest.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--tracker-name", default="sam21pp-T")
    parser.add_argument("--variant", choices=["dam4sam", "no_drm"], default="dam4sam")
    parser.add_argument("--method-name", default=None)
    args = parser.parse_args()

    repo = Path("/home/user/method/DAM4SAM")
    sys.path.insert(0, str(repo))
    os.chdir(repo)

    from dam4sam_tracker import DAM4SAMTracker

    random.seed(0)
    np.random.seed(0)
    torch.manual_seed(0)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(0)

    sequence_path = Path("/home/user") / args.sequence if not Path(args.sequence).is_absolute() else Path(args.sequence)
    manifest = json.loads(sequence_path.read_text())
    seq_root = sequence_path.parent
    image_dir = seq_root / manifest["image_dir"]
    mask_dir = seq_root / manifest["mask_dir"]
    out_dir = Path("/home/user") / args.output if not Path(args.output).is_absolute() else Path(args.output)
    pred_dir = out_dir / "pred_masks"
    out_dir.mkdir(parents=True, exist_ok=True)

    tracker = DAM4SAMTracker(args.tracker_name)
    if args.variant == "no_drm":
        def _disabled_add_to_drm(*_args, **_kwargs):
            return None
        tracker.predictor.add_to_drm = _disabled_add_to_drm

    init_image = Image.open(image_dir / "0000.png").convert("RGB")
    init_mask = load_mask(mask_dir / "0000.png")
    tracker.initialize(init_image, init_mask)
    save_mask(pred_dir / "0000.png", init_mask)

    for frame_idx in range(1, manifest["frames"]):
        image = Image.open(image_dir / f"{frame_idx:04d}.png").convert("RGB")
        outputs = tracker.track(image)
        save_mask(pred_dir / f"{frame_idx:04d}.png", outputs["pred_mask"])

    run_manifest = {
        "sequence": str(sequence_path),
        "variant": args.variant,
        "method_name": args.method_name or {
            "dam4sam": "DAM4SAM_T_synthetic",
            "no_drm": "SAM2p1_T_no_DRM",
        }[args.variant],
        "tracker_name": args.tracker_name,
        "pred_mask_dir": "pred_masks",
        "frames": manifest["frames"],
        "drm_updates": len(tracker.inference_state["adds_in_drm_per_obj"].get(0, [])),
    }
    (out_dir / "run.json").write_text(json.dumps(run_manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
