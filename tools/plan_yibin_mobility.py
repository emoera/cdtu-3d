#!/usr/bin/env python3
"""Build and check the five closed Yibin lanes, in Blender world metres.

Use --check to verify the checked-in points. Pass --glb PATH as well to check
the rendered road, buildings, vegetation and parked vehicles triangle by triangle.
"""

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/yibin'
SURVEY = DATA / 'survey'
OUTPUT = DATA / 'mobility.json'
sys.path.insert(0, str(ROOT / 'src'))
import yibin_junctions  # noqa: E402
import yibin_parking  # noqa: E402
import yibin_training_site  # noqa: E402
import yibin_turning  # noqa: E402

# Length, width, half the distance used to measure direction. Use a full
# rectangle also for the handlebars, rider and rear box on the two-wheelers.
BODY = {'car': (4.80, 2.20, 1.15), 'bike': (2.10, .96, .65)}
STEP = .25
SLAB = (.09, 2.60)
# Coarse plan footprints only. The optional GLB pass includes every mesh.
PROP_RADIUS = {
    'camphor': .4, 'willow': .4, 'plum': .4, 'sapling': .4, 'ginkgo': .4,
    'lamp': .4, 'bollard': .4, 'shelter': 3.4, 'rack': 1.9, 'bench': 1.08,
    'bin': .7, 'notice': 1.5, 'treepit': 1.18, 'hedge': 1.2, 'shrub': 1.2,
    'bamboo': 1.2, 'goldbed': 1.4, 'purplehedge': 1.35, 'topiary': 1.2,
}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def norm(a):
    return np.linalg.norm(a, axis=-1)


def unit(a):
    return a / norm(a)[..., None]


def right(a):
    return a[..., ::-1] * [1., -1.]


def advance(a):
    return np.roll(a, -1, axis=0)


def previous(a):
    return np.roll(a, 1, axis=0)


def straight(a, b, direction, offsets):
    """Join tangent points with optional smooth entry/exit lateral shifts."""
    start, cruising, end = offsets
    length = (b - a) @ direction
    if length <= 0:
        raise ValueError(f'Adjacent fillets overlap near {a}')
    # Zero slope and curvature at each end of a lateral shift. Only the
    # straight in the middle can be coarsened to a 7-m spacing.
    approach = min(.45 * length, 18 * max(1, abs(cruising-start))) if cruising != start else 0
    departure = min(.45 * length, 18 * max(1, abs(end-cruising))) if end != cruising else 0
    for lo, hi, u, v in ((0, approach, start, cruising),
                         (approach, length-departure, cruising, cruising),
                         (length-departure, length, cruising, end)):
        if hi <= lo:
            continue
        t = np.linspace(0, 1, int(np.ceil((hi-lo) / (.55 if u != v else 7))), endpoint=False)
        h = u - start + (v-u) * t**3 * (10 + t * (6*t - 15))
        yield from a + (lo + (hi-lo) * t[:, None]) * direction + h[:, None] * right(direction)


def lane(*legs, radius=5., turns=None):
    """Offset directed survey segments, then inscribe tangent circular arcs.

    Positive offsets are to the right. A triple gives the lateral position
    leaving a bend, on the straight and approaching the following bend.
    """
    axis, offsets = [], []
    for nodes, widths in legs:
        if axis and np.linalg.norm(np.subtract(axis[-1], nodes[0])) > .01:
            raise ValueError('Disconnected survey ways')
        axis.extend(nodes[1:] if axis else nodes)
        if np.isscalar(widths):
            widths = [widths] * (len(nodes)-1)
        if len(widths) != len(nodes)-1:
            raise ValueError('One offset required for each survey segment')
        offsets.extend([(w, w, w) if np.isscalar(w) else w for w in widths])
    if axis[0] != axis[-1]:
        raise ValueError('The road axes must close before smoothing')
    p = np.array(axis[:-1])
    d = unit(advance(p) - p)
    n = right(d)
    # Intersection of the shifted lines. Carry the last turn across the seam.
    theta = np.arctan2((previous(d)*n).sum(axis=1), (previous(d)*d).sum(axis=1))
    if np.any(abs(np.sin(theta)) < 1.e-6):
        raise ValueError('Remove duplicate straight or reversing survey segments')
    corners = np.array([point + np.linalg.solve([n[i-1], n[i]], [offsets[i-1][-1], offsets[i][0]])
                        for i, point in enumerate(p)])
    side = norm(advance(corners) - corners)
    out = []
    starts, arcs = [], []
    for i, angle in enumerate(theta):
        # Limit corner cutting on gradual changes of direction. Leave enough
        # room for the adjoining fillets even on the short survey segments.
        factor = np.tan(abs(angle)/2)
        target = (.24 / (1-np.cos(angle/2)) if abs(angle) < .75
                  else 7.25 if angle > 0 else radius)
        r = max(radius, min(170., target, .44 * min(side[i-1], side[i]) / factor))
        r = (turns or {}).get(tuple(p[i]), r)
        a = corners[i] - r * factor * d[i-1]
        radial = n[i-1] * np.sign(angle) * r
        t = np.linspace(0, angle, int(np.ceil(abs(angle)*r / .55)) + 1)[:, None]
        arc = a + (np.cos(t)-1)*radial - np.sin(t)*right(radial)
        starts.append(a)
        arcs.append(arc)
    for i, arc in enumerate(arcs):
        out.extend(arc[:-1])
        out.extend(straight(arc[-1], starts[(i+1) % len(arcs)], d[i], offsets[i]))
    # Begin halfway along a straight so no stop bar straddles station 0.
    xy = np.round(out, 5)
    start = np.argmax(norm(np.roll(xy, -4, axis=0) - np.roll(xy, 4, axis=0)))
    return np.roll(xy, -start, axis=0)


