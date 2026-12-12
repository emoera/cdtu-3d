"""Y56 · local origin on the screen wall at floor level. Viewers face +Y.

November 2020 photographs, with later school images for the lectern,
perforated panels and first tables. Dimensions, pitch, rake, hidden rows and
seating blocks are working estimates. No campus coordinates. No event media.
"""
from math import cos, pi, sin, tau
from random import Random

from lookdev import Graph

HALF = 7.35
DEPTH = 19.2
WIDTH = .56
FIRST = 6.12
PITCH = .89
ROWS = 13
STAGE = .19
RED = 'Y56 · 深红绒面'
BEECH = 'Y56 · 曲木背板'
EDGE = 'Y56 · 夹板封边'
ARM = 'Y56 · 琥珀扶手'
WALL = 'Y56 · 木纹穿孔板'
TABLE = 'Y56 · 胡桃木'
DECK = 'Y56 · 舞台木地板'
METAL = 'Y56 · 黑色烤漆'
GOLD = 'Y56 · 黄铜'
PANEL = 'Y56 · 白色吊顶'
SHADE = 'Y56 · 浅灰卷帘'
WINDOW = 'Y56 · 窗外散射光'
SPOT = 'Y56 · 筒灯'
STRIP = 'Y56 · 灯槽'
SCREEN = 'Y56 · 主幕'
TV = 'Y56 · 侧屏'
LED = 'Y56 · 横屏'
FLOOR = 'Y56 · 灰色地面'


def finishes(b):
    for name, tint, rough, metallic, glow in (
        (RED, '#b90836', .79, 0, 0), (BEECH, '#873c23', .46, 0, 0),
        (ARM, '#d88641', .38, 0, 0), (EDGE, '#ce884f', .46, 0, 0),
        (TABLE, '#532924', .38, 0, 0), (DECK, '#c99359', .49, 0, 0),
        (WALL, '#d5ab60', .68, 0, 0), (METAL, '#25242a', .37, .38, 0),
        (GOLD, '#dfad66', .3, .7, 0), (PANEL, '#d2dde9', .77, 0, 0),
        (FLOOR, '#aca8a5', .52, 0, 0), (SHADE, '#c3c4c5', .84, 0, .21),
        (WINDOW, '#c9e5ff', .34, 0, 3.5), (SPOT, '#fff7ea', .34, 0, 19.),
        (STRIP, '#fff5e7', .55, 0, 3.8), (SCREEN, '#a2b2f1', .81, 0, 1.10),
        (TV, '#568df6', .31, .14, 1.48), (LED, '#201f26', .47, 0, 0),
    ):
        mat = b.define(name, tint, rough, metallic)
        p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if glow:
            p.inputs['Emission Color'].default_value = mat.diffuse_color
            p.inputs['Emission Strength'].default_value = glow
            if hasattr(mat.cycles, 'emission_sampling'):
                mat.cycles.emission_sampling = 'NONE'
        if name not in (WALL, BEECH, ARM, DECK, TABLE, RED) or p.inputs['Base Color'].is_linked:
            continue
        g = Graph(mat.node_tree)
        pos = g.node('TexCoord', -1880, 200).outputs['Object']
        seed = g.node('ObjectInfo', -1860, -160).outputs['Random']
        xyz = g.vec('ADD', pos, seed, -1580, 200)
        if name == RED:
            p.inputs['Sheen Weight'].default_value = .13
            p.inputs['Sheen Tint'].default_value = (.8, .17, .24, 1.)
            p.inputs['Specular IOR Level'].default_value = .11
            nap = g.noise(xyz, 51., 3., -1320, 258, '短绒')
            fibre = g.noise(xyz, 470., 2., -1320, -96)
            value = g.remap(nap, .23, .72, .77, 1.19, -942, 214)
            g.set(p.inputs['Normal'], g.bump(fibre, .28, .0006, -404, -80))
        else:
            axis = (1., 17., 12.) if name in (DECK, TABLE) else (12., 10., 1.)
            vec = g.vec('MULTIPLY', xyz, axis, -1360, 400)
            grain = g.noise(vec, 5., 3.4, -1060, 395, '木纹')
            value = g.remap(grain, .2, .8, .79, 1.22, -782, 376)
            if name == WALL:
                uv = g.node('TexCoord', -1870, -540).outputs['UV']
                # Regular bore pattern fades in the distance to avoid aliasing.
                u = g.vec('DOT_PRODUCT', uv, (tau/.023, 0, 0), -1590, -322)
                v = g.vec('DOT_PRODUCT', uv, (0, tau/.023, 0), -1590, -602)
                a = g.op('COSINE', u, 0, -1290, -322)
                c = g.op('COSINE', v, 0, -1290, -602)
                dots = g.op('ADD', a, c, -1060, -380)
                holes = g.remap(dots, 1.35, 1.78, 1., .22, -830, -380)
                d = g.node('CameraData', -1060, -636).outputs['View Distance']
                fade = g.remap(d, 4., 11., 0., 1., -810, -646)
                relief = g.mix(holes, (.94, .94, .94, 1.), fade, -600, -390)
                value = g.op('MULTIPLY', value, relief, -460, 280)
                g.set(p.inputs['Normal'], g.bump(relief, .44, .003, -314, -303))
            else:
                p.inputs['Coat Weight'].default_value = .11
                g.set(p.inputs['Normal'], g.bump(grain, .16, .0004, -524, -58))
        g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, value, 1., -262, 236, 'MULTIPLY'))


