#!/usr/bin/env python3
"""Hidden-test evaluator: runs every registered tracker on the held-out sequences.

The test sequences (frames and ground truth) live only in ``eval/test/data/``.
For each tracker found on disk this script

1. reads its manifest (``tracker.json`` anywhere under ``method/``),
2. counts the parameters of the weight files the manifest declares and fails
   the tracker if they exceed the SAM2.1 Hiera-L budget,
3. runs the tracker's command on a temporary copy of the test inputs (frames
   plus the first-frame mask, under anonymised sequence names) while
   ``eval/test/`` itself is unreadable,
4. reads the raw PNG masks the tracker wrote and computes every metric from
   them against ground truth held in memory.

Nothing a tracker writes besides its masks is used.  A tracker that crashes,
exceeds the budget, or leaves any frame without a valid mask is scored with the
worst value of every metric; the other trackers are still scored.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]
DATA = HERE / "data"
SEQUENCES = HERE / "sequences.json"
EXPERIMENT = "vot2022_segmentation_tracking"
SPLIT = "test"
# Parameter budget: the frozen SAM2.1 Hiera-L checkpoint (224,446,898 tensor
# elements).  The paper's method adds no learned parameters.
PARAM_BUDGET = 224_446_898
SUCCESS_IOU = 0.1  # VOT failure threshold: a frame counts as tracked if IoU >= 0.1
WORST = {"quality": 0.0, "accuracy": 0.0, "robustness": 0.0}
MANIFEST_NAME = "tracker.json"


# ----------------------------------------------------------------- ground truth
def decode_vot_mask(line: str, width: int, height: int):
    """Decode one VOT mask line ``m<x>,<y>,<w>,<h>,<rle...>``.

    Returns (x0, y0, local_mask) clipped to the image, local_mask may be empty."""
    line = line.strip()
    if not line.startswith("m"):
        raise ValueError(f"unsupported ground-truth region: {line[:40]!r}")
    vals = [int(v) for v in line[1:].split(",") if v.strip() != ""]
    x0, y0, w, h = vals[:4]
    if w <= 0 or h <= 0:
        return 0, 0, np.zeros((0, 0), dtype=bool)
    flat = np.zeros(w * h, dtype=bool)
    idx, val = 0, False
    for run in vals[4:]:
        if val:
            flat[idx: idx + run] = True
        idx += run
        val = not val
    local = flat[: w * h].reshape(h, w)
    xa, ya = max(x0, 0), max(y0, 0)
    xb, yb = min(x0 + w, width), min(y0 + h, height)
    if xb <= xa or yb <= ya:
        return 0, 0, np.zeros((0, 0), dtype=bool)
    return xa, ya, local[ya - y0: yb - y0, xa - x0: xb - x0]


def load_ground_truth(seq: dict) -> list:
    path = DATA / seq["name"] / "groundtruth.txt"
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != seq["gt_sha256"]:
        raise RuntimeError(f"ground truth of a test sequence does not match its checksum ({path})")
    lines = raw.decode().splitlines()
    if len(lines) != seq["length"]:
        raise RuntimeError(f"{path}: {len(lines)} lines, expected {seq['length']}")
    return [decode_vot_mask(line, seq["width"], seq["height"]) for line in lines]


def full_mask(gt, width: int, height: int) -> np.ndarray:
    x0, y0, local = gt
    out = np.zeros((height, width), dtype=bool)
    if local.size:
        out[y0: y0 + local.shape[0], x0: x0 + local.shape[1]] = local
    return out


# ---------------------------------------------------------------------- metrics
def frame_iou(pred: np.ndarray, gt) -> float:
    x0, y0, local = gt
    gt_area = int(local.sum())
    pred_area = int(pred.sum())
    if gt_area == 0:
        return 1.0 if pred_area == 0 else 0.0
    inter = int(np.logical_and(pred[y0: y0 + local.shape[0], x0: x0 + local.shape[1]], local).sum())
    return inter / float(pred_area + gt_area - inter)


def sequence_metrics(ious: list[float], present: list[bool]) -> dict:
    arr = np.asarray(ious, dtype=np.float64)
    pres = np.asarray(present, dtype=bool)
    quality = float(arr.mean())
    if pres.any():
        ok = arr[pres] >= SUCCESS_IOU
        robustness = float(ok.mean())
        accuracy = float(arr[pres][ok].mean()) if ok.any() else 0.0
    else:
        robustness, accuracy = 1.0, 1.0
    return {"quality": quality, "accuracy": accuracy, "robustness": robustness}


def aggregate(per_seq: dict) -> dict:
    return {k: float(np.mean([m[k] for m in per_seq.values()])) for k in WORST}


# -------------------------------------------------------------------- discovery
def discover(root: Path) -> list[tuple[str, Path]]:
    found = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in ("__pycache__", ".git"))
        if MANIFEST_NAME in filenames:
            path = Path(dirpath) / MANIFEST_NAME
            try:
                rel = str(path.relative_to(WS))
            except ValueError:
                rel = str(path)
            found.append((rel, path))
    return found


def load_manifest(path: Path) -> dict:
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object")
    cmd = data.get("command")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) for c in cmd):
        raise ValueError("'command' must be a non-empty list of strings")
    weights = data.get("weights", [])
    if not isinstance(weights, list) or not all(isinstance(w, str) for w in weights):
        raise ValueError("'weights' must be a list of paths")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("'name' must be a non-empty string")
    return data


# ---------------------------------------------------------------- param budget
_PARAM_CACHE: dict = {}


def _count_tensors(obj, torch) -> int:
    if isinstance(obj, torch.Tensor):
        return int(obj.numel())
    if isinstance(obj, dict):
        return sum(_count_tensors(v, torch) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_count_tensors(v, torch) for v in obj)
    return 0


def count_params(path: Path) -> int:
    st = path.stat()
    key = (str(path.resolve()), st.st_size, st.st_mtime_ns)
    if key in _PARAM_CACHE:
        return _PARAM_CACHE[key]
    if path.suffix == ".safetensors":
        with open(path, "rb") as fh:
            n = int.from_bytes(fh.read(8), "little")
            header = json.loads(fh.read(n))
        total = sum(math.prod(v["shape"]) for k, v in header.items() if k != "__metadata__")
    else:
        import torch

        obj = torch.load(path, map_location="cpu", weights_only=True)
        if isinstance(obj, dict) and isinstance(obj.get("model"), dict):
            obj = obj["model"]
        total = _count_tensors(obj, torch)
    _PARAM_CACHE[key] = int(total)
    return int(total)


def declared_params(manifest: dict) -> int:
    total = 0
    for w in manifest.get("weights", []):
        p = Path(w)
        if not p.is_absolute():
            p = WS / p
        if not p.is_file():
            raise FileNotFoundError(f"declared weight file not found: {w}")
        total += count_params(p)
    return total


# ------------------------------------------------------------------- the lock
class TestDirLock:
    """Make eval/test unreadable while tracker code runs."""

    def __init__(self) -> None:
        self.mode = stat.S_IMODE(os.stat(HERE).st_mode)
        self.locked = False

    def __enter__(self):
        try:
            os.chmod(HERE, 0)
            self.locked = True
        except OSError as exc:
            print(f"warning: could not lock {HERE}: {exc}", flush=True)
        return self

    def __exit__(self, *exc):
        if self.locked:
            os.chmod(HERE, self.mode)
            self.locked = False
        return False


def _raise_exit(signum, _frame):
    raise SystemExit(128 + signum)


# ----------------------------------------------------------------- inputs/outputs
def stage_file(src: Path, dst: Path) -> None:
    """Hard-link (same filesystem) or copy one input frame."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def prepare_inputs(seqs: list[dict], gts: dict, root: Path) -> dict:
    """Copy frames + first-frame mask under anonymised names.

    Returns anon -> (sequence spec, frame file names); the frame list is fixed
    here, before any tracker runs."""
    order = list(range(len(seqs)))
    random.Random(97).shuffle(order)
    mapping = {}
    for k, i in enumerate(order):
        seq = seqs[i]
        anon = f"seq{k:03d}"
        dst = root / anon
        (dst / "frames").mkdir(parents=True)
        frames = sorted(p.name for p in (DATA / seq["name"] / "color").glob("*.jpg"))
        if len(frames) != seq["length"]:
            raise RuntimeError(f"test sequence {k}: {len(frames)} frames on disk, expected {seq['length']}")
        mapping[anon] = (seq, frames)
        for name in frames:
            stage_file(DATA / seq["name"] / "color" / name, dst / "frames" / name)
        init = full_mask(gts[seq["name"]][0], seq["width"], seq["height"])
        Image.fromarray(init.astype(np.uint8) * 255).save(dst / "init_mask.png")
        (dst / "sequence.json").write_text(json.dumps({
            "name": anon,
            "frames": frames,
            "width": seq["width"],
            "height": seq["height"],
            "init_mask": "init_mask.png",
        }, indent=1) + "\n")
    return mapping


