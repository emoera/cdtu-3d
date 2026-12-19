#!/usr/bin/env python3
"""Audit the Pidu canopy. Run inside a film .blend to check its linked meshes."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import campus_cinema
import pidu_camera
import pidu_canopy as pc
import pidu_ground_detail as ground

if 'bpy' not in sys.modules:
    # Blender's bundled Python only needs NumPy for the film checks.
    import shapely as sh
    from check_glb import parse
    from plan_pidu_mobility import scene_meshes
    from verify_pidu_ground import plan


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def placements(site):
    trees = pc.layout(site)
    names = {}
    moved = 0
    pits = {(x, y): z for kind, x, y, z, *_ in site['props'] if kind == 'treepit'}
    turf = ground.Lawns(site)
    island = sh.LineString(site['bridges'][0]).interpolate(.5, normalized=True)
    beds = sh.union_all([sh.Polygon(p) for p in pc.courts(site)])
    for i, t in enumerate(trees):
        p = (t.x, t.y)
        if t.old >= 0:
            kind, x, y, *_ = site['props'][t.old]
            moved += p != (x, y)
            label = kind+' · %04d' % t.old
        else:
            label = t.kind+' · 校园乔木 %04d' % i
        check(label not in names, f'Duplicate {label}')
        names[label] = t
        if p in pits:
            check(abs(t.z-pits.pop(p)-.066) < .0001, f'Tree well height at {p}')
        elif t.group == 'islet':
            check(island.distance(sh.Point(p)) < 6.5 and t.z == -.1, f'Island ground at {p}')
        elif t.group == 'terrace':
            check(beds.contains(sh.Point(p).buffer(.90)) and t.z == pc.BED_Z-.025,
                  f'Library planter at {p}')
        else:
            z = turf.height(*p, .56)
            check(z is not None and z == t.z, f'No lawn supporting {label} at {p}')
    check(not pits, f'Empty tree wells {pits}')
    counts = Counter(t.group for t in trees)
    check(counts['axis'] == 28 and counts['islet'] == 4 and counts['hall'] == 4, counts)
    check(counts['terrace'] == 8, counts)
    check(len({(t.x, t.y) for t in trees}) == len(trees), 'Repeated tree centres')
    print(f'{len(trees)} trees, {moved} older points replanted, groups {dict(counts)}')
    return names


def material(path):
    """An unused vertex colour layer can leave the exported crowns white."""
    data = path.read_bytes()
    doc, views = parse(data)
    materials = doc['materials']
    i, mat = next((i, m) for i, m in enumerate(materials) if m['name'] == 'Botany.Canopy')
    check('baseColorTexture' in mat['pbrMetallicRoughness'] and mat.get('alphaMode', 'OPAQUE') == 'OPAQUE',
          'Missing opaque leaf texture')
    count = triangles = 0
    for mesh in doc['meshes']:
        if not mesh['name'].startswith(pc.PREFIX):
            continue
        count += 1
        parts = mesh['primitives']
        triangles += sum(doc['accessors'][p['indices']]['count']//3 for p in parts)
        check({materials[p['material']]['name'] for p in parts} ==
              {'Botany.Canopy', 'Botany.bark', 'Botany.sprigs'}, f"Plant layers on {mesh['name']}")
        attrs = next(p['attributes'] for p in parts if p['material'] == i)
        acc = doc['accessors'][attrs['COLOR_0']]
        check(acc['type'] == 'VEC3' and acc['componentType'] == 5126, f"Tint on {mesh['name']}")
        offset = views[acc['bufferView']][0] + acc.get('byteOffset', 0)
        colors = np.frombuffer(data, '<f4', 3*acc['count'], offset).reshape(-1, 3)
        check(np.ptp(colors[:, 1]) > .04 and colors[:, 2].mean() < colors[:, 1].mean(),
              f"Blank or unvaried foliage on {mesh['name']}")
    check(0 < count <= 12, f'Unexpected number of Web prototypes {count}')
    print(f'{count} unique Web meshes with {triangles:,} triangles')


def below(vertices, faces, top):
    """Vertices of the actual triangles clipped at the required headroom."""
    z = vertices[:, 2]
    inside = z <= top
    if not inside.any():
        return []
    h = inside[faces]
    edge = faces[h.any(axis=1) & ~h.all(axis=1)]
    a, b = edge, np.roll(edge, 1, axis=1)
    cross = inside[a] != inside[b]
    p, q = vertices[a[cross]], vertices[b[cross]]
    t = (top-p[:, 2])/(q[:, 2]-p[:, 2])
    return [vertices[inside, :2], p[:, :2]+t[:, None]*(q-p)[:, :2]]


def geometry(meshes, expected):
    """World-space footprints, solid projected foliage, and candidate ray tests."""
    opaque, low, crowns, boxes, names, triangles = [], [], [], [], [], []
    cache = {}
    total = 0
    for name, matrix, _, parts in meshes:
        if not any(m == 'Botany.Canopy' for _, _, m in parts):
            continue
        t = expected[name]
        check(np.allclose(matrix[:, 3], (t.x, t.y, t.z), rtol=0., atol=.0002),
              f'Position of {name} differs from the plan')
        names.append(name)
        # Deck at 1.63 m and painted carriageway 15 mm above the bridge.
        top = 4.05 if t.group == 'islet' else 2.54
        base, full = [], []
        for v, f, m in parts:
            points = v @ matrix[:, :3].T + matrix[:, 3]
            total += len(f)
            full.append(points)
            base.extend(below(points, f, top))
            if m == 'Botany.Canopy':
                # The GLB has Y up. Project only fully opaque branch masses,
                # exclude the alpha-tested silhouette sprigs and the bark.
                k = id(v)
                if k not in cache:
                    xy = v[:, (0, 2)][f]
                    cache[k] = sh.union_all(sh.polygons(xy), grid_size=.001)
                opaque.append(sh.transform(cache[k], lambda xy: xy @ matrix[:2, (0, 2)].T+matrix[:2, 3]))
        xyz = np.vstack(full)
        lo, hi = xyz.min(axis=0), xyz.max(axis=0)
        check(abs(lo[2]-t.z) < .0002 and hi[2] <= t.z+t.height+.001, f'Vertical range of {name}')
        radial = np.linalg.norm(xyz[:, :2]-matrix[:2, 3], axis=1)
        check(radial.max() <= max(t.width, t.depth)+.001, f'Crown envelope of {name}')
        boxes.append((lo, hi))
        triangles.append((matrix, parts))
        low.append(sh.convex_hull(sh.multipoints(np.vstack(base))))
        crowns.append(sh.convex_hull(sh.multipoints(xyz[:, :2])))
    check(len(names) == len(expected) and set(names) == set(expected), 'Incomplete campus planting')
    print(f'{total:,} instanced triangles at {len(names)} locations')
    return names, np.asarray(boxes), triangles, np.array(low), np.array(crowns), np.array(opaque)


def footprints(site, names, low, crowns, opaque):
    def gap(label, geometry, layer=low):
        distances = sh.distance(layer, geometry)
        issues = np.where(distances <= .001)[0]
        check(not len(issues), f'{label} overlaps {len(issues)} trees {[names[i] for i in issues[:8]]}')
        return distances.min()

    result = {}
    beds = sh.union_all([sh.Polygon(p) for p in pc.courts(site)])
    for item in site['surfaces']:
        m = item['mat']
        if m not in ('asphalt', 'paving', 'water', 'kerb'):
            continue
        layer = sh.union_all(sh.polygons(np.asarray(item['v'])[item['f']]))
        if m == 'water':
            mid = sh.LineString(site['bridges'][0]).interpolate(.5, normalized=True)
            layer = layer.difference(mid.buffer(7.0))
        elif m == 'asphalt':
            road = layer
            check(layer.distance(beds) > 1., 'Library beds near a carriageway')
        elif m == 'paving':
            check(layer.contains(beds), 'Library bed unsupported')
            layer = layer.difference(beds)
        result[m] = gap(m, layer)
    for i, br in enumerate(site['bridges']):
        result[f'bridge{i}'] = gap(f'Bridge {i}', sh.LineString(br).buffer(4.4 if i == 0 else 1.9))
    axis = (*site['origin'], site['yaw'])
    walk = [(-97., 12.5), (-91.5, 22.), (-77.5, 23.), (-71.5, 34.), (-59., 32.5)]
    deck = sh.LineString([ground.rectangle(*axis, 0., 0., u, v)[0] for u, v in walk])
    result['walk'] = gap('Boardwalk', deck.buffer(1.6))
    buildings = [sh.Polygon(ground.rectangle(*b['pose'], *b['size'][:2])) for b in site['buildings']]
    buildings.append(sh.Point(site['lake_features']['pavilion']).buffer(6.3))
    apse = ground.rectangle(*axis, 0., 0., 0., 18.)[0]
    buildings.append(sh.Point(apse).buffer(12.35))
    result['building'] = gap('Walls', sh.union_all(buildings), crowns)
    hall = next(b for b in site['buildings'] if b['name'] == '长虹会堂')
    check(hall['size'][:2] == [38., 96.], 'Changhong must face southeast')
    # Derived independently of the generator's absolute entrance coordinates.
    result['stairs'] = gap('Changhong entrance', sh.Polygon(
        ground.rectangle(*hall['pose'], 14., 30.8, 0., -48.-15.4)), crowns)
    for label, w, d, u, v in (('memorial', 36., 28., -86., -20.),
                               ('axis', 17., 108., 0., -122.),
                               ('gate', 59.6, 30., 0., -235.)):
        result[label] = gap(label, sh.Polygon(ground.rectangle(*axis, w, d, u, v)), crowns)
    fields = []
    for key, x, y in site['sports']:
        a, dx, w, d = ground.FIELDS[int(key)]
        fields.append(sh.Polygon(ground.rectangle(x, y, a, w, d, dx)))
    result['sports'] = gap('Sports', sh.union_all(fields), crowns)
    print('Minimum horizontal gaps (m)', {k: round(float(v), 3) for k, v in result.items()})
    shade = sh.union_all(opaque)
    campus = sh.Polygon(site['outline'])
    i, j = sh.STRtree(opaque).query(opaque, predicate='intersects')
    touching = len(set(i[i != j]))
    print(f'Solid projected foliage {shade.intersection(campus).area:,.0f} m², '
          f'{shade.intersection(road).area/road.area:.1%} of the asphalt, '
          f'{touching} trees overlapping at least one neighbour')


def facades(path, site, names, low, crowns):
    """Check projecting window bays, roof edges and supports in the actual GLB."""
    buildings = {b['name'] for b in site['buildings']}
    layers = [(sh.STRtree(low), low, .045, 2.54), (sh.STRtree(crowns), crowns, 2.54, 21.)]
    seen = set()
    for label, matrix, bounds, parts in scene_meshes(path):
        if label not in buildings and not label.startswith('体育设施 '):
            continue
        seen.add(label)
        extent = (bounds @ matrix[:2, :3].T + matrix[:2, 3])
        box = sh.box(*extent.min(axis=0), *extent.max(axis=0))
        for index, layer, z0, z1 in layers:
            if not len(index.query(box, predicate='intersects')):
                continue
            for v, f, mat in parts:
                tri = (v @ matrix[:, :3].T+matrix[:, 3])[f]
                z = tri[:, :, 2]
                xy = tri[(z.min(axis=1) < z1) & (z.max(axis=1) > z0), :, :2]
                if not len(xy):
                    continue
                lo, hi = xy.min(axis=1), xy.max(axis=1)
                i, j = index.query(sh.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]),
                                   predicate='intersects')
                if len(i):
                    faces = sh.convex_hull(sh.polygons(xy[i]))
                    for k in set(j[sh.intersects(faces, layer[j])]):
                        raise ValueError(f'{label} ({mat}) reaches the projected envelope of {names[k]}')
    check(buildings <= seen, f'Missing buildings {sorted(buildings-seen)}')
    print(f'Facade, eave and support projections clear on {len(seen)} assemblies')


def intersects(eye, direction, tri):
    """Double-sided ray/triangle test restricted to the eye-to-subject segment."""
    a = tri[:, 0]
    e, f = tri[:, 1]-a, tri[:, 2]-a
    p = np.cross(direction, f)
    det = (e*p).sum(axis=1)
    mask = np.abs(det) > 1.e-10
    den = np.where(mask, det, 1.)
    s = eye-a
    u = (s*p).sum(axis=1)/den
    q = np.cross(s, e)
    v = (q*direction).sum(axis=1)/den
    t = (q*f).sum(axis=1)/den
    return np.any(mask & (u >= 0.) & (v >= 0.) & (u+v <= 1.) & (t >= 0.) & (t <= 1.))


def on_segment(eye, direction, lo, hi):
    """Which axis-aligned boxes overlap the eye-to-target segment?"""
    den = np.where(abs(direction) < 1.e-12, 1.e-12, direction)
    a, b = (lo-eye)/den, (hi-eye)/den
    start = np.maximum(0., np.minimum(a, b).max(axis=1))
    end = np.minimum(1., np.maximum(a, b).min(axis=1))
    return start <= end


def cameras(names, boxes, source):
    cache = {}
    blocks = {}

    def triangles(i):
        if i not in cache:
            matrix, parts = source[i]
            cache[i] = np.vstack([(p @ matrix[:, :3].T+matrix[:, 3])[f] for p, f, _ in parts])
        return cache[i]

    cinema = [campus_cinema.pose('pidu', i)[:2] for i in range(1, campus_cinema.END+1)]
    walk = [(pidu_camera.pose(i)[0], None) for i in range(1, 1441)]
    web = [((*p, z), (*q, h)) for (p, q), (z, h) in
           zip(pc.WEB_VIEWS, ((2.8, 1.18), (2.23, 1.18), (3.2, 1.24)))]
    lo, hi = boxes[:, 0], boxes[:, 1]
    for label, views in (('cinema', cinema), ('walk', walk), ('Web', web)):
        for frame, (camera, target) in enumerate(views, 1):
            eye = np.asarray(camera)
            near = np.maximum(0., np.maximum(lo-eye, eye-hi))
            for i in np.flatnonzero((near*near).sum(axis=1) <= .85**2):
                tri = triangles(i)
                delta = np.maximum(0., np.maximum(tri.min(axis=1)-eye, eye-tri.max(axis=1)))
                check(np.min((delta*delta).sum(axis=1)) > .85**2,
                      f'{label} frame {frame} near {names[i]}')
            if target is None:
                continue
            d = np.asarray(target)-eye
            for i in np.flatnonzero(on_segment(eye, d, lo, hi)):
                tri = triangles(i)
                if len(tri) > 8192:
                    # Consecutive leaves belong to the same shoot. Cull blocks
                    # by box before testing the surviving individual triangles.
                    if i not in blocks:
                        offsets = np.arange(0, len(tri), 64)
                        blocks[i] = (np.minimum.reduceat(tri.min(axis=1), offsets, axis=0),
                                     np.maximum.reduceat(tri.max(axis=1), offsets, axis=0))
                    visible = on_segment(eye, d, *blocks[i])
                    tri = tri[np.repeat(visible, 64)[:len(tri)]]
                check(not intersects(eye, d, tri), f'{label} frame {frame} obscured by {names[i]}')
        print(f'{label} camera clear at {len(views)} views')


def film():
    """Inspect the actual shared film meshes without exporting them to GLB."""
    import bpy
    import json
    from mathutils import Matrix
    from pidu_botany import CANOPY_TINT, MATURE

    scene = bpy.context.scene
    check(scene.get('campus') == 'pidu', 'Load the Pidu film project first')
    site = json.loads((ground.DATA/'site.json').read_text(encoding='utf8'))
    dressing = json.loads((ground.DATA/'dressing.json').read_text(encoding='utf8'))
    site['props'] = dressing['props']
    site['surfaces'].extend(dressing['extra'])
    trees = pc.film_layout(site)
    objects = {o.name: o for o in scene.objects
               if o.type == 'MESH' and o.data.name.startswith(pc.PREFIX)}
    check(len(objects) == len(trees), 'Incomplete cinema planting')
    final = scene.get('Pidu look profile') == 'final'
    stock, boxes, source, names = {}, [], [], []
    for i, t in enumerate(trees):
        name = (site['props'][t.old][0]+' · %04d' % t.old if t.old >= 0 else
                t.kind+' · 校园乔木 %04d' % i)
        ob = objects[name]
        lod = 0 if final and ground.focus(t.x, t.y) else 1
        key = pc.PREFIX + '%s.L%d.%d' % (t.kind, lod, t.seed % 4)
        mesh = ob.data
        check(mesh.name == key, f'Unexpected prototype for {name}')
        r, h = MATURE[t.kind][:2]
        scale = Matrix.Diagonal((t.width/r, t.depth/r, t.height/h, 1.))
        expected = Matrix.Translation((t.x, t.y, t.z)) @ Matrix.Rotation(t.angle, 4, 'Z') @ scale
        matrix = np.asarray(ob.matrix_world, dtype='f')[:3]
        check(np.allclose(matrix, np.asarray(expected)[:3], atol=.0001, rtol=0.),
              f'Placement of {name} differs from the film plan')
        if key not in stock:
            check([m.name for m in mesh.materials] == ['Botany.bark', 'Botany.Lamina'],
                  f'Unexpected material on {key}')
            shader = mesh.materials[1].node_tree
            check(any(n.type == 'BSDF_TRANSLUCENT' for n in shader.nodes)
                  and shader.nodes[CANOPY_TINT].layer_name == CANOPY_TINT,
                  f'Missing transmission or tint on {key}')
            v = np.empty((len(mesh.vertices), 3), dtype='f')
            f = np.empty((len(mesh.loop_triangles), 3), dtype='i')
            m = np.empty(len(f), dtype='i')
            mesh.vertices.foreach_get('co', v.ravel())
            mesh.loop_triangles.foreach_get('vertices', f.ravel())
            mesh.loop_triangles.foreach_get('material_index', m)
            check(np.isfinite(v).all() and np.linalg.norm(v[:, :2], axis=1).max() <= r+.001
                  and abs(v[:, 2].min()) < .001 and v[:, 2].max() <= h+.001,
                  f'Out of bounds on {key}')
            leaves = v[f[m == 1]]
            blades = mesh.get('blade_count', 0)
            check(0 < 2*blades <= len(leaves) <= 8*blades
                  and np.linalg.norm(leaves-np.roll(leaves, 1, axis=1), axis=2).max() < .3,
                  f'Invalid leaf geometry on {key}')
            rgba = np.empty((len(v), 4), dtype='f')
            mesh.color_attributes[CANOPY_TINT].data.foreach_get('color_srgb', rgba.ravel())
            check(np.ptp(rgba[f[m == 1, 0], 1]) > .09, f'Missing leaf variation on {key}')
            stock[key] = (v, f, blades)
        v, f, _ = stock[key]
        bounds = np.asarray(ob.bound_box) @ matrix[:, :3].T+matrix[:, 3]
        boxes.append((bounds.min(axis=0), bounds.max(axis=0)))
        names.append(name)
        source.append((matrix, [(v, f, key)]))
    print(f'{len(names)} film trees, {len(stock)} shared meshes, '
          f'{sum(len(f) for _, f, _ in stock.values()):,} unique triangles, '
          f'{sum(n for _, _, n in stock.values()):,} individual leaves in the stock')
    cameras(names, np.asarray(boxes), source)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--glb', type=Path, help='Also inspect the exported Pidu web package')
    args = cli.parse_args()
    site = plan()
    expected = placements(site)
    if args.glb:
        material(args.glb)
        names, boxes, triangles, low, crowns, opaque = geometry(scene_meshes(args.glb), expected)
        cameras(names, boxes, triangles)
        footprints(site, names, low, crowns, opaque)
        facades(args.glb, site, names, low, crowns)


if __name__ == '__main__':
    if 'bpy' in sys.modules:
        film()
    else:
        main()
