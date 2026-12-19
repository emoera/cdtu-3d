"""Linked, opaque blade geometry for Yibin campus trees outside the main avenue.

The trees grow at the existing inventory anchors. Dimensions and branching
are visual estimates from Y21 and Y22. These species denote growth habits.
There is no camera query, view-facing geometry, shadow proxy or image alpha.
"""

from collections import Counter
from math import cos, radians, sin, sqrt, tau

import bpy
import numpy as np

from yibin_foliage import UP, _dir, _material, _Tree

# Height, first branch, stem radius, branch reach, scaffolds, laterals,
# shoots, blades per shoot, distinct parent meshes. Lengths are in metres.
SHAPE = {
    "camphor": (8.8, 2.25, 0.165, 2.86, 22, 6, 6, 22, 7),
    "ginkgo": (10.6, 2.68, 0.127, 1.87, 23, 6, 4, 21, 5),
    "plum": (4.25, 1.08, 0.096, 1.79, 16, 5, 5, 15, 4),
    "shore_tree": (5.87, 1.7, 0.089, 1.46, 14, 5, 4, 13, 6),
    "sapling": (5.88, 1.93, 0.076, 1.19, 15, 5, 4, 16, 6),
}

# Spring colour families in display sRGB, converted before shading.
# Mature lawn and avenue trees carry a lime-washed band on the lower trunk
# (reference photo of the lawn in front of the library, Dec 2026). The band
# height is a visual estimate, not a measurement.
LIMEWASH = ("camphor", "ginkgo")
LIMEWASH_TOP = 1.0


def limewash():
    name = "YB · 树干刷白"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (0.79, 0.77, 0.70, 1)
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (0.79, 0.77, 0.70, 1)
        p.inputs["Roughness"].default_value = 0.93
        p.inputs["Specular IOR Level"].default_value = 0.2
    return m


PIGMENT = {
    "camphor": ((44, 81, 52), (107, 134, 53)),
    "ginkgo": ((68, 97, 41), (130, 157, 68)),
    "plum": ((93, 46, 47), (168, 78, 66)),
    "shore_tree": ((56, 90, 46), (117, 152, 66)),
    "sapling": ((50, 90, 44), (129, 156, 55)),
}


def lamina():
    """Keep the avenue shader intact and add independent canopy variation."""
    name = "宜宾 · 林木 · 叶肉与蜡层"
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    m = _material(True).copy()
    m.name = name
    graph = m.node_tree
    new, link = graph.nodes.new, graph.links.new

    def get(t):
        return next(n for n in graph.nodes if n.type == t)

    bsdf = get("BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Specular IOR Level"].default_value = 0.195
    get("MIX_SHADER").inputs[0].default_value = 0.338
    variation = new("ShaderNodeObjectInfo")
    variation.location = (-1190, 0)
    warmth = new("ShaderNodeMixRGB")
    warmth.location = (-935, 0)
    warmth.inputs[1].default_value = (0.64, 0.876, 1.055, 1)
    warmth.inputs[2].default_value = (1.44, 1.21, 0.80, 1)
    link(variation.outputs["Random"], warmth.inputs[0])
    tint = new("ShaderNodeMixRGB")
    tint.location = (-370, 162)
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    link(get("ATTRIBUTE").outputs["Color"], tint.inputs[1])
    link(warmth.outputs[0], tint.inputs[2])
    link(tint.outputs[0], bsdf.inputs["Base Color"])
    link(tint.outputs[0], get("BSDF_TRANSLUCENT").inputs[0])
    return m


