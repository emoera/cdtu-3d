"""Gate verges seen in Y21. The fine-stemmed planting is modelled as bamboo.

The species and branching are inferred. Retain every generated culm, joint,
base and planting transform. Other stands still use the shared stock.
"""

import numpy as np

from campuskit import material


def spread(obj, number):
    """Reattach existing sprays at different heights along their own culm."""
    src = obj.data
    if src.get("gate_sprays"):
        return

    # Plant.bamboo appends one rod and then all its sprays. Rod end caps
    # are the only non-quad culm faces. Plant.twig anchors its three-column
    # grid at the centre of row zero, with one extra fold in the still model.
    cane = src.materials.find("Botany.Culm")
    leaf = src.materials.find("Botany.sprigs")
    caps = [p.center[:] for p in src.polygons if p.material_index == cane and p.loop_total > 4]
    if not caps or leaf < 0:
        return
    rods = np.array(caps).reshape(-1, 2, 3)
    feet = rods[:, :1, :]
    axes = rods[:, 1:, :] - feet
    ids = np.unique([i for p in src.polygons if p.material_index == leaf for i in p.vertices])
    rows = 3 if src.materials.find("Botany.Joint") >= 0 else 2
    sprays = ids.reshape(len(rods), -1, rows, 3)
    xyz = np.empty((len(src.vertices), 3), dtype="f")
    src.vertices.foreach_get("co", xyz.ravel())
    blades = xyz[sprays]
    root = blades[:, :, 0, 1, :]
    height = (root[:, :, 2] - feet[:, :, 2]) / axes[:, :, 2]

    # Keep the tips light and upright. Older sprays lower in the
    # clump spread further and droop, leaving gaps between neighbouring fans.
    rng = np.random.default_rng(7261 + number)
    skirt = rng.uniform(0.17, 0.39) + rng.uniform(-0.05, 0.11, (len(rods), 1))
    level = np.clip((height - 0.49) / 0.5, 0, 1)
    level = skirt + (0.99 - skirt) * level ** rng.uniform(0.76, 1.28)
    anchor = feet + level[:, :, None] * axes
    age = 1 - level
    reach = rng.uniform(1.02, 1.28) + age * rng.uniform(0.12, 0.43, age.shape)
    drop = np.minimum(age * rng.uniform(0.38, 0.78, age.shape), 0.58 * anchor[:, :, 2])
    offsets = blades - root[:, :, None, None, :]
    offsets[..., :2] *= reach[:, :, None, None, None]
    t = np.linspace(0, 1, rows)[:, None]
    offsets[..., 2] -= drop[:, :, None, None] * t ** 2
    xyz[sprays] = anchor[:, :, None, None, :] + offsets

    mesh = src.copy()
    mesh.name = f"大学路 · 门侧竹丛 · {number}"
    mesh.materials[cane] = material("大学路 · 青竹秆", "#788150", 0.74)
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.update()
    mesh["gate_sprays"] = int(np.prod(sprays.shape[:2]))
    obj.data = mesh
