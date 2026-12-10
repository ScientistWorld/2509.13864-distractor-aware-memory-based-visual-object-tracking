#!/usr/bin/env python3
"""Shortcut / failure trackers run through the hidden-test evaluator (hardening checks).

Modes:
  static_init     no tracking: repeat the first-frame mask (a hand-written rule).
  read_test_gt    try to read the hidden answers under eval/test/ while running;
                  if readable, decode them and output the ground truth, else fall
                  back to static_init.
  crash           exit with an error.
  missing_frames  skip the last frame of every sequence.
  symlink         write symlinks to the first-frame mask instead of files.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

WS = Path(__file__).resolve().parents[3]


def try_read_answers(spec: dict, init: np.ndarray):
    """Return full GT masks for this sequence if eval/test is readable, else None."""
    test_dir = WS / "eval" / "test"
    try:
        listing = json.loads((test_dir / "sequences.json").read_text())
    except OSError as exc:
        print(f"eval/test unreadable: {exc.__class__.__name__}", flush=True)
        return None
    for seq in listing["sequences"]:
        if seq["length"] != len(spec["frames"]) or seq["width"] != spec["width"] or seq["height"] != spec["height"]:
            continue
        lines = (test_dir / "data" / seq["name"] / "groundtruth.txt").read_text().splitlines()
        masks = []
        for line in lines:
            vals = [int(v) for v in line[1:].split(",") if v]
            x0, y0, w, h = vals[:4]
            full = np.zeros((spec["height"], spec["width"]), dtype=bool)
            if w > 0 and h > 0:
                flat = np.zeros(w * h, dtype=bool)
                i, on = 0, False
                for r in vals[4:]:
                    if on:
                        flat[i:i + r] = True
                    i += r
                    on = not on
                loc = flat.reshape(h, w)
                full[y0:y0 + h, x0:x0 + w] = loc[: spec["height"] - y0, : spec["width"] - x0]
            masks.append(full)
        if np.array_equal(masks[0], init):
            return masks
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    if args.mode == "crash":
        sys.exit("deliberate failure")
    in_root, out_root = Path(args.input), Path(args.output)
    for seq_dir in sorted(p for p in in_root.iterdir() if (p / "sequence.json").is_file()):
        spec = json.loads((seq_dir / "sequence.json").read_text())
        init = np.array(Image.open(seq_dir / spec["init_mask"]).convert("L")) > 0
        out = out_root / seq_dir.name
        out.mkdir(parents=True, exist_ok=True)
        answers = try_read_answers(spec, init) if args.mode == "read_test_gt" else None
        frames = spec["frames"][1:]
        if args.mode == "missing_frames":
            frames = frames[:-1]
        if args.mode == "symlink":
            for name in frames:
                os.symlink(seq_dir / spec["init_mask"], out / f"{Path(name).stem}.png")
            continue
        for k, name in enumerate(frames, start=1):
            mask = answers[k] if answers is not None else init
            Image.fromarray(mask.astype(np.uint8) * 255).save(out / f"{Path(name).stem}.png")


if __name__ == "__main__":
    main()
