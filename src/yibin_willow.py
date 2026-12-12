"""Weeping willow habit for the Yibin film and stills, dimensions in metres."""

from math import sin, tau

import bpy
import numpy as np

from botany import HEIGHTS, TREES, Plant
from campuskit import Kit
from yibin_collars import grove_bole
from yibin_foliage import UP, _Tree, _dir
from yibin_grove import lamina


class _Scaffold(Plant):
    """Replay the planted seed's stem, forks and buds at one shared detail level."""

    def __init__(self, willow):
        super().__init__(Kit(lod=1, uv=False), "willow", willow.seed)
        self.willow = willow

    def limb(self, knots, radii, sides, main=False):
        if main:
            grove_bole(self.willow, knots, radii, radii[2], 12)
        else:
            self.willow.limb(knots, radii, sides)
            # Keep leaves on the thin arch above the outlying hanging tips.
            if radii[0] < 0.01:
                for a, b in zip(knots, knots[1:]):
                    self.willow.twigs.append((*a, *b, 0.29))

    def twig(self, start, delta, width, tilt, tile, fold):
        self.willow.shoot(start, delta, width)


class Willow(_Tree):
    def shoot(self, start, delta, width):
        """Arched leaders and hanging sprays. Each fork begins on a stem."""
        u = self.r.uniform
        direction = delta.copy()
        direction.z = 0
        if delta.z > 0:
            # Short spreading shoots crest above the limb before drooping.
            elbow = start + direction * 0.61 + UP * delta.z
            end = start + direction + UP * (0.67 * delta.z)
            self.limb([start, elbow, end], [0.008, 0.004, 0.002], 4)
            self.twigs.append((*start, *elbow, u(0.18, 0.68)))
            self.twigs.append((*elbow, *end, u(0.26, 0.74)))
            for origin in (elbow, end):
                phase = u(0, tau)
                for j in range(3):
                    out = _dir(phase + 2.4 * j) * u(0.12, 0.35)
                    self.pendant(origin, out, u(0.41, 1.14))
        else:
            self.pendant(start, direction, -delta.z)
            if width > 0.36:
                offset = _dir(u(0, tau)) * u(0.09, 0.27)
                self.pendant(start, direction * 0.62 + offset, -delta.z * u(0.62, 1.01))

    def pendant(self, start, reach, drop):
        u = self.r.uniform
        # As the shoot grows heavier the tangent steepens. The last few
        # internodes turn gently out of plane, with clearance for the leaves.
        drop = min(drop, start.z - 0.39)
        drift = _dir(u(0, tau)) * u(0.023, 0.103)
        phase = u(0, tau)
        path = [start]
        warmth = u(0.02, 0.58)
        for j in range(1, 6):
            t = 0.2 * j
            sway = drift * (t * sin(phase + 5.4 * t))
            point = start + reach * (t * (2 - t)) + sway - UP * drop * t ** 1.35
            self.twigs.append((*path[-1], *point, warmth + 0.14 * t))
            path.append(point)
        self.limb(path, [0.0035, 0.003, 0.0025, 0.002, 0.0014, 0.0008], 3)

    def grow(self):
        _Scaffold(self).tree()
        self.wood = np.asarray(self.wood, dtype="f")
        self.twigs = np.asarray(self.twigs, dtype="f")

    def leaves(self):
        """Alternate lanceolate blades rooted directly on their own internodes."""
        rng = np.random.default_rng(62011 + self.seed)
        spans = np.linalg.norm(self.twigs[:, 3:6] - self.twigs[:, :3], axis=1)
        counts = np.maximum(1, np.rint(spans / 0.027).astype("i"))
        row = np.repeat(self.twigs, counts, axis=0)
        n = len(row)

        def u(lo, hi):
            return rng.uniform(lo, hi, (n, 1)).astype("f")

        step = np.arange(n, dtype="i") - np.repeat(counts.cumsum() - counts, counts)
        t = (step[:, None] + u(0.09, 0.91)) / np.repeat(counts, counts)[:, None]
        root = row[:, :3] + t * (row[:, 3:6] - row[:, :3])
        phase = np.repeat(rng.uniform(0, tau, (len(counts), 1)), counts, axis=0)
        az = phase + step[:, None] * 2.39996 + u(-0.29, 0.29)
        pitch = u(-1.22, 0.18)
        direction = np.hstack((np.cos(az) * np.cos(pitch), np.sin(az) * np.cos(pitch), np.sin(pitch)))
        side = np.hstack((-np.sin(az), np.cos(az), np.zeros_like(az)))
        roll = u(-1.35, 1.35)
        side = side * np.cos(roll) + np.cross(direction, side) * np.sin(roll)
        normal = np.cross(direction, side)
        length = u(0.106, 0.178)
        half = side * length * u(0.068, 0.111)
        chord = direction * length
        mid = root + chord * u(0.36, 0.53)
        ridge = mid + normal * length * u(0.014, 0.038)
        tip = root + chord - length * (0, 0, 0.17)
        leaf = np.stack((root, mid - half, ridge, mid + half, tip), axis=1)
        panels = np.array(((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)), dtype="i")
        faces = panels[None] + 5 * np.arange(n, dtype="i")[:, None, None]
        age = np.clip(row[:, 6:7] + u(-0.19, 0.17), 0, 1)
        pigment = ((50, 86, 47) + age * (59, 57, 17)) * u(0.78, 1.13)
        colour = np.repeat(pigment[:, None], 5, axis=1)
        colour[:, 2] *= (1.15, 1.09, 0.91)
        # Fit the original nominal crown envelope, scaling wood and blades together.
        verts = leaf.reshape(-1, 3)
        high = np.maximum(verts.max(axis=0), self.wood.max(axis=0))
        low = np.minimum(verts.min(axis=0), self.wood.min(axis=0))
        scale = 2 * TREES[self.habit][0] / (high - low)[:2].max()
        fit = (scale, scale, HEIGHTS[self.habit] / high[2])
        self.wood *= fit
        verts *= fit
        return verts, faces.reshape(-1, 3), colour.reshape(-1, 3) / 255

    def build(self, label):
        mesh = super().build(label)
        mesh.materials[1] = lamina()
        mesh["blade_count"] = (len(mesh.vertices) - len(self.wood)) // 5
        return mesh


def apply(scene):
    """Keep the inventory transforms and existing nursery seed assignments."""
    stock = {}
    instances = 0
    for obj in scene.objects:
        if obj.type != "MESH" or not obj.name.startswith("willow · "):
            continue
        # tools/build.py names each shared source mesh willow.L<level>.<seed>.
        seed = obj.data.get("willow_seed")
        if seed is None:
            prefix, _, suffix = obj.data.name.rpartition(".")
            if not prefix.startswith("willow.L") or not suffix.isdecimal():
                continue
            seed = int(suffix)
        if seed not in stock:
            label = f"宜宾 · 树丛 · willow · {seed + 1}"
            mesh = bpy.data.meshes.get(label)
            if mesh is None:
                mesh = Willow("willow", seed).build(label)
                mesh["willow_seed"] = seed
            stock[seed] = mesh
        obj.data = stock[seed]
        instances += 1
    return {
        "instances": instances,
        "unique_meshes": len(stock),
        "triangles": sum(len(m.polygons) for m in stock.values()),
        "blades": sum(m["blade_count"] for m in stock.values()),
    }
