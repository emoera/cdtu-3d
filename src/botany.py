"""Yibin campus plant prototypes. Call once per (kind, seed, LOD), instance the mesh."""

from math import cos, sin, sqrt, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector as V

# Nominal dimensions in metres. Species names denote visual analogues.
HEIGHTS = {
    "camphor": 9.0,
    "ginkgo": 11.5,
    "willow": 7.5,
    "plum": 4.3,
    "topiary": 3.65,
    "hedge": 0.72,
    "purplehedge": 0.72,
    "shrub": 1.35,
    "grass": 0.29,
    "flowerbed": 0.4,
    "treepit": 0.13,
    "sapling": 6.0,
    "bamboo": 4.5,
    "reed": 0.69,
    "goldbed": 0.31,
    "shore_tree": 5.9,
    "rushes": 1.39,
    "lanceleaf": 1.55,
    "sward": 0.19,
}
KINDS = list(HEIGHTS)
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "botany"
UP = V((0, 0, 1))
# Radius, first fork and central stem end (fractions of height), stem radius, atlas.
TREES = {
    "shore_tree": (1.93, 0.27, 0.865, 0.091, (0, 1, 4, 7)),
    "sapling": (1.50, 0.34, 0.89, 0.092, (1, 1, 2, 3, 4)),
    "camphor": (3.50, 0.245, 0.77, 0.189, (0, 1, 1, 2, 3)),
    "ginkgo": (2.80, 0.23, 0.89, 0.157, (4, 4, 5, 6, 7)),
    "willow": (3.50, 0.28, 0.78, 0.235, (8, 9, 10, 11)),
    "plum": (2.30, 0.205, 0.66, 0.115, (12, 13, 13)),
    "topiary": (1.62, 0.45, 0.77, 0.086, (0, 0, 1, 2)),
}


def axis(a):
    return V((cos(a), sin(a), 0))


def texture(b, leaf):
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
        # A small diffuse fill approximates the transmission of thin leaves
        # at low path counts. It also keeps very deep crowns legible in glTF.
        p.inputs["Emission Strength"].default_value = 0.078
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


