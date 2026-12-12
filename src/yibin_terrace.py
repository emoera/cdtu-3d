"""Y03 upper gallery. TJAD photos 17–18 and level-three plan 28.

The lake is east, the cafe to the south (decreasing facade u). The two
existing stair openings leave a narrower strip than in the photographs.
The two rows fit behind them, on the actual slab. Sizes, finishes, weave,
fixings and individual furniture positions are inferred. Units are metres.
"""
from itertools import pairwise
from math import cos, pi, sin, tau
from random import Random

BOARD = 'room_terrace_board'
FRAME = 'room_terrace_enamel'
CANE = 'room_terrace_cane'
CLOTH = 'room_terrace_canvas'
HEM = 'room_terrace_binding'
POLE = 'room_terrace_ash'
WEIGHT = 'room_terrace_ballast'
GLASS = 'room_terrace_glass'
RUBBER = 'room_gasket'
STEEL = 'room_lobby_alloy'


def _material(b, name, color, rough, metal=0.):
    m = b.define(name, color, rough, metal)
    if not getattr(m, 'node_tree', None) or m.get('terrace_finish'):
        return None
    from lookdev import Graph
    m['terrace_finish'] = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    g = Graph(m.node_tree)
    pos = g.node('TexCoord', -1880, 270, '楼体米制坐标').outputs['Object']
    return m, g, p, pos


def decking(b):
    """Board runs parallel to the facade, shared across separate deck plates."""
    finish = _material(b, BOARD, '#67493f', .58)
    if not finish:
        return BOARD
    m, g, p, pos = finish
    planks = g.node('TexBrick', -1390, 1010, '长板与错缝')
    planks.offset = .5
    planks.offset_frequency = 2
    for k, v in (('Vector', pos), ('Color1', m.diffuse_color),
                 ('Color2', (.076, .036, .031, 1.)), ('Scale', 1.),
                 ('Mortar', (.011, .007, .006, 1.)), ('Mortar Size', .0022),
                 ('Mortar Smooth', .55), ('Brick Width', 3.15), ('Row Height', .135)):
        g.set(planks.inputs[k], v)
    long = g.vec('MULTIPLY', pos, (.092, 1., 1.), -1550, 40)
    grain = g.noise(long, 93., 2.7, -1240, 79, '木纹')
    fibers = g.remap(grain, .23, .74, .72, 1.18, -970, 151)
    shade = g.mix(planks.outputs[0], fibers, .85, -619, 839, 'MULTIPLY')
    wear = g.noise(pos, 1.3, 3.2, -1510, -392, '擦洗痕迹')
    g.set(p.inputs['Base Color'], g.mix(shade, wear, .22, -311, 596, 'MULTIPLY'))
    g.set(p.inputs['Roughness'], g.remap(wear, .28, .7, .41, .66, -426, 64))
    depth = g.op('SUBTRACT', 1., planks.outputs['Fac'], -887, -371)
    joint = g.bump(depth, .76, .0026, -534, -501, '板边倒角')
    fine = g.bump(grain, .28, .00027, -247, -453)
    g.set(fine.node.inputs['Normal'], joint)
    g.set(p.inputs['Normal'], fine)
    return BOARD


