"""Blender regression test for each wing in data/yibin/site.json.

    blender -b -t 2 --python-exit-code 1 -P tools/verify_yibin_facades.py

Only temporary meshes in the running process are created and removed. The
test never opens or writes a saved .blend. It tests each exterior in isolation.
"""
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import yibin_facades


def check_geometry(obj, details):
    mesh = obj.data
    assert not mesh.validate(verbose=True), (details, 'invalid faces')
    assert mesh.uv_layers.active, (details, 'missing UV')
    assert len(mesh.materials) > 0, (details, 'missing materials')
    assert all(math.isfinite(v) and v > 0 for v in obj.dimensions), details
    assert len(mesh.loop_triangles) > 0, details
    if not (details['court'] or details['kind'] == 'activity'):
        return
    bvh = BVHTree.FromPolygons(
        [v.co[:] for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
    )

    def elevation(x, y):
        hit, _, _, _ = bvh.ray_cast((x, y, obj.dimensions.z + 10), (0, 0, -1))
        assert hit is not None, (details, 'gap', x, y)
        return hit.z

    if details['court']:
        dx, dy = (v * .28 for v in details['court'])
        for x in (-dx, 0., dx):
            for y in (-dy, 0., dy):
                h = elevation(x, y)
                assert 0 < h < .17, (details, 'obstructed courtyard', x, y, h)
    if details['kind'] == 'activity':
        # Sample a clear route, off the seats and the railing uprights.
        ys = [-24] + [-25 - .81 * (i + .5) for i in range(18)] + [-42]
        heights = [elevation(-27.8, y) for y in ys]
        assert abs(heights[0] - 1.70) < .02, heights
        assert abs(heights[-1] + .99) < .02, heights
        for upper, lower in zip(heights[:18], heights[1:19]):
            assert .13 < upper - lower < .17, (upper, lower)


def main():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    landmarks = {'library', 'gate', 'emblem'}
    totals = []
    for lod in range(3):
        triangles = count = courts = 0
        for j, item in enumerate(plan['buildings']):
            if item['kind'] in landmarks:
                continue
            assert item['kind'] in yibin_facades.KINDS, item
            b = campuskit.Kit(item['name'], lod=lod)
            yibin_facades.build(
                b, item['kind'], *item['size'], item['floors'],
                seed=100+j, entrance=item['entry'], courtyard=item['court']
            )
            obj = b.flush()
            try:
                check_geometry(obj, item)
                count += 1
                courts += int(bool(item['court']))
                triangles += len(obj.data.loop_triangles)
            finally:
                mesh = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)
        totals.append(triangles)
        print(f'LOD {lod} passed for {count} wings, {courts} courts, {triangles} triangles')
    assert totals[0] > totals[1] > totals[2] > 0, totals


if __name__ == '__main__':
    main()
