"""Mature Pidu shade trees within the surveyed campus boundary.

Uses the original surveyed lawn and setbacks. Layout is independent of Blender,
so tests can audit tree centres before exporting the instanced meshes.
"""
from collections import Counter, defaultdict
from functools import lru_cache
import json
from math import cos, floor, hypot, radians, sin, sqrt, tau
from random import Random
from typing import NamedTuple

import pidu_ground_detail as ground

PREFIX = 'Pidu.Canopy.'
# Centre and outward bearing of Changhong Hall's southeast short facade.
HALL = (150.39262, 118.78544, -30.263)
# Pairs of raised beds framing the library's low semicircular reading hall
# on the lake side. Coordinates are in the campus axial frame.
COURTS = (
    ((17.35, 23.45), (25.20, 23.45), (25.15, 32.85), (23.20, 36.2),
     (13.75, 36.2), (16.15, 31.50)),
    ((6.10, 39.75), (22.35, 39.75), (20.32, 43.15), (16.02, 45.65),
     (6.10, 45.65)),
)
PLAZA = ((21.22, 26.72, 'camphor'), (19.80, 33.02, 'camphor'),
         (16.83, 42.18, 'ginkgo'), (9.5, 42.75, 'osmanthus'))
PAVING_Z = .134
BED_Z = PAVING_Z+.256
# Local ground clearances (metres), including projecting balconies and eaves.
MARGINS = dict(library=2.2, library_wing=1.6, memorial=4.8, gate=3.5,
               dorm=2.4, apartment=2.8, activity=2.5, admin=2.0,
               curved_teaching=2.4, jiagong_tower=2.2, bridge=1.7)
WEB_VIEWS = (
    ((254., 49.), (270., 42.)),
    ((133., -17.), (125., -31.)),
    ((-265., -194.), (-283., -201.)),
)


class Tree(NamedTuple):
    kind: str
    x: float
    y: float
    z: float
    angle: float
    width: float     # conservative half axes of the full crown
    depth: float
    height: float
    seed: int
    old: int         # index in dressing.props, or -1 for infill
    group: str


class Clearance:
    """Plan distances to nearby oriented building and sports envelopes."""
    def __init__(self, plan):
        self.grid = defaultdict(list)
        self.round_wings = []
        for b in plan['buildings']:
            self.add(*b['pose'], *b['size'][:2], MARGINS.get(b['kind'], 1.85))
            if b['kind'] == 'jiagong_tower':
                w, d = b['size'][:2]
                r = min(4.8, min(w, d)*.26)
                at = ground.rectangle(*b['pose'], 0., 0., -w/2+r*.35, -d/2+r*.35)[0]
                self.round_wings.append((*at, r+.4))
            if b['kind'] == 'activity':
                self.hall = b['pose'], b['size'][:2]
        for key, x, y in plan['sports']:
            a, offset, width, depth = ground.FIELDS[int(key)]
            self.add(x+offset*cos(radians(a)), y+offset*sin(radians(a)), a,
                     width, depth, .58)
        # Reserve the open memorial walk, the portico and the gate forecourt.
        axis = (*plan['origin'], plan['yaw'])
        for x, y, w, d, pad in ((-78, 23, 43, 25, 1.5), (0, -230, 62, 27, 1.),
                                (0, -53., 27, 29, 1.), (0, -30., 29, 13, 1.)):
            p = ground.rectangle(*axis, 0., 0., x, y)[0]
            self.add(*p, plan['yaw'], w, d, pad)
        entry = ground.rectangle(*HALL, 0., 0., 15.4, 0.)[0]
        self.add(*entry, HALL[2], 30.8, 14., .45)

    def add(self, x, y, angle, width, depth, pad):
        c, s = cos(radians(angle)), sin(radians(angle))
        a, b = width/2, depth/2
        dx, dy = abs(a*c)+abs(b*s)+pad+10, abs(a*s)+abs(b*c)+pad+10
        item = (x, y, c, s, a, b, pad)
        for i in range(floor((x-dx)/24), floor((x+dx)/24)+1):
            for j in range(floor((y-dy)/24), floor((y+dy)/24)+1):
                self.grid[i, j].append(item)

    def radius(self, x, y):
        result = 10.
        for u, v, c, s, a, b, pad in self.grid[floor(x/24), floor(y/24)]:
            dx, dy = x-u, y-v
            p = max(0., abs(c*dx+s*dy)-a)
            q = max(0., abs(c*dy-s*dx)-b)
            result = min(result, hypot(p, q)-pad)
        return result

    def above_ground(self, x, y):
        """Trim branches at projecting elements without moving their roots."""
        (u, v, yaw), (w, d) = self.hall
        c, s = cos(radians(yaw)), sin(radians(yaw))
        # The auditorium canopy extends 2.8 m sideways and 3.4 m at the ends.
        a = max(0., abs((x-u)*c+(y-v)*s)-w/2-2.8)
        b = max(0., abs((y-v)*c-(x-u)*s)-d/2-3.4)
        gap = hypot(a, b)-.35
        for u, v, radius in self.round_wings:
            gap = min(gap, hypot(x-u, y-v)-radius)
        return gap


