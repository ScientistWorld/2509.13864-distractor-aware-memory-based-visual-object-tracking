#!/usr/bin/env python3
"""Visible train-split evaluator.

Runs every tracker registered on disk (a ``tracker.json`` manifest anywhere
under ``method/``) on the visible VOT2022 train sequences in
``data/downloads/vot2022/`` and scores the PNG masks it writes.  The interface
is the one the hidden test uses: the tracker command receives
``--input DIR --output DIR``; DIR holds one folder per sequence with
``sequence.json``, ``frames/`` and ``init_mask.png``; the tracker writes
``<output>/<sequence>/<frame stem>.png`` for every frame after the first.

Extra development options (not used by the hidden test):
  --only NAME               run only the named tracker(s)
  --keep-predictions DIR    keep the masks each tracker wrote (DIR/<name>/...)
  --predictions DIR --name N  score masks already on disk instead of running anything
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

WS = Path(__file__).resolve().parents[2]
TRAIN_LIST = WS / "data" / "vot2022" / "train_sequences.json"
TRAIN_ROOT = WS / "data" / "downloads" / "vot2022"
EXPERIMENT = "vot2022_segmentation_tracking"
BUDGET = 224_446_898            # tensor elements of the SAM2.1 Hiera-L checkpoint
SUCCESS_THRESHOLD = 0.1         # IoU at or above which a frame counts as tracked
WORST_VALUES = {"quality": 0.0, "accuracy": 0.0, "robustness": 0.0}


def parse_region(line: str, width: int, height: int) -> np.ndarray:
    """Full-frame boolean mask from a VOT ``m x,y,w,h,rle...`` line."""
    mask = np.zeros((height, width), dtype=bool)
    numbers = [int(t) for t in line.strip()[1:].split(",") if t.strip()]
    left, top, w, h = numbers[:4]
    if w <= 0 or h <= 0:
        return mask
    cells = np.zeros(w * h, dtype=bool)
    pos, on = 0, False
    for run in numbers[4:]:
        if on:
            cells[pos: pos + run] = True
        pos += run
        on = not on
    box = cells[: w * h].reshape(h, w)
    xs, ys = max(left, 0), max(top, 0)
    xe, ye = min(left + w, width), min(top + h, height)
    if xe > xs and ye > ys:
        mask[ys:ye, xs:xe] = box[ys - top: ye - top, xs - left: xe - left]
    return mask


class Sequence:
    def __init__(self, spec: dict):
        self.name = spec["name"]
        self.width, self.height = spec["width"], spec["height"]
        self.dir = TRAIN_ROOT / self.name
        self.frames = sorted(p.name for p in (self.dir / "color").glob("*.jpg"))
        lines = (self.dir / "groundtruth.txt").read_text().splitlines()
        if len(lines) != len(self.frames) or len(lines) != spec["length"]:
            raise RuntimeError(f"{self.name}: frames/ground truth incomplete; run scripts/download.sh")
        self.lines = lines

    def gt(self, i: int) -> np.ndarray:
        return parse_region(self.lines[i], self.width, self.height)


def evaluate_predictions(pred_root: Path, sequences: list[Sequence]) -> dict:
    """Per-sequence quality / accuracy / robustness from raw PNG masks."""
    real_root = os.path.realpath(pred_root)
    per_sequence = {}
    for seq in sequences:
        overlaps, visible = [], []
        for i in range(1, len(seq.frames)):
            path = pred_root / seq.name / (Path(seq.frames[i]).stem + ".png")
            if os.path.islink(path) or os.path.islink(path.parent):
                raise ValueError(f"{seq.name}/{path.name}: symlinks are not accepted")
            if not os.path.realpath(path).startswith(real_root + os.sep):
                raise ValueError(f"{seq.name}/{path.name}: outside the output directory")
            if not path.is_file():
                raise FileNotFoundError(f"missing mask {seq.name}/{path.name}")
            with Image.open(path) as im:
                pred = np.array(im.convert("L")) > 0
            if pred.shape != (seq.height, seq.width):
                raise ValueError(f"{seq.name}/{path.name}: shape {pred.shape} != {(seq.height, seq.width)}")
            gt = seq.gt(i)
            g, p = int(gt.sum()), int(pred.sum())
            if g == 0:
                overlaps.append(1.0 if p == 0 else 0.0)
            else:
                inter = int(np.logical_and(pred, gt).sum())
                overlaps.append(inter / float(g + p - inter))
            visible.append(g > 0)
        o = np.asarray(overlaps)
        v = np.asarray(visible)
        tracked = o[v] >= SUCCESS_THRESHOLD
        per_sequence[seq.name] = {
            "quality": float(o.mean()),
            "accuracy": float(o[v][tracked].mean()) if tracked.any() else (1.0 if not v.any() else 0.0),
            "robustness": float(tracked.mean()) if v.any() else 1.0,
        }
    return per_sequence


def summarize(per_sequence: dict) -> dict:
    return {k: float(np.mean([m[k] for m in per_sequence.values()])) for k in WORST_VALUES}


def find_manifests(root: Path) -> list[Path]:
    hits = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in ("__pycache__", ".git"))
        if "tracker.json" in filenames:
            hits.append(Path(dirpath) / "tracker.json")
    return hits


def weight_elements(path: Path) -> int:
    if path.suffix == ".safetensors":
        with open(path, "rb") as fh:
            size = int.from_bytes(fh.read(8), "little")
            header = json.loads(fh.read(size))
        return sum(math.prod(v["shape"]) for k, v in header.items() if k != "__metadata__")
    import torch

    state = torch.load(path, map_location="cpu", weights_only=True)
    if isinstance(state, dict) and isinstance(state.get("model"), dict):
        state = state["model"]

    def walk(x):
        if isinstance(x, torch.Tensor):
            return int(x.numel())
        if isinstance(x, dict):
            return sum(walk(v) for v in x.values())
        if isinstance(x, (list, tuple)):
            return sum(walk(v) for v in x)
        return 0

    return walk(state)


def stage_inputs(sequences: list[Sequence], root: Path) -> None:
    for seq in sequences:
        dst = root / seq.name
        (dst / "frames").mkdir(parents=True)
        for name in seq.frames:
            try:
                os.link(seq.dir / "color" / name, dst / "frames" / name)
            except OSError:
                shutil.copyfile(seq.dir / "color" / name, dst / "frames" / name)
        Image.fromarray(seq.gt(0).astype(np.uint8) * 255).save(dst / "init_mask.png")
        (dst / "sequence.json").write_text(json.dumps({
            "name": seq.name, "frames": seq.frames, "width": seq.width,
            "height": seq.height, "init_mask": "init_mask.png"}, indent=1) + "\n")


def write_scores(path: Path, sequences: list[Sequence], results: dict, status: dict) -> None:
    payload = {
        "metadata": {
            "split": "train",
            "num_sequences": len(sequences),
            "num_scored_frames": sum(len(s.frames) - 1 for s in sequences),
            "success_iou": SUCCESS_THRESHOLD,
            "param_budget_M": BUDGET / 1e6,
        },
        "experiments": {EXPERIMENT: {"results": results, "status": status}},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=str(WS / "scoring" / "scores_train.json"))
    ap.add_argument("--trackers-root", default=str(WS / "method"))
    ap.add_argument("--only", action="append", default=None)
    ap.add_argument("--keep-predictions", default=None)
    ap.add_argument("--predictions", default=None, help="score saved masks instead of running trackers")
    ap.add_argument("--name", default=None, help="result name for --predictions")
    ap.add_argument("--details", default=None, help="optional file for per-sequence metrics")
    args = ap.parse_args()
    signal.signal(signal.SIGTERM, lambda s, f: (_ for _ in ()).throw(SystemExit(128 + s)))

    out_path = Path(args.output)
    out_path.unlink(missing_ok=True)
    sequences = [Sequence(s) for s in json.loads(TRAIN_LIST.read_text())["sequences"]]
    results, status, details = {}, {}, {}

    if args.predictions:
        name = args.name or Path(args.predictions).name
        per_seq = evaluate_predictions(Path(args.predictions), sequences)
        results[name], details[name] = summarize(per_seq), per_seq
        status[name] = {"status": "ok", "source": "saved predictions"}
        write_scores(out_path, sequences, results, status)
        print(json.dumps(results, indent=2))
        return 0

    (WS / "tmp").mkdir(parents=True, exist_ok=True)  # container /tmp may be a small tmpfs
    workdir = Path(tempfile.mkdtemp(prefix="gym_train_", dir=WS / "tmp"))
    try:
        stage_inputs(sequences, workdir / "inputs")
        seen: set[str] = set()
        for manifest_path in find_manifests(Path(args.trackers_root)):
            rel = os.path.relpath(manifest_path, WS)
            entry = {"manifest": rel}
            scores = dict(WORST_VALUES)
            try:
                manifest = json.loads(manifest_path.read_text())
                name = str(manifest["name"]).strip()
                command = manifest["command"]
                if not name or not isinstance(command, list) or not command:
                    raise ValueError("manifest needs a non-empty 'name' and 'command' list")
            except Exception as exc:
                manifest, name = None, rel
                entry.update(status="failed", reason=f"invalid manifest: {exc}")
            if name in seen:
                name = f"{name}@{rel}"
            seen.add(name)
            if args.only and name not in args.only:
                continue
            print(f"=== {name} ({rel})", flush=True)
            if manifest is not None:
                out_dir = workdir / "outputs"
                shutil.rmtree(out_dir, ignore_errors=True)
                out_dir.mkdir()
                try:
                    total = 0
                    for w in manifest.get("weights", []):
                        wp = Path(w) if Path(w).is_absolute() else WS / w
                        if not wp.is_file():
                            raise FileNotFoundError(f"declared weight file not found: {w}")
                        total += weight_elements(wp)
                    entry["param_count_M"] = round(total / 1e6, 6)
                    if total > BUDGET:
                        raise ValueError(f"{total / 1e6:.3f}M parameters exceed the {BUDGET / 1e6:.3f}M budget")
                    log = workdir / "tracker.log"
                    started = time.time()
                    with open(log, "w") as fh:
                        rc = subprocess.run(list(command) + ["--input", str(workdir / "inputs"), "--output", str(out_dir)],
                                            cwd=WS, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT).returncode
                    entry["runtime_s"] = round(time.time() - started, 1)
                    if rc != 0:
                        lines = log.read_text(errors="replace").splitlines()[-25:]
                        raise RuntimeError(f"tracker exited with code {rc}\n" + "\n".join(lines))
                    per_seq = evaluate_predictions(out_dir, sequences)
                    scores, details[name] = summarize(per_seq), per_seq
                    entry["status"] = "ok"
                    if args.keep_predictions:
                        dst = Path(args.keep_predictions) / name
                        shutil.rmtree(dst, ignore_errors=True)
                        shutil.copytree(out_dir, dst)
                except Exception as exc:
                    entry.update(status="failed", reason=str(exc)[-2000:])
                    scores = dict(WORST_VALUES)
            if not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in scores.values()):
                entry.update(status="failed", reason="non-finite or out-of-range metric")
                scores = dict(WORST_VALUES)
            results[name], status[name] = scores, entry
            print(f"{name}: {entry.get('status')} {json.dumps(scores)}", flush=True)
            if entry.get("status") != "ok":
                print(entry.get("reason", ""), flush=True)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    write_scores(out_path, sequences, results, status)
    if args.details:
        Path(args.details).write_text(json.dumps(details, indent=1) + "\n")
    print(f"wrote {out_path} ({len(results)} tracker(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