class Grove(_Tree):
    def grow(self):
        """Successive scaffold forks, alternately branching along each limb."""
        kind = self.habit
        height, clear, radius, reach, arms, joints, shoots, _, _ = SHAPE[kind]
        u = self.r.uniform
        broad = kind in ("camphor", "plum")
        # Growth spans are local to campus trees. The foothill coppice
        # subclass retains its own density and established clearances.
        mature = type(self) is Grove
        h = height * (u(.882,1.058) if mature else u(.932,1.031))
        if mature:
            age = sin(self.seed*2.58)
            reach *= .899+.146*age
            clear *= .987-.118*age
        phase = u(0, tau)
        drift = _dir(phase) * h * u(0.017, 0.067)
        eccentricity = u(0.067, 0.226)
        lean = u(0, tau)
        base = [UP * -0.016, UP * 0.22, UP * (clear * 0.79)]
        widths = [radius * 1.47, radius * 1.095, radius * 0.955]
        for i in range(arms):
            t = i / (arms - 1)
            stem = drift * (t + 0.025) + _dir(phase + 2.4 * i) * radius * (
                0.21 + 0.11 * t
            )
            base.append(
                stem + UP * (clear + (h - clear) * (0.765 if broad else 0.85) * t)
            )
            widths.append(radius * (0.90 - 0.826 * t))
        from yibin_collars import grove_bole

        grove_bole(self, base, widths, radius, 10)
        if kind == "sapling" or (kind == "shore_tree" and self.seed % 2):
            # Vary stake geometry per prototype using an isolated RNG stream so
            # branch seeds and vertex counts (used by yibin_lakeside) stay intact.
            from random import Random as _Random
            srng = _Random(self.seed + 7713)
            tie_z = srng.uniform(1.16, 1.52)
            band_h = srng.uniform(0.085, 0.135)
            self.limb([UP * (tie_z - band_h * 0.5), UP * (tie_z + band_h * 0.5)],
                      [srng.uniform(0.091, 0.106), srng.uniform(0.093, 0.108)], 9)
            base_phase = srng.uniform(0.0, tau)
            for i in range(3):
                d = _dir(base_phase + i * tau / 3 + srng.uniform(-0.26, 0.26))
                splay = srng.uniform(0.66, 0.96)
                over = srng.uniform(0.06, 0.22)
                r0 = srng.uniform(0.027, 0.039)
                r1 = r0 * srng.uniform(0.68, 0.84)
                self.limb([d * splay, UP * (tie_z + over) + d * srng.uniform(0.055, 0.085)],
                          [r0, r1], 6)
        height_gap = h - clear
        for i in range(arms):
            t = i / (arms - 1)
            az = phase + i * 2.39996 + u(-0.42, 0.42)
            d, tangent = _dir(az), _dir(az + tau * 0.25)
            weight = 1 + eccentricity * cos(az - lean)
            # Irregular descending lower boughs and competing rising leaders.
            spread = (
                sqrt(max(0.095, 1 - (1.12 * t - 0.14) ** 2))
                if broad
                else 1 - 0.66 * t**1.45
            )
            length = reach * spread * weight * u(0.49, 0.842)
            rise = (h - clear) * u(0.115, 0.289)
            if broad and i % 4 == 0:
                rise += 0.136 * height_gap * (1 - t)
                length *= 0.795
            if i % 7 == 3:
                rise *= 0.36
            bend = tangent * length * u(-0.4, 0.4)
            node = base[i + 3]
            path = [node]
            for j in range(1, 5):
                q = j * 0.25
                z = rise * (q + sin(q * 3.14) * u(-0.18, 0.27))
                path.append(
                    node
                    + d * length * q
                    + bend * q * q
                    + tangent * u(-0.073, 0.073) * length
                    + UP * z
                )
            joint = widths[i + 3] * u(0.306, 0.521)
            self.limb(path, [joint * k for k in (1.0, 0.82, 0.57, 0.31, 0.119)], 5)
            vigor = u(0.01, 0.51) + 0.12 * t
            for j in range(joints):
                s = 1.13 + 2.86 * (j + u(0.4, 0.99)) / joints
                k = int(s)
                off = path[k].lerp(path[k + 1], s - k)
                angle = az + u(0.464, 1.71) * (1 if j % 2 else -1)
                v = _dir(angle)
                span = reach * u(0.138, 0.321)
                knee = off + v * span * 0.44 + UP * span * u(-0.17, 0.54)
                end = (
                    knee
                    + v * span * 0.53
                    + d * span * 0.119
                    + UP * span * u(-0.27, 0.62)
                )
                self.limb([off, knee, end], [0.0145, 0.0071, 0.003], 4)
                warmth = vigor + u(-0.145, 0.179)
                for m in range(shoots):
                    branch = (
                        off.lerp(knee, 0.718)
                        if m == 0
                        else knee.lerp(end, (m + 0.95) / shoots)
                    )
                    sprout = _dir(angle + m * 2.4 + u(-0.42, 0.42))
                    extension = (0.121 + 0.128 * reach) * u(0.633, 1.24)
                    tip = branch + extension * (
                        sprout * 0.83 + v * 0.36 + UP * u(-0.84, 0.998)
                    )
                    self.limb([branch, tip], [0.0038, 0.0014], 3)
                    self.twigs.append((*branch, *tip, warmth + u(-0.09, 0.135)))
        self.lime = None
        if mature and kind in LIMEWASH:
            # Same axis and taper as the bole, a little proud of its bark.
            top = min(LIMEWASH_TOP, base[2].z - .05)
            t = (top - base[1].z) / (base[2].z - base[1].z)
            self.paint([.12, base[1].z, top],
                       [r * 1.085 for r in (radius * 1.13, widths[1],
                                            widths[1] + (widths[2] - widths[1]) * t)])
        self.wood = np.array(self.wood, dtype="f")

    def leaves(self):
        """Non-coplanar folded blades. Each base lies on a terminal shoot."""
        rng = np.random.default_rng(self.seed + 90007)
        count = SHAPE[self.habit][7]
        a = np.asarray(self.twigs, dtype="f")
        row = np.repeat(a, count, axis=0)
        n = len(row)

        def u(lo, hi):
            return rng.uniform(lo, hi, (n, 1)).astype("f")

        step = np.tile(np.arange(count, dtype="f"), len(a))[:, None]
        q = (step + u(0.1, 0.95)) / count
        p = row[:, :3] + (row[:, 3:6] - row[:, :3]) * (0.055 + 0.945 * q)
        phase = np.repeat(rng.uniform(0, tau, (len(a), 1)), count, axis=0)
        az = phase + step * 2.39996 + u(-0.31, 0.31)
        pitch = u(-0.86, 0.72) + 0.21 * q
        direction = np.hstack(
            [np.cos(az) * np.cos(pitch), np.sin(az) * np.cos(pitch), np.sin(pitch)]
        )
        side = np.hstack([-np.sin(az), np.cos(az), np.zeros_like(az)])
        roll = u(-1.08, 1.08)
        side = side * np.cos(roll) + np.cross(direction, side) * np.sin(roll)
        normal = np.cross(direction, side)
        size = u(0.093, 0.168)
        if self.habit in ("plum", "shore_tree"):
            size *= 0.82
        chord = direction * size
        half = side * size * u(0.219, 0.331)
        if self.habit == "ginkgo":
            # A broad fan with its central slit; four panels share the stalk.
            half *= 1.84
            left = p + chord * 0.728 + normal * size * 0.079
            tip = p + chord + normal * size * u(-0.15, 0.09)
            verts = [
                p,
                left - half,
                tip - half * 0.482,
                tip - chord * 0.13,
                tip + half * 0.482,
                left + half,
            ]
            tris = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
        else:
            centre = p + chord * u(0.399, 0.594)
            ridge = centre + normal * size * u(0.035, 0.149)
            tip = p + chord - normal * size * u(0.031, 0.242)
            verts = [p, centre - half, centre + half, tip, ridge]
            tris = [(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2)]
        face = np.array(tris, dtype="i")[None, :, :] + np.arange(n, dtype="i")[
            :, None, None
        ] * len(verts)
        old, young = map(np.asarray, PIGMENT[self.habit])
        fresh = np.clip(row[:, 6:7] + 0.17 * q + u(-0.24, 0.19), 0.0, 1.0)
        pigment = (old + (young - old) * fresh) * u(0.773, 1.174)
        colors = np.repeat(pigment[:, None, :], len(verts), axis=1)
        colors[:, 0, :] *= (1.15, 1.07, 0.81)
        colors[:, 1, :] *= 0.919
        colors[:, 4, :] *= 1.077
        return (
            np.stack(verts, axis=1).reshape(-1, 3),
            face.reshape(-1, 3),
            colors.reshape(-1, 3) / 255.0,
        )

    def build(self, label):
        mesh = super().build(label)
        mesh.materials[1] = lamina()
        mesh["blade_count"] = len(self.twigs) * SHAPE[self.habit][7]
        if getattr(self, "lime", None):
            mesh.materials.append(limewash())
            index = np.zeros(len(mesh.polygons), dtype="i")
            mesh.polygons.foreach_get("material_index", index)
            index[slice(*self.lime)] = len(mesh.materials) - 1
            mesh.polygons.foreach_set("material_index", index)
        return mesh

    def paint(self, heights, radii, sides=12):
        """Add the lime band after all other wood. Earlier wood vertex IDs,
        used by crown sampling and stake matching, stay where they were, and
        the leaves stay at the end of the mesh, where the wind pass reads them."""
        start, first = len(self.wood), len(self.tris)
        for z, r in zip(heights, radii):
            for i in range(sides):
                a = tau * i / sides
                self.wood.append((r * cos(a), r * sin(a), z))
        for j in range(1, len(heights)):
            for i in range(sides):
                lo, hi = start + (j - 1) * sides + i, start + (j - 1) * sides + (i + 1) % sides
                self.tris.extend([(lo, hi, hi + sides), (hi + sides, lo + sides, lo)])
        top = start + (len(heights) - 1) * sides
        for k in range(1, sides - 1):
            self.tris.append((top, top + k, top + k + 1))
        self.lime = first, len(self.tris)


