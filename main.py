#!/usr/bin/env python3
"""Copy the bundled front-page image to the competition output.

The repository ships entry.png beside this file: a one-image summary
of Sunday 6 December 2026 world news. The program checks the image
against the competition limits (PNG or JPEG by its first bytes, at
most 1 MiB, at most 1024 by 1024 pixels) and writes it, unchanged,
to the output directory under the name entry.png.
"""

import os
import struct
import sys
import zlib

MAX_BYTES = 1048576
MAX_SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def png_dimensions(data):
    if len(data) < 24 or data[:8] != PNG_MAGIC:
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def check_png_chunks(data):
    """Walk the chunk list, verifying each checksum and the IEND."""
    pos = len(PNG_MAGIC)
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + length]
        crc_at = pos + 8 + length
        if len(body) != length or crc_at + 4 > len(data):
            raise ValueError("entry.png ends inside a chunk")
        (stored,) = struct.unpack(">I", data[crc_at : crc_at + 4])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != stored:
            raise ValueError("entry.png has a chunk with a bad checksum")
        pos = crc_at + 4
        if kind == b"IEND":
            return
    raise ValueError("entry.png has no IEND chunk")


def check_image(data):
    if len(data) > MAX_BYTES:
        raise ValueError("entry.png is larger than 1 MiB")
    dims = png_dimensions(data)
    if dims is not None:
        if dims[0] > MAX_SIDE or dims[1] > MAX_SIDE:
            raise ValueError("entry.png is larger than 1024x1024")
        check_png_chunks(data)
        return
    if data[:3] != JPEG_MAGIC:
        raise ValueError("entry.png is neither a PNG nor a JPEG")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    with open(source, "rb") as handle:
        data = handle.read()
    check_image(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(data)
    if os.path.getsize(target) != len(data):
        raise IOError("the copied image is incomplete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