class Plant:
    """Parametric woody skeleton plus fixed, folded twig clusters in branch space."""

    def __init__(self, b, kind, seed):
        self.b, self.kind, self.lod = b, kind, b.lod
        self.seed = int(seed) + 211 * KINDS.index(kind)
        self.rng = Random(self.seed)
        self.h = HEIGHTS[kind]
        self.uv, self.smooth = [], []
        self.leaves = texture(b, True)
        self.wood = texture(b, False)

    def mesh(self, vertices, faces, coords, mat):
        self.b.mesh(vertices, faces, mat)
        self.uv.extend(coords)
        self.smooth.extend([True] * len(faces))

    def twig(self, start, delta, width, tilt, tile, fold):
        # Local axes follow the stem. No camera constraint or view-dependent UV.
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
        # Anchor the stem base at the actual node. As the spray unfolds, let
        # the left and right sides twist around the midrib by different angles.
        droop = delta.copy()
        droop.z = 0
        for j in range(ny + 1):
            y = j / ny
            for i in range(nx + 1):
                x = i / nx - 0.5
                bend = (2.3 * x * x + 0.87 * x * (y - 0.5)) * fold + 0.16 * y * (y - 1)
                offset = (1 + 0.34 * x * y) * x * width
                route = delta * y
                if hanging:
                    route += droop * (0.68 * y * (1 - y))
                verts.append(start + route + side * offset + normal * (width * bend))
                uv.append(((tile % 4 + x + 0.5) * 0.25, (3 - tile // 4 + y) * 0.25))
                if i and j:
                    k = len(verts) - 1
                    faces.append((k - nx - 2, k - nx - 1, k, k - 1))
        self.mesh(verts, faces, [uv[x] for f in faces for x in f], self.leaves)

    def limb(self, knots, radii, sides, main=False):
        # Parallel transport preserves cylindrical UVs and avoids twisting forks.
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
            if main:
                advance = 0.347 + 0.61 * p.z / knots[-1].z
            elif j:
                advance += 0.55 * (p - knots[j - 1]).length / max(0.6, (knots[-1] - knots[0]).length)
                advance = min(0.98, advance)
            for i in range(sides):
                a = tau * i / sides
                radius = radii[j] * (1 + 0.074 * sin(i * 9.17 + j * 0.74))
                verts.append(p + radius * (lateral * cos(a) + second * sin(a)))
                if j:
                    k, l = (j - 1) * sides + i, (j - 1) * sides + (i + 1) % sides
                    faces.append((k, l, l + sides, k + sides))
                    x, y = i / sides, (i + 1) / sides
                    uv.extend(((x, prev), (y, prev), (y, advance), (x, advance)))
        for start, step, z in (
            (sides - 1, -1, 0.01 if main else 0.42),
            (len(verts) - sides, 1, 0.92),
        ):
            faces.append(tuple(start + i * step for i in range(sides)))
            uv.extend([(0.5, z)] * sides)
        self.mesh(verts, faces, uv, self.wood)

    def growth(self, start, direction, scale, hue):
        """Alternating folded leaf blades along one exposed terminal shoot."""
        side = direction.cross(UP).normalized()
        end = start + direction * scale
        self.limb([start, end], [0.004, 0.002], 3)
        count = 7 if self.lod == 0 else 4
        for j in range(count):
            base = start.lerp(end, (j + 1) / (count + 1))
            perpendicular = side * (1 if j % 2 else -1)
            tip = base + (direction * 0.52 + perpendicular * 0.58 + UP * (0.18 * sin(j))) * scale * 0.5
            mid = base.lerp(tip, 0.54) + UP * 0.012
            width = (tip - base).cross(UP) * 0.22
            self.mesh(
                [base, mid - width, mid + width, tip, mid + UP * 0.007],
                [(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2)],
                [(0, 0)] * 12,
                hue,
            )

    def brace(self, base, at):
        """Teal protective trunk wrap and leaning wooden braces."""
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

        run(base + UP * 0.08, at, 0.105, wrap, (12, 8, 6)[self.lod])
        if self.lod < 2:
            for i in range(1, 9):
                p = base.lerp(at, i / 9)
                run(p, p + UP * 0.024, 0.107, band, 8)
        for i in range(3):
            d = axis(tau * i / 3 + 0.15)
            run(d * 0.93, at + d * 0.076 + UP * 0.193, 0.034, cane, (7, 5, 3)[self.lod])
        run(at - UP * 0.06, at + UP * 0.008, 0.153, band, 8)

    def tree(self):
        radius, base, top, trunk, tiles = TREES[self.kind]
        willow = self.kind == "willow"
        open_tree = self.kind == "shore_tree"
        young = self.kind == "sapling" or open_tree
        slim = self.kind == "ginkgo" or young
        crown = self.kind == "topiary"
        l = self.lod
        h, u = self.h, self.rng.uniform
        # A tree has a persistent growth habit across LODs. The preferred
        # direction of the scaffold branches, taper and bud colour vary between
        # individuals. Fine detail has its own RNG, independent of this stream.
        habit = Random(7000031 + self.seed * 521)
        n = (11 if young else 18 if slim else 14) + habit.randint(-1, 1)
        base *= habit.uniform(0.89, 1.14)
        top *= habit.uniform(0.94, 1.04)
        trunk *= habit.uniform(0.91, 1.14)
        aspect = habit.uniform(0.84, 1.18)
        sunward = habit.uniform(0, tau)
        taper = habit.uniform(0.68, 1.17)
        warmth = habit.choice(tiles)
        new_growth = self.b.define("Botany.Growth", "#738b46") if l < 2 else None
        # Identical major forks and inclination in each detail level.
        a0 = u(0, tau)
        lean = axis(a0) * h * u(0.012, 0.042 if slim or crown else 0.077)
        main = [V((0, 0, 0)), lean * 0.02 + UP * 0.18]
        main += [
            lean * (0.45 + t)
            + axis(a0 + i * 2.4) * (trunk * u(0.14, 0.66))
            + UP * (h * (base + (top - base) * t))
            for i, t in enumerate((0, 0.22, 0.44, 0.66, 0.85, 1))
        ]
        self.limb(
            main,
            [f * trunk for f in (1.54, 1.14, 0.92, 0.76, 0.61, 0.48, 0.32, 0.12)],
            (12, 8, 5)[l],
            main=True,
        )
        if young and (not open_tree or self.seed % 3):
            self.brace(main[0], main[1].lerp(main[2], 0.84))
        if l == 0 and not young:
            for k in range(7):
                d = axis(k * 2.4)
                self.limb(
                    [
                        main[0] + d * trunk * 0.66 + UP * 0.27,
                        main[0] + d * trunk * 1.41 + UP * 0.078,
                        main[0] + d * trunk * 2.67 + UP * 0.022,
                    ],
                    [trunk * 0.54, trunk * 0.45, 0.017],
                    5,
                )
        for i in range(n):
            r = Random(123817 * (i + 1) + self.seed)
            t = i / (n - 1)
            a = a0 + i * 2.39996 + r.uniform(-0.48, 0.48)
            d, side = axis(a), axis(a + tau / 4)
            level = min(4.99, max(0.0, t * 4.99 + r.uniform(-0.13, 0.13)))
            j = int(level) + 2
            p = main[j].lerp(main[j + 1], level % 1)
            shape = (1.0 - t * 0.83) ** taper if slim else sqrt(max(0.03, 1 - (t * 0.98) ** 2))
            span = shape * radius * r.uniform(0.43, 0.78) * (1 + 0.15 * cos(a - sunward))
            climb = (0.085 + sin(t * 3) * 0.044) * h * r.uniform(0.63, 1.36) * aspect
            if open_tree:
                climb *= 1.57
                span *= 0.75
            if self.kind == "ginkgo":
                climb *= 0.68 + 0.56 * t
            elif not slim and not crown:
                # Forked leaders grow higher than the shallower lateral boughs.
                climb *= 1.64 if i % 5 == 0 else 0.96
            end = p + d * span + UP * climb + side * r.uniform(-0.2, 0.2) * span
            elbow = p.lerp(end, 0.48) + side * r.uniform(-0.12, 0.12) * span
            elbow += UP * (0.32 if willow else r.uniform(-0.25, 0.13)) * climb
            thickness = trunk * (0.415 - 0.239 * t)
            self.limb(
                [p, elbow, end],
                [thickness, thickness * 0.68, thickness * 0.24],
                (7, 5, 3)[l],
            )
            if not open_tree and l < 2 and i % (2 if slim else 3) == 0:
                # Co-dominant branches emerge from the crotch, with a short
                # terminal fork and a second set of leaf sprays. Each shoot is
                # physically attached to its supporting limb, even in profile.
                sub = Random(237391 * (i + 1) + self.seed)
                cross = axis(a + sub.choice([-1, 1]) * sub.uniform(0.6, 1.25))
                shoulder = elbow + cross * (0.24 * radius) + UP * (0.072 * h)
                leading = shoulder + cross * (0.11 * radius) + UP * (0.049 * h)
                self.limb(
                    [elbow, shoulder, leading],
                    [thickness * 0.59, thickness * 0.29, 0.007],
                    (5, 3)[l],
                )
                for k in range((4, 3)[l]):
                    stem = leading if k != 1 else shoulder
                    v = axis(a + k * 2.4) + cross * 0.45 + UP * sub.uniform(0.05, 0.82)
                    if willow and k:
                        v.z = sub.uniform(-2.03, -1.26)
                    length = radius * sub.uniform(0.22, 0.39) * (1.0 if not l else 1.34)
                    self.twig(
                        stem,
                        v * length,
                        length,
                        sub.uniform(-1.4, 1.4),
                        sub.choice(tiles),
                        0.27,
                    )
            # Branching is more open on the ornamental flowering specimens.
            groups = (4, 3, 2)[l] if young else (5, 3, 2)[l]
            number = (4, 3, 2)[l] if young else (6, 4, 3)[l]
            if l < 2 and self.kind in ("ginkgo","camphor","sapling","topiary"):
                groups += 1
                number += 2
            if self.kind == "plum":
                number -= 1
            for g in range(groups):
                a1 = a + (g - (groups - 1) / 2) * 2.45 / groups
                sprout = axis(a1)
                start = end.lerp(elbow, r.uniform(0, 0.92) if g else 0)
                step = radius * r.uniform(0.11, 0.31)
                tip = start + sprout * step + UP * step * r.uniform(-0.29, 1.26)
                if l == 0:
                    knuckle = start.lerp(tip, 0.6) + side * step * 0.113
                    self.limb(
                        [start, knuckle, tip],
                        [thickness * 0.53, thickness * 0.29, 0.006],
                        4,
                    )
                elif l == 1:
                    self.limb([start, tip], [thickness * 0.41, 0.008], 3)
                else:
                    tip = start
                if open_tree:
                    for k in range((4, 3, 1)[l]):
                        v = axis(a1 + 2.4 * k) + UP * r.uniform(0.62, 2.45)
                        end2 = tip + v * r.uniform(0.16, 0.41)
                        if l < 2:
                            self.limb([tip, end2], [0.009, 0.0025], 3)
                        if k == 0 or r.random() < 0.28:
                            self.twig(
                                end2 if l < 2 else tip,
                                v.normalized() * r.uniform(0.33, 0.72),
                                r.uniform(0.32, 0.56),
                                r.uniform(-1.2, 1.2),
                                r.choice(tiles),
                                0.32,
                            )
                    continue
                if willow and l < 2:
                    # Weeping shoots leave the bough almost horizontally,
                    # then split into slender pendants under their own weight.
                    self.twig(
                        tip, sprout * 0.62 + UP * 0.34, 0.78, r.uniform(-1, 1), r.choice((0, 1, 8)), 0.26
                    )
                    for k in range((6, 4)[l]):
                        v = axis(a1 + r.uniform(-1.61, 1.61))
                        mid = tip + v * r.uniform(0.25, 0.79) + UP * r.uniform(-0.26, 0.34)
                        stem = mid + v * 0.21 - UP * r.uniform(0.51, 1.1)
                        self.limb([tip, mid, stem], [0.008, 0.005, 0.0026], 3)
                        length = min(stem.z - 0.48, r.uniform(0.62, 1.7))
                        for strand in range((3, 2)[l]):
                            a2 = mid.lerp(stem, r.uniform(0.26, 0.97))
                            delta = axis(a1 + 2.4 * strand) * r.uniform(
                                0.07, 0.29
                            ) - UP * length * r.uniform(0.66, 1.13)
                            self.twig(
                                a2,
                                delta,
                                r.uniform(0.23, 0.52),
                                r.uniform(-1.32, 1.32),
                                r.choice((8, 8, 9)),
                                0.21,
                            )
                    continue
                if g < (2, 1, 0)[l] and self.kind not in ("plum", "willow"):
                    self.growth(
                        tip,
                        (sprout + UP * 0.4).normalized(),
                        r.uniform(0.151, 0.257),
                        new_growth,
                    )
                for k in range(number):
                    az = a1 + k * 2.4 + r.uniform(-0.22, 0.22)
                    v = axis(az)
                    size = radius * (0.35, 0.54, 0.88)[l] * r.uniform(0.67, 1.24)
                    if l < 2 and self.kind in ("ginkgo","camphor","sapling","topiary"):
                        size *= .675
                    if slim and not young:
                        size *= 1.14
                    if willow:
                        shoot = v * r.uniform(0.16, 0.69) + sprout * 0.24 - UP * r.uniform(0.85, 2.1)
                        if k == 0:
                            shoot = sprout * 0.66 + UP * 0.54
                        delta = shoot * size
                        delta.z = max(-tip.z + 0.38, delta.z)
                        width = 0.66 * size
                    else:
                        shoot = v + sprout * 0.17 + UP * r.uniform(-0.53, 1.72 if slim else 1.24)
                        if crown:
                            shoot.z *= 0.77
                        delta = shoot.normalized() * size
                        width = size * r.uniform(0.83, 1.24)
                    self.twig(
                        tip,
                        delta,
                        width,
                        r.uniform(-1.68, 1.68),
                        warmth if k == 0 else r.choice(tiles),
                        r.uniform(-0.52, 0.52),
                    )

    def hedge(self):
        r, l = self.rng, self.lod
        shrub = self.kind == "shrub"
        tiles = [14] if self.kind == "purplehedge" else [0, 1, 2, 3, 4, 6]
        n = (29, 16, 9)[l]
        growth = self.b.define("Botany.Growth", "#738b46") if l < 2 else None
        dominant = r.choice(tiles)
        light = r.uniform(0, tau)
        length = (0.60, 0.69, 0.86)[l] * self.h
        for i in range(n):
            a = i * 2.4 + r.uniform(-0.48, 0.48)
            d = axis(a)
            if shrub:
                p = d * (r.random() ** 0.5) * 0.57
                target = self.h * (0.51 - p.length * 0.4) * (1 + 0.26 * cos(a + light))
            else:
                p = V(((i / n - 0.5) * 1.87, r.uniform(-0.26, 0.26), 0))
                target = self.h * (0.25 + 0.054 * sin(3.5 * p.x + light))
            node = p + UP * target
            size = length * r.uniform(0.76, 1.22 if shrub else 1.09)
            if l < 2 or shrub:
                self.limb([p * (0.73 if shrub else 0.98), node], [0.021, 0.007], 4)
            else:
                node -= UP * (target * 0.45)
            if l < 2 and i % (2 if l == 0 else 5) == 0 and self.kind != "purplehedge":
                self.growth(node, (d + UP * 0.51).normalized(), size * 0.82, growth)
            for j in range((7, 5, 4)[l]):
                a1 = a + j * 2.4 + r.uniform(-0.52, 0.52)
                delta = (axis(a1) + UP * r.uniform(-0.46, 2.1)).normalized() * size
                if j == 0 and not shrub:
                    delta = (axis(a1) * 0.93 - UP * 0.47) * length
                self.twig(
                    node,
                    delta,
                    size * 1.09,
                    r.uniform(-1.65, 1.65),
                    dominant if j == 1 else r.choice(tiles),
                    r.uniform(-0.44, 0.44),
                )

    def bamboo(self):
        r, l = self.rng, self.lod
        culm = self.b.define("Botany.Culm", "#918d48")
        joint = self.b.define("Botany.Joint", "#b1aa71")
        for i in range((15, 10, 7)[l]):
            d = axis(2.4 * i)
            start = d * sqrt(i) * 0.114
            end = start + UP * r.uniform(3.42, 4.53) + d * r.uniform(0.04, 0.37)
            initial = len(self.b.f)
            self.b.rod(start, end, 0.028, culm, n=(7, 5, 4)[l], r2=0.013)
            if l == 0:
                for j in range(1, 12):
                    p = start.lerp(end, j / 12)
                    self.b.rod(p, p + UP * 0.013, 0.032 - j * 0.0012, joint, n=7)
            for f in self.b.f[initial:]:
                self.uv.extend([(0, 0)] * len(f))
                self.smooth.append(True)
            for j in range((12, 7, 5)[l]):
                node = start.lerp(end, r.uniform(0.49, 0.99))
                delta = axis(i + j * 2.4) * r.uniform(0.28, 0.71) + UP * r.uniform(0.04, 0.84)
                self.twig(
                    node,
                    delta,
                    (0.44, 0.63, 0.81)[l],
                    r.uniform(-1.67, 1.67),
                    r.choice([8, 9, 10]),
                    0.33,
                )

    def finish(self):
        # Preserve asset base Z=0, including drooping leaves in the lowest LOD.
        points = self.b.v
        zmax = max(v[2] for v in points)
        sx = sy = 1.0
        if self.kind in TREES or self.kind in ("shrub", "bamboo"):
            radius = (
                TREES[self.kind][0] if self.kind in TREES else (1.0 if self.kind == "bamboo" else 0.9)
            )
            sx = sy = (
                2 * radius / max(max(v[i] for v in points) - min(v[i] for v in points) for i in [0, 1])
            )
        else:
            sx = 1.08 / max(abs(v[0]) for v in points)
            sy = 0.46 / max(abs(v[1]) for v in points)
        sz = self.h / zmax
        if self.kind == "shrub":
            habit = Random(194827 + self.seed)
            sz *= habit.uniform(0.73, 1.06)
            sx *= habit.uniform(0.84, 1.0)
            sy *= habit.uniform(0.79, 1.0)
        elif self.kind in ("hedge", "purplehedge"):
            sz *= 1 - 0.055 * (1 + sin(self.seed * 2.45))
        self.b.v = [(x * sx, y * sy, max(0.0, z * sz)) for x, y, z in points]
        o = self.b.flush()
        mesh = o.data
        layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [v for xy in self.uv for v in xy])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        return o


def grass(b, r, reed=False):
    """Individual folded narrow leaves, rooted in several offset tussocks."""
    blades = [
        b.define(f"Botany.Blade.{i}", c)
        for i, c in enumerate(("#526933", "#677940", "#8c994d", "#a4a362", "#847f4f"))
    ]
    # Stagger shoots, not just isolated leaves. Older tussocks have weathered
    # outer blades and an open, arched profile; short new shoots stay upright.
    scale = r.uniform(0.68, 1.11)
    wind = axis(r.uniform(0, tau)) * r.uniform(0.015, 0.11 if reed else 0.03)
    for i in range((10, 6, 4)[b.lod]):
        root = axis(i * 2.4 + r.uniform(-0.16, 0.16)) * sqrt(i) * r.uniform(0.071, 0.097)
        age = r.random()
        for j in range((14, 9, 5)[b.lod]):
            a = j * 2.4 + r.uniform(-0.23, 0.23)
            d = axis(a)
            side = axis(a + tau / 4) * (r.uniform(0.035, 0.076) if reed else r.uniform(0.006, 0.017))
            p = root + d * r.uniform(0, 0.044)
            h = HEIGHTS["reed" if reed else "grass"] * r.uniform(0.54, 0.81 + 0.19 * age) * scale
            arch = r.uniform(0.07, 0.22 + 0.25 * age)
            tip = p + wind + d * r.uniform(0.066, 0.34 if reed else 0.187) + UP * h * (1 - 0.43 * arch)
            mid = p.lerp(tip, 0.46) + UP * (h * arch)
            hue = r.choice(blades[:3] if reed and r.random() > 0.14 * age else blades)
            if reed and b.lod == 0:
                # Arched blade with a raised midrib and rolled edges.
                verts, faces = [], []
                for section in range(5):
                    t = section / 4
                    node = p.lerp(tip, t) + UP * (arch * h * sin(t * tau / 2))
                    lateral = side * (0.094 + 0.81 * sin(t * tau / 2))
                    rib = node + UP * 0.012
                    verts.extend((node - lateral, rib, node + lateral))
                    if section:
                        a0 = len(verts) - 6
                        faces.extend(
                            [
                                (a0, a0 + 1, a0 + 4, a0 + 3),
                                (a0 + 1, a0 + 2, a0 + 5, a0 + 4),
                            ]
                        )
                b.mesh(verts, faces, hue)
            elif b.lod == 0 or (reed and b.lod == 1):
                b.mesh(
                    [
                        p - side * 0.54,
                        p + side * 0.54,
                        mid - side * 0.84,
                        mid + side * 0.84,
                        tip,
                    ],
                    [(0, 1, 3, 2), (2, 3, 4)],
                    hue,
                )
            else:
                b.face([p - side, p + side, tip], hue)


def treepit(b):
    b.box((0, 0, 0.043), (1.36, 1.36, 0.086), "soil")
    for sign in (-1, 1):
        b.box((sign * 0.724, 0, 0.065), (0.102, 1.55, 0.13), "stone")
        b.box((0, sign * 0.724, 0.065), (1.34, 0.102, 0.13), "stone")
        if b.lod == 0:
            for j in range(-8, 9):
                gap = 0.29 if abs(j) < 4 else 0.004
                length = 0.659 - gap
                b.box(
                    (sign * (gap + length * 0.5), j * 0.077, 0.103),
                    (length, 0.035, 0.028),
                    "steel",
                )


def flowerbed(b, r, gold=False):
    """Scatter flowering clumps with radial leaf rosettes and cupped blooms."""
    palette = [
        b.define(f"Botany.Petal.{i}", c)
        for i, c in enumerate(("#f6b944", "#c94e3f", "#e4842d", "#eddd91", "#e2a628", "#f7cf58"))
    ]
    leaf = [
        b.define(f"Botany.Rosette.{i}", c)
        for i, c in enumerate(("#324b21", "#546829", "#648039", "#8b923a"))
    ]
    heart = b.define("Botany.Disc", "#b77a25")
    florets = (0, 0, 3, 4, 5, 5) if gold else (0, 1, 1, 2, 2, 3)
    # Keep the nursery root ball under foliage. This avoids paving-like seams
    # across adjoining beds, especially where trays fan around the school seal.
    phase = r.uniform(0, tau)
    if b.lod != 2:
        # Tapered mounds meet the ground rather than interpenetrating as
        # trays. The loose mulch is very slightly proud of the turf.
        rim = []
        for i in range(18):
            angle = i * tau / 18
            c, s = cos(angle), sin(angle)
            rim.append(
                (
                    c / (abs(c) + 0.0001) ** 0.56 * (0.962 + 0.041 * sin(6 * angle + phase)),
                    s / (abs(s) + 0.0001) ** 0.56 * (0.396 + 0.032 * cos(4 * angle + phase)),
                    0.0004,
                )
            )
        b.mesh(
            [(0, 0, 0.025 + 0.009 * sin(phase))] + rim,
            [(0, 1 + i, 1 + (i + 1) % 18) for i in range(18)],
            "soil",
        )
    count = (48, 41, 21)[b.lod]
    for i in range(count):
        # A staggered near-uniform scatter, independent of tray orientation.
        x = 1.91 * ((0.754877666 * i + 0.135 * phase) % 1 - 0.5) + r.uniform(-0.035, 0.035)
        y = 0.778 * ((0.569840296 * i + 0.065 * phase) % 1 - 0.5) + r.uniform(-0.038, 0.038)
        p = V((x, y, 0))
        size = r.uniform(0.74, 1.18) * (1 + 0.13 * sin(x * 4.56 + phase))
        h = (0.24 if gold else 0.31) * size
        a = phase + i * 2.4 + r.uniform(-0.56, 0.56)
        for j in range((11, 7, 4)[b.lod]):
            d = axis(a + j * 2.4)
            root = p + d * 0.019
            tip = root + d * r.uniform(0.087, 0.186) + UP * h * r.uniform(0.26, 0.81)
            side = d.cross(UP) * r.uniform(0.024, 0.053)
            mid = root.lerp(tip, 0.57) + UP * r.uniform(0.038, 0.084)
            hue = r.choice(leaf[:3] if j % 3 else leaf[1:])
            if b.lod == 0:
                top = root.lerp(mid, 0.41) + UP * 0.021
                end = mid.lerp(tip, 0.51) + UP * 0.013
                b.mesh(
                    [
                        root,
                        top + side * 0.49,
                        top - side * 0.52,
                        mid + side,
                        mid - side,
                        end + side * 0.76,
                        end - side * 0.69,
                        tip,
                        mid + UP * 0.017,
                    ],
                    [(0, 1, 2), (1, 3, 8, 2), (2, 8, 4), (3, 5, 6, 8), (4, 8, 6), (5, 7, 6)],
                    hue,
                )
            elif b.lod == 1:
                end = mid.lerp(tip, 0.57) + UP * 0.021
                b.mesh(
                    [root, mid + side, mid - side, end + side * 0.73, end - side * 0.71, tip],
                    [(0, 1, 2), (1, 3, 4, 2), (3, 5, 4)],
                    hue,
                )
            else:
                b.face([root, mid + side, tip, mid - side], hue)
        mature = r.random()
        for j in range(r.choice(((2, 3, 3, 4), (2, 2, 3, 3), (1, 2, 2))[b.lod])):
            d = axis(a + j * 2.4 + r.uniform(-0.34, 0.34))
            reach = d * r.uniform(0.044, 0.125)
            q = p + reach + UP * h * r.uniform(0.79, 1.16)
            if b.lod == 0:
                b.rod(p, q, 0.004, leaf[1], n=3, r2=0.003)
            else:
                width = d.cross(UP) * 0.015
                b.face([p, p + width, q], leaf[1])
            radius = r.uniform(0.031, 0.053) * (0.82 + 0.39 * mature)
            hue = palette[r.choice(florets)]
            if b.lod == 2:
                side = d.cross(UP) * radius
                b.face(
                    [q - d * radius, q + side + UP * 0.019, q + d * radius, q - side + UP * 0.013], hue
                )
                continue
            # The ray florets radiate from an ochre disk, with slight offsets
            # in elevation to catch highlights from a low grazing sun.
            petals = r.choice((6, 7, 8)) if b.lod == 0 else r.choice((5, 6))
            lean = r.uniform(-0.34, 0.46)
            rim = [q + axis(a + k * tau / petals) * radius * 0.37 + UP * 0.007 for k in range(petals)]
            b.face(rim, heart)
            for k in range(petals):
                v = axis(a + (k + 0.5) * tau / petals)
                curl = (r.uniform(0.23, 0.61) + lean * d.dot(v)) * radius
                tip = q + v * radius * r.uniform(0.92, 1.17) + UP * curl
                if b.lod == 0:
                    side = v.cross(UP) * radius * 0.29
                    b.face(
                        [
                            rim[k],
                            tip + side,
                            tip + v * 0.008 + UP * 0.007,
                            tip - side,
                            rim[(k + 1) % petals],
                        ],
                        hue,
                    )
                else:
                    side = v.cross(UP) * radius * 0.347
                    b.face([rim[k], tip + side, tip - side, rim[(k + 1) % petals]], hue)


def _rush_material(b):
    """Diffuse transmission through a thin blade preserves shade below the canopy."""
    from yibin_blades import venation

    name = "Botany.Rush.Lamina"
    m = b.define(name, "#507032", 0.58)
    nt = m.node_tree
    if not nt.nodes.get(name):
        dye = nt.nodes.new("ShaderNodeAttribute")
        dye.name = dye.attribute_name = name
        dye.location = (-530, 190)
        p = nt.nodes.get("Principled BSDF")
        p.inputs["Specular IOR Level"].default_value = 0.24
        through = nt.nodes.new("ShaderNodeBsdfTranslucent")
        through.location = (0, -340)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (350, 160)
        mix.inputs[0].default_value = 0.26
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        out.location = (620, 160)
        colour = venation(nt, p, dye)
        nt.links.new(colour, p.inputs["Base Color"])
        nt.links.new(colour, through.inputs["Color"])
        nt.links.new(p.outputs[0], mix.inputs[1])
        nt.links.new(through.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def _pickerel_spike(b, r, root, height, stem, violet):
    """A tapering raceme with open lower florets and paler buds at its tip."""
    direction = axis(r.uniform(0, tau))
    top = root + UP * height + direction * r.uniform(0.025, 0.22)
    b.rod(root, top, 0.009, stem, n=4, r2=0.006)
    stalk = (UP + direction * r.uniform(-0.19, 0.27)) * r.uniform(0.105, 0.214)
    b.rod(top, top + stalk, 0.012, violet[0], n=5, r2=0.004)
    count = r.randint(14, 24) * (2 if b.lod == 0 else 1)
    phase = r.random() * tau
    opening = r.uniform(0.54, 1.1)
    for i in range(count):
        t = (i + 0.4) / count
        node = top + stalk * t
        ray = axis(phase + 2.4 * i)
        size = (0.9 - 0.53 * t**2) * r.uniform(0.026, 0.044)
        side = ray.cross(UP) * size * 0.46
        lip = node + (ray * opening + UP * (0.28 + t**2)) * size
        hood = lip + UP * size * 0.68 - ray * size * 0.13
        b.mesh(
            [node, lip - side, hood, lip + side],
            [(0, 1, 2), (0, 2, 3)],
            violet[2 if t > 0.78 else r.randrange(2)],
        )


def _rushes(b, r, lance=False):
    """Rooted pickerelweed rosettes in the Y20 pond. Dimensions in metres."""
    from campuskit import linear

    # The linked film and still assets both use LOD 1. Keep a plain palette
    # on the Web mesh so the glTF export needs no additional maps.
    colors = ("#385730", "#476632", "#537938", "#718743", "#94824c")
    if lance:
        colors = ("#374f35", "#406048", "#4d734c", "#75894f", "#978352")
    detailed = b.lod < 2 and b.uv
    if detailed:
        leaf = _rush_material(b)
        swatches = [linear(c)[:3] for c in colors]
    else:
        swatches = [b.define(f"Botany.Rush.{i}", c, 0.65) for i, c in enumerate(colors)]
    if detailed:
        from yibin_blades import rosette_leaf, inflorescence, tag_shoots
        micro = Random(str(r.getstate()[1][1]) + ' lamina')
        shoot_ends = []
    # The light web asset has no separate stalk.
    sections = (
        (0.0, 0.19, 0.34, 0.46, 0.58, 0.7, 0.81, 0.91, 1.0),
        (0.0, 0.32, 0.49, 0.66, 0.84, 1.0),
        (0.0, 0.56, 1.0),
    )[b.lod]
    stride = 2 if b.lod == 2 else 3
    tip = stride * (len(sections) - 1)
    faces = [
        (a, a + 1, a + 1 + stride, a + stride)
        for k in range(len(sections) - 2)
        for a in range(k * stride, (k + 1) * stride - 1)
    ]
    faces.extend((a, a + 1, tip) for a in range(tip - stride, tip - 1))
    pigments = []
    count = (10, 8, 5)[b.lod]
    spikes = set() if lance else set(r.sample(range(count), r.randint(1, 4)))
    flowering = []
    drift = axis(r.uniform(0, tau)) * r.uniform(0.018, 0.112)
    for i in range(count):
        root = axis(2.4 * i + r.uniform(-0.18, 0.18)) * (0.175 * sqrt(i))
        height = r.uniform(0.74, 1.23)
        if lance:
            root *= .485
            height = r.uniform(1.04,1.46)
        if i in spikes and b.lod < 2:
            flowering.append((root, height * r.uniform(0.93, 1.18)))
        elif lance and detailed and micro.random() < .32:
            flowering.append((root, height * micro.uniform(.97, 1.23)))
        phase = r.uniform(0, tau)
        for j in range((9, 7, 5)[b.lod]):
            d = axis(phase + 2.4 * j + r.uniform(-0.28, 0.28))
            side = UP.cross(d)
            age = r.random()
            start = root + d * (0.018 + age * 0.069)
            h = height * r.uniform(0.79, 1.06) * (1 - 0.22 * age)
            reach = r.uniform(0.11, 0.23) + age * 0.37
            bend = age**2 * r.uniform(0.2, 0.43)
            width = r.uniform(0.032, 0.071) * (0.79 + age * 0.41)
            if lance:
                reach *= .71
                width *= 1.48
                bend *= .75
            roll = r.uniform(-1.27, 1.27)
            tint = r.choice(swatches[1:] if age > 0.86 else swatches[:4])
            if detailed:
                rosette_leaf(b,start,d,side,drift,h,reach,bend,width,roll,tint,
                             pigments,leaf,age,lance,micro)
                shoot_ends.append(len(b.v))
                continue
            # Narrow petiole, broad shoulders and a pointed, curling tip.
            # The local cross section rolls about the tangent as it arches.
            verts = []
            for t in sections:
                center = start + drift * t + d * reach * (0.27 * t + 0.73 * t * t)
                center += UP * h * (t - bend * t**4)
                tangent = drift + d * reach * (0.27 + 1.46 * t) + UP * h * (1 - 4 * bend * t**3)
                normal = tangent.cross(side).normalized()
                angle = roll * t**1.4
                transverse = side * cos(angle) + normal * sin(angle)
                ridge = normal * cos(angle) - side * sin(angle)
                w = width * (0.13 + 0.88 * sin(max(0.0, t - 0.29) * tau / 1.42) ** 1.52)
                if t == 1.0:
                    verts.append(center)
                elif b.lod == 2:
                    verts.extend((center - transverse * w, center + transverse * w))
                else:
                    verts.extend(
                        (
                            center - transverse * w,
                            center + ridge * w * 0.19,
                            center + transverse * w,
                        )
                    )
            b.mesh(verts, faces, tint)

    if flowering:
        stem = b.define("Botany.Rush.Stem", "#62803e", 0.71)
        violet = [
            b.define(f"Botany.Spike.{i}", c, 0.68)
            for i, c in enumerate(("#514d89", "#756ab7", "#a59ac7"))
        ]
        for root, height in flowering:
            if detailed:
                inflorescence(b, micro, root, height, stem, violet, lance)
                shoot_ends.append(len(b.v))
            else:
                _pickerel_spike(b, r, root, height, stem, violet)
    obj = b.flush()
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if detailed:
        tag_shoots(mesh, shoot_ends)
        pigments.extend([1.0] * (len(mesh.vertices) * 4 - len(pigments)))
        attr = mesh.color_attributes.new(name=leaf.name, type="BYTE_COLOR", domain="POINT")
        attr.data.foreach_set("color", pigments)
    mesh.update()
    return obj


def _sward(b, r):
    """An uneven patch of lawn with broad cloverlets and blade clusters."""
    blades = [
        b.define("Botany.Sward." + str(i), c, 0.83)
        for i, c in enumerate(["#475b30", "#61743c", "#737d40", "#888851", "#9f935e"])
    ]
    for j in range((113, 68, 16)[b.lod]):
        d = axis(j * 2.4)
        origin = d * sqrt(r.uniform(0.01, 1.0))
        origin.y *= 0.62
        size = r.uniform(0.04, 0.17) * (1 - 0.38 * origin.length)
        for k in range((6, 4, 3)[b.lod]):
            v = axis(k * 2.4 + j)
            w = v.cross(UP) * r.uniform(0.008, 0.021)
            p = origin + v * 0.019
            tip = p + v * r.uniform(0.014, 0.086) + UP * size * r.uniform(0.48, 1.27)
            b.face([p - w, p + w, tip], r.choice(blades if j % 3 == 0 else blades[:3]))


def build(b, kind, seed=0):
    """Build a single linked prototype in an empty Kit and return the object."""
    if kind not in HEIGHTS:
        raise ValueError("Unknown plant " + str(kind))
    if b.f:
        raise ValueError("Botany needs its own empty Kit for local UVs")
    if kind in TREES or kind in ("hedge", "purplehedge", "shrub", "bamboo"):
        plant = Plant(b, kind, seed)
        if kind in TREES:
            plant.tree()
        elif kind == "bamboo":
            plant.bamboo()
        else:
            plant.hedge()
        return plant.finish()
    if kind == "sward":
        _sward(b, Random(seed))
    elif kind in ("rushes","lanceleaf"):
        return _rushes(b, Random(seed), kind=="lanceleaf")
    elif kind == "treepit":
        treepit(b)
    elif kind in ("grass", "reed"):
        grass(b, Random(seed), kind == "reed")
    else:
        flowerbed(b, Random(seed), kind == "goldbed")
    return b.flush()