def apply(scene):
    """Share by species and habit. Reserve the avenue and its formal beds."""
    counts, stock = Counter(), {}
    c, s = cos(radians(69.4)), sin(radians(69.4))
    gate = scene.get("Yibin look profile") in ("movie", "final")
    if gate:
        from yibin_gate_bamboo import spread

    for tree in scene.objects:
        if tree.type != "MESH":
            continue
        kind, _, number = tree.name.partition(" · ")
        if not number.isdecimal():
            continue
        x, y = tree.location.x - 111, tree.location.y - 1.7
        if gate and kind == "bamboo":
            # Two planted strips on the flanks of the gateway at (2, -270).
            if 41 < abs(c * x + s * y - 2) < 53 and -273 < c * y - s * x < -268:
                spread(tree, int(number))
            continue
        if kind not in SHAPE:
            continue
        if abs(c * x + s * y) < 34.01 and -236.01 < c * y - s * x < -142.99:
            continue
        # Sequential placement IDs include repeated runs (tree, shrub,
        # hedge). Mix the integer before indexing the shared prototypes.
        index = (((int(number)+3)*2654435761)&0xffffffff) * SHAPE[kind][-1] >> 32
        key = kind, index
        if key not in stock:
            label = f"宜宾 · 树丛 · {kind} · {index + 1}"
            mesh = bpy.data.meshes.get(label)
            if mesh is None:
                seed = 2969 + 41 * index + tuple(SHAPE).index(kind) * 1009
                mesh = Grove(kind, seed).build(label)
            stock[key] = mesh
        if tree.data != stock[key]:
            tree.data = stock[key]
        counts[kind] += 1
    return {
        "instances": dict(counts),
        "unique_meshes": len(stock),
        "triangles": sum(len(m.polygons) for m in stock.values()),
        "blades": sum(m["blade_count"] for m in stock.values()),
    }
