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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import yibin_facades


def check_rooms(mesh, details, bvh):
    """Measure the first obstruction behind each front-facing glazing panel.

    A transparent shader alone would leave a nearly flush backing behind the
    panes. These probes also catch accidental removal of the interior geometry.
    """
    material = [m.name for m in mesh.materials]
    glazed = {i for i, name in enumerate(material) if name.startswith('glass_room')}
    assert len(glazed) >= 3, (details['name'], 'glazing variation')
    assert 'room_timber' in material and 'room_chair' in material, details['name']
    if details['kind'] in ('tongbo', 'pengbo', 'waterside'):
        assert 'room_chalk' in material, details['name']
    probes = deep = furniture = 0
    for p in mesh.polygons:
        # Local -Y is the nominal street facade. A slanting vent may have a
        # deliberately empty space immediately behind it, so test fixed lights.
        if p.material_index not in glazed or p.normal.y > -.997:
            continue
        probes += 1
        start = p.center + Vector((0, .002, 0))
        _, _, ix, distance = bvh.ray_cast(start, (0, 1, 0), 12)
        if ix is not None and distance > 3:
            deep += 1
            if material[mesh.polygons[ix].material_index] in {
                'room_chalk', 'room_chair', 'room_pinboard', 'room_timber',
            }:
                furniture += 1
    assert probes > 8 and deep > .25 * probes, (details['name'], probes, deep)
    assert furniture, (details['name'], 'no visible fit-out')
    return probes, deep


def check_terrace(mesh, details, bvh):
    """Test the eight clear bays in the Y03 site plan and their supports."""
    w, d, h = details['size']
    pitch = w * .76 / 24
    base = h - .704
    up = (0., 0., 1.)
    for j in range(9):
        x = (j - 9) * pitch
        for depth in (3.92, 4.50, 5.10, 5.76, 6.17, 6.93, 7.44, 7.97):
            y = depth - d / 2
            p = bvh.ray_cast((x, y, h - 1.4), up)[0]
            assert p and abs(p.z - base) < .011, ('missing beam', j, depth, p)
            if j < 8:
                p = bvh.ray_cast((x + .5 * pitch, y, h - 1.4), up)[0]
                assert p is None, ('covered terrace', j, depth, p)

    # Probe across the three round piers and two square posts immediately
    # below the soffit. A roof gap must never leave their heads in the sky.
    for j in (-9, -6, -3, -5, -1):
        square = j in (-5, -1)
        x = j * pitch
        y = (.622 if square else .708) * 9.7 - d / 2
        start = (x + .4, y, base - .014)
        p, _, ix, _ = bvh.ray_cast(start, (-1., 0., 0.), .4)
        assert p and abs(p.x - x - (.1465 if square else .241)) < .002, (j, p)
        mat = mesh.materials[mesh.polygons[ix].material_index].name
        assert mat == ('cdtuf_panel' if square else 'room_column'), (j, mat)


def check_geometry(obj, details, lod):
    mesh = obj.data
    assert not mesh.validate(verbose=True), (details, 'invalid faces')
    assert mesh.uv_layers.active, (details, 'missing UV')
    assert len(mesh.materials) > 0, (details, 'missing materials')
    assert all(math.isfinite(v) and v > 0 for v in obj.dimensions), details
    assert len(mesh.loop_triangles) > 0, details
    inspect = lod < 2 and details['kind'] in {
        'tongbo', 'pengbo', 'bridge', 'waterside', 'activity'
    }
    if not (details['court'] or details['kind'] == 'activity' or inspect):
        return 0, 0
    bvh = BVHTree.FromPolygons(
        [v.co[:] for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
    )

    probes = check_rooms(mesh, details, bvh) if inspect else (0, 0)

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
        if inspect:
            check_terrace(mesh, details, bvh)
        # Sample a clear route, off the seats and the railing uprights.
        from yibin_waterfront import STEPS, RISE, tread
        ys = [-24] + [-21 - tread(i)[0] for i in range(STEPS)] + [-42]
        heights = [elevation(-27.8, y) for y in ys]
        assert abs(heights[0] - 1.70) < .02, heights
        assert abs(heights[-1] + .99) < .02, heights
        for upper, lower in zip(heights[:STEPS], heights[1:STEPS+1]):
            assert abs(upper - lower - RISE) < .01, (upper, lower)
    return probes


def main():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    landmarks = {'library', 'gate', 'emblem'}
    totals = []
    for lod in range(3):
        triangles = count = courts = probes = deep = 0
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
                tested, clear = check_geometry(obj, item, lod)
                probes += tested
                deep += clear
                count += 1
                courts += int(bool(item['court']))
                triangles += len(obj.data.loop_triangles)
            finally:
                mesh = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)
        if probes:
            print(f'LOD {lod} has >3 m clear depth on {deep} of {probes} facade probes')
        totals.append(triangles)
        print(f'LOD {lod} passed for {count} wings, {courts} courts, {triangles} triangles')
    assert totals[0] > totals[1] > totals[2] > 0, totals


if __name__ == '__main__':
    main()
