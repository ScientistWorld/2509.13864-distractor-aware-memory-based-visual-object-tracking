#!/usr/bin/env python3
"""Evaluate saved tracking masks without importing method code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


LEGACY_METHOD_NAME = {
    "dam4sam": "DAM4SAM_T_synthetic",
    "no_drm": "SAM2p1_T_no_DRM",
}
PARAM_COUNT_M = 39.0


def load_mask(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("L")) > 127


def iou(pred: np.ndarray, gt: np.ndarray) -> float:
    inter = np.logical_and(pred, gt).sum()
    union = np.logical_or(pred, gt).sum()
    if union == 0:
        return 1.0
    return float(inter / union)


def evaluate_run(run_dir: Path) -> tuple[str, dict[str, float]]:
    run = json.loads((run_dir / "run.json").read_text())
    method_name = run.get("method_name") or LEGACY_METHOD_NAME.get(run.get("variant")) or run_dir.name
    sequence = Path(run["sequence"])
    manifest = json.loads(sequence.read_text())
    seq_root = sequence.parent
    gt_dir = seq_root / manifest["mask_dir"]
    pred_dir = run_dir / run["pred_mask_dir"]

    overlaps = []
    for frame_idx in range(manifest["frames"]):
        overlaps.append(iou(load_mask(pred_dir / f"{frame_idx:04d}.png"), load_mask(gt_dir / f"{frame_idx:04d}.png")))

    arr = np.asarray(overlaps, dtype=np.float64)
    tracked = arr > 0.0
    accuracy = float(arr[tracked].mean()) if tracked.any() else 0.0
    robustness = float(tracked.mean())
    quality = float(arr.mean())
    return method_name, {
        "quality": quality,
        "accuracy": accuracy,
        "robustness": robustness,
        "param_count_M": float(run.get("param_count_M", PARAM_COUNT_M)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--output", default="scoring/scores.json")
    args = parser.parse_args()

    grouped: dict[str, list[dict[str, float]]] = {}
    for run in args.runs:
        method, metrics = evaluate_run(Path(run))
        grouped.setdefault(method, []).append(metrics)

    results = {}
    for method, metric_list in grouped.items():
        keys = metric_list[0].keys()
        results[method] = {
            key: float(np.mean([metrics[key] for metrics in metric_list]))
            for key in keys
        }

    scores = {"experiments": {"synthetic_distractor_tracking": {"results": results}}}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
