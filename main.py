#!/usr/bin/env python3
"""Entry program for make.fun news-image-20261126.

Copies the bundled, pre-rendered image of Thursday 26 November 2026 world
news to the output directory as entry.png. Standard library only, no
network access. The image itself is drawn by build_image.py, which ships
in this repository next to this file.
"""
import hashlib
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")

# SHA-256 of the bundled entry.png as built by build_image.py. main.py
# refuses to copy a different file, so a stale or swapped image can never
# be submitted by accident.
EXPECTED_SHA256 = "025e72233cd4933ab218f8acb7abddbf8c13f0b1727874c23867288884f9bea4"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    actual = _sha256(SRC)
    assert actual == EXPECTED_SHA256, (
        "entry.png sha256 mismatch: %s != %s" % (actual, EXPECTED_SHA256)
    )
    if os.path.abspath(dest) != os.path.abspath(SRC):
        shutil.copyfile(SRC, dest)
    print("wrote", dest)


if __name__ == "__main__":
    main()
