#!/usr/bin/env python3
"""Per-scenario hidden-test metrics for every run directory on disk (diagnostic only).

Uses the gym's own test-slice `evaluate_run` so the numbers are exactly the ones
that the hidden test averages; errors are recorded per run instead of aborting.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

WS = Path("/home/user")
spec = importlib.util.spec_from_file_location("test_slice", WS / "eval/test/evaluate_masks_slice.py")
test_slice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(test_slice)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(WS / "method/runs/synthetic_suite"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out: dict = {}
    for run_json in sorted(Path(args.root).glob("*/*/run.json")):
        run_dir = run_json.parent
        key = str(run_dir.relative_to(args.root))
        try:
            method, scenario, metrics = test_slice.evaluate_run(run_dir)
            out.setdefault(method, {})[scenario] = metrics
        except Exception as exc:  # noqa: BLE001
            out.setdefault("_errors", {})[key] = f"{type(exc).__name__}: {exc}"
    Path(args.out).write_text(json.dumps(out, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
