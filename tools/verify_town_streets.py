#!/usr/bin/env python3
"""Audit University Road in a Web export, in the same XYZ axes as Blender.

python tools/verify_town_streets.py --glb outputs/yibin/CDTU-Yibin.glb
"""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

import plan_town_mobility as town

# Four street views in web/viewer.js. At the first, inspect both approaches.
# The last two fields select the vehicle and the number of seconds after start.
VIEWS = (
    ((-641, -1282, 11), 'town-north', 2, 12),
    ((-641, -1282, 11), 'town-lingang', 0, 12),
    ((-374, -993, 4), 'town-north', 0, 10),
    ((-771, -1483, 0), 'town-lingang', 2, 8),
    ((5, -876, 2), 'town-cdut', 0, 10),
)
STREET, PAINT = '大学城街景 · ', '交通标线 · 大学城'
OLD_PAINT = ('ut_stripe', 'yo_paint', 'roadpaint', 'yellowline')


def require(test, message):
    if not test:
        raise ValueError(message)


def layers(path):
    """Separate the added meshes from the actual road, relief and prior markings."""
    parts = defaultdict(list)
    origins = defaultdict(list)
    prototypes = set()
    for name, matrix, bounds, primitives in town.scene_meshes(path):
        added = name.startswith((STREET, PAINT))
        if added:
            kind = name.removeprefix(STREET).split('.')[0]
            if kind in ('行道树', '绿篱', '大道灯', '支路灯'):
                origins[kind].append(matrix[:, 3])
            # scene_meshes returns the same primitive list for linked instances.
            prototypes.add(id(primitives))
        for vertices, indices, material in primitives:
            if not added and material not in (*OLD_PAINT, 'mountain', 'asphalt', 'yo_slab'):
                continue
            tri = (vertices @ matrix[:, :3].T + matrix[:, 3])[indices]
            if added:
                parts['street'].append(tri)
                if name.startswith(PAINT):
                    parts['paint'].append(tri)
                continue
            if name == '宜宾 · 远山与地形 GLO-30':
                parts['terrain'].append(tri)
                continue
            z = tri[:, :, 2] - .008*(tri[:, :, 1]+600.)
            if material in ('asphalt', 'yo_slab'):
                h = town.DECK if material == 'asphalt' else .134
                valid = (abs(z-h) < 1.e-5).all(axis=1)
                parts[material].append(tri[valid])
            elif material in OLD_PAINT:
                valid = ((z > 0.) & (z < .13) & (tri[:, :, 1] < -625.)).all(axis=1)
                parts['old'].append(tri[valid])
    require(parts['street'] and parts['paint'], 'Missing street furniture or markings')
    for key in ('行道树', '绿篱', '大道灯', '支路灯'):
        require(origins[key], 'Missing '+key)
    require(len(prototypes) <= 15, 'Street assets were exported without mesh reuse')
    print(f'{len(prototypes)} distinct meshes, {sum(map(len, parts["street"]))} instanced triangles')
    return {k: np.vstack(v) for k, v in parts.items()}, {k: np.array(v) for k, v in origins.items()}


def pavement(parts):
    """Check the complete projected paint area, including tapered street corners."""
    road = sh.union_all(sh.polygons(parts['asphalt'][:, :, :2]))
    walk = sh.union_all(sh.polygons(parts['yo_slab'][:, :, :2]))
    p = parts['paint']
    lift = p[:, :, 2] - .008*(p[:, :, 1]+600.) - town.DECK
    require(lift.min() > .0089 and lift.max() < .0101, 'Paint height differs from asphalt grade')
    triangles = sh.polygons(p[:, :, :2])
    paint = sh.union_all(triangles)
    overhang = paint.difference(road).area
    duplicate = sh.area(triangles).sum() - paint.area
    if len(parts.get('old', [])):
        prior = sh.union_all(sh.polygons(parts['old'][:, :, :2]))
        duplicate += paint.intersection(prior).area
    print(f'Paint {paint.area:.2f} m², off asphalt {overhang:.6f} m², overlap {duplicate:.6f} m²')
    require(overhang < .001 and duplicate < .001, 'Paint outside asphalt or duplicated')
    return road, walk


def stop_bars(tri):
    """Recover 28 cm bars by their short edge and test all actual stop poses."""
    lengths = np.linalg.norm(tri-np.roll(tri, -1, axis=1), axis=2)
    bars = abs(lengths.min(axis=1)-.28) < .001
    shapes = sh.union_all(sh.polygons(tri[bars]))
    require(shapes.geom_type == 'MultiPolygon', 'Missing individual stop bars')
    pending = list(shapes.geoms)
    gaps = []
    for item in town.campus.read(town.OUTPUT)['routes']:
        table = np.asarray(town.mobility.plan(item)['table'])
        length, width, _ = town.campus.BODY[item['kind']]
        for stop in item['stops']:
            x, y, yaw = (np.interp(stop['s'], table[:, 0], table[:, i]) for i in (3, 4, 6))
            along = np.array((np.sin(yaw), -np.cos(yaw)))
            side = np.array((np.cos(yaw), np.sin(yaw)))
            nose = np.array((x, y)) + along*length*.5
            ray = sh.LineString([nose, nose+along])
            bars_ahead = [p for p in pending if p.intersects(ray)]
            require(len(bars_ahead) == 1, f'Stop bar at {item["id"]} {stop["s"]} m')
            bar = bars_ahead[0]
            pending.remove(bar)
            bumper = sh.LineString([nose-width*.5*side, nose+width*.5*side])
            gaps.append(bar.distance(bumper))
    require(not pending and min(gaps) > .1, 'Unmatched or overrun stop bar')
    print(f'{len(gaps)} stop bars, front bumper gaps {min(gaps):.3f}–{max(gaps):.3f} m')


