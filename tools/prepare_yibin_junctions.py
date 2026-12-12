"""Re-cut the five terminal caps and the University Road feeder in survey metres.

The two source meshes have different triangulations. Keep their triangles
outside these local cuts and make one shared profile across each cut. Only
this offline step needs GEOS. Blender reads the small set of changed faces.
"""
import argparse
import json
import sys
from math import atan2, degrees, hypot
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import LineString, Point, Polygon, box
from shapely.affinity import rotate

DATA = Path(__file__).resolve().parents[1] / 'data/yibin'
sys.path.insert(0, str(DATA.parents[1] / 'src'))
from yibin_junctions import signature  # noqa: E402

SURVEY = DATA / 'survey'
OUTPUT = SURVEY / 'junctions.json'
STREET, WALK, KERB = '车行路', '石材广场及步道', '路缘石'


def rect(x, y, w, h, yaw):
    return rotate(box(x-w/2, y-h/2, x+w/2, y+h/2), yaw, (x, y))


# Orient each cut along the arms so it meets both footways almost squarely.
NORTH = rect(509.5, 132, 63, 54, -20.6)
FEEDER = rect(257, -412.4, 48, 47, 45.4)
SEAMS = (rect(127, -545, 47, 46, 45.4), rect(625, 82, 35, 14, -20.33))
CUTS = sh.union_all([NORTH, FEEDER, *SEAMS])


def mesh(item):
    return [[item['v'][i] for i in face] for face in item['f']]


def local_road(axes, old, window):
    # Replace the unconnected circular ends along the through routes. At the
    # edge follow the exact original mesh, including its rounding precision.
    edge = window.buffer(9)
    interior = window.buffer(-3)
    linework = sh.union_all([g.buffer(w/2) for g, w in axes.values() if g.intersects(edge)])
    road = old.intersection(edge).difference(interior).union(linework.intersection(interior))
    if window in SEAMS:
        return road
    if window == NORTH:
        # Fill the small enclosed void between the four OSM junction nodes.
        south = axes[1237724621][0].coords
        north = axes[1237725574][0].coords
        road = road.union(Polygon([south[7], south[8], *north]))
    # Round the four returns and median noses separately. A single closing
    # radius wider than half a median would erase the entire planting strip.
    gaps = []
    for gap in sh.get_parts(edge.difference(road)):
        if gap.area < .1:
            continue
        radius = 1.65 if gap.distance(window.centroid) < (17 if window == NORTH else 8) else 4.6
        gaps.append(gap.buffer(-radius).buffer(radius, quad_segs=6))
    return road.union(interior.difference(sh.union_all(gaps)))


def replacement(triangles, finish):
    """Retriangulate only old faces hit by the cut, retaining their outer rim."""
    polygons = [Polygon(t) for t in triangles]
    remove = [i for i, poly in enumerate(polygons) if poly.intersects(CUTS)]
    original = sh.union_all([polygons[i] for i in remove])
    patch = original.difference(CUTS).union(finish)
    faces = []
    for t in sh.constrained_delaunay_triangles(sh.set_precision(patch, .001)).geoms:
        if t.area > .000005:
            coords = sh.orient_polygons(t).exterior.coords[:3]
            faces.append([[round(x, 3), round(y, 3)] for x, y in coords])
    return dict(remove=remove, insert=faces, sha256=signature(triangles, remove))


def geometry(plan, district):
    source = {s['label']: mesh(s) for s in plan['surfaces'] if s['label'] in (STREET, WALK, KERB)}
    for key in ('roads', 'walks'):
        source[key] = district[key]
    old = sh.union_all([Polygon(t) for k in (STREET, 'roads') for t in source[k]])
    axes = {k: (LineString(p), w) for k, _, w, p in district['axes']}
    axes[1240078036] = LineString(dict(district['existing'])[1240078036]), 8
    roads = sh.union_all([local_road(axes, old, window) for window in (NORTH, FEEDER, *SEAMS)])
    # Give the new kerbs and footways actual side faces. These sites all lie
    # above Y=-600, on the same flat grade as the nearby campus surfaces.
    kerbs = roads.buffer(.19, quad_segs=3)
    walks = roads.buffer(2.35, quad_segs=4)
    layers = {STREET: roads, WALK: walks.difference(kerbs), KERB: kerbs.difference(roads)}
    return {name: replacement(v, layers.get(name, Polygon()).intersection(CUTS))
            for name, v in source.items()}


