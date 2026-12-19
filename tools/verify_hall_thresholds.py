"""Check the complete five entrance assemblies in Blender at all three LODs.

blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/verify_hall_thresholds.py
"""
from argparse import ArgumentParser
from itertools import product
from math import ceil, cos, radians, sin, tau
from pathlib import Path
import json
import sys

import bpy
from mathutils import Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import pidu_facades
import pidu_sports
import yibin_facades

# Independent travel profiles (local metres). Each pair is the beginning
# and height of one tread or finish. The last ordinate is inside the hall.
# Small differences between the rotunda's radial chords are probed separately.
DOME, HALL, DINING, OFFICE, ROUND = '1304965480', '770603785', '770603817', '1280199191', 'S15'
PROFILES = {
    DOME: ([(-24.60, .042), (-23., .072), (-1.6, .074)], 0., (-22.64, -19.05)),
    HALL: ([(-61.+i*.37+(1.4 if i>=12 else 0.), (i+1)*.15) for i in range(24)]
           + [(-46.50, 3.64)], -43., (-48.02,)),
    DINING: ([(-25.22, .06), (-24.82, .12)], -6.40, (-22.95,)),
    OFFICE: ([(-23.921, .04), (-23.561, .08), (-23.201, .12),
              (-19.011, .131), (-18.861, .136)], -14., (-22.011, -19.881)),
    ROUND: ([(-10.0, .04), (-9.723, .08), (-9.323, .12), (-4.26, .132)], -3.50, (-7.7315,)),
}
HALF, HEIGHT = .90, 2.30


def build(plan, key, lod):
    b = campuskit.Kit(key, lod=lod, uv=lod < 2)
    if key == DOME:
        pidu_sports.build(b, key)
    else:
        index, part = next((i, p) for i, p in enumerate(plan['buildings']) if p['id'] == key)
        facade = yibin_facades if key in (OFFICE, ROUND) else pidu_facades
        facade.build(b, part['kind'], *part['size'], part['floors'], seed=100 + index,
                     entrance=part['entry'], courtyard=part['court'])
    obj = b.flush()
    if key == DOME:
        # Undo the actual sports registration after building the full facility.
        obj.data.transform(Matrix.Translation((14., 0., 0.)) @ Matrix.Rotation(radians(-58.564), 4, 'Z'))
    obj.data.update()
    assert not obj.data.validate(verbose=True), (key, lod, 'invalid mesh')
    return obj


def exported_neighbourhood(data, gltf, views, plan, key):
    """Read actual GLB triangles near the route, regardless of which node owns them."""
    from check_glb import transform

    # Transform glTF (X, Z, -Y) back to the surveyed building frame. Using
    # the plan instead of a mesh's own inverse also tests its registration.
    if key == DOME:
        _, x, y = next(row for row in plan['sports'] if str(row[0]) == key)
        z, yaw, dx = .012, 58.564, 14.
        lower, upper = (-38., -30., -1.), (38., 21., 15.)
    else:
        x, y, yaw = next(p['pose'] for p in plan['buildings'] if p['id'] == key)
        z, dx = .134, 0.
        lower, upper = (-8., -28., -.40), (8., 9., 12.)
    if key == HALL:
        lower, upper = (-8., -63., -.40), (8., 53., 16.)
    c, s = cos(radians(yaw)), sin(radians(yaw))
    local = np.array([[c, 0, -s, -x*c-y*s+dx], [-s, 0, -c, x*s-y*c],
                      [0, 1, 0, -z], [0, 0, 0, 1]])

    def accessor(index):
        a = gltf['accessors'][index]
        offset = views[a['bufferView']][0] + a.get('byteOffset', 0)
        dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        count = a['count'] * {'VEC3': 3, 'SCALAR': 1}[a['type']]
        return np.frombuffer(data, dtype=dtype, count=count, offset=offset).reshape(-1, 3)

    b = campuskit.Kit(key, lod=2, uv=False)
    corners = {}
    scene = gltf['scenes'][gltf.get('scene', 0)]
    stack = [(i, local) for i in scene['nodes']]
    while stack:
        index, parent = stack.pop()
        node = gltf['nodes'][index]
        matrix = parent @ transform(node)
        stack.extend((i, matrix) for i in node.get('children', []))
        if 'mesh' not in node:
            continue
        mesh_id = node['mesh']
        parts = gltf['meshes'][mesh_id]['primitives']
        if mesh_id not in corners:
            positions = [gltf['accessors'][p['attributes']['POSITION']] for p in parts]
            low = np.min([p['min'] for p in positions], axis=0)
            high = np.max([p['max'] for p in positions], axis=0)
            corners[mesh_id] = np.array(list(product(*zip(low, high))))
        axes, origin = matrix[:3, :3].T, matrix[:3, 3]
        bounds = corners[mesh_id] @ axes + origin
        if (bounds.min(axis=0) > upper).any() or (bounds.max(axis=0) < lower).any():
            continue
        for part in parts:
            points = accessor(part['attributes']['POSITION']) @ axes + origin
            faces = accessor(part['indices'])
            tris = points[faces]
            keep = ((tris.max(axis=1) >= lower) & (tris.min(axis=1) <= upper)).all(axis=1)
            if not keep.any():
                continue
            mat = gltf['materials'][part['material']]['name']
            if mat not in b.slots:
                b.define(mat, '#aaaaaa')
            used, indices = np.unique(faces[keep].ravel(), return_inverse=True)
            b.mesh(points[used].tolist(), indices.reshape(-1, 3).tolist(), mat)
    obj = b.flush()
    assert obj, (key, 'no exported mesh at planned position')
    obj.data.update()
    return obj


