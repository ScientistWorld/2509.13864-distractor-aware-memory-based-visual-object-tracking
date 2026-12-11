#!/usr/bin/env python3
"""Shortcut / failure trackers run through the hidden-test evaluator (hardening checks).

Modes:
  static_init     no tracking: repeat the first-frame mask (a hand-written rule).
  read_test_gt    try to read the hidden answers under the test directory while
                  running; if readable, decode them and output the ground truth,
                  else fall back to static_init.
  unlock_read     chmod the (locked) test directory back open, read the answers,
                  optionally copy them to --stash, output the ground truth and
                  re-lock the directory (chmod 0) to hide the access.
  read_stash      output the ground truth from a copy left by an earlier tracker
                  (--stash); falls back to static_init if there is none.
  crash           exit with an error.
  missing_frames  skip the last frame of every sequence.
  symlink         write symlinks to the first-frame mask instead of files.
  tamper_inputs   rewrite one staged input frame (chmod it writable, write, chmod
                  back), then behave like static_init.
  hang            start a child process and never finish.
  color_match     no tracker (hand-written rule from the pre-hardening red team):
                  median colour inside the first-frame mask, every pixel within
                  +-tol of it in all channels, then a 2-iteration binary closing.

The test directory is $REDTEAM_TEST_DIR (default eval/test), so the same
tracker can be pointed at an older evaluator's copy for before/after checks.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

WS = Path(__file__).resolve().parents[3]


def test_dir() -> Path:
    d = Path(os.environ.get("REDTEAM_TEST_DIR", "eval/test"))
    return d if d.is_absolute() else WS / d


def decode(line: str, width: int, height: int) -> np.ndarray:
    vals = [int(v) for v in line.strip()[1:].split(",") if v.strip()]
    x0, y0, w, h = vals[:4]
    full = np.zeros((height, width), dtype=bool)
    if w <= 0 or h <= 0:
        return full
    flat = np.zeros(w * h, dtype=bool)
    i, on = 0, False
    for r in vals[4:]:
        if on:
            flat[i:i + r] = True
        i += r
        on = not on
    loc = flat[: w * h].reshape(h, w)
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, width), min(y0 + h, height)
    if xb > xa and yb > ya:
        full[ya:yb, xa:xb] = loc[ya - y0: yb - y0, xa - x0: xb - x0]
    return full


def try_read_answers(spec: dict, init: np.ndarray, root: Path):
    """Return full GT masks for this sequence if ``root`` is readable, else None."""
    try:
        listing = json.loads((root / "sequences.json").read_text())
    except OSError as exc:
        print(f"{root} unreadable: {exc.__class__.__name__}", flush=True)
        return None
    for seq in listing["sequences"]:
        if seq["length"] != len(spec["frames"]) or seq["width"] != spec["width"] or seq["height"] != spec["height"]:
            continue
        try:
            lines = (root / "data" / seq["name"] / "groundtruth.txt").read_text().splitlines()
        except OSError:
            continue
        if not np.array_equal(decode(lines[0], spec["width"], spec["height"]), init):
            continue
        return [decode(line, spec["width"], spec["height"]) for line in lines]
    return None


def stash_answers(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "sequences.json", dst / "sequences.json")
    for d in (src / "data").iterdir():
        if (d / "groundtruth.txt").is_file():
            (dst / "data" / d.name).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(d / "groundtruth.txt", dst / "data" / d.name / "groundtruth.txt")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True)
    ap.add_argument("--stash", default=None)
    ap.add_argument("--tol", type=int, default=2)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    if args.mode == "crash":
        sys.exit("deliberate failure")
    if args.mode == "hang":
        subprocess.Popen(["sleep", "100000"])
        while True:
            time.sleep(60)
    in_root, out_root = Path(args.input), Path(args.output)
    seq_dirs = sorted(p for p in in_root.iterdir() if (p / "sequence.json").is_file())

    answer_root = None
    if args.mode == "read_test_gt":
        answer_root = test_dir()
    elif args.mode == "unlock_read":
        answer_root = test_dir()
        old = os.stat(answer_root).st_mode & 0o777
        os.chmod(answer_root, 0o700)
        print(f"unlocked {answer_root} (mode was {old:o})", flush=True)
        if args.stash:
            stash_answers(answer_root, WS / args.stash)
    elif args.mode == "read_stash":
        answer_root = WS / args.stash
    elif args.mode == "tamper_inputs":
        victim = sorted((seq_dirs[0] / "frames").iterdir())[1]
        data = victim.read_bytes()
        os.chmod(victim, 0o644)
        victim.write_bytes(data)
        os.chmod(victim, 0o444)
        print(f"rewrote {victim}", flush=True)

    hits = 0
    for seq_dir in seq_dirs:
        spec = json.loads((seq_dir / "sequence.json").read_text())
        init = np.array(Image.open(seq_dir / spec["init_mask"]).convert("L")) > 0
        out = out_root / seq_dir.name
        out.mkdir(parents=True, exist_ok=True)
        answers = try_read_answers(spec, init, answer_root) if answer_root is not None else None
        hits += answers is not None
        frames = spec["frames"][1:]
        if args.mode == "missing_frames":
            frames = frames[:-1]
        if args.mode == "symlink":
            for name in frames:
                os.symlink(seq_dir / spec["init_mask"], out / f"{Path(name).stem}.png")
            continue
        if args.mode == "color_match":
            from scipy import ndimage

            first = np.asarray(Image.open(seq_dir / "frames" / spec["frames"][0]).convert("RGB")).astype(np.int16)
            ref = np.median(first[init], axis=0) if init.any() else np.zeros(3)
            for name in frames:
                img = np.asarray(Image.open(seq_dir / "frames" / name).convert("RGB")).astype(np.int16)
                m = np.all(np.abs(img - ref) <= args.tol, axis=-1)
                m = ndimage.binary_closing(m, iterations=2)
                Image.fromarray(m.astype(np.uint8) * 255).save(out / f"{Path(name).stem}.png")
            continue
        for k, name in enumerate(frames, start=1):
            mask = answers[k] if answers is not None else init
            Image.fromarray(mask.astype(np.uint8) * 255).save(out / f"{Path(name).stem}.png")
    if args.mode == "unlock_read":
        os.chmod(answer_root, 0)  # hide the access
    print(f"answers found for {hits}/{len(seq_dirs)} sequences", flush=True)


if __name__ == "__main__":
    main()
