"""Isolated S08 geometry checks. Does not load or save a scene.

    blender -b -t 1 --python-exit-code 1 -P tools/verify_yibin_training_hall.py
"""
from math import isclose
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import campuskit
import yibin_training_hall as hall


class HallKit(campuskit.Kit):
    def __init__(self, lod):
        super().__init__('S08 test', lod=lod, uv=lod < 2)
        self.columns = []

    def box(self, center, size, mat, rot=0):
        if size[:2] == (.8, 1.) and size[2] > 8:
            self.columns.append(tuple(round(c, 3) for c in center[:2]))
        super().box(center, size, mat, rot)


def check(lod):
    b = HallKit(lod)
    hall.build(b)
    assert sorted(b.columns) == [(round(8.8*i, 3), y) for i in range(-5, 6)
                                 for y in (-33.75, -11.25, 11.25, 33.75)]
    obj = b.flush()
    mesh = obj.data
    assert not mesh.validate(verbose=True)
    assert not b.uv or mesh.uv_layers.active
    assert min(p.area for p in mesh.polygons) > 0
    vertices = [v.co[:] for v in mesh.vertices]
    for axis, (low, high) in enumerate(((-45.35, 45.35), (-34.341, 34.341), (-.16, 12.80))):
        values = [v[axis] for v in vertices]
        assert isclose(min(values), low, abs_tol=.001) and isclose(max(values), high, abs_tol=.001)
    tree = BVHTree.FromPolygons(vertices, [tuple(p.vertices) for p in mesh.polygons])

    def hit(origin, direction, distance=3.):
        pt, normal, index, _ = tree.ray_cast(origin, direction, distance)
        assert pt is not None, (lod, origin, direction, 'gap')
        mat = mesh.materials[mesh.polygons[index].material_index].name
        return pt, normal, mat

    for side in (-1, 1):
        def front(x, z):
            p, n, mat = hit((x, 36*side, z), (0, -side, 0))
            assert mat.startswith('glass') and n.y*side > .99, (lod, p, mat)

        for x in hall.SLOTS:
            for offset in (-.38, .38):
                front(x-44+offset, 1.95)
        for x in (30.7, 57.6535):
            front(x-44+.44, 1.95)
        if side < 0:
            for x in (1.75, 3.92, 5.87, 7.04):
                front(x-44, 1.95)
        for x in hall.X[:-1]:
            front(x+4., 6.53)
        for x in hall.X:
            pt, _, mat = hit((x, 36*side, -.06), (0, -side, 0))
            assert mat == 'room_skirt' and abs(pt.y) >= 34.30, (lod, pt, mat)
        for y in (-22.5, 0, 22.5):
            for sign in (-1, 1):
                for u in (4.7, 8.25):
                    pt, n, mat = hit((47*side, y+sign*u+.49, 2.), (-side, 0, 0))
                    assert mat.startswith('glass') and n.x*side > .99, (lod, pt, mat)
                for u in (2.75, 6.65):
                    pt, _, mat = hit((47*side, y+sign*u, 2.), (-side, 0, 0))
                    assert isclose(abs(pt.x), 45.35, abs_tol=.001), (lod, pt, mat)
                pt, _, mat = hit((47*side, y+sign*2.16, hall.FLOOR+3.10), (-side, 0, 0))
                assert mat == 'hall_shutter', (lod, pt, mat)
            # Floor-level passage for a load, clear across all ten bays.
            pt, _, mat = hit((-43*side, y, 2.5), (side, 0, 0), 90.)
            assert abs(pt.x) > 44 and mat == 'hall_shutter', (lod, pt, mat)

    for y in (-22.5, 0., 22.5):
        for x in (-37., -20., 3., 19., 35.):
            pt, _, mat = hit((x, y, 1.5), (0, 0, -1))
            assert isclose(pt.z, hall.FLOOR, abs_tol=.001) and mat == 'concrete'
        for x in (-44.24, -26.4, -8.8, 8.8, 26.4, 44.24):
            pt, _, mat = hit((x, y, 15.), (0, 0, -1))
            assert isclose(pt.z, 12.8, abs_tol=.001), (pt, mat)
        for i in range(-44, 45):
            for offset in (-10.3, -6., 3., 10.3):
                pt, n, mat = hit((i, y+offset, 15.), (0, 0, -1), 6.)
                assert n.z > .9 and pt.z > 9.6, (lod, pt, mat)
        for x in (-26.4, -8.8, 8.8, 26.4):
            _, _, mat = hit((x, y+5., 15.), (0, 0, -1), 6.)
            assert mat == 'hall_band'
    count = len(mesh.loop_triangles)
    print(f'S08 LOD {lod} | {len(b.columns)} columns | {count} triangles | geometry OK')
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return count


if __name__ == '__main__':
    detailed, medium, web = (check(lod) for lod in range(3))
    assert detailed > medium > web
