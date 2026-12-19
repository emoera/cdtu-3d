"""Individual leaves and woody branching for the Yibin campus.

Call apply(scene) on the assembled Blender scene. The meshes are linked by
growth habit, not view direction. The tree positions and stakes belong to the
existing site survey. Species and growth habit are visual interpretations.
"""

from math import cos, radians, sin, sqrt, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from campuskit import linear

UP = Vector((0, 0, 1))
COLOUR = "CDTU blade colour"
TYPES = {"银杏": 3, "修剪阔叶": 2, "幼树": 1, "灌木": 2}


def _material(leaf):
    name = "YB · 叶片透光" if leaf else "YB · 树皮与细枝"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = linear("#567532" if leaf else "#504337")
    graph = m.node_tree
    new, connect = graph.nodes.new, graph.links.new
    p = next(n for n in graph.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in graph.nodes if n.type == "OUTPUT_MATERIAL")
    p.inputs["Roughness"].default_value = 0.68 if leaf else 0.86
    p.inputs["Specular IOR Level"].default_value = 0.175 if leaf else 0.245
    if leaf:
        pigment = new("ShaderNodeAttribute")
        pigment.attribute_name = COLOUR
        pigment.location = (-680, 260)
        pigment.label = "叶龄与叶脉"
        # A small part of incoming diffuse light passes through the lamina.
        # Without an emission term the underside still darkens in real shade.
        diffuse = new("ShaderNodeBsdfTranslucent")
        diffuse.location = (20, -330)
        mix = new("ShaderNodeMixShader")
        mix.location = (432, 125)
        out.location = (724, 125)
        mix.inputs[0].default_value = 0.29
        connect(pigment.outputs["Color"], p.inputs["Base Color"])
        connect(pigment.outputs["Color"], diffuse.inputs["Color"])
        connect(p.outputs[0], mix.inputs[1])
        connect(diffuse.outputs[0], mix.inputs[2])
        connect(mix.outputs[0], out.inputs[0])
    else:
        pos = new("ShaderNodeTexCoord")
        pos.location = (-1300, 275)
        vein = new("ShaderNodeVectorMath")
        vein.location = (-1070, 275)
        vein.operation = "MULTIPLY"
        vein.inputs[1].default_value = (29, 29, 3.35)
        connect(pos.outputs["Object"], vein.inputs[0])
        grain = new("ShaderNodeTexNoise")
        grain.location = (-870, 280)
        grain.inputs["Scale"].default_value = 1.65
        grain.inputs["Detail"].default_value = 4.26
        connect(vein.outputs[0], grain.inputs["Vector"])
        tint = new("ShaderNodeValToRGB")
        tint.location = (-601, 301)
        for elem, (start, col) in zip(
            tint.color_ramp.elements, [(0.26, "#322a21"), (0.73, "#817766")]
        ):
            elem.position = start
            elem.color = linear(col)
        connect(grain.outputs["Fac"], tint.inputs[0])
        # Moisture clings to the bark furrows just above the soil line.
        # Use the existing relief and local height so that the dry upper
        # trunk is unchanged and no extra texture is evaluated per twig.
        from lookdev import Graph

        g = Graph(graph)
        z = g.vec("DOT_PRODUCT", pos.outputs["Object"], (0., 0., 1.), -1060, -285)
        wet = g.op("MULTIPLY", grain.outputs["Fac"], .26, -662, -124)
        line = g.op("SUBTRACT", z, wet, -460, -246)
        damp = g.remap(line, -.099, .022, .79, 0., -220, -270, "根颈湿痕")
        stain = g.mix(tint.outputs[0], (.32, .415, .22, 1.), damp, -237, 417, "MULTIPLY")
        connect(stain, p.inputs["Base Color"])
        bump = new("ShaderNodeBump")
        bump.location = (-310, -210)
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.011
        connect(grain.outputs["Fac"], bump.inputs["Height"])
        connect(bump.outputs[0], p.inputs["Normal"])
    return m


def _dir(angle):
    return Vector((cos(angle), sin(angle), 0))