def markings(plan, district):
    """Divided carriageways have white lane lines. The feeder is two-way."""
    paths = {k: p for k, _, _, p in district['axes']}
    cross, west = paths[1237724621], paths[1237724622]
    south, north = paths[723631024], paths[860266822]
    feeder = dict(district['existing'])[1240078036]
    east = paths[1237725572]
    # Origin at the mouth, vector pointing away from the junction. Positive
    # lateral offsets are on the right for traffic entering the junction.
    arms = [
        (south[0], south[1], 12.5, False), (north[-2], north[-3], 12.5, True),
        (cross[7], cross[6], 8, True), (west[0], west[1], 8, False),
        (cross[8], cross[9], 8, False), (east[-1], east[-2], 8, True),
        (south[9], south[10], 12.5, False), (north[13], north[12], 12.5, True),
        (south[9], south[8], 12.5, True), (north[13], north[14], 12.5, False),
        (feeder[1], feeder[2], 8, True),
    ]
    remove, insert = [], []
    overlap = sh.union_all([LineString(cross[7:9]), LineString(feeder[:2])]).buffer(7)
    divided = sh.union_all([LineString(cross), LineString(west)])
    for i, mark in enumerate(plan['markings']):
        x, y, w, h, a, tint, z = mark
        if (w,h) != (3.3,.135):
            continue
        center = Point(x, y)
        if overlap.contains(center) or any(
            center.distance(LineString([p, q])) < 2.15 and center.distance(Point(p)) <
            (25 if incoming else (10.5 if width == 8 else 9.0))
            for p,q,width,incoming in arms
        ):
            remove.append(i)
        elif tint == 'yellowline' and divided.distance(center) < .1:
            remove.append(i)
            insert.append([x,y,w,h,a,'roadpaint',z])
    for p, q, width, incoming in arms:
        x, y = p
        dx, dy = q[0]-x, q[1]-y
        length = hypot(dx, dy)
        dx, dy = dx/length, dy/length
        angle = round(degrees(atan2(dy,dx)),3)

        def stripe(t, side, w, h, color='roadpaint'):
            insert.append([round(x+dx*t-dy*side,3), round(y+dy*t+dx*side,3),
                           round(w,3),h,angle,color,.082])

        if incoming:
            two_way = q == feeder[2]
            stop = 9.6 if width > 8 else 11.8
            stripe(stop, 2 if two_way else 0, .41, 3.58 if two_way else width-.48)
            for side in ((-2.05,2.05) if width > 8 else (0,)):
                stripe((stop+22)/2, side, 21.2-stop, .16, 'yellowline' if two_way else 'roadpaint')
        # Continue the two-lane cross street across the old map cut.
        if p == east[-1]:
            for t in range(28, int(length-9), 8):
                stripe(t, 0, 3.3, .135)
        if p == cross[8] and not incoming:
            last = max((u-x)*dx+(v-y)*dy for u,v,*_ in insert if LineString([p,q]).distance(Point(u,v)) < .1)
            while last+8 < length-9:
                last += 8
                stripe(last, 0, 3.3, .135)
    return dict(remove=remove, insert=insert, sha256=signature(plan['markings'], remove))


def generate():
    plan = json.loads((DATA/'site.json').read_text())
    district = json.loads((SURVEY/'outskirts.json').read_text())
    return {'osm': district['osm'], 'surfaces': geometry(plan, district),
            'markings': markings(plan, district)}


def check():
    """Validate the assembled meshes and the actual animated routes."""
    import yibin_outskirts as context
    from yibin_traffic import _routes

    plan = context.prepare(json.loads((DATA/'site.json').read_text()))
    district = context._model()
    assert not district['transitions']
    assert CUTS.disjoint(Polygon(plan['outline']))
    layers = {s['label']: mesh(s) for s in plan['surfaces'] if s['label'] in (STREET, WALK, KERB)}
    layers[STREET] += district['roads']
    layers[WALK] += district['walks']
    surfaces = {}
    for name, triangles in layers.items():
        faces = [Polygon(t) for t in triangles]
        assert all(t.exterior.is_ccw and t.area > 0 for t in faces)
        surface = sh.union_all(faces)
        # The original college-wide kerbs sit on paving. Inside the four
        # cuts the top faces are all disjoint, including the 19 cm kerbs.
        local = CUTS.buffer(-.005).intersection(surface)
        for previous in surfaces.values():
            assert local.intersection(previous).area < .001
        surfaces[name] = surface
    road = surfaces[STREET]
    sh.prepare(road)
    paint = [rect(x,y,w,h,a) for x,y,w,h,a,m,z in plan['markings']
             if z == .082 and CUTS.distance(Point(x,y)) < 85]
    assert all(road.contains(p) for p in paint)
    assert sum(p.area for p in paint) - sh.union_all(paint).area < .0001
    # No sampled vehicle footprint should pass over a kerb or old cap.
    # Test the same conservative 5.3 x 2.08 m rectangle for all vehicles.
    count = 0
    nearby = CUTS.buffer(4)
    sh.prepare(nearby)
    for way, trip in _routes(np.arange(1440)/24):
        mask = sh.contains_xy(nearby, *trip[:, :2].T)
        if not mask.any():
            continue
        x, y, yaw = trip[mask].T
        dx, dy = np.sin(yaw), -np.cos(yaw)
        corners = np.stack([np.stack([x+dx*u-dy*v, y+dy*u+dx*v], axis=-1)
                            for u,v in ((-2.65,-1.04),(2.65,-1.04),(2.65,1.04),(-2.65,1.04))], axis=1)
        footprints = sh.polygons(corners)
        miss = footprints[~sh.contains(road, footprints)]
        assert len(miss) == 0, (way, miss[0].difference(road))
        count += len(corners)
    assert count
    print('Verified 5 joins, 2 junctions,', len(paint), 'markings and', count, 'vehicle positions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not args.check:
        OUTPUT.write_text(json.dumps(generate(), ensure_ascii=False, separators=(',', ':'))+'\n')
    check()
