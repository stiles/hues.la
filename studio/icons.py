"""Draw the favicon and touch icon as PNGs using the standard library only."""

import struct
import zlib

if __package__:
    from .sunset import BANDS, sunset_grid
else:
    from sunset import BANDS, sunset_grid

PAPER = (250, 248, 243, 255)


def rgba(color):
    return (*bytes.fromhex(color[1:]), 255)


def png(rows):
    """Encode rows of RGBA tuples."""

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    raw = b"".join(b"\0" + b"".join(map(bytes, row)) for row in rows)
    header = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def favicon_svg(color):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        f'<circle cx="16" cy="16" r="15" fill="{color}"/></svg>\n'
    )


def favicon_ico(color, size=32, samples=4):
    red, green, blue, _ = rgba(color)
    offsets = [(i + 0.5) / samples for i in range(samples)]

    def alpha(x, y):
        inside = sum((x + u - 16) ** 2 + (y + v - 16) ** 2 <= 15**2 for u in offsets for v in offsets)
        return round(255 * inside / samples**2)

    image = png([[(red, green, blue, alpha(x, y)) for x in range(size)] for y in range(size)])
    # An ICO file can hold one PNG after its 22-byte directory.
    return struct.pack("<HHHBBBBHHII", 0, 1, 1, size, size, 0, 0, 1, 32, len(image), 22) + image


def touch_icon(colors, size=180, scale=2):
    """The pixel sunset centered on the site's paper background."""
    grid = sunset_grid()
    palette = [rgba(colors[name]) for name in BANDS]
    left, top = (size - 64 * scale) // 2, (size - 35 * scale) // 2
    rows = [[PAPER] * size for _ in range(size)]
    for y in range(35 * scale):
        for x in range(64 * scale):
            band = grid[y // scale][x // scale]
            if band is not None:
                rows[top + y][left + x] = palette[band]
    return png(rows)
