"""Low planting on the two surveyed Pidu lawn levels.

build(scene, plan, col, lod) adds one coloured mesh. Placement and mesh
generation also run in stock Python for independent footprint checks.
"""
from array import array
from collections import Counter, defaultdict
import json
from math import cos, floor, hypot, radians, sin, sqrt, tau
from pathlib import Path
from random import Random
from typing import NamedTuple

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'data' / 'pidu'
NAME = '郫都 · 树下土壤与林缘地被'
MATERIAL = 'Pidu.ground'
PIGMENT = 'Growth'
# Approximate open mulch radius in metres. Position and scale come from dressing.json.
TREES = dict(camphor=1.32, ginkgo=1.04, plane=1.38, willow=1.21,
             plum=.90, osmanthus=.95, sapling=.74, topiary=.72)
# Departure from these physical objects includes the full width of the patch.
FURNITURE = dict(bench=1.36, bin=.54, lamp=.40, treepit=1.16, shelter=3.64,
                 notice=1.56, rack=2.2, car=2.88, scooter=1.26, bike=1.26,
                 flowerbed=1.45, goldbed=1.45, bollard=.40)
# Conservative boxes for the six actual pidu_sports.py assemblies, including
# bleachers, the blower plant, fences and the air dome's two extra courts.
FIELDS = {
    515578723: (.390, -7., 114., 193.), 515578725: (-31.916, 0., 68., 90.),
    515578726: (147.917, 0., 76., 112.), 515578727: (147.618, 0., 53., 65.),
    515578728: (-121.653, 0., 64., 140.), 1304965480: (58.564, -30., 120., 50.),
}
# Pidu road tracking, Changhong, formal lawns, plus three street-level views.
FOCUS = ((224, -82, 34), (124, 173, 36), (200, 18, 76), (245, 96, 40),
         (265, 45, 32), (130, -26, 27), (-277, -195, 32))


