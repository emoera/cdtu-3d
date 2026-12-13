"""Blender checks for the two canteens in isolation. No saved scene is opened.

    blender -b -t 1 --python-exit-code 1 -P tools/verify_yibin_refectory.py
"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from verify_yibin_facades import check_geometry
from yibin_inside import build_wing, camera_pose, check_interior

import campuskit


def verify(item, seed, lod):
    b = campuskit.Kit(item['name'], lod=lod)
    obj = build_wing(b, item, seed)
    bpy.context.view_layer.update()
    try:
        check_geometry(obj, item, lod)
        mesh = obj.data
        count = len(mesh.loop_triangles)
        mats = [m.name for m in mesh.materials]
        hall = any(name.startswith('room_dine_') for name in mats)
        assert hall == (lod < 2 and item['id']=='1280199186'), (item['name'], lod, mats)
        if hall:
            for window in (False, True):
                eye, _, _, floor = camera_pose(item, window)
                hit, p, _, _ = obj.ray_cast(eye, (0,0,-1), distance=2.)
                assert hit and abs(p.z-floor)<.002, ('floor', eye, p)
                hit, p, _, _ = obj.ray_cast(eye, (0,0,1), distance=3.)
                assert hit and p.z-floor > 3.1, ('soffit', eye, p)
            check_interior(obj, item, lod, floor)
        print(item['name'], 'LOD', lod, count, 'triangles', flush=True)
        return count
    finally:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(data)


def check_furniture(lod):
    """Probe both disconnected support pockets and the central load path."""
    from mathutils.bvhtree import BVHTree
    import yibin_refectory as hall

    def fresh():
        kit = campuskit.Kit(lod=lod)
        width = hall.opening(kit, 'canteen', 78, 65, 14, 3, (31, 23), True, 1.58)
        return hall._Hall(kit, width, 0., 19.42)

    fixtures = fresh()
    hall._columns(fixtures)
    hall._entrance(fixtures, 14/3-.072-hall.FLOOR)
    hall._service(fixtures)
    environment = BVHTree.FromPolygons(fixtures.b.v, fixtures.b.f)
    aisle = 100.
    feet = 0
    for side in (-1, 1):
        for col in hall.TABLE_X:
            previous = 0.
            for y in hall.TABLE_Y:
                x = side*col
                room = fresh()
                hall._table(room, x, y)
                mesh = BVHTree.FromPolygons(room.b.v, room.b.f)
                assert not mesh.overlap(environment), ('fittings', x, y, lod)
                vertices = room.b.v
                low = min(p[1] for p in vertices)
                high = max(p[1] for p in vertices)
                assert low > previous+.14 and high < 12.30, ('row envelope', x, y, low, high)
                previous = high
                aisle = min(aisle, x*side-max(abs(p[0]-x) for p in vertices))
                assert abs(min(p[2] for p in vertices)-hall.FLOOR) < 1e-5
                for dx in (-.653, .653):
                    for dy in (-1.035, 1.035):
                        hit = mesh.ray_cast((x+dx, y+dy, 0.), (0., 0., 1.))[0]
                        assert hit and abs(hit.z-hall.FLOOR)<1e-4, ('foot contact', x, y)
                        feet += 1
                # A horizontal ray between the paired seats should find just
                # one post at centre, with knee space at the former supports.
                for dx in (0., -.378, .378):
                    hit = mesh.ray_cast((x+dx, y-.46, hall.FLOOR+.53), (0., 1., 0.), .92)[0]
                    assert (hit is not None) == (dx == 0.), ('knees', x+dx, y)
    assert feet == 160 and aisle > 4.
    print('Dining groups clear · 160 floor contacts · 40 single posts · tables clear beyond 12.30 m')


def main():
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    canteens = {p['id']: (p, i+100) for i, p in enumerate(plan['buildings']) if p['kind']=='canteen'}
    for key in ('1280199186', 'S05'):
        counts = [verify(*canteens[key], lod) for lod in range(3)]
        assert counts[0] > counts[1] > counts[2] > 0, counts
    for lod in (0, 1):
        check_furniture(lod)


if __name__ == '__main__':
    main()