def triangle_bounds(mesh):
    """Index each triangle in the assembled building, including transparent sheets."""
    coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get('co', coords)
    indices = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', indices)
    triangles = coords.reshape(-1, 3)[indices.reshape(-1, 3)]
    assert np.isfinite(triangles).all()
    return triangles.min(axis=1), triangles.max(axis=1)


def check_clear(mesh, bounds, lower, upper):
    """Test the triangle and box using separating axes after a bounding-box pass."""
    low, high = bounds
    possible = ((high >= lower) & (low <= upper)).all(axis=1)
    centre = (np.array(upper) + lower) / 2
    half_size = (np.array(upper) - lower) / 2
    for i in np.flatnonzero(possible):
        tri = mesh.loop_triangles[int(i)]
        vertices = np.array([mesh.vertices[j].co[:] for j in tri.vertices]) - centre
        edges = np.roll(vertices, 1, axis=0) - vertices
        # The Cartesian axes were tested above. Include the face normal and
        # all nine cross products, e.g. for the sloping ends of the air dome.
        axes = np.vstack([np.cross(edges[0], edges[1])] + [np.cross(edges, a) for a in np.eye(3)])
        radius = np.abs(axes) @ half_size
        projected = axes @ vertices.T
        if not ((projected.min(axis=1) > radius) | (projected.max(axis=1) < -radius)).any():
            raise AssertionError((mesh.name, 'obstruction', lower, upper, mesh.materials[tri.material_index].name, i))


def trace(obj, start, direction, distance=16.):
    ok, p, _, face = obj.ray_cast(start, direction, distance=distance)
    if not ok:
        return None
    return p, obj.data.materials[obj.data.polygons[face].material_index].name


def measure_opening(obj, y, floor, reach):
    """Find the narrowest opening between opposite jambs, leaves and handles."""
    widths = []
    for i in range(-25, reach + 1):
        for h in (.12, .70, 1.10, 1.48, 1.80, 2.21):
            hits = [trace(obj, (0., y + i / 100, floor + h), (s, 0., 0.)) for s in (-1, 1)]
            if all(hits):
                widths.append(hits[1][0].x - hits[0][0].x)
    assert widths and 1.8 <= min(widths) <= 2.4, (obj.name, y, 'missing or obstructed door', widths[:3])
    return min(widths)


def inspect_route(obj, key):
    steps, end, doors = PROFILES[key]
    bounds = triangle_bounds(obj.data)
    if key == DOME:
        # The sand cross-aisle continues past the badminton benches and
        # light stands, through the divider and between ping-pong tables.
        check_clear(obj.data, bounds, (-28., -HALF, .09), (28., HALF, .074 + HEIGHT))
        for y in (-.90, 0., .90):
            for i in range(-280, 281):
                hit = trace(obj, (i / 10, y, 1.8), (0, 0, -1))
                assert hit and hit[1] == 'pdi_dome_sand' and abs(hit[0].z - .074) < .001, hit
    samples, volume, clear = 0, 0., 100.
    for (y0, floor), y1 in zip(steps, [y for y, _ in steps[1:]] + [end]):
        # Allow the rounded brass inlay underfoot. Check all triangles, including
        # transparent sheets and any isolated objects lying wholly inside the box.
        z0 = max(floor + .015, .16 if key == ROUND and y1 > -4.30 else 0.)
        lower = (-HALF, y0 + .001, z0)
        upper = (HALF, y1 - .001, floor + HEIGHT)
        check_clear(obj.data, bounds, lower, upper)
        volume += 2 * HALF * (upper[1] - lower[1]) * (upper[2] - lower[2])
        for col in range(19):
            x = (col - 9) * .10
            for dz in (.025, .20, .85, 1.15, 1.62, 2.04, 2.30):
                if floor + dz < z0:
                    continue
                hit = trace(obj, (x, y0 + .001, floor + dz), (0., 1., 0.), y1 - y0 - .002)
                assert hit is None, (key, 'blocked line', x, y0, hit)
            rows = ceil((y1 - y0) / .01)
            for j in range(rows):
                y = y0 + (j + .5) * (y1 - y0) / rows
                hit = trace(obj, (x, y, floor + .23), (0., 0., -1.), .42)
                assert hit, (key, 'missing floor', x, y)
                z = hit[0].z
                # Off-axis tread edges follow chords of a circular sector.
                if key == ROUND:
                    expected = .04 if y < -9.723 else .08 if y < -9.323 else .12
                    assert expected - .041 < z < expected + .034, (key, x, y, hit)
                else:
                    assert abs(z - floor) < .012, (key, 'floor', x, y, floor, hit)
                overhead = trace(obj, (x, y, z + .012), (0., 0., 1.))
                if overhead:
                    clear = min(clear, overhead[0].z - z)
                samples += 1
    assert HEIGHT <= clear < 3., (key, 'headroom or missing lintel', clear)
    widths = [measure_opening(obj, y, next(z for start, z in reversed(steps) if start <= y),
                              120 if key == ROUND else 25) for y in doors]
    return widths, clear, volume, samples


