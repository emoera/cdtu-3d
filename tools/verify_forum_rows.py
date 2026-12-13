"""Build the Y64 study without rendering. Check floor contact and seat labels.

blender -b --factory-startup --python-exit-code 1 -P tools/verify_forum_rows.py
"""
from argparse import Namespace
from math import hypot, sqrt
from pathlib import Path
import sys

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yibin_forum_study import assemble, setup, VIEWS
import yibin_forum_rows as seats


# Y64, 4719 x 3047, origin at the top left. By arc from front to back:
# (model column, u, v) of visible plates. Some numerals are lost in glare
# or partly hidden and are associated by their neighbours. The points
# informed the seat spacing, so these residuals are not an independent test.
REFERENCE = (
    ((2, 376, 2091), (4, 889, 2041), (7, 1858, 1926), (8, 2001, 1907),
     (9, 2133, 1886), (10, 2257, 1861), (11, 2357, 1844)),
    ((3, 547, 2115), (4, 836, 2088), (8, 2084, 1923), (9, 2223, 1898),
     (10, 2350, 1874), (11, 2467, 1853)),
    ((2, 36, 2209), (3, 410, 2172), (4, 752, 2140), (8, 1812, 1994),
     (9, 2349, 1917), (10, 2487, 1890), (11, 2608, 1866)),
    ((3, 233, 2264), (4, 650, 2215), (5, 1038, 2160), (6, 1348, 2120),
     (8, 1909, 2036), (9, 2125, 2001), (10, 2652, 1909)),
    ((3, 500, 2326), (7, 2042, 2096), (8, 2304, 2055), (9, 2528, 2016),
     (10, 3025, 1908), (11, 3153, 1881), (12, 3258, 1853)),
    ((2, 219, 2496), (3, 848, 2403), (5, 1834, 2237), (6, 2191, 2174),
     (7, 2510, 2115), (8, 2768, 2062), (9, 2990, 2016), (11, 3563, 1866)),
    ((1, 695, 2679), (2, 1440, 2541), (3, 2043, 2416), (4, 2506, 2302), (5, 2878, 2211),
     (6, 3174, 2133), (7, 3411, 2066), (8, 3593, 2010), (9, 3965, 1882)),
    ((1, 1465, 3013), (2, 2385, 2749), (3, 3049, 2558), (4, 3468, 2397),
     (5, 3788, 2272), (6, 4054, 2168), (7, 4237, 2088), (8, 4388, 2025)),
)


def measure(scene, camera, labels):
    w, h = VIEWS['robot'][-1]
    scene.render.resolution_x, scene.render.resolution_y = w, h
    f = camera.data.lens*w/camera.data.sensor_width
    cx, cy = w*(.5-camera.data.shift_x), h*.5+w*camera.data.shift_y

    def residual(point, u, v):
        p = world_to_camera_view(scene, camera, point)
        assert p.z > 0
        x, y = w*p.x, h*(1-p.y)
        # Apply the small radial term of fit_yibin_forum only to the
        # projected points. The Blender camera remains rectilinear.
        r2 = ((x-cx)**2+(y-cy)**2)/f**2
        s = 2/(1+sqrt(1-4*.0179693*r2))
        return hypot(x-u, y-v), hypot(cx+s*(x-cx)-u, cy+s*(y-cy)-v)

    pinhole, distances = zip(*(residual(labels[row, n], u, v)
                               for row, refs in enumerate(REFERENCE) for n, u, v in refs))
    print(f'Y64 · {len(distances)} plate centres on {len(REFERENCE)} visible arcs')
    for kind, errors in (('rectilinear', pinhole), ('with radial term', distances)):
        rms = sqrt(sum(e**2 for e in errors)/len(errors))
        print(f'  {kind} · RMS {rms:.2f} px · largest {max(errors):.2f} px')
    assert rms < 23. and max(distances) < 65.

    # The separate row badge guided its own placement. Do not include
    # this in the statistics for the 59 labels on the rear veneers.
    arm = scene.objects['Y64 · 07 · 中 · 扶手 01']
    assert arm[seats.INDEX] == 48+7
    badge, = [p for p in arm.data.polygons if arm.data.materials[p.material_index].name == seats.TAG]
    a, b = residual(arm.matrix_world @ badge.center, 3752, 2149)
    print(f'Y64 · row 7 side badge · rectilinear {a:.2f} px · with radial term {b:.2f} px')
    assert b < 10.


