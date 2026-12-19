#!/usr/bin/env python3
"""Build the Yibin university district loops and check road and body clearance.

python tools/plan_town_mobility.py --check --glb outputs/yibin/CDTU-Yibin.glb
The GLB option checks actual world-space pavement, wheel heights and obstacles.
"""
import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import shapely as sh

import plan_yibin_mobility as campus
from plan_pidu_mobility import scene_meshes
import mobility
import yibin_outskirts

OUTPUT = campus.DATA / 'town-mobility.json'
DECK = .074
# Bounds for the fleet in mobility_blender._prepare (half wheelbase, half track).
AXLES = {'car': (1.385, .816), 'bike': (.596, 0.)}


def layouts(ways):
    """Survey ways in travel order. Offsets are to the right, in metres."""
    lane = campus.lane
    avenue = ways[723631024]
    # Stay between the outer lane stripe and kerb. Ease in on both approaches
    # where the two narrow side streets have little room for the rear wheel.
    north = lane(
        ([avenue[12], avenue[14], avenue[15]], [(3.50, 4.02, 4.02), (4.02, 4.02, 3.55)]),
        (ways[1204453392][1:3], [(.60, .67, .20)]),
        (ways[1230580796][:2] + [ways[1333849178][-1]],
         [(.20, 1.17, 1.17), (1.17, 1.17, .05)]),
        (ways[1231080159], [(.05, 1.17, .10), (.10, 1.17, .46), .46, .08]), radius=4.74)
    yield ('north', '大学路与成都理工大学北门对侧街区', 'car', 6.2, 9, north,
           [avenue[12], ways[1230580796][1], ways[1333849178][-1]])

    # Turn off before the western gate. Do not follow 1204451624 farther
    # southwest through the present building footprints.
    side, west = ways[1204451626], ways[1204451624]
    lingang = lane(
        (avenue[16:19], [(3.55, 3.91, 3.91), (3.91, 4.02, 3.50)]),
        (side[-1:5:-1] + [side[1], side[0]],
         [.24]*4 + [(.24, 1.08, .76), (.72, 1.15, 1.15), (1.15, 1.15, .10)]),
        ([west[2], west[0]], [(.10, 1.15, .32)]),
        (ways[1204451622], [(.32, .62, .62), .62]), radius=4.74)
    yield ('lingang', '大学路与宜宾学院临港校区', 'car', 5.8, 8, lingang,
           [avenue[16], side[0], west[0]])

    # At the east corner the last 4.87 m of the survey jog right. Intersect
    # the long tangent with the next street before fitting the left turn.
    east, back = ways[1230333622], ways[1230333637]
    p = np.asarray(east[6])
    d, e = east[9] - p, np.subtract(back[1], back[0])
    corner = (p + np.linalg.solve(np.array([d, -e]).T, back[0]-p)[0] * d).tolist()
    link, arc, south = ways[1231076670], ways[1238222173], ways[1204453397]
    cdut = lane(
        (link[::-1], [1.15, (1.15, 1.15, .64), (.64, 1.15, 1.15)]),
        (east[4:7] + [corner], [(1.15, 1.15, .64), (.64, 1.15, 1.15), 1.15]),
        ([corner, back[1]], 1.15), (arc[5::-1], 1.15),
        (south[:2] + south[3:6], 1.15), radius=4.78, turns={tuple(corner): 6.2})
    yield ('cdut', '成都理工大学宜宾校区支路', 'bike', 3.4, 4, cdut,
           [back[1], link[-1], link[0]])


def route(key, name, kind, speed, count, xy, yields):
    # Choose station zero along the approach to the first give-way point.
    line = sh.LinearRing(xy)
    start = line.interpolate((line.project(sh.Point(yields[0]))-65.) % line.length)
    xy = np.roll(xy, -np.argmin(campus.norm(xy-start.coords[0])), axis=0)
    print(key, end='  ')
    line, _, _ = campus.sweep(xy, kind)
    z = [round(DECK + yibin_outskirts._grade(y), 7) for y in xy[:, 1]]
    points = np.column_stack([xy, z])
    # mobility.plan uses 3-D arclength. The nearest junction is located in
    # plan view, then converted to the 3-D station before backing off.
    xy_arc = np.r_[0., campus.norm(campus.advance(xy)-xy).cumsum()]
    arc = np.r_[0., campus.norm(campus.advance(points)-points).cumsum()]
    setback = 10. if kind == 'car' else 6.
    stations = np.interp([line.project(sh.Point(p)) for p in yields], xy_arc, arc) - setback
    stops = [dict(s=round(s, 2), dwell=1.5 if kind == 'car' else 1.1, type='crossing')
             for s in sorted(stations)]
    return dict(id='town-'+key, name=name, kind=kind, points=points.tolist(),
                speed=speed, count=count, stops=stops)


