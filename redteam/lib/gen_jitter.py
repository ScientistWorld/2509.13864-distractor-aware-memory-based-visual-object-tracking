#!/usr/bin/env python3
"""Render extra sequences with the gym's own generator, with jittered trajectories.

Off-test data for checking whether the effect the gym scores (DRM helps keep the
target when a look-alike passes) holds beyond the three shipped videos. Uses
data/generate_synthetic_distractor.py's own ellipse_mask / make_frame /
centers_for_scenario; jitter k > 0 shifts the target and distractor paths by a
seeded offset of up to +-8 px and shifts the time phase slightly. Jitter 0 is
the shipped sequence.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image

WS = Path("/home/user")
spec = importlib.util.spec_from_file_location("gen", WS / "data/generate_synthetic_distractor.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def render(root: Path, scenario: str, jitter: int, frames: int = 18, width: int = 192, height: int = 128) -> None:
    rng = np.random.default_rng(1000 + jitter)
    off = rng.uniform(-8, 8, size=4) if jitter else np.zeros(4)
    t_shift = rng.uniform(-0.08, 0.08) if jitter else 0.0
    (root / "images").mkdir(parents=True, exist_ok=True)
    (root / "masks").mkdir(parents=True, exist_ok=True)
    for i in range(frames):
        # Shift time phase by evaluating the scenario at a fractional frame index.
        i_eff = min(max(i + t_shift * (frames - 1), 0.0), frames - 1)
        tx, ty, dx, dy, rx, ry = gen.centers_for_scenario(scenario, i_eff, frames)
        target = gen.ellipse_mask(width, height, tx + off[0], ty + off[1], rx, ry)
        distractor = gen.ellipse_mask(width, height, dx + off[2], dy + off[3], rx + 1, ry + 1)
        gen.make_frame(width, height, target, distractor, i).save(root / "images" / f"{i:04d}.png")
        Image.fromarray(target * 255).save(root / "masks" / f"{i:04d}.png")
    manifest = {"name": "synthetic_distractor_jitter", "scenario": scenario, "jitter": jitter,
                "frames": frames, "image_dir": "images", "mask_dir": "masks",
                "init_mask": "masks/0000.png", "width": width, "height": height}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--jitters", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    args = ap.parse_args()
    for j in args.jitters:
        for s in ("crossing", "occlusion", "scale"):
            render(Path(args.out) / f"{s}_j{j}", s, j)


if __name__ == "__main__":
    main()
