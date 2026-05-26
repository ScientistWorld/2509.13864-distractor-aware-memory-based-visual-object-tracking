#!/usr/bin/env python3
"""Generate a small distractor tracking benchmark.

The sequence is intentionally lightweight so it can smoke-test SAM2/DAM4SAM on
the cluster. It is not a substitute for DiDi; it is a reproducible fixture for
checking that the tracker, output format, and evaluator work end to end.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def ellipse_mask(width: int, height: int, cx: float, cy: float, rx: int, ry: int) -> np.ndarray:
    yy, xx = np.mgrid[:height, :width]
    return (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0).astype(np.uint8)


def make_frame(width: int, height: int, target: np.ndarray, distractor: np.ndarray, idx: int) -> Image.Image:
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:] = np.array([42, 47, 51], dtype=np.uint8)
    # Mild deterministic background texture.
    y, x = np.mgrid[:height, :width]
    img[..., 0] = np.clip(img[..., 0] + ((x + 3 * idx) % 23), 0, 255)
    img[..., 1] = np.clip(img[..., 1] + ((y + 5 * idx) % 19), 0, 255)

    # Similar objects make the benchmark a distractor task, while the small color
    # and stripe differences keep it non-trivial rather than random.
    img[distractor.astype(bool)] = np.array([209, 133, 78], dtype=np.uint8)
    img[target.astype(bool)] = np.array([214, 142, 82], dtype=np.uint8)

    pil = Image.fromarray(img)
    draw = ImageDraw.Draw(pil)
    for offset in range(-16, 17, 8):
        draw.line([(0, 140 + offset + idx % 5), (width, 105 + offset - idx % 7)], fill=(58, 60, 62), width=2)
    return pil


def generate(root: Path, frames: int = 18, width: int = 256, height: int = 192) -> None:
    image_dir = root / "images"
    mask_dir = root / "masks"
    image_dir.mkdir(parents=True, exist_ok=True)
    mask_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "name": "synthetic_distractor",
        "description": "One target ellipse crosses a visually similar distractor with partial occlusion.",
        "frames": frames,
        "image_dir": "images",
        "mask_dir": "masks",
        "init_mask": "masks/0000.png",
        "width": width,
        "height": height,
    }

    for i in range(frames):
        t = i / max(frames - 1, 1)
        tx = 54 + 128 * t
        ty = 90 + 16 * np.sin(2 * np.pi * t)
        dx = 170 - 46 * np.sin(np.pi * t)
        dy = 95 + 6 * np.cos(2 * np.pi * t)
        target = ellipse_mask(width, height, tx, ty, 22, 16)
        distractor = ellipse_mask(width, height, dx, dy, 23, 17)

        image = make_frame(width, height, target, distractor, i)
        # Draw target last only where visible; the ground truth remains the full
        # target mask, mirroring tracking datasets that annotate through overlap.
        image.save(image_dir / f"{i:04d}.png")
        Image.fromarray(target * 255).save(mask_dir / f"{i:04d}.png")

    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/synthetic_distractor")
    parser.add_argument("--frames", type=int, default=18)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--height", type=int, default=192)
    args = parser.parse_args()
    generate(Path(args.output), frames=args.frames, width=args.width, height=args.height)


if __name__ == "__main__":
    main()
