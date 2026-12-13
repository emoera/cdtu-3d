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


def check_artwork(obj):
    """Inspect faces on the completed Blender object, including custom UVs."""
    from collections import Counter
    import yibin_dining_panels as panels
    data = obj.data
    mat = data.materials.find(panels.PAPER)
    layer = data.uv_layers['UVMap'].data
    assert mat >= 0 and any(n.type=='TEX_IMAGE' and n.image and n.image.packed_file and
                            tuple(n.image.size)==(1024, 1536)
                            for n in data.materials[mat].node_tree.nodes)
    orientation = Counter()
    for face in data.polygons:
        if face.material_index != mat:
            continue
        axis = tuple(round(c) for c in face.normal)
        orientation[axis] += 1
        pos = [data.vertices[v].co for v in face.vertices]
        uv = [layer[k].uv for k in face.loop_indices]
        assert len(uv) == 4 and all(0 < v < 1 for p in uv for v in p)
        assert uv[0].x < uv[1].x and uv[0].y < uv[3].y
        # The upper edge of every vertical print points upwards. Check
        # attachment at all corners too, including the rounded tabletops.
        if not axis[2]:
            assert pos[3].z > pos[0].z + .59
        for v in pos:
            v = v.lerp(face.center, .015)
            p = v - .0002*face.normal
            hit, base, _, i = obj.ray_cast(p, -face.normal, distance=.0015)
            assert hit and i!=face.index, ('backing', v, face.index)
            gap = (v-base).length
            assert abs(gap-(.00055 if axis[2] else .001))<.00002, ('gap', v, gap)
    assert orientation == {(0,0,1):38, (1,0,0):8, (-1,0,0):8, (0,1,0):8, (0,-1,0):8}
    print('32 posters and 38 table strips: 280 corner contacts and 70 UV windings')


def check_counter(obj):
    """All three warm frames per bay and every blue reader share one packed atlas."""
    from yibin_counter import ATLAS, SIZE
    mesh = obj.data
    layer = mesh.uv_layers['UVMap'].data
    for name, count, variants in [('room_dine_lcd', 6, 1), ('room_dine_plates', 36, 36)]:
        idx = mesh.materials.find(name)
        assert idx >= 0
        pictures = [n.image for n in mesh.materials[idx].node_tree.nodes if n.type == 'TEX_IMAGE']
        assert len(pictures) == 1 and pictures[0].packed_file
        assert tuple(pictures[0].size) == SIZE and pictures[0].name == ATLAS.name
        panels = [p for p in mesh.polygons if p.material_index == idx]
        assert len(panels) == count
        cells = set()
        for panel in panels:
            uv = [layer[i].uv for i in panel.loop_indices]
            assert all(0 < v < 1 for point in uv for v in point)
            cells.add(tuple(round(min(p[j] for p in uv), 5) for j in (0, 1)))
            if count == 36:
                assert panel.normal.y < -.99 and uv[0].x < uv[1].x and uv[0].y < uv[3].y
            else:
                assert panel.normal.z > .98 and panel.normal.y < -.16
        assert len(cells) == variants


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
            check_artwork(obj)
            check_counter(obj)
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


