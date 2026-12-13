"""A sample dining hall for the Yibin model, in metres.

Y05 image 4 constrains table spacing, trim and a central T support.
Y23 photographs 679/682 show the three pairs of doors, column finishes,
ceiling and empty four-seat tables. Y44 photographs 4/5 show the serving
hatch and seating in use. The stall marker is visible in Y44. Neither source
locates the photos within a building. The front five bays of the model's
first canteen are a staging choice. Layout, levels and counts are estimates.
"""
from math import cos, pi, sin, tau
from random import Random

FLOOR = .092
BAYS = 5
# Ratios fitted to Y05. The absolute 1.414 m width and the available depth
# of this particular wing remain estimates. See tools/fit_yibin_dining.py.
TABLE_DEPTH = .640
TABLE_X = (4.76, 6.96, 10.42, 12.65)
TABLE_Y = tuple(1.225 + 2.50*j for j in range(5))
SEAT_Y = .673
BACK_Y, BACK_Z = .87, .77


def opening(b, kind, w, d, h, floors, hole, entrance, ground):
    """Match the model envelope of 1280199186 only. Keep the Web core solid."""
    if (b.lod >= 2 or not entrance or kind != 'canteen' or
            (w, d, h, floors, hole) != (78, 65, 14, 3, (31, 23))):
        return 0.
    length = w - ground*2
    return BAYS * length / round(length/5.8)


class _Hall:
    """Positive Y points into the hall from the recessed line of doors."""
    def __init__(self, kit, width, front, back):
        self.b, self.lod = kit, kit.lod
        self.width, self.front, self.depth = width, front, back-front

    def pt(self, x, y, z):
        return x, self.front + y, FLOOR + z

    def box(self, x, y, z, w, d, h, material):
        self.b.box(self.pt(x, y, z), (w, d, h), material)

    def rod(self, start, end, radius, material, n=10, r2=None):
        self.b.rod(self.pt(*start), self.pt(*end), radius, material, n, r2)

    def mesh(self, points, faces, material):
        self.b.mesh([self.pt(*p) for p in points], faces, material)

    def pane(self, x, y, bottom, w, top, material):
        self.b.face([self.pt(x+u*w, y, z) for u, z in (
            (-.5, bottom), (.5, bottom), (.5, top), (-.5, top))], material)


def _polished_stone(g, p, m, point, island):
    """Y05/4 piers. Broad tilted veins, mineral filler and a polished face.

    Slight board-to-board shifts follow the existing horizontal cuts. The
    first cut is .89 m above finished floor, subsequent cuts are .881 m apart.
    """
    slab = g.vec('DOT_PRODUCT', point, (0., 0., 1.), -1610, 350)
    z = g.op('SUBTRACT', slab, FLOOR+.009, -1410, 527)
    row = g.op('DIVIDE', z, .881, -1210, 643)
    course = g.op('FLOOR', row, 0., -1000, 739)
    phase = g.vec('SCALE', (1.91, .57, 2.41), course, -792, 760)
    shift = g.vec('SCALE', (10.2, 7.6, 4.3), island, -1530, 959)
    coord = g.vec('ADD', point, shift, -1210, 998)
    xyz = g.vec('ADD', coord, phase, -553, 871)
    band = g.vec('MULTIPLY', xyz, (1.4, 1.6, 10.6), -355, 681)
    drift = g.noise(xyz, 2.2, 3.4, -360, 344, '石材走向')
    bend = g.vec('SCALE', (1.24, .61, 2.64), drift, -147, 304)
    cut = g.vec('ADD', band, bend, 60, 687)
    strata = g.noise(cut, 1.17, 4.1, 288, 629, '层理')
    veins = g.remap(strata, .621, .742, 0., .76, 519, 689)
    fine = g.noise(xyz, 85., 2.6, 281, 243, '石英颗粒')
    sediment = g.remap(strata, .21, .79, .62, 1.14, 520, 1086)
    neutral = g.mix(m.diffuse_color, sediment, 1., 725, 1095, 'MULTIPLY')
    base = g.mix(neutral, (.78, .761, .735, 1.), veins, 930, 906)
    g.set(p.inputs['Base Color'], g.mix(base, fine, .103, 1140, 827, 'MULTIPLY'))
    gloss = g.remap(fine, .24, .76, .148, .262, 738, 220, '抛光')
    g.set(p.inputs['Roughness'], gloss)
    g.set(p.inputs['Coat Weight'], .33)
    g.set(p.inputs['Coat Roughness'], .121)
    g.set(p.inputs['Normal'], g.bump(fine, .13, .000056, 968, 142))
    p.location = (1420, 833)
    next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL').location = (1760, 833)


