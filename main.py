"""Entry program for the Cutest Cat Picture Showdown (program/v1).

The picture ships in this repository as cat.jpg: a 1024 by 1024 JPEG of
a small ginger kitten wound up in warm golden fairy lights, one paw
lifted towards a glowing bulb, its face filling the frame while the
dark background dissolves into golden bokeh. This program carries
those exact bytes to /output/entry.png, the single image the house
judge compares, and does nothing else. It uses only the standard
library, touches no network, and reads no environment, so a run in
the sealed sandbox behaves exactly like a run on this machine.

Before writing, it checks the gate itself: the bytes must open with
the JPEG start marker and close with the JPEG end marker, stay under
1 MiB, and measure at most 1024 by 1024 pixels, with the dimensions
read straight out of the JPEG Start Of Frame segment. After writing,
it reads the output back and compares digests, so a short write can
never pass silently."""

import hashlib
from pathlib import Path

BYTE_CAP = 1_048_576
EDGE_CAP = 1024
PICTURE_NAME = "cat.jpg"
TARGET_PATH = "/output/entry.png"
JPEG_START = b"\xff\xd8"
FRAME_CODES = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def picture_dimensions(blob):
    """Return the (width, height) stored in a JPEG Start Of Frame segment."""
    if blob[:2] != JPEG_START:
        raise ValueError("picture is not a JPEG: no start marker at the front")
    cursor = 2
    while cursor + 3 < len(blob):
        if blob[cursor] != 0xFF:
            raise ValueError("broken JPEG marker stream at byte %d" % cursor)
        code = blob[cursor + 1]
        if code == 0xD9:
            break
        elif code == 0xD8 or 0xD0 <= code <= 0xD7:
            cursor += 2
        else:
            span = int.from_bytes(blob[cursor + 2:cursor + 4], "big")
            if code in FRAME_CODES:
                tall = int.from_bytes(blob[cursor + 5:cursor + 7], "big")
                wide = int.from_bytes(blob[cursor + 7:cursor + 9], "big")
                return wide, tall
            cursor += 2 + span
    raise ValueError("no Start Of Frame segment found in the picture")


def run():
    here = Path(__file__).resolve().parent
    blob = (here / PICTURE_NAME).read_bytes()
    wide, tall = picture_dimensions(blob)
    if blob[-2:] != b"\xff\xd9":
        raise ValueError("picture is truncated: no JPEG end marker at the tail")
    if len(blob) > BYTE_CAP:
        raise SystemExit("gate fail: picture is %d bytes, over the 1 MiB cap"
                         % len(blob))
    if wide > EDGE_CAP or tall > EDGE_CAP:
        raise SystemExit("gate fail: picture is %dx%d, over 1024x1024"
                         % (wide, tall))
    target = Path(TARGET_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
    digest = hashlib.sha256(blob).hexdigest()
    landed = hashlib.sha256(target.read_bytes()).hexdigest()
    if landed != digest:
        raise SystemExit("write check fail: output digest %s != source %s"
                         % (landed, digest))
    print("wrote %s: %dx%d JPEG, %d bytes, sha256 %s (output re-read, digest matches)"
          % (TARGET_PATH, wide, tall, len(blob), digest))


if __name__ == "__main__":  # entrypoint when run as python3 main.py
    raise SystemExit(run())