def layouts(district):
    ways = {k: pts for k, _, _, pts in district['axes']}
    for name in ('campus_m', 'context_m'):
        for f in read(SURVEY / (name+'.geojson'))['features']:
            prop = f['properties']
            if prop['kind'] == 'road':
                ways.setdefault(prop['osm_id'], f['geometry']['coordinates'])
    ring, feeder = ways[1240078037], ways[1240078036]
    workshop = yibin_training_site.road(ways[1240078039])
    gate, dorm, back = ways[1240084674], ways[1280204333], ways[1280204335]
    south, north = ways[723631024], ways[860266822]
    east, west = ways[1237724621], ways[1237724622]

    # The main gate plaza cuts the easterly ring road in two. Use the actual
    # north and south outlets. Drop two collinear nodes and the tiny dogleg
    # directly at the turn into the north gate. No trips over the lake bridge.
    inside = ring[:2] + ring[81:44:-1] + ring[43:41:-1] + ring[40:41]
    if norm(np.subtract(feeder[1], south[9])) > .01 or feeder[-1] != ring[0]:
        raise ValueError('The south feeder no longer meets the ring')
    campus = lane(
        ([south[9], feeder[-1]], [(1.68, 1.85, 1.22)]),
        (inside, [(1.22, 1.76, 1.55)] + [1.55]*(len(inside)-2)),
        (gate[:3], [1.55, 1.21]), (east[4:8], 1.45), (south[:10], 3.90),
        turns={tuple(ring[1]): 6.25, tuple(ring[40]): 6.15,
               tuple(gate[2]): 4.95, tuple(east[7]): 5.68})
    yield 'campus', '仲弘楼、学生活动中心与大学路', 'car', 5.1, 12, campus, [east[4]]

    # Both University Road carriageways are one-way. The leftmost lane is
    # 4.05 m left of each directional axis. Turn only in the paved openings
    # between the median noses, clear of the station island and the curb lane.
    avenue = lane((south[:10], -4.05), ([south[9], north[13]], 1.5),
                  (north[13:20], -4.05), ([north[19], south[0]], 6.3))
    yield 'avenue', '大学路校门与智轨站', 'car', 8.4, 9, avenue, []

    # Use the flared section before the western road end. Shift left along
    # the long eastbound straight before the merge from the campus.
    stadium = lane(
        (east[2:8], [1.69, (1.69, -2.15, -2.15), -2.15, -2.15, -2.15]),
        ([east[7], west[0]], 1.30), (west[:6], 1.77), ([west[5], east[2]], 5.90),
        turns={tuple(east[2]): 5.01, tuple(west[5]): 5.01,
               tuple(east[7]): 6.86, tuple(west[0]): 6.86})
    yield 'stadium', '田径场北侧道路', 'car', 6.5, 7, stadium, []

    # Both two-wheeler loops take the opposite half of the ring road. Ease
    # away from the inside kerbs on the right turns in the 6 m streets.
    training = lane(
        (workshop, [(.68, 1.46, .68), (.68, 1.43, 1.3)] + [1.30]*9
         + [.68, (.68, 1.43, 1.05)]),
        (ring[58:71], 1.48))
    yield 'training', '实训车间与二期宿舍', 'bike', 3.1, 5, training, [ring[58]]

    # Return via 1280204333. The next stretch of 1280204335 narrows where
    # it meets the dormitory and is excluded even for the smaller vehicles.
    residence = lane(
        (back[:7], [(.69, 1.34, 1.18), 1.18, 1.18, 1.18, 1.18, (1.18, 1.34, .69)]),
        (dorm[::-1], [(.69, 1.32, .69)]), (ring[44:53], 1.22))
    yield 'residence', '知行苑北侧与楼间支路', 'bike', 2.85, 4, residence, []


