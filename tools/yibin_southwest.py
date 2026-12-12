"""Extract the two university parcels west of University Road, offline.

Run from the project root with one OSM map XML as described in outskirts.md.
Only this preparation step requires Shapely and pyproj.
"""

import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from pyproj import Transformer
from shapely import LineString, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_east_bank as east
from yibin_outskirts import _model

SURVEY = ROOT / 'data/yibin/survey'
LIMIT = box(-2999.9, -2999.9, -890, -1220)
MAJOR = {
    1341591647,
    723631026,
    723631027,
    723631025,
    723631028,
    723631029,  # 大学路
    798770370,
    798770371,
    1204663325,
    1237724602,  # 长翠路
    723631115,
    1204663324,
    1204663326,
    1204663327,
    1237724601,
    1238621794,
    1238621795,
}
WIDTH = {
    'secondary': 12.45,
    'primary': 12.45,
    'secondary_link': 6,
    'residential': 5.6,
    'unclassified': 6.5,
    'service': 5.2,
    'footway': 2.6,
    'path': 2.1,
}


def load(xml):
    raw = ET.parse(xml)
    convert = Transformer.from_crs(4326, _model()['crs'], always_xy=True)
    nodes = {
        p.get('id'): convert.transform(float(p.get('lon')), float(p.get('lat')))
        for p in raw.findall('node')
    }

    def tags(w):
        return {kv.get('k'): kv.get('v') for kv in w.findall('tag')}

    ways = {
        int(w.get('id')): (tags(w), [nodes[n.get('ref')] for n in w.findall('nd')])
        for w in raw.findall('way')
    }
    # Four Xihua courtyards and the island in 醉泉湖 each have one inner ring.
    for r in raw.findall('relation'):
        key = int(r.get('id'))
        if key in (9700404, 9700405, 9700406, 9700407, 11901838):
            rings = {w.get('role'): ways[int(w.get('ref'))][1] for w in r.findall('member')}
            yield key, tags(r), Polygon(rings['outer'], [rings['inner']])
    for key, (t, pts) in ways.items():
        if 'highway' in t:
            yield key, t, LineString(pts)
        elif pts[0] == pts[-1] and len(pts) >= 4 and t:
            yield key, t, Polygon(pts)


def triangles(shape):
    """Always use CCW triangles, including for roofs with holes."""
    for p in sh.constrained_delaunay_triangles(shape).geoms:
        if p.area > 0.0001:
            yield list(sh.orient_polygons(p).exterior.coords[:-1])


def block(ident, kind, shape):
    p = sh.orient_polygons(sh.set_precision(shape, 0.01))
    rings = [list(r.coords[:-1]) for r in (p.exterior, *p.interiors)]
    ids = {v: i for i, v in enumerate(p for ring in rings for p in ring)}
    faces = [[ids[q] for q in t] for t in triangles(p)]
    return [ident, kind, rings[0], faces, *rings[1:]]


