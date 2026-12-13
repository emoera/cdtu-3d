"""Check the standalone Y64 meshes, markers, lights and camera without rendering."""
from argparse import Namespace
from math import hypot
from pathlib import Path
import sys

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yibin_forum_study import VIEWS, assemble, hall, rows, setup, view

# Outer frame, clockwise from upper left, in the original photographs.
# See tools/fit_yibin_forum.py. Compare the editable meshes projected by
# Blender's undistorted camera directly to the picks, without post-warp.
REFERENCES = {
    'robot': ((960.97, 1064.60), (1990.37, 1155.37), (1984.58, 1606.97), (953.38, 1711.44)),
    'front': ((180.21, 157.51), (447.33, 159.61), (445.95, 277.35), (179.57, 274.70)),
}


def check_projection(scene, shots):
    panel = scene.objects['关闭的主屏和侧屏']
    frame, = (p for p in panel.data.polygons if p.area > 8. and p.normal.y < -.999 and
              panel.data.materials[p.material_index].name == hall.BLACK)
    corners = [panel.matrix_world @ panel.data.vertices[i].co for i in frame.vertices]
    corners.sort(key=lambda v: (-v.z, v.x))
    corners[2:] = corners[2:][::-1]

    def errors(points, measured):
        assert len(points) == len(measured)
        result = []
        for p, (u, v) in zip(points, measured):
            q = world_to_camera_view(scene, scene.camera, p)
            assert q.z > 0
            result.append(hypot(w*q.x-u, h*(1-q.y)-v))
        return result

    for key, expected in REFERENCES.items():
        w, h = VIEWS[key][-1]
        view(scene, shots, key, w)
        delta = errors(corners, expected)
        print(key, 'screen corner distances (native px)', [round(e, 2) for e in delta])
        assert max(delta) < (9. if key == 'robot' else 2.5)
        if key == 'robot':
            desk = scene.objects['主席台桌椅']
            top, = (p for p in desk.data.polygons if p.normal.z > .999 and p.area > 3.)
            pts = [desk.matrix_world @ desk.data.vertices[i].co for i in top.vertices]
            right = max(pts, key=lambda v: v.x-v.y)
            delta, = errors([right], [(2340, 1639)])
            print('held-out table top right (native px)', round(delta, 2))
            assert delta < 5.


def inspect(room, shots):
    meshes = {o.data for o in room.all_objects}
    for mesh in meshes:
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges), mesh.name
            assert min(f.calc_area() for f in bm.faces) > 1.e-10, mesh.name
        finally:
            bm.free()
    for obj in room.all_objects:
        assert obj.type == 'MESH'
        for cam in shots.values():
            p = obj.matrix_world.inverted() @ cam.location
            assert (obj.closest_point_on_mesh(p)[1]-p).length > .05, (cam.name, obj.name)
    assert len([m for m in meshes if m.get('part') == '座椅']) == rows.VARIANTS
    for mat in (hall.DISPLAY, hall.TV):
        nodes = bpy.data.materials[mat].node_tree.nodes
        p = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        socket = p.inputs['Emission Strength']
        assert not socket.is_linked and socket.default_value == 0.
    for index in range(4):
        obj = room.objects['弧形吊顶与灯带 %d' % (index+1)]
        assert hall.STRIP in obj.data.materials
    print(f'{len(meshes)} closed meshes, {len(shots)} clear cameras, 4 coves, 3 inactive screens')


def floor_contacts(room):
    deck = room.objects['舞台与弧形台沿']
    floor = room.objects['Y64 · 弧形阶梯']

    def top(x, y):
        values = []
        for obj in (deck, floor):
            p = obj.matrix_world.inverted() @ Vector((x, y, 2.))
            ok, hit, _, _ = obj.ray_cast(p, (0., 0., -1.))
            if ok:
                values.append((obj.matrix_world @ hit).z)
        return max(values)

    for j in range(-45, 46):
        x = j*.13
        y = -hall.arc(x, hall.STAGE_DEPTH, hall.APRON)
        assert abs(top(x, y+.02)) < .0001
        assert abs(top(x, y-.06)-rows.WALK_Z) < .0001
    # The new front tread has no chair feet ahead of it. Probe the
    # change of elevation on both sides of its curved edge independently.
    for j in range(-54, 55):
        x = j*.13
        r = rows.RADIUS-rows.FIRST_NOSE
        y = rows.RADIUS-rows.FIRST-(r*r-x*x)**.5
        assert abs(top(x, y+.05)-rows.WALK_Z) < .0001
        assert abs(top(x, y-.05)-rows.FLOOR_Z) < .0001
    print('Y66 · 109 cross-sections of front step', rows.FLOOR_Z-rows.WALK_Z)
    for side in (-1, 1):
        x = side*(hall.WING-.46)
        y = -hall.arc(x, hall.STAGE_DEPTH, hall.APRON)
        profile = [top(x, y-.26*i+.13) for i in range(4)]
        assert all(abs(z-i*rows.WALK_Z/3.) < .0001 for i, z in enumerate(profile)), profile
    for name in ('主席台桌椅', '讲台'):
        obj = room.objects[name]
        bottom = [obj.matrix_world @ v.co for v in obj.data.vertices if v.co.z < .001]
        assert bottom
        assert all(abs(p.z-top(p.x, p.y)) < .0001 for p in bottom), name
    chairs = arms = 0
    assert len(room.children) == len(rows.ROWS)
    for i, group in enumerate(room.children):
        seats = [o for o in group.objects if o.data.get('part') == '座椅']
        assert sorted(o[rows.INDEX] for o in seats) == list(range(1, sum(rows.ROWS[i])+1))
        chairs += len(seats)
        for obj in group.objects:
            if obj.data.get('part') != '扶手':
                continue
            arms += 1
            feet = [obj.matrix_world @ v.co for v in obj.data.vertices if abs(v.co.z) < .0001]
            assert feet
            for p in feet:
                assert abs(p.z-top(p.x, p.y)) < .0001, (obj.name, p)
    assert arms == chairs+len(rows.ROWS)*3
    print(f'{chairs} linked seats, {arms} supports, {len(rows.ROWS)} curved rows, stage trim and floor contacts OK')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    room = assemble(scene)
    shots = setup(scene, Namespace(threads=1, samples=1))
    check_projection(scene, shots)
    inspect(room, shots)
    floor_contacts(room)
    assert not bpy.data.movieclips and not bpy.data.libraries
    atlas, = (img for img in bpy.data.images if img.source in ('FILE', 'GENERATED'))
    assert atlas.name == 'Y64 · 自绘排位字模' and atlas.packed_file
    print('Y64 packed procedural number atlas OK')


if __name__ == '__main__':
    main()