class _Tree:
    def __init__(self, habit, seed, *, root_seed=None):
        self.habit = habit
        self.seed = seed
        self.root_seed = root_seed
        self.r = Random(seed)
        self.wood, self.tris, self.twigs = [], [], []
        self.fan = habit == "银杏"
        self.clipped = habit == "修剪阔叶"

    def limb(self, path, radii, n):
        """Transport a tapering ring along a curved, forked woody axis."""
        ring = None
        for j, p in enumerate(path):
            tangent = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)]).normalized()
            if ring is None:
                ring = tangent.orthogonal().normalized()
            else:
                ring = (ring - tangent * ring.dot(tangent)).normalized()
            cross = tangent.cross(ring)
            offset = len(self.wood)
            for i in range(n):
                phase = tau * i / n
                a = p + (ring * cos(phase) + cross * sin(phase)) * radii[j] * (
                    1 + 0.06 * sin(i * 3.7 + j * 0.39)
                )
                self.wood.append(tuple(a))
                if j:
                    lo = offset + i
                    hi = offset + (i + 1) % n
                    self.tris.extend([(lo - n, hi - n, hi), (hi, lo, lo - n)])
        for k in range(1, n - 1):
            self.tris.append((offset, offset + k, offset + k + 1))

    def shrub(self):
        """Keep the existing upper shoots attached to a coppiced base."""
        from yibin_collars import coppice

        u = self.r.uniform
        az = u(0, tau)
        stems = []
        for i in range(13):
            a = az + i * 2.4 + u(-0.14, 0.14)
            d = _dir(a)
            outward = sqrt((i + 0.5) / 13)
            start = d * (0.09 + 0.18 * outward)
            mid = start + d * 0.083 + UP * (0.41 - 0.23 * outward)
            tip = mid + d * (0.18 * outward) + UP * (0.49 - 0.22 * outward)
            stems.append((mid, tip))
            for j in range(5):
                v = _dir(a + j * 2.4)
                base = mid.lerp(tip, (j + 0.72) / 5)
                joint = base + v * u(0.112, 0.24) + UP * u(0.093, 0.29)
                self.limb([base, joint], [0.006, 0.0031], 4)
                for k in range(4):
                    root = base.lerp(joint, (k + 0.76) / 4)
                    end = root + _dir(a + k * 2.4 - j) * u(0.081, 0.18) + UP * u(0.06, 0.218)
                    self.limb([root, end], [0.0031, 0.0018], 3)
                    self.twigs.append((*root, *end, u(0.79, 1.19)))
        coppice(self, stems)
        self.wood = np.asarray(self.wood, dtype="f")

    def grow(self):
        if self.habit == "灌木":
            return self.shrub()
        u = self.r.uniform
        if self.fan:
            height, start, diameter, n, sides, shoots = (10.55, 2.67, 0.28, 27, 7, 4)
        elif self.clipped:
            height, start, diameter, n, sides, shoots = (3.65, 1.49, 0.165, 21, 6, 4)
        else:
            height, start, diameter, n, sides, shoots = (6.0, 1.81, 0.143, 16, 5, 4)
        # Keep stems inside the existing brace collars. Beyond the first fork
        # the main leader drifts toward the light and may straighten again.
        drift = _dir(u(0, tau)) * height * u(0.015, 0.042)
        leader = [Vector((0, 0, 0)), UP * 0.14, UP * start * 0.72]
        radius = diameter * 0.5
        sizes = [1.53 * radius, 1.17 * radius, 0.96 * radius]
        phase = u(0, tau)
        for i in range(n):
            t = i / (n - 1)
            stem = drift * (t + 0.041) + _dir(phase + 2.4 * i) * radius * (0.13 + 0.23 * t)
            leader.append(stem + UP * (start + (height - start) * 0.88 * t))
            sizes.append(radius * (0.875 - 0.811 * t))
        from yibin_collars import bole, grove_bole

        if self.root_seed is not None:
            bole(self, leader, sizes, radius)
        else:
            grove_bole(self, leader, sizes, radius, 12)
        if not self.clipped and not self.fan:
            # Stakes in the old sapling were part of its mesh. Vary height,
            # azimuth and splay deterministically without shifting branch RNG.
            srng = Random(self.seed + 7713)
            tie_z = srng.uniform(1.32, 1.62)
            self.limb([UP * (tie_z - 0.04), UP * (tie_z + 0.045)],
                      [srng.uniform(0.092, 0.104), srng.uniform(0.089, 0.100)], 10)
            phase0 = srng.uniform(0.0, tau)
            for i in range(3):
                v = _dir(phase0 + i * tau / 3 + srng.uniform(-0.24, 0.24))
                splay = srng.uniform(0.74, 1.04)
                over = srng.uniform(0.10, 0.24)
                r0 = srng.uniform(0.030, 0.040)
                self.limb([v * splay, UP * (tie_z + over) + v * srng.uniform(0.058, 0.082)],
                          [r0, r0 * 0.76], 6)
        for i in range(n):
            t = i / (n - 1)
            az = phase + i * 2.39996 + u(-0.39, 0.39)
            base = leader[3 + i]
            d, side = _dir(az), _dir(az + tau * 0.25)
            if self.clipped:
                radius1 = 0.99 * sqrt(max(0.18, 1 - (1.55 * t - 0.56) ** 2))
                climb = u(0.14, 0.61)
            elif self.fan:
                radius1 = (1.66 + 0.31 * sin(t * 3.95)) * (1.0 - 0.68 * t**2.5)
                climb = u(0.69, 1.64) + 0.68 * sin(2.9 * t)
            else:
                radius1 = 0.89 * (1.0 - 0.6 * t * t)
                climb = u(0.35, 0.96) + 0.44 * sin(3 * t)
            span = radius1 * u(0.71, 1.19)
            path = [base]
            for j in range(1, 5):
                q = j * 0.25
                path.append(
                    base
                    + d * span * q
                    + side * span * u(-0.13, 0.13)
                    + UP * climb * (q + 0.19 * sin(3.72 * q) + u(-0.046, 0.046))
                )
            thick = sizes[3 + i] * u(0.28, 0.43)
            self.limb(path, [thick * f for f in (1.0, 0.8, 0.58, 0.31, 0.1)], 6)
            for k in range(sides):
                # The lower two laterals leave before the bend. Higher
                # laterals spiral around the extension of the leading shoot.
                f = 1.0 + 3.0 * (k + u(0.07, 0.93)) / sides
                j = int(f)
                node = path[j].lerp(path[j + 1], f - j)
                a = az + u(0.44, 1.57) * (1 if k % 2 else -1)
                scale = (1.0 if self.fan else 0.52) * u(0.69, 1.32)
                v = _dir(a)
                joint = node + v * (0.29 * scale) + UP * scale * u(0.07, 0.33)
                end = joint + v * (0.27 * scale) + d * (scale * 0.113) + UP * scale * u(0.03, 0.39)
                self.limb(
                    [node, joint, end],
                    [0.011 * scale, 0.007 * scale, 0.0028 * scale],
                    4,
                )
                vigor = u(0.77, 1.21)
                for m in range(shoots):
                    tip = joint.lerp(end, (m + 0.82) / shoots) if m else node.lerp(joint, 0.67)
                    direction = _dir(a + m * 2.4 + u(-0.49, 0.49))
                    length = scale * u(0.27, 0.49)
                    up = u(-0.39, 1.33)
                    target = tip + (direction + d * 0.24 + UP * up) * length
                    self.limb([tip, target], [0.0042 * scale, 0.00165 * scale], 3)
                    self.twigs.append((*tip, *target, vigor))

        # Pruning compresses only the outside of a garden tree. Its lower
        # trunk stays straight and branches approach the cut from within.
        self.wood = np.array(self.wood, dtype="f")
        if self.clipped:
            twig = np.asarray(self.twigs, dtype="f")

            def prune(v):
                off = v - [0.0, 0.0, 2.618]
                dist = np.sqrt(((off / [1.46, 1.41, 1.04]) ** 2).sum(axis=-1, keepdims=True))
                limit = np.where(
                    (v[:, 2:3] > 1.37) & (dist > 1),
                    0.13 + 0.87 / np.maximum(dist, 0.01),
                    1.0,
                )
                return off * limit + [0.0, 0.0, 2.618]

            self.wood = prune(self.wood).astype("f")
            twig[:, :3] = prune(twig[:, :3])
            twig[:, 3:6] = prune(twig[:, 3:6])
            self.twigs = twig

    def leaves(self):
        """Leaf geometry in local branch coordinates, in metres."""
        rng = np.random.default_rng(31419 + self.seed)
        a = np.asarray(self.twigs, dtype="f")
        count = 23 if self.fan else 24
        shoots = np.repeat(a, count, axis=0)
        n = len(shoots)

        def u(lo, hi):
            return rng.uniform(lo, hi, (n, 1)).astype("f")

        # Along the shoot short spurs bear a diverging rosette of 3–5
        # leaves. Phase follows golden-angle phyllotaxis, with some scatter.
        step = np.tile(np.arange(count, dtype="f"), len(a))[:, None]
        angle = (
            np.repeat(rng.uniform(0, tau, (len(a), 1)), count, axis=0)
            + step * 2.39996
            + u(-0.47, 0.47)
        )
        pos = shoots[:, :3] + (shoots[:, 3:6] - shoots[:, :3]) * (
            0.10 + 0.9 * (np.floor(step / 4) * 4 + u(0.04, 0.72)) / count
        )
        pitch = u(-0.86, 0.91)
        fwd = np.hstack(
            (
                np.cos(angle) * np.cos(pitch),
                np.sin(angle) * np.cos(pitch),
                np.sin(pitch),
            )
        )
        side = np.hstack((-np.sin(angle), np.cos(angle), np.zeros_like(angle)))
        roll = u(-0.73, 0.73)
        side = side * np.cos(roll) + np.cross(fwd, side) * np.sin(roll)
        normal = np.cross(fwd, side)
        size = u(0.059, 0.097) if self.fan else u(0.074, 0.127)
        if self.clipped:
            size *= 0.92
        if self.habit == "灌木":
            size *= 0.59
        petiole = pos + fwd * size * u(0.33, 0.63) + normal * size * u(0.01, 0.14)
        width = size * u(0.012, 0.023)
        verts = [pos - side * width, pos + side * width, petiole]
        tris = [(0, 2, 1)]
        if self.fan:
            span = u(0.73, 1.14)
            curve = u(0.054, 0.206)
            for t, f in (
                (-1, 0.77),
                (-0.62, 0.986),
                (-0.17, 1.0),
                (0.0, 0.819),
                (0.17, 1.0),
                (0.64, 0.976),
                (1.0, 0.76),
            ):
                theta = span * t
                scale = size * f * u(0.955, 1.044)
                verts.append(
                    petiole
                    + scale
                    * (
                        fwd * np.cos(theta)
                        + side * np.sin(theta)
                        + normal * (curve * t * t - 0.095)
                    )
                )
            tris.extend((2, i, i + 1) for i in range(3, 9))
        else:
            w = side * size * u(0.167, 0.28)
            ridge = petiole + fwd * size * 0.5 + normal * size * 0.018
            verts.extend(
                [
                    ridge - w,
                    ridge + w,
                    ridge + normal * 0.121 * size,
                    petiole + fwd * size - normal * 0.126 * size,
                ]
            )
            tris.extend([(2, 3, 5), (2, 5, 4), (3, 6, 5), (5, 6, 4)])
        faces = np.array(tris, dtype="i")[None, :, :] + np.arange(n, dtype="i")[
            :, None, None
        ] * len(verts)
        # Aged leaves and shaded spurs are cooler than the outer whorls.
        swatch = np.asarray(([79, 108, 41] if self.fan else [52, 85, 40]), dtype="f")
        if self.habit == "灌木":
            swatch = np.array([72, 103, 42], dtype="f")
        fresh = shoots[:, 6:7] * u(0.78, 1.19)
        color = np.repeat((fresh * swatch)[:, None, :], len(verts), axis=1)
        color[:, :3, :] *= [1.13, 1.06, 0.79]
        color[:, 3::2, :] *= 1.09
        color[:, 4::2, :] *= 0.89
        return (
            np.stack(verts, axis=1).reshape(-1, 3),
            faces.reshape(-1, 3),
            color.reshape(-1, 3) / 255.0,
        )

    def build(self, label):
        self.grow()
        leaf, tri, colors = self.leaves()
        verts = np.ascontiguousarray(np.vstack([self.wood, leaf]), dtype="f")
        faces = np.ascontiguousarray(np.vstack([self.tris, tri + len(self.wood)]), dtype="i")
        mesh = bpy.data.meshes.new(label)
        mesh.vertices.add(len(verts))
        mesh.vertices.foreach_set("co", verts.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i"))
        mesh.materials.append(_material(False))
        mesh.materials.append(_material(True))
        mesh.polygons.foreach_set(
            "material_index", (np.arange(len(faces)) >= len(self.tris)).astype("i")
        )
        mesh.polygons.foreach_set("use_smooth", np.arange(len(faces)) < len(self.tris))
        mesh.update(calc_edges=True)
        pigments = np.ones((len(verts), 4), dtype="f")
        pigments[len(self.wood) :, :3] = colors
        attr = mesh.color_attributes.new(name=COLOUR, type="BYTE_COLOR", domain="POINT")
        attr.data.foreach_set("color_srgb", pigments.ravel())
        mesh["blade_count"] = len(colors) // (10 if self.fan else 7)
        mesh["habit"] = self.habit
        return mesh


class _CourtTree(_Tree):
    """Library planters. Train scaffold limbs into separate pads or an open crown."""

    def __init__(self, station):
        from yibin_landscape import COURT_TREES

        self.form = COURT_TREES[station]
        super().__init__("修剪阔叶", 4826 + station * 319, root_seed=8631 + station)

    def grow(self):
        from yibin_collars import bole

        tie, fork, top, spread, tiers = self.form
        u = self.r.uniform
        phase = u(0, tau)
        drift = _dir(phase) * u(.07, .24)
        # Keep the stem on the original axis through the actual tie band.
        leader = [UP * 0., UP * .14, UP * tie]
        radii = [.12, .093, .079]
        levels = tiers or 10
        cut = Random(self.seed + 4106)
        for j in range(levels):
            t = j / (levels - 1)
            z = fork + (top - fork) * t
            if tiers and 0 < j < levels - 1:
                z += cut.uniform(-.086, .086)
            lean = drift * t + _dir(phase + 2.4*j) * u(.012, .053)
            leader.append(lean + UP * z)
            radii.append(.076 - .062*t)
        bole(self, leader, radii, .0825)
        for j, base in enumerate(leader[3:]):
            t = j / (levels - 1)
            count = round(24/tiers) if tiers else self.r.choice((2, 2, 3))
            breadth = 1.-.66*t*t if tiers else sqrt(1.-(1.48*t-.56)**2)
            for k in range(count):
                a = phase + j*2.4 + (k + u(-.14, .14))*tau/count
                d, side = _dir(a), _dir(a + tau*.25)
                reach = d * (spread * breadth * u(.69, 1.07))
                # Vary elevation across each pad. Let the highest leaders
                # grow through the cut and fill the top of the crown.
                rise = UP * (u(-.01, .24) + .15*t**3 if tiers else u(.12, .53))
                sweep = side * u(-.14, .14)
                knee = base + .45*reach + .81*rise + sweep
                tip = base + reach + rise + .38*sweep
                thick = radii[j+3]*u(.33, .56)
                self.limb([base, knee, tip], [thick, thick*.6, .006], 6)
                # Shaded branchlets within a tier share leaf age. Let the
                # outer shoots turn up towards the light after trimming.
                flush = u(.74, 1.12) + .16*t
                for i in range(6):
                    joint = knee.lerp(tip, (i + u(.16, .87))/6)
                    branch = joint + side * ((-1)**i*u(.13, .32)) + d*u(.05, .21)
                    branch += UP * (u(-.135, .154) if tiers else u(-.13, .25))
                    self.limb([joint, branch], [.01, .004], 4)
                    for q in range(4):
                        stem = joint.lerp(branch, (q + .75)/4)
                        end = stem + _dir(a + q*2.4) * u(.054, .164)
                        end += UP * (u(-.068, .105) if tiers else u(-.16, .21))
                        self.limb([stem, end], [.0027, .0011], 3)
                        self.twigs.append((*stem, *end, flush + u(-.073, .105)))


def _shade_tree(station, label):
    """Separate the low forks of the three shade trees on the open flank."""
    from yibin_grove import Grove

    tree = Grove("camphor", 8914 + 733*station)
    mesh = tree.build(label)
    # Bend wood, shoots and leaves together, starting above the root flare.
    xyz = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", xyz.ravel())
    x, y, z = xyz.T
    along, across = ((.079, -.057), (-.081, -.035), (.014, .087))[station-1]
    rise = np.clip(z-.14, 0., 3.5)
    x += along * rise + across * np.sin(1.4*rise)
    y += across * rise - along * np.sin(1.4*rise)
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.update()
    return mesh


def apply(scene):
    """Keep avenue specimens separate from the surrounding linked tree library."""
    from yibin_collars import bark, dress
    from yibin_grove import apply as groves
    from yibin_lakeside import apply as lakeside
    from yibin_parterre import apply as parterre
    from yibin_willow import apply as willows

    stock = {}
    counts = {}
    avenue = []
    c, s = cos(radians(69.4)), sin(radians(69.4))
    for o in scene.objects:
        if o.type != "MESH":
            continue
        station = o.get("court_shade")
        if station:
            label = f"图书馆 · 庭荫树 · {station}"
            o.data = bpy.data.meshes.get(label) or _shade_tree(station, label)
            stock["camphor", station] = o.data
            counts["camphor"] = counts.get("camphor", 0) + 1
            continue
        if o.name.startswith("中轴 · 行道树"):
            habit = "银杏"
        elif o.name.startswith("中轴 · 造型树"):
            habit = "修剪阔叶"
        elif o.name.startswith("中轴 · 灌木") and -226 < o.location.y < -143:
            habit = "灌木"
        elif o.name.startswith("中轴 · 幼树"):
            habit = "幼树"
        elif o.name.startswith(("topiary · ", "sapling · ")):
            x, y = o.location.x - 111.0, o.location.y - 1.7
            if abs(c * x + s * y) > 34 or not -236.0 < c * y - s * x < -143.0:
                continue
            habit = "修剪阔叶" if o.name.startswith("topiary") else "幼树"
        else:
            continue
        index = counts.get(habit, 0)
        station = o.get("court_topiary")
        if station:
            label = f"图书馆 · 造型树 · {station}"
            o.data = bpy.data.meshes.get(label) or _CourtTree(station).build(label)
            o.data.materials[0] = bark()
            stock["court", station] = o.data
            counts[habit] = index + 1
            continue
        crown = index % TYPES[habit]
        # The mirrored row begins eight pruned trees / 28 shrubs later.
        # Alternate two lower habits independently of the nursery crown.
        variant = (index // 2 + index // 8) % 2 if habit in ("修剪阔叶", "灌木") else 0
        key = habit, crown + variant * TYPES[habit]
        if key not in stock:
            label = f"宜宾 · {habit} · {key[1] + 1}"
            mesh = bpy.data.meshes.get(label)
            if not mesh or "blade_count" not in mesh:
                seed = 1761 + crown * 41
                mesh = _Tree(habit, seed, root_seed=seed + 683 * variant).build(label)
                mesh.materials[0] = bark()
            stock[key] = mesh
        o.data = stock[key]
        if o.name.startswith("中轴 · ") and -217.0 < o.location.y < -143.0:
            avenue.append(o)
        counts[habit] = index + 1
    # The waterside pass also draws on the ordinary grove prototypes.
    planted = groves(scene)
    return {
        "grove": planted,
        "parterre": parterre(scene),
        "root_collars": dress(avenue),
        "lakeside": lakeside(scene),
        "willows": willows(scene),
        "instances": counts,
        "unique_meshes": len(stock),
        "triangles": sum(len(m.polygons) for m in stock.values()),
    }