def check_vessels():
    """Check turned vessels and pressed tray support on the detailed mesh."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    import yibin_refectory as hall

    def fresh():
        return hall._Hall(campuskit.Kit(lod=0), 29., 0., 19.42)

    def tree(room):
        return BVHTree.FromPolygons(room.b.v, room.b.f)

    hall._palette(fresh().b)
    for make, floor, height in ((hall._bowl, .756, .068), (hall._bowl, .954, .068),
                                (hall._tray, .954, .034), (hall._pail, .91+.043/2, .2375)):
        item = fresh()
        make(item, 0., 0., floor)
        zs = [p[2]-hall.FLOOR for p in item.b.v]
        assert abs(min(zs)-floor) < 1e-6 and abs(max(zs)-floor-height) < 1e-6
        if make == hall._bowl:
            lower = tree(item)
            hit, _, _, _ = lower.ray_cast((.035, 0., 2.), (0., 0., -1.), 2.)
            assert hit and abs(hit.z-hall.FLOOR-floor-.016) < 1e-6
            for i in (1, 2, 3):
                above = fresh()
                make(above, 0., 0., floor+i*.016+.00001)  # 10 µm contact tolerance
                assert not lower.overlap(tree(above))
        if make == hall._tray:
            lower = tree(item)
            for gap in (-.00001, .00001):
                above = fresh()
                make(above, 0., 0., floor+.014+gap)
                assert bool(lower.overlap(tree(above))) == (gap < 0.)
        obj = item.b.flush()
        mesh = obj.data
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(face.use_smooth for face in mesh.polygons)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            assert all(v.is_manifold for v in bm.verts)
            assert bm.calc_volume(signed=True) > 0
        finally:
            bm.free()
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
    print('Closed vessels, 16 mm bowls, 14 mm trays and contact heights passed')


def check_hatch(lod):
    from mathutils.bvhtree import BVHTree
    from collections import Counter
    from unittest.mock import patch
    import yibin_refectory as hall
    import yibin_hatch as line

    def fresh():
        b = campuskit.Kit(lod=lod)
        width = hall.opening(b, "canteen", 78, 65, 14, 3, (31, 23), True, 1.58)
        return hall._Hall(b, width, -65 / 2 + 1.58, -23 / 2)

    def tree(room, lift=0.0):
        vertices = [(x, y, z + lift) for x, y, z in room.b.v]
        return BVHTree.FromPolygons(vertices, room.b.f)

    def capture(fn, name):
        def route(r, *args, **kwargs):
            piece = fresh()
            fn(piece, *args, **kwargs)
            # Trays and readers go through _yaw, with their final orientation.
            identity = args[0].__name__ if name == "yaw" else name
            pieces.append((identity, piece))

        return route

    pieces = []
    frame = fresh()
    hall._palette(frame.b)
    with (
        patch.object(line, "_yaw", capture(line._yaw, "yaw")),
        patch.object(hall, "_pail", capture(hall._pail, "_pail")),
        patch.object(hall, "_bowl", capture(hall._bowl, "_bowl")),
    ):
        hall._service(frame)
    expected = Counter(_terminal=6)
    if not lod:
        expected.update(_tray=12, _pail=24, _bowl=4)
    assert Counter(tag for tag, r in pieces) == expected
    world = tree(frame)
    if not lod:
        # Worktop and underside of the prep shelf. Test each upright close
        # to each end, and check that it does not continue above the shelf.
        for i in range(-6, 6):
            for side in (-1, 1):
                x = (i + 0.5) * 1.93 + side * 0.87
                for direction in (-1, 1):
                    end = world.ray_cast(frame.pt(x, 17.08, 1.2), (0, 0, direction), 0.4)[0]
                    assert end is not None
                    pos = (x, frame.front + 17.08, end.z - direction * 0.00001)
                    rod = world.ray_cast(pos, (0, 1, 0), 0.04)[0]
                    assert rod and abs(rod.y - frame.front - 17.091) < 0.000004
                assert not world.ray_cast(frame.pt(x, 17.08, 1.626), (0, 1, 0), 0.04)[0]
        print("24 prep uprights meet the counter and shelf")
    seen = []
    stacked = 0
    supports = 0
    # The tray lip carries the next tray. Shift the upper item by ±10 µm to
    # distinguish a true contact from a gap or any intersection.
    for name, piece in pieces:
        raw = tree(piece)
        lifted = tree(piece, 0.00001)
        assert not lifted.overlap(world), (name, "frame")
        level = min(z for x, y, z in piece.b.v)
        assert not any(lifted.overlap(placed) for _, placed in seen), (name, "overlap")
        if level > hall.FLOOR + 0.95401:
            assert name == "_tray"
            lower = tree(piece, -0.00001)
            assert sum(bool(lower.overlap(mesh)) for other, mesh in seen if other == "_tray") == 1
            stacked += 1
        else:
            for x, y, z in piece.b.v:
                if z > level + 0.000001:
                    continue
                hit = world.ray_cast((x, y, z + 0.001), (0, 0, -1), 0.002)[0]
                assert hit and abs(hit.z - z) < 0.000004, (name, "unsupported", x, y, z)
                supports += 1
        seen.append((name, raw))
    assert stacked == (0 if lod else 6)
    print(
        "Fitted service checks:", expected, "stacked trays", stacked, "foot points", supports, flush=True
    )


def main():
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    campuskit.base_palette()
    canteens = {p['id']: (p, i+100) for i, p in enumerate(plan['buildings']) if p['kind']=='canteen'}
    for key in ('1280199186', 'S05'):
        counts = [verify(*canteens[key], lod) for lod in range(3)]
        assert counts[0] > counts[1] > counts[2] > 0, counts
    for lod in (0, 1):
        check_furniture(lod)
        check_hatch(lod)
    check_vessels()


if __name__ == '__main__':
    main()