def _loft(b, rings, mat):
    n = len(rings[0])
    end = n*(len(rings)-1)
    faces = [tuple(reversed(range(n))), tuple(range(end, end+n))]
    for offset in range(0, end, n):
        for i in range(n):
            j = (i+1) % n
            faces.append((offset+i, offset+j, offset+j+n, offset+i+n))
    b.mesh([p for ring in rings for p in ring], faces, mat)


def _round(w, h, r):
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(5):
            a = (i+j/4)*pi/2
            yield x*(w/2-r)+r*cos(a), y*(h/2-r)+r*sin(a)


def _pad(b, x, y, z, w, d, h, r, mat):
    lip = min(.016, h*.28, r*.5)
    _loft(b, [[(x+a, y+c, z+t) for a, c in _round(w-2*k, d-2*k, r-k)]
              for t, k in ((-h/2, lip), (-h/2+lip, 0), (h/2-lip, 0), (h/2, lip))], mat)


def _rear(x, z):
    return .162*(1.035-z)+.031*(x/.235)**2


def seat(b):
    """Padded seat with raked back, plywood shell, tag and diamond mesh pocket."""
    for mat, width, height, mid, radius, profile in (
        (RED, .494, .722, .674, .054,
         ((.118, .045), (.109, .023), (.086, .006), (.063, 0.), (.02, 0.), (0., .017))),
        (EDGE, .453, .57, .689, .046, ((.007, .004), (-.002, 0.), (-.009, 0.))),
        (BEECH, .45, .566, .688, .043, ((-.009, 0.), (-.015, .003), (-.019, .008))),
    ):
        # Cross sections face -Y. Subdivide the broad edges for the curved ply.
        rings = []
        for dy, trim in profile:
            w, h, r = width-2*trim, height-2*trim, radius-trim
            path = list(_round(w, h, r))
            ring = []
            for i, (x, v) in enumerate(path):
                nx, nv = path[(i+1) % len(path)]
                n = 9 if abs(nx-x) > .09 else 1
                for j in range(n):
                    u = x+(nx-x)*j/n
                    z = mid+v+(nv-v)*j/n
                    ring.append((u, _rear(u, z)+dy, z))
            rings.append(ring)
        _loft(b, rings, mat)
    # A lower cross member connects each shell to its two shared pedestals.
    b.box((0., .214, .352), (.547, .062, .032), METAL)
    for side in (-1, 1):
        x = side*.18
        b.box((x, .167, .37), (.035, .151, .04), METAL)
    _pad(b, 0, .325, .389, .455, .422, .054, .055, BEECH)
    _pad(b, 0, .33, .451, .458, .428, .094, .061, RED)
    b.box((0., _rear(0., .936)-.025, .936), (.061, .011, .023), GOLD)
    for x in (-.024, .024):
        b.rod((x, -.016, .936), (x, -.012, .936), .0021, METAL)
    # The bag stands slightly proud of the curved shell between two rails.
    def pocket(x, z):
        return (x, _rear(x, z)-.029-.009*(1-(x/.154)**2), z)
    for x in (-.151, .151):
        b.rod(pocket(x, .45), pocket(x, .598), .006, METAL)
        for z in (.45, .598):
            b.rod(pocket(x, z), (x, _rear(x, z)-.011, z), .007, METAL)
    for z in (.45, .598):
        for j in range(8):
            x = -.151+.302*j/8
            b.rod(pocket(x, z), pocket(x+.302/8, z), .004, METAL)
    for sign in (-1, 1):
        for i in range(-6, 12):
            x = -.151+i*.025
            a, c = max(x, -.151), min(x+.148, .151)
            if c-a < .005:
                continue
            p = pocket(sign*a, .45+a-x)
            q = pocket(sign*c, .45+c-x)
            b.rod(p, q, .00225, METAL, 5)


