"""Generate the authored sprig atlas and bark, independent of Blender.
Run with Python 3, Pillow and NumPy. No external images are read.
"""

import random
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
SIZE = 512
S = SIZE * 2


def tint(rgb, k):
    return tuple(min(255, int(c * k)) for c in rgb)


def point(p, angle, length):
    return p[0] + sin(angle) * length, p[1] - cos(angle) * length


def spray(i):
    # All species have the stem at the bottom centre, including pendulous twigs.
    r = random.Random(530 + i)
    u = r.uniform
    base = [
        (56, 82, 37),
        (68, 98, 44),
        (79, 109, 48),
        (83, 111, 51),
        (72, 99, 44),
        (94, 124, 56),
        (105, 130, 57),
        (76, 109, 62),
        (65, 89, 47),
        (89, 116, 63),
        (102, 130, 65),
        (103, 124, 53),
        (174, 36, 70),
        (135, 32, 70),
        (88, 38, 54),
        (194, 81, 44),
    ][i]
    fan, willow, bloom = 4 <= i <= 7, 8 <= i <= 11, i in (12, 13)
    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    shoots = []

    def stem(p, q, thick):
        d.line([p, q], (84, 73, 48), width=thick)
        d.line([(x - 1, y) for x, y in (p, q)], (120, 105, 65), width=max(1, thick // 4))

    def bud(p, a, k):
        for _ in range(r.randint(2, 5)):
            c = point(p, u(-pi, pi), u(2, 39))
            stem(p, c, 2)
            radius = u(9, 18)
            h = u(-pi, pi)
            for j in range(5):
                x, y = point(c, h + j * 2 * pi / 5, radius * 0.55)
                t = radius * u(0.41, 0.7)
                d.ellipse([x - t, y - t, x + t, y + t], tint(base, k * u(0.76, 1.7)))
            x, y = c
            d.ellipse((x - 3, y - 3, x + 3, y + 3), (255, 197, 95))

    def leaf(p, a, k):
        length = u(53, 112) if willow else u(46, 89)
        half = u(0.04, 0.095) if willow else u(0.15, 0.29)
        if fan:
            half = u(0.22, 0.49)
        hue = tint(base, k * u(0.68, 1.36))
        if r.random() < 0.12:
            hue = (int(hue[0] * 1.21), hue[1], hue[2])
        q = point(p, a, length)
        stem(p, point(p, a, length * 0.24), 2)
        b = point(p, a, length * 0.13)
        for side in (1, -1):
            offset = half * side * length
            if fan:
                path = [
                    (0.42, 0.3),
                    (0.72, 0.86),
                    (0.89, 1),
                    (0.97, 0.7),
                    (0.95, 0.53),
                    (1, 0.2),
                    (0.85, 0),
                ]
            else:
                path = [(0.24, 0.54), (0.45, 1), (0.68, 0.82), (0.87, 0.37), (1.0, 0)]
            pts = [b] + [point(point(p, a, length * x), a + pi / 2, y * offset) for x, y in path]
            d.polygon(pts, tint(hue, 1.16 if side > 0 else 0.86))
        if not fan:
            d.line([b, q], tint(hue, 1.24), width=2)
        else:
            for s in (-0.27, 0.27):
                d.line([b, point(p, a + s * half, 0.91 * length)], tint(hue, 1.24), width=1)

    # Explicit branching. The silhouettes are open between shoots, with few
    # isolated leaves. Geometry carries the main limbs and individual sprigs.
    base_pt = (S * 0.5, S - 6)
    for j in range(3 if not willow else 4):
        p = base_pt
        h = u(0.73, 0.89) * S
        spread = (j - 1) * u(160, 235) if not willow else (j - 1.5) * u(114, 175)
        for n in range(1, 10):
            t = n / 9
            q = (S * 0.5 + spread * t + u(-30, 30), S - 6 - h * t)
            stem(p, q, max(2, int(11 - 9 * t)))
            for side in (1, -1):
                if r.random() < 0.16:
                    continue
                a = (u(0.25, 1.26) if not willow else u(0.05, 0.66)) * side
                spread2 = 1 - 0.5 * t
                maxlen = 405 if not willow else 325
                w = u(131, maxlen) * spread2
                delta = S * 0.5 - 114
                top = point(q, a, w)
                end = (max(S / 2 - delta, min(S / 2 + delta, top[0])), max(113, top[1]))
                stem(q, end, r.randint(2, 6))
                shoots.append((q, end, a, u(0.76, 1.28)))
            p = q
    r.shuffle(shoots)
    for p, q, a, k in shoots:
        m = 5 if bloom else (14 if willow else 10)
        for step in range(m):
            t = (step + 0.5) / m
            xy = tuple(l * (1 - t) + h * t for l, h in zip(p, q))
            alpha = a + (1 if step % 2 else -1) * u(0.3, 1.24)
            if bloom and r.random() > 0.1:
                bud(xy, alpha, k)
            else:
                if willow:
                    alpha *= 0.49
                leaf(xy, alpha, k * (0.75 + 0.4 * t))
    # Small margin prevents colour bleeding at reduced mip levels.
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    image.paste(tile.resize((SIZE - 14, SIZE - 14), Image.Resampling.LANCZOS), (7, 7))
    return image


def bark():
    # Periodic multi-scale noise keeps the trunk's longitudinal seam quiet.
    size = 512
    rng = np.random.default_rng(15320)
    y, x = np.indices((size, size))

    def noise(h, w):
        values = rng.normal(size=(h, w))

        def interp(a):
            f = a % 1
            return np.floor(a).astype(int), f * f * (3 - 2 * f)

        i, u = interp(x * w / size)
        j, v = interp(y * h / size)
        return sum(
            values[(j + b) % h, (i + a) % w] * (u if a else 1 - u) * (v if b else 1 - v)
            for a in (0, 1)
            for b in (0, 1)
        )

    broad = noise(14, 19)
    grain = noise(16, 90) + noise(35, 185) * 0.71
    fleck = noise(111, 137)
    fine = noise(size, size)
    value = 11 * broad + 9 * grain - 21 * (grain > 1.02) + 6 * fleck + 6 * fine
    surface = np.array([99, 88, 73]) + value[:, :, None]
    lichen = broad + fleck * 0.69 + fine * 0.31
    surface[lichen > 1.3] += [7, 14, 11]
    lime = (y > size * 0.724 + 2 * broad + fine * 2) & (grain + 0.44 * fine < 2.5)
    surface[lime] = np.array([184, 184, 172]) + (value[lime] * 0.85)[:, None]
    return Image.fromarray(surface.clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    atlas = Image.new("RGBA", (SIZE * 4, SIZE * 4))
    for index in range(16):
        atlas.paste(spray(index), (SIZE * (index % 4), SIZE * (index // 4)))
    atlas.save(OUT / "sprigs.png")
    bark().save(OUT / "bark.png")
