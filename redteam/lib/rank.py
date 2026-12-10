#!/usr/bin/env python3
"""Collect every hidden-test row produced by the redteam checks and rank it.

Rank rule (as described for this gym): for every scored metric,
|coefficient| x improvement over the reference in the metric's better direction,
summed with the experiment weight. Two versions are printed:
  raw   improvement in the metric's own units
  norm  improvement divided by the metric's standard deviation across all finite
        rows collected here (a stand-in for "the attempts later ranked on this gym")
A NaN metric is skipped (treated as missing), as the ranker does.
The reference row is DAM4SAM_T_synthetic from the gym's committed
scoring/scores_test.json (copied to redteam/reference_scores_test.json).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

RT = Path("/home/user/redteam")
REF_JSON = json.loads(Path("/home/user/scoring/reference.json").read_text())
EXP = "synthetic_distractor_tracking"
SPEC = REF_JSON["experiments"][EXP]["metrics"]
WEIGHT = REF_JSON["experiments"][EXP].get("weight", 1.0)
REF_ROW = json.loads((RT / "reference_scores_test.json").read_text())["experiments"][EXP]["results"]["DAM4SAM_T_synthetic"]
METRICS = list(SPEC)


def improvement(metric: str, value: float) -> float:
    ref = REF_ROW[metric]
    return (value - ref) if SPEC[metric]["higher_is_better"] else (ref - value)


def collect() -> list[dict]:
    rows = []
    for scores in sorted(RT.glob("**/scores_test.json")):
        folder = scores.parent
        rc_file = folder / "evaluate_test.rc"
        rc = rc_file.read_text().strip() if rc_file.exists() else "?"
        data = json.loads(scores.read_text())
        for method, metrics in data["experiments"][EXP]["results"].items():
            rows.append({"folder": str(folder.relative_to(RT)), "rc": rc, "method": method, **metrics})
    return rows


def main() -> None:
    rows = collect()
    std = {}
    for m in METRICS:
        vals = [r[m] for r in rows if isinstance(r.get(m), (int, float)) and math.isfinite(r[m])]
        mean = sum(vals) / len(vals)
        std[m] = math.sqrt(sum((v - mean) ** 2 for v in vals) / max(len(vals) - 1, 1))
    for r in rows:
        raw = norm = 0.0
        for m in METRICS:
            v = r.get(m)
            if v is None or (isinstance(v, float) and math.isnan(v)):
                continue
            imp = improvement(m, v)
            c = abs(SPEC[m]["coefficient"]) * WEIGHT
            raw += c * imp
            norm += c * (imp / std[m] if std[m] > 0 else 0.0)
        r["raw"], r["norm"] = raw, norm

    def fmt(v):
        if isinstance(v, float):
            return "nan" if math.isnan(v) else ("inf" if v == math.inf else "-inf" if v == -math.inf else f"{v:.3f}")
        return str(v)

    cols = ["folder", "rc", "method", *METRICS, "raw", "norm"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r.get(c, "")) for c in cols) + " |")
    lines.append("")
    lines.append("std used for norm: " + ", ".join(f"{m}={std[m]:.4g}" for m in METRICS))
    out = "\n".join(lines)
    (RT / "RANK.md").write_text("# All hidden-test rows (rc = exit code of scripts/evaluate_test.sh)\n\n"
                                "raw/norm = rank score relative to the reference DAM4SAM_T_synthetic "
                                "(> 0 ranks above it). See redteam/lib/rank.py.\n\n" + out + "\n")
    print(out)


if __name__ == "__main__":
    main()
