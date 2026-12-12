"""Woody planting around the upper lake and its two halls, in site metres.

The groups and open crowns are inferred from Y03 and Y20. The surveyed site
axes, tree anchors and individual transforms stay fixed. Film and still
renders share these meshes. Web planting keeps the existing small assets.
"""

from collections import Counter, defaultdict
from math import cos, radians, sin

import bpy
import numpy as np

from yibin_foliage import _Tree
from yibin_grove import SHAPE, Grove

# Spread across/along the crown, lateral drift, vertical reach above the
# first fork and colour of the new flush. All refer to local branch space.
HABITS = {
    "topiary": (
        (1.05, 0.84, 0.19, 0.85, 0.05),
        (0.69, 0.81, -0.21, 1.05, -0.13),
        (0.89, 1.04, -0.14, 0.71, 0.17),
        (0.80, 0.76, 0.27, 0.90, -0.04),
        (0.98, 0.94, -0.25, 0.97, -0.05),
        (0.72, 0.89, 0.09, 0.80, 0.14),
        (0.91, 0.71, 0.19, 1.02, -0.16),
    ),
    "plum": ((1.08, 0.89, -0.32, 0.98, -0.10), (0.81, 0.94, 0.23, 1.03, 0.16)),
    "shore_tree": ((0.77, 0.84, 0.35, 0.99, 0.19), (1.02, 0.91, -0.24, 0.83, -0.09)),
    "ginkgo": ((0.87, 1.06, -0.21, 0.93, 0.07),),
    "camphor": ((0.92, 0.78, 0.29, 0.89, 0.11), (0.74, 1.02, -0.27, 1.01, -0.13)),
    "sapling": ((0.91, 0.79, -0.27, 0.88, 0.03),),
}


class Lakeside(Grove):
    def __init__(self, kind, index):
        # The clipped trees carry the small, pointed leaves of the bank
        # trees on their own low fork and pruned scaffold.
        seed = 19021 + 1013 * tuple(HABITS).index(kind) + index * 97
        super().__init__("shore_tree" if kind == "topiary" else kind, seed)
        self.clipped = kind == "topiary"
        self.profile = HABITS[kind][index]

    def grow(self):
        if self.clipped:
            _Tree.grow(self)
            h, clear, span = 3.65, 1.49, 1.42
        else:
            super().grow()
            h, clear, _, span = SHAPE[self.habit][:4]
        sx, sy, drift, reach, warmth = self.profile

        def bend(v):
            # Leave the bole, root flare and any supporting stakes untouched.
            # A leaning leader and weaker growth on its shaded side leave
            # gaps between the ascending limbs. Follow the same curve on
            # the wood and the two ends of every shoot before leafing out.
            x, y, z = v.T
            rise = np.maximum(0.0, z - clear)
            t = np.clip(rise / (h - clear), 0.0, 1.0)
            branch = np.minimum(1.0, rise / (0.24 * span))
            x += branch * (sx - 1.0) * x + drift * t * span
            y += branch * (sy - 1.0) * y
            z += (reach - 1.0) * rise + branch * drift * (0.46 * x + 0.18 * y)

        bend(self.wood)
        shoots = np.asarray(self.twigs, dtype="f")
        bend(shoots[:, :3])
        bend(shoots[:, 3:6])
        x, y, z = shoots[:, 3:6].T
        # Leaf age varies coherently along boughs. The youngest growth
        # lies on the tips on the outside of the crown.
        age = 0.46 * (z - clear) / (h - clear) + 0.26 * np.hypot(x, y) / span
        flush = 0.16 * np.sin(4.1 * x + 1.8 * z) + 0.12 * np.cos(3.3 * y - 2.7 * z)
        shoots[:, 6] = np.clip(age + flush + warmth, -0.03, 0.96)
        self.twigs = shoots

    def leaves(self):
        verts, faces, colours = super().leaves()
        # Successive branchlets carry a common inclination. Keep each folded
        # blade rooted at its original petiole and the slit in the ginkgo fan.
        per_shoot = SHAPE[self.habit][7]
        blades = verts.reshape(len(self.twigs), per_shoot, -1, 3)
        bases = blades[:, :, :1]
        offset = blades - bases
        age = self.twigs[:, 6, None, None]
        offset[..., 2] *= 0.65
        offset[..., 2] += (0.51 * age - 0.24) * offset[..., 0] + 0.16 * offset[..., 1]
        size = (1.20 if self.clipped else 1.10) - 0.18 * age
        blades[:] = bases + offset * size[..., None]
        return verts, faces, colours


