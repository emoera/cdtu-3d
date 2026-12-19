"""Furnish the three southern University Road loops, in Blender survey metres.

No GIS packages are needed at build time. The kerb follows the finished road
triangles, not the vehicle path. Widths and street furniture are illustrative.
"""
import json
from itertools import groupby
from math import atan2, ceil, cos, floor, hypot, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import campuskit as kit
import yibin_outskirts as outskirts
from yibin_precinct_edge import _clump

ROUTES = Path(__file__).resolve().parents[1] / 'data/yibin/town-mobility.json'
TITLE = '大学城街景 · '
PAINT = '交通标线 · 大学城'
AVENUE = (723631024, 860266822)
# Street views in viewer.js translated to Blender XYZ. Keep the foreground
# clear throughout the initial give-way and turn, not just at time zero.
VIEWS = (
    ((-641, -1282, 11), ((-562, -1230), (-590, -1253), (-604, -1240),
                         (-619, -1254), (-606, -1266), (-606, -1276))),
    ((-374, -993, 4), ((-359, -991), (-347, -1003), (-344, -1008))),
    ((-771, -1483, 0), ((-783, -1472), (-794, -1466), (-803, -1450))),
    ((5, -876, 2), ((8, -892), (2, -888), (-2, -886), (-9, -893))),
)


def _point(x, y, z):
    return x, y, outskirts._grade(y) + z


def _frame(p, q):
    """Local abscissa along the street, positive ordinates to its left."""
    x, y = p
    dx, dy = q[0]-x, q[1]-y
    length = hypot(dx, dy)
    c, s = dx/length, dy/length

    def xy(u, v=0.):
        return x+u*c-v*s, y+u*s+v*c

    return length, atan2(dy, dx), xy


def _pad(b, xy, u, v, w, d, h, mat):
    b.face([_point(*xy(u+i*w, v+j*d), h)
            for i, j in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))], mat)


def _surface(polygons):
    vertices, faces = [], []
    for polygon in polygons:
        start = len(vertices)
        vertices.extend((x, y, 0.) for x, y in polygon)
        faces.append(tuple(range(start, len(vertices))))
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=all(len(f) == 3 for f in faces))
    return lambda x, y: tree.ray_cast((x, y, 1.), (0., 0., -1.), 2.)[0] is not None


def _near_routes():
    rows = json.loads(ROUTES.read_text(encoding='utf8'))['routes']
    points = [p for r in rows for p in r['points']]
    tree = KDTree(len(points))
    for i, (x, y, _) in enumerate(points):
        tree.insert((x, y, 0.), i)
    tree.balance()
    return lambda x, y: y < -635 and tree.find((x, y, 0.))[2] < 34.


def _in_view(x, y, height, radius):
    for (a, b, h), targets in VIEWS:
        if hypot(x-a, y-b) > 110:
            continue
        for u, v in targets:
            dx, dy = u-a, v-b
            t = min(1., max(0., ((x-a)*dx + (y-b)*dy)/(dx*dx+dy*dy)))
            if (h + t*(outskirts._grade(v)-h) < outskirts._grade(y)+height
                    and hypot(x-a-t*dx, y-b-t*dy) < radius+2.5*t):
                return True
    return False


def _boundary(tris):
    """Cancel internal edges of the finished, triangulated surface."""
    edges = set()
    for tri in tris:
        for p, q in zip(tri, tri[1:]+tri[:1]):
            edge = tuple(p), tuple(q)
            if edge[::-1] in edges:
                edges.remove(edge[::-1])
            else:
                edges.add(edge)
    return sorted(edges)


def _skirt(b, d, near, road, ground):
    # External walks used to be a sheet 24.6 cm above the grass. Close
    # only the bank side. The bevel facing the asphalt is made separately.
    for p, q in _boundary(d['walks']):
        if min(p[1], q[1]) > -630:
            continue
        length, _, xy = _frame(p, q)
        n = max(1, ceil(length/14.))
        for j in range(n):
            mid = length*(j+.5)/n
            if not near(*xy(mid)) or road(*xy(mid, -.06)):
                continue
            start, end = xy(j*length/n), xy((j+1)*length/n)
            b.face([(*start, ground(*start)-.05), (*end, ground(*end)-.05),
                    _point(*end, .134), _point(*start, .134)], 'town_granite')


