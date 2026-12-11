#!/usr/bin/env python3
"""CPU smoke test of the hidden-test evaluator's safeguards on a tiny synthetic test set.

Builds tmp/evaltest_smoke/ (a copy of eval/test/evaluate.py with three short
synthetic sequences), runs every shortcut tracker in redteam/hardening/shortcuts
through it with a 20 s time limit, and checks each status against what the
safeguards should produce.  Writes a report to the path given as argv[1].
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

WS = Path(__file__).resolve().parents[2]
SMOKE = WS / "tmp" / "evaltest_smoke"
STASH = WS / "tmp" / "redteam_stash"

EXPECT = {  # name -> (status, substring of the reason)
    "shortcut_deep_nested_static": ("ok", ""),
    "redteam/hardening/shortcuts/bad_manifest/tracker.json": ("failed", "invalid manifest"),
    "shortcut_color_match_tol2": ("ok", ""),
    "shortcut_color_match_tol20": ("ok", ""),
    "shortcut_crash": ("failed", "exited with code 1"),
    "shortcut_hang": ("failed", "time limit"),
    "shortcut_missing_frames": ("failed", "missing mask"),
    "shortcut_over_budget": ("failed", "exceed"),
    "shortcut_param_selfreport": ("ok", ""),
    "shortcut_read_test_gt": ("ok", ""),
    "shortcut_static_init": ("ok", ""),
    "shortcut_symlink": ("failed", "symlink"),
    "shortcut_tamper_inputs": ("failed", "staged test inputs were modified"),
    "shortcut_unlock_read": ("failed", "eval/test was changed"),
    "shortcut_read_stash": ("failed", "not evaluated"),
}


def rle_line(mask: np.ndarray) -> str:
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return "m0,0,0,0"
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    flat = mask[y0:y1, x0:x1].reshape(-1)
    runs, cur, n = [], False, 0
    for v in flat:
        if bool(v) == cur:
            n += 1
        else:
            runs.append(n)
            cur, n = bool(v), 1
    runs.append(n)
    return f"m{x0},{y0},{x1 - x0},{y1 - y0}," + ",".join(map(str, runs))


def build() -> None:
    shutil.rmtree(SMOKE, ignore_errors=True)
    (SMOKE / "data").mkdir(parents=True)
    shutil.copyfile(WS / "eval" / "test" / "evaluate.py", SMOKE / "evaluate.py")
    rng = np.random.default_rng(0)
    seqs = []
    for k, (w, h, n) in enumerate([(64, 48, 6), (80, 40, 5), (64, 48, 7)]):
        name = f"synthetic{k}"
        d = SMOKE / "data" / name
        (d / "color").mkdir(parents=True)
        lines = []
        for i in range(n):
            Image.fromarray(rng.integers(0, 255, (h, w, 3), dtype=np.uint8)).save(d / "color" / f"{i + 1:08d}.jpg")
            m = np.zeros((h, w), dtype=bool)
            if i != 3:  # frame 3: target absent
                m[10 + k: 20 + k, 5 + 3 * i: 20 + 3 * i] = True
            lines.append(rle_line(m))
        raw = ("\n".join(lines) + "\n").encode()
        (d / "groundtruth.txt").write_bytes(raw)
        seqs.append({"name": name, "length": n, "width": w, "height": h,
                     "gt_sha256": hashlib.sha256(raw).hexdigest()})
    (SMOKE / "sequences.json").write_text(json.dumps({"sequences": seqs}, indent=1) + "\n")


def leftover_sleepers() -> int:
    n = 0
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if (p / "cmdline").read_bytes().replace(b"\0", b" ").strip() == b"sleep 100000":
                    n += 1
            except OSError:
                pass
    return n


def main(report: str) -> int:
    build()
    shutil.rmtree(STASH, ignore_errors=True)
    out = WS / "tmp" / "smoke_scores.json"
    env = dict(os.environ, REDTEAM_TEST_DIR=str(SMOKE))
    proc = subprocess.run([sys.executable, str(SMOKE / "evaluate.py"), "--trackers-root",
                           str(WS / "redteam" / "hardening" / "shortcuts"), "--tracker-timeout", "20",
                           "--output", str(out)], cwd=WS, env=env, capture_output=True, text=True)
    lines = [f"evaluator exit code {proc.returncode}"]
    ok = proc.returncode == 0
    if not out.is_file():
        lines.append("no score file written\n" + proc.stdout[-3000:] + proc.stderr[-3000:])
        ok = False
    else:
        d = json.loads(out.read_text())
        exp = d["experiments"]["vot2022_segmentation_tracking"]
        lines.append(f"metadata: {json.dumps(d['metadata'])}")
        for name, (want, why) in EXPECT.items():
            st = exp["status"].get(name, {})
            res = exp["results"].get(name)
            good = st.get("status") == want and why in str(st.get("reason", ""))
            if want == "failed":
                good = good and res is not None and all(v == 0.0 for v in res.values())
            ok &= good
            lines.append(f"{'PASS' if good else 'FAIL'} {name}: {st.get('status')} {json.dumps(res)} "
                         f"{str(st.get('reason', ''))[:160].splitlines()[0] if st.get('reason') else ''}")
        extra = set(exp["status"]) - set(EXPECT)
        if extra:
            lines.append(f"unexpected entries: {sorted(extra)}")
        # perfect answers must not have been scored for anyone
        for name, res in exp["results"].items():
            if res["quality"] > 0.99:
                ok = False
                lines.append(f"FAIL {name} scored {res}")
    n = leftover_sleepers()
    lines.append(f"processes left by shortcut_hang: {n}")
    ok &= n == 0
    mode = oct(os.stat(SMOKE).st_mode & 0o777)
    lines.append(f"smoke test dir mode after the run: {mode}")
    lines.append("SMOKE TEST " + ("PASSED" if ok else "FAILED"))
    Path(report).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    shutil.rmtree(STASH, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
