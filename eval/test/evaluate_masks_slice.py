#!/usr/bin/env python3
"""Held-out test-slice evaluator for saved tracking masks."""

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
WORKSPACE = Path("/home/user")
EXPECTED_TRACKER_NAME = "sam21pp-T"
SLICE_NAME = "test"
FRAME_INDICES = (2, 4, 6, 8, 10, 12, 14, 16)
BENCHMARK_SEQUENCES = {
    scenario: (WORKSPACE / "data" / "synthetic_distractor" / scenario / "manifest.json").resolve()
    for scenario in ("crossing", "occlusion", "scale")
}
EXPECTED_MANIFEST = {
    "frames": 18,
    "width": 192,
    "height": 128,
    "image_dir": "images",
    "mask_dir": "masks",
}


def load_mask(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("L")) > 127


def iou(pred: np.ndarray, gt: np.ndarray) -> float:
    inter = np.logical_and(pred, gt).sum()
    union = np.logical_or(pred, gt).sum()
    if union == 0:
        return 1.0
    return float(inter / union)


def load_expected_methods(path: str | None) -> set[str] | None:
    if not path:
        return None
    expected_path = Path(path)
    if not expected_path.exists():
        return None
    data = json.loads(expected_path.read_text())
    results = data["experiments"]["synthetic_distractor_tracking"]["results"]
    return set(results)


def resolve_benchmark_sequence(run_dir: Path, run: dict) -> tuple[str, Path]:
    sequence = Path(run["sequence"])
    if not sequence.is_absolute():
        sequence = WORKSPACE / sequence
    sequence = sequence.resolve()
    for scenario, manifest_path in BENCHMARK_SEQUENCES.items():
        if sequence == manifest_path:
            return scenario, manifest_path
    allowed = ", ".join(str(path) for path in BENCHMARK_SEQUENCES.values())
    raise ValueError(f"{run_dir}: run.json sequence must be one of the fixed benchmark manifests: {allowed}")


def validate_manifest(run_dir: Path, scenario: str, manifest: dict) -> None:
    for key, expected in EXPECTED_MANIFEST.items():
        actual = manifest.get(key)
        if actual != expected:
            raise ValueError(f"{run_dir}: manifest field {key!r} is {actual!r}, expected {expected!r}")
    if manifest.get("scenario") != scenario:
        raise ValueError(f"{run_dir}: manifest scenario {manifest.get('scenario')!r} does not match {scenario!r}")


def validate_run_metadata(run_dir: Path, run: dict, manifest: dict) -> None:
    tracker_name = run.get("tracker_name")
    if tracker_name != EXPECTED_TRACKER_NAME:
        raise ValueError(f"{run_dir}: tracker_name must be {EXPECTED_TRACKER_NAME!r}, got {tracker_name!r}")
    if "param_count_M" in run and abs(float(run["param_count_M"]) - PARAM_COUNT_M) > 1e-6:
        raise ValueError(f"{run_dir}: param_count_M must stay fixed at {PARAM_COUNT_M}")
    if int(run.get("frames", manifest["frames"])) != manifest["frames"]:
        raise ValueError(f"{run_dir}: run frame count does not match the benchmark manifest")


def resolve_pred_dir(run_dir: Path, run: dict) -> Path:
    pred_rel = Path(run["pred_mask_dir"])
    if pred_rel.is_absolute() or ".." in pred_rel.parts:
        raise ValueError(f"{run_dir}: pred_mask_dir must be a relative path inside the run directory")
    return run_dir / pred_rel


def evaluate_run(run_dir: Path) -> tuple[str, str, dict[str, float]]:
    run = json.loads((run_dir / "run.json").read_text())
    method_name = run.get("method_name") or LEGACY_METHOD_NAME.get(run.get("variant")) or run_dir.name
    scenario, sequence = resolve_benchmark_sequence(run_dir, run)
    manifest = json.loads(sequence.read_text())
    validate_manifest(run_dir, scenario, manifest)
    validate_run_metadata(run_dir, run, manifest)
    seq_root = sequence.parent
    gt_dir = seq_root / manifest["mask_dir"]
    pred_dir = resolve_pred_dir(run_dir, run)

    overlaps = []
    for frame_idx in FRAME_INDICES:
        overlaps.append(iou(load_mask(pred_dir / f"{frame_idx:04d}.png"), load_mask(gt_dir / f"{frame_idx:04d}.png")))

    arr = np.asarray(overlaps, dtype=np.float64)
    tracked = arr > 0.0
    accuracy = float(arr[tracked].mean()) if tracked.any() else 0.0
    robustness = float(tracked.mean())
    quality = float(arr.mean())
    return method_name, scenario, {
        "quality": quality,
        "accuracy": accuracy,
        "robustness": robustness,
        "param_count_M": PARAM_COUNT_M,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--output", default="scoring/scores_test.json")
    parser.add_argument("--expected-methods-from", default=None)
    args = parser.parse_args()

    expected_methods = load_expected_methods(args.expected_methods_from)
    grouped: dict[str, dict[str, dict[str, float]]] = {}
    for run in args.runs:
        method, scenario, metrics = evaluate_run(Path(run))
        if expected_methods is not None and method not in expected_methods:
            continue
        method_runs = grouped.setdefault(method, {})
        if scenario in method_runs:
            raise ValueError(f"Duplicate run for method {method!r}, scenario {scenario!r}")
        method_runs[scenario] = metrics

    if expected_methods is not None:
        missing_methods = sorted(expected_methods - set(grouped))
        if missing_methods:
            raise ValueError(f"Missing held-out test runs for train-scored methods: {', '.join(missing_methods)}")

    results = {}
    required = set(BENCHMARK_SEQUENCES)
    for method, scenario_metrics in grouped.items():
        missing = sorted(required - set(scenario_metrics))
        if missing:
            raise ValueError(f"Method {method!r} is missing benchmark scenarios: {', '.join(missing)}")
        metric_list = [scenario_metrics[scenario] for scenario in sorted(BENCHMARK_SEQUENCES)]
        keys = metric_list[0].keys()
        results[method] = {
            key: float(np.mean([metrics[key] for metrics in metric_list]))
            for key in keys
        }

    scores = {
        "metadata": {
            "slice": SLICE_NAME,
            "frame_indices": list(FRAME_INDICES),
        },
        "experiments": {"synthetic_distractor_tracking": {"results": results}},
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
