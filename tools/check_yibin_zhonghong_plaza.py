"""Check the Zhonghong forecourt, including the final web and movie paths.

Run python tools/check_yibin_zhonghong_plaza.py from the repository root.
Use the site-plan dependencies in requirements.txt, including NumPy and
Shapely >= 2.1 with GEOS >= 3.12 for coverage checks. No Blender, images,
network connections or writes to the site plan are required.
"""
from collections import Counter
from copy import deepcopy
from itertools import pairwise
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_zhonghong as hall
import yibin_zhonghong_plaza as plaza
import yibin_outskirts
import yibin_parking
import yibin_turning
import yibin_north_spur

WALK = '石材广场及步道'
RIM = '仲弘楼 · 种植池压边石'


def layers(plan):
    return {s['label']: s for s in plan['surfaces']}


def coords(item, pose):
    return np.array([hall._local(pose, *p) for p in item['v']])


def geometry(item, pose, full=False):
    """Check every triangle then union just the portion near the court."""
    points = coords(item, pose)
    tris = points[item['f']]
    polys = sh.polygons(tris)
    if full:
        assert sh.is_ccw(sh.linearrings(tris)).all(), item['label']
        assert sh.coverage_is_valid(polys), item['label']
        # Match all exposed edges to exactly one side face.
        edges = Counter(tuple(sorted(p)) for f in item['f'] for p in pairwise((*f, f[0])))
        assert max(edges.values()) == 2
        rim = Counter(tuple(sorted(p)) for r in item['rings'] for p in pairwise(r))
        assert rim == Counter(p for p, n in edges.items() if n == 1)
        assert all(r[0] == r[-1] for r in item['rings'])
    return sh.union_all(polys[sh.intersects(polys, box(-20, 0, 30, 41))])


def grove(walk, pose):
    points = coords(walk, pose)
    lawn, = (Polygon(points[r]) for r in walk['rings']
             if 20 < len(r) < 30 and Polygon(points[r]).contains(Point(-6, 20)))
    return lawn