def rectangle(x, y, width, depth, angle):
    t = np.deg2rad(angle)
    d = np.array([np.cos(t), np.sin(t)])
    a, b = d * width/2, right(d) * depth/2
    return sh.Polygon(np.array([x, y]) + [a+b, a-b, -a-b, -a+b])


def site_geometry(plan, district):
    """Assemble the same junctions, returns and revised parking as the web build."""
    yibin_junctions.apply(plan)
    yibin_turning.mend_walk(plan)
    yibin_parking.apply(plan)
    yibin_turning.round_returns(plan)
    layer = next(s for s in plan['surfaces'] if s['label'] == '车行路')
    # South of Y=-600 the municipal roads start descending. Exclude every
    # non-level triangle from this campus plan, including ones across the grade break.
    outside = np.asarray(district['roads'])
    level = outside[(outside[:, :, 1] >= -600).all(axis=1)]
    road = sh.union_all(sh.polygons(np.vstack([np.asarray(layer['v'])[layer['f']], level])))
    objects = [rectangle(*b['pose'][:2], *b['size'][:2], b['pose'][2]) for b in plan['buildings']]
    objects.extend(sh.LineString(line).buffer(4.66) for line in plan['bridges'])
    objects.extend(sh.Point(xy).buffer(.4) for xy in district['trees'])
    for kind, x, y, z, angle, scale, *_ in plan['props']:
        if kind == 'car' and z >= .13:
            objects.append(rectangle(x, y, 2.14*scale, 5*scale, angle))
        elif kind in PROP_RADIUS:
            objects.append(sh.Point(x, y).buffer(PROP_RADIUS[kind]*scale))
        elif kind in ('bike', 'scooter'):
            objects.append(rectangle(x, y, scale, 2.15*scale, angle))
    return layer['z'], road, objects


def sweep(xy, kind):
    """Whole-body hull between successive stations, including the closing turn."""
    line = sh.LinearRing(xy)
    delta = advance(xy)-xy
    ds = norm(delta)
    if not line.is_simple or ds.min() <= .02 or ds.max() > 10:
        raise ValueError('Invalid closed lane or spacing')
    # Twice the area of the triangle of three successive centres.
    area2 = abs((previous(delta) * right(delta)).sum(axis=1))
    radii = previous(ds) * ds * norm(previous(delta)+delta) / (2*np.maximum(area2, 1.e-12))
    if radii.min() < 4.6 or np.any((ds > .7) & (radii < 10)):
        raise ValueError('Turn too tight or undersampled')
    length, width, look = BODY[kind]
    arc = np.r_[0, ds.cumsum()]
    s = np.linspace(0, arc[-1], int(np.ceil(arc[-1]/STEP)), endpoint=False)

    def sample(distance):
        return np.column_stack([np.interp(distance % arc[-1], arc, np.r_[v, v[0]]) for v in xy.T])

    direction = unit(sample(s+look) - sample(s-look))
    u, v = direction*length/2, right(direction)*width/2
    corners = sample(s)[:, None] + np.stack((u+v, u-v, -u-v, -u+v), axis=1)
    swept = sh.convex_hull(sh.multipoints(np.concatenate([corners, advance(corners)], axis=1)))
    # A centreline can be simple yet double back close enough for a body to
    # overlap another arm. Exclude adjacent poses, also across the loop seam.
    i, j = sh.STRtree(swept).query(swept, 'intersects')
    ds = abs(s[i]-s[j])
    if np.minimum(ds, line.length-ds).max() > (6. if kind == 'car' else 3.):
        raise ValueError('Non-adjacent parts of the same lane overlap')
    print(f'{line.length:.2f} m, R ≥ {radii.min():.3f} m, {len(swept)} hulls', end='')
    return line, s, swept