def _finishes(b):
    """Small-scale breakup follows the object, never the camera or frame."""
    for name, color, rough, frequency in (
            (FRAME, '#302c2b', .323, 302.), (POLE, '#976744', .375, 124.),
            (CANE, '#503a31', .35, 207.), (WEIGHT, '#a4a29b', .566, 92.),
            (CLOTH, '#891a2d', .706, 448.), (HEM, '#651728', .635, 405.)):
        data = _material(b, name, color, rough, .29 if name == FRAME else 0.)
        if not data:
            continue
        m, g, p, pos = data
        cloth = name in (CLOTH, HEM)
        if cloth:
            m['soft_fabric'] = True
            g.set(p.inputs['Sheen Weight'], .183)
            g.set(p.inputs['Sheen Roughness'], .71)
            g.set(p.inputs['Sheen Tint'], (.45, .139, .163, 1.))
        elif name in (POLE, CANE):
            g.set(p.inputs['Coat Weight'], .236)
            g.set(p.inputs['Coat Roughness'], .294)
        xyz = g.vec('MULTIPLY', pos, (1., 1., .073 if name == POLE else .63), -1540, 178)
        pores = g.noise(xyz, frequency, 2.3, -1280, 240, '表面细纹')
        marks = g.noise(xyz, 7.2, 3.1, -1270, 626, '褪色与磨损')
        batch = g.node('NewGeometry', -1270, 1061).outputs['Random Per Island']
        dye = g.remap(batch, 0., 1., .81, 1.185, -1002, 975)
        grade = g.mix(m.diffuse_color, dye, .82, -752, 910, 'MULTIPLY')
        fade = g.remap(marks, .27, .74, .795, 1.17, -839, 459)
        g.set(p.inputs['Base Color'], g.mix(grade, fade, .91, -394, 536, 'MULTIPLY'))
        g.set(p.inputs['Roughness'], g.remap(pores, .25, .7, rough-.112, rough+.11, -529, 71))
        g.set(p.inputs['Normal'], g.bump(pores, .38, .000286 if cloth else .000108, -482, -300))
    data = _material(b, GLASS, '#aec8c8', .028)
    if data:
        # A closed, lightly green disk. Pressed texture on the underside
        # scatters transmitted light. The top can still give a sharp glint.
        _, g, p, pos = data
        g.set(p.inputs['Base Color'], (.852, .937, .935, 1.))
        g.set(p.inputs['Transmission Weight'], 1.)
        g.set(p.inputs['IOR'], 1.517)
        grain = g.noise(pos, 104., 1.34, -1290, 187, '压花钢化玻璃')
        geom = g.node('NewGeometry', -1590, -205)
        up = g.vec('DOT_PRODUCT', geom.outputs['Normal'], (0., 0., 1.), -1270, -108)
        sign = g.remap(geom.outputs['Backfacing'], 0., 1., 1., -1., -1270, -390)
        face = g.op('MULTIPLY', up, sign, -1032, -160)
        waviness = g.remap(face, -.71, .71, .69, .202, -785, -189)
        pattern = g.bump(grain, .69, .00241, -488, 44)
        g.set(pattern.node.inputs['Strength'], waviness)
        g.set(p.inputs['Normal'], pattern)


def _skin(b, rows, mat, loop=False, caps=False):
    """Join equal rings. Rings run anticlockwise about the sweep tangent."""
    n = len(rows[0])
    end = n * (len(rows)-1)
    ends = [(k, k+n) for k in range(0, end, n)]
    if loop:
        ends.append((end, 0))
    faces = [(a+i, a+(i+1)%n, c+(i+1)%n, c+i) for a, c in ends for i in range(n)]
    if caps:
        faces.extend((tuple(reversed(range(n))), tuple(range(end, end+n))))
    b.mesh([p for row in rows for p in row], faces, mat)


def _circle(at, r, h, n):
    return [at(r*cos(tau*j/n), r*sin(tau*j/n), h) for j in range(n)]


def _lathe(b, at, profile, mat, n):
    """Sweep a closed section (radius, height) around a vertical axis."""
    _skin(b, [_circle(at, r, h, n) for r, h in profile], mat, loop=True)


def _bent(b, path, radius, mat=FRAME, loop=False):
    """Round tubing following a horizontal curve with a changing height."""
    from mathutils import Vector
    path = [Vector(p) for p in path]
    n = 5 if b.lod else 9
    rows = []
    last = None
    for i, p in enumerate(path):
        after = path[(i+1)%len(path)] if loop or i+1 < len(path) else p
        before = path[i-1] if loop or i else p
        along = (after-before).normalized()
        u = Vector((-along.y, along.x, 0.)).normalized()
        if last is not None and last.dot(u) < 0.:
            u.negate()
        last = u
        v = along.cross(u)
        rows.append([p + radius*(u*cos(tau*j/n)+v*sin(tau*j/n)) for j in range(n)])
    _skin(b, rows, mat, loop=loop, caps=not loop)


