"""Build all nine landmark meshes, check volumes and sample real openings.

blender --background --factory-startup -t 2 --python-exit-code 1 \
    -P tools/verify_yibin_landmarks.py

The test operates on new, temporary objects in the current process. It does
not save a file, render, use a network, or load a saved Blender scene.
"""
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from campuskit import Kit
import yibin_landmarks


def check_surfaces(mesh):
    assert not mesh.validate(verbose=True), "Blender had to repair geometry"
    assert mesh.uv_layers.active and mesh.materials
    assert all(math.isfinite(c) for v in mesh.vertices for c in v.co)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        assert all(face.calc_area() > 1e-10 for face in bm.faces), "degenerate face"
        closed = opened = 0
        for start in bm.faces:
            if start.tag:
                continue
            frontier = [start]
            part = []
            manifold = True
            while frontier:
                face = frontier.pop()
                if face.tag:
                    continue
                face.tag = True
                part.append(face)
                for edge in face.edges:
                    if not edge.is_manifold:
                        manifold = False
                    frontier.extend(f for f in edge.link_faces if not f.tag)
            if not manifold:
                # Surface-only mullion backings, cut-out panels, type and glazing.
                opened += 1
                continue
            origin = start.verts[0].co
            volume = sum(face.calc_area() * (face.calc_center_median()-origin).dot(face.normal)
                         for face in part) / 3
            assert volume >= 0, ("inverted closed component", mesh.name, volume)
            closed += 1
        print(f"{mesh.name}, {len(mesh.loop_triangles):,} tris, "
              f"{closed} closed components, {opened} open components")
    finally:
        bm.free()


def check_landmark(name, mesh):
    tree = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],
                               [p.vertices[:] for p in mesh.polygons])

    def cast(origin, direction, distance=100):
        point, _, face, _ = tree.ray_cast(origin, direction, distance)
        if point is None:
            return None, None
        return point, mesh.materials[mesh.polygons[face].material_index].name

    if name == "library":
        point, mat = cast((-46, 11, 55), (0, 0, -1))
        assert mat == "yb_sedge" and 11 < point.z < 12, ("terrace", point, mat)
        _, mat = cast((0, -65, 19.58), (0, 1, 0))
        assert mat in {"yb_oxide", "yb_copper"}, ("central seal", mat)
        # Two offset slots and the curtain wall wrapping the lake corner.
        for x, z in ((-10, 12.32), (11, 26.38)):
            point, mat = cast((x, -68, z), (0, 1, 0))
            assert point and -28 < point.y < -26, ("slot", point, mat)
        point, mat = cast((14.33, 60, 19), (0, -1, 0))
        assert point and 27 < point.y < 29, ("lake corner", point, mat)
    elif name == "gate":
        # A 3.2 m wide sample in each driving lane, clear at three heights.
        for k in (-1, 1):
            for j in range(17):
                for z in (.15, 1.25, 2.5):
                    hit, mat = cast((k*(13.1 + j*.2), -9, z), (0, 1, 0), 16)
                    assert not hit, ("gate obstruction", hit, mat)
        counts = [0]*6
        for face in mesh.polygons:
            if mesh.materials[face.material_index].name == "yb_brass":
                x, y, z = face.center
                if abs(x) < 5.5 and y < -.94 and .37 < z < 2:
                    counts[round(x/(14.5/8)+2.5)] += 1
        assert min(counts) > 55, ("missing glyph on name stone", counts)
    elif name == "emblem":
        low, _ = cast((0, -3, 10), (0, 0, -1))
        high, _ = cast((0, 3, 10), (0, 0, -1))
        # Six metres horizontally across the stone surface. Y19 and Y53
        # constrain the tilt much more tightly than the earlier 1.5–2.1 m.
        rise = 6*math.tan(math.radians(14))
        assert abs((high.z-low.z)-rise) < .002, ("tilt", low, high)
        copper = [f for f in mesh.polygons
                  if mesh.materials[f.material_index].name == "yb_copper"]
        assert len(copper) > 1500, "missing metal glyphs"


if __name__ == "__main__":
    for level in (0, 1, 2):
        for kind in ("library", "gate", "emblem"):
            builder = Kit(f"{kind}.LOD{level}", lod=level)
            getattr(yibin_landmarks, kind)(builder)
            obj = builder.flush()
            mesh = obj.data
            try:
                check_surfaces(mesh)
                check_landmark(kind, mesh)
            finally:
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)
