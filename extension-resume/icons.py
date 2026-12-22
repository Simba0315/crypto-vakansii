"""The extension's icon, drawn without any library: a resume sheet with the brand's clock, on the brand's green.

    python3 icons.py      # icons/icon-16.png, -32, -48, -128 and icon-512.png (store listings)
"""
import math, struct, zlib
from pathlib import Path

GREEN, INK, PAPER, LINE = (0x1F, 0x9D, 0x55), (0x12, 0x11, 0x10), (0xFF, 0xFF, 0xFF), (0xC9, 0xD8, 0xCF)


def rrect(x, y, x0, y0, x1, y1, r):
    """Inside a rectangle with rounded corners (all in units of the 0..1 square)."""
    if x < x0 or x > x1 or y < y0 or y > y1: return False
    cx, cy = min(max(x, x0 + r), x1 - r), min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def seg(x, y, ax, ay, bx, by, w):
    """Inside a round-capped line of width w from a to b."""
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 <= (w / 2) ** 2


def color(x, y):
    """The colour at a point, or None outside the icon."""
    if not rrect(x, y, 0.0, 0.0, 1.0, 1.0, 0.22): return None
    c = GREEN
    # the sheet, its top right corner folded
    corner = x > 0.65 and y < 0.27
    cut = corner and (x - 0.65) + (0.27 - y) > 0.13                                  # beyond the fold: the green shows
    if rrect(x, y, 0.22, 0.14, 0.78, 0.86, 0.05) and not cut:
        c = LINE if corner else PAPER                                                 # the folded corner, then the sheet
        # the clock: a green ring with two dark hands, top left
        d = math.hypot(x - 0.37, y - 0.31)
        if 0.062 <= d <= 0.098: c = GREEN
        if seg(x, y, 0.37, 0.31, 0.37, 0.262, 0.028) or seg(x, y, 0.37, 0.31, 0.405, 0.33, 0.028): c = INK
        # the lines of the resume
        for (a, b, yy, w) in ((0.50, 0.66, 0.285, 0.035), (0.50, 0.62, 0.335, 0.03), (0.31, 0.69, 0.47, 0.035),
                              (0.31, 0.69, 0.55, 0.035), (0.31, 0.60, 0.63, 0.035), (0.31, 0.69, 0.73, 0.035)):
            if seg(x, y, a, yy, b, yy, w): c = INK if yy < 0.4 else (0x5A, 0x63, 0x5E)
    return c


def png(n, path, ss=6):
    rows = []
    for py in range(n):
        row = bytearray([0])
        for px in range(n):
            acc, a = [0, 0, 0], 0
            for sy in range(ss):
                for sx in range(ss):
                    c = color((px + (sx + 0.5) / ss) / n, (py + (sy + 0.5) / ss) / n)
                    if c is not None: acc = [acc[i] + c[i] for i in range(3)]; a += 1
            k = ss * ss
            row += bytes([round(acc[0] / a) if a else 0, round(acc[1] / a) if a else 0, round(acc[2] / a) if a else 0, round(255 * a / k)])
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


if __name__ == "__main__":
    d = Path(__file__).resolve().parent / "icons"
    d.mkdir(exist_ok=True)
    for n in (16, 32, 48, 128): png(n, d / f"icon-{n}.png", ss=8 if n <= 48 else 5)
    png(512, d / "icon-512.png", ss=3)
    print("icons:", ", ".join(sorted(p.name for p in d.glob("*.png"))))