class Neighbours:
    def __init__(self):
        self.cells = defaultdict(list)

    def add(self, x, y):
        self.cells[floor(x/12), floor(y/12)].append((x, y))

    def occupied(self, x, y, radius):
        i, j = floor(x/12), floor(y/12)
        return any((x-u)**2+(y-v)**2 < radius*radius
                   for m in range(i-1, i+2) for n in range(j-1, j+2)
                   for u, v in self.cells.get((m, n), ()))


def courts(plan):
    """Rounded planter outlines with a transverse aisle between the two beds."""
    for side in (-1, 1):
        for corners in COURTS:
            loop = corners if side == 1 else corners[::-1]
            points = []
            for (x, y), (u, v) in zip(loop, loop[1:]+loop[:1]):
                for t in (.13, .87):
                    p = ground.rectangle(*plan['origin'], plan['yaw'], 0., 0.,
                                         side*(x+t*(u-x)), y+t*(v-y))[0]
                    points.append(p)
            yield points


def _planters(plan, col, lod):
    """Low stone coping and understory occupy only the raised soil polygons."""
    import campuskit as kit
    core = kit.Kit('图书馆 · 湖侧树池', col, lod, uv=lod < 2)
    low = ground.Mesh()
    rng = Random(552073)
    for poly in courts(plan):
        x, y = (sum(p)/len(poly) for p in zip(*poly))
        def ring(k, z):
            return [(x+(a-x)*k, y+(b-y)*k, z) for a, b in poly]
        def surface(a, b, mat):
            for i in range(len(a)):
                core.face([a[i-1], a[i], b[i], b[i-1]], mat)
        outer = ring(1., BED_Z+.095)
        inner = ring(.943, BED_Z+.095)
        surface(ring(1., PAVING_Z-.01), outer, 'stone')
        surface(outer, inner, 'stone')
        surface(inner, ring(.943, BED_Z), 'stone')
        core.face(ring(.943, BED_Z), 'grass')
        # Reuse the same locally coloured shoots as the surrounding lawns.
        for _ in range((385, 244, 108)[lod]):
            px, py = x+rng.uniform(-9., 9.), y+rng.uniform(-7., 7.)
            r = rng.uniform(.55, 1.24)
            if ground.relation(poly, px, py, r+.11) == 1:
                p = ground.Patch('shrub', px, py, BED_Z, r, rng.randrange(1 << 27), False)
                ground.emit(low, p, lod)
    core.flush()
    ground.install(low, col, lod, '图书馆 · 湖侧树下绿化')


