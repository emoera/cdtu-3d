"""Verify Y56 independently. Run in Blender without launching any render."""
from argparse import Namespace
from pathlib import Path
import sys

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yibin_lecture_study import assemble, setup, VIEWS
import yibin_lecture as hall


# Upper left origin, ordered TL/TR/BL/BR. Hand measurements of the outer
# frame in the two November 2020 pictures, not from the 2023 comparison.
REFERENCES = {
    'front': ((273, 141), (374, 141), (273, 205), (374, 205), (120, 173), (528, 172)),
    'back': ((351, 110), (469, 110), (352, 187), (468, 187), (165, 144), (654, 141)),
}


def markers(scene):
    # Use the screen surround and two front monitors from the actual mesh.
    dais = scene.objects['主席台与投影']
    shell = scene.objects['墙板、门窗与侧屏']
    frame = next(f for f in dais.data.polygons if f.normal.y < -.99 and
                 dais.data.materials[f.material_index].name == hall.METAL and
                 f.center.z < 3 and f.area > 7)
    points = [dais.matrix_world @ dais.data.vertices[i].co for i in frame.vertices]
    points.sort(key=lambda p: (-p.z, p.x))
    screens = [shell.matrix_world @ f.center for f in shell.data.polygons
               if shell.data.materials[f.material_index].name == hall.TV and
               f.normal.y < -.99 and f.center.y > -5 and f.area > 1.]
    assert len(points) == 4 and len(screens) == 2
    return points+sorted(screens, key=lambda p: p.x)


def check_projection(scene, shots):
    for key, measured in REFERENCES.items():
        w, h = VIEWS[key][-1]
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        cam = scene.camera = shots[key]
        errors = []
        for point, (u, v) in zip(markers(scene), measured):
            p = world_to_camera_view(scene, cam, point)
            assert p.z > 0.
            errors.append(((p.x*w-u)**2+((1.-p.y)*h-v)**2)**.5)
        print(key, 'landmark residuals in reference pixels', [round(x, 2) for x in errors])
        assert max(errors) < 6.


