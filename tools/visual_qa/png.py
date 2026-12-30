"""Minimal PNG reader and writer (standard library only).

Reads 8-bit, non-interlaced greyscale, grey+alpha, RGB and RGBA PNGs, which is what Unity's
Texture2D.EncodeToPNG and Quest screenshots produce. Anything else is refused with a clear error
rather than guessed at. Writes 8-bit RGB with filter 0 and fixed compression, so the same pixels
always give the same bytes (the fixtures rely on that).
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"
_CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}


class PngError(ValueError):
    pass


@dataclass
class Image:
    """RGB image. `px` is a flat list of (r, g, b) tuples, row-major, top row first."""

    width: int
    height: int
    px: list

    def get(self, x: int, y: int) -> tuple:
        return self.px[y * self.width + x]


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path: Path) -> Image:
    data = Path(path).read_bytes()
    if not data.startswith(SIGNATURE):
        raise PngError(f"{path}: not a PNG file")
    pos = len(SIGNATURE)
    width = height = colour = None
    idat = bytearray()
    while pos < len(data):
        if pos + 8 > len(data):
            raise PngError(f"{path}: truncated chunk header")
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, depth, colour, _comp, _filt, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or colour not in _CHANNELS or interlace != 0:
                raise PngError(
                    f"{path}: only 8-bit non-interlaced grey/RGB/RGBA PNGs are supported "
                    f"(got depth={depth}, colour type={colour}, interlace={interlace})"
                )
        elif ctype == b"IDAT":
            idat.extend(body)
        elif ctype == b"IEND":
            break
    if width is None:
        raise PngError(f"{path}: no IHDR chunk")
    raw = zlib.decompress(bytes(idat))
    ch = _CHANNELS[colour]
    stride = width * ch
    out = []
    prev = bytearray(stride)
    i = 0
    for _y in range(height):
        ftype = raw[i]
        line = bytearray(raw[i + 1 : i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - ch] if x >= ch else 0
            b = prev[x]
            c = prev[x - ch] if x >= ch else 0
            if ftype == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ftype == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ftype == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                line[x] = (line[x] + _paeth(a, b, c)) & 0xFF
            elif ftype != 0:
                raise PngError(f"{path}: bad filter type {ftype}")
        for x in range(width):
            o = x * ch
            if ch == 1 or ch == 2:
                g = line[o]
                out.append((g, g, g))
            else:
                out.append((line[o], line[o + 1], line[o + 2]))
        prev = line
    return Image(width, height, out)


def _chunk(ctype: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + ctype + body + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF)


def write_png(path: Path, img: Image) -> None:
    rows = bytearray()
    for y in range(img.height):
        rows.append(0)
        for x in range(img.width):
            rows.extend(img.px[y * img.width + x])
    body = SIGNATURE
    body += _chunk(b"IHDR", struct.pack(">IIBBBBB", img.width, img.height, 8, 2, 0, 0, 0))
    body += _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
    body += _chunk(b"IEND", b"")
    Path(path).write_bytes(body)
