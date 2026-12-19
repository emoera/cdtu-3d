"""Verify S05 on the actual two-storey mesh, with optional Cycles stills.

    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/verify_s05_fitout.py
    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/verify_s05_fitout.py -- --check-web
    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/verify_s05_fitout.py -- --render /tmp/s05

No saved scene, reference photographs or external services are used.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools')]

import campuskit
import yibin_facades
import yibin_s05_service as service
from verify_yibin_interiors_ext import _place_camera, _setup_lighting

PRINTS = {service.PLATES: 132, service.LCD: 16, 'ybi_s05_wayfinding': 48}


def check_chair(lod):
    """The handhold stays open from either side of the table."""
    for side in (-1, 1):
        kit = campuskit.Kit('S05 chair', lod=lod, uv=False)
        service._chair(kit, 0., 0., 0., side, 0., 'ybi_s05_seat')
        chair = BVHTree.FromPolygons(kit.v, kit.f)
        for x in (-.045, .0, .045):
            hit = chair.ray_cast((x, 0., .745), (0, side, 0), .3)[0]
            assert hit is None, ('blocked handhold', lod, side, x)
        for x, z in ((-.075, .745), (.075, .745), (.0, .789), (.0, .69)):
            hit = chair.ray_cast((x, 0., z), (0, side, 0), .3)[0]
            assert hit is not None, ('missing backrest', lod, side, x, z)
        mesh = bmesh.new()
        try:
            mesh.from_mesh(kit.flush().data)
            assert all(e.is_manifold and e.is_contiguous for e in mesh.edges)
            assert mesh.calc_volume(signed=True) > .005
        finally:
            mesh.free()


def check_reader(lod):
    """Check winding, contact height and enclosure of the payment unit."""
    kit = campuskit.Kit('S05 reader', lod=lod, uv=False)
    service._reader(kit, 0., 0., 0.)
    assert abs(min(v[2] for v in kit.v)) < 1.e-6
    assert max(v[2] for v in kit.v) < .21
    data = kit.flush().data
    if lod == 2:
        return  # Single textured face over the simplified housing.
    mesh = bmesh.new()
    try:
        mesh.from_mesh(data)
        assert all(e.is_manifold and e.is_contiguous for e in mesh.edges)
        assert mesh.calc_volume(signed=True) > .0015
    finally:
        mesh.free()


def check_prints(obj, lod):
    data = obj.data
    mats = {data.materials.find(name): name for name in PRINTS}
    assert -1 not in mats
    uv = data.uv_layers['UVMap'].data
    found = Counter()
    for index in mats:
        nodes = data.materials[index].node_tree.nodes
        images = [n.image for n in nodes if n.type == 'TEX_IMAGE']
        assert len(images) == 1 and images[0].packed_file
        shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        assert shader.inputs['Emission Color'].is_linked
        assert shader.inputs['Emission Strength'].default_value > .5
    for face in data.polygons:
        if face.material_index not in mats:
            continue
        name = mats[face.material_index]
        found[name] += 1
        coords = [uv[i].uv for i in face.loop_indices]
        assert all(.0 < t < 1. for pair in coords for t in pair)
        # Both the moulded reader opening and the flat menu graphics are
        # mapped left-to-right and bottom-to-top from a customer's position.
        for i, j in ((0, 0), (2, 1)):
            up = sum((data.vertices[k].co[i]-face.center[i])*(pair[j]-.5)
                     for k, pair in zip(face.vertices, coords))
            assert up > .000001, ('reversed print', name, face.index)
        if name == service.LCD:
            assert face.normal.z > .78 and face.normal.y < -.58
        elif name == service.PLATES:
            assert face.normal.y < -.95 and -.24 < face.normal.z < -.09
        else:
            assert face.normal.y < -.999
            # The small notices stand just clear of a real pane.
            if face.area < .1:
                ok, point, _, i = obj.ray_cast(
                    face.center + Vector((0., .0001, 0.)), (0., 1., 0.), distance=.0015)
                backing = 'ybi_vitrine_glass' if lod == 2 else service.GUARD
                assert ok and data.materials[data.polygons[i].material_index].name == backing
                assert abs(point.y-face.center.y-(.001 if lod == 2 else .0005)) < .000005
    assert found == PRINTS, found


def check_web():
    """Inspect UVs and embedded atlas references after GLB compaction."""
    import web_export
    with TemporaryDirectory(prefix='s05-fitout-') as temp:
        path = Path(temp) / 'S05.glb'
        web_export.export(path)
        doc = web_export._read_manifest(path)
    found = Counter()
    images = set()
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            mat = doc['materials'][prim['material']]
            name = mat['name']
            if name not in PRINTS:
                continue
            assert 'TEXCOORD_0' in prim['attributes']
            found[name] += doc['accessors'][prim['indices']]['count'] // 6
            # The exporter can use different samplers for the same image.
            rgb = mat['pbrMetallicRoughness']['baseColorTexture']['index']
            light = mat['emissiveTexture']['index']
            image = doc['textures'][rgb]['source']
            assert doc['textures'][light]['source'] == image
            assert 'bufferView' in doc['images'][image]
            images.add(image)
    assert found == PRINTS and len(images) == 2, (found, images)
    print('Web atlas checks passed for all', sum(found.values()), 'printed faces')


def check_contacts(data, lod):
    """Count table tops and seat pans independently of the feet. Cast a
    short ray against the real floor below each individual bearing face.
    """
    floor = data.materials.find('ybi_floor_tile_s05')
    plates = [p for p in data.polygons if p.material_index == floor and p.normal.z > .99]
    points, faces = [], []
    for tile in plates:
        start = len(points)
        points.extend(data.vertices[v].co[:] for v in tile.vertices)
        faces.append(tuple(range(start, len(points))))
    floor_mesh = BVHTree.FromPolygons(points, faces)
    seats = {data.materials.find(key) for key in ('ybi_s05_seat', 'ybi_s05_seat_warm')}
    pad = data.materials.find(service.TUBE if lod == 2 else service.SEAL)
    top = data.materials.find(service.WHITE)
    expected = Counter()
    found = Counter()
    for p in data.polygons:
        key = p.material_index
        if key not in seats and key != pad and key != top:
            continue
        centre = p.center
        level = int(centre.z > 4.65)
        if key == top and p.normal.z > .99 and .81 < p.area < 1.4:
            expected[level, 'tables'] += 4
        elif key in seats and p.normal.z > .99 and p.area > .05:
            expected[level, 'chairs'] += 4
        elif key == pad and p.normal.z < -.999 and p.area < .003:
            if abs(centre.z - (.10+4.6*level)) > .025:
                continue
            hit = floor_mesh.ray_cast(centre + Vector((0, 0, .035)), (0, 0, -1), .07)[0]
            assert hit and abs(hit.z-centre.z) < .000004, ('foot', lod, centre, hit)
            found[level, 'tables' if p.area > .001 else 'chairs'] += 1
    assert len(expected) == 4 and found == expected, (lod, expected, found)
    return sum(found.values())


def check_service(obj, lod):
    def probe(origin, direction, limit, name):
        ok, hit, _, i = obj.ray_cast(origin, direction, distance=limit)
        assert ok, ('miss', lod, origin, direction)
        actual = obj.data.materials[obj.data.polygons[i].material_index].name
        assert actual == name, (lod, origin, hit, actual, name)
        return hit

    width, step = 8.28, 1.564
    for z in (.10, 4.70):
        # The lateral queue and the centre of each serving aperture stay clear.
        for y in (10.47, 11.05, 11.67):
            for h in (.08, 1.57, 2.08):
                assert not obj.ray_cast((-32., y, z+h), (1., 0., 0.), distance=64.)[0]
        for bay in range(8):
            x = (bay-3.5)*width
            for dx in (-.43, .0, .43):
                for h in (.985, 1.195, 1.282):
                    assert not obj.ray_cast((x+dx, 11.9, z+h), (0, 1, 0), distance=.535)[0]
            ledge = probe((x, 12.225, z+1.15), (0, 0, -1), .3,
                          service.WHITE if lod == 2 else service.STONE)
            assert abs(ledge.z-z-.954) < .000004
            probe((x-width*.31, 12.281, z+1.28), (0, 0, -1), .28, service.LCD)
            for j in range(5):
                u = x+(j-2)*step
                mat = 'ybi_vitrine_glass' if lod == 2 else service.GUARD
                front = probe((u, 12.21, z+1.55), (0, 1, 0), .24, mat)
                back = probe((u, 12.48, z+1.55), (0, -1, 0), .24, mat)
                assert abs((back.y-front.y)-(.0 if lod == 2 else .010)) < .000004
                probe((u, 12.21, z+1.311), (0, 1, 0), .24,
                      service.TUBE if lod == 2 else service.INOX)
                if not lod:
                    for side in (-1, 1):
                        probe((u+side*(step/2-.050), 12.21, z+1.456),
                              (0, 1, 0), .24, service.INOX)


def render(scene, out):
    import _cycles
    _setup_lighting(scene)
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 4
    scene.view_settings.exposure = 1.13
    out.mkdir(exist_ok=True, parents=True)
    shots = (
        ('aisle', (5.11, 9.35, 1.685), (-8.5, 10.81, 1.825), 21),
        ('chairs', (20.42, 6.33, 1.49), (18, 4.88, .835), 29),
        ('reader', (2.061, 11.44, 1.468), (1.514, 12.336, 1.217), 45),
        ('frontal', (3.411, 9.967, 1.587), (4.117, 12.315, 1.835), 24),
    )
    for name, eye, target, lens in shots:
        _place_camera(scene, name, eye, target, lens)
        scene.render.filepath = str(out / (name+'.png'))
        bpy.ops.render.render(write_still=True)


def main():
    args = argparse.ArgumentParser()
    args.add_argument('--render', type=Path)
    args.add_argument('--check-web', action='store_true')
    opts = args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    item = next(b for b in plan['buildings'] if b['id'] == 'S05')
    totals = []
    for lod in (2, 1, 0):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        campuskit.base_palette()
        kit = campuskit.Kit('S05', lod=lod, uv=lod < 2)
        yibin_facades.build(kit, item['kind'], *item['size'], item['floors'], seed=105,
                            entrance=item['entry'], courtyard=item['court'])
        obj = kit.flush()
        bpy.context.view_layer.update()
        assert not obj.data.validate(verbose=True)
        totals.append(len(obj.data.loop_triangles))
        contacts = check_contacts(obj.data, lod)
        check_service(obj, lod)
        check_prints(obj, lod)
        print('S05 LOD', lod, totals[-1], 'triangles,', contacts,
              'floor contacts, 16 counters, 80 panes, 22 displays', flush=True)
        # Keep isolated samples out of the rendered scene.
        if lod == 2 and opts.check_web:
            check_web()
        if not lod and opts.render:
            render(bpy.context.scene, opts.render)
        check_reader(lod)
        check_chair(lod)
    assert totals[0] < totals[1] < totals[2], totals
    assert totals[0] < 57000, ('web budget', totals[0])


if __name__ == '__main__':
    main()