def check_padding(bm, mesh):
    """Find the four connected surfaces by finish and height, in local space."""
    sides = {seats.WOOD, seats.PLY, seats.RED}
    remaining = {f for f in bm.faces if mesh.materials[f.material_index].name in sides}
    points = [v.co.copy() for v in bm.verts]
    parts = {}
    while remaining:
        faces = [remaining.pop()]
        for face in faces:
            for edge in face.edges:
                for other in edge.link_faces:
                    if other in remaining:
                        remaining.remove(other)
                        faces.append(other)
        indices = [tuple(v.index for v in f.verts) for f in faces]
        kind = 'back' if max(points[i].z for poly in indices for i in poly) > .9 else 'pan'
        finish = 'foam' if mesh.materials[faces[0].material_index].name == seats.RED else 'shell'
        assert (kind, finish) not in parts
        parts[kind, finish] = BVHTree.FromPolygons(points, indices)
    foam, shell = (parts['back', key] for key in ('foam', 'shell'))
    assert not foam.overlap(shell), mesh.name
    for key in ('foam', 'shell'):
        pan = parts['pan', key]
        assert not foam.overlap(pan) and not shell.overlap(pan), mesh.name


def check(room):
    mesh_feet, plate, labels, profiles = {}, {}, {}, set()
    tier = room.objects['Y64 · 弧形阶梯']
    stage = room.objects['舞台与弧形台沿']
    floor = []
    for mesh in {o.data for row in room.children for o in row.objects} | {tier.data, stage.data}:
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges), mesh.name
            assert all(v.link_edges for v in bm.verts), mesh.name
            assert min(face.calc_area() for face in bm.faces) > 1.e-10, mesh.name
            if mesh in (tier.data, stage.data):
                floor.append(BVHTree.FromBMesh(bm))
            elif mesh['part'] == '扶手':
                mesh_feet[mesh] = [v.co.copy() for v in bm.verts if abs(v.co.z) < 1.e-5]
                assert len(mesh_feet[mesh]) >= 4
            else:
                check_padding(bm, mesh)
                profiles.add(tuple(round(v.co.z, 5) for v in bm.verts if v.co.z > 1.))
                face, = [f for f in bm.faces if mesh.materials[f.material_index].name == seats.TAG]
                plate[mesh] = face.calc_center_median()
                assert face.normal.y < -.95 and abs(plate[mesh].z-seats.PLATE_Z) < .003
        finally:
            bm.free()
    assert len(plate) == len(profiles) == seats.VARIANTS
    image = bpy.data.images['Y64 · 自绘排位字模']
    assert image.packed_file and list(image.size) == [1024, 1024]

    def floor_z(x, y):
        hits = [tree.ray_cast((x, y, 2.), (0., 0., -1.))[0] for tree in floor]
        return max(hit.z for hit in hits if hit is not None)

    feet = arms = 0
    inner, outer = 0., seats.HALF
    for row, counts in enumerate(seats.ROWS):
        group = room.children[f'Y64 · 第 {row+1:02d} 排']
        columns = []
        for bank, n in zip(('左', '中', '右'), counts):
            objects = [o for o in group.objects if f' · {bank} · ' in o.name]
            assert len(objects) == 2*n+1
            seen = set()
            for obj in objects:
                mesh = obj.data
                if mesh in mesh_feet:
                    arms += 1
                    for v in mesh_feet[mesh]:
                        p = obj.matrix_world @ v
                        assert abs(floor_z(p.x, p.y)-p.z) < .0001, (obj.name, p)
                        feet += 1
                else:
                    assert mesh not in seen
                    seen.add(mesh)
                    columns.append(obj[seats.INDEX])
                    labels[row, columns[-1]] = obj.matrix_world @ plate[mesh]
                xs = [abs((obj.matrix_world @ Vector(p)).x) for p in obj.bound_box]
                assert max(xs) < seats.HALF
                if bank == '中':
                    inner = max(inner, *xs)
                else:
                    outer = min(outer, *xs)
            assert len(seen) == n
        assert sorted(columns) == list(range(1, sum(counts)+1))
    assert arms == len(labels)+3*len(seats.ROWS)
    # A conservative straight corridor that stays clear of every bounding
    # box. Sample both edges of each lane over the entire stepped section.
    assert outer-inner > .7
    for x in (-outer, -inner, inner, outer):
        levels = []
        for i in range(282):
            z = floor_z(x, -3.65-i*.038)
            if not levels or abs(z-levels[-1]) > .001:
                levels.append(z)
        assert len(levels) == 1+len(seats.ROWS), levels
        assert abs(levels[0]-seats.WALK_Z) < .0001
        assert all(abs(z-seats.level(i)) < .0001 for i, z in enumerate(levels[1:]))
    print(f'Y64 · {len(plate)} chair meshes · {len(labels)} seats · {arms} arms · '
          f'{feet} floor contacts · {outer-inner:.3f} m common clear width')
    return labels


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    room = assemble(scene)
    camera = setup(scene, Namespace(threads=1, samples=1))['robot']
    measure(scene, camera, check(room))