def inspect(room, shots):
    meshes = set()
    arms = seats = 0
    for obj in room.all_objects:
        assert obj.type == 'MESH'
        mesh = obj.data
        if mesh not in meshes:
            meshes.add(mesh)
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                assert all(e.is_manifold and e.is_contiguous for e in bm.edges), mesh.name
                assert min(f.calc_area() for f in bm.faces) > 1.e-10, mesh.name
                if mesh.name == '层级与踏步':
                    floor = BVHTree.FromBMesh(bm)
                if mesh.name == '扶手':
                    feet = [v.co.copy() for v in bm.verts if abs(v.co.z) < .0001]
                    assert len(feet) == 4
            finally:
                bm.free()
    for obj in room.all_objects:
        mesh = obj.data
        kind = mesh.get('part', mesh.name)
        if kind in ('座椅', '扶手', '首排条桌'):
            # Check the clear lanes between the front tables as well as the
            # tilted banks. Test individual planks for the batched tables.
            if mesh.name == '首排条桌':
                x_values = [(obj.matrix_world @ v.co).x for v in mesh.vertices]
            else:
                x_values = [(obj.matrix_world @ Vector(corner)).x for corner in obj.bound_box]
            stride = 8
            for i in range(0, len(x_values), stride):
                extent = x_values[i:i+stride]
                for sign in (-1, 1):
                    xs = [sign*x for x in extent]
                    assert max(xs) < 3.23 or min(xs) > 4.45, obj.name
        if kind == '座椅':
            seats += 1
        if mesh.name == '扶手':
            arms += 1
            for foot in feet:
                p = obj.matrix_world @ foot
                hit = floor.ray_cast((p.x, p.y, 2.), (0, 0, -1))[0]
                assert hit is not None and abs(hit.z-p.z) < .0001, (obj.name, p, hit)
        for cam in shots.values():
            local = obj.matrix_world.inverted() @ cam.location
            assert (obj.closest_point_on_mesh(local)[1]-local).length > .048, (cam.name, obj.name)
    # Measure both pot feet against the finished deck, including the edge
    # of each foot, and verify that the inactive displays are not luminous.
    dais = room.objects['主席台与投影']
    pots = room.objects['白盆绿植']
    bottom = min(v.co.z for v in pots.data.vertices)
    bases = [p for p in pots.data.polygons if p.normal.z < -.999 and abs(p.center.z-bottom) < 1.e-5]
    assert len(bases) == 2
    for base in bases:
        for idx in base.vertices:
            q = dais.matrix_world.inverted() @ (pots.matrix_world @ pots.data.vertices[idx].co)
            hit, p, _, _ = dais.ray_cast(q+Vector((0., 0., .04)), (0., 0., -1))
            assert hit and abs(q.z-p.z) < .0001
    for name in (hall.TV, hall.SCREEN, hall.LED):
        nodes = bpy.data.materials[name].node_tree.nodes
        shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        emission = shader.inputs['Emission Strength']
        assert not emission.is_linked and emission.default_value == 0.
    variants = {m for m in meshes if m.get('part') == '座椅'}
    assert len(variants) == hall.VARIANTS
    # Actual geometry differs around the crest, not just names or transforms.
    crests = {tuple(round(v.co.z, 5) for v in m.vertices if v.co.z > 1.) for m in variants}
    assert len(crests) == len(variants)
    for row in room.children:
        for key in ('中', '左', '右'):
            bank = [o.data for o in row.objects if f' · {key} · 座椅 ' in o.name]
            assert len(set(bank)) == len(bank), row.name
    for x in (-4.45, -3.23, 3.23, 4.45):
        steps = []
        for i in range(321):
            p = floor.ray_cast((x, -4.-i*.045, 2.), (0, 0, -1))[0]
            assert p is not None, (x, i)
            if not steps or abs(steps[-1]-p.z) > .002:
                steps.append(p.z)
        assert len(steps) == 13 and all(.12 < b-a < .125 for a, b in zip(steps, steps[1:])), steps
    blocks = [n for i in range(hall.ROWS) for _, _, n, _ in hall.blocks(i)]
    assert seats == sum(blocks) and arms == seats+len(blocks)
    tris = sum(len(o.data.loop_triangles) for o in room.all_objects)
    print(f'Y56 · {tris:,} instanced triangles · {len(variants)} profiles · 2 pots · 3 inactive display materials')
    print(f'Y56 · {seats} linked seats · {arms} shared/end arms · '
          f'{arms*4} floor contacts · 2 stepped aisles · {len(meshes)} unique meshes · 4 camera clearances')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    room = assemble(scene)
    shots = setup(scene, Namespace(threads=1, samples=1))
    check_projection(scene, shots)
    inspect(room, shots)
    assert not bpy.data.movieclips
    # This local, fully packed mask is the only permitted image in the
    # standalone room. The source photos are never copied onto the geometry.
    atlas, = (i for i in bpy.data.images if i.source == 'FILE')
    assert atlas.packed_file and atlas.packed_file.data == hall.tags.ATLAS.read_bytes()
    assert tuple(atlas.size) == (3264, 936)
    chairs = [o for o in room.all_objects if o.data.get('part') == '座椅']
    ids = {o[hall.tags.INDEX] for o in chairs}
    assert len(ids) == len(chairs) == 200
    assert ids == {r*17+c+1 for r in range(13) for c in range(17) if r < 6 or c >= 3}
    for mesh in {o.data for o in chairs}:
        plate, = (f for f in mesh.polygons if mesh.materials[f.material_index].name == hall.tags.TAG)
        assert plate.normal.y < -.90
        uvs = [mesh.uv_layers.active.data[k].uv for k in plate.loop_indices]
        for axis in (0, 1):
            assert abs(min(pair[axis] for pair in uvs)) < 1.e-5
            assert abs(max(pair[axis] for pair in uvs)-1.) < 1.e-5
    print('200 unique model labels · 11 fronts · packed atlas OK')


if __name__ == '__main__':
    main()
