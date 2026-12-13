"""Build a decorative lightbox and standby atlas from scratch, offline.

Requires Pillow and NumPy. Y44 only gives the colour family and panel edges.
No depicted plate, interface, commercial name or price is a campus record.
"""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from yibin_counter import ATLAS, COLS, TILE, LCD, SIZE  # noqa: E402

# Three colour families per frame. Interleave leaves, warm mains and pale grains.
PALETTES = [
    [(140, 44, 17), (181, 74, 24), (223, 120, 48), (78, 96, 20)],
    [(68, 100, 16), (99, 142, 27), (138, 154, 43), (222, 180, 65)],
    [(236, 177, 52), (228, 123, 35), (211, 60, 23), (222, 173, 87)],
    [(200, 150, 81), (194, 114, 47), (109, 54, 29), (232, 198, 121)],
    [(214, 205, 178), (253, 233, 189), (215, 166, 117), (191, 101, 47)],
    [(56, 66, 29), (135, 66, 35), (185, 48, 20), (213, 107, 24)],
]


def plate(index):
    """Overhead still life. Model the plate lips, glaze and overlapping pieces."""
    w, h = TILE
    rng = Random(4419 + index)
    noise = np.random.default_rng(201 + index)
    tones = PALETTES[(index * 5 + index // COLS) % len(PALETTES)]
    size = h * rng.uniform(.396, .473)
    y, x = np.indices((h, w))
    u = (x - w / 2 - rng.uniform(-9, 9)) / size
    v = (y - h / 2 - rng.uniform(-4, 4)) / size
    d = np.hypot(u, v)
    light = 1 - .26 * np.exp(-((np.hypot(u - .04, v - .028) - .89) / .14)**2)
    field = np.array([248, 222, rng.uniform(164, 210)]) * light[..., None]
    lip = (242 - 14 * np.exp(-((d - .80) / .044)**2)
           - 37 * np.exp(-((d - 1) / .026)**2) + (u + v) * 8)
    field[d < 1] = lip[d < 1, None] * [1, .987, .942]
    field[d < .73] = np.mean(tones, axis=0) * .78
    radius = rng.uniform(.067, .14)
    for i in range(255):
        phase = rng.uniform(0, tau)
        at = (.71 - .14 * i / 255) * rng.random()**.5
        cx, cy = at * cos(phase), at * sin(phase)
        a = rng.uniform(0, tau)
        length, thick = radius * rng.uniform(.62, 1.65), radius * rng.uniform(.29, 1.)
        colour = rng.choice(tones)
        if i > 205:  # scatter chopped greens, pepper and toasted seeds
            length *= .46
            thick *= .37
            colour = rng.choice(((117, 172, 36), (59, 115, 16), (240, 214, 143), (195, 38, 10)))
        yy, xx = np.nonzero((abs(u - cx) < length + thick) & (abs(v - cy) < length + thick))
        dx, dy = u[yy, xx] - cx, v[yy, xx] - cy
        p, q = (dx * cos(a) + dy * sin(a)) / length, (dy * cos(a) - dx * sin(a)) / thick
        dist = abs(p)**3 + abs(q + .16 * p**2)**2
        field[yy, xx] *= (1 - .34 * np.exp(-dist / 2.4))[:, None]
        hit = dist <= 1
        falloff = 1 - .27 * dist[hit] - 1.5 * (dx[hit] + dy[hit])
        glaze = 71 * np.exp(-((p[hit] + .26)**2 * 5 + (q[hit] + .43)**2 * 42))
        field[yy[hit], xx[hit]] = (np.outer(falloff * rng.uniform(.87, 1.12), colour)
                                   + glaze[:, None])
    field += noise.normal(0, np.where(d < .71, 11, 2))[..., None]
    return Image.fromarray(np.clip(field, 0, 255).astype(np.uint8))


def standby():
    """Generic contactless symbol on a blue LCD. No text, QR, account or price."""
    _, _, w, h = LCD
    lcd = Image.new('RGB', (w, h))
    pen = ImageDraw.Draw(lcd)
    for y in range(h):
        v = (y / h)**.5
        pen.line((0, y, w, y), (int(20 + 31*v), int(75 + 57*v), int(156 + 54*v)))
    pale = (183, 222, 243)
    pen.rounded_rectangle((84, 50, 169, 104), radius=8, outline=pale, width=4)
    pen.rectangle((85, 63, 168, 69), fill=pale)
    pen.rectangle((95, 88, 115, 91), fill=pale)
    for r in (17, 29, 41):
        pen.arc((166-r, 77-r, 166+r, 77+r), -36, 36, fill=pale, width=4)
    return lcd


def atlas():
    image = Image.new('RGB', SIZE, '#fbdeb8')
    for n in range(36):
        image.paste(plate(n), (n % COLS * TILE[0], n // COLS * TILE[1]))
    image.paste(standby(), LCD[:2])
    return image


if __name__ == '__main__':
    atlas().save(ATLAS, quality=89, subsampling=2, optimize=True)
