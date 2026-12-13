"""Blender regression test for each wing in data/yibin/site.json.

    blender -b -t 2 --python-exit-code 1 -P tools/verify_yibin_facades.py

Only temporary meshes in the running process are created and removed. The
test never opens or writes a saved .blend. It tests each exterior in isolation.
"""
from collections import Counter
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
import yibin_training_site as training


def check_rooms(mesh, details, bvh):
    """Measure the first obstruction behind each front-facing glazing panel.

    A transparent shader alone would leave a nearly flush backing behind the
    panes. These probes also catch accidental removal of the interior geometry.
    """
    material = [m.name for m in mesh.materials]
    glazed = {i for i, name in enumerate(material) if name.startswith('glass_room') or name=='room_lobby_pane'}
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
    from yibin_lake_section import SILL, GLASS_CENTRE
    h += SILL
    pitch = w * .76 / 24
    base = h - .704
    up = (0., 0., 1.)
    for j in range(9):
        x = GLASS_CENTRE + (j - 9) * pitch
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
        x = GLASS_CENTRE + j * pitch
        y = (.622 if square else .708) * 9.7 - d / 2
        start = (x + .4, y, base - .014)
        p, _, ix, _ = bvh.ray_cast(start, (-1., 0., 0.), .4)
        assert p and abs(p.x - x - (.1465 if square else .241)) < .002, (j, p)
        mat = mesh.materials[mesh.polygons[ix].material_index].name
        assert mat == ('cdtuf_panel' if square else 'room_column'), (j, mat)


def check_lake_entry(mesh, details, bvh):
    """Check actual surfaces from the porch, not the nominal size in the list."""
    import yibin_lake_section as section
    _,d,h = details['size']
    def ray(x, t, z, direction, reach):
        p, _, ix, _ = bvh.ray_cast((x, -d/2-t, z), direction, reach)
        assert p is not None, ('missing lake surface', x, t, z)
        return p, mesh.materials[mesh.polygons[ix].material_index].name

    # Four points per exit, clear of the centre stile and grab handles.
    for centre in section.ENTRIES:
        for dx in (-.79,-.45,.45,.79):
            x = centre+dx
            for z in (2.31,5.02):
                p,m = ray(x,-1.,z,(0.,1.,0.),1.6)
                assert abs(p.y+d/2-2.08)<.032 and 'glass' in m, (x,p,m)
            p,_ = ray(x,-1.,2.31,(0.,0.,1.),4.)
            assert abs(p.z-5.58)<.01, ('porch soffit',p)
    # Both door thresholds are reached on the same plane, including the bridge
    # between the exits and the existing stair apron.
    for j in range(128):
        x = -26.6 + j*29./127
        p,_ = ray(x,-.68,2.71,(0.,0.,-1.),1.15)
        assert abs(p.z-1.70)<.004, ('threshold step',p)
    for j in range(43):
        x = -.92 + j*.295
        p,m = ray(x,1.033,13.3,(0.,0.,-1.),2.)
        assert abs(p.z-(section.SILL+h*.672))<.01, ('upper platform',p,m)
    beyond = bvh.ray_cast((12.1,-d/2-1.033,13.3),(0.,0.,-1.),2.)[0]
    assert beyond is None, ('upper platform overshoot',beyond)


def check_residence(mesh, details):
    """Count the main window panes on the two Y22 long fronts in the built mesh."""
    width, depth, height = details['size']
    expected = {'1280199189': 17, '1280199190': 18}.get(details['id'])
    materials = [m.name for m in mesh.materials]
    rows = Counter()
    for p in mesh.polygons:
        mat = materials[p.material_index]
        if mat in ('cdtuf_cloth', 'cdtuf_denim'):
            # The narrow awning seams on 190 share this material.
            assert p.area < .15, (details['name'], 'exterior laundry', p.center)
        if (expected and mat.startswith('glass') and p.normal.y > .999
                and p.area > 2 and 5 < p.center.z < height):
            rows[round(p.center.z, 2)] += 1
    # The 190 return shares the footprint ID but has no surveyed elevation.
    if expected and width > depth:
        assert sorted(rows.values()) == [expected] * 5, (details['name'], rows)


def check_geometry(obj, details, lod):
    mesh = obj.data
    assert not mesh.validate(verbose=True), (details, 'invalid faces')
    assert mesh.uv_layers.active, (details, 'missing UV')
    assert len(mesh.materials) > 0, (details, 'missing materials')
    assert all(math.isfinite(v) and v > 0 for v in obj.dimensions), details
    assert len(mesh.loop_triangles) > 0, details
    if details['kind'] == 'dorm':
        check_residence(mesh, details)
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
        check_lake_entry(mesh, details, bvh)
        if inspect:
            check_terrace(mesh, details, bvh)
        # Sample a clear route, off the seats and the railing uprights.
        from yibin_waterfront import STEPS, RISE, tread
        ys = [-24] + [-21 - tread(i)[0] for i in range(STEPS)] + [-42]
        heights = [elevation(-26.6, y) for y in ys]
        assert abs(heights[0] - 1.70) < .02, heights
        assert abs(heights[-1] + .99) < .02, heights
        for upper, lower in zip(heights[:STEPS], heights[1:STEPS+1]):
            assert abs(upper - lower - RISE) < .01, (upper, lower)
    return probes


def main():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    # The four Y48 wings have dedicated opening, stair and span tests
    # (verify_yibin_training.py and verify_yibin_training_hall.py).
    specialised = [row for row in plan['buildings'] if row['kind'] == 'training']
    assert len(specialised) == len(training.WINGS)
    assert {p['id'] for p in specialised} == set(training.WINGS)
    for p in specialised:
        x, y, width, depth, height, floors = training.WINGS[p['id']]
        assert math.dist(p['pose'][:2], training.world(x, y)) < .001
        assert abs(p['pose'][2] - training.YAW) < .001
        assert p['size'] == [width, depth, height] and p['floors'] == floors
    landmarks = {'library', 'gate', 'emblem', 'training'}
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
        assert count == len(plan['buildings']) - len(specialised) - 3
        if probes:
            print(f'LOD {lod} has >3 m clear depth on {deep} of {probes} facade probes')
        totals.append(triangles)
        print(f'LOD {lod} passed for {count} wings, {courts} courts, {triangles} triangles')
    assert totals[0] > totals[1] > totals[2] > 0, totals


if __name__ == '__main__':
    main()
