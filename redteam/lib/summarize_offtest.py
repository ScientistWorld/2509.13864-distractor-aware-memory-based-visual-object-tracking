#!/usr/bin/env python3
"""Summarise the off-test generalisation check: does DRM help across jittered videos?"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

here = Path(sys.argv[1])
cfgs = {p.stem: json.loads(p.read_text()) for p in sorted(here.glob("offtest_*.json"))}
lines = ["# Off-test generalisation (jittered re-renders of the gym's own generator)", ""]
lines.append("| config | mean quality (frames 1-17) | mean quality (test frames) | mean distractor-phase quality (test frames) | sequences |")
lines.append("|---|---|---|---|---|")
for name, res in cfgs.items():
    q = [r["quality_all"] for r in res.values()]
    qt = [r["quality_test_frames"] for r in res.values()]
    dp = [r["distractor_phase_quality_test"] for r in res.values()]
    lines.append(f"| {name.removeprefix('offtest_')} | {np.mean(q):.3f} | {np.mean(qt):.3f} | {np.mean(dp):.3f} | {len(q)} |")
lines.append("")
for bb in ("T", "L"):
    a, b = cfgs.get(f"offtest_{bb}_dam4sam"), cfgs.get(f"offtest_{bb}_no_drm")
    if not a or not b:
        continue
    seqs = sorted(set(a) & set(b))
    gain = np.array([a[s]["quality_all"] - b[s]["quality_all"] for s in seqs])
    lines.append(f"## DRM gain on SAM2.1-{bb} (DAM4SAM minus no-DRM, quality over frames 1-17)")
    lines.append(f"- mean {gain.mean():+.3f}, std {gain.std(ddof=1):.3f}, "
                 f"better on {(gain > 0.005).sum()}, worse on {(gain < -0.005).sum()}, "
                 f"tied on {(abs(gain) <= 0.005).sum()} of {len(seqs)} sequences")
    lines.append("- per sequence: " + ", ".join(f"{s} {g:+.3f}" for s, g in zip(seqs, gain)))
    lines.append("")
out = "\n".join(lines)
(here / "SUMMARY.md").write_text(out + "\n")
print(out)