def check():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    yibin_outskirts.prepare(plan)
    pose = hall._frame(plan)
    north = hall._frame(plan, hall.NORTH)
    ref = deepcopy(layers(plan))
    old = deepcopy(plan['props'])
    plaza.prepare(plan)
    new = layers(plan)
    snapshot = deepcopy((new, plan['props']))
    plaza.prepare(plan)
    assert snapshot == (new, plan['props']), 'Double application changed the preset'
    assert {key for key in new if new[key] != ref[key]} == {WALK, RIM}
    for key, count in ((WALK, 13), (RIM, 39)):
        before, after = ref[key], new[key]
        assert before['rings'] == after['rings'] and before['f'] == after['f']
        touched = [p for p, q in zip(before['v'], after['v'], strict=True) if p != q]
        assert len(touched) == count
        assert all(8 < hall._local(pose, *p)[0] < 11 for p in touched)
    lawn, previous = grove(new[WALK], pose), grove(ref[WALK], pose)
    path = geometry(new[WALK], pose, True)
    prior = geometry(ref[WALK], pose)
    rim = geometry(new[RIM], pose, True)
    assert lawn.within(previous.buffer(1e-8))
    assert prior.difference(path).area < 1e-6
    assert path.difference(prior).symmetric_difference(previous.difference(lawn)).area < 1e-6
    # Keep the original grass and other islands beyond the old grove.
    before_rim = geometry(ref[RIM], pose)
    assert before_rim.symmetric_difference(rim).difference(previous.buffer(.21)).area < 1e-7
    assert abs(previous.area-lawn.area-178.55) < .02
    assert rim.intersection(lawn).area < 1e-7
    assert lawn.boundary.difference(rim.buffer(1.e-7)).length < 1e-7
    assert rim.covers(lawn.buffer(.177).difference(lawn).buffer(-1.e-7))
    assert new[WALK]['z'] == .134 and new[RIM]['z'] == .207
    print('Grass area %.2f -> %.2f m². Added %.2f m² at %.3f m' %
          (previous.area, lawn.area, previous.area-lawn.area, new[WALK]['z']))
    reserved = [box(x0, y0, x1, y1).buffer(.016) for x0, x1, y0, y1, _ in hall.BEDS]
    for x, y, length, width, h, along in hall.BLOCKS:
        a, b = (length/2, width/2) if along else (width/2, length/2)
        reserved.append(box(x-a, y-b, x+a, y+b).buffer(.019))
    for i, pad in enumerate(reserved):
        assert path.covers(pad) and rim.disjoint(pad), ('Unsupported', i)
        assert not any(pad.intersects(other) for other in reserved[:i]), ('Overlap', i)
    solids = sh.union_all(reserved)
    routes = [
        box(16.65, 7.3, 19.5, 32.5),
        box(-6.5, 7.65, -.5, 11.78),
        Polygon([hall._local(pose, *hall._world(north, x, y))
                 for x, y in ((-12.4, -29.), (-4.5, -29.), (-4.5, -19.), (-12.4, -19.))]),
    ]
    for i, route in enumerate(routes):
        assert path.covers(route), ('route finish', i, route.difference(path).area)
        assert solids.disjoint(route) and rim.disjoint(route), ('intrusion', i)
    # Approximate visible ground in the wide view from fit_yibin_zhonghong.
    foreground = Polygon([(-2., 10.5), (3.76, 28.7), (8.4, 32.5), (17, 26.4), (17, 11)])
    assert path.covers(foreground) and rim.disjoint(foreground)
    print('4 beds, 4 seats and 3 approaches on paving. Clear straight route 2.85 m')
    moved = Counter()
    for a, b in zip(old, plan['props'], strict=True):
        assert a[0] == b[0] and a[5:] == b[5:]
        if a == b:
            continue
        kind, x, y, z, heading, scale = b[:6]
        u, v = hall._local(pose, x, y)
        assert not hall.clears(plan, x, y), (kind, 'discarded', u, v)
        moved[kind] += 1
        if kind in ('camphor', 'shrub', 'topiary'):
            point = Point(*hall._local(pose, *a[1:3]))
            assert previous.covers(point) and not lawn.contains(point)
            assert lawn.covers(Point(u, v).buffer(.49*scale)), (kind, u, v)
            assert z == 0
        else:
            w, d = {'bike': (.72, 1.93), 'scooter': (.72, 2.), 'rack': (3.6, .46),
                    'notice': (3.11, .63), 'bin': (.95, .95)}[kind]
            outline = box(-w/2, -d/2, w/2, d/2)
            rect = translate(rotate(outline, heading-pose[2]), u, v)
            assert path.covers(rect) and rim.disjoint(rect) and solids.disjoint(rect), (kind, u, v)
            assert z == new[WALK]['z']
    assert moved == Counter(camphor=3, shrub=46, topiary=1, rack=3,
                            scooter=6, bike=6, notice=1, bin=1)
    print('Reseated', dict(moved), 'Other prop rows unchanged')
    plantrows = hall.props(plan)
    assert Counter(p[0] for p in plantrows) == Counter(hedge=36, topiary=3)
    for kind, x, y, z, a, scale, *_ in plantrows:
        u, v = hall._local(pose, x, y)
        bed, = [pad for pad in hall.BEDS if pad[0] < u < pad[1] and pad[2] < v < pad[3]]
        assert abs(z-(new[WALK]['z']+bed[4])) < .001
        assert box(bed[0]+.2, bed[2]+.2, bed[1]-.2, bed[3]-.2).covers(Point(u, v))
    print('Rooted new rows', dict(Counter(r[0] for r in plantrows)))
    # Validate after each downstream surface edit used in the movie and GLB.
    yibin_turning.mend_walk(plan)
    yibin_parking.apply(plan)
    yibin_turning.round_returns(plan)
    for build in ('web', 'movie'):
        if build == 'movie':
            yibin_north_spur.reshape(plan)
        walk = layers(plan)[WALK]
        check = geometry(walk, pose, True)
        assert grove(walk, pose).equals(lawn) and check.covers(foreground)
        assert all(check.covers(g) for g in [*routes, *reserved])
        print(build, len(walk['f']), 'paving faces, checks passed')


if __name__ == '__main__':
    check()
