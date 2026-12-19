"""Pidu campus plant prototypes (Chengdu Plain flora).

Call once per (kind, seed, LOD) on an empty campuskit.Kit and instance the mesh.
Shares the procedural sprigs/bark atlases in assets/botany/ for full Cycles,
EEVEE, and glTF 2.0 (check_glb.py --expect-botany) interoperability.
"""

from math import cos, sin, sqrt, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector as V

HEIGHTS = {
    "camphor": 9.8,
    "ginkgo": 12.2,
    "osmanthus": 5.6,
    "plane": 11.4,
    "willow": 8.0,
    "plum": 4.6,
    "topiary": 3.5,
    "sapling": 5.8,
    "bamboo": 4.8,
    "hedge": 0.72,
    "purplehedge": 0.72,
    "shrub": 1.32,
    "grass": 0.28,
    "reed": 0.78,
    "lotus": 0.58,
    "flowerbed": 0.38,
    "goldbed": 0.31,
    "treepit": 0.13,
}
KINDS = list(HEIGHTS)
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "botany"
UP = V((0, 0, 1))

# (crown_radius, first_fork_frac, stem_top_frac, trunk_radius, atlas_tiles)
TREES = {
    "camphor": (3.70, 0.25, 0.78, 0.205, (0, 1, 1, 2, 3)),
    "ginkgo": (2.85, 0.23, 0.90, 0.165, (4, 4, 5, 6, 7)),
    "osmanthus": (2.45, 0.22, 0.72, 0.135, (0, 1, 2, 3, 4)),
    "plane": (4.10, 0.30, 0.80, 0.225, (1, 2, 3, 4, 6)),
    "willow": (3.65, 0.28, 0.78, 0.235, (8, 9, 10, 11)),
    "plum": (2.35, 0.21, 0.67, 0.118, (12, 13, 13)),
    "topiary": (1.60, 0.44, 0.77, 0.088, (0, 0, 1, 2)),
    "sapling": (1.55, 0.34, 0.89, 0.092, (1, 1, 2, 3, 4)),
}


def _axis(a):
    return V((cos(a), sin(a), 0))


def _texture(b, leaf):
    stem = "sprigs" if leaf else "bark"
    m = b.define("Botany." + stem, "#53703a" if leaf else "#685946", rough=0.67 if leaf else 0.85)
    nt = m.node_tree
    if nt.nodes.get(stem):
        return m
    p = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-660, 360)
    tex.name = stem
    tex.image = bpy.data.images.load(str(ASSETS / (stem + ".png")), check_existing=True)
    if not tex.image.packed_file:
        tex.image.pack()
    nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    if leaf:
        m.use_backface_culling = False
        p.inputs["Specular IOR Level"].default_value = 0.27
        p.inputs["Emission Strength"].default_value = 0.075
        nt.links.new(tex.outputs["Color"], p.inputs["Emission Color"])
        clip = nt.nodes.new("ShaderNodeMath")
        clip.operation = "GREATER_THAN"
        clip.location = (-300, 10)
        clip.inputs[1].default_value = 0.33
        nt.links.new(tex.outputs["Alpha"], clip.inputs[0])
        nt.links.new(clip.outputs[0], p.inputs["Alpha"])
    else:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-320, -110)
        bump.inputs["Strength"].default_value = 0.27
        bump.inputs["Distance"].default_value = 0.014
        nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


