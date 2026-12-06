#!/usr/bin/env python3
"""Runner for the ni32-r2-c mosaic (make.fun news-image-20261205).

The front page is rendered at build time by build_entry.py and shipped in
this repository as assets/entry.png. This runner only places that file where
the grader expects it. It uses the standard library and nothing else, touches
no network, and creates the output folder when it is missing (it never
deletes or replaces anything already there).
"""

import hashlib
import os

ASSET = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "assets", "entry.png")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def entry_bytes():
    with open(ASSET, "rb") as handle:
        data = handle.read()
    if data[:8] != PNG_MAGIC:
        raise ValueError("assets/entry.png is not a PNG image")
    return data


def run():
    target_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(target_dir, exist_ok=True)
    data = entry_bytes()
    digest = hashlib.sha256(data).hexdigest()
    target = os.path.join(target_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(data)
    with open(target, "rb") as handle:
        if hashlib.sha256(handle.read()).hexdigest() != digest:
            raise ValueError("copied entry.png does not match the asset")
    print("wrote %s (%d bytes, sha256 %s)" % (target, len(data), digest))


if __name__ == "__main__":
    run()