def _palette(b):
    from yibin_lobby import _brushed, _glazing
    _glazing(b, 'room_dine_door', FLOOR)
    _glazing(b, 'room_dine_guard', FLOOR, 0)
    _brushed(b, 'room_dine_inox', '#b9bdc1', .198, .88, FLOOR)
    if not b.lod:
        _vessel_finishes(b)
    for name, color, rough, metal in (
            ('frame', '#222832', .318, .45),
            ('trim', '#d1d0c6', .22, .58),
            ('porcelain', '#f4efe2', .169, 0.),
            ('number', '#145ba6', .23, .06),
            ('mint', '#259373', .39, .04),
            ('herb', '#528039', .54, 0.),
            ('leaf', '#336933', .391, 0.)):
        b.define('room_dine_'+name, color, rough, metal)
    for name, color, power in (
            ('lamp', '#fffae9', 36.), ('violet', '#6373f9', 2.7)):
        m = b.define('room_dine_'+name, color, .38)
        if getattr(m, 'node_tree', None):
            p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value = m.diffuse_color
            p.inputs['Emission Strength'].default_value = power
    # Object coordinates maintain the grain across round backs and bent edges.
    for name, color, scale, rough in (
            ('maple', '#efbd70', (1.7, 40., 39.), .221),
            ('slat', '#ac7150', (37., 1.5, 13.), .297),
            ('marble', '#c9c3bb', None, .21),
            ('quartz', '#e4e0d8', (293., 293., 293.), .244)):
        m = b.define('room_dine_'+name, color, rough)
        if not getattr(m, 'node_tree', None) or m.get('dining_finish'):
            continue
        from lookdev import Graph
        m['dining_finish'] = True
        g = Graph(m.node_tree)
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        point = g.node('TexCoord', -1880, 180, '表面米制坐标').outputs['Object']
        per_part = g.node('NewGeometry', -1860, 630).outputs['Random Per Island']
        if name == 'marble':
            _polished_stone(g, p, m, point, per_part)
            continue
        shift = g.vec('SCALE', (11., 3., 7.), per_part, -1580, 560)
        coord = g.vec('ADD', point, shift, -1370, 340)
        coord = g.vec('MULTIPLY', coord, scale, -1160, 340)
        grain = g.noise(coord, 1.9, 3., -960, 306, '纹理')
        grain.node.inputs['Distortion'].default_value = .52
        if name == 'quartz':
            shade = g.remap(grain, .54, .67, 1., .42, -680, 330)
        else:
            shade = g.remap(grain, .225, .77, .72, 1.101, -680, 330)
        g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, shade, 1., -361, 432, 'MULTIPLY'))
        g.set(p.inputs['Roughness'], g.remap(grain, .28, .67, rough-.067, rough+.111, -391, 130))
        g.set(p.inputs['Coat Weight'], .31 if name == 'maple' else .107)
        g.set(p.inputs['Normal'], g.bump(grain, .22, .00013, -337, -140))


