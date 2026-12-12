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


def main():
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    canteens = {p['id']: (p, i+100) for i, p in enumerate(plan['buildings']) if p['kind']=='canteen'}
    for key in ('1280199186', 'S05'):
        counts = [verify(*canteens[key], lod) for lod in range(3)]
        assert counts[0] > counts[1] > counts[2] > 0, counts


if __name__ == '__main__':
    main()