def arm(b):
    """Shared arm, red aisle end, fixed pedestal and open cup holder."""
    b.box((0, .235, .012), (.058, .35, .024), METAL)
    b.box((0, .235, .235), (.053, .289, .43), METAL)
    _pad(b, 0, .267, .468, .061, .45, .316, .023, RED)
    _pad(b, 0, .266, .645, .068, .463, .038, .022, ARM)
    b.rod((-.034, .391, .56), (.034, .391, .56), .013, GOLD, 16)
    b.box((0, .066, .458), (.049, .121, .11), METAL)
    b.cylinder((0, .007, .407), .044, .012, METAL, 20)
    for i in range(20):
        a, c = i*tau/20, (i+1)*tau/20
        b.rod((.044*cos(a), .007+.044*sin(a), .51),
              (.044*cos(c), .007+.044*sin(c), .51), .004, METAL, 6)
        if not i % 2:
            b.rod((.044*cos(a), .007+.044*sin(a), .41),
                  (.044*cos(a), .007+.044*sin(a), .51), .0028, METAL, 6)


def level(row):
    return ((row+1)//2)*.245


def blocks(row):
    # Left rear landing and short lateral banks remain conjectural.
    yield '中', 0., 11, 0.
    for side, key in ((-1, '左'), (1, '右')):
        if side < 0 and row >= 6:
            continue
        yield key, 5.58*side, 3, .14*side


def front_tables(b):
    for _, center, n, angle in blocks(0):
        length = n*WIDTH
        c, s = cos(angle), sin(angle)
        def plank(x, y, z, w, d, h):
            b.box((center+x*c-y*s, -FIRST+x*s+y*c, z), (w, d, h), TABLE, angle)
        plank(0, .872, .745, length, .442, .044)
        plank(0, 1.046, .409, length-.045, .035, .628)
        for x in (-length/2+.02, 0., length/2-.02):
            plank(x, .867, .363, .04, .426, .726)


def tiers(b):
    start = FIRST+.098
    b.box((0, -DEPTH/2, -.09), (2*HALF, DEPTH, .18), FLOOR)
    for i in range(1, ROWS, 2):
        end = start+2*PITCH if i < ROWS-2 else DEPTH
        top = level(i)
        b.box((0, -(start+end)/2, top/2), (HALF*2, end-start, top), FLOOR)
        b.box((0, -start+.004, top-.019), (HALF*2, .013, .038), '#706964')
        for sign in (-1, 1):
            w = 1.24 if sign > 0 or i < 9 else 3.8
            x = sign*(3.22+w/2)
            b.box((x, -start+.16, top-.18375), (w, .32, .1225), FLOOR)
            b.box((x, -start+.322, top-.136), (w, .007, .026), '#716861')
        start = end


def _glazing(b, side, y0, y1, top, count):
    x = HALF*side
    pitch = (y1-y0)/count
    for i in range(count):
        v = y0+(i+.5)*pitch
        b.box((x+side*.06, -v, top/2), (.025, pitch, top), WINDOW)
        b.box((x, -v+pitch/2, top/2), (.077, .06, top), METAL)
        for z in (1.06, 2.14):
            b.box((x, -v, z), (.062, pitch, .06), METAL)
        # Visible opening stays below the head panel on the left.
        bottom = .56 if side > 0 else top-.065
        if y0 > 9:
            bottom = 1.74+(i % 4)*.078
        b.box((x-side*.104, -v, (top+bottom)/2), (.016, pitch-.014, top-bottom), SHADE)
        b.rod((x-side*.104, -v-pitch/2+.007, bottom),
              (x-side*.104, -v+pitch/2-.007, bottom), .013, '#b0a898')


def shell(b):
    # The blank rear and left landing follow the transport-school preview.
    for j in range(12):
        x = (j-5.5)*HALF/6
        b.box((x, -DEPTH-.057, 3.), (HALF/6-.004, .114, 6.), WALL)
        for k in range(4):
            b.box((x, .058, (k+.5)*1.16), (HALF/6-.004, .116, 1.155), WALL)
    b.box((0, .117, 2.32), (HALF*2, .04, 4.64), '#795b39')
    b.box((0, -.009, .246), (10.45, .036, .118), METAL)
    for side in (-1, 1):
        # Shallow entrance portals either side of the dais.
        x = side*6.28
        b.box((side*HALF, -1.54, 2.5), (.16, 3.08, 5.), WALL)
        b.box((x, -.87, 3.56), (2.14, 1.74, 2.14), WALL)
        b.box((side*7.07, -2.22, 2.4), (.56, 1.70, 4.8), WALL)
        b.box((x, -.046, 1.097), (1.52, .095, 2.194), TABLE)
        for i in (-1, 1):
            b.box((x+i*.356, -.104, 1.07), (.701, .046, 2.14), '#885739')
            b.box((x+i*.076, -.151, 1.08), (.024, .063, .32), GOLD)
        b.box((x, -.05, 2.357), (.39, .048, .12), '#287553')
        b.box((x, -.078, 2.357), (.215, .01, .033), '#d2f9b1')
        b.box((side*7.09, -10.02, 2.91), (.52, .94, 5.82), WALL)
        b.box((side*7.35, -18.58, 3.), (.14, 1.24, 6.), WALL)
    b.box((-HALF, -6.315, 4.), (.14, 6.47, 2.48), WALL)
    b.box((-HALF, -14.24, 3.), (.14, 7.53, 6.), WALL)
    _glazing(b, -1, 3.07, 9.55, 2.76, 8)
    _glazing(b, 1, 3.07, 9.55, 5.12, 9)
    _glazing(b, 1, 10.49, 17.98, 5.78, 9)
    for side in (-1, 1):
        for y in (-3.25, -10.34):
            x = 6.02*side
            z = 2.71 if y > -4 else 3.39
            b.box((x, y, z), (1.786, .085, 1.002), METAL)
            b.box((x, y-.046, z), (1.744, .01, .967), TV)
            b.box((6.63*side, y+.112, z), (.63, .126, .126), METAL)
            b.box((6.51*side, y+.098, z+.98), (.34, .33, .483), METAL, -.27*side)
            b.box((6.75*side, y+.173, z+.98), (.38, .08, .08), METAL)


def ceiling(b):
    # Each transverse light cove follows a shallow camber. The lens adds
    # further apparent curvature in wide-angle photographs.
    b.box((0, -1.67, 4.59), (2*HALF, 3.34, .19), PANEL)
    for y, count in ((-.45, 5), (-2.67, 9)):
        for i in range(count):
            x = 12.*(i/(count-1)-.5)
            b.cylinder((x, y, 4.486), .088, .018, '#ad9a87')
            b.cylinder((x, y, 4.475), .07, .009, SPOT)
    for sign in (-1, 1):
        b.box((sign*7.03, -11.28, 5.36), (.71, 16., 1.10), PANEL)
    b.box((0, -11.27, 5.95), (2*HALF+.1, 16., .19), PANEL)
    for i in range(8):
        y = -3.34-i*1.99
        z = 4.77+.135*i

        def band(front, back, low, high, mat):
            rings = []
            for j in range(25):
                x = (j-12)*.56
                h = z-.215*(x/6.72)**2
                rings.append([(x, y+u, h+v) for u, v in
                              ((back, low), (front, low), (front, high), (back, high))])
            _loft(b, rings, mat)

        band(.005, -1.79, -.052, .06, PANEL)
        band(.014, -.09, -.18, .05, PANEL)
        band(-1.82, -1.99, .015, .09, STRIP)
        band(-1.79, -1.82, -.047, .1, PANEL)
        for j in range(10):
            x = (j-4.5)*1.37
            h = z-.215*(x/6.72)**2
            b.cylinder((x, y-1.9, h-.013), .081, .023, '#ac9f91')
            b.cylinder((x, y-1.9, h-.029), .079, .012, SPOT)


def _monitor(b, x, y, z):
    b.box((x, y, z+.011), (.243, .18, .022), METAL)
    b.box((x, y, z+.154), (.063, .05, .268), METAL)
    b.box((x, y+.02, z+.244), (.492, .046, .298), METAL)
    b.box((x, y+.044, z+.244), (.478, .007, .283), '#36424e')


def dais(b):
    # Rounded apron corners, a narrow dark plinth and a separate deck finish.
    _pad(b, 0, -1.575, .086, 10.36, 3.15, .172, .47, FLOOR)
    _pad(b, 0, -1.575, .181, 10.39, 3.15, .018, .47, DECK)
    b.box((0, -.09, 2.42), (3.60, .065, 2.28), METAL)
    b.box((0, -.127, 2.42), (3.49, .013, 2.17), SCREEN)
    b.box((0, -.085, 3.61), (3.88, .17, .097), PANEL)
    b.box((0, -.078, 4.071), (8.65, .148, .81), METAL)
    b.box((0, -.155, 4.071), (8.57, .009, .73), LED)

    # White data projector, lens and bracket. Blank screens at all angles.
    b.cylinder((0, -7.16, 4.118), .028, 1.586, PANEL)
    b.box((0, -7.16, 3.316), (.32, .185, .052), '#989894')
    _pad(b, 0, -7.16, 3.216, .554, .404, .15, .034, PANEL)
    b.rod((-.14, -6.958, 3.212), (-.14, -6.91, 3.212), .058, METAL, 20)
    for i in range(16):
        b.box((.012+i*.014, -7.364, 3.215), (.006, .004, .062), '#afa9a5')

    # Stripped podium with a narrow neck below the monitor.
    x, y = -3.82, -2.15
    _loft(b, [[(x+a, y+c, STAGE+z) for a, c in _round(w, d, .024)]
              for z, w, d in ((0, .72, .61), (.053, .72, .61), (.082, .657, .541),
                              (.156, .642, .54), (.79, .44, .41), (.812, .51, .45),
                              (.897, .51, .45), (.955, .643, .515), (.97, .83, .62),
                              (1.09, .83, .62))], TABLE)
    _monitor(b, x, y+.035, STAGE+1.09)
    for k in range(3):
        x = -1.5+1.47*k
        y = -1.82
        b.box((x, y, .917), (1.468, .78, .074), TABLE)
        b.box((x, y-.332, .573), (1.44, .068, .627), TABLE)
        for s in (-1, 1):
            b.box((x+s*.683, y, .537), (.082, .73, .694), TABLE)
            b.box((x+s*.574, y-.38, .57), (.032, .038, .415), TABLE)
            b.box((x, y-.38, .57+s*.211), (1.182, .038, .033), TABLE)
    for x in (-1.16, 0., 1.16):
        _pad(b, x, -.805, 1.025, .573, .12, .868, .056, METAL)
        _pad(b, x, -.976, .634, .557, .509, .087, .057, METAL)
        for sign in (-1, 1):
            b.box((x+sign*.22, -1., .226), (.042, .441, .072), METAL)
            b.box((x+sign*.22, -.805, .43), (.042, .041, .423), METAL)
        b.cylinder((x-.29, -1.904, .966), .071, .022, METAL)
        b.rod((x-.29, -1.904, .971), (x-.29, -1.75, 1.217), .008, METAL)
        b.rod((x-.29, -1.75, 1.217), (x-.29, -1.698, 1.24), .02, METAL)
    _monitor(b, -1.87, -1.90, .954)


def pots(b):
    rng = Random(56)
    for sign in (-1, 1):
        x, y = sign*4.81, -1.37
        b.cylinder((x, y, .43), .166, .48, PANEL, 24, .229)
        b.cylinder((x, y, .68), .242, .052, PANEL, 24)
        b.cylinder((x, y, .707), .212, .012, '#413225', 24)
        for i in range(16):
            a = i*2.4
            reach = rng.uniform(.13, .31)
            tip = (x+reach*cos(a), y+reach*sin(a), rng.uniform(1.08, 1.66))
            b.rod((x, y, .70), tip, .016, '#645334', 6, .007)
            for j in range(16):
                angle = rng.uniform(a-1.69, a+1.69)
                u, v = cos(angle), sin(angle)
                r = rng.uniform(.05, .246)
                z = tip[2]+rng.uniform(-.054, .157)
                start = (tip[0]+r*u, tip[1]+r*v, z)
                b.rod(tip, start, .0034, '#404730', 5)
                leaf = rng.choice(('#235334', '#245e3b', '#32723c', '#487b3a'))
                _loft(b, [[(start[0]+u*d-v*w*c, start[1]+v*d+u*w*c,
                           z+h+.013*abs(c)+dz) for c, dz in
                          ((-1, 0), (0, -.002), (1, 0), (0, .002))]
                          for d, w, h in ((0, .003, 0), (.057, .04, .02),
                                          (.127, .032, -.006), (.177, .002, -.054))], leaf)