def _entrance(r, high):
    """Five existing structural bays. Open the six leaves as in Y23/679."""
    bay = r.width/BAYS
    pane = bay/6
    dark = 'room_dine_frame'
    inox = 'room_dine_inox'
    for i in range(-2, 3):
        x = i*bay
        low = .115 if i else 2.42
        for j in range(6):
            u = x + (j-2.5)*pane
            r.pane(u, -.016, low, pane-.022, high-.031, 'room_dine_door')
            r.box(u-pane*.5, -.023, (high+low)/2, .057, .095, high-low, dark)
        for z in ((.124, 1.15, 2.42, 3.27, high-.04) if i else (2.42, 3.27, high-.04)):
            r.box(x, -.025, z, bay, .094, .064, dark)
        if i:
            r.box(x, 0, .055, bay, .19, .11, 'room_dine_marble')
        r.box(x-bay*.5, .017, high/2, .135, .19, high, dark)
    r.box(r.width/2, .017, high/2, .135, .19, high, dark)
    for i in (-1, 0, 1):
        x = 2*i*pane
        r.box(x, -.442, -.046, pane*2-.02, .884, .092, 'room_tile')
        r.box(x, -.409, .003, pane*2-.083, .765, .006, 'room_base')
        for s in (-1, 1):
            u = x + s*(pane-.077)
            r.box(u, 0, 1.197, .084, .109, 2.394, dark)
            r.b.face([r.pt(u, y, z) for y, z in (
                (.053, .097), (.915, .097), (.915, 2.365), (.053, 2.365))], 'room_dine_guard')
            for z in (.089, 2.336):
                r.box(u, .485, z, .063, .884, .084, inox)
            r.box(u, .916, 1.218, .049, .037, 2.297, inox)
            for side in (-1, 1):
                v = u+side*.055
                r.rod((v, .827, .49), (v, .827, 1.874), .018, inox, 6)
            for z in (.56, 1.807):
                r.rod((u-.055, .827, z), (u+.055, .827, z), .016, inox, 6)


def _ceiling(r):
    """Slatted ceiling on dark carriers, then white bulkhead over the queue."""
    width, split = r.width, 11.85
    n = 232 if not r.lod else 144
    pitch = width/n
    r.box(0, split/2, 3.748, width, split, .09, 'room_dine_frame')
    for i in range(n):
        r.box((i+.5-n*.5)*pitch, split/2, 3.557, pitch*.465, split, .132, 'room_dine_slat')
    for j in range(9):
        r.box(0, (.5+j)*split/9, 3.659, width, .069, .078, 'room_rail')
    for j in range(5):
        for i in range(-5, 6):
            x, y = i*round(2.62/pitch)*pitch, 1.15 + 2.35*j
            if r.lod:
                r.box(x, y, 3.479, .115, .115, .016, 'room_dine_lamp')
            else:
                r.rod((x, y, 3.464), (x, y, 3.626), .072, 'room_dine_frame', 12)
                r.rod((x, y, 3.462), (x, y, 3.468), .052, 'room_dine_lamp', 12)
    end = r.depth
    r.box(0, (end+split)/2, 3.471, width, end-split, .422, 'room_ceiling')
    r.box(0, split, 3.58, width, .061, .645, 'room_rail')
    for i in range(-6, 7):
        x = i*2.198
        r.box(x, 13.281, 3.248, .097, 2.83, .027, 'room_dine_inox')
        r.box(x, 13.281, 3.232, .073, 2.821, .011, 'room_led1')
        if not i % 2:
            continue
        r.box(x+1.048, 13.174, 3.245, .681, .681, .034, 'room_dine_inox')
        r.box(x+1.048, 13.174, 3.225, .633, .633, .014, 'room_rail')
        if not r.lod:
            for k in range(-9, 10):
                r.box(x+1.048, 13.174+.032*k, 3.212, .621, .017, .024, 'room_flash')