class _Plant:
    """Parametric woody skeleton plus folded twig cards in local branch space."""

    def __init__(self, b, kind, seed):
        self.b, self.kind, self.lod = b, kind, b.lod
        self.seed = int(seed) + 223 * KINDS.index(kind)
        self.rng = Random(self.seed)
        self.h = HEIGHTS[kind]
        self.uv, self.smooth = [], []
        self.leaves = _texture(b, True)
        self.wood = _texture(b, False)

    def mesh(self, vertices, faces, coords, mat):
        self.b.mesh(vertices, faces, mat)
        self.uv.extend(coords)
        self.smooth.extend([True] * len(faces))

    def twig(self, start, delta, width, tilt, tile, fold):
        tangent = delta.normalized()
        side = tangent.cross(UP)
        if side.length_squared < 1.0e-6:
            side = V((1, 0, 0))
        side.normalize()
        side = side * cos(tilt) + tangent.cross(side) * sin(tilt)
        normal = tangent.cross(side)
        verts, faces, uv = [], [], []
        nx = 1 if self.lod == 2 else 2
        hanging = self.kind == "willow" and delta.z < 0
        ny = (3, 2, 1)[self.lod] if hanging else (2 if self.lod == 0 else 1)
        droop = delta.copy()
        droop.z = 0
        for j in range(ny + 1):
            y = j / ny
            for i in range(nx + 1):
                x = i / nx - 0.5
                bend = (2.2 * x * x + 0.85 * x * (y - 0.5)) * fold + 0.15 * y * (y - 1)
                offset = (1 + 0.32 * x * y) * x * width
                route = delta * y
                if hanging:
                    route += droop * (0.66 * y * (1 - y))
                verts.append(start + route + side * offset + normal * (width * bend))
                uv.append(((tile % 4 + x + 0.5) * 0.25, (3 - tile // 4 + y) * 0.25))
                if i and j:
                    k = len(verts) - 1
                    faces.append((k - nx - 2, k - nx - 1, k, k - 1))
        self.mesh(verts, faces, [uv[x] for f in faces for x in f], self.leaves)

    def limb(self, knots, radii, sides, main=False, wash=0.):
        verts, faces, uv = [], [], []
        lateral, advance = None, 0.37
        for j, p in enumerate(knots):
            fwd = (knots[min(j + 1, len(knots) - 1)] - knots[max(j - 1, 0)]).normalized()
            if lateral is None:
                lateral = fwd.orthogonal().normalized()
            else:
                lateral = (lateral - lateral.dot(fwd) * fwd).normalized()
            second = fwd.cross(lateral)
            prev = advance
            if wash:
                # The lower 27.5% of bark.png contains the rough limewash
                # boundary. Give the band its own metric UV interval.
                if p.z <= wash:
                    advance = .012 + .263*p.z/wash
                else:
                    advance = .275 + .69*(p.z-wash)/(knots[-1].z-wash)
            elif main:
                advance = 0.35 + 0.60 * p.z / max(0.05, knots[-1].z)
            elif j:
                advance += 0.55 * (p - knots[j - 1]).length / max(0.6, (knots[-1] - knots[0]).length)
                advance = min(0.98, advance)
            for i in range(sides):
                a = tau * i / sides
                radius = radii[j] * (1 + 0.07 * sin(i * 9.1 + j * 0.7))
                verts.append(p + radius * (lateral * cos(a) + second * sin(a)))
                if j:
                    k, l = (j - 1) * sides + i, (j - 1) * sides + (i + 1) % sides
                    faces.append((k, l, l + sides, k + sides))
                    x, y = i / sides, (i + 1) / sides
                    uv.extend(((x, prev), (y, prev), (y, advance), (x, advance)))
        for start, step, z in ((sides - 1, -1, 0.01 if main else 0.42), (len(verts) - sides, 1, 0.92)):
            faces.append(tuple(start + i * step for i in range(sides)))
            uv.extend([(0.5, z)] * sides)
        self.mesh(verts, faces, uv, self.wood)

    def brace(self, base, at):
        b = self.b
        wrap = b.define("Botany.Wrap", "#508876")
        band = b.define("Botany.Tie", "#394837")
        cane = b.define("Botany.Stake", "#96795d")

        def run(a, c, width, mat, n):
            initial = len(b.f)
            b.rod(a, c, width, mat, n=n)
            for f in b.f[initial:]:
                self.uv.extend([(0, 0)] * len(f))
                self.smooth.append(True)

        run(base + UP * 0.08, at, 0.102, wrap, (10, 8, 5)[self.lod])
        for i in range(3):
            d = _axis(tau * i / 3 + 0.18)
            run(d * 0.90, at + d * 0.075 + UP * 0.18, 0.032, cane, (6, 4, 3)[self.lod])
        run(at - UP * 0.05, at + UP * 0.01, 0.145, band, 8)

    def tree(self):
        radius, base, top, trunk, tiles = TREES[self.kind]
        willow = self.kind == "willow"
        young = self.kind == "sapling"
        slim = self.kind in ("ginkgo", "sapling")
        crown = self.kind in ("topiary", "osmanthus")
        spreading = self.kind in ("plane", "camphor")
        l = self.lod
        h, u = self.h, self.rng.uniform
        habit = Random(8100037 + self.seed * 541)
        n = (11 if young else 18 if slim else 16 if spreading else 14) + habit.randint(-1, 1)
        base *= habit.uniform(0.90, 1.12)
        top *= habit.uniform(0.94, 1.04)
        trunk *= habit.uniform(0.91, 1.12)
        aspect = habit.uniform(0.86, 1.16)
        sunward = habit.uniform(0, tau)
        taper = habit.uniform(0.70, 1.15)
        warmth = habit.choice(tiles)

        a0 = u(0, tau)
        lean = _axis(a0) * h * u(0.012, 0.04 if slim or crown else 0.068)
        main = [V((0, 0, 0)), lean * 0.02 + UP * 0.18]
        main += [
            lean * (0.45 + t)
            + _axis(a0 + i * 2.4) * (trunk * u(0.14, 0.62))
            + UP * (h * (base + (top - base) * t))
            for i, t in enumerate((0, 0.22, 0.44, 0.66, 0.85, 1.0))
        ]
        self.limb(
            main,
            [f * trunk for f in (1.52, 1.12, 0.92, 0.76, 0.61, 0.48, 0.31, 0.12)],
            (10, 8, 5)[l],
            main=True,
        )
        if young:
            self.brace(main[0], main[1].lerp(main[2], 0.84))
        if l == 0 and not young:
            for k in range(6):
                d = _axis(k * 2.4)
                self.limb(
                    [
                        main[0] + d * trunk * 0.65 + UP * 0.25,
                        main[0] + d * trunk * 1.40 + UP * 0.075,
                        main[0] + d * trunk * 2.55 + UP * 0.02,
                    ],
                    [trunk * 0.52, trunk * 0.42, 0.018],
                    5,
                )

        for i in range(n):
            r = Random(134819 * (i + 1) + self.seed)
            t = i / max(1, n - 1)
            a = a0 + i * 2.39996 + r.uniform(-0.46, 0.46)
            d, side = _axis(a), _axis(a + tau / 4)
            level = min(4.99, max(0.0, t * 4.99 + r.uniform(-0.12, 0.12)))
            j = int(level) + 2
            p = main[j].lerp(main[j + 1], level % 1)
            shape = (1.0 - t * 0.82) ** taper if slim else sqrt(max(0.04, 1 - (t * 0.96) ** 2))
            span = shape * radius * r.uniform(0.45, 0.80) * (1 + 0.14 * cos(a - sunward))
            climb = (0.085 + sin(t * 3) * 0.044) * h * r.uniform(0.65, 1.32) * aspect
            if self.kind == "ginkgo":
                climb *= 0.70 + 0.55 * t
            elif spreading:
                climb *= 1.48 if i % 4 == 0 else 0.92
            end = p + d * span + UP * climb + side * r.uniform(-0.2, 0.2) * span
            elbow = p.lerp(end, 0.48) + side * r.uniform(-0.12, 0.12) * span
            elbow += UP * (0.30 if willow else r.uniform(-0.22, 0.14)) * climb
            thickness = trunk * (0.41 - 0.235 * t)
            self.limb([p, elbow, end], [thickness, thickness * 0.68, thickness * 0.24], (7, 5, 3)[l])

            groups = (4, 3, 2)[l] if young else (5, 3, 2)[l]
            number = (4, 3, 2)[l] if young else (5, 4, 3)[l]
            if self.kind == "plum":
                number = max(2, number - 1)
            for g in range(groups):
                a1 = a + (g - (groups - 1) / 2) * 2.4 / groups
                sprout = _axis(a1)
                start = end.lerp(elbow, r.uniform(0, 0.90) if g else 0)
                step = radius * r.uniform(0.11, 0.30)
                tip = start + sprout * step + UP * step * r.uniform(-0.26, 1.22)
                if l == 0:
                    knuckle = start.lerp(tip, 0.58) + side * step * 0.11
                    self.limb([start, knuckle, tip], [thickness * 0.52, thickness * 0.28, 0.006], 4)
                elif l == 1:
                    self.limb([start, tip], [thickness * 0.40, 0.008], 3)
                else:
                    tip = start

                if willow and l < 2:
                    self.twig(tip, sprout * 0.60 + UP * 0.32, 0.76, r.uniform(-1, 1), r.choice((0, 1, 8)), 0.25)
                    for k in range((5, 3)[l]):
                        v = _axis(a1 + r.uniform(-1.55, 1.55))
                        mid = tip + v * r.uniform(0.24, 0.76) + UP * r.uniform(-0.25, 0.32)
                        stem = mid + v * 0.20 - UP * r.uniform(0.50, 1.05)
                        self.limb([tip, mid, stem], [0.008, 0.005, 0.0026], 3)
                        length = min(stem.z - 0.45, r.uniform(0.65, 1.75))
                        for strand in range((3, 2)[l]):
                            a2 = mid.lerp(stem, r.uniform(0.25, 0.95))
                            delta = _axis(a1 + 2.4 * strand) * r.uniform(0.07, 0.28) - UP * length * r.uniform(0.66, 1.12)
                            self.twig(a2, delta, r.uniform(0.23, 0.50), r.uniform(-1.3, 1.3), r.choice((8, 8, 9)), 0.21)
                    continue

                for k in range(number):
                    az = a1 + k * 2.4 + r.uniform(-0.22, 0.22)
                    v = _axis(az)
                    size = radius * (0.34, 0.52, 0.86)[l] * r.uniform(0.68, 1.22)
                    if slim and not young:
                        size *= 1.12
                    if willow:
                        shoot = v * r.uniform(0.16, 0.66) + sprout * 0.22 - UP * r.uniform(0.85, 2.0)
                        if k == 0:
                            shoot = sprout * 0.64 + UP * 0.52
                        delta = shoot * size
                        delta.z = max(-tip.z + 0.38, delta.z)
                        width = 0.65 * size
                    else:
                        shoot = v + sprout * 0.17 + UP * r.uniform(-0.50, 1.65 if slim else 1.22)
                        if crown:
                            shoot.z *= 0.78
                        delta = shoot.normalized() * size
                        width = size * r.uniform(0.84, 1.22)
                    self.twig(
                        tip,
                        delta,
                        width,
                        r.uniform(-1.65, 1.65),
                        warmth if k == 0 else r.choice(tiles),
                        r.uniform(-0.50, 0.50),
                    )

    def hedge(self):
        r, l = self.rng, self.lod
        shrub = self.kind == "shrub"
        tiles = [14] if self.kind == "purplehedge" else [0, 1, 2, 3, 4, 6]
        n = (26, 15, 9)[l]
        dominant = r.choice(tiles)
        light = r.uniform(0, tau)
        length = (0.60, 0.69, 0.86)[l] * self.h
        for i in range(n):
            a = i * 2.4 + r.uniform(-0.46, 0.46)
            d = _axis(a)
            if shrub:
                p = d * (r.random() ** 0.5) * 0.56
                target = self.h * (0.50 - p.length * 0.38) * (1 + 0.25 * cos(a + light))
            else:
                p = V(((i / n - 0.5) * 1.87, r.uniform(-0.25, 0.25), 0))
                target = self.h * (0.25 + 0.052 * sin(3.5 * p.x + light))
            node = p + UP * target
            size = length * r.uniform(0.76, 1.20 if shrub else 1.08)
            if l < 2 or shrub:
                self.limb([p * (0.73 if shrub else 0.98), node], [0.020, 0.007], 4)
            else:
                node -= UP * (target * 0.45)
            for j in range((7, 5, 4)[l]):
                a1 = a + j * 2.4 + r.uniform(-0.50, 0.50)
                delta = (_axis(a1) + UP * r.uniform(-0.45, 2.05)).normalized() * size
                if j == 0 and not shrub:
                    delta = (_axis(a1) * 0.92 - UP * 0.46) * length
                self.twig(
                    node,
                    delta,
                    size * 1.08,
                    r.uniform(-1.6, 1.6),
                    dominant if j == 1 else r.choice(tiles),
                    r.uniform(-0.42, 0.42),
                )

    def bamboo(self):
        r, l = self.rng, self.lod
        culm = self.b.define("Botany.Culm", "#8b8f46")
        joint = self.b.define("Botany.Joint", "#b2ac70")
        for i in range((14, 9, 6)[l]):
            d = _axis(2.4 * i)
            start = d * sqrt(i) * 0.115
            end = start + UP * r.uniform(3.6, 4.8) + d * r.uniform(0.05, 0.40)
            initial = len(self.b.f)
            self.b.rod(start, end, 0.028, culm, n=(7, 5, 4)[l], r2=0.013)
            if l == 0:
                for j in range(1, 12):
                    p = start.lerp(end, j / 12)
                    self.b.rod(p, p + UP * 0.013, 0.032 - j * 0.0012, joint, n=6)
            for f in self.b.f[initial:]:
                self.uv.extend([(0, 0)] * len(f))
                self.smooth.append(True)
            for j in range((11, 7, 5)[l]):
                node = start.lerp(end, r.uniform(0.48, 0.99))
                delta = _axis(i + j * 2.4) * r.uniform(0.28, 0.72) + UP * r.uniform(0.04, 0.85)
                self.twig(node, delta, (0.44, 0.62, 0.80)[l], r.uniform(-1.6, 1.6), r.choice([8, 9, 10]), 0.32)

    def finish(self):
        points = self.b.v
        zmax = max(0.05, max(v[2] for v in points))
        if self.kind in TREES or self.kind in ("shrub", "bamboo"):
            radius = TREES[self.kind][0] if self.kind in TREES else (1.05 if self.kind == "bamboo" else 0.90)
            span = max(0.1, max(max(v[i] for v in points) - min(v[i] for v in points) for i in (0, 1)))
            sx = sy = 2 * radius / span
        else:
            sx = 1.08 / max(0.1, max(abs(v[0]) for v in points))
            sy = 0.46 / max(0.1, max(abs(v[1]) for v in points))
        sz = self.h / zmax
        self.b.v = [(x * sx, y * sy, max(0.0, z * sz)) for x, y, z in points]
        o = self.b.flush()
        mesh = o.data
        layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [v for xy in self.uv for v in xy])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        return o


def _grass(b, r, reed=False):
    blades = [
        b.define(f"Botany.Blade.{i}", c)
        for i, c in enumerate(("#506832", "#65783f", "#8a984c", "#a3a260", "#837e4e"))
    ]
    scale = r.uniform(0.70, 1.12)
    wind = _axis(r.uniform(0, tau)) * r.uniform(0.015, 0.10 if reed else 0.03)
    for i in range((9, 6, 4)[b.lod]):
        root = _axis(i * 2.4 + r.uniform(-0.16, 0.16)) * sqrt(i) * r.uniform(0.07, 0.095)
        age = r.random()
        for j in range((12, 8, 5)[b.lod]):
            a = j * 2.4 + r.uniform(-0.22, 0.22)
            d = _axis(a)
            side = _axis(a + tau / 4) * (r.uniform(0.032, 0.070) if reed else r.uniform(0.006, 0.016))
            p = root + d * r.uniform(0, 0.04)
            h = HEIGHTS["reed" if reed else "grass"] * r.uniform(0.55, 0.85 + 0.18 * age) * scale
            arch = r.uniform(0.08, 0.22 + 0.24 * age)
            tip = p + wind + d * r.uniform(0.07, 0.34 if reed else 0.18) + UP * h * (1 - 0.42 * arch)
            mid = p.lerp(tip, 0.46) + UP * (h * arch)
            hue = r.choice(blades[:3] if reed and r.random() > 0.16 * age else blades)
            if b.lod < 2:
                b.mesh(
                    [p - side * 0.54, p + side * 0.54, mid - side * 0.84, mid + side * 0.84, tip],
                    [(0, 1, 3, 2), (2, 3, 4)],
                    hue,
                )
            else:
                b.face([p - side, p + side, tip], hue)


def _lotus(b, r):
    """Jiuzhou Lake summer blooming pink lotus pond (荷花与层叠荷叶, P14/P02U-37)."""
    pads = [
        b.define(f"Botany.LotusPad.{i}", c, 0.58)
        for i, c in enumerate(("#2f5d2c", "#3e7036", "#4f8342", "#62944d"))
    ]
    stem = b.define("Botany.LotusStem", "#4b6935", 0.72)
    petal_outer = b.define("Botany.LotusPetal", "#f299b4", 0.50)
    petal_inner = b.define("Botany.LotusPetalDeep", "#e06c94", 0.48)
    gold = b.define("Botany.LotusHeart", "#f2c94c", 0.58)
    count = (13, 9, 6)[b.lod]
    sides = (12, 9, 6)[b.lod]
    bloom_indices = (1, 4, 8) if b.lod == 0 else ((1, 5) if b.lod == 1 else (1,))
    for i in range(count):
        a = i * 2.39996 + r.uniform(-0.28, 0.28)
        dist = 0.16 + 0.62 * sqrt(i / max(1, count))
        cx, cy = dist * cos(a), dist * sin(a)
        # Layered floating water-level pads + standing cupped emerald lotus leaves
        standing = (i % 3 != 0)
        cz = r.uniform(0.14, 0.52) if standing else r.uniform(0.015, 0.045)
        rad = r.uniform(0.20, 0.36)
        b.rod((cx * 0.65, cy * 0.65, -0.35), (cx, cy, cz - 0.01), 0.011, stem, n=4)
        tilt = r.uniform(-0.18, 0.18) if standing else 0.0
        cup = 0.048 if standing else 0.012
        verts = [(cx, cy, cz - cup * 0.5)]
        for k in range(sides):
            ang = tau * k / sides
            rr = rad * (1 + 0.09 * sin(3 * ang + i))
            verts.append((cx + rr * cos(ang), cy + rr * sin(ang), cz + cup + tilt * rr * cos(ang - a)))
        faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
        b.mesh(verts, faces, r.choice(pads))
        if i in bloom_indices:
            # Sculpted multi-petal blooming pink lotus flower (#F299B4 outer + #E06C94 inner + #F2C94C golden heart!)
            fx, fy, fz = cx * 0.58, cy * 0.58, r.uniform(0.46, 0.72)
            b.rod((fx * 0.80, fy * 0.80, -0.35), (fx, fy, fz), 0.012, stem, n=4)
            b.sphere((fx, fy, fz + 0.036), (0.046, 0.046, 0.032), gold, n=8 if b.lod < 2 else 5, rings=4 if b.lod < 2 else 3)
            # Outer ring of wide cupped pale-pink petals (#F299B4)
            n_out = 10 if b.lod == 0 else (8 if b.lod == 1 else 6)
            for k in range(n_out):
                pa = tau * k / n_out + i * 0.4
                d = _axis(pa)
                s = _axis(pa + tau / 4) * 0.048
                base = V((fx, fy, fz + 0.008))
                mid = base + d * 0.085 + UP * 0.034
                tip = base + d * 0.165 + UP * 0.088
                b.face([base, mid + s, tip, mid - s], petal_outer)
            # Inner ring of upright deeper rose-pink petals (#E06C94) cupping the golden stamen heart
            if b.lod < 2:
                n_in = 8 if b.lod == 0 else 6
                for k in range(n_in):
                    pa = tau * (k + 0.5) / n_in + i * 0.4
                    d = _axis(pa)
                    s = _axis(pa + tau / 4) * 0.038
                    base = V((fx, fy, fz + 0.018))
                    mid = base + d * 0.055 + UP * 0.055
                    tip = base + d * 0.100 + UP * 0.125
                    b.face([base, mid + s, tip, mid - s], petal_inner)


def _treepit(b):
    b.box((0, 0, 0.043), (1.42, 1.42, 0.086), "soil")
    for sign in (-1, 1):
        b.box((sign * 0.76, 0, 0.065), (0.105, 1.62, 0.13), "stone")
        b.box((0, sign * 0.76, 0.065), (1.42, 0.105, 0.13), "stone")
        if b.lod == 0:
            for j in range(-8, 9):
                gap = 0.29 if abs(j) < 4 else 0.004
                length = 0.69 - gap
                b.box((sign * (gap + length * 0.5), j * 0.078, 0.103), (length, 0.034, 0.028), "steel")


def _flowerbed(b, r, gold=False):
    palette = [
        b.define(f"Botany.Petal.{i}", c)
        for i, c in enumerate(("#f6b944", "#c94e3f", "#e4842d", "#eddd91", "#e2a628", "#f7cf58"))
    ]
    leaf = [
        b.define(f"Botany.Rosette.{i}", c)
        for i, c in enumerate(("#324b21", "#546829", "#648039", "#8b923a"))
    ]
    florets = (0, 0, 3, 4, 5, 5) if gold else (0, 1, 1, 2, 2, 3)
    phase = r.uniform(0, tau)
    if b.lod != 2:
        b.box((0, 0, 0.015), (1.92, 0.78, 0.03), "soil")
    count = (40, 28, 16)[b.lod]
    for i in range(count):
        x = 1.88 * ((0.754877666 * i + 0.135 * phase) % 1 - 0.5)
        y = 0.76 * ((0.569840296 * i + 0.065 * phase) % 1 - 0.5)
        p = V((x, y, 0))
        h = (0.24 if gold else 0.30) * r.uniform(0.75, 1.15)
        a = phase + i * 2.4
        for j in range((8, 5, 3)[b.lod]):
            d = _axis(a + j * 2.4)
            tip = p + d * r.uniform(0.09, 0.18) + UP * h * r.uniform(0.28, 0.80)
            side = d.cross(UP) * r.uniform(0.025, 0.05)
            mid = p.lerp(tip, 0.55) + UP * 0.05
            b.face([p, mid + side, tip, mid - side], r.choice(leaf))
        for j in range((2, 2, 1)[b.lod]):
            d = _axis(a + j * 2.4)
            q = p + d * r.uniform(0.04, 0.12) + UP * h * r.uniform(0.82, 1.15)
            rad = r.uniform(0.035, 0.055)
            side = d.cross(UP) * rad
            b.face([q - d * rad, q + side + UP * 0.018, q + d * rad, q - side + UP * 0.015], palette[r.choice(florets)])


def build(b, kind, seed=0):
    """Build one origin-centred plant prototype in an empty Kit and return the object."""
    if kind not in HEIGHTS:
        raise ValueError("Unknown Pidu plant: " + str(kind))
    if b.f:
        raise ValueError("pidu_botany needs its own empty Kit for local UVs")
    if kind in TREES or kind in ("hedge", "purplehedge", "shrub", "bamboo"):
        plant = _Plant(b, kind, seed)
        if kind in TREES:
            plant.tree()
        elif kind == "bamboo":
            plant.bamboo()
        else:
            plant.hedge()
        return plant.finish()
    if kind == "treepit":
        _treepit(b)
    elif kind == "lotus":
        _lotus(b, Random(seed))
    elif kind in ("grass", "reed"):
        _grass(b, Random(seed), kind == "reed")
    else:
        _flowerbed(b, Random(seed), kind == "goldbed")
    return b.flush()


# Adult campus trees use a continuous inner shade, overlapping masses on the
# ends of boughs and folded sprigs at the silhouette. District trees retain
# the small, original prototype above. Dimensions are in metres at scale 1.
# radius, height, first green growth, trunk radius, sunny crown colour (sRGB)
MATURE = {
    'camphor': (5.65, 13.7, 3.68, .244, (85, 129, 75)),
    'plane': (6.26, 15.2, 4.24, .266, (118, 149, 79)),
    'ginkgo': (4.55, 14.8, 3.75, .212, (123, 151, 73)),
    'osmanthus': (3.83, 8.8, 2.74, .185, (78, 119, 64)),
    'willow': (4.74, 10.9, 3.48, .239, (124, 151, 78)),
    'plum': (3.37, 7.6, 2.61, .159, (121, 110, 65)),
}
CANOPY_MATERIAL = 'Botany.Canopy'
CANOPY_TINT = 'CanopyTint'


def _leaf_relief():
    """One repeating, greyscale inner-leaf tile. No external texture files."""
    import numpy as np
    name = 'Pidu · 林冠叶面'
    im = bpy.data.images.get(name)
    if im:
        return im
    n = 384
    rng = np.random.default_rng(354818)
    # Scatter overlapping lanceolate leaves into a wrapping buffer. Each
    # leaf is folded on its midrib. Several sizes avoid a regular pattern.
    gray = np.full((n, n), .39, dtype='f')
    for length, count in ((12, 1560), (8, 2310), (5, 2680)):
        dy, dx = np.mgrid[-length:length+1, -length:length+1].reshape(2, -1)
        a = rng.uniform(0., tau, (count, 1))
        c, s = np.cos(a), np.sin(a)
        u = (c*dx+s*dy) / rng.uniform(length*.64, length, (count, 1))
        v = (s*dx-c*dy) / rng.uniform(length*.3, length*.59, (count, 1))
        shape = u*u + abs(v)**1.36
        rows, cols = np.where(shape <= 1)
        x, y = rng.integers(0, n, size=(2, count))
        light = rng.uniform(.42, .98, count)
        values = light[rows] + .095*v[rows, cols] + .067*u[rows, cols]
        values += .063*(abs(v[rows, cols]) < .09)
        gray[(y[rows]+dy[cols]) % n, (x[rows]+dx[cols]) % n] = values
    rgba = np.ones((n, n, 4), dtype='f')
    rgba[:, :, :3] = np.clip(gray, .24, 1.)[:, :, None]
    im = bpy.data.images.new(name, width=n, height=n, alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    return im


def _canopy_material(b):
    m = b.define(CANOPY_MATERIAL, '#526c32', rough=.82)
    nt = m.node_tree
    if nt.nodes.get(CANOPY_TINT):
        return m
    shader = next(v for v in nt.nodes if v.type == 'BSDF_PRINCIPLED')
    shader.inputs['Specular IOR Level'].default_value = .16
    tint = nt.nodes.new('ShaderNodeVertexColor')
    tint.name = tint.layer_name = CANOPY_TINT
    tint.location = (-760, 380)
    relief = nt.nodes.new('ShaderNodeTexImage')
    relief.image = _leaf_relief()
    relief.location = (-790, 90)
    # Blender's glTF exporter recognises vertex colour multiplication on
    # the RGBA Mix node. The legacy MixRGB node writes an unused COLOR_1.
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.
    mix.location = (-410, 345)
    nt.links.new(tint.outputs['Color'], mix.inputs[6])
    nt.links.new(relief.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], shader.inputs['Base Color'])
    if b.lod < 2:
        shader.inputs['Emission Strength'].default_value = .059
        nt.links.new(mix.outputs[2], shader.inputs['Emission Color'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .50
        bump.inputs['Distance'].default_value = .043
        bump.location = (-310, -165)
        nt.links.new(relief.outputs['Color'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return m


class _Mature(_Plant):
    def __init__(self, b, kind, seed):
        super().__init__(b, kind, seed)
        self.radius, self.h, self.green, self.girth, color = MATURE[kind]
        self.crown = _canopy_material(b)
        self.tint = {}
        self.habit = Random(849375 + 5303*self.seed)
        self.tapered = kind == 'ginkgo' and seed % 2 == 0
        if self.tapered:
            color = (74, 122, 79)
        self.hue = tuple(v*self.habit.uniform(.89, 1.12) for v in color)
        self.slope = self.habit.uniform(-.21, .21)
        self.willow = kind == 'willow'
        self.upright = kind == 'ginkgo'
        self.clipped = kind == 'osmanthus'
        self.tiles = {
            'camphor': (0, 1, 1, 2, 3), 'plane': (2, 3, 4, 6),
            'ginkgo': (1, 2, 3, 4) if self.tapered else (4, 5, 6, 7),
            'osmanthus': (0, 1, 2, 3),
            'willow': (8, 9, 10, 11), 'plum': (3, 4, 5, 12, 14),
        }[kind]

    def mass(self, at, x, y, z, az, level):
        """Asymmetric, fluted branch volume with darker underside and interior."""
        rand, lod = self.rng.uniform, self.lod
        rings, sides = (
            ((9, 16), (6, 11), (3, 7)),
            ((6, 11), (4, 8), (2, 5)),
            ((4, 8), (2, 5), (2, 4)),
        )[level][lod]
        start = len(self.b.v)
        a, b = _axis(az), _axis(az+tau*.25)
        phase, phase2, spin = rand(0, tau), rand(0, tau), rand(-.18, .18)
        shear = rand(-.22, .22)
        ragged = .065 if self.clipped else .17
        value = rand(.87, 1.12) * (.78 if not level else 1.06)
        verts, faces, uv = [], [], []
        reps = (max(.75, (x+y)*.54), max(.70, z*.56))
        offset = rand(0, 1), rand(0, 1)
        for j in range(rings+2):
            v = j/(rings+1)
            angle = (v-.5)*tau*.5
            r = max(0., cos(angle)) ** .88
            t = sin(angle)
            for i in range(1 if j in (0, rings+1) else sides):
                phi = i*tau/sides + spin*j + phase
                w = r*(1. + ragged*(.67*sin(3*phi+1.2*t) + .58*cos(5*phi+phase2-2*t)
                                     + rand(-.75, .75)))
                u = w*cos(phi)
                point = at + a*(x*(u+t*shear)) + b*(y*w*sin(phi))
                point.z += z*(t + r*rand(-ragged, ragged) + self.slope*u)
                k = len(verts)
                verts.append(point)
                exposure = value * (.86 + .25*t + rand(-.08, .09))
                self.tint[start+k] = tuple(min(1., (f*exposure/255.)**2.2) for f in self.hue)
        last = len(verts)-1
        for j in range(rings+1):
            for i in range(sides):
                l = 1 + (j-1)*sides + i
                r = 1 + (j-1)*sides + (i+1) % sides
                if not j:
                    f = ((0, .5, 0), (r+sides, 1, 1), (l+sides, 0, 1))
                elif j == rings:
                    f = ((l, 0, 0), (r, 1, 0), (last, .5, 1))
                else:
                    f = ((l, 0, 0), (r, 1, 0), (r+sides, 1, 1), (l+sides, 0, 1))
                faces.append(tuple(k for k, _, _ in f))
                uv.extend((offset[0]+reps[0]*(i+du)/sides,
                           offset[1]+reps[1]*(j+dv)/(rings+1)) for _, du, dv in f)
        self.mesh(verts, faces, uv, self.crown)

    def fringe(self, center, side, across, height, az):
        """Project sprigs beyond each branch mass in local crown coordinates."""
        rng, lod = self.rng, self.lod
        u = rng.uniform
        ex, ey = _axis(az), _axis(az+tau*.25)
        number = (64, 32, 12)[lod]
        for i in range(number):
            angle = 2.39996*i + u(-.29, .29) - .35
            t = u(-.94, .96)
            s = sqrt(1.-t*t)
            v = ex*(s*cos(angle)) + ey*(s*sin(angle)) + UP*t
            offset = ex*(side*s*cos(angle)) + ey*(across*s*sin(angle)) + UP*(height*t)
            base = center + offset*u(.64, .91)
            size = (side+across)*(.34, .44, .59)[lod]*u(.75, 1.28)
            if self.willow and i % 3:
                direction = (v*.39 + _axis(angle+az)*.17 - UP*u(.80, 1.82))*size
                width = size*u(.31, .66)
                tile = rng.choice((8, 8, 9, 10))
            else:
                direction = (v + _axis(az+angle)*.38 + UP*u(-.15, .52)).normalized()*size
                width = size*u(.78, 1.25)
                tile = rng.choice(self.tiles)
            if lod == 0 and i % 5 == 0:
                root = center+offset*.21
                self.limb([root, base, base+direction*.61], [.021, .012, .0035], 3)
            self.twig(base, direction, width, u(-1.34, 1.34), tile, u(-.41, .41))

    def populate(self):
        rng, lod = self.habit, self.lod
        u = rng.uniform
        h, r = self.h, self.radius
        d = self.girth*u(.91, 1.11)
        turn = u(0, tau)
        lean = _axis(turn)*(h*u(.012, .049))
        fork = self.green - u(.30, .73)
        wash = u(.95, 1.22)
        # Extra ring exactly at the end of the painted section. UVs above
        # this ring always address untreated wood, including lateral limbs.
        knots = [V((0, 0, 0)), UP*.24, UP*wash+lean*.037, UP*fork+lean*.16]
        for i in range(4):
            z = fork + (h*.85-fork)*(i+1)*.25
            knots.append(lean*(.2+.2*i)+_axis(i*2.37+turn)*d*u(.24, .72)+UP*z)
        self.limb(knots, [d*w for w in (1.42, 1.12, 1., .86, .72, .56, .33, .12)],
                  (12, 8, 6)[lod], main=True, wash=wash)
        if not lod:
            for i in range(6):
                a = _axis(i*2.40+turn)
                self.limb([a*d*.81+UP*.205, a*d*1.32+UP*.061, a*d*2.1+UP*.012],
                          [d*.37, d*.29, .009], 5, wash=.31)
        self.branches = len(self.b.v)
        crown = h-self.green
        wide = .44 if self.upright else .56
        center = UP*(self.green+crown*.527) + lean*.62
        self.mass(center, r*wide, r*(wide-.06), crown*.40, turn, 0)
        lobes = (10 if self.upright else 9 if self.clipped else 11) + rng.randrange(2)
        for i in range(lobes):
            t = (i+.35)/lobes
            az = turn + i*2.39996 + u(-.31, .31)
            branch = _axis(az)
            length = r * u(.45, .68)
            length *= (1.-t*.7) if self.upright else sqrt(1.-.91*t*t)
            height = self.green + crown*(.28 + .50*t + u(-.066, .066))
            at = lean*(.29+t*.69) + branch*length + UP*height
            depth = r*u(.33, .49)*((1.-.45*t) if self.upright else 1.)
            width = depth*u(.86, 1.24)
            thick = min(crown*u(.23, .32), h+.17-height)
            if self.upright:
                thick *= 1.18
            section = t*3.23
            j = min(6, int(section)+3)
            base = knots[j].lerp(knots[j+1], section % 1.)
            elbow = base.lerp(at, .52) + _axis(az+1.57)*u(-.45, .45) + UP*u(-.29, .39)
            tw = d*(.53-.23*t)
            if lod < 2 or t < .67:
                self.limb([base, elbow, at], [tw, tw*.66, tw*.21], (7, 5, 3)[lod])
            # Opaque lobes carry most of the shade. A leaf fringe should
            # soften their boundary without being the sole source of shade.
            full = .95 if lod == 2 else .85
            self.mass(at, depth*full, width*(full+.03), thick*.78, az, 1)
            if lod < 2:
                for j in range(3 if lod == 0 else 2):
                    phi = az + u(-.29, .29) + (-1 if j == 0 else 1)*1.37*j
                    off = _axis(phi)*depth*u(.6, .94)+UP*thick*u(-.66, .72)
                    tip = at+off
                    self.limb([elbow, at+off*.38, tip], [tw*.42, .025, .008], 3)
                    self.mass(tip, depth*.39, width*.45, thick*.38, phi, 2)
            self.fringe(at, depth, width, thick, az)

    def finish_mature(self):
        # Compress protruding tips gradually to a known radius. The placement
        # code can then test each crown against its own actual building gap.
        r, h, green = self.radius, self.h, self.green
        def point(i, p):
            x, y, z = p
            d = sqrt(x*x+y*y)
            if d > .76*r:
                k = d/r-.76
                factor = (.76+.24*k/(.24+k))*r/d
                x *= factor
                y *= factor
            if z > h*.91:
                k = z/h-.91
                z = h*(.91+.09*k/(.09+k))
            if self.tapered and z > .49*h:
                # Apply the same taper to the woody leader and its leaves,
                # keeping branch tips attached to the higher, narrower whorls.
                tip = 1.-.95*((z/h-.49)/.51)**1.34
                x *= tip
                y *= tip
            if i >= self.branches and z < green+.61:
                # Keep low leaf tips and hanging shoots above the footway.
                # A soft limit also prevents a row of cut-flat bottom leaves.
                low = green-(1.07 if self.willow else .34)
                span = green+.61-low
                z = low + span*span/(span+green+.61-z)
            return x, y, max(0., z)
        self.b.v = [point(i, p) for i, p in enumerate(self.b.v)]
        obj = self.b.flush()
        mesh = obj.data
        layer = mesh.uv_layers.get('UVMap') or mesh.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', [f for xy in self.uv for f in xy])
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        color = mesh.color_attributes.new(name=CANOPY_TINT, type='BYTE_COLOR', domain='POINT')
        color.data.foreach_set('color', [v for i in range(len(mesh.vertices))
                                        for v in (*self.tint.get(i, (1., 1., 1.)), 1.)])
        mesh.color_attributes.active_color = color
        mesh.update()
        return obj


def mature(b, kind, seed):
    """Build a shared, outward-bounded campus canopy with an unscaled origin."""
    tree = _Mature(b, kind, seed)
    tree.populate()
    return tree.finish_mature()