def _weave(b, surface, nu, nv, bounds=None):
    """Alternating closed rattan strips over a curved seat or back.

    Coordinates in [-1,1]. In each direction the last cross section beds
    into the bordering tube. Adjacent strips rise on opposite crossings.
    """
    if b.lod:
        count = 12
        points = []
        for j in range(count+1):
            v = 2*j/count-1
            reach = bounds(v) if bounds else 1.
            points.extend(surface((2*i/count-1)*reach, v, 0.) for i in range(count+1))
        faces = [(i, i+1, i+count+2, i+count+1)
                 for j in range(count) for i in range(j*(count+1), j*(count+1)+count)]
        b.mesh(points, faces, CANE)
        return
    for swap, across, along in ((False, nv, nu), (True, nu, nv)):
        half = .54/across
        for j in range(across):
            t = (2*j+1)/across-1
            reach = bounds(t) if bounds else 1.
            rows = []
            # Keep the final over/under level until the strip has entered
            # the tube. Starting the next fold in the short free end would
            # cut through the last crossing, especially on the curved rim.
            grid = [(i, (2*i+1)/along-1.) for i in range(along)]
            run = [(i, u) for i,u in grid if abs(u) < reach-.001]
            for i, s in [(run[0][0], -reach), *run, (run[-1][0], reach)]:
                rise = .00263 if (i+j+int(swap))%2 else -.00263
                pts = []
                for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    u, v = s, t+a*half
                    if swap:
                        u, v = v, s
                    pts.append(surface(u, v, rise+c*.00071))
                rows.append(pts[::-1] if swap else pts)
            _skin(b, rows, CANE, caps=True)


def _chair(b, at):
    """Splayed feet, a shallow dished seat and a flared wraparound back."""
    def radius(t):
        return max(.00001, 1.-abs(t)**3.4)**(1./3.4)

    def seat(u, v, r):
        return at(.217*u, .222*v, .427+.011*(u*u+v*v)+r)

    def back(u, v, r):
        a = u*1.84
        x = (.235+.014*v+r)*cos(a) + .01
        y = (.256+.014*v+r)*sin(a)
        lower = .543 + .031*u*u
        top = .793 - .113*u*u
        return at(x, y, lower+(top-lower)*(.5+v*.5))

    _weave(b, seat, 21, 21, radius)
    _weave(b, back, 39, 11)
    n = 14 if b.lod else 48
    rim = []
    for i in range(n):
        a = tau*i/n
        scale = (abs(cos(a))**3.4 + abs(sin(a))**3.4)**(-1./3.4)
        rim.append(seat(scale*cos(a), scale*sin(a), 0.))
    _bent(b, rim, .012, loop=True)
    for v in (-1, 1):
        _bent(b, [back(2*i/n-1, v, 0.) for i in range(n+1)], .0115)
    sides = 6 if b.lod else 10
    for s in (-1, 1):
        # The bent ends of the back return onto the seat. Rear uprights
        # fasten under its lower rail. Keep all four foot plugs on the slab.
        b.rod(back(s, -1., 0.), back(s, 1., 0.), .011, FRAME, sides)
        tie = seat(-.301, s*.994, -.002)
        b.rod(tie, back(s, -1., 0.), .0095, FRAME, sides)
        points = []
        for facing in (-1, 1):
            x, y = facing*.193, s*.176
            base = at(x*1.128, y*1.193, .016)
            mid = at(x*1.035, y*1.075, .248)
            top = seat(facing*.843, s*.775, -.003)
            b.rod(at(x*1.128, y*1.193, 0.), base, .013, RUBBER, sides)
            b.rod(base, top, .0108, FRAME, sides, .0127)
            points.append(mid)
            if facing > 0:
                b.rod(top, back(s*.42, -1., 0.), .011, FRAME, sides)
        if not b.lod:
            b.rod(*points, .0057, FRAME, 8)


