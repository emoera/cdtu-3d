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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shell, balcony, left, right = assemble(bpy.context.scene).objects
    assert left.data == right.data
    # Two desk/bunk units, two chairs and one shared staircase on the floor.
    pair = Inspection(left.data, 5)
    for i in range(4):
        hit = pair.measure((0, .85-.208*i, 2.55), (0, 0, -1), (.454, None, .022))
        near(hit.z, .325*(i+1))
    for sign in (-1, 1):
        bed = pair.measure((sign, .5, 2.55), (0, 0, -1), (1.90, .0985, .02))
        near(bed.z, 1.65)
        desk = pair.measure((sign, .5, 1.12), (0, 0, -1), (None, .60, .024))
        near(desk.z, .75)
    # Check camera locations and a continuous clear strip in world space.
    tris = 0
    for obj in (shell, balcony, left, right):
        mesh = obj.data
        tris += len(mesh.loop_triangles)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            bm.transform(obj.matrix_world)
            tree = BVHTree.FromBMesh(bm)
            for camera, *_ in VIEWS.values():
                assert tree.find_nearest(camera)[3] > .05
            if obj.data == left.data:
                assert min(abs(v.co.x) for v in bm.verts) > .86
            for x in (-.8, 0., .8):
                for z in (.12, 1.03, 1.94):
                    assert tree.ray_cast((x, -2.52, z), (0, 1, 0), 5.04)[0] is None
        finally:
            bm.free()
    print(f'Y38 · {tris:,} base triangles · 4 beds / 4 desks / 2 stair units · '
          'mesh, furniture contact, aisle and camera checks passed')


if __name__ == '__main__':
    main()