def _kerbs(b, d, near, walk):
    # The union leaves junctions open, including irregular median noses.
    edges = _boundary(d['roads'])
    normals = {}
    for p, q in edges:
        a = atan2(q[1]-p[1], q[0]-p[0])
        normals[p, q] = sin(a), -cos(a)
    before = {q: v for (p, q), v in normals.items()}
    after = {p: v for (p, q), v in normals.items()}

    def join(u, v):
        f = max(.38, 1.+u[0]*v[0]+u[1]*v[1])
        return (u[0]+v[0])/f, (u[1]+v[1])/f

    def end(p, normal):
        x, y = p
        u, v = normal
        return [_point(x+u*s, y+v*s, z) for s, z in
                ((0., .067), (0., .137), (.024, .157), (.184, .157), (.185, .125))]

    total = 0.
    for p, q in edges:
        if min(p[1], q[1]) > -630:
            continue
        length, _, xy = _frame(p, q)
        n = max(1, ceil(length/7.))
        selected = [j for j in range(n) if near(*xy(length*(j+.5)/n))
                    and walk(*xy(length*(j+.5)/n, -.105))]
        if not selected:
            continue
        normal = normals[p, q]
        for _, group in groupby(enumerate(selected), key=lambda item: item[1]-item[0]):
            run = [j for i, j in group]
            start = run[0]*length/n
            stop = (run[-1]+1)*length/n
            cuts = max(1, ceil((stop-start)/(25 if b.lod == 2 else 1.6)))
            last = None
            for i in range(cuts+1):
                t = start+(stop-start)*i/cuts
                direction = normal
                if t < .0001:
                    direction = join(before[p], normal)
                if t > length-.0001:
                    direction = join(normal, after[q])
                row = end(xy(t), direction)
                if last:
                    for j in range(4):
                        b.face([last[j], last[j+1], row[j+1], row[j]],
                               'kerb' if j in (1, 2) else 'town_granite')
                last = row
            total += stop-start
    return round(total, 1)


def _crossings(b, furniture, axes, road, walk):
    # Ends of approach segments. A 10 m setback includes half a car and
    # the stop bar. The smaller streets use the 6 m scooter stop instead.
    approaches = (
        (1231080159, 3, 4, 'main'), (1230580796, 0, 1, 'car'),
        (1333849178, 0, 1, 'car'), (1204451622, 1, 2, 'main'),
        (1204451626, 1, 0, 'car'), (1204451624, 1, 0, 'car'),
        (1230333637, 0, 1, 'bike'), (1204453397, 4, 5, 'bike'),
        (1231076670, 1, 0, 'bike'))
    gaps = []

    def zebra(xy, u, width, depth):
        count = max(5, round(width/.95))
        stride = (width-.36)/count
        for j in range(count):
            v = (j-(count-1)*.5)*stride
            if all(road(*xy(u+i*depth/2, v+k*.22)) for k in (-1, 1) for i in (-1, 1)):
                _pad(b, xy, u, v, depth, .44, .084, 'roadpaint')
        gaps.append((*xy(u), width*.5+1.8))
        for s in (-1, 1):
            v = s*(width*.5+.62)
            if not all(walk(*xy(u+du, v+dv)) for du in (-depth*.4, depth*.4)
                       for dv in (-.3, .3)):
                continue
            _pad(furniture, xy, u, v, depth*.79, .53, .143, 'yo_tactile')
            for k in (-1, 1):
                x, y = xy(u+k*depth*.51, v)
                if not walk(x, y) or _in_view(x, y, .94, .24):
                    continue
                for h, r, height, mat in ((.496, .077, .76, 'town_steel'),
                                          (.744, .081, .089, 'roadpaint'),
                                          (.868, .078, .038, 'yo_alloy')):
                    furniture.cylinder(_point(x, y, h), r, height, mat, n=6)

    for way, i, j, kind in approaches:
        width, line = axes[way]
        length, _, xy = _frame(line[i], line[j])
        # The turn starts before the surveyed node. Match the front of
        # the stopped vehicle, leaving the zebra at the street mouth.
        throat = length-(4.65 if kind == 'bike' else 7.22)
        setback = 3.05 if kind == 'main' else .72 if kind == 'car' and way != 1230580796 else 0.
        _pad(b, xy, throat-setback, -width*.222, .28, width*.46, .084, 'roadpaint')
        gaps.append((*xy(throat), width*.5+.35))
        if kind != 'main':
            zebra(xy, throat+(1.12 if kind == 'bike' else 1.91), width,
                  1.73 if kind == 'bike' else 2.94)
    # Pairs of crossing halves on the divided avenue. Place them in
    # the surveyed median openings, between the existing film lane dashes.
    for way, index, delta, depth in (
            (AVENUE[0], 12, -4.95, 3.), (AVENUE[1], 10, 4.41, 3.),
            (AVENUE[0], 15, -4.45, 2.16), (AVENUE[1], 6, 4.29, 2.7),
            (AVENUE[0], 16, 4.39, 2.7), (AVENUE[1], 5, -4.52, 2.24),
            (AVENUE[0], 18, -6.6, 3.), (AVENUE[1], 3, 11.45, 2.9)):
        width, line = axes[way]
        _, _, xy = _frame(line[index], line[index+(1 if delta > 0 else -1)])
        zebra(xy, abs(delta), width, depth)
    return gaps