def _table(b, at):
    """Central hole through tempered glass. The mast and the four bent
    supports stand separately on the timber, as in TJAD's near table.
    """
    n = 18 if b.lod else 64
    # Low cast ballast and a tapered socket, independent of the table.
    b.cylinder(at(0., 0., .005), .205, .010, RUBBER, n)
    b.cylinder(at(0., 0., .022), .226, .025, WEIGHT, n, .218)
    b.cylinder(at(0., 0., .046), .218, .024, WEIGHT, n, .065)
    b.cylinder(at(0., 0., .137), .050, .167, STEEL, n//2, .034)
    b.cylinder(at(0., 0., .221), .035, .014, RUBBER, n//2)
    b.cylinder(at(0., 0., 1.311), .0196, 2.18, POLE, n//2)
    if not b.lod:
        for h in (.247, .667, 1.026):
            b.cylinder(at(0., 0., h), .021, .019, STEEL, 24)
        b.rod(at(.03, 0., .166), at(.069, 0., .166), .005, STEEL, 12)
        b.rod(at(.067, 0., .166), at(.078, 0., .166), .014, FRAME, 16)
    for j in range(4):
        a = tau*(j+.5)/4
        def leg(r, h, a=a):
            return at(r*cos(a), r*sin(a), h)
        b.rod(leg(.347, 0.), leg(.347, .019), .0132, RUBBER, n//4)
        path = [leg(r, h) for r, h in ((.347, .017), (.333, .066), (.313, .089),
                (.078, .261), (.061, .299), (.061, .417), (.075, .464),
                (.278, .673), (.307, .699), (.367, .704))]
        _bent(b, path, .0117)
    _lathe(b, at, ((.047, .34), (.076, .34), (.076, .365), (.047, .365)), FRAME, n//2)
    _lathe(b, at, ((.354, .704), (.392, .704), (.396, .71), (.396, .732),
                  (.392, .738), (.383, .738), (.383, .721), (.354, .721)), FRAME, n)
    _lathe(b, at, ((.358, .721), (.382, .721), (.382, .726), (.358, .726)), RUBBER, n)
    _lathe(b, at, ((.026, .726), (.382, .726), (.382, .734), (.026, .734)), GLASS, n)
    _lathe(b, at, ((.021, .72), (.026, .72), (.026, .734), (.034, .734),
                  (.034, .738), (.021, .738)), RUBBER, n//2)


def _parasol(b, at, rng):
    """Three lapped skirts, gathered beneath the vents and tied shut.

    Each profile sample specifies mean radius, height, fold depth and
    vertical scallop. Turn the seams independently as the bundle narrows.
    The open lower hems have a return and visible rib ends underneath.
    """
    phase = rng.random()*tau
    twist = rng.uniform(.23, .48)
    n = 32 if b.lod else 88
    def cloth(profile):
        rows = []
        for width, z, fold, scallop in profile:
            points = []
            for j in range(n):
                u = tau*j/n
                theta = u+phase+twist*(z-1.49)+.035*sin(2*u+z*5)
                ridge = 8*u + .48*sin(3*u+phase+z) + .19*sin(z*13+u)
                drape = .71*cos(ridge) + .228*sin(2*ridge) + .173*cos(u*3+phase)
                r = width + fold*drape
                h = z - scallop*(.6*cos(ridge)+.35*sin(3*u+phase)+.15*cos(5*u))
                points.append(at(r*cos(theta), r*sin(theta), h))
            rows.append(points)
        _skin(b, rows[1:], CLOTH)
        _skin(b, rows[:2], HEM)
        if not b.lod:
            _bent(b, rows[0], .0025, HEM, loop=True)
            # Join the hidden edge of the turned hem to the main fabric.
            inward = []
            origin = at(0., 0., 0.)
            for x,y,z in rows[0]:
                inward.append((x*.945+origin[0]*.055, y*.945+origin[1]*.055, z+.009))
            _skin(b, [inward, rows[0]], HEM)
        return rows
    # Sewn skirt flares below the tie. The two narrow capes lap over the
    # tightly furled main canopy, leaving a dark reveal below each one.
    lower = cloth(((.172, 1.087, .045, .051), (.173, 1.101, .044, .051),
                   (.168, 1.151, .041, .034), (.143, 1.277, .032, .021),
                   (.111, 1.406, .018, .013), (.079, 1.472, .006, 0.),
                   (.079, 1.544, .006, 0.), (.097, 1.588, .021, .008),
                   (.109, 1.707, .03, .011), (.111, 1.824, .024, .013),
                   (.092, 1.942, .021, .009), (.075, 2.061, .014, .006),
                   (.054, 2.165, .008, 0.), (.017, 2.333, .001, 0.)))
    cloth(((.133, 1.913, .028, .026), (.134, 1.927, .028, .026),
           (.135, 1.981, .031, .023), (.12, 2.082, .028, .013),
           (.101, 2.166, .022, .008), (.073, 2.278, .019, .007),
           (.018, 2.354, .001, 0.)))
    cloth(((.108, 2.258, .017, .018), (.108, 2.269, .017, .018),
           (.095, 2.294, .017, .01), (.065, 2.337, .013, .007),
           (.033, 2.364, .002, .002), (.018, 2.366, .001, 0.)))
    # A belt with bound edges and a press stud closes around the waist.
    _lathe(b, at, ((.072, 1.483), (.087, 1.483), (.087, 1.534), (.072, 1.534)), HEM, n//2)
    b.cylinder(at(0., 0., 2.373), .036, .016, POLE, 16, .032)
    b.sphere(at(0., 0., 2.412), (.024, .024, .029), POLE, 12, 6)
    if b.lod:
        return
    for i in range(8):
        a = phase + tau*i/8
        p = at(.053*cos(a), .053*sin(a), 1.496)
        q = lower[0][i*n//8]
        b.rod(p, q, .0038, FRAME, 7)
        b.sphere(q, (.0064, .0064, .008), HEM, 8, 4)
    for i in range(2):
        _bent(b, _circle(at, .087, 1.488+.04*i, n//2), .0018, CLOTH, loop=True)
    offset = phase+.36
    def buckle(r):
        return at(r*cos(offset), r*sin(offset), 1.507)
    b.rod(buckle(.082), buckle(.091), .008, STEEL, 12)
    b.rod(buckle(.09), buckle(.092), .006, HEM, 12)


def _infill(f, a, c, y, deck, low=.13, high=1.025):
    """A thin pane clamped to two existing vertical surfaces."""
    # Reuse the lobby's low-reflectance air-backed glass on both sides.
    a += .009
    c -= .009
    if c-a < .062:
        return
    f.sheet((a+c)*.5, y, deck+(low+high)*.5, c-a, high-low, 'room_lobby_door0')
    if f.lod:
        return
    for z in (low, high):
        f.box((a+c)*.5, y, deck+z, c-a, .011, .0025, 'room_lobby_laminate')
    for x, sign in ((a, 1), (c, -1)):
        f.box(x, y, deck+(low+high)*.5, .002, .011, high-low, 'room_lobby_laminate')
        for z in (low+.113, high-.12):
            u = x+sign*.011
            f.box(x-sign*.005, y, deck+z, .011, .031, .046, STEEL)
            f.box(u, y, deck+z, .037, .015, .047, RUBBER)
            for side in (-1, 1):
                f.box(u, y+.011*side, deck+z, .04, .008, .042, STEEL)
                f.line((u, y+side*.014, deck+z), (u, y+side*.017, deck+z),
                       .0056, 'steel', 8)


def _guard(f, w, back, deck, fore, stair, posts):
    """Retain the two side lights, cap rail and fourteen posts at the void.

    Split the clear spans around the two square roof bearings. The return
    along the second opening stops beside the top of the link stair.
    """
    y = -back*.612
    pitch = (fore[1]-fore[0])/14
    supports = []
    for j in range(14):
        x = fore[0]+(j+.5)*pitch
        supports.append((x, .0215))
        # The centreline of each post is directly on the slab edge. Return
        # the foot plate inboard to place both anchors over the solid slab.
        f.box(x, y-.041, deck+.048, .096, .149, .018, STEEL)
        if not f.lod:
            for k in (-1, 1):
                f.b.cylinder(f.pt(x+k*.031, y-.087, deck+.061), .008, .008, 'steel', 6)
    supports.extend((x, .1465) for x in posts)
    for side, x in zip((-1, 1), fore):
        f.box(x, y, deck+.557, .054, .047, 1.036, STEEL)
        f.box(x+side*.012, y, deck+.05, .097, .144, .022, STEEL)
        supports.append((x, .027))
        end = -back*(.302+.603/2)
        f.box(x, (end+y)*.5, deck+1.083, .064, end-y, .062, STEEL)
        center = (end-.088)*.5
        f.box(x+side*.012, center, deck+.058, .088, -end-.088, .038, STEEL)
        f.box(x, center, deck+.078, .061, -end-.088, .006, RUBBER)
    for (a, da), (c, dc) in pairwise(sorted(supports)):
        _infill(f, a+da, c-dc, y, deck)

    # The back of the indoor flight was unguarded. The new posts stand on
    # the solid side, clear of the stair well and the topmost landing.
    rear = -back*.58-.076
    left, right = stair[0]-.079, stair[1]+.072
    f.line((left, rear, deck+1.085), (right, rear, deck+1.085),
           .032, STEEL, 8 if f.lod else 20)
    count = round((right-left)/.969)
    xs = [left+(right-left)*j/count for j in range(count+1)]
    for x in xs:
        f.box(x, rear, deck+.554, .044, .044, 1.03, 'steel')
        f.box(x, rear, deck+.048, .101, .12, .018, STEEL)
    for a,c in pairwise(xs):
        _infill(f, a+.022, c-.022, rear, deck)

    # Across the closed end of this well, meet the existing rail. Keep
    # the opposite end clear for people arriving up the link stair.
    f.line((left, rear, deck+1.085), (left, -1.58, deck+1.085),
           .032, STEEL, 8 if f.lod else 20)
    for j in range(4):
        y = rear+(-1.58-rear)*(j+.5)/4
        length = (-1.58-rear)/4
        f.b.face([f.pt(left, y+s*(length/2-.032), deck+z)
                  for s,z in ((-1,.126), (1,.126), (1,1.025), (-1,1.025))], 'room_lobby_door0')
        f.box(left, y, deck+.083, .061, length-.062, .088, 'steel')
        if j < 3:
            f.box(left, y+length/2, deck+.554, .044, .044, 1.03, 'steel')
            f.box(left, y+length/2, deck+.048, .103, .089, .018, STEEL)

    # The two posts at -3 and -2 column pitches carry the existing south
    # handrail. Insert the missing supports and thin panels between them.
    bay = .76*w/8
    limits = (-4*bay+.086, -3*bay, left, -2*bay, fore[0]-.061)
    for a,c in pairwise(limits):
        count = max(1, round((c-a)/1.035))
        for j in range(count):
            x = a+(c-a)*j/count
            if j or a not in (-3*bay, -2*bay):
                f.box(x, -1.577, deck+.566, .047, .067, 1.054, 'steel')
            _infill(f, x+.0235, x+(c-a)/count-.0235, -1.58, deck, low=.218)
    f.box(limits[-1], -1.577, deck+.566, .047, .067, 1.054, 'steel')


def _doors(f, w, back, deck):
    """Air-backed panes in front of the two existing pale wall bays.

    Photo 18 shows a transom and long pulls on the terrace side. The
    masonry stays intact. These are closed leaves with no room beyond.
    """
    bay = .76*w/8
    pitch = bay/5
    bottom = deck+.039
    pane = -back+.603
    # Deep jambs fit the gaps in the existing lining. Slim glazing channels
    # occupy only the last 12 cm between the tabletop and the pale wall.
    for u in (-2*bay, -bay, 0.):
        f.box(u, -back+.452, bottom+1.696, .076, .377, 3.392, STEEL)
    for i in range(10):
        x = (i-9.5)*pitch
        mat = 'room_lobby_door0' if i%3 else 'room_lobby_door1'
        door = i in (0, 1, 5, 6)
        for z, height in ((1.426, 2.736), (3.08, .50)):
            f.sheet(x, pane, bottom+z, pitch-.024, height, mat)
        f.box(x, pane+.007, bottom+.037, pitch-.007, .048, .068, STEEL)
        f.box(x, pane-.019, bottom+2.813, pitch-.007, .086, .043, STEEL)
        f.box(x, pane-.006, bottom+3.36, pitch-.007, .125, .063, STEEL)
        if i%5:
            # At the meeting stiles of a door pair only a clear seal shows.
            u = x-pitch/2
            if i%5 == 1:
                f.box(u, pane, bottom+1.426, .026, .013, 2.736, 'room_lobby_door0')
                f.box(u, pane, bottom+3.08, .043, .045, .50, STEEL)
            else:
                f.box(u, pane, bottom+1.66, .028, .051, 3.319, STEEL)
        if not f.lod:
            for side in (-1, 1):
                f.box(x+side*(pitch/2-.017), pane, bottom+1.427,
                      .005, .016, 2.733, 'room_lobby_laminate')
            f.box(x, pane+.022, bottom+2.791, pitch-.022, .006, .006, RUBBER)
            f.box(x, pane+.03, bottom+.010, pitch-.008, .009, .012, RUBBER)
        if not door:
            continue
        sign = 1 if i%5==0 else -1
        u = x+sign*(pitch/2-.105)
        for z in (.833, 1.564):
            f.line((u,pane-.009,bottom+z), (u,pane+.012,bottom+z), .027, RUBBER, 12)
            f.line((u,pane+.011,bottom+z), (u,pane+.075,bottom+z), .015, STEEL, 16)
        f.line((u,pane+.074,bottom+.801), (u,pane+.074,bottom+1.596),
               .018, STEEL, 10 if f.lod else 24)
        if not f.lod:
            for z in (.131, 2.732):
                f.box(x-sign*(pitch/2-.108), pane+.002, bottom+z, .181, .046, .095, STEEL)
                f.box(x-sign*(pitch/2-.108), pane+.005, bottom+z, .189, .024, .103, RUBBER)


def _placement(f, u, depth, base, angle):
    # Work right-handed within the furniture. Only facade 'out' is reversed.
    c, s = cos(angle), sin(angle)
    def point(x, y, z):
        return f.pt(u+c*x-s*y, -depth-s*x-c*y, base+z)
    return point


def furniture(f, back, deck):
    """Four tables on the lake side, three on the inside, clear of doors.

    Centre rows on the rear strip. Chairs face each other along u. Leave
    both column lines, the aisle and the approach from the gallery clear.
    """
    rng = Random('Y03 roof terrace')
    for row, depth in enumerate((back*.612+.62, back-1.125)):
        for u in (-3.65, -8.575, -14.28, -17.03)[row:]:
            x = u+rng.uniform(-.044, .044)
            d = depth+rng.uniform(-.022, .022)
            base = deck+.039
            table = _placement(f, x, d, base, rng.uniform(-.12, .12))
            _table(f.b, table)
            _parasol(f.b, table, rng)
            for side in (-1, 1):
                yaw = rng.uniform(-.164, .164)+(pi if side < 0 else 0.)
                chair = _placement(f, x+side*rng.uniform(.646, .731),
                                   d+rng.uniform(-.039, .039), base, yaw)
                _chair(f.b, chair)


def furnish(f, w, back, deck, fore, stair, posts):
    _finishes(f.b)
    _guard(f, w, back, deck, fore, stair, posts)
    _doors(f, w, back, deck)
    furniture(f, back, deck)