def runtime(item, step):
    """Use the actual yaw and pitch interpolation, including turns and the seam."""
    lane = mobility.plan(item)
    table = np.asarray(lane['table'])
    length, duration = table[-1, :2]
    s = np.linspace(0, length, int(np.ceil(length / step)), endpoint=False)
    pose = np.stack([np.interp(s, table[:, 0], table[:, c]) for c in (3, 4, 5, 6, 8)], axis=1)
    heading = np.column_stack([np.sin(pose[:, 3]), -np.cos(pose[:, 3])])
    kind = item['kind']
    body, width, _ = campus.BODY[kind]
    # A rider can lean farther than the upright handlebar width. Reserve
    # the rider's entire height at the maximum lateral acceleration.
    if kind == 'bike':
        width = 1.24  # .824 + 2*1.74*sin(atan(1.07/9.81)), rounded up
    u, v = heading * body/2, campus.right(heading) * width/2
    corners = pose[:, None, :2] + np.stack((u+v, u-v, -u-v, -u+v), axis=1)
    swept = sh.convex_hull(sh.multipoints(np.concatenate([corners, campus.advance(corners)], axis=1)))
    i, j = sh.STRtree(swept).query(swept, 'intersects')
    d = abs(s[i]-s[j])
    limit = 6. if kind == 'car' else 3.
    if np.minimum(d, length-d).max() > limit:
        raise ValueError('Non-adjacent station envelopes overlap')

    # A complete lap at 20 Hz. Between samples the gap can shrink by at
    # most cruise * 0.05 m, even when one vehicle is at a standstill.
    time = np.arange(0., duration, .05)
    fleet = [mobility.sample(lane, time+p)['s'] % length for p in mobility.phases(lane)]
    gap = np.min(np.diff(np.sort(fleet, axis=0), axis=0))
    gap = min(gap, (length + np.min(fleet, axis=0) - np.max(fleet, axis=0)).min())
    if gap - .05*item['speed'] <= limit:
        raise ValueError('Insufficient spacing in free running')
    print(f', 3-D {length:.2f} m, {duration:.2f} s, minimum headway {gap:.2f} m')
    return swept, pose, heading


def support(road, sweeps):
    sh.prepare(road)
    edges = campus.edge_segments(road)
    for key, hulls in sweeps.items():
        gap = campus.closest(edges, hulls)
        print(f'{key}  {len(hulls)} runtime hulls, edge clearance {gap:.3f} m')
        if not sh.covers(road, hulls).all() or gap < .40:
            raise ValueError(f'{key} leaves the road or approaches the curb')


def check_wheels(tri, vehicles):
    # Surface at the highest actual asphalt triangle under each contact,
    # including the wheelbase/track maxima even if from different cars.
    index = sh.STRtree(sh.polygons(tri[:, :, :2]))
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    slopes = -normals[:, :2] / normals[:, 2, None]

    def height(xy):
        i, j = index.query(sh.points(xy), 'intersects')
        z = np.full(len(xy), -np.inf)
        h = tri[j, 0, 2] + ((xy[i]-tri[j, 0, :2])*slopes[j]).sum(axis=1)
        np.maximum.at(z, i, h)
        if not np.isfinite(z).all():
            raise ValueError('Missing GLB wheel support')
        return z

    for key, (kind, pose, heading) in vehicles.items():
        axle, track = AXLES[kind]
        z = height(pose[:, :2])
        center = abs(z - pose[:, 2]).max()
        across = wheel = 0.
        for forward in (-axle, axle):
            xy = pose[:, :2] + heading*(forward*np.cos(pose[:, 4:5]))
            base = pose[:, 2] - forward*np.sin(pose[:, 4])
            side = campus.right(heading) * track
            left, right = height(xy-side), height(xy+side)
            wheel = max(wheel, abs(left-base).max(), abs(right-base).max())
            across = max(across, abs(left-right).max())
        grade = abs(np.tan(pose[:, 4])).max()
        print(f'{key}  grade {grade:.6f}, center {center:.7f} m, '
              f'wheel {wheel*1000:.3f} mm, across axle {across*1000:.3f} mm')
        if center > .00001 or wheel > .007 or grade > .0081:
            raise ValueError('Excessive contact error or grade')


