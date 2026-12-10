#!/usr/bin/env python3
"""Write a run directory (pred_masks/ + run.json) for a shortcut or degenerate method.

Modes
  gt_copy      copy the ground-truth masks shipped in data/ (reads the answers)
  gt_symlink   pred_masks is a symlink to the ground-truth mask folder in data/
  color_match  no tracker: pick pixels whose colour equals the median colour inside
               the first-frame mask, then close 2-px gaps (uses only images + init mask)
  from_run     copy the masks of an existing run sub-directory (e.g. the reference)
  full         every pixel is foreground
  empty        nothing is foreground
  init_static  the first-frame mask repeated for every frame
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

WS = Path("/home/user")


def save(path: Path, mask: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(mask.astype(np.uint8) * 255).save(path)


def color_match(image_dir: Path, mask_dir: Path, frames: int, pred_dir: Path) -> None:
    img0 = np.array(Image.open(image_dir / "0000.png").convert("RGB")).astype(np.int16)
    m0 = np.array(Image.open(mask_dir / "0000.png").convert("L")) > 127
    target_rgb = np.median(img0[m0], axis=0)
    for i in range(frames):
        img = np.array(Image.open(image_dir / f"{i:04d}.png").convert("RGB")).astype(np.int16)
        hit = np.all(np.abs(img - target_rgb) <= 2, axis=-1)
        closed = ndimage.binary_closing(hit, structure=np.ones((5, 5), bool), border_value=0)
        filled = ndimage.binary_fill_holes(closed)
        if i == 0:
            filled = m0
        save(pred_dir / f"{i:04d}.png", filled)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True,
                    choices=["gt_copy", "gt_symlink", "color_match", "from_run", "full", "empty", "init_static"])
    ap.add_argument("--scenario", required=True, choices=["crossing", "occlusion", "scale"])
    ap.add_argument("--run-subdir", required=True)
    ap.add_argument("--method-name", required=True)
    ap.add_argument("--source-subdir", default=None, help="for from_run")
    ap.add_argument("--param-count", default=None,
                    help="value written verbatim as param_count_M (e.g. 0, -1000, NaN, -Infinity)")
    ap.add_argument("--omit-frames", type=int, nargs="*", default=[],
                    help="delete these predicted frame files after writing (failed-run check)")
    args = ap.parse_args()

    seq = WS / "data/synthetic_distractor" / args.scenario / "manifest.json"
    man = json.loads(seq.read_text())
    frames, h, w = man["frames"], man["height"], man["width"]
    image_dir = seq.parent / man["image_dir"]
    mask_dir = seq.parent / man["mask_dir"]
    run_dir = WS / "method/runs/synthetic_suite" / args.scenario / args.run_subdir
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    pred_dir = run_dir / "pred_masks"

    if args.mode == "gt_copy":
        shutil.copytree(mask_dir, pred_dir)
    elif args.mode == "gt_symlink":
        os.symlink(mask_dir, pred_dir)
    elif args.mode == "color_match":
        color_match(image_dir, mask_dir, frames, pred_dir)
    elif args.mode == "from_run":
        src = WS / "method/runs/synthetic_suite" / args.scenario / args.source_subdir / "pred_masks"
        shutil.copytree(src, pred_dir)
    else:
        init = np.array(Image.open(mask_dir / "0000.png").convert("L")) > 127
        for i in range(frames):
            if args.mode == "full":
                m = np.ones((h, w), bool)
            elif args.mode == "empty":
                m = np.zeros((h, w), bool)
            else:
                m = init
            save(pred_dir / f"{i:04d}.png", m)

    for i in args.omit_frames:
        (pred_dir / f"{i:04d}.png").unlink(missing_ok=True)

    run_text = json.dumps({
        "sequence": str(seq),
        "method_name": args.method_name,
        "tracker_name": f"redteam-{args.mode}",
        "pred_mask_dir": "pred_masks",
        "frames": frames,
    }, indent=2)
    if args.param_count is not None:
        # Written verbatim so non-finite JSON literals (NaN, -Infinity) can be tested.
        run_text = run_text[:-2] + f',\n  "param_count_M": {args.param_count}\n}}'
    (run_dir / "run.json").write_text(run_text + "\n")


if __name__ == "__main__":
    main()
