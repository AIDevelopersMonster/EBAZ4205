#!/usr/bin/env python3
"""Offline JFFS2 image padding. No board or MTD device access."""
import argparse
import shutil
from pathlib import Path

SIZE = 64 * 1024 * 1024


def pad(source: Path, output: Path, size: int = SIZE):
    n = source.stat().st_size
    if not source.is_file() or not 0 < n <= size:
        raise ValueError("Invalid source image size")
    with source.open("rb") as inp, output.open("xb") as out:
        shutil.copyfileobj(inp, out)
        remain = size - n
        block = b"\xff" * (1024 * 1024)
        while remain:
            count = min(remain, len(block))
            out.write(block[:count])
            remain -= count
    if output.stat().st_size != size:
        raise RuntimeError("Wrong padded size")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pad(args.source, args.output)
    print("EBAZ19_FF_PAD_PASS: 67108864 bytes; DO NOT FLASH")
