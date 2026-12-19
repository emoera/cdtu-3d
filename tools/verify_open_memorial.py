"""Regression gate for the two deliberately empty positions at Pidu.

blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/verify_open_memorial.py
Geometry only. No object, material or language filters on the exclusion volumes.
"""
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import campuskit as kit
import pidu_landmarks as campus

# Coordinates in each landmark's modelling frame. Lower bounds clear only floor finishes.
ZONES = {
    "court": (campus.memorial, (0.73, -0.13, 0.564), (4.99, 4.13, 4.1)),
    "gallery": (campus.memorial, (1.38, -10.65, 0.572), (5.34, -7.65, 3.88)),
    "terrace": (campus.emblem, (-3.90, -2.13, 0.542), (-1.20, 0.23, 4.06)),
}


def assert_empty(verts, faces, low, high):
    """Clip every potentially intersecting polygon to the six faces of the box."""
    for index, face in enumerate(faces):
        ring = [verts[i] for i in face]
        for axis in range(3):
            for bound, sign in ((low[axis], 1), (high[axis], -1)):
                inside = []
                a = ring[-1]
                for b in ring:
                    da, db = (a[axis] - bound) * sign, (b[axis] - bound) * sign
                    if (da >= 0) != (db >= 0):
                        inside.append(tuple(x + da / (da - db) * (y - x) for x, y in zip(a, b)))
                    if db >= 0:
                        inside.append(b)
                    a = b
                ring = inside
                if not ring:
                    break
            if not ring:
                break
        if ring:
            raise AssertionError(f"Geometry inside reserved space, face {index}, first point {ring[0]}")
    # Ensure the floor hasn't been deleted together with the exhibit.
    tree = BVHTree.FromPolygons(verts, faces)
    for k in range(1, 6):
        for j in range(1, 6):
            point = [a + f * (b - a) for a, b, f in zip(low, high, (k / 6, j / 6, 0.98))]
            hit = tree.ray_cast(point, (0, 0, -1))[0]
            assert hit is not None and low[2] - 0.06 <= hit.z < low[2], (point, hit)


if __name__ == "__main__":
    for label, (build, low, high) in ZONES.items():
        for lod in (0, 1, 2):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            kit.base_palette()
            model = kit.Kit(label, lod=lod)
            build(model)
            assert_empty(model.v, model.f, low, high)
            print(f"OK {label}, LOD {lod}, {len(model.f)} faces, 25 floor samples")
