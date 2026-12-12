"""Northern roadside in survey metres. Wall, planting and signs are inferred.

OSM 1237724622 and 1237724621 share node 12407592409. The divided road
ends here. A narrower, unpaved spur (1574360284) continues past the junction.
"""

import json
from collections import Counter
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random

from campuskit import Kit
from yibin_outskirts import _ground, _model, exclude


def _meadow_edge(plan, lod):
    """Use the actual lawn perimeter, including its municipal setback.

    The coarse relief mask ends inside the flat lawn. The ground shader
    interpolates toward that same lawn at zero YB_cover alpha. Allow one
    terrain triangle beyond the edge before opening the mix to WorldCover.
    """
    import bpy
    import numpy as np

    lawn = next(s for s in plan["surfaces"] if s["mat"] == "grass" and s["z"] == 0)
    edges = Counter(
        tuple(sorted((i, j))) for face in lawn["f"] for i, j in zip(face, face[1:] + face[:1])
    )
    rim = [(lawn["v"][i], lawn["v"][j]) for (i, j), count in edges.items() if count == 1]
    if lod < 2:
        terrain = bpy.data.objects["宜宾 · 远山与地形 GLO-30"].data
        mask = terrain.color_attributes["YB_cover"].data
        xyz = np.empty((len(mask), 3), "f")
        terrain.vertices.foreach_get("co", xyz.ravel())
        rgba = np.empty((len(mask), 4), "f")
        mask.foreach_get("color", rgba.ravel())
        near = (abs(xyz[:, 0]) < 720) & (abs(xyz[:, 1]) < 650) & (rgba[:, 3] > 0)
        x, y, _ = xyz[near].T
        d2 = np.full_like(x, np.inf)
        for (a, b), (c, d) in rim:
            u, v = c - a, d - b
            t = np.clip(((x - a) * u + (y - b) * v) / max(0.0001, u * u + v * v), 0.0, 1.0)
            d2 = np.minimum(d2, (x - a - u * t) ** 2 + (y - b - v * t) ** 2)
        width = 31 + 8 * np.sin(0.064 * x + 0.035 * y) + 6 * np.cos(0.11 * y - 0.038 * x)
        t = np.clip((np.sqrt(d2) - 14.2) / width, 0.0, 1.0)
        rgba[near, 3] *= t * t * (3 - 2 * t)
        mask.foreach_set("color", rgba.ravel())
        terrain.update()
    # The longest straight section is the north verge beside both playing fields.
    return sorted(
        max(rim, key=lambda pair: hypot(pair[0][0] - pair[1][0], pair[0][1] - pair[1][1]))
    )


def _spur(b, x, y):
    """Unpaved OSM way omitted by the 32 m setback on other foothill tracks."""
    source = Path(__file__).resolve().parents[1] / "data/yibin/survey/campus_m.geojson"
    features = json.loads(source.read_text(encoding="utf8"))["features"]
    track = next(f for f in features if f["properties"]["osm_id"] == 1574360284)
    (u, v), end = track["geometry"]["coordinates"]
    assert hypot(end[0] - x, end[1] - y) < 0.01
    length = hypot(u - x, v - y)
    c, s = (u - x) / length, (v - y) / length
    last = None
    # Cross the kerb on a short paved apron, then carry wheel ruts along
    # the flat grass platform at z=0. Taper the verges into the soil.
    for t, z in [(2.65, 0.073), (3.52, 0.175), (6.44, 0.175), (8.4, 0.053)] + [
        (9 + i * (length - 9) / 32, 0.048 + 0.011 * sin(i * 1.7)) for i in range(33)
    ]:
        half = 1.87 if t < 9 else 1.68 + 0.12 * sin(t * 0.63) + 0.09 * cos(t * 0.9)
        row = [
            (x + t * c - r * s, y + t * s + r * c, z + dz)
            for r, dz in (
                (-half - 0.46, -0.20),
                (-half, 0),
                (-1.08, 0),
                (-0.52, 0),
                (0, 0.025),
                (0.52, 0),
                (1.08, 0),
                (half, 0),
                (half + 0.46, -0.20),
            )
        ]
        if last:
            for j in range(8):
                mat = (
                    "paving"
                    if t < 9
                    else "soil"
                    if j in (2, 5)
                    else "grass"
                    if j in (0, 7)
                    else "yo_trackearth"
                )
                b.face([last[j], row[j], row[j + 1], last[j + 1]], mat)
        last = row
    return atan2(s, c)


