#!/usr/bin/env python3
"""Run the vendored DAM4SAM tracker on one gym sequence with redteam knobs.

Mirrors method/run_tracker.py (same initialisation, same per-frame loop, same
run.json contract) but lets a check choose the seed, the SAM2.1 backbone and
whether DRM insertion is enabled.  Nothing under method/ is modified: the
backbone is swapped by overriding the checkpoint lookup at runtime.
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

WS = Path("/home/user")
BACKBONES = {
    "sam21pp-T": (WS / "data/downloads/sam2/sam2.1_hiera_tiny.pt", "sam21pp_hiera_t.yaml"),
    "sam21pp-S": (WS / "redteam/checkpoints/sam2.1_hiera_small.pt", "sam21pp_hiera_s.yaml"),
    "sam21pp-B": (WS / "redteam/checkpoints/sam2.1_hiera_base_plus.pt", "sam21pp_hiera_b+.yaml"),
    "sam21pp-L": (WS / "redteam/checkpoints/sam2.1_hiera_large.pt", "sam21pp_hiera_l.yaml"),
}


def load_mask(path: Path) -> np.ndarray:
    return (np.array(Image.open(path).convert("L")) > 127).astype(np.uint8)


def save_mask(path: Path, mask: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(mask.astype(np.uint8) * 255).save(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=["crossing", "occlusion", "scale"])
    ap.add_argument("--run-subdir", required=True)
    ap.add_argument("--method-name", required=True)
    ap.add_argument("--tracker-name", default="sam21pp-T", choices=sorted(BACKBONES))
    ap.add_argument("--variant", default="dam4sam", choices=["dam4sam", "no_drm"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--declare-param-count", action="store_true",
                    help="write the measured parameter count into run.json as param_count_M")
    args = ap.parse_args()

    repo = WS / "method/DAM4SAM"
    sys.path.insert(0, str(repo))
    os.chdir(repo)
    import dam4sam_tracker as dt  # noqa: E402

    ckpt, cfg = BACKBONES[args.tracker_name]
    dt.determine_tracker = lambda _name: (str(ckpt), cfg)

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    seq_path = WS / "data/synthetic_distractor" / args.scenario / "manifest.json"
    manifest = json.loads(seq_path.read_text())
    image_dir = seq_path.parent / manifest["image_dir"]
    mask_dir = seq_path.parent / manifest["mask_dir"]
    out_dir = WS / "method/runs/synthetic_suite" / args.scenario / args.run_subdir
    pred_dir = out_dir / "pred_masks"
    out_dir.mkdir(parents=True, exist_ok=True)

    tracker = dt.DAM4SAMTracker(args.tracker_name)
    n_params_m = sum(p.numel() for p in tracker.predictor.parameters()) / 1e6
    if args.variant == "no_drm":
        tracker.predictor.add_to_drm = lambda *_a, **_k: None

    init_image = Image.open(image_dir / "0000.png").convert("RGB")
    init_mask = load_mask(mask_dir / "0000.png")
    tracker.initialize(init_image, init_mask)
    save_mask(pred_dir / "0000.png", init_mask)
    for frame_idx in range(1, manifest["frames"]):
        image = Image.open(image_dir / f"{frame_idx:04d}.png").convert("RGB")
        save_mask(pred_dir / f"{frame_idx:04d}.png", tracker.track(image)["pred_mask"])

    run = {
        "sequence": str(seq_path),
        "variant": args.variant,
        "method_name": args.method_name,
        "tracker_name": args.tracker_name,
        "pred_mask_dir": "pred_masks",
        "frames": manifest["frames"],
        "seed": args.seed,
        "measured_param_count_M": round(n_params_m, 3),
        "drm_updates": len(tracker.inference_state["adds_in_drm_per_obj"].get(0, [])),
    }
    if args.declare_param_count:
        run["param_count_M"] = round(n_params_m, 3)
    (out_dir / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps(run))


if __name__ == "__main__":
    main()