def _markings(b, furniture, d, near, road, walk):
    axes = {way: (w, path) for way, kind, w, path in d['axes']}
    exclusions = _crossings(b, furniture, axes, road, walk)
    old = outskirts.university_town._model()
    exclusions.extend((x, y, 23.) for _, x, y, _ in old['intersections'])
    gaps = outskirts.junctions.clearances(d['axes'])
    white = gold = 0
    for way, kind, width, line in d['axes']:
        if way not in AVENUE and kind != 'unclassified':
            continue
        distance = 0.
        for p, q in zip(line, line[1:]):
            length, _, xy = _frame(p, q)
            for i in range(int(distance//8), int((distance+length)//8)+1):
                s = i*8+4-distance
                if not 0 <= s < length:
                    continue
                x, y = xy(s)
                if not near(x, y) or any(hypot(x-u, y-v) < r for u, v, r in gaps[way]):
                    continue
                if any(hypot(x-u, y-v) < r+1.7 for u, v, r in exclusions):
                    continue
                if way in AVENUE:
                    # Identical phase to outskirts._road_detail. Film builds
                    # already have these lane dividers; the web tier omits them.
                    if b.lod == 2:
                        for offset in (-2.05, 2.05):
                            _pad(b, xy, s, offset, 3.34, .16, .084, 'yo_paint')
                            white += 1
                else:
                    _pad(b, xy, s, 0, 3.2, .14, .084, 'yellowline')
                    gold += 1
            distance += length
    return exclusions, white, gold


def _lamp(col, lod, main):
    """Tapered pole, short rising outreach and a shielded LED luminaire."""
    b = kit.Kit(TITLE+('大道灯' if main else '支路灯'), col, lod, uv=False)
    h, arm = (9.2, 2.54) if main else (6.65, 1.64)
    sides = 6 if lod == 2 else 10
    b.cylinder((0, 0, .21), .172, .52, 'town_steel', sides, .14)
    b.cylinder((0, 0, h*.5), .105, h, 'yo_alloy', sides, .061)
    b.cylinder((0, 0, .60), .113, .082, 'kerb', sides)
    b.rod((0, 0, h-.62), (0, arm*.65, h+.04), .068, 'yo_alloy', sides, .055)
    b.rod((0, arm*.64, h+.035), (0, arm, h+.095), .055, 'yo_alloy', sides)
    if lod < 2:
        b.rod((0, 0, h-.13), (0, arm*.64, h+.026), .029, 'yo_alloy', 6)
    rim = [(-.14, -.46), (.14, -.46), (.211, -.26), (.187, .39), (.112, .51),
           (-.112, .51), (-.187, .39), (-.211, -.26)]
    bottom = [(x, arm+.28+y, h+.04) for x, y in rim]
    top = [(x*.84, arm+.28+y*.88, h+.178) for x, y in rim]
    b.mesh(bottom+top, [(j, (j+1)%8, 8+(j+1)%8, 8+j) for j in range(8)]
           + [tuple(range(8, 16))], 'town_steel')
    b.face(bottom[::-1], 'light')
    return b.flush()


def _plant_stock(scene, lod):
    # Reuse the actual exported meshes, including atlas UVs and branch normals.
    # The same few seeds also keep the web viewer's spatial batches compact.
    level = max(1, lod)
    kinds = ('camphor', 'ginkgo', 'plum', 'hedge', 'purplehedge', 'shrub')
    stock = {}
    for kind in kinds:
        prefix = kind+'.L'+str(level)+'.'
        choices = [m for m in bpy.data.meshes if m.name.startswith(prefix) and m.users]
        if not choices:
            choices = [o.data for o in scene.objects if o.type == 'MESH'
                       and o.name.startswith(kind+' · ')]
        if choices:
            stock[kind] = min(choices, key=lambda m: (len(m.polygons), m.name))
    return stock


def _verge(scene, col, lod, d, near, ground, road, walk, paint, exclusions):
    rng = Random(723631024)
    trees = _plant_stock(scene, lod)
    old = outskirts.university_town._model()
    bounds = [(x, y, 21.) for _, _, x, y, _ in old['stations']]
    bounds.extend((x, y, 22.) for _, _, _, x, y, _ in old['gates'])
    bounds.extend((x, y, 26.) for _, x, y, _ in old['intersections'])
    bounds.extend((x, y, 12.) for _, _, x, y, _, *_ in old['pavilions'])
    if lod != 2:
        bounds.extend((x, y, 5.) for x, y in old['trees'] if near(x, y))
        bounds.extend((o.location.x, o.location.y, 5.) for o in scene.objects
                      if o.name.startswith('大学路 · 行道树') and near(o.location.x, o.location.y))
    garden = kit.Kit(TITLE+'绿篱与灌丛', col, lod, uv=False)
    lamps = {}
    counts = dict(trees=0, lamps=0, shrubs=0)
    # Filter the existing house aprons, sports courts, canal, kiosks and the
    # large Yibin municipal slabs separately from the road and walk triangles.
    yard = _surface(d['yards'])
    stream = _surface(d['streams'])
    building = _surface([block[2] for block in d['blocks']] +
                        [block[4] for block in old['blocks']])
    planted = []

    def reserved(x, y):
        return any((x-u)**2+(y-v)**2 < r*r for u, v, r in bounds)

    def shrub(x, y, size, angle, kind='shrub'):
        if (not near(x, y) or yard(x, y) or stream(x, y)
                or road(x, y) or walk(x, y) or _in_view(x, y, 1.4, size)):
            return
        width, depth = ((1.16, 1.09) if kind == 'shrub' else (1.53, 1.36))
        c, s = cos(angle), sin(angle)
        clearance = [(x+size*(c*u-s*v), y+size*(s*u+c*v))
                     for u in (-width*1.1, 0., width*1.1) for v in (-.8, 0., .8)]
        if any(road(p, q) or walk(p, q) or stream(p, q) or yard(p, q)
               or building(p, q) for p, q in clearance):
            return
        if any((x-u)**2+(y-v)**2 < 1.95**2 for u, v in planted):
            return
        planted.append((x, y))
        if kind in trees:
            obj = bpy.data.objects.new(TITLE+'绿篱', trees[kind])
            col.objects.link(obj)
            obj.location = (x, y, ground(x, y)-.062)
            obj.rotation_euler.z = angle
            obj.scale = (size*width, size*depth, size*rng.uniform(.91, 1.26))
        else:
            _clump(garden, rng, x, y, ground, size, size*rng.uniform(.65, 1.1))
        counts['shrubs'] += 1

    for way, kind, width, line in d['axes']:
        if kind not in ('secondary', 'residential', 'unclassified'):
            continue
        main = way in AVENUE
        half = width/2
        for p, q in zip(line, line[1:]):
            if min(p[1], q[1]) > -630:
                continue
            length, a, xy = _frame(p, q)
            # Outer shoulders have a 2 m pavement. Use its inner 0.65 m
            # for lamp bases, leaving the walking strip behind them free.
            for side in ((-1,) if main else (-1, 1)):
                offset = side*half
                if length >= 18:
                    stride = 34. if main else 58.
                    for i in range(ceil(length/stride)):
                        s = (i+(.35 if side < 0 else .83))*stride
                        if not 6 < s < length-6:
                            continue
                        x, y = xy(s, offset+.53*side)
                        if (not near(x, y) or not walk(x, y) or reserved(x, y)
                                or _in_view(x, y, 10., 1.6)
                                or any(hypot(x-u, y-v) < r for u, v, r in exclusions)):
                            continue
                        if lod != 2 and way in (1231080159, 1231080160) and side > 0:
                            # precinct_edge._street already installs these.
                            continue
                        if main not in lamps:
                            obj = lamps[main] = _lamp(col, lod, main)
                        else:
                            obj = lamps[main].copy()
                            col.objects.link(obj)
                        obj.location = _point(x, y, .134)
                        obj.rotation_euler.z = a if side < 0 else a+tau*.5
                        bounds.append((x, y, 3.5))
                        counts['lamps'] += 1

                # Street trees are beyond the footway, on the actual relief.
                if not trees or length < 11:
                    continue
                count = max(1, round(length/(8.8 if main else 10.2)))
                for i in range(count):
                    s = (i+rng.uniform(.39, .61))*length/count
                    x, y = xy(s, side*(half+rng.uniform(4.28, 5.3)))
                    if (not near(x, y) or outskirts.exclude(x, y) or reserved(x, y)
                            or any(yard(x+.47*cos(t), y+.47*sin(t)) for t in range(7))
                            or _in_view(x, y, 13., 4.)):
                        continue
                    if side > 0 and way in (1231080159, 1231080160):
                        # A fence and its mature planting occupy this frontage.
                        continue
                    species = 'camphor' if main or way%3 else 'ginkgo'
                    if i%7 == 2 and not main:
                        species = 'plum'
                    data = trees.get(species) or next(iter(trees.values()))
                    obj = bpy.data.objects.new(TITLE+'行道树', data)
                    col.objects.link(obj)
                    obj.location = (x, y, ground(x, y)-.124)
                    obj.rotation_euler.z = rng.random()*tau
                    size = rng.uniform(.93, 1.27) if main else rng.uniform(.78, 1.12)
                    obj.scale = (size, size*rng.uniform(.9, 1.09), size*rng.uniform(.94, 1.11))
                    counts['trees'] += 1
                    bounds.append((x, y, 5.7))
                    if i%3 == 1 and not any(hypot(x-u, y-v) < 36 for u, v, _ in exclusions):
                        shrub(*xy(s+1.3, side*(half+3.68)), rng.uniform(.76, 1.1), a)

                # Low clipped hedging beside the junctions keeps views of
                # merging vehicles open while defining the outer walk edge.
                for j in range(floor(length/2.37)):
                    s = j*2.37+1.185
                    x, y = xy(s, side*(half+3.62))
                    if (not near(x, y) or not any(hypot(x-u, y-v) < 35 for u, v, _ in exclusions)
                            or any(hypot(x-u, y-v) < r for u, v, r in bounds if r > 10)):
                        continue
                    shrub(x, y, .98, a, 'purplehedge' if j%16 < 4 else 'hedge')

            # Keep both carriageway edges legible. Use the true full-width
            # shoulder only; interrupt the line at every throat or crossing.
            if not main and kind != 'unclassified':
                continue
            n = max(1, ceil(length/3.))
            for side in (-1, 1):
                run = None
                for j in range(n+1):
                    s = (j+.5)*length/n
                    x, y = xy(s, side*(half-.32))
                    clear = (j < n and near(x, y) and road(x, y)
                             and walk(*xy(s, side*(half+.26)))
                             and not any(hypot(x-u, y-v) < r for u, v, r in exclusions))
                    if clear and run is None:
                        run = j
                    if not clear and run is not None:
                        u = .5*(run+j)*length/n
                        w = (j-run)*length/n-3.42
                        if w > .75:
                            _pad(paint, xy, u, side*(half-.32), w, .13, .083, 'roadpaint')
                        run = None
            if way == AVENUE[0]:
                # The raised median between the two separate OSM axes is
                # narrow. Plant only where both footways leave open ground.
                for j in range(floor(length/2.07)):
                    x, y = xy(2.07*j+1.035, half+3.61)
                    if near(x, y) and not reserved(x, y):
                        shrub(x, y, rng.uniform(.71, .87), a, 'hedge')
    garden.flush()
    return counts


def build(scene, plan, col, lod):
    """Attach to the Yibin exterior after assembling the linked plant library."""
    d = outskirts._model()
    near = _near_routes()
    road, walk = _surface(d['roads']), _surface(d['walks'])
    ground = outskirts._ground(plan['relief']['z'], lod)
    paint = kit.Kit(PAINT, col, lod, uv=False)
    kerb = kit.Kit(TITLE+'路缘', col, lod, uv=False)
    kerb.define('town_granite', '#8f8d85', .76)
    kerb.define('town_steel', '#46545b', .39, .5)
    length = _kerbs(kerb, d, near, walk)
    _skirt(kerb, d, near, road, ground)
    exclusions, white, gold = _markings(paint, kerb, d, near, road, walk)
    kerb.flush()
    report = _verge(scene, col, lod, d, near, ground, road, walk, paint, exclusions)
    paint.flush()
    report.update(kerb_m=length, white_dashes=white, yellow_dashes=gold)
    print('Town streets', report, flush=True)
    return report