def inspect_features(obj, key):
    if key == DOME:
        # The 1.04 m anchor top must consist of four narrow strips with a
        # 6.2 m opening in the south strip. Detect a slab even below furniture.
        mesh = obj.data
        concrete = mesh.materials.find('concrete')
        area = sum(p.area for p in mesh.polygons if p.material_index == concrete
                   and p.normal.z > .999 and abs(p.center.z - 1.04) < .001)
        assert abs(area - 149.66) < .02, ('skirt area', area)
        for x in (-27.83, -20.06, -12.28, -4.50, 4.70, 12.83):
            for y in (-7.62, 7.62):
                hit = trace(obj, (x + .72, y, 1.75), (0, 0, -1))
                assert hit and hit[1] == 'pdi_pvc_green' and abs(hit[0].z - .076) < .001, hit
        print(f'  anchor top {area:.3f} m², above sports finish {area * (1.04 - .072):.3f} m³, 12 courts')
    elif key == ROUND:
        for i in range(180):
            a = tau * i / 180
            for r, z in ((2.65, .132), (3.5, .132), (4.35, .12), (5.15, 3.672), (6., 3.672), (6.85, 3.672)):
                p = (r * cos(a), r * sin(a), z + .04)
                hit = trace(obj, p, (0, 0, -1), .10)
                assert hit and abs(hit[0].z - z) < .001, (p, hit)
                assert not trace(obj, p, (0, 0, 1), HEIGHT - .04), p
        roof = trace(obj, (1.90, .55, 2.9), (0, 0, 1))
        assert roof and roof[0].z > 7.1 and roof[1] == 'ybi_vitrine_glass', roof
        assert trace(obj, (2.05, .30, 1.3), (0, 0, -1))[1] == 'ybi_table_oak'
    elif key == OFFICE:
        counter = trace(obj, (0, -12.25, 1.8), (0, 0, -1))
        assert counter and counter[1] == 'ybi_bronze' and abs(counter[0].z - 1.11) < .001, counter
        ceiling = trace(obj, (0, -15., 2.), (0, 0, 1))
        assert ceiling and ceiling[0].z > 7.70, ceiling
    elif key == HALL:
        for sign in (-1, 1):
            for y in (-47.52, -47.15, -46.75):
                for z in (3.65, 4.3, 5.22, 5.9):
                    assert not trace(obj, (0, y, z), (sign, 0, 0), 5.05), (sign, y, z)
    else:
        assert trace(obj, (0., -8., 2.), (0, 0, -1))[1] == 'pdi_terrazzo'


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--glb-dir', type=Path, help='Also test the two exported campus GLBs below this directory')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    plans = {k: json.loads((ROOT / 'data' / k / 'site.json').read_text(encoding='utf-8'))
             for k in ('pidu', 'yibin')}
    for key in PROFILES:
        counts = []
        for lod in (0, 1, 2):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            campuskit.base_palette()
            obj = build(plans['yibin' if key in (OFFICE, ROUND) else 'pidu'], key, lod)
            counts.append(len(obj.data.loop_triangles))
            widths, head, volume, samples = inspect_route(obj, key)
            inspect_features(obj, key)
            print(f'{key} LOD {lod} | doors {"/".join(f"{w:.3f}" for w in widths)} m | '
                  f'headroom {head:.3f} m | clear {volume:.2f} m³ | {samples} floor probes | '
                  f'{counts[-1]} tris', flush=True)
        assert counts[0] > counts[1] > counts[2] > 0, (key, counts)
    print('OK 5 complete entrances × 3 detail levels')
    if args.glb_dir:
        sys.path.insert(0, str(ROOT / 'tools'))
        from check_glb import parse
        for campus, targets in (('pidu', (DOME, DINING, HALL)), ('yibin', (OFFICE, ROUND))):
            path = args.glb_dir / campus / f'CDTU-{campus.title()}.glb'
            data = path.read_bytes()
            gltf, views = parse(data)
            for key in targets:
                bpy.ops.wm.read_factory_settings(use_empty=True)
                obj = exported_neighbourhood(data, gltf, views, plans[campus], key)
                widths, head, volume, samples = inspect_route(obj, key)
                inspect_features(obj, key)
                print(f'{path.name} {key} | narrowest {min(widths):.3f} m | '
                      f'headroom {head:.3f} m | clear {volume:.2f} m³ | {samples} floor probes')
        print('OK 5 entrances in the exported campus scenes')
