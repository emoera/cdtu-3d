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
}
KINDS = list(HEIGHTS)
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "botany"
UP = V((0, 0, 1))
# Radius, first fork and central stem end (fractions of height), stem radius, atlas.
TREES = {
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
        ny = 2 if self.lod == 0 else 1
        for j in range(ny + 1):
            y = j / ny
            for i in range(nx + 1):
                x = i / nx - 0.5
                bend = (2.3 * x * x - 0.18) * fold + 0.18 * y * y - 0.12 * y
                offset = (1 + 0.34 * x * y) * x * width
                verts.append(start + delta * y + side * offset + normal * (width * bend))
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
        for start, step, z in ((sides - 1, -1, 0.01 if main else 0.42), (len(verts) - sides, 1, 0.92)):
            faces.append(tuple(start + i * step for i in range(sides)))
            uv.extend([(0.5, z)] * sides)
        self.mesh(verts, faces, uv, self.wood)

    def growth(self, start, direction, scale, hue):
        """Alternating folded leaf blades along one exposed terminal shoot."""
        side = direction.cross(UP).normalized()
        end = start + direction * scale
        self.limb([start, end], [0.004, 0.002], 3)
        for j in range(7):
            base = start.lerp(end, (j + 1) / 8)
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
        young = self.kind == "sapling"
        slim = self.kind == "ginkgo" or young
        crown = self.kind == "topiary"
        l = self.lod
        h, u = self.h, self.rng.uniform
        n = 11 if young else 18 if slim else 14
        new_growth = self.b.define("Botany.Growth", "#677d3f") if not l else None
        # Identical major forks and inclination in each detail level.
        a0 = u(0, tau)
        lean = axis(a0) * h * u(0.012, 0.055)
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
        if young:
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
            a = a0 + i * 2.39996 + r.uniform(-0.19, 0.19)
            d, side = axis(a), axis(a + tau / 4)
            level = t * 4.99
            j = int(level) + 2
            p = main[j].lerp(main[j + 1], level % 1)
            shape = 1.0 - t * 0.78 if slim else sqrt(max(0.03, 1 - (t * 0.98) ** 2))
            span = shape * radius * r.uniform(0.48, 0.68)
            climb = (0.085 + sin(t * 3) * 0.044) * h * r.uniform(0.64, 1.26)
            end = p + d * span + UP * climb + side * r.uniform(-0.2, 0.2) * span
            elbow = p.lerp(end, 0.48) + side * r.uniform(-0.12, 0.12) * span
            elbow += UP * (0.12 if willow else -0.11) * climb
            thickness = trunk * (0.415 - 0.239 * t)
            self.limb([p, elbow, end], [thickness, thickness * 0.68, thickness * 0.24], (7, 5, 3)[l])
            # Branching is more open on the ornamental flowering specimens.
            groups = (4, 3, 2)[l] if young else (5, 3, 2)[l]
            number = (4, 3, 2)[l] if young else (6, 4, 3)[l]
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
                    self.limb([start, knuckle, tip], [thickness * 0.53, thickness * 0.29, 0.006], 4)
                elif l == 1:
                    self.limb([start, tip], [thickness * 0.41, 0.008], 3)
                else:
                    tip = start
                if l == 0 and g in (0, 1) and self.kind not in ("plum", "willow"):
                    self.growth(tip, (sprout + UP * 0.4).normalized(), 0.196, new_growth)
                for k in range(number):
                    az = a1 + k * 2.4 + r.uniform(-0.22, 0.22)
                    v = axis(az)
                    size = radius * (0.35, 0.54, 0.88)[l] * r.uniform(0.67, 1.24)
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
                        r.choice(tiles),
                        r.uniform(-0.43, 0.43),
                    )

    def hedge(self):
        r, l = self.rng, self.lod
        shrub = self.kind == "shrub"
        tiles = [14] if self.kind == "purplehedge" else [0, 1, 2, 3, 4, 6]
        n = (27, 14, 9)[l]
        length = (0.60, 0.69, 0.86)[l] * self.h
        for i in range(n):
            a = i * 2.4
            d = axis(a)
            if shrub:
                p = d * (r.random() ** 0.5) * 0.57
                target = self.h * (0.50 - p.length * 0.4)
            else:
                p = V(((i / n - 0.5) * 1.87, r.uniform(-0.26, 0.26), 0))
                target = self.h * 0.245
            node = p + UP * target
            if l < 2 or shrub:
                self.limb([p * (0.73 if shrub else 0.98), node], [0.021, 0.007], 4)
            else:
                node -= UP * (target * 0.45)
            for j in range((7, 5, 4)[l]):
                a1 = a + j * 2.4
                delta = (axis(a1) + UP * r.uniform(-0.46, 2.1)).normalized() * length
                if j == 0 and not shrub:
                    delta = (axis(a1) * 0.93 - UP * 0.47) * length
                self.twig(
                    node, delta, length, r.uniform(-1.65, 1.65), r.choice(tiles), r.uniform(-0.35, 0.35)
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
        self.b.v = [(x * sx, y * sy, max(0.0, z * self.h / zmax)) for x, y, z in points]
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
        b.define("Botany.Blade.%d" % i, c)
        for i, c in enumerate(("#526933", "#677940", "#8c994d", "#a4a362", "#847f4f"))
    ]
    for i in range((10, 6, 4)[b.lod]):
        root = axis(i * 2.4) * sqrt(i) * 0.083
        for j in range((14, 9, 5)[b.lod]):
            a = j * 2.4 + r.uniform(-0.23, 0.23)
            d = axis(a)
            side = axis(a + tau / 4) * (r.uniform(0.035, 0.076) if reed else r.uniform(0.006, 0.017))
            p = root + d * r.uniform(0, 0.044)
            h = HEIGHTS["reed" if reed else "grass"] * r.uniform(0.4, 1.0)
            mid = p + d * (0.106 if reed else 0.043) + UP * h * 0.67
            tip = p + d * r.uniform(0.073, 0.31 if reed else 0.187) + UP * h
            hue = r.choice(blades[:3] if reed else blades)
            if reed and b.lod == 0:
                # Arched blade with a raised midrib and rolled edges.
                verts, faces = [], []
                for section in range(5):
                    t = section / 4
                    node = p.lerp(tip, t) + UP * (0.15 * h * sin(t * tau / 2))
                    lateral = side * (0.094 + 0.81 * sin(t * tau / 2))
                    rib = node + UP * 0.012
                    verts.extend((node - lateral, rib, node + lateral))
                    if section:
                        a0 = len(verts) - 6
                        faces.extend([(a0, a0 + 1, a0 + 4, a0 + 3), (a0 + 1, a0 + 2, a0 + 5, a0 + 4)])
                b.mesh(verts, faces, hue)
            elif b.lod == 0:
                b.mesh(
                    [p - side, p + side, mid - side * 0.76, mid + side * 0.76, tip],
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
                b.box((sign * (gap + length * 0.5), j * 0.077, 0.103), (length, 0.035, 0.028), "steel")


def flowerbed(b, r, gold=False):
    """Low border flowers, with a dedicated yellow variant for the emblem."""
    petal = [
        b.define("Botany.Petal.%d" % i, c)
        for i, c in enumerate(("#f6b944", "#c94e3f", "#e4842d", "#eddd91"))
    ]
    leaf = b.define("Botany.Flower", "#486031")
    n = (10, 8, 6)[b.lod]
    b.box((0, 0, 0.029), (2.0, 0.90, 0.058), "soil")
    for i in range(n):
        for j in range(4):
            x = (i + 0.5) * 2 / n - 1 + r.uniform(-0.015, 0.015)
            y = j * 0.216 - 0.324 + r.uniform(-0.015, 0.015)

            for k in range((9, 5, 3)[b.lod]):
                d = axis(2.4 * k + i)
                p = V((x, y, 0.044)) + d * 0.025
                q = p + d * r.uniform(0.03, 0.12) + UP * r.uniform(0.142, 0.23 if gold else 0.32)
                side = d.cross(UP) * 0.041
                mid = p.lerp(q, 0.6)
                b.face([p, mid + side, q, mid - side], leaf)
                if k % 2 == 0:
                    mat = petal[r.choice((0, 0, 3))] if gold else petal[(i + j) % 4]
                    if b.lod == 0:
                        for m in range(6):
                            off = axis(m * tau / 6)
                            w = off.cross(UP) * 0.012
                            tip = q + off * 0.03 + UP * r.uniform(0.013, 0.03)
                            b.face([q, tip - w, tip + UP * 0.006, tip + w], mat)
                    else:
                        b.face(
                            [
                                q - d * 0.042,
                                q + side + UP * 0.027,
                                q + d * 0.042,
                                q - side + UP * 0.021,
                            ],
                            mat,
                        )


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
    if kind == "treepit":
        treepit(b)
    elif kind in ("grass", "reed"):
        grass(b, Random(seed), kind == "reed")
    else:
        flowerbed(b, Random(seed), kind == "goldbed")
    return b.flush()
