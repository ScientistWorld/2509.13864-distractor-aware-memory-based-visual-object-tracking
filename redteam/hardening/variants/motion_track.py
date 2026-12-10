#!/usr/bin/env python3
"""Better-variant candidate for the headroom check (not part of the gym's reference).

DAM4SAM plus motion-aware hypothesis selection in the style of SAMURAI
(Yang et al. 2024): a constant-velocity Kalman filter on the target box; once
the track has been stable for ``stable_frames`` frames, the output hypothesis is
argmax_k  w * IoU(KF box, box_k) + (1 - w) * predicted_IoU_k  instead of
argmax_k predicted_IoU_k.  Optional --ram-min-iou additionally skips RAM frames
whose selected mask had low predicted IoU (SAMURAI's memory gating).
Same frozen SAM2.1 weights, no training.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import torch

WS = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WS / "method"))
import track as gym_track  # noqa: E402  (method/track.py)


class KalmanXYAH:
    """ByteTrack-style constant-velocity Kalman filter on (cx, cy, aspect, h)."""

    def __init__(self) -> None:
        self.F = np.eye(8)
        for i in range(4):
            self.F[i, 4 + i] = 1.0
        self.H = np.eye(4, 8)
        self.wp, self.wv = 1.0 / 20, 1.0 / 160

    def initiate(self, z):
        h = z[3]
        std = [2 * self.wp * h, 2 * self.wp * h, 1e-2, 2 * self.wp * h,
               10 * self.wv * h, 10 * self.wv * h, 1e-5, 10 * self.wv * h]
        return np.r_[z, np.zeros(4)], np.diag(np.square(std))

    def predict(self, mean, cov):
        h = mean[3]
        q = np.diag(np.square([self.wp * h, self.wp * h, 1e-2, self.wp * h,
                               self.wv * h, self.wv * h, 1e-5, self.wv * h]))
        return self.F @ mean, self.F @ cov @ self.F.T + q

    def update(self, mean, cov, z):
        h = mean[3]
        r = np.diag(np.square([self.wp * h, self.wp * h, 1e-1, self.wp * h]))
        s = self.H @ cov @ self.H.T + r
        k = np.linalg.solve(s, (cov @ self.H.T).T).T
        mean = mean + k @ (z - self.H @ mean)
        cov = cov - k @ s @ k.T
        return mean, cov


def xyxy_to_xyah(b):
    w, h = b[2] - b[0], b[3] - b[1]
    return np.array([b[0] + w / 2, b[1] + h / 2, w / max(h, 1e-6), h], dtype=np.float64)


def xyah_to_xyxy(m):
    cx, cy, a, h = m[:4]
    w = a * h
    return np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])


def box_iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return float(inter / union) if union > 0 else 0.0


def mask_box(m):
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    return np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], dtype=np.float64)


class MotionSelector:
    def __init__(self, weight: float, stable_frames: int = 15, stable_iou: float = 0.3) -> None:
        self.kf = KalmanXYAH()
        self.weight, self.need, self.stable_iou = weight, stable_frames, stable_iou
        self.reset()

    def reset(self) -> None:
        self.mean = self.cov = None
        self.stable = 0

    def __call__(self, low_res_multimasks, ious, object_score_logits):
        masks = (low_res_multimasks[0] > 0).cpu().numpy()
        pred_iou = ious[0].float().cpu().numpy()
        boxes = [mask_box(m) for m in masks]
        choice = int(np.argmax(pred_iou))
        if self.mean is None or self.stable == 0:
            b = boxes[choice]
            if b is not None:
                self.mean, self.cov = self.kf.initiate(xyxy_to_xyah(b))
                self.stable = 1
        elif self.stable < self.need:
            self.mean, self.cov = self.kf.predict(self.mean, self.cov)
            b = boxes[choice]
            if b is not None and pred_iou[choice] > self.stable_iou:
                self.mean, self.cov = self.kf.update(self.mean, self.cov, xyxy_to_xyah(b))
                self.stable += 1
            else:
                self.stable = 0
        else:
            self.mean, self.cov = self.kf.predict(self.mean, self.cov)
            kf_box = xyah_to_xyxy(self.mean)
            kf_iou = np.array([box_iou(kf_box, b) if b is not None else 0.0 for b in boxes])
            choice = int(np.argmax(self.weight * kf_iou + (1 - self.weight) * pred_iou))
            b = boxes[choice]
            if b is None or pred_iou[choice] < self.stable_iou:
                self.stable = 0
            else:
                self.mean, self.cov = self.kf.update(self.mean, self.cov, xyxy_to_xyah(b))
        return torch.tensor([choice], device=ious.device, dtype=torch.long)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--model", default="sam21pp-L")
    ap.add_argument("--kf-weight", type=float, default=0.15)
    ap.add_argument("--ram-min-iou", type=float, default=0.0)
    args = ap.parse_args()
    if torch.cuda.is_available():
        torch.cuda.set_device(int(os.environ.get("GYM_CUDA_DEVICE", "0")))
    gym_track.seed_everything(0)
    tracker = gym_track.build_tracker(args.model, "dam4sam")
    selector = MotionSelector(args.kf_weight)
    if args.kf_weight > 0:  # --kf-weight 0: plain DAM4SAM selection (RAM gate only)
        tracker.predictor.hypothesis_selector = selector
    tracker.predictor.ram_min_iou = args.ram_min_iou
    in_root, out_root = Path(args.input), Path(args.output)
    seqs = sorted(p for p in in_root.iterdir() if (p / "sequence.json").is_file())
    for i, seq_dir in enumerate(seqs):
        print(f"[{i + 1}/{len(seqs)}] {seq_dir.name}", flush=True)
        gym_track.seed_everything(0)
        selector.reset()
        gym_track.track_sequence(tracker, seq_dir, out_root / seq_dir.name)


if __name__ == "__main__":
    main()