def _board(r, x, y, top, w, d, radius):
    """White edging around a thin amber laminate with rounded corners."""
    if r.lod:
        r.box(x, y, top-.019, w, d, .038, 'room_dine_maple')
        return
    points = []
    steps = 3 if w > 1. else 1
    for k, (dx, dy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(steps+1):
            a = pi*.5*(k+j/steps)
            points.append((x+dx*(w/2-radius)+radius*cos(a), y+dy*(d/2-radius)+radius*sin(a)))
    n = len(points)
    rings = [(u, v, z) for z in (top-.034, top-.003) for u, v in points]
    sides = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
    r.mesh(rings, sides+[tuple(reversed(range(n)))], 'room_dine_trim')
    r.mesh(rings[n:]+[(x+(u-x)*.993, y+(v-y)*.99, top) for u, v in points],
           sides+[tuple(range(n, 2*n))], 'room_dine_maple')


def _back_support(r, x, y, sign):
    """Bent rectangular steel section from outer feet to the round backs."""
    n = 2 if r.lod else 6
    points = []
    for i in range(-1, n+1):
        a = max(0, i)*pi/(2*n)
        for u, v in ((-.018, -.022), (.018, -.022), (.018, .022), (-.018, .022)):
            points.append((x+u, y+sign*(BACK_Y+(.165+v)*cos(a)),
                           .008 if i < 0 else .517+(BACK_Z-.517+v)*sin(a)))
    faces = []
    for i in range(0, 4*(n+1), 4):
        for j in range(4):
            a, b = i+j, i+(j+1)%4
            faces.append((a, b, b+4, a+4))
    faces += [(3, 2, 1, 0), tuple(range(4*n+4, 4*n+8))]
    if sign < 0:
        faces = [tuple(reversed(q)) for q in faces]
    r.mesh(points, faces, 'room_dine_frame')


def _table(r, x, y):
    """Y05 image 4 and Y23/682. One centre post, paired seats and a book rack."""
    dark = 'room_dine_frame'
    _board(r, x, y, .756, 1.414, TABLE_DEPTH, .037)
    from yibin_dining_panels import decal
    decal(r, x, y)
    # The tabletop load passes through the middle rail to the two crossbars.
    r.box(x, y, .697, 1.104, .058, .050, dark)
    r.box(x, y, .531, .063, .067, .318, dark)
    r.box(x, y, .384, .059, 2*SEAT_Y+.054, .057, dark)
    if not r.lod:
        # Under-table wire rack. Turn each side up to meet the underside.
        for side in (-1, 1):
            p = y+side*.153
            r.rod((x-.496, p, .617), (x+.496, p, .617), .012, dark, 8)
            for s in (-1, 1):
                last = x+s*.496, p, .617
                for j in range(1, 5):
                    a = j*pi/8
                    nxt = x+s*(.496+.059*sin(a)), p, .676-.059*cos(a)
                    r.rod(last, nxt, .012, dark, 8)
                    last = nxt
                r.rod(last, (last[0], p, .722), .012, dark, 8)
        for s in (-1, 1):
            r.box(x+s*.496, y, .617, .023, .306, .024, dark)
            r.box(x+s*.49, y, .705, .054, .505, .034, dark)
    for side in (-1, 1):
        v = y+side*SEAT_Y
        r.box(x, v, .39, 1.34, .052, .05, dark)
        for s in (-1, 1):
            u = x+s*.378
            _board(r, u, v, .449, .47, .357, .019)
            edge = x+s*.653
            _back_support(r, edge, y, side)
            outer = BACK_Y+.165
            r.box(edge, y+side*(outer+SEAT_Y)*.5, .39, .036, outer-SEAT_Y, .049, dark)
            r.box(edge, y+side*outer, .014, .059, .062, .028, dark)
            if not r.lod:
                for hand in (-1, 1):
                    r.box(u+hand*.144, v, .403, .037, .274, .024, dark)
        # The middle upright ends at the crossbar. Only the outer feet
        # continue down to the floor. No toe posts under the seats.
        v = y+side*BACK_Y
        r.rod((x-.668, v, BACK_Z), (x+.668, v, BACK_Z), .044, 'room_dine_maple', 10 if r.lod else 24)
        r.box(x, y+side*(BACK_Y+SEAT_Y)*.5, .388, .035, BACK_Y-SEAT_Y+.04, .04, dark)
        r.box(x, v, (.39+BACK_Z)*.5, .032, .038, BACK_Z-.39, dark)
        if not r.lod:
            for u in (-.653, 0., .653):
                r.rod((x+u-.021, v, BACK_Z), (x+u+.021, v, BACK_Z), .047, dark, 16)
            for z in (.377, .399):
                r.rod((x, y+side*(SEAT_Y+.025), z), (x, y+side*(SEAT_Y+.030), z),
                      .006, 'room_dine_inox', 6)


def _plant(r, x, y, rng):
    r.rod((x, y, 0), (x, y, .409), .151, 'room_dine_porcelain', 10, .211)
    r.rod((x, y, .408), (x, y, .413), .195, 'soil', 10)
    if r.lod:
        r.b.sphere(r.pt(x, y, .667), (.266, .314, .34), 'room_dine_leaf', n=7, rings=4)
        return
    for i in range(30):
        a = i*2.4
        radius = rng.uniform(.198, .34)*(1-i*.016)
        rise = .47+i*.018
        length = rng.uniform(.135, .228)
        u, v = cos(a), sin(a)
        # A leaf of the last planter reached through the new tabletop.
        # Turn the long fronds along the aisle, away from both hard sides.
        clear = .267 if x*u < 0 else .41
        if abs(u)*(radius+length) > clear:
            u *= clear/(abs(u)*(radius+length))
            v = (1 if v >= 0 else -1)*(1-u*u)**.5
        p = x+radius*u, y+radius*v, rise
        r.rod((x+.027*u, y+.027*v, .403), p, .004, 'room_dine_leaf', 4)
        shape = ((0., 0., 0.), (.38, .06, .048), (.46, 0., .023), (.38, -.06, .056),
                 (.8, .039, -.017), (.84, -.031, -.033), (1., 0., -.091))
        pts = [(p[0]+length*u*t+w*v, p[1]+length*v*t-w*u, rise+z) for t, w, z in shape]
        r.mesh(pts, [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 5, 3), (4, 6, 5, 2)],
               rng.choice(('room_dine_leaf', 'room_dine_herb')))