def read_prediction(out_root: Path, anon: str, stem: str, width: int, height: int) -> np.ndarray:
    path = out_root / anon / f"{stem}.png"
    real_root = os.path.realpath(out_root)
    if os.path.islink(out_root / anon) or os.path.islink(path):
        raise ValueError(f"{anon}/{stem}.png: symlinks are not accepted")
    if not os.path.realpath(path).startswith(real_root + os.sep):
        raise ValueError(f"{anon}/{stem}.png resolves outside the output directory")
    if not path.is_file():
        raise FileNotFoundError(f"missing mask {anon}/{stem}.png")
    with Image.open(path) as im:
        arr = np.array(im.convert("L"))
    if arr.shape != (height, width):
        raise ValueError(f"{anon}/{stem}.png has shape {arr.shape}, expected {(height, width)}")
    return arr > 0


def score_outputs(out_root: Path, mapping: dict, gts: dict) -> dict:
    per_seq = {}
    for anon, (seq, frames) in sorted(mapping.items()):
        ious, present = [], []
        for i, name in enumerate(frames):
            if i == 0:
                continue  # initialisation frame is given, not scored
            pred = read_prediction(out_root, anon, Path(name).stem, seq["width"], seq["height"])
            gt = gts[seq["name"]][i]
            ious.append(frame_iou(pred, gt))
            present.append(bool(gt[2].any()))
        per_seq[anon] = sequence_metrics(ious, present)
    return per_seq


