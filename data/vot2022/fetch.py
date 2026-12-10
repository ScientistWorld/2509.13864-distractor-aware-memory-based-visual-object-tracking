#!/usr/bin/env python3
"""Fetch the visible (train) VOT2022-ST sequences from the public VOT data server.

Standard library only, so it runs on a login node without numpy/torch.
Idempotent: a sequence whose frames and ground truth are already in place is
skipped.  The annotation zip is checked against the SHA-1 published in the
VOT2022 description file; the frame zip (re-packed by the server, so its SHA-1
no longer matches) is checked by frame count and total uncompressed size.

Layout written per sequence::

    <out>/<name>/color/00000001.jpg ...
    <out>/<name>/groundtruth.txt        (VOT mask encoding, one line per frame)
    <out>/<name>/*.tag, anchor.value    (VOT per-frame attribute files)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path


def _download(url: str, sha1: str | None = None, size: int | None = None,
              count: int | None = None, retries: int = 4) -> bytes:
    last = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                blob = resp.read()
            if sha1 is not None:
                digest = hashlib.sha1(blob).hexdigest()
                if digest != sha1:
                    raise ValueError(f"sha1 mismatch for {url}: {digest} != {sha1}")
            if size is not None:
                with zipfile.ZipFile(io.BytesIO(blob)) as zf:
                    infos = [i for i in zf.infolist() if not i.is_dir()]
                    total = sum(i.file_size for i in infos)
                if total != size or (count is not None and len(infos) != count):
                    raise ValueError(f"unexpected frame archive {url}: {len(infos)} files, {total} bytes")
            return blob
        except Exception as exc:  # network hiccup or bad payload: retry
            last = exc
            time.sleep(2 + 3 * attempt)
    raise RuntimeError(f"failed to download {url}: {last}")


def _complete(seq_dir: Path, length: int) -> bool:
    gt = seq_dir / "groundtruth.txt"
    color = seq_dir / "color"
    if not gt.is_file() or not color.is_dir():
        return False
    if len(gt.read_text().splitlines()) != length:
        return False
    return len(list(color.glob("*.jpg"))) == length


def fetch(list_path: Path, out_root: Path) -> None:
    spec = json.loads(list_path.read_text())
    out_root.mkdir(parents=True, exist_ok=True)
    for seq in spec["sequences"]:
        seq_dir = out_root / seq["name"]
        if _complete(seq_dir, seq["length"]):
            continue
        print(f"fetching {seq['name']} ({seq['length']} frames)", flush=True)
        tmp_dir = out_root / f".{seq['name']}.partial"
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)
        (tmp_dir / "color").mkdir(parents=True)
        ann = _download(seq["annotations_url"], sha1=seq["annotations_sha1"])
        with zipfile.ZipFile(io.BytesIO(ann)) as zf:
            zf.extractall(tmp_dir)
        color = _download(seq["color_url"], size=seq["color_uncompressed_bytes"], count=seq["length"])
        with zipfile.ZipFile(io.BytesIO(color)) as zf:
            zf.extractall(tmp_dir / "color")
        if not _complete(tmp_dir, seq["length"]):
            raise RuntimeError(f"{seq['name']}: unexpected archive contents")
        if seq_dir.exists():
            shutil.rmtree(seq_dir)
        tmp_dir.rename(seq_dir)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", default="data/vot2022/train_sequences.json")
    ap.add_argument("--out", default="data/downloads/vot2022")
    args = ap.parse_args()
    fetch(Path(args.list), Path(args.out))
    print("train sequences ready", file=sys.stderr)


if __name__ == "__main__":
    main()