def _near(a, b, x, y, r):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0., min(1., ((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return (x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2 < r*r


@lru_cache(maxsize=1)
def _city_count():
    dressing = json.loads((ground.DATA/'dressing.json').read_text(encoding='utf8'))
    return dressing['city_count']


def _islet(bridge):
    """Frame at half arc length, also used for the 7.2 m radius island."""
    segments = [(x, y, u-x, v-y, hypot(u-x, v-y))
                for (x, y), (u, v) in zip(bridge, bridge[1:])]
    offset = sum(s[-1] for s in segments)*.5
    for x, y, dx, dy, length in segments:
        if offset < length:
            c, s = dx/length, dy/length
            return x+offset*c, y+offset*s, c, s
        offset -= length
    raise ValueError('Empty Yudai Bridge centreline')


def _positions(plan, turf, clear):
    """Replant older points on the kerb or in the water on adjacent dry turf."""
    planted = Neighbours()
    pending = []
    centres = {}
    island = _islet(plan['bridges'][0])
    flanks = set()
    for i, (kind, x, y, z, *_) in enumerate(plan['props']):
        if i < _city_count() or kind not in ground.TREES:
            continue
        if z < 0:
            # The original global offsets did not follow the skew of the
            # bridge. Plant two on each side clear of the deck and parapets.
            x0, y0, c, s = island
            v = 5.95 if c*(y-y0)-s*(x-x0) > 0 else -5.95
            u = 2.45 if v in flanks else -2.45
            flanks.add(v)
            x, y = x0+c*u-s*v, y0+s*u+c*v
        elif z == 0:
            z = turf.height(x, y, .56)
            if z is None:
                pending.append((i, x, y))
                continue
        # Tree wells have their own surveyed soil level.
        planted.add(x, y)
        centres[i] = (x, y, z)
    for i, x, y in pending:
        for j in range(8500):
            t = i + 2.39996323*j
            r = .76*sqrt(1+j)
            u, v = x+r*cos(t), y+r*sin(t)
            if planted.occupied(u, v, 4.85) or clear.radius(u, v) < 2.65:
                continue
            z = turf.height(u, v, .76)
            if z is not None:
                centres[i] = (u, v, z)
                planted.add(u, v)
                break
        else:
            raise ValueError(f'No clear bank for campus tree {i} at {(x, y)}')
    return centres


def layout(plan):
    """Fill road verges and lawn interiors around the original garden trees."""
    turf = ground.Lawns(plan)
    clear = Clearance(plan)
    neighbours = Neighbours()
    lamps = Neighbours()
    rng = Random(7398071018)
    x0, y0 = plan['origin']
    c, s = cos(radians(plan['yaw'])), sin(radians(plan['yaw']))
    cx, cy = cos(radians(HALL[2])), sin(radians(HALL[2]))
    out = []

    def local(x, y):
        dx, dy = x-x0, y-y0
        return c*dx+s*dy, c*dy-s*dx

    def world(u, v):
        return x0+c*u-s*v, y0+s*u+c*v

    def place(x, y, family, group, gap, old=-1, base=0., size=1.):
        u, v = local(x, y)
        a = abs(u)
        formal = a < 55 and -226 < v < -50
        along = cx*(x-HALL[0])+cy*(y-HALL[1])
        across = abs(cx*(y-HALL[1])-cy*(x-HALL[0]))
        entrance = 0 < along < 31.8
        if old == -1:
            if neighbours.occupied(x, y, gap) or lamps.occupied(x, y, 2.2):
                return
            if formal and (a < 19 or (a < 32 and v < -105)):
                return
            if a < 31 and -250 < v < -220:
                return
            # Tracking path beside Dewu and the open approach to Changhong.
            if (-111 < u < -68 and -54.8 < v < -39.0
                    or entrance and across < 11.):
                return
            if any(_near(p, q, x, y, 3.5) for p, q in WEB_VIEWS):
                return
            base = BED_Z-.025 if group == 'terrace' else turf.height(x, y, .87)
            if base is None:
                return
        room = clear.radius(x, y)
        if old == -1 and room < 3.18:
            return
        # Mature avenues have large spreading boughs and high forks. Smaller
        # ornamental trees mix in the gardens behind the primary rows.
        form = family
        if form == 'sapling':
            form = 'ginkgo'
        elif form == 'topiary':
            form = 'osmanthus'
        if form == 'plum' and rng.random() < .76:
            form = rng.choice(('camphor', 'ginkgo', 'osmanthus'))
        if group == 'axis':
            form = 'osmanthus' if v < -112 else 'camphor'
        if group == 'islet':
            form = 'plane' if family == 'willow' else 'camphor'
        if entrance and 11. < across < 16. and old >= 0:
            form = 'camphor'
        if -107 < u < -56 and -63 < v < -36:
            form = 'plane'
        if old >= 0 and room < 2.7 and not formal:
            form = 'osmanthus'
        width, height = {
            'camphor': (6.48, 14.05), 'plane': (7.15, 16.82),
            'ginkgo': (4.94, 14.16), 'osmanthus': (4.09, 9.42),
            'willow': (4.98, 10.6), 'plum': (3.11, 7.65),
        }[form]
        w = width*rng.uniform(.92, 1.17)*size**.42
        h = height*rng.uniform(.89, 1.135)*size**.34
        if group == 'axis':
            w = min(a-9.7, 4.86 + rng.uniform(-.31, .26))
            h = rng.uniform(8.3, 10.3) if v < -112 else rng.uniform(11., 12.3)
        elif formal:
            h = min(h, rng.uniform(11.6, 13.0))
        if group == 'road' and form in ('plane', 'camphor'):
            w *= 1.045
        # Avoid views from the moving camera over the north side of the pond.
        if -122 < u < 3 and 48 < v < 102:
            h = min(h, 14.)
        if group == 'hall' and form == 'ginkgo':
            w, h = rng.uniform(3.65, 4.25), rng.uniform(14.6, 16.2)
        if entrance and across < 16. and form == 'camphor':
            w, h = min(w, 5.72), min(h, 11.5 + .07*along)
        if group == 'terrace':
            w = min(w, hypot(u, v-18.)-13.55)
        w = min(w, max(1.18, room), clear.above_ground(x, y))
        if w < .80:
            raise ValueError(f'Insufficient headroom at {(x, y)}')
        if room < 3.2 and group != 'axis':
            h = min(h, 4.3+1.89*w)
        # Keep drooping twigs above the public walk. Tall boughs on the
        # islet also clear the arched bridge's raised carriageway.
        h = max(h, dict(willow=11.22, plum=8.18, osmanthus=8.94).get(form, 0.))
        if group == 'islet':
            h = rng.uniform(17.65, 18.68)
            w = min(w, 4.91)
        depth = w*rng.uniform(.82, 1.)
        if group == 'axis':
            # Elongate toward the next tree in the paired rows. Keep the
            # fountain, the beds and their crossings in the clear.
            depth = min(6.89, w*1.41, room)
            angle = radians(plan['yaw']) + rng.uniform(-.055, .055)
        else:
            angle = rng.uniform(0., tau)
        seed = rng.randrange(1 << 22)
        if group == 'hall' and form == 'ginkgo':
            seed &= ~1
        out.append(Tree(form, x, y, base, angle, w, depth, h, seed, old, group))
        neighbours.add(x, y)

    for kind, x, y, *_ in plan['props']:
        if kind == 'lamp':
            lamps.add(x, y)
    for i, (x, y, z) in sorted(_positions(plan, turf, clear).items()):
        family, _, _, _, _, size, *_ = plan['props'][i]
        u, v = local(x, y)
        if z < 0:
            group = 'islet'
        elif abs(abs(u)-14.8) < .05 and -220 < v < -60:
            group = 'axis'
        else:
            group = 'bank' if family == 'willow' else 'original'
        place(x, y, family, group, 0., old=i, base=z, size=size)

    # Tall tapered trees frame the stair. Broad camphors fill the outer
    # planting strips, outside the flared paving at the road junction.
    for side in (-1, 1):
        for u, v, kind in ((7.5, 11.8, 'ginkgo'), (18., 13.5, 'camphor')):
            p = ground.rectangle(*HALL, 0., 0., u, side*v)[0]
            place(*p, kind, 'hall', 3.45)
        for u, v, kind in PLAZA:
            place(*world(side*u, v), kind, 'terrace', 4.85)

    # In the gate view the paired clipped crowns stand between open lawns.
    # At the far end dense foliage screens the library's lower side wings.
    for side in (-1, 1):
        for i in range(17):
            u = side*rng.uniform(41.8, 46.9)
            v = -201.5+i*7.92
            place(*world(u, v), 'camphor' if i % 6 else 'plane', 'avenue', 6.3)
        for i in range(4):
            for j in range(3):
                u = side*(22.7+8.6*i+rng.uniform(-1.1, 1.1))
                v = -100.2+11.6*j+rng.uniform(-1.2, 1.2)
                place(*world(u, v), 'camphor' if i != 1 else 'ginkgo', 'avenue', 6.52)

    # Follow the edges of the actual unioned road surfaces. Opposite sides
    # of a junction are tested separately, including short converging edges.
    for p, q, material in turf.edges:
        if material != 'asphalt':
            continue
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = hypot(dx, dy)
        if length < 7.:
            continue
        dx, dy = dx/length, dy/length
        for sign in (-1, 1):
            family = rng.choice(('plane', 'plane', 'camphor', 'camphor', 'ginkgo'))
            t = rng.uniform(2.7, 6.4)
            while t < length-2.6:
                for offset in (1.92, 3.63, 5.15):
                    w = sign*(offset+rng.uniform(-.27, .27))
                    x, y = p[0]+dx*t-dy*w, p[1]+dy*t+dx*w
                    before = len(out)
                    place(x, y, family, 'road', 6.67)
                    if len(out) != before:
                        break
                t += rng.uniform(7.28, 8.83)

    # Irregular drifts set back from the straight verges. Retain open lawns
    # at the main gate and leave room for the river surface in the east.
    for _ in range(6400):
        u, v = rng.uniform(-429., 563.), rng.uniform(-250., 452.)
        if abs(u) < 50. and -220. < v < -55.:
            continue
        if 237 < u < 340 and -163 < v < -46 and rng.random() < .68:
            continue
        family = rng.choice(('camphor', 'plane', 'camphor', 'ginkgo', 'osmanthus'))
        place(*world(u, v), family, 'grove', rng.uniform(7.8, 9.54))
    return out


def film_layout(plan):
    """Reserve Yunming's projecting entrance signs for the fuller film crowns."""
    trees = layout(plan)
    for b in plan['buildings']:
        if '允明楼' not in b['name'] or b['kind'] != 'teaching' or not b['entry']:
            continue
        x, y, a = b['pose']
        c, s = cos(radians(a)), sin(radians(a))
        width, depth = b['size'][:2]
        # Match the full width of the portico entablature and the depth of
        # the LED frame in pidu_facades._yunming_portico, plus a 12 cm gap.
        half = min(17.5, width*.34)*.5 + .8
        for i, tree in enumerate(trees):
            u = c*(tree.x-x)+s*(tree.y-y)
            v = s*(tree.x-x)-c*(tree.y-y)-depth*.5
            if v <= 0.:
                continue
            gap = hypot(max(0., abs(u)-half), max(0., v-2.73))-.12
            if gap <= 0.:
                raise ValueError(f'Tree in Yunming portico at {(tree.x, tree.y)}')
            if gap < max(tree.width, tree.depth):
                trees[i] = tree._replace(width=min(gap, tree.width), depth=min(gap, tree.depth))
    return trees


def build(scene, plan, col, lod):
    """Replace the campus instances only and share the same stock in each row."""
    import bpy
    import campuskit as kit
    import pidu_botany as plants

    placed = film_layout(plan) if lod < 2 else layout(plan)
    _planters(plan, col, lod)
    stock = {}
    old = {o.name: o for o in col.objects}
    for i, tree in enumerate(placed):
        detail = lod
        if lod == 0 and not ground.focus(tree.x, tree.y):
            detail = 1
        variants = (4, 4, 2)[detail]
        key = tree.kind, detail, tree.seed % variants
        if key not in stock:
            name = PREFIX + '%s.L%d.%d' % key
            b = kit.Kit(name, col, detail, uv=False)
            prototype = plants.mature(b, key[0], key[2])
            stock[key] = prototype.data
            bpy.data.objects.remove(prototype, do_unlink=True)
        mesh = stock[key]
        if tree.old >= 0:
            label = plan['props'][tree.old][0]+' · %04d' % tree.old
            obj = old[label]
            obj.data = mesh
        else:
            obj = bpy.data.objects.new(tree.kind+' · 校园乔木 %04d' % i, mesh)
            col.objects.link(obj)
        radius, height, *_ = plants.MATURE[tree.kind]
        obj.location = (tree.x, tree.y, tree.z)
        obj.rotation_euler.z = tree.angle
        obj.scale = (tree.width/radius, tree.depth/radius, tree.height/height)
    return dict(Counter(p.group for p in placed), trees=len(placed), meshes=len(stock))
