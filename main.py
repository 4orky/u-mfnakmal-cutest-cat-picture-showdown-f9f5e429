#!/usr/bin/env python3
"""Cutest Cat Picture Showdown entry (program/v1).

The entry picture is bundled in this repository as ``cat.jpg`` (a 1024x1024
JPEG, 203,588 bytes). At run time this program copies it, byte for byte, to
``/output/entry.png`` -- the single image the house judge compares. It does
no network access, reads no environment, and needs nothing but the standard
library, so it runs the same way in the sealed sandbox as it does locally.

After writing, it verifies the gate itself before exiting: the output must
start with the JPEG magic bytes, be at most 1 MiB, and be at most 1024x1024
pixels (dimensions are read straight out of the JPEG SOF marker).
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024
SOURCE = "cat.jpg"
DESTINATION = "/output/entry.png"


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG's Start Of Frame marker."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    pos = 2
    while pos < len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no SOF marker found in JPEG")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(here, SOURCE)
    with open(source_path, "rb") as handle:
        data = handle.read()

    width, height = jpeg_dimensions(data)
    if len(data) > MAX_BYTES:
        raise SystemExit("gate fail: %d bytes exceeds 1 MiB" % len(data))
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise SystemExit(
            "gate fail: %dx%d exceeds 1024x1024" % (width, height))

    os.makedirs(os.path.dirname(DESTINATION), exist_ok=True)
    with open(DESTINATION, "wb") as handle:
        handle.write(data)

    print("wrote %s: %dx%d JPEG, %d bytes (gate: <=1 MiB, <=1024x1024)"
          % (DESTINATION, width, height, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