def _columns(r):
    """Veined square piers, clipped posters, pots and suspended blue fixtures."""
    from yibin_dining_panels import grille, posters
    rng = Random(682)
    for i in (-3, -1, 1, 3):
        x = i*r.width/(2*BAYS)
        for j, y in enumerate((5.59, 11.02)):
            r.box(x, y, 1.758, .692, .692, 3.516, 'room_dine_marble')
            r.box(x, y, .064, .704, .704, .128, 'room_skirt')
            r.box(x, y, 3.454, .728, .728, .083, 'room_dine_frame')
            posters(r, x, y, i, j)
            if not r.lod:
                for k in range(3):
                    r.box(x, y, .89+.881*k, .695, .695, .005, 'room_grout')
            if i*j <= 1:
                _plant(r, x+(.637 if i>0 else -.637), y, rng)
            if j or r.lod:
                continue
            u = x+.74
            for s in (-1, 1):
                r.rod((u+s*.236, y, 2.734), (u+s*.236, y, 3.697), .006, 'steel', 5)
            grille(r, u, y)


def _marker(r, x, y):
    """One 03 window decal documented in Y44/4, drawn in the glass plane."""
    z = 1.451
    for dy, radius, mat in ((0., .071, 'number'), (-.002, .066, 'porcelain'), (-.003, .064, 'number')):
        r.rod((x, y+dy, z), (x, y+dy-.001, z), radius, 'room_dine_'+mat, 32)
    def arc(u, v, a, b, rx, rz):
        pts = []
        for i in range(25):
            t = a+(b-a)*i/24
            for dx in (0., .004):
                pts.append((x+u+(rx-dx)*cos(t), y-.005, z+v+(rz-dx)*sin(t)))
        r.mesh(pts, [(k, k+2, k+3, k+1) for k in range(0, 48, 2)], 'room_dine_porcelain')
    arc(-.017, 0, 0, tau, .014, .034)
    arc(.013, .016, -.5*pi, .922*pi, .015, .018)
    arc(.013, -.016, -.922*pi, .5*pi, .015, .018)