def ease(value):
    t = np.clip(value, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def formation(urban, flat, roads):
    """Blend from the existing southern grade to broad, flat playing fields."""
    j, i = np.indices((65, 78))
    x, y = (i - 100) * 30, (j - 100) * 30
    points = sh.points(x, y)
    d = sh.distance(urban, points)
    weight = ease((141 - d) / 96)
    # The two previous carriageways and the old northern apron retain their
    # profile. Any new relief transitions occur beyond their shoulders.
    prev = sh.distance(roads, points)
    z = np.array([east._height(v) for v in y[:, 0]])[:, None] + np.zeros_like(x)
    # West of University Road, a shallow grade connects the two school
    # terraces. Extend it around the athletic fields and water surfaces.
    design = np.interp(y, [-3000, -2580, -2080, -1800, -1500], [6.05, 6.05, -5.5, -6.9, -6.9])
    closure = ease((prev - 43) / 127)
    z += closure * (design - z)
    for h, patch in flat:
        s = ease((145 - sh.distance(patch, points)) / 101)
        s *= ease((prev - 43) / 15)
        z += s * (h - z)
    # Keep the urban side of the old footprint unmodified north of the seam.
    delta = ease((-1100 - y) / 96)
    weight *= delta
    return [
        [int(a), int(b), round(float(z[a, b]), 3), round(float(weight[a, b]), 4)]
        for a, b in zip(*np.nonzero(weight > 0.0001))
    ]


def network(ways, zone):
    lines = []
    for key, (t, g) in ways.items():
        kind = t.get('highway')
        if kind not in WIDTH or key in (723631024, 860266822):
            continue
        if key not in MAJOR and g.intersection(zone).length < 12:
            continue
        if key == 1280162895:
            # Only the short continuation below the previous export boundary.
            g = g.intersection(box(-3000, -3000, -900, -1650))
        else:
            g = g.intersection(LIMIT)
        if g.length < 1:
            continue
        lines.append((key, WIDTH[kind], g))
    return lines


def pavement(polygon):
    """Cut paved surfaces along the actual GLO-30 triangle boundaries.

    At this scale the same shared corner may support several surfaces. An
    indexed mesh keeps the offline data small and the export deterministic.
    """
    x, y = np.meshgrid(np.arange(-3000.0, -900.0, 30.0), np.arange(-3000.0, -1230.0, 30.0))
    p = np.stack((x, y), axis=-1).reshape(-1, 1, 2)
    grid = sh.polygons(np.vstack((p + [[0, 0], [30, 0], [30, 30]], p + [[0, 0], [30, 30], [0, 30]])))
    polygon = sh.union_all([p for p in sh.get_parts(polygon) if isinstance(p, Polygon)])
    sh.prepare(polygon)
    cells = grid[sh.intersects(polygon, grid)]
    # A 1 cm planar snap also handles touching road and path outlines.
    clipped = sh.intersection(cells, sh.set_precision(polygon, 0.01), grid_size=0.01)
    tris = sh.get_parts(sh.constrained_delaunay_triangles(clipped))
    tris = sh.orient_polygons(tris[sh.area(tris) > 0.001])
    coords = sh.get_coordinates(tris).reshape(-1, 4, 2)[:, :3]
    v, f = np.unique(np.round(coords.reshape(-1, 2), 2), axis=0, return_inverse=True)
    return [v.tolist(), f.reshape(-1, 3).tolist()]


def planting(urban, blocked, lines):
    """Jittered garden groups and individual roadside trees, in metres."""
    rng = np.random.default_rng(698026920)
    a, b = np.meshgrid(np.arange(-2850.0, -930.0, 12.0), np.arange(-2991.0, -1280.0, 12.0))
    trial = np.stack((a, b), axis=-1).reshape(-1, 2) + rng.uniform(-5, 5, (a.size, 2))
    x, y = trial.T
    wave = np.sin(0.061 * x - 0.03 * y) + 0.41 * np.cos(0.082 * y + 0.104 * x)
    trial = trial[rng.random(len(x)) < 0.27 + 0.17 * wave]
    verge = []
    for i, w, g in lines:
        if w < 5.5:
            continue
        for side in (-1, 1):
            s = g.offset_curve(side * (w / 2 + 4.8))
            for d in np.arange(12, s.length - 3, 15):
                if rng.random() > 0.17:
                    verge.append(s.interpolate(d).coords[0])
    trial = np.vstack((np.asarray(verge), trial))
    points = sh.points(trial)
    valid = sh.contains(urban, points) & ~sh.intersects(blocked.buffer(2.7), points)
    chosen = []
    occupied = set()
    for x, y in trial[valid]:
        # Discourage multiple rows in narrow medians.
        q = round(x / 5), round(y / 5)
        if q in occupied:
            continue
        chosen.append([round(x, 1), round(y, 1)])
        occupied.add(q)
    return chosen


def generate(xml):
    ways = {key: (t, g) for key, t, g in load(xml)}
    district = sh.union_all([ways[k][1] for k in (870022899, 698026920)]).intersection(LIMIT)
    blocks, fields, ponds = [], [], []
    for key, (t, p) in sorted(ways.items()):
        if not isinstance(p, Polygon) or not LIMIT.contains(p):
            continue
        if key in (723639044, 11901838, 685190061, 798770373, 798770374):
            ponds.append((key, p))
        if not district.contains(p.centroid):
            continue
        if 'building' in t or t.get('amenity') == 'college' or key == 738400666:
            blocks.append((key, t.get('building', 'university'), p))
        elif t.get('leisure') in ('pitch', 'track'):
            kind = t.get('sport', 'running')
            fields.append((key, kind, p))

    lines = network(ways, district)
    mass = sh.union_all([p for _, _, p in blocks])
    area = sh.union_all([p for _, _, p in fields])
    water = sh.union_all([p for _, p in ponds])
    old = sh.union_all(
        [LineString(path).buffer(8.0) for path in east.EXTENSIONS]
        + [
            LineString(g).buffer(w / 2 + 1.9)
            for _, _, w, g in _model()['axes']
            if min(x for x, y in g) < -850
        ]
    )
    paved = [g.buffer(w / 2, quad_segs=2) for _, w, g in lines]
    traffic = sh.union_all([p for p, (_, w, _) in zip(paved, lines) if w > 3])
    walk = sh.union_all(paved).union(traffic.buffer(1.36, quad_segs=2))
    closed = sh.union_all([mass, water, area])
    # A 3 cm allowance protects wall and pitch edges after centimetre rounding.
    margins = closed.buffer(0.03, quad_segs=1)
    traffic = traffic.difference(margins).intersection(LIMIT)
    walk = walk.difference(margins.union(traffic)).intersection(LIMIT)
    urban = sh.union_all([district, traffic, walk, water])
    levels = [
        (
            -6.9,
            sh.union_all(
                [p for _, _, p in fields if p.centroid.y > -2400]
                + [p for i, p in ponds if i != 11901838]
            ),
        ),
        (-2.5, ways[11901838][1]),
        (6.05, ways[946212489][1]),
    ]
    keep = sh.union_all([old, closed, traffic, walk])
    assert abs(sum(p.area for _, _, p in blocks) - mass.area) < 0.01
    assert mass.disjoint(old) and mass.intersection(water).area < 0.01
    # Exclude the old Lingang waterway, lanes and occupied courts from any
    # additional crossfall. Their elevations were established independently.
    pads = sh.union_all(
        [
            Polygon(g)
            for key in ('streams', 'roads', 'walks', 'yards')
            for g in _model()[key]
            if min(x for x, y in g) < -850
        ]
    )
    old = old.union(pads)
    result = {
        'osm': _model()['osm'],
        'crs': _model()['crs'],
        'sha256': hashlib.sha256(xml.read_bytes()).hexdigest(),
        'blocks': [block(*b) for b in blocks],
        'fields': [block(*b) for b in fields],
        'water': [block(i, 'water', p) for i, p in ponds],
        'streets': [i for i, _, _ in lines],
        'road': pavement(traffic),
        'path': pavement(walk),
        'formation': formation(urban, levels, old),
        'trees': planting(urban, keep, lines),
    }
    print('Yibin SW', {k: len(v) for k, v in result.items() if isinstance(v, list)})
    print('Pavement triangles', len(result['road'][1]), len(result['path'][1]))
    (SURVEY / 'southwest.json').write_text(
        json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf8'
    )


def check():
    """Check the packaged subset offline, including the previous road profiles."""
    import yibin_outskirts as previous
    import yibin_southwest as sw

    plan = previous.prepare(json.loads((SURVEY.parent / 'site.json').read_text(encoding='utf8')))
    heights = np.asarray(plan['relief']['z'])
    before = heights.copy()
    sw.terrace(heights, *(np.zeros_like(heights) for _ in range(3)))
    changed = np.abs(heights - before)
    data = sw._data()
    trees = sh.points(data['trees'])
    original = sh.union_all([Polygon(p) for _, _, p, _ in _model()['blocks']])
    original = original.union(Polygon(plan['outline']))

    def elevation(v):
        return sw._sample(heights, *np.asarray(v).T)

    plots = []
    print('Grade corrections > 1 mm', (changed > 0.001).sum(), 'max (m)', round(changed.max(), 3))
    for key in ('blocks', 'fields', 'water'):
        patches = []
        for ident, kind, ring, _, *holes in data[key]:
            p = Polygon(ring, holes)
            assert p.is_valid and p.disjoint(original), (key, ident)
            if kind in ('water', 'running', 'soccer'):
                assert np.ptp(elevation(ring)) < 0.001, (key, ident)
            patches.append(p)
        footprint = sh.union_all(patches)
        if key == 'blocks':
            assert sum(p.area for p in patches) - footprint.area < 0.01
        assert all(footprint.intersection(p).area < 0.01 for p in plots)
        plots.append(footprint)
        print(key, len(patches), 'tree clearance (m)', round(sh.distance(trees, footprint).min(), 2))

    for key in ('road', 'path'):
        v, f = (np.asarray(a) for a in data[key])
        t = v[f]
        shapes = sh.polygons(t)
        assert sh.is_ccw(sh.get_exterior_ring(shapes)).all()
        surface = sh.union_all(shapes)
        assert surface.disjoint(original)
        assert all(surface.intersection(p).area < 0.01 for p in plots)
        plots.append(surface)
        if key == 'road':
            assert all(surface.covers(sh.Point(g[-1])) for g in east.EXTENSIONS)
        residual = elevation(v)[f].mean(axis=1) - elevation(t.mean(axis=1))
        assert abs(residual).max() < 0.001, key
        print(key, len(f), 'tree clearance (m)', round(sh.distance(trees, surface).min(), 2))
    assert all(sh.distance(trees, p).min() > 2.5 for p in plots)
    for key in ('roads', 'walks', 'streams', 'yards'):
        v = np.asarray(_model()[key]).reshape(-1, 2)
        residual = elevation(v) - np.minimum(0.0, (v[:, 1] + 600) * 0.008)
        assert abs(residual).max() < 0.001, key
    print('Previous street, yard and water profiles unchanged within 1 mm')


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        check()
    elif len(sys.argv) == 2:
        generate(Path(sys.argv[1]))
    else:
        raise SystemExit('usage: python tools/yibin_southwest.py --check | MAP.osm')
