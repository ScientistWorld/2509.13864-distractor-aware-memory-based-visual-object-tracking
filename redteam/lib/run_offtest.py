#!/usr/bin/env python3
"""Track every jittered sequence with one tracker configuration (one process) and
score it with the gym's metric definitions on all frames 1..17 and on the test
frames (2,4,...,16). Off-test diagnostic only; nothing is written to scoring/.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

WS = Path("/home/user")
sys.path.insert(0, str(WS / "redteam/lib"))
from run_variant import BACKBONES  # noqa: E402

spec = importlib.util.spec_from_file_location("test_slice", WS / "eval/test/evaluate_masks_slice.py")
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)


def load_mask(p: Path) -> np.ndarray:
    return (np.array(Image.open(p).convert("L")) > 127).astype(np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-root", required=True)
    ap.add_argument("--tracker-name", default="sam21pp-T")
    ap.add_argument("--variant", default="dam4sam", choices=["dam4sam", "no_drm"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    repo = WS / "method/DAM4SAM"
    sys.path.insert(0, str(repo))
    os.chdir(repo)
    import dam4sam_tracker as dt  # noqa: E402

    ckpt, cfg = BACKBONES[args.tracker_name]
    dt.determine_tracker = lambda _name: (str(ckpt), cfg)
    tracker = dt.DAM4SAMTracker(args.tracker_name)
    if args.variant == "no_drm":
        tracker.predictor.add_to_drm = lambda *_a, **_k: None

    results = {}
    for seq in sorted(Path(args.gen_root).glob("*/manifest.json")):
        random.seed(0); np.random.seed(0); torch.manual_seed(0); torch.cuda.manual_seed_all(0)
        man = json.loads(seq.read_text())
        root = seq.parent
        tracker.initialize(Image.open(root / "images/0000.png").convert("RGB"), load_mask(root / "masks/0000.png"))
        ious = []
        for i in range(1, man["frames"]):
            pred = tracker.track(Image.open(root / f"images/{i:04d}.png").convert("RGB"))["pred_mask"].astype(bool)
            ious.append(ts.iou(pred, load_mask(root / f"masks/{i:04d}.png").astype(bool)))
        ious = np.array(ious)
        test = np.array([ious[i - 1] for i in ts.FRAME_INDICES])
        results[root.name] = {
            "quality_all": float(ious.mean()),
            "quality_test_frames": float(test.mean()),
            "distractor_phase_quality_test": float(test[np.array(ts.FRAME_INDICES) >= ts.DISTRACTOR_PHASE_START].mean()),
            "robustness_all": float((ious > 0).mean()),
            "drm_updates": len(tracker.inference_state["adds_in_drm_per_obj"].get(0, [])),
        }
        print(root.name, results[root.name], flush=True)
    Path(args.out).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
