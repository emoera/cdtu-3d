"""Check the Y38 model without rendering or loading the campus.

blender -b --factory-startup --python-exit-code 1 -P tools/verify_yibin_dorm.py
"""
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_yibin_furniture import Inspection, near
from yibin_dorm_study import VIEWS, assemble
from yibin_dorm import WOOD, EDGE, BOARD


def inspect_wood(bm, mesh, cuts):
    """Each connected board uses a distinct nonrepeating patch of its sheet."""
    layer = bm.loops.layers.uv.active
    for face in bm.faces:
        if face.tag or mesh.materials[face.material_index].name not in (WOOD, EDGE, BOARD):
            continue
        patch = []
        todo = [face]
        while todo:
            f = todo.pop()
            if f.tag:
                continue
            f.tag = True
            patch.extend(tuple(loop[layer].uv) for loop in f.loops)
            todo.extend(g for e in f.edges for g in e.link_faces if not g.tag)
        bounds = tuple(round(limit(coords), 6) for coords in zip(*patch) for limit in (min, max))
        assert min(bounds) >= 0 and max(bounds) <= 1, bounds
        assert bounds not in cuts, ('repeated wood cut', bounds)
        cuts.add(bounds)


def inspect_pair(mesh):
    # Two desk/bunk units, two chairs and one shared staircase on the floor.
    pair = Inspection(mesh, 5)
    for i in range(4):
        hit = pair.measure((0, .85-.208*i, 2.55), (0, 0, -1), (.454, None, .022))
        near(hit.z, .325*(i+1))
    for sign in (-1, 1):
        bed = pair.measure((sign, .5, 2.55), (0, 0, -1), (1.90, .0985, .02))
        near(bed.z, 1.65)
        desk = pair.measure((sign, .5, 1.12), (0, 0, -1), (None, .60, .024))
        near(desk.z, .75)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shell, balcony, left, right = assemble(bpy.context.scene).objects
    assert left.data != right.data
    for row in (left, right):
        inspect_pair(row.data)
    # Check camera locations and a continuous clear strip in world space.
    cuts = set()
    tris = 0
    for obj in (shell, balcony, left, right):
        mesh = obj.data
        tris += len(mesh.loop_triangles)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            inspect_wood(bm, mesh, cuts)
            bm.transform(obj.matrix_world)
            tree = BVHTree.FromBMesh(bm)
            for camera, *_ in VIEWS.values():
                assert tree.find_nearest(camera)[3] > .05
            if obj in (left, right):
                assert min(abs(v.co.x) for v in bm.verts) > .86
            for x in (-.8, 0., .8):
                for z in (.12, 1.03, 1.94):
                    assert tree.ray_cast((x, -2.52, z), (0, 1, 0), 5.04)[0] is None
        finally:
            bm.free()
    assert len(cuts) > 0
    print(f'Y38 · {tris:,} base triangles · {len(cuts)} wood cuts · 4 beds / 4 desks / 2 stair units · '
          'mesh, furniture contact, aisle and camera checks passed')


if __name__ == '__main__':
    main()