def stops(plan, line, s, swept, junctions):
    # On University Road use the stop bars ahead of the two zebra crossings.
    # On campus take the first stripe touched by the vehicle's leading edge.
    marks = [rectangle(x, y, w, h, a) for x, y, w, h, a, mat, _ in plan['markings']
             if mat == 'roadpaint' and w in (.41, .46, 3.85)]
    ids = np.unique(sh.STRtree(swept).query(marks, 'intersects')[1])
    stations = []
    if len(ids):
        if ids[0] == 0 or ids[-1] == len(s)-1:
            raise ValueError('Place station zero away from a crossing')
        for indices in np.split(ids, np.where(np.diff(ids) > 1)[0]+1):
            stations.append(s[indices[0]] - 1.15)
    # Give way before joining the ring or turning onto the public road.
    for point in junctions:
        stations.append(line.project(sh.Point(point)) - 8.5)
    if any(not 0 < t < line.length for t in stations):
        raise ValueError('Stop outside route')
    if stations:
        stopped = swept[np.searchsorted(s, stations)-1]
        if closest(sh.STRtree(marks), stopped) < .8:
            raise ValueError('Stopped body encroaches on crossing or stop bar')
    return [dict(s=round(t, 2), dwell=1.4, type='crossing') for t in sorted(stations)]


def edge_segments(road):
    edges = []
    for part in sh.get_parts(sh.boundary(road)):
        pts = np.asarray(part.coords)
        edges.append(sh.linestrings(np.stack((pts[:-1], pts[1:]), axis=1)))
    return sh.STRtree(np.concatenate(edges))


def closest(tree, objects, limit=4.):
    _, distances = tree.query_nearest(objects, all_matches=False, max_distance=limit, return_distance=True)
    return distances.min(initial=limit)


def build():
    district = yibin_junctions.district(read(SURVEY / 'outskirts.json'))
    plan = read(DATA / 'site.json')
    z, road, objects = site_geometry(plan, district)
    sh.prepare(road)
    edges = edge_segments(road)
    stationary = sh.STRtree(objects)
    routes, hulls = [], {}
    for key, name, kind, speed, count, xy, junctions in layouts(district):
        print(key, end='  ')
        line, s, swept = sweep(xy, kind)
        gap = closest(edges, swept)
        print(f', curb ≥ {gap:.3f} m')
        if gap < .35 or not sh.covers(road, swept).all():
            raise ValueError(f'{key} leaves the road or approaches the curb')
        if len(stationary.query(swept, 'intersects')[0]):
            raise ValueError(f'{key} overlaps a building, bridge, parked vehicle or street fixture')
        points = np.column_stack([xy, np.full(len(xy), z)]).tolist()
        routes.append(dict(id='yibin-'+key, name=name, kind=kind, points=points,
                           speed=speed, count=count, stops=stops(plan, line, s, swept, junctions)))
        hulls[key] = swept
    clearance = min(closest(sh.STRtree(a), b) for a, b in combinations(hulls.values(), 2))
    print(f'Minimum between different lanes {clearance:.3f} m')
    if clearance < .75:
        raise ValueError('Conflicting traffic movements')
    return routes, hulls


def web_triangles(path, near):
    """Read the project's packed GLB profile, preserving hierarchy and instances."""
    import check_glb

    data = path.read_bytes()
    doc, views = check_glb.parse(data)

    def values(index):
        a = doc['accessors'][index]
        start = views[a['bufferView']][0] + a.get('byteOffset', 0)
        dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        count = a['count'] * {'SCALAR': 1, 'VEC3': 3}[a['type']]
        return np.frombuffer(data, dtype, count, start).reshape(-1, 3)

    meshes = []
    for mesh in doc['meshes']:
        parts = []
        for part in mesh['primitives']:
            material = doc['materials'][part['material']]['name']
            i = part['attributes']['POSITION']
            bounds = doc['accessors'][i]
            lo, hi = np.array(bounds['min']), np.array(bounds['max'])
            parts.append((material, (hi+lo)/2, (hi-lo)/2, values(i), values(part['indices'])))
        meshes.append(parts)

    # glTF (x, y, z) -> Blender (x, -z, y).
    world = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    # Ignore only the moving subtrees named in this exact GLB. Check parked
    # vehicles, world meshes and all other road furniture normally.
    config = doc['scenes'][doc.get('scene', 0)].get('extras', {}).get('cdtuTraffic', {})
    moving = {a['name'] for lane in config.get('lanes', []) for a in lane['actors']}
    stack = [(i, world) for i in doc['scenes'][doc.get('scene', 0)]['nodes']]
    parked = replaced = 0
    while stack:
        i, parent = stack.pop()
        node = doc['nodes'][i]
        if node.get('name') in moving and 'mesh' not in node:
            continue
        matrix = parent @ check_glb.transform(node)
        stack.extend((j, matrix) for j in node.get('children', []))
        if 'mesh' not in node:
            continue
        name = node['name']
        if name.startswith('car · '):
            # Same split as yibin_traffic.animate. Retain the recessed bays.
            if matrix[2, 3] < .13:
                replaced += 1
                continue
            parked += 1
        rot, shift = matrix[:3, :3], matrix[:3, 3]
        for mat, center, radius, vertices, indices in meshes[node['mesh']]:
            c, r = rot @ center + shift, abs(rot) @ radius
            if c[2]-r[2] > SLAB[1] or c[2]+r[2] < .07:
                continue
            if not near.intersects(sh.box(*(c-r)[:2], *(c+r)[:2])):
                continue
            yield name, mat, (vertices @ rot.T + shift)[indices]
    print(f'GLB static car nodes retained {parked}, replaced by traffic {replaced}')