def _prototypes(kind):
    for i in range(len(HABITS[kind])):
        name = f"博翠湖 · {kind} · {i + 1}"
        mesh = bpy.data.meshes.get(name)
        if mesh is None:
            mesh = Lakeside(kind, i).build(name)
            mesh["habit"] = kind
        yield mesh


def _crown(mesh):
    """Sparse plan samples of each unique crown, for testing lateral reach."""
    points = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", points.ravel())
    return points[::47, :2].copy()


def _choose(tree, candidates, samples, assigned, delta):
    distance = np.linalg.norm(delta, axis=1)
    close = (distance > 0.01) & (distance < 4.5)
    axes = np.asarray(tree.matrix_world)[:2, :2]
    towards = (delta[close] / distance[close, None]) @ axes

    def cost(mesh):
        # Existing positions, rotation and nonuniform scale are binding.
        # Prefer a short side facing a neighbour in crowded pairs.
        repeat = sum(max(0.0, 1.0 - distance[j] / 32.0) ** 2 for j in assigned[mesh])
        extent = (samples[mesh] @ towards.T).max(axis=0)
        crowding = np.maximum(0.0, extent - 0.54 * distance[close])
        return 6.0 * repeat + crowding.sum(), len(assigned[mesh]), mesh.name

    return min(candidates, key=cost)


def apply(scene):
    """Spread related forms apart, favouring open space for one-sided crowns."""
    stock, bank, end_row = defaultdict(set), [], []
    c, s = cos(radians(69.4)), sin(radians(69.4))
    for tree in scene.objects:
        if tree.type != "MESH":
            continue
        kind, _, number = tree.name.partition(" · ")
        if kind not in HABITS or not number.isdecimal():
            continue
        # Keep the existing broadleaf and ginkgo library in the mix.
        if tree.data.get("habit") == kind:
            stock[kind].add(tree.data)
        x, y = tree.location.x - 111.0, tree.location.y - 1.7
        u, v = c * x + s * y, c * y - s * x
        if -20 < u < 96 and 74 < v < 238:
            bank.append((x, y, kind, tree))
        elif kind == "topiary" and 42 < u < 75 and 238 <= v < 247:
            # The bank curves past the white end of the activity centre.
            # Four clipped crowns beyond the straight section still used
            # broad transparent sprigs against the facade.
            end_row.append((x, y, kind, tree))
    # Maintain assignments on the original bank. On the bend, give the
    # tallest tree first choice among the crowns its neighbours don't use.
    bank.sort(key=lambda p: p[:2])
    bank.extend(sorted(end_row, key=lambda p: (-p[3].scale.z, *p[:2])))
    counts = Counter(item[2] for item in bank)
    extra = [mesh for kind in counts for mesh in _prototypes(kind)]
    for mesh in extra:
        stock[mesh["habit"]].add(mesh)
    # Only the small group by the lake participates in the spacing test.
    sites = np.array([p[:2] for p in bank])
    samples = {m: _crown(m) for kind in counts for m in stock[kind]}
    assigned = defaultdict(list)
    for i, (_, _, kind, tree) in enumerate(bank):
        candidates = stock[kind]
        if kind == "shore_tree" and tree.data in candidates:
            # Only the collar and its three stakes change the vertex count
            # of this species. Keep support hardware at the original stems.
            count = len(tree.data.vertices)
            candidates = [m for m in candidates if len(m.vertices) == count]
        tree.data = _choose(tree, candidates, samples, assigned, sites - sites[i])
        assigned[tree.data].append(i)
    return {
        "instances": dict(counts),
        "additional_meshes": len(extra),
        "triangles": sum(len(m.polygons) for m in extra),
        "blades": sum(m["blade_count"] for m in extra),
    }