def _terminal(r, x, y):
    from yibin_counter import terminal
    terminal(r, x, y)


def _vessel_finishes(b):
    """Keep the casework and number decal flat. Only turned vessels interpolate."""
    from yibin_lobby import _brushed
    _brushed(b, 'room_dine_turned', '#b9bdc1', .247, .91)
    steel = b.mat('room_dine_turned')
    glaze = b.define('room_dine_glaze', '#eee9da', .176)
    if getattr(steel, 'node_tree', None):
        steel['soft_fabric'] = True  # Kit.flush interpolates vertex normals.
    if not getattr(glaze, 'node_tree', None) or glaze.get('soft_fabric'):
        return
    from lookdev import Graph
    glaze['soft_fabric'] = True
    g = Graph(glaze.node_tree)
    p = next(n for n in glaze.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    point = g.node('TexCoord', -1180, 220, '器皿米制坐标').outputs['Object']
    grain = g.noise(point, 321., 1.7, -926, 198, '釉面细纹')
    g.set(p.inputs['Roughness'], g.remap(grain, .23, .76, .131, .234, -534, 208))
    g.set(p.inputs['Normal'], g.bump(grain, .16, .000037, -445, -122))


def _turned(r, x, y, z, profile, finish):
    """Revolve a section in mm from underside to inner floor. Keep one closed shell."""
    n = 24
    ring = [(cos(tau*j/n), sin(tau*j/n)) for j in range(n)]
    points = [(x+.001*a*u, y+.001*a*v, z+.001*h) for a, h in profile for u, v in ring]
    faces = [tuple(reversed(range(n)))]
    for start in range(0, len(points)-n, n):
        for j in range(n):
            a, b = start+j, start+(j+1)%n
            faces.append((a, b, b+n, a+n))
    faces.append(tuple(range(len(points)-n, len(points))))
    r.mesh(points, faces, finish)


def _bowl(r, x, y, z, stack=1):
    """Y44 shows pale tableware. Shape, count and stacking depth are estimates."""
    # The 35 mm foot bears on the 39 mm flat well of the dish underneath.
    profile = ((30, 5), (32, 5), (33, 1), (35, 0), (37, 1), (37.8, 6),
               (58, 23), (67, 35), (73, 49),
               (79, 65.7), (78.5, 67.4), (77, 68), (75.2, 66.6),
               (70.5, 51.5), (63.5, 36), (54, 25), (46, 18), (39, 16))
    for i in range(stack):
        _turned(r, x, y, z+i*.016, profile, 'room_dine_glaze')


def _pail(r, x, y, z):
    """Estimated hollow prep pot with a spun shoulder and rolled rim."""
    # Short tangents keep the long sidewall straight through its reflections.
    profile = ((163, 0), (169, 0), (172.55, 1), (173, 5),
               (198, 226), (198.45, 230), (202.5, 231), (204, 233.6),
               (203.5, 236.3), (201, 237.5), (197.9, 236.2), (196.68, 232),
               (196, 226), (171, 6), (169, 2.4), (165, 2.1))
    _turned(r, x, y, z, profile, 'room_dine_turned')


def _tray(r, x, y, z):
    """Pressed four-well tray in mm. A folded lip carries the next tray 14 mm up."""
    points, faces = [], []
    directions = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    arc = [(cos(j*pi/4), sin(j*pi/4)) for j in range(8)]

    def point(u, v, h):
        points.append((x+u*.001, y+v*.001, z+h*.001))
        return len(points)-1

    def contour(u, v, w, d, a, h, outer=False):
        ring = []
        for k, (s, t) in enumerate(directions):
            for j in range(3):
                dx, dy = arc[(k*2+j)%8]
                ring.append(point(u+s*(w-a)+a*dx, v+t*(d-a)+a*dy, h))
            if outer:
                dx, dy = arc[(k*2+2)%8]
                ring.append(point(w*dx, d*dy, h))
        return ring

    def bridge(a, b):
        for j in range(len(a)):
            q = (a[j-1], a[j], b[j], b[j-1])
            faces.append(q if q[0] != q[1] else q[1:])

    # Lay the complete rim from the underside to the four upper quarter panels.
    before = None
    for w, h in ((187, 32.8), (192, 32.8), (194, 31), (194, 21),
                 (194.5, 20), (197, 21), (197, 32), (195, 34), (192, 34), (187, 34)):
        row = contour(0, 0, w, w-48, w-171, h, True)
        if before is None:
            bottom = row
        else:
            bridge(before, row)
        before = row

    # Share the centre and four edge midpoints between adjacent wells.
    # Use a single pressed section for both faces, 1.2 mm apart vertically.
    for rim, dz in ((row, 0.), (bottom, -1.2)):
        start = len(faces)
        centre = point(0, 0, 34+dz)
        for k, (s, t) in enumerate(directions):
            corner = rim[k*4:k*4+3]
            ends = (corner, [rim[k*4+3]]*3, [centre]*3, [rim[k*4-1]]*3)
            last = [i for j in range(4) for i in ends[(j-k)%4]]
            for w, d, a, h in ((87, 63, 18, 34), (84, 60, 15, 33),
                              (82, 58, 14, 30), (69.5, 45.5, 21, 5),
                              (67, 43, 19, 2), (63, 39, 16, 1.2), (61, 37, 14, 1.2)):
                ring = contour(90*s, 66*t, w, d, a, h+dz)
                bridge(last, ring)
                last = ring
            faces.append(tuple(last))
        if dz:
            faces[start:] = [f[::-1] for f in faces[start:]]
    r.mesh(points, faces, 'room_dine_turned')


def _service(r):
    """Stone ledges, stainless rails and real pass-throughs below fixed glass."""
    dark, steel = 'room_dine_frame', 'room_dine_inox'
    y = 14.9
    step = 1.93
    width = 12*step
    r.box(0, y+.109, .446, width, .751, .892, 'room_dine_marble')
    r.box(0, y-.271, .069, width, .023, .138, steel)
    r.box(0, y-.06, .917, width+.052, 1.023, .074, 'room_dine_quartz')
    r.box(0, y-.518, .862, width+.039, .105, .046, dark)
    r.box(0, y+.104, 2.765, width, .342, .991, 'room_dine_marble')
    r.box(0, y-.082, 2.603, width, .061, .682, dark)
    r.box(0, y-.007, 1.325, width, .073, .069, steel)
    r.box(0, y-.007, 2.23, width, .083, .092, steel)
    for s in (-1, 1):
        bay = (r.width-width)/2
        u = s*(width+bay)/2
        r.box(u, y, 1.627, bay, .432, 3.254, 'room_dine_marble')
        r.box(u, y-.24, 1.147, 1.384, .065, 2.294, dark)
        r.box(u, y-.287, 1.125, 1.297, .038, 2.25, 'room_shade0')
        r.box(u, y-.313, 1.124, .009, .024, 2.249, dark)
        for k in (-1, 1):
            r.box(u+.085*k, y-.346, 1.117, .033, .066, .559, steel)
        r.box(u, y-.248, 2.477, .375, .054, .152, 'room_dine_mint')
    for i in range(-6, 7):
        x = i*step
        r.box(x, y, 1.607, .071, .096, 1.307, steel)
        r.box(x, y-.049, 1.777, .018, .009, .855, 'room_flash')
        if i == 6:
            continue
        u = x+step/2
        r.pane(u, y, 1.347, step-.045, 2.198, 'room_dine_guard')
        r.box(u, y-.017, 1.799, .038, .043, .828, steel)
        from yibin_counter import panels
        panels(r, i + 6, u, y, step)
        r.box(u, y+.139, 2.224, step-.086, .094, .035, 'room_led0')
        if i % 2 == 0:
            _terminal(r, x+.245, y-.247)
        if r.lod:
            continue
        if i in (-5, -1, 3):
            for k in range(3):
                _tray(r, u+.239, y+.211, .954+.014*k)
        if i in (-4, 0, 3):
            _tray(r, u+.054, y-.282, .954)
        if i in (-3, 0, 2, 4):
            _bowl(r, u+.539, y+.104, .954, stack=4)
    _marker(r, 0, y-.055)
    # A shallow prep zone backed by the original courtyard wall.
    r.box(0, 16.84, .451, width, .723, .9, 'room_shade0')
    r.box(0, 16.839, .91, width+.02, .761, .043, steel)
    r.box(0, 16.773, 2.462, width, .811, .714, steel)
    for i in range(-6, 6):
        x = step*(i+.5)
        r.box(x, 16.776, 2.092, step-.162, .095, .042, 'room_led1')
        r.box(x, 16.347, 2.436, step-.051, .056, .556, 'room_flash')
        if not r.lod:
            r.box(x, 17.038, 1.603, step-.038, .36, .044, steel)
            for s in (-1, 1):
                r.box(x+s*.87, 17.126, 1.521, .043, .07, 1.041, steel)
                _pail(r, x+s*.577, 16.863, .91+.043/2)


def build(b, width, pitch, ground, inner):
    """Close the end of the ground-ring cut and fit the sample in that void."""
    front = -65/2 + ground
    back = -inner[1]/2
    r = _Hall(b, width, front, back)
    _palette(b)
    high = pitch - .072 - FLOOR
    r.box(0, r.depth-.122, high/2, width, .244, high, 'room_dine_marble')
    r.box(0, r.depth/2, -FLOOR/2, width, r.depth, FLOOR, 'room_tile')
    for s in (-1, 1):
        x = s*(width/2-.054)
        r.box(x, r.depth/2, high/2, .108, r.depth, high, 'room_dine_marble')
        r.box(x-.055*s, r.depth/2, .081, .023, r.depth, .162, 'room_skirt')
        for j in range(6):
            r.box(x-.055*s, (j+.5)*2.15, 1.73, .031, .009, 3.46, 'room_shade0')
        # A closed service door occupies each end of the cross aisle.
        u = x-.082*s
        r.box(u, 13.168, 1.201, .081, 1.752, 2.402, 'room_dine_frame')
        r.box(u-.045*s, 13.168, 1.164, .022, 1.613, 2.328, 'room_guide')
        for k in (-1, 1):
            r.box(u-.067*s, 13.168+k*.41, 1.62, .037, .605, .979, 'room_rail')
            r.box(u-.072*s, 13.168+k*.41, 1.62, .036, .555, .939, 'glass_dark')
            r.box(u-.097*s, 13.168+k*.089, 1.172, .088, .044, .443, 'room_dine_inox')
            r.box(u-.061*s, 13.168+k*.41, .114, .015, .772, .212, 'room_dine_inox')
        r.box(u-.072*s, 13.168, 1.176, .024, .012, 2.352, 'room_rail')
    _entrance(r, high)
    _ceiling(r)
    _columns(r)
    _service(r)
    for s in (-1, 1):
        for x in TABLE_X:
            for y in TABLE_Y:
                _table(r, s*x, y)
    if not r.lod:
        for sign, column, row in ((1, 0, 2), (-1, 1, 1), (1, 2, 4), (-1, 3, 3)):
            x, y = sign*TABLE_X[column], TABLE_Y[row]
            _bowl(r, x+.292, y+.19, .756)
            for s in (-1, 1):
                r.b.box(r.pt(x+.452+s*.009, y+.168, .759), (.006, .239, .006), 'wood', -.18)
            r.b.box(r.pt(x-.233, y-.024, .785), (.18, .096, .058), 'room_dine_mint', .12)
            r.b.box(r.pt(x-.233, y-.024, .815), (.108, .038, .005), 'room_dine_porcelain', .12)