def obstacle_footprints(tri):
    """Clip overhanging branches and other triangles to the clearance slab."""
    # A clipped triangle is convex. Its vertices are the original ones in the
    # slab and the intersections of the edges with the two bounding planes.
    h = tri[:, :, 2]
    xy = tri[:, :, :2]
    step = np.roll(tri, -1, axis=1) - tri
    dz = step[:, :, 2]
    candidates = [xy]
    masks = [(h >= SLAB[0]) & (h <= SLAB[1])]
    for z in SLAB:
        t = np.divide(z-h, dz, out=np.zeros_like(h), where=dz != 0)
        masks.append((dz != 0) & (t >= 0) & (t <= 1))
        candidates.append(xy + t[:, :, None] * step[:, :, :2])
    valid = np.concatenate(masks, axis=1)
    vertices = np.concatenate(candidates, axis=1)
    # Pad each row with a repeated point from the same convex polygon.
    first = vertices[np.arange(len(tri)), valid.argmax(axis=1)]
    vertices = np.where(valid[:, :, None], vertices, first[:, None])
    return sh.convex_hull(sh.multipoints(vertices))


def verify_glb(path, routes, hulls):
    """Check tire support and a conservative full-height solid envelope."""
    z = routes[0]['points'][0][2]
    lanes = [sh.LinearRing(np.asarray(r['points'])[:, :2]) for r in routes]
    near = sh.union_all(sh.buffer(lanes, 5.))
    sh.prepare(near)
    asphalt, objects, labels = [], [], []
    for name, material, tri in web_triangles(path, near):
        if material == 'asphalt':
            level = (abs(tri[:, :, 2] - z) < 1.e-5).all(axis=1)
            asphalt.append(tri[level, :, :2])
        # Painted lines end at z=.0845 m, just below the clearance slab.
        lo, hi = tri.min(axis=1), tri.max(axis=1)
        ids = np.flatnonzero((hi[:, 2] > SLAB[0]) & (lo[:, 2] < SLAB[1]))
        boxes = sh.box(*(lo[ids, :2]-.0001).T, *(hi[ids, :2]+.0001).T)
        ids = ids[sh.intersects(near, boxes)]
        if len(ids):
            objects.append(obstacle_footprints(tri[ids]))
            labels.extend([name] * len(ids))
    floor = sh.union_all(sh.polygons(np.vstack(asphalt)))
    sh.prepare(floor)
    sweeps = np.concatenate(list(hulls.values()))
    if not sh.covers(floor, sweeps).all():
        raise ValueError(f'Body footprint beyond the level GLB asphalt at z={z}')
    tree = sh.STRtree(np.concatenate(objects))
    rows, cols = tree.query(sweeps, 'intersects')
    if len(rows):
        raise ValueError(f'GLB collision with {labels[cols[0]]} at {sweeps[rows[0]].centroid}')
    gap = closest(tree, sweeps)
    print(f'GLB {len(sweeps)} swept hulls, {len(labels)} nearby triangles, clearance ≥ {gap:.3f} m')
    if gap < .25:
        raise ValueError('Insufficient clearance from GLB obstacles')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='check the saved loops without writing')
    parser.add_argument('--glb', type=Path, help='Yibin web GLB for triangle clearance checks')
    args = parser.parse_args()
    routes, hulls = build()
    if args.glb:
        verify_glb(args.glb, routes, hulls)
    data = read(OUTPUT) if OUTPUT.exists() else dict(campus='yibin', routes=[])
    if data['campus'] != 'yibin':
        raise ValueError('Wrong campus file')
    ids = {item['id'] for item in routes}
    if args.check:
        if [item for item in data['routes'] if item['id'] in ids] != routes:
            raise ValueError('Saved routes differ from calculated geometry')
    else:
        # Keep independently built town traffic when updating campus lanes.
        data['routes'] = routes + [item for item in data['routes'] if item['id'] not in ids]
        OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf8')
    print(f'{len(routes)} verified campus routes, {sum(r["count"] for r in routes)} vehicles')


if __name__ == '__main__':
    main()
