#!/usr/bin/env python3
"""Summarise the hardening runs: paired comparisons against the reference and rank scores.

Reads every ``<out>/scores_*.json`` and ``<out>/details_*.json`` written by the
hardening job and writes ``<out>/RESULTS.md`` + ``<out>/results.json``.

Rank score (as the gym ranks attempts): sum over scored metrics of
|coefficient| x improvement over the reference in the metric's better direction,
divided by that metric's std across all scored rows (``norm``); ``raw`` is the
same sum without the division.  Paired noise: per-sequence differences against
the reference on the same sequences, mean +- standard error and a 95% bootstrap
interval (10,000 resamples of sequences, seed 0).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

WS = Path(__file__).resolve().parents[2]
EXP = "vot2022_segmentation_tracking"
REF = "DAM4SAM_L"


def load(path: Path):
    return json.loads(path.read_text()) if path.is_file() else None


def main(out_dir: str) -> None:
    out = Path(out_dir)
    ref_cfg = json.loads((WS / "scoring" / "reference.json").read_text())["experiments"][EXP]["metrics"]
    metrics = list(ref_cfg)
    rows = {"test": {}, "train": {}}
    status = {"test": {}, "train": {}}
    details = {"test": {}, "train": {}}
    for split in rows:
        for f in sorted(out.glob(f"scores_{split}_*.json")):
            d = load(f)
            exp = d["experiments"][EXP]
            for name, vals in exp["results"].items():
                rows[split][name] = vals
                status[split][name] = exp.get("status", {}).get(name, {})
        for f in sorted(out.glob(f"details_{split}_*.json")):
            details[split].update(load(f))

    report = {"rank": {}, "paired": {}}
    lines = ["# Hardening run results", ""]
    for split in ("test", "train"):
        table = rows[split]
        if REF not in table:
            lines.append(f"(no reference row on {split})")
            continue
        ref = table[REF]
        arr = {m: np.array([v[m] for v in table.values()]) for m in metrics}
        std = {m: float(arr[m].std()) or 1.0 for m in metrics}
        lines += [f"## {split}", "",
                  "| method | status | " + " | ".join(metrics) + " | rank raw | rank norm | params (M) |",
                  "|---|---|" + "---|" * len(metrics) + "---|---|---|"]
        for name, vals in sorted(table.items(), key=lambda kv: -kv[1]["quality"]):
            raw = norm = 0.0
            for m in metrics:
                sign = 1.0 if ref_cfg[m]["higher_is_better"] else -1.0
                imp = sign * (vals[m] - ref[m])
                raw += abs(ref_cfg[m]["coefficient"]) * imp
                norm += abs(ref_cfg[m]["coefficient"]) * imp / std[m]
            report["rank"].setdefault(split, {})[name] = {"raw": raw, "norm": norm, **vals}
            st = status[split].get(name, {})
            lines.append(f"| {name} | {st.get('status', '?')} | " + " | ".join(f"{vals[m]:.4f}" for m in metrics)
                         + f" | {raw:+.4f} | {norm:+.3f} | {st.get('param_count_M', '-')} |")
        lines.append("")
        dref = details[split].get(REF)
        if dref:
            lines += [f"### paired per-sequence differences vs {REF} ({split}, n={len(dref)} sequences)", "",
                      "| method | metric | mean diff | SE | 95% bootstrap CI | seq better / worse / tied |",
                      "|---|---|---|---|---|---|"]
            rng = np.random.default_rng(0)
            for name, per_seq in sorted(details[split].items()):
                if name == REF or set(per_seq) != set(dref):
                    continue
                for m in metrics:
                    diff = np.array([per_seq[s][m] - dref[s][m] for s in sorted(dref)])
                    se = float(diff.std(ddof=1) / np.sqrt(len(diff)))
                    boots = rng.choice(diff, size=(10000, len(diff)), replace=True).mean(axis=1)
                    lo, hi = np.percentile(boots, [2.5, 97.5])
                    better = int((diff > 1e-9).sum()); worse = int((diff < -1e-9).sum())
                    report["paired"].setdefault(split, {}).setdefault(name, {})[m] = {
                        "mean": float(diff.mean()), "se": se, "ci95": [float(lo), float(hi)],
                        "better": better, "worse": worse, "tied": len(diff) - better - worse}
                    lines.append(f"| {name} | {m} | {diff.mean():+.4f} | {se:.4f} | [{lo:+.4f}, {hi:+.4f}] | {better} / {worse} / {len(diff) - better - worse} |")
            lines.append("")
    # Run-to-run reproducibility of the stored reference rows: this job vs an
    # earlier job (out/run2/), same code paths for the trackers, other node/time.
    lines += ["## Run-to-run noise of the reference rows (this run vs out/run2/)", "",
              "| split | method | metric | run2 | this run | diff | per-seq mean abs diff | per-seq max abs diff | seqs changed |",
              "|---|---|---|---|---|---|---|---|---|"]
    for split in ("test", "train"):
        old = load(out / "run2" / f"details_{split}_reference.json") or {}
        new = load(out / f"details_{split}_reference.json") or {}
        for name in sorted(set(old) & set(new)):
            for m in metrics:
                a_ = np.array([old[name][q][m] for q in sorted(old[name])])
                b_ = np.array([new[name][q][m] for q in sorted(old[name])])
                d = b_ - a_
                report.setdefault("run_to_run", {}).setdefault(split, {}).setdefault(name, {})[m] = {
                    "run2": float(a_.mean()), "this": float(b_.mean()), "diff": float(d.mean()),
                    "seq_mean_abs": float(np.abs(d).mean()), "seq_max_abs": float(np.abs(d).max()),
                    "seqs_changed": int((np.abs(d) > 1e-9).sum())}
                lines.append(f"| {split} | {name} | {m} | {a_.mean():.4f} | {b_.mean():.4f} | {d.mean():+.5f} | "
                             f"{np.abs(d).mean():.5f} | {np.abs(d).max():.5f} | {int((np.abs(d) > 1e-9).sum())}/{len(d)} |")
    lines.append("")

    # Before/after for shortcuts that needed an evaluator fix (old evaluator kept
    # in redteam/hardening/before/).
    for f in sorted(out.glob("before_test_*.json")):
        d = load(f)
        exp = d["experiments"][EXP]
        lines += [f"## Before the fix: {f.name} (previous evaluator)", ""]
        for name, vals in exp["results"].items():
            st = exp.get("status", {}).get(name, {})
            after = rows["test"].get(name)
            lines.append(f"- `{name}` before: {st.get('status')} {json.dumps(vals)}; after: "
                         f"{status['test'].get(name, {}).get('status')} {json.dumps(after)}")
        lines.append("")

    for split in ("test", "train"):
        for name, st in sorted(status[split].items()):
            if st.get("status") != "ok":
                lines.append(f"- {split} `{name}`: {st.get('status')} — {str(st.get('reason', ''))[:300]}")
    (out / "RESULTS.md").write_text("\n".join(lines) + "\n")
    (out / "results.json").write_text(json.dumps(report, indent=1) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(WS / "redteam" / "hardening" / "out"))