def _turn(b, line, exit_line, plant):
    x, y = line[-1]
    assert (x, y) == tuple(exit_line[0])
    trail = _spur(b, x, y)
    a = atan2(y - line[-2][1], x - line[-2][0])
    a = 0.5 * (a + atan2(y - exit_line[1][1], x - exit_line[1][0]))

    def p(r, theta, h):
        return x + r * cos(theta), y + r * sin(theta), h

    # Retain a small grass bank behind the 2.35 m footway. Keep both
    # carriageways clear. The flared coping follows the existing round kerb.
    n = 22
    last = soil = None
    for i in range(n + 1):
        u = i / n
        theta = a + (u - 0.5) * 2.73
        if abs(theta - trail) < 0.32:
            last = None
            continue
        h = 0.46 + 1.14 * sin(pi * u)
        row = [
            p(r, theta, z)
            for r, z in [
                (6.43, -0.3),
                (6.55, h),
                (6.48, h),
                (6.48, h + 0.12),
                (7.02, h + 0.12),
                (7.02, h),
                (6.94, h),
                (6.94, -0.3),
            ]
        ]
        bank = [
            p(6.91, theta, h - 0.11),
            p(8.4, theta, h - 0.18),
            p(10 + 3.26 * sin(pi * u), theta, -0.22),
        ]
        if last:
            for j in range(len(row) - 1):
                b.face(
                    [last[j], last[j + 1], row[j + 1], row[j]],
                    "stone" if j in (0, 6) else "yo_slab",
                )
            for j in range(2):
                b.face([soil[j], soil[j + 1], bank[j + 1], bank[j]], "grass")
        if i in (0, 9, 15, n):
            b.face(row[::-1] if i in (0, 15) else row, "stone")
            cap = bank + [p(6.91, theta, -0.22)]
            b.face(cap[::-1] if i in (0, 15) else cap, "soil")
        if 0 < i < n and i % 2:
            plant("shrub", *p(7.66, theta, h - 0.28), 1.08 + 0.16 * sin(i))
        last, soil = row, bank
    # A curved roadside barrier with retroreflective yellow and black panels.
    for i in range(12):
        theta = a + (i - 5.5) * 0.196
        if abs(theta - trail) < 0.62:
            continue
        b.box(p(4.44, theta, 0.49), (0.91, 0.42, 0.84), "concrete", theta + pi / 2)
        b.box(
            p(4.216, theta, 0.69),
            (0.85, 0.04, 0.30),
            "yellowline" if i % 2 else "black",
            theta + pi / 2,
        )
    # Paint on the inside of the existing four-metre end radius.
    for i in range(24):
        t = a + (i - 12) * 0.117
        if abs(t + 0.058 - trail) < 0.64:
            continue
        b.face(
            [p(r, t + q, 0.088) for r, q in ((3.46, 0), (3.61, 0), (3.61, 0.117), (3.46, 0.117))],
            "roadpaint",
        )
    for theta in (a - 0.81, a + 0.93):
        b.cylinder(p(5.93, theta, 1.42), 0.069, 2.64, "yo_alloy", 7)
        b.box(p(5.93, theta, 2.57), (0.09, 1.65, 0.99), "yellowline", theta)
        cx, cy, _ = p(5.876, theta, 0)
        for off in (-0.32, 0.32):
            for sign in (-1, 1):
                strip = [
                    (cx - sin(theta) * (off + u), cy + cos(theta) * (off + u), 2.57 + sign * v)
                    for u, v in ((-0.29, 0.41), (-0.04, 0.41), (0.27, 0.0), (0.02, 0.0))
                ]
                b.face(strip[::sign], "black")
    for t in (-0.42, -0.04, 0.55):
        plant("camphor", *p(15.3, a + t, -0.14), 1.19 + 0.21 * t)


def build(plan, col, lod):
    """Called after the terrain, site pavements and outskirts are built."""
    import botany

    rng = Random(12407592409)
    stock = {}

    def plant(kind, x, y, z, scale):
        key = kind, rng.randrange(2)
        if key not in stock:
            proto = Kit("北侧道路 · 林缘", col, lod=2, uv=False)
            obj = botany.build(proto, kind, seed=214 + key[1])
            stock[key] = obj
        else:
            obj = stock[key].copy()
            col.objects.link(obj)
        obj.location = (x, y, z)
        obj.rotation_euler.z = rng.random() * tau
        obj.scale = (scale, scale * rng.uniform(0.87, 1.14), scale * rng.uniform(0.8, 1.09))

    (x, y), (u, v) = _meadow_edge(plan, lod)
    length = hypot(u - x, v - y)
    c, s = (u - x) / length, (v - y) / length
    roads = {ident: path for ident, _, _, path in _model()["axes"]}
    b = Kit("北侧道路 · 回车端护墙与警示设施", col, lod=lod)
    _turn(b, roads[1237724622], roads[1237724621], plant)
    b.flush()
    ground = _ground(plan["relief"]["z"], lod)
    # Close the 112 mm step from finished ground to the underlying relief.
    # The toe meanders between the outer tree groups and the campus lawn.
    b = Kit("北侧道路 · 草坡与外缘", col, lod=lod)
    last = None
    for i in range(121):
        t = length * i / 120
        w = 4.9 + 1.8 * sin(t * 0.069) + 1.2 * sin(t * 0.19)
        a, d = x + c * t, y + s * t
        tip = a - s * w, d + c * w
        row = [(a, d, 0.0), (*tip, ground(*tip) - 0.034)]
        if last:
            b.face([last[0], row[0], row[1], last[1]], "grass")
        last = row
    b.flush()
    for _ in range(36 if lod < 2 else 11):
        center = rng.uniform(26.0, length - 66)
        offset = rng.uniform(-11, 17)
        for i in range(rng.randrange(5, 12) if lod < 2 else 3):
            t = center + rng.uniform(-13, 13)
            r = offset + rng.uniform(-6, 6)
            a, d = x + c * t - s * r, y + s * t + c * r
            if exclude(a, d):
                continue
            z = 0.0 if r < 0.0 else ground(a, d)
            kind = rng.choice(("camphor", "sapling")) if i < 3 else "shrub"
            size = rng.uniform(0.73, 1.33) * (1.75 if kind == "shrub" else 1.0)
            plant(kind, a, d, z - 0.094, size)