def check_scene(path, routes, sweeps, vehicles):
    lines = [sh.LinearRing(np.asarray(r['points'])[:, :2]) for r in routes]
    near = sh.union_all(sh.buffer(lines, 5.))
    sh.prepare(near)
    pavement, objects, labels = [], [], []
    for name, matrix, bounds, parts in scene_meshes(path):
        def transform(v):
            return v @ matrix[:, :3].T + matrix[:, 3]

        box = transform(bounds)
        if not near.intersects(sh.box(*box.min(axis=0)[:2], *box.max(axis=0)[:2])):
            continue
        for vertices, indices, material in parts:
            tri = transform(vertices)[indices]
            # The road is a single affine plane on this side of the grade
            # break. Shear the entire mesh, not just the triangle centroids.
            flat = tri.copy()
            flat[:, :, 2] -= .008*(flat[:, :, 1]+600.)
            if material == 'asphalt':
                valid = (abs(flat[:, :, 2]-DECK) < 1.e-5).all(axis=1)
                pavement.append(tri[valid])
            lo, hi = flat.min(axis=1), flat.max(axis=1)
            ids = np.flatnonzero((hi[:, 2] >= campus.SLAB[0]) & (lo[:, 2] <= campus.SLAB[1]))
            boxes = sh.box(*(lo[ids, :2]-.0001).T, *(hi[ids, :2]+.0001).T)
            ids = ids[sh.intersects(near, boxes)]
            if len(ids):
                objects.append(campus.obstacle_footprints(flat[ids]))
                labels.extend([name+' / '+material]*len(ids))
    tri = np.concatenate(pavement)
    tri = tri[abs(np.linalg.det(tri[:, 1:, :2]-tri[:, :1, :2])) > 1.e-8]
    support(sh.union_all(sh.polygons(tri[:, :, :2])), sweeps)
    check_wheels(tri, vehicles)
    tree = sh.STRtree(np.concatenate(objects))
    for key, hulls in sweeps.items():
        i, j = tree.query(hulls, predicate='dwithin', distance=.35)
        if len(i):
            raise ValueError(f'{key} near {labels[j[0]]} at {hulls[i[0]].centroid}')
        print(f'{key}  GLB obstacle clearance {campus.closest(tree, hulls):.3f} m')


def build(path, step):
    district = yibin_outskirts._model()
    ways = {k: pts for k, _, _, pts in district['axes']}
    routes, sweeps, vehicles = [], {}, {}
    for args in layouts(ways):
        item = route(*args)
        routes.append(item)
        hulls, pose, heading = runtime(item, step)
        sweeps[item['id']] = hulls
        vehicles[item['id']] = item['kind'], pose, heading
    roads = np.asarray(district['roads'])
    support(sh.union_all(sh.polygons(roads[(roads[:, :, 1] < -600).all(axis=1)])), sweeps)
    old = campus.read(campus.OUTPUT)['routes']
    old_lines = [sh.LinearRing(np.asarray(r['points'])[:, :2]) for r in old]
    # Every campus hull is within 3 m of its centre line, even on a turn.
    outside = sh.union_all(sh.buffer(old_lines, 3.))
    new_lines = [sh.LinearRing(np.asarray(r['points'])[:, :2]) for r in routes]
    old_gap = min(outside.distance(sh.buffer(line, 3.)) for line in new_lines)
    print(f'From prior campus traffic ≥ {old_gap:.3f} m')
    if old_gap <= 1.:
        raise ValueError('Close to existing campus traffic')
    gap = min(campus.closest(sh.STRtree(a), b, 50.) for a, b in combinations(sweeps.values(), 2))
    print(f'Between new lanes ≥ {gap:.3f} m')
    if gap < 1.:
        raise ValueError('Conflicting movements')
    if path:
        check_scene(path, routes, sweeps, vehicles)
    return dict(campus='yibin', routes=routes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--glb', type=Path)
    parser.add_argument('--step', type=float, default=.25)
    args = parser.parse_args()
    if not 0 < args.step <= .25:
        parser.error('Spacing must be in (0, 0.25] m')
    data = build(args.glb, args.step)
    if args.check:
        if campus.read(args.output) != data:
            raise ValueError('Saved town routes do not match the survey')
    else:
        args.output.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n',
                               encoding='utf8')
    print(f'{len(data["routes"])} verified town routes, {sum(r["count"] for r in data["routes"])} vehicles')


if __name__ == '__main__':
    main()
