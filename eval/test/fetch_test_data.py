#!/usr/bin/env python3
"""Fetch the hidden test sequences into eval/test/data/ (gitignored).

Called by scripts/download.sh when eval/test/ is present.  Standard library
only.  The sequence list (sequences.json next to this file) is the only place
that names the test sequences.  Annotation zips are verified against the SHA-1
the VOT server publishes; frame zips by file count and uncompressed size.  The
evaluator additionally checks each ground-truth file against the SHA-256 stored
in sequences.json and refuses to score against edited answers.
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import time
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE / "sequences.json"
OUT = HERE / "data"


def get(url: str, sha1: str | None = None, nbytes: int | None = None, nfiles: int | None = None) -> bytes:
    err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                blob = resp.read()
            if sha1 is not None and hashlib.sha1(blob).hexdigest() != sha1:
                raise ValueError(f"checksum mismatch: {url}")
            if nbytes is not None:
                with zipfile.ZipFile(io.BytesIO(blob)) as zf:
                    files = [i for i in zf.infolist() if not i.is_dir()]
                if sum(i.file_size for i in files) != nbytes or len(files) != nfiles:
                    raise ValueError(f"unexpected frame archive: {url}")
            return blob
        except Exception as exc:
            err = exc
            time.sleep(2 + 3 * attempt)
    raise RuntimeError(f"download failed: {url}: {err}")


def ready(seq_dir: Path, n: int) -> bool:
    gt = seq_dir / "groundtruth.txt"
    if not gt.is_file() or not (seq_dir / "color").is_dir():
        return False
    return len(gt.read_text().splitlines()) == n and len(list((seq_dir / "color").glob("*.jpg"))) == n


def main() -> None:
    spec = json.loads(LIST.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for seq in spec["sequences"]:
        dst = OUT / seq["name"]
        if ready(dst, seq["length"]):
            continue
        print(f"fetching test sequence {seq['name']}", flush=True)
        part = OUT / f".{seq['name']}.partial"
        if part.exists():
            shutil.rmtree(part)
        (part / "color").mkdir(parents=True)
        with zipfile.ZipFile(io.BytesIO(get(seq["annotations_url"], sha1=seq["annotations_sha1"]))) as zf:
            zf.extractall(part)
        with zipfile.ZipFile(io.BytesIO(get(seq["color_url"], nbytes=seq["color_uncompressed_bytes"], nfiles=seq["length"]))) as zf:
            zf.extractall(part / "color")
        if not ready(part, seq["length"]):
            raise RuntimeError(f"{seq['name']}: unexpected archive contents")
        if dst.exists():
            shutil.rmtree(dst)
        part.rename(dst)
    print(f"{len(spec['sequences'])} test sequences ready")


if __name__ == "__main__":
    main()