def elevations(terrain, xy):
    """Barycentric height on the actual terrain triangles after GLB export."""
    faces = sh.STRtree(sh.polygons(terrain[:, :, :2]))
    i, j = faces.query(sh.points(xy), predicate='intersects')
    require(len(np.unique(i)) == len(xy), 'Plant without supporting terrain')
    base = terrain[j, 0]
    edges = terrain[j, 1:] - base[:, None]
    uv = np.linalg.solve(edges[:, :, :2].transpose(0, 2, 1), (xy[i]-base[:, :2])[:, :, None])
    z = np.empty(len(xy))
    z[i] = base[:, 2] + (uv[:, :, 0] * edges[:, :, 2]).sum(axis=1)
    return z


def streetscape(parts, origins, road, walk):
    lamps = np.vstack((origins['大道灯'], origins['支路灯']))
    require(sh.covers(walk, sh.points(lamps[:, :2])).all(), 'Lamp base outside footway')
    require(abs(lamps[:, 2] - .008*(lamps[:, 1]+600.) - .134).max() < .0001,
            'Lamp base not on pavement')
    district = town.yibin_outskirts._model()
    towns = town.yibin_outskirts.university_town._model()
    buildings = sh.union_all([sh.Polygon(r[2]) for r in district['blocks']]
                             + [sh.Polygon(r[4]) for r in towns['blocks']])
    for key, xyz, gap, setback, depth in (
            ('灯柱', lamps, 3.49, .4, 0.),
            ('行道树', origins['行道树'], 5.69, 4., .124),
            ('绿篱', origins['绿篱'], 1.94, 2., .062)):
        xy = xyz[:, :2]
        points = sh.points(xy)
        i, j = sh.STRtree(points).query(points, 'dwithin', distance=gap)
        require((i == j).all(), f'Duplicate or crowded {key}')
        minimum = sh.distance(road, points).min()
        walls = sh.distance(buildings, points).min()
        require(minimum > setback and walls > 1.8, f'{key} too close to road or building')
        if depth:
            err = abs(elevations(parts['terrain'], xy) - depth - xyz[:, 2]).max()
            require(err < .0001, f'{key} planting depth error {err:.6f} m')
        print(f'{key} {len(xyz)}, minimum setback {minimum:.3f} m, nearest building {walls:.3f} m')


def clearance(tri):
    require(tri[:, :, 1].max() < -625., 'Street geometry extends north of the southern district')
    flat = tri.copy()
    flat[:, :, 2] -= .008*(flat[:, :, 1]+600.)
    lo, hi = town.campus.SLAB
    mask = (flat[:, :, 2].max(axis=1) >= lo) & (flat[:, :, 2].min(axis=1) <= hi)
    tree = sh.STRtree(town.campus.obstacle_footprints(flat[mask]))
    for item in town.campus.read(town.OUTPUT)['routes']:
        print(item['id'], end='')
        hulls, _, _ = town.runtime(item, .125)
        gap = town.campus.closest(tree, hulls)
        print(f'  {len(hulls)} swept envelopes, street clearance {gap:.3f} m')
        require(gap >= .35, 'Insufficient vehicle clearance')


def visibility(tri):
    """Intersect rays to the vehicle centre and all eight corners each half second."""
    lanes = {r['id']: r for r in town.mobility.network('yibin')['lanes']}
    bounds = tri.min(axis=1), tri.max(axis=1)
    total = 0
    for camera, key, index, duration in VIEWS:
        eye = np.array(camera)
        lane = lanes[key]
        sample = town.mobility.sample(lane, lane['phases'][index] + np.arange(0., duration+.01, .5))
        xyz = sample['xyz']
        s, c = np.sin(sample['yaw']), np.cos(sample['yaw'])
        side = np.column_stack((c, s, np.zeros(len(c))))
        along = np.column_stack((s, -c, np.zeros(len(c))))
        w, length, h = (2.2, 4.8, 1.604) if lane['kind'] == 'car' else (1.24, 2.1, 1.75)
        targets = [xyz + (0., 0., h*.5)]
        targets += [xyz + u*w*side + v*length*along + (0., 0., z)
                    for u in (-.5, .5) for v in (-.5, .5) for z in (.07, h)]
        targets = np.vstack(targets)
        total += len(targets)
        lo = np.minimum(eye, targets.min(axis=0))
        hi = np.maximum(eye, targets.max(axis=0))
        selected = ((bounds[0] <= hi) & (bounds[1] >= lo)).all(axis=1)
        a, b, c = tri[selected].transpose(1, 0, 2)
        # Two-sided Möller–Trumbore with the full segment as direction.
        e1, e2, q = b-a, c-a, eye-a
        q1 = np.cross(q, e1)
        num = np.einsum('ij,ij->i', e2, q1)
        for ray in targets-eye:
            p = np.cross(ray, e2)
            det = np.einsum('ij,ij->i', e1, p)
            inv = np.divide(1., det, out=np.zeros_like(det), where=abs(det) > 1.e-9)
            u = np.einsum('ij,ij->i', p, q)*inv
            v, t = (q1 @ ray)*inv, num*inv
            hit = (u >= 0.) & (v >= 0.) & (u+v <= 1.) & (t > .0001) & (t < .9999)
            if hit.any():
                raise ValueError(f'{key} obscured from {camera} at {eye+t[hit].min()*ray}')
    print(f'All {total} sight lines clear of the new street layer')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path, required=True)
    parts, origins = layers(parser.parse_args().glb)
    road, walk = pavement(parts)
    streetscape(parts, origins, road, walk)
    stop_bars(parts['paint'][:, :, :2])
    clearance(parts['street'])
    visibility(parts['street'])


if __name__ == '__main__':
    main()