def rectangle(x, y, yaw, width, depth, u=0., v=0.):
    a = radians(yaw)
    c, s = cos(a), sin(a)
    return [(x+c*(u+i*width/2)-s*(v+j*depth/2), y+s*(u+i*width/2)+c*(v+j*depth/2))
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def reserves(plan):
    """Site-specific extra exclusions not represented by the surface triangles."""
    for b in plan['buildings']:
        pad = {'memorial': 5., 'gate': 2., 'activity': 5.7, 'library': 3.,
               'jiagong_tower': 5.6}.get(b['kind'], 1.8)
        if '允明楼' in b['name']:
            pad = 5.8
        yield rectangle(*b['pose'], *b['size'][:2]), pad
        if b['id'] == '770603785':
            # Changhong's steps face the short southeast wall. Protect the
            # 14 m stair and both 45 cm rails, including the lower landing.
            yield rectangle(*b['pose'], 14.9, 20., v=-b['size'][1]/2-10.), .25
    for key, x, y in plan['sports']:
        angle, offset, width, depth = FIELDS[int(key)]
        yield rectangle(x, y, angle, width, depth, offset), 1.
    survey = json.loads((DATA/'survey/campus_m.geojson').read_text(encoding='utf8'))
    for f in survey['features']:
        if f['properties']['kind'] in ('sport', 'parking'):
            yield f['geometry']['coordinates'][0], .55
    for i, line in enumerate(plan['bridges']):
        for a, b in zip(line, line[1:]):
            yield [a, b], 5.6 if i == 0 else 3.
    # These features are built separately by pidu_environment.axis and
    # _memorial_boardwalk, so the survey alone does not contain their edges.
    axis = (*plan['origin'], plan['yaw'])
    start, end = plan['axis']['canal_start'], plan['axis']['canal_end']
    for u in (-12.6, 12.6):
        yield rectangle(*axis, .35, end-start+12., u, (start+end)/2), .24
    yield rectangle(*axis, .85, 8.8, -16.2, start+24.), .42
    yield rectangle(*axis, 43., 25., -78., 23.), 1.
    # Fountain channels and returns, entry and the empty library forecourt.
    for width, depth, v in ((20., 117., -121.), (34., 10., -174.),
                            (42., 59., -45.), (29., 40., -207.)):
        yield rectangle(*plan['origin'], plan['yaw'], width, depth, v=v), .55


def relation(poly, x, y, r):
    """0 outside, 1 inside, -1 touches the edge. Supports concave lawn rings."""
    a, b = poly[-1]
    inside = False
    for c, d in poly:
        ex, ey = c-a, d-b
        h = ex*ex + ey*ey
        if h:
            dx, dy = x-a, y-b
            t = (dx*ex+dy*ey)/h
            if t <= 0:
                dist = dx*dx+dy*dy
            elif t >= 1:
                dist = (x-c)**2+(y-d)**2
            else:
                dist = (dx*ey-dy*ex)**2/h
            if dist <= r*r:
                return -1
            if (b > y) != (d > y) and x < a+dy*ex/ey:
                inside = not inside
        a, b = c, d
    return int(inside)


class Lawns:
    """Spatially bin exclusions so Blender does not need a GIS dependency."""
    def __init__(self, plan):
        self.outline = plan['outline']
        self.grid = defaultdict(list)
        self.raised = []
        self.edges = []
        for item in plan['surfaces']:
            mat, v = item['mat'], item['v']
            if mat == 'grass':
                if item['z'] > 0:
                    self.raised.extend(([v[i] for i in ring], item['z']) for ring in item['rings'])
            else:
                for f in item['f']:
                    self.add([v[i] for i in f], .55 if mat in ('soil', 'sandstone', 'water') else .12)
            if mat in ('asphalt', 'paving') or mat == 'grass' and item['z'] > 0:
                for ring in item['rings']:
                    self.edges.extend((v[i], v[j], mat) for i, j in zip(ring, ring[1:]))
        ax, ay = zip(*(p for ring, _ in self.raised for p in ring))
        self.bounds = min(ax)-3., min(ay)-3., max(ax)+3., max(ay)+3.
        for polygon, pad in reserves(plan):
            self.add(polygon, pad)
        for kind, x, y, _, _, scale, *_ in plan['props']:
            if kind in FURNITURE:
                self.add([(x, y)], FURNITURE[kind]*scale)

    def add(self, polygon, pad):
        xs, ys = zip(*polygon)
        lo, hi = min(xs)-pad, max(xs)+pad
        bot, top = min(ys)-pad, max(ys)+pad
        item = (lo, hi, bot, top, polygon, pad)
        for i in range(floor((lo-2)/16), floor((hi+2)/16)+1):
            for j in range(floor((bot-2)/16), floor((top+2)/16)+1):
                self.grid[i, j].append(item)

    def height(self, x, y, r):
        assert 0 < r <= 2.
        if relation(self.outline, x, y, r+.55) != 1:
            return None
        for lo, hi, bot, top, poly, pad in self.grid.get((floor(x/16), floor(y/16)), ()):
            if x+r < lo or x-r > hi or y+r < bot or y-r > top:
                continue
            if len(poly) == 1:
                if hypot(x-poly[0][0], y-poly[0][1]) <= r+pad:
                    return None
            elif relation(poly, x, y, r+pad):
                return None
        x0, y0, x1, y1 = self.bounds
        if x0 < x < x1 and y0 < y < y1:
            for ring, z in self.raised:
                side = relation(ring, x, y, r+.08)
                if side == -1:
                    return None
                if side == 1:
                    return z
        return 0.


class Patch(NamedTuple):
    kind: str
    x: float
    y: float
    z: float
    r: float
    seed: int
    close: bool


def focus(x, y):
    return any((x-u)**2+(y-v)**2 < r*r for u, v, r in FOCUS)


def layout(plan, lod, trees=None):
    """Use the final mature tree positions, including replanted verges."""
    if trees is None:
        # The canopy module shares Lawns and rectangle with this module.
        from pidu_canopy import layout as tree_layout
        trees = tree_layout(plan)
    turf = Lawns(plan)
    rng = Random(482715)
    u = rng.uniform
    out = []

    def place(kind, x, y, r):
        seed = rng.randrange(1 << 30)
        z = turf.height(x, y, r)
        if z is None:
            return False
        out.append(Patch(kind, x, y, z, r, seed, focus(x, y)))
        return True

    for tree in trees:
        # Tree pits, the reading hall planters and the bridge island each
        # have a different substrate and already include a raised bed.
        if tree.z not in (0., .195):
            continue
        x, y = tree.x, tree.y
        rng.seed(tree.seed+482715)
        r = min(1.86, TREES[tree.kind]*u(.82, 1.16))
        # The canopy layout reserves at least 56 cm around each old trunk.
        for _ in range(5):
            if place('roots', x, y, r):
                break
            r = max(.56, r*.71)
        else:
            raise ValueError(f'No turf under {tree.kind} at {(x,y)}')
        # Several nearby stools in deep shade, leave other trunks open.
        nearby = focus(x, y)
        if (tree.old >= 0 or nearby) and rng.random() < (.68 if nearby else .40):
            az = u(0, tau)
            for _ in range(rng.randint(1, 3)):
                d = r + u(.36, 1.28)
                a = az + u(-.85, .85)
                place('shrub', x+d*cos(a), y+d*sin(a), u(.48, 1.04))

    rng.seed(4581021)
    for a, b, mat in turf.edges:
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = hypot(dx, dy)
        if length < 3.2:
            continue
        dx /= length
        dy /= length
        for side in (-1, 1):
            t = u(.8, 5.2)
            while t < length-.45:
                x, y = a[0]+dx*t, a[1]+dy*t
                close = focus(x, y)
                span = min(u(1.2, 5.8), length-t)
                offset = (.36 if mat == 'asphalt' else .17) + u(.06, .32)
                if close or rng.random() < .33:
                    if mat == 'asphalt' and close and rng.random() < .56:
                        centre = u(.4, max(.6, span-.4))
                        depth = u(1.7, 2.85)
                        for _ in range(rng.randint(2, 6)):
                            a1, a2 = centre+u(-1.5, 1.5), side*(depth+u(-.48, .53))
                            place('shrub', x+dx*a1-dy*a2, y+dy*a1+dx*a2, u(.53, 1.05))
                    i = 0.
                    while i < span:
                        r = u(.22, .48)
                        d = side*(r+offset+u(0, .32))
                        place('margin', x+i*dx-dy*d, y+i*dy+dx*d, r)
                        i += u(.27, .57)
                t += span + (u(.9, 3.8) if close else u(5.2, 12.6))

    # Irregular islands of low grass near the foot of the tracking shots.
    rng.seed(4167593)
    for x, y, radius in FOCUS:
        for _ in range(round(radius*radius*.12)):
            d, a = radius*sqrt(rng.random()), u(0., tau)
            px, py = x+d*cos(a), y+d*sin(a)
            for _ in range(rng.randrange(2, 6)):
                place('lawn', px+u(-1., 1.), py+u(-1., 1.), u(.25, .68))
    # In the near foreground of the road, steps and fly-through views,
    # give the lawn a continuous low layer beneath the taller margin plants.
    # Locations lie along the close approaches, never in the camera plane.
    for ax, ay, bx, by, width in (
            (205, -82, 239, -101, 3.0), (112, 175, 145, 166, 4.5),
            (254, 48, 266, 52, 4.7), (122, -18, 132, -24, 4.0),
            (-269, -190, -285, -197, 3.7)):
        dx, dy = bx-ax, by-ay
        length = hypot(dx, dy)
        for _ in range(round(length*width*3.5)):
            t, w = rng.random(), u(-width, width)/length
            x, y = ax+dx*t-dy*w, ay+dy*t+dx*w
            for _ in range(rng.randint(2, 6)):
                place('sward', x+u(-.44, .44), y+u(-.38, .38), u(.15, .28))
    # Short regrowth beside the two raised axis lawns. Let the mower pass
    # parallel to the kerb, with short, intermittent clumps on either side.
    if lod < 2:
        rng.seed(417115)
        yaw = radians(plan['yaw'])
        c, s = cos(yaw), sin(yaw)
        x0, y0 = plan['origin']
        start, end = plan['axis']['canal_start'], plan['axis']['canal_end']
        breaks = [start+(end-start)*i/5 for i in range(1, 5)]
        for side in (-1, 1):
            for band in (11.57, 13.61):
                v = start+u(4.5, 7.5)
                while v < end-5.:
                    stop = min(v+u(.45, 2.9), end-5.)
                    offset = u(-.28, .26)
                    while v < stop:
                        if min(abs(v-k) for k in breaks) > 2.:
                            for _ in range(rng.randint(2, 5)):
                                a = side*(band+offset+u(-.33, .33))
                                t = v+u(-.18, .18)
                                place('verge', x0+c*a-s*t, y0+s*a+c*t, u(.14, .225))
                        v += u(.16, .32)
                    v += u(.41, 1.60)
    # Keep the same roots and a strict subset of the same plants at lower detail.
    chances = {
        'shrub': (1., .81, .31), 'margin': (1., .77, .11),
        'lawn': (1., .54, .046), 'sward': (1., .81, .073),
        'verge': (1., .66, 0.),
    }
    for q in out:
        if q.kind == 'roots' or not lod:
            yield q
        else:
            p = chances[q.kind][lod]
            if not q.close and q.kind == 'margin':
                p *= .18 if lod == 2 else .54
            elif lod == 2 and not q.close:
                p *= .42
            if Random(q.seed).random() < p:
                yield q


# A single vertex-colour material carries plant and soil pigments. Vary both
# the family between clumps and the value along each individual blade.
def rgb(hexadecimal):
    v = tuple(int(hexadecimal[i:i+2], 16)/255. for i in (0, 2, 4))
    return tuple(((s+.055)/1.055)**2.4 for s in v)


GRASS = tuple(map(rgb, ('73913c', '87954b', '91a44d', '658746', '89a94d', '9a9a54')))
FOLIAGE = tuple(map(rgb, ('507337', '587d36', '678238', '4d6e42', '759042')))
EARTH = tuple(map(rgb, ('5f4e38', '584936', '69543b', '594337')))
DRY = tuple(map(rgb, ('be9246', '9a6b3d', 'ae7e48', 'b4974c', '905639')))
STEM, TIPS = rgb('685639'), rgb('beb26d')


class Mesh:
    """Tightly packed triangles with per-point colour, also usable without bpy."""
    def __init__(self):
        self.xyz = array('f')
        self.rgb = array('f')
        self.faces = array('i')
        self.counts = Counter()

    def vertex(self, x, y, z, colour, light=1.):
        self.xyz.extend((x, y, z))
        r, g, b = colour
        self.rgb.extend((r*light, g*light, b*light, 1.))
        return len(self.xyz)//3-1

    def arrays(self):
        return (np.frombuffer(self.xyz, 'f').reshape(-1, 3),
                np.frombuffer(self.rgb, 'f').reshape(-1, 4),
                np.frombuffer(self.faces, 'i').reshape(-1, 3))

    def blade(self, x, y, z, angle, length, h, w, tint, bend, light=1.):
        """Arched blade growing from the soil. A narrowing tip droops with age."""
        dx, dy = cos(angle), sin(angle)
        a = self.vertex(x-dy*w*.46, y+dx*w*.46, z, tint, light*.38)
        b = self.vertex(x+dy*w*.46, y-dx*w*.46, z, tint, light*.39)
        if bend:
            cx, cy, cz = x+dx*length*.42, y+dy*length*.42, z+h*(.54+bend)
            c = self.vertex(cx-dy*w*.84, cy+dx*w*.84, cz, tint, light*.88)
            d = self.vertex(cx+dy*w*.84, cy-dx*w*.84, cz, tint, light*.96)
            self.faces.extend((a, b, d, d, c, a))
            a, b = c, d
        tip = self.vertex(x+dx*length, y+dy*length, z+h, tint, light*1.22)
        self.faces.extend((a, b, tip))

    def leaflet(self, x, y, z, angle, length, h, w, tint, folded, light=1.):
        """Lanceolate leaves with a raised midrib and asymmetric rolled edges."""
        dx, dy = cos(angle), sin(angle)
        mx, my, mz = x+dx*length*.46, y+dy*length*.46, z+h*.54+w*.17
        a = self.vertex(x, y, z, tint, light*.61)
        b = self.vertex(mx-dy*w, my+dx*w, mz-w*.08, tint, light*.74)
        c = self.vertex(x+dx*length, y+dy*length, z+h, tint, light*1.11)
        d = self.vertex(mx+dy*w, my-dx*w, mz, tint, light*.94)
        if folded:
            e = self.vertex(mx, my, mz+w*.36, tint, light*1.22)
            self.faces.extend((a, d, e, d, c, e, c, b, e, b, a, e))
        else:
            self.faces.extend((a, d, c, c, b, a))


def rootbed(m, q, rng, lod):
    """Star-shaped earth collar fading into turf. Leaves rest on the facets."""
    x, y, z, r = q.x, q.y, q.z, q.r
    u, tint = rng.uniform, rng.choice(EARTH)
    n = (15, 12, 8 if q.close else 5)[lod]
    a = u(0., tau)
    sx, sy = u(.78, .97), u(.73, .91)
    soil = u(.048, .083)*r
    middle = m.vertex(x, y, z+soil, tint, .64)
    lawn = rng.choice(GRASS)
    ring = []
    for i in range(n):
        t = tau*(i+u(-.16, .16))/n
        d = r*u(.75, 1.)
        px, py = sx*cos(t)*d, sy*sin(t)*d
        ox, oy = px*cos(a)-py*sin(a), py*cos(a)+px*sin(a)
        edge = u(-.008, -.003)
        ring.append((ox, oy, edge))
        m.vertex(x+ox, y+oy, z+edge, lawn, u(.58, .88))
    # The outer rim sinks through the base turf to avoid a floating lip.
    if lod < 2:
        for ox, oy, oz in ring:
            m.vertex(x+ox*.57, y+oy*.57, z+.43*soil+.57*oz, tint, u(.62, 1.06))
    for i in range(n):
        a0, a1 = middle+1+i, middle+1+(i+1) % n
        if lod < 2:
            m.faces.extend((middle, a0+n, a1+n, a0+n, a0, a1, a1, a1+n, a0+n))
        else:
            m.faces.extend((middle, a0, a1))
    if lod == 2 and not q.close:
        return
    if lod < 2:
        # Low wedges of flared root passing from bark into the soil collar.
        for i in range(rng.randint(2, 4)):
            angle = a+i*2.40+u(-.23, .23)
            h = r*u(.09, .14)
            m.leaflet(x, y, z+h, angle, r*u(.38, .60), -h*.86, .056*r, tint, True, .84)
    for _ in range(rng.randrange((7, 5, 3)[lod])):
        i = rng.randrange(n)
        ox, oy, oz = ring[i]
        t = u(.54, .74)
        # A convex combination of the centre and this vertex lies on the bed.
        h = z+(1-t)*soil+t*oz
        if lod < 2 and rng.random() < .53:
            length = min(r*.11, u(.068, .124))
            m.leaflet(x+t*ox, y+t*oy, h+.002, u(0., tau), length, .008,
                      length*u(.18, .29), rng.choice(DRY), not lod, u(.78, 1.1))
        else:
            for j in range(rng.randint(4, 8)):
                m.blade(x+t*ox, y+t*oy, h-.005, j*2.4+a, r*u(.055, .144),
                        u(.075, .19), .012, lawn, u(.13, .52) if lod < 2 else 0)


def shrub(m, q, rng, lod):
    """Multi-stem understory with paired shoots and alternating leaf angles."""
    x, y, z, r = q.x, q.y, q.z, q.r
    u = rng.uniform
    height = r*u(.48, .87)
    tint = rng.choice(FOLIAGE)
    a = u(0., tau)
    n = (10, 7, 4)[lod] + (5 if q.close and lod < 2 else 0)
    for j in range(n):
        theta = a+j*2.40+u(-.35, .35)
        dx, dy = cos(theta), sin(theta)
        edge = sqrt((j+.4)/n)
        px, py = x+dx*edge*r*.21, y+dy*edge*r*.21
        h = height*(1-.40*edge)*u(.79, 1.14)
        length = edge*r*u(.32, .48)
        m.blade(px, py, z, theta, length, h, .012*r, STEM, 0., .72)
        pairs = (5, 4, 2)[lod]
        for k in range(pairs):
            t = .38+.60*k/(pairs-1)
            cx, cy, cz = px+t*dx*length, py+t*dy*length, z+t*h
            side = theta+k*1.83+u(-.38, .38)
            for sign in (-1, 1):
                size = r*u(.145, .25)*(1-.21*t)
                m.leaflet(cx, cy, cz, side+sign*u(.8, 1.4), size,
                          size*u(.12, .79), size*u(.205, .36), tint,
                          lod == 0 or q.close and lod == 1, (.57+.49*t)*u(.82, 1.19))


def tuft(m, q, rng, lod):
    """Patchy lawn, longer strap leaves at margins and sparse seed heads."""
    x, y, z, r = q.x, q.y, q.z, q.r
    u = rng.uniform
    kerb = q.kind == 'margin'
    h = u(.095, .27) if kerb else u(.055, .135)
    tint = rng.choice(GRASS)
    a = u(0., tau)
    n = (3, 2, 2)[lod] if q.close else (2, 1, 1)[lod]
    width = u(.007, .017) if kerb else u(.005, .011)
    if q.kind == 'sward':
        h, n = u(.033, .098), 1
        width = u(.004, .009)
    if q.kind == 'verge':
        h, n = u(.042, .121), 1
        width = u(.008, .014)
        if rng.random() < .44:
            tint = rng.choice(FOLIAGE)
    if lod == 2:
        width *= 1.6
    for i in range(n):
        theta = a+i*2.40
        d = r*u(.06, .59)
        px, py = x+d*cos(theta), y+d*sin(theta)
        age = u(.74, 1.26)
        blades = (8, 6, 4)[lod] + (4 if q.close and lod < 2 and q.kind != 'sward' else 0)
        for j in range(blades):
            t = theta+2.4*j+u(-.21, .21)
            size = min(r*.36, h*u(.35, 1.14))
            m.blade(px, py, z, t, size, h*u(.56, 1.14)*age, width*u(.71, 1.1),
                    tint, u(.12, .65) if lod < 2 else 0., u(.7, 1.16))
        if lod < 2 and kerb and rng.random() < .08:
            length = min(.13, r*.30)
            high = h*age*1.48
            m.blade(px, py, z, theta, length, high, .003, tint, 0)
            m.blade(px+length*cos(theta), py+length*sin(theta), z+high,
                    theta, length*.23, .072, .009, TIPS, .14)
    if lod < 2 and rng.random() < .19:
        # A few prostrate broadleaf weeds in the gaps between cut grasses.
        for i in range(7):
            length = min(.14, r*u(.16, .32))
            m.leaflet(x, y, z, a+i*2.4, length, u(.02, .094),
                      length*.32, rng.choice(FOLIAGE), True, 1.08)


def emit(m, patch, lod):
    seed = Random(patch.seed)
    draw = {'roots': rootbed, 'shrub': shrub}.get(patch.kind, tuft)
    draw(m, patch, seed, lod)
    m.counts[patch.kind] += 1


def _plant_material():
    import bpy

    mat = bpy.data.materials.get(MATERIAL)
    if mat:
        return mat
    mat = bpy.data.materials.new(MATERIAL)
    mat.use_nodes = True
    mat.diffuse_color = (.18, .26, .08, 1.)
    tree = mat.node_tree
    shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .83
    shader.inputs['Specular IOR Level'].default_value = .19
    vertex = tree.nodes.new('ShaderNodeVertexColor')
    vertex.layer_name = PIGMENT
    vertex.location = (-470, 350)
    tree.links.new(vertex.outputs['Color'], shader.inputs['Base Color'])
    return mat


def install(m, col, lod, name, parent=None):
    """Share the vertex-colour pipeline between lawn and canal plantings."""
    import bpy

    points, colours, faces = m.arrays()
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(points))
    data.vertices.foreach_set('co', points.ravel())
    data.loops.add(faces.size)
    data.loops.foreach_set('vertex_index', faces.ravel())
    data.polygons.add(len(faces))
    data.polygons.foreach_set('loop_start', np.arange(0, faces.size, 3, dtype='i'))
    data.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    data.update(calc_edges=True)
    colour = data.color_attributes.new(name=PIGMENT, type='BYTE_COLOR', domain='POINT')
    colour.data.foreach_set('color', colours.ravel())
    data.color_attributes.active_color = colour
    data.materials.append(_plant_material())
    obj = bpy.data.objects.new(name, data)
    obj.parent = parent
    col.objects.link(obj)
    stats = dict(m.counts, triangles=len(faces), vertices=len(points), lod=lod)
    obj['coverage'] = json.dumps(stats, sort_keys=True)
    return stats


def build(scene, plan, col, lod):
    m = Mesh()
    for patch in layout(plan, lod):
        emit(m, patch, lod)
    return install(m, col, lod, NAME)