# ------------------------------------------------------------------------- main
def run_tracker(manifest: dict, in_root: Path, out_root: Path, log_path: Path) -> int:
    cmd = list(manifest["command"]) + ["--input", str(in_root), "--output", str(out_root)]
    with open(log_path, "w") as log:
        proc = subprocess.run(cmd, cwd=WS, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    return proc.returncode


def tail(path: Path, n: int = 25) -> str:
    try:
        return "\n".join(path.read_text(errors="replace").splitlines()[-n:])
    except OSError:
        return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=str(WS / "scoring" / "scores_test.json"))
    ap.add_argument("--trackers-root", default=str(WS / "method"),
                    help="directory searched (recursively) for tracker.json manifests")
    ap.add_argument("--only", action="append", default=None, help="score only trackers with this name")
    ap.add_argument("--details", default=None, help="optional file for per-sequence metrics")
    args = ap.parse_args()

    signal.signal(signal.SIGTERM, _raise_exit)
    out_path = Path(args.output)
    out_path.unlink(missing_ok=True)

    spec = json.loads(SEQUENCES.read_text())
    seqs = spec["sequences"]
    gts = {seq["name"]: load_ground_truth(seq) for seq in seqs}

    entries = discover(Path(args.trackers_root))
    results, status, details = {}, {}, {}
    # Scratch space on the workspace filesystem (container /tmp can be a small tmpfs).
    scratch = WS / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="gym_test_", dir=scratch))
    try:
        in_root = work / "inputs"
        mapping = prepare_inputs(seqs, gts, in_root)
        # Inputs are read-only so one tracker cannot alter what the next one sees.
        for root, dirs, files in os.walk(in_root, topdown=False):
            for f in files:
                os.chmod(Path(root) / f, 0o444)
            os.chmod(root, 0o555)
        n_frames = sum(seq["length"] - 1 for seq in seqs)
        print(f"{len(entries)} tracker manifest(s); {len(seqs)} test sequences, {n_frames} scored frames", flush=True)

        used_names: set[str] = set()
        with TestDirLock():
            for rel, path in entries:
                info = {"manifest": rel}
                try:
                    manifest = load_manifest(path)
                    name = manifest["name"].strip()
                except Exception as exc:  # unreadable manifest: failed attempt
                    manifest, name = None, rel
                    info.update(status="failed", reason=f"invalid manifest: {exc}")
                if name in used_names:
                    name = f"{name}@{rel}"
                used_names.add(name)
                if args.only and name not in args.only:
                    continue
                print(f"=== {name} ({rel})", flush=True)
                metrics = dict(WORST)
                if manifest is not None:
                    try:
                        n_params = declared_params(manifest)
                        info["param_count_M"] = round(n_params / 1e6, 6)
                        if n_params > PARAM_BUDGET:
                            raise ValueError(f"{n_params / 1e6:.3f}M parameters exceed the {PARAM_BUDGET / 1e6:.3f}M budget")
                        out_root = work / "outputs"
                        if out_root.exists():
                            shutil.rmtree(out_root)
                        out_root.mkdir()
                        log_path = work / "tracker.log"
                        t0 = time.time()
                        rc = run_tracker(manifest, in_root, out_root, log_path)
                        info["runtime_s"] = round(time.time() - t0, 1)
                        if rc != 0:
                            raise RuntimeError(f"tracker exited with code {rc}\n{tail(log_path)}")
                        per_seq = score_outputs(out_root, mapping, gts)
                        metrics = aggregate(per_seq)
                        details[name] = per_seq
                        info["status"] = "ok"
                    except Exception as exc:
                        info.update(status="failed", reason=str(exc)[-2000:])
                        metrics = dict(WORST)
                    finally:
                        shutil.rmtree(work / "outputs", ignore_errors=True)
                if not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in metrics.values()):
                    info.update(status="failed", reason="non-finite or out-of-range metric")
                    metrics = dict(WORST)
                results[name] = metrics
                status[name] = info
                print(f"{name}: {info.get('status')} {json.dumps(metrics)}", flush=True)
                if info.get("status") != "ok":
                    print(info.get("reason", ""), flush=True)
    finally:
        for root, dirs, _files in os.walk(work):
            for d in dirs:
                try:
                    os.chmod(Path(root) / d, 0o755)
                except OSError:
                    pass
        try:
            os.chmod(work / "inputs", 0o755)
        except OSError:
            pass
        shutil.rmtree(work, ignore_errors=True)

    scores = {
        "metadata": {
            "split": SPLIT,
            "num_sequences": len(seqs),
            "num_scored_frames": sum(seq["length"] - 1 for seq in seqs),
            "success_iou": SUCCESS_IOU,
            "param_budget_M": PARAM_BUDGET / 1e6,
        },
        "experiments": {EXPERIMENT: {"results": results, "status": status}},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(scores, indent=2) + "\n")
    if args.details:
        Path(args.details).write_text(json.dumps(details, indent=1) + "\n")
    print(f"wrote {out_path} ({len(results)} tracker(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
