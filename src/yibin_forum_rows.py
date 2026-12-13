"""Y64 · curved audience floor. Facing the screen is +Y, up is +Z.

Arc lengths refer to the centre of the number on the rear veneer. The
photograph constrains the left wing much better than the far side. Model
indices continue across both passages. This is not an occupancy schedule.
"""
from math import sin, cos, sqrt, pi, tau, exp
from random import Random

import bpy
from campuskit import Kit
from lookdev import Graph
from yibin_lecture import _loft, _pad, _round, _shoulders

HALF = 9.65
DEPTH = 14.6
FLOOR_Z = -.32
STAGE_DEPTH = 3.777
FIRST, RADIUS = 6.038, 14.67
PITCH, RISE = .872, .133
WALK_Z = FLOOR_Z-RISE
FIRST_NOSE = .963
WIDTH, AISLE = .50, 1.05
# Outer wings are presumed mirrored. The final row is a continuation
# behind the foreground backs. The centre block is partly occluded.
ROWS = tuple((w, 14, w) for w in (6, 7, 8, 9, 9, 9, 8, 8, 8))
VARIANTS = 14
DECK = 'Y64 · 橡木地板'
RED = 'Y64 · 绒面软包'
WOOD = 'Y64 · 榉木贴面'
PLY = 'Y64 · 夹板封边'
ARM = 'Y64 · 扶手木条'
RAIL = 'Y64 · 磨砂铝'
BLACK = 'Y64 · 杯托'
NET = 'Y64 · 弹力网线'
TAG = 'Y64 · 座牌'
INDEX = 'Y64_model_number'
PLATE_Z = .975


def level(row):
    return FLOOR_Z+RISE*row


def point(row, along):
    """Row and arc length to world pose, with shared arms at half pitch."""
    r = RADIUS+row*PITCH
    angle = along/r
    return (r*sin(angle), RADIUS-FIRST-r*cos(angle), level(row)), angle


def banks(row):
    left, middle, right = ROWS[row]
    limit = middle*WIDTH/2
    yield '左', left, -limit-AISLE-left*WIDTH
    yield '中', middle, -limit
    yield '右', right, limit+AISLE


def _tiers(b):
    # Sweep one section along the entire tiered floor, with one edge
    # shared by each nosing and its riser. Y66b and Y66c show a step BELOW row 1.
    sections = []
    for j in range(-96, 97):
        x = HALF*j/96

        def y(rad):
            depth = sqrt(rad*rad-x*x)+FIRST-RADIUS
            # Return the outside nosings into the splay behind the displays.
            if abs(x) > 7.212:
                depth = max(depth, 1.60+(abs(x)-7.212)*1.50+.08*(rad-13.7))
            return -depth

        profile = [(-DEPTH, WALK_Z)]
        trim = []
        for i in range(len(ROWS)):
            r, z = (RADIUS+PITCH*(i-1)+.082 if i else RADIUS-FIRST_NOSE), level(i)
            k = len(profile)
            profile.extend(((y(r), level(i-1)), (y(r), z-.018), (y(r), z),
                            (y(r+.017), z), (y(r+.024), z), (y(r+.031), z)))
            trim.extend((k+1, k+2, k+4))
        profile.append((-DEPTH, level(len(ROWS)-1)))
        sections.append([(x, v, h) for v, h in profile])
    start = len(b.f)
    _loft(b, sections, DECK)
    rail = b.slots.setdefault(RAIL, len(b.slots))
    for k in range(start+2, len(b.f), len(profile)):
        for edge in trim:
            b.indices[k+edge] = rail


def _finishes(b):
    for name, tint, rough, metal in (
        (RED, '#c33338', .8, 0), (WOOD, '#f6a566', .39, 0),
        (PLY, '#ac813a', .38, 0), (ARM, '#c27231', .34, 0),
        (RAIL, '#bfc2c2', .3, .63), (BLACK, '#191619', .34, 0),
        (NET, '#242025', .77, 0), (TAG, '#c6cfbd', .20, .94),
    ):
        m = b.define(name, tint, rough, metal)
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if name not in (RED, WOOD, ARM) or p.inputs['Base Color'].is_linked:
            continue
        from yibin_forum_finishes import upholstery
        upholstery(m, p, cloth=name == RED, rail=name == ARM)


def _back(x, z):
    return .14*(PLATE_Z-z)+.31*max(0., .686-z)+.028*(x/.225)**2


def _shell(b):
    # Horizontal bend in the veneer below the head pad. Both the bevel
    # and the glue line follow the bend down the sides of the shell.
    bevel = [(.005, 0.), (.0015, .001), (0., .0035), (0., .012), (.003, .014)]
    levels = ((.264, .207), (.382, .212), (.672, .226),
              (.686, .228), (.7, .229), (.992, .232))
    points, faces, rim = [], [], []
    previous = None
    for layer, (inset, d) in enumerate(bevel):
        start = len(points)
        for z, half in levels:
            for x, edge in _shoulders(half, .023, 7, 14, inset):
                h = z+edge if z < .3 else z-edge if z > .9 else z
                points.append((x, _back(x, h)+d, h))
        n = (len(points)-start)//len(levels)
        end = len(points)-n
        ring = (list(range(start, start+n))+list(range(start+2*n-1, end+n, n))+
                list(range(end+n-2, end-1, -1))+list(range(end-n, start, -n)))
        if layer in (0, len(bevel)-1):
            for k in range(start, end, n):
                for j in range(k, k+n-1):
                    face = (j, j+1, j+1+n, j+n)
                    faces.append(face if layer == 0 else face[::-1])
        if previous:
            for i in range(len(ring)):
                if layer in (2, 3):
                    rim.append(len(faces))
                faces.append((previous[i-1], ring[i-1], ring[i], previous[i]))
        previous = ring
    begin = len(b.f)
    # Only the perimeter of each bevel layer contributes to the rim.
    keep = {j: i for i, j in enumerate(sorted({v for face in faces for v in face}))}
    b.mesh([points[j] for j in keep], [tuple(keep[j] for j in f) for f in faces], WOOD)
    for i in rim:
        b.indices[begin+i] = b.slots.setdefault(PLY, len(b.slots))


def _bolster(b, rng):
    # A deep fold follows the break in the veneer. The shorter horizontal
    # indentation on the upper pad fades well before the two shoulders.
    profile = ((.017, .31), (.042, .304), (.076, .314), (.091, .353),
               (.103, .508), (.103, .641), (.101, .662), (.094, .675),
               (.084, .681), (.069, .685), (.062, .687), (.070, .689),
               (.084, .692), (.092, .698), (.095, .709), (.095, .752),
               (.095, .811), (.095, .830), (.095, .839), (.095, .844),
               (.095, .848), (.095, .854), (.095, .863), (.094, .885),
               (.09, .948), (.084, .984), (.073, 1.), (.056, 1.006),
               (.035, 1.005), (.021, 1.), (.016, .992), (.016, .982),
               (.015, .955), (.015, .7), (.015, .686), (.015, .672))
    crown, bias = rng.uniform(.003, .009), rng.uniform(-.003, .003)
    dent, center = rng.uniform(.002, .009), rng.uniform(-.14, .14)
    phase = rng.uniform(-pi, pi)
    rings = []
    for x, edge in _shoulders(.23, rng.uniform(.025, .036), 10, 20):
        t = x/.23
        lift = (crown*(1.-t*t)+bias*t-dent*exp(-((x-center)/.062)**2))
        crease = .011*exp(-(t/.49)**8)
        ring = []
        for d, z in profile:
            h = z + max(0., (z-.89)/.116)*(lift-edge)
            h += max(0., (.42-z)/.116)*edge
            h += .002*sin(4.*t+phase)*exp(-((z-.844)/.05)**2)
            u = x*(1.-.099*min(1., max(0., (.73-z)/.063)))
            depth = .051+(d-.051)*(1.-.68*abs(t)**20)
            depth -= crease*exp(-((z-.844)/.009)**2)
            ring.append((u, _back(u, h)+depth, h))
        rings.append(ring)
    _loft(b, rings, RED)


def _pocket(b, rng):
    # Cords are bent through common crossings. Vary both the opening
    # and the tension of the diamond mesh, leaving the brackets fixed.
    sag, bow, pull = rng.uniform(.003, .017), rng.uniform(.006, .024), rng.uniform(-.6, .6)

    def knot(x, z):
        u, v = x/.15, (z-.49)/.18
        slack = (1.-u*u)*(1.+pull*u)*v*(4.7-4.*v)
        return x, _back(x, z)-.013-.01*v-bow*slack, z-sag*slack

    def cord(path, radius):
        dx, dz = path[-1][0]-path[0][0], path[-1][2]-path[0][2]
        unit = radius/sqrt(dx*dx+dz*dz)
        section = [(dz*unit*cos(i*tau/5), radius*sin(i*tau/5),
                    -dx*unit*cos(i*tau/5)) for i in range(5)]
        _loft(b, [[(x+u, y+v, z+w) for u, v, w in section] for x, y, z in path], NET)

    for x in (-.15, .15):
        b.rod(knot(x, .49), knot(x, .67), .0065, BLACK)
        for z in (.49, .67):
            b.rod(knot(x, z), (x, _back(x, z)+.004, z), .006, BLACK)
    for z in (.49, .67):
        cord([knot(i*.015, z) for i in range(-10, 11)], .004 if z < .5 else .0027)
    for sign in (-1, 1):
        for i in range(-20, 10, 2):
            start = i*.015
            low, high = max(0, -10-i), min(12, 10-i)
            if high <= low:
                continue
            cord([knot(sign*(start+j*.015), .49+j*.015) for j in range(low, high+1)], .00165)


def _cup(b, rng):
    # Y64, row 8: the open rims of seats 6 and 7 lie alongside the
    # lower corners of the nets. The axes tilt back less than the shells.
    angle = rng.uniform(.225, .265)
    z0 = rng.uniform(.510, .518)
    x0, y0 = .171, .038

    def mount(x, y, z):
        return x0+x, y0+y*cos(angle)-z*sin(angle), z0+y*sin(angle)+z*cos(angle)

    # Trace the moulding from the foot around the rolled lip, then down
    # the slightly tapered inner wall and into the fillet at the bottom.
    profile = ((.032, -.037), (.034, -.0368), (.0357, -.036), (.0368, -.0345),
               (.0373, -.032), (.0406, .030), (.041, .032), (.042, .0335),
               (.0424, .035), (.042, .0362), (.0413, .0368), (.0403, .037),
               (.0393, .0368), (.0385, .036), (.038, .0345), (.0345, -.028),
               (.034, -.030), (.0328, -.0315), (.031, -.0325), (.029, -.033))
    _loft(b, [[mount(r*cos(j*tau/36), r*sin(j*tau/36), z) for j in range(36)]
              for r, z in profile], BLACK)

    # The connection is obscured. Fit a short flared support between the
    # cup and the veneer, clear of the net and the inside of the cup.
    rings = []
    for radius in (.0377, .044):
        rings.append([mount(x+.008, sqrt((radius-.054*z)**2-(x+.008)**2), -z)
                      for x, z in _round(.023, .024, .004)])
    for gap, w, h in ((.023, .023, .024), (.012, .025, .027),
                      (.008, .032, .042), (.006, .034, .044), (-.004, .034, .044)):
        ring = []
        for u, v in _round(w, h, .005):
            x, z = x0+.008+u, z0+.010-v
            ring.append((x, _back(x, z)-gap, z))
        rings.append(ring)
    _loft(b, rings, BLACK)


def _numbers(material):
    """Pack a small generated stencil. No event artwork or font dependency."""
    import numpy as np
    p = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    # Paths on a 6 x 8 unit grid, origin at upper left. The round aisle
    # plaques add 排 to the row index. Seat plaques carry a numeral only.
    paths = (
        '20405162665748281706021120',
        '123038 1858',
        '021120405162635425061868',
        '01104051625324 244355666757481807',
        '58500565',
        '600004134354656657481807',
        '501002061728485766655443231406',
        '00604228',
        '2040516263542413021120 245465665748281706051424',
        '185766625140201102031424445366',
        '101807 0222 0524 3038 5058 2333 2535 2737 5262 5464 5666',
    )
    # Slender outlines would disappear across the room. Sample a broad
    # stroke at the size of a single tile and reuse it for every instance.
    size = 128
    v, u = np.mgrid[:size, :size]
    atlas = np.zeros((size*8, size*8, 4), dtype=np.float32)
    atlas[:, :, 3] = 1
    for number in range(1, 64):
        is_row = number > 48
        digits = [int(c) for c in str(number-48 if is_row else number)]
        if is_row:
            digits.append(10)
        scale = .097 if not is_row else .050
        if len(digits) > 2:
            scale *= .71
        x = ((u+.5)/size-.5)/scale*(1. if is_row else (2.35 if len(digits) == 2 else 1.65))
        y = (.5-(v+.5)/size)/scale+4.
        mask = np.zeros_like(x)
        for i, digit in enumerate(digits):
            px = x+3.+(len(digits)-1-2*i)*4.6
            for path in paths[digit].split():
                pairs = [(int(a), int(c)) for a, c in zip(path[::2], path[1::2])]
                for (a, c), (d, e) in zip(pairs, pairs[1:]):
                    dx, dy = d-a, e-c
                    t = np.clip(((px-a)*dx+(y-c)*dy)/max(1, dx*dx+dy*dy), 0., 1.)
                    r = np.sqrt((px-a-t*dx)**2+(y-c-t*dy)**2)
                    mask = np.maximum(mask, np.clip(((.42 if digit == 10 else .82)-r)*6+.5, 0., 1.))
        row, col = divmod(number, 8)
        atlas[row*size:(row+1)*size, col*size:(col+1)*size, :3] = mask[:, :, None]
    img = bpy.data.images.new('Y64 · 自绘排位字模', size*8, size*8, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(atlas.ravel())
    img.pack()
    g = Graph(material.node_tree)
    index = g.node('Attribute', -1660, 87, '模型座位索引')
    index.attribute_type = 'OBJECT'
    index.attribute_name = INDEX
    n = index.outputs['Fac']
    cell = g.node('CombineXYZ', -1100, 87)
    g.set(cell.inputs['X'], g.op('MODULO', n, 8., -1360, 264))
    g.set(cell.inputs['Y'], g.op('FLOOR', g.op('DIVIDE', n, 8., -1570, -48), 0., -1360, -48))
    uv = g.node('TexCoord', -1080, -225).outputs['UV']
    coords = g.vec('ADD', cell.outputs[0], uv, -864, 63)
    tex = g.node('TexImage', -474, 67, '座号示意')
    tex.image = img
    g.set(tex.inputs['Vector'], g.vec('SCALE', coords, .125, -653, 63))
    ink = tex.outputs['Color']
    g.set(p.inputs['Base Color'], g.mix(material.diffuse_color, (.94, .83, .54, 1.), ink, -162, 255))
    g.set(p.inputs['Metallic'], g.remap(ink, .0, 1., .74, .04, -163, -76))
    g.set(p.inputs['Roughness'], g.remap(ink, 0., 1., .32, .53, -164, -286))


def _tag(b, rng):
    dx, dz = rng.uniform(-.003, .003), rng.uniform(-.002, .002)
    tilt = rng.uniform(-.037, .037)

    def place(u, h, depth):
        x = dx+u*cos(tilt)-h*sin(tilt)
        z = PLATE_Z+dz+u*sin(tilt)+h*cos(tilt)
        return x, _back(x, z)-depth, z

    face = len(b.f)+1
    _loft(b, [[place(x, z, d) for x, z in _round(w, h, .002)]
              for d, w, h in ((-.001, .048, .023), (.0014, .048, .023),
                              (.0022, .046, .021))], RAIL)
    b.indices[face] = b.slots.setdefault(TAG, len(b.slots))
    b.print_uv[face] = [(.5+x/.046, .5+z/.021) for x, z in _round(.046, .021, .002)]
    for x in (-.020, .020):
        b.rod(place(x, 0., .002), place(x, 0., .004), .0023, RAIL, 12, .0018)
        a = rng.uniform(-pi, pi)
        u, v = .00145*cos(a), .00145*sin(a)
        b.rod(place(x-u, -v, .004), place(x+u, v, .004), .00028, BLACK, 5)


def _seat(b, variant):
    rng = Random(64000+variant)
    _shell(b)
    _bolster(b, rng)
    _pocket(b, rng)
    _cup(b, rng)
    _tag(b, rng)
    # The empty pan pivots up. The two bearings tie into the shared
    # arm pedestals and a low brace supports the upholstered back.
    b.rod((-.24, .391, .355), (.24, .391, .355), .022, BLACK, 16)
    for x in (-.17, .17):
        _loft(b, [[(u, _back(u, .334)+.008, .334), (u, .395, .334),
                   (u, .395, .368), (u, _back(u, .368)+.008, .368)]
                  for u in (x-.016, x+.016)], BLACK)

    def folded(x, t, h):
        return x, .416+.33*t-.944*h, .45+.944*t+.33*h

    # Rounded plywood edge. The pad sits on its inner face at h = -35 mm.
    # The reverse view shows a regular field of holes, but not their
    # depth. Stop the bores within the plywood, leaving the pad intact.
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    points, faces = [], []
    flat, ids, paths = [], [], []

    def ply_layer(outline, height, previous=None, cut=False):
        indices = tuple(range(len(points), len(points)+len(outline)))
        points.extend(folded(x, .015+t, height) for x, t in outline)
        if previous:
            for i in range(len(indices)):
                faces.append((previous[i-1], previous[i], indices[i], indices[i-1]))
        if cut:
            paths.append(tuple(range(len(flat), len(flat)+len(outline))))
            flat.extend(Vector(p) for p in outline)
            ids.extend(indices)
        return indices

    lip = ((-.053, .005), (-.0526, .0031), (-.0515, .0015), (-.050, .0004),
           (-.048, 0.), (-.039, 0.), (-.037, .0005), (-.0355, .002), (-.035, .004))
    rim = None
    for height, k in lip:
        outline = list(_round(.405-2*k, .350-2*k, .049-k))
        rim = ply_layer(outline, height, rim, cut=rim is None)
    faces.append(rim)
    for i in range(12):
        for j in range(11):
            x, t = (i-5.5)*.026, (j-5)*.026
            bore = [(x+.004*cos(k*tau/8), t+.004*sin(k*tau/8)) for k in range(8)]
            bottom = ply_layer(bore, -.044)
            faces.append(bottom[::-1])
            ply_layer(bore, lip[0][0], bottom, cut=True)
    # Keep the triangles inside the outer rim and outside all the bores.
    _, _, triangles, source, _, regions = delaunay_2d_cdt(flat, [], paths, 1, 1.e-7)
    for tri, region in zip(triangles, regions):
        if region == [0]:
            faces.append(tuple(ids[source[j][0]] for j in reversed(tri)))
    b.mesh(points, faces, WOOD)

    # Give the foam a fuller front roll and let it draw in at the corners.
    # Y64 shows the overall shape at the far wall, not the cut of the cloth.
    profile = ((-.132, -.036), (.132, -.036), (.157, -.034), (.170, -.030),
               (.177, -.020), (.180, -.006), (.180, .011), (.177, .025),
               (.172, .036), (.160, .044), (.143, .048), (.106, .048),
               (.026, .044), (-.061, .043), (-.127, .043), (-.150, .038),
               (-.162, .028), (-.168, .014), (-.170, -.002), (-.166, -.017),
               (-.155, -.029), (-.145, -.034))
    crown, bias = rng.uniform(.002, .006), rng.uniform(-.002, .002)
    rings = []
    for x, edge in _shoulders(.205, .044, 8, 12):
        u = x/.205
        lift = crown*(1.-u*u)+bias*u
        ring = []
        for t, h in profile:
            length = t+max(t, 0.)*lift/.18-t*edge/.18
            depth = (h+.006)*(1.-.64*u**18)-.006
            ring.append(folded(x, length, depth))
        rings.append(ring)
    _loft(b, rings, RED)


def _arm(b, side):
    _pad(b, 0., .30, .011, .057, .385, .022, .018, RAIL)
    for y in (.136, .464):
        _pad(b, 0., y, .023, .038, .040, .008, .014, BLACK)
    # The front row in the reverse view shows a short flared casting,
    # with dark covers only at the ends of the foot.
    post = ((.019, .053, .152), (.024, .052, .135), (.028, .050, .118),
            (.035, .048, .106), (.046, .046, .101), (.167, .042, .080),
            (.180, .043, .082), (.187, .045, .088), (.196, .049, .106))
    _loft(b, [[(x, .30+y, z) for x, y in _round(w, d, .008)]
              for z, w, d in post], RAIL)

    # One folded writing tablet at the right of each seat. The left end
    # of the bank has a plain metal nose and a full-width side panel.
    tablet = side != -1

    def panel(sign):
        # The curved front rail tapers into the pedestal. The red insert
        # extends farther forward on the aisle face than beside the pan.
        offset, half, margin = (.026*sign, .003, .007) if sign else (0., .025, 0.)
        rings = []
        for x, k in _shoulders(half, .002, 3, 1):
            outline = _shoulders(.211, .022, 5, 10, margin+k)
            ring = []
            for h, edge in outline:
                t = .5-h/.422
                front = (.461 if tablet else .510)-.068*t*t
                if sign and sign != side:
                    front = min(front, .429)
                ring.append((offset+x, front-edge, .402+h))
            for h, edge in reversed(outline):
                t = .5-h/.422
                ring.append((offset+x, .144+.055*t+edge, .402+h))
            rings.append(ring)
        _loft(b, rings, RED if sign else RAIL)

    panel(0)
    if tablet:
        _pad(b, .008, .471, .41, .028, .111, .382, .009, BLACK)
    for sign in (-1, 1):
        panel(sign)
        if tablet and sign == -1:
            # Dark reveal below the rail beside the folded seat.
            _loft(b, [[(sign*.025+u, .425+d/2+v, z)
                       for u, v in _round(.003, d, .001)]
                      for z, d in ((.46, .004), (.486, .014), (.538, .026),
                                   (.573, .030), (.60, .031))], BLACK)

    # A wood strip sits on a continuous metal rail. The joint behind the
    # curved nose and the pale hexagonal boss are visible at lower right.
    _pad(b, 0., .305, .616, .056, .308, .038, .007, RAIL)
    wood = ((.633, .002), (.635, .0005), (.637, 0.), (.646, 0.),
            (.649, .0007), (.651, .0025), (.652, .005), (.653, .011))
    _loft(b, [[(x, .307+y, z) for x, y in _round(.058-2*k, .295-2*k, .014-k)]
              for z, k in wood], ARM)

    # Sweep a half-round end into straight flanks with a small edge radius.
    rings = []
    for x, k in _shoulders(.029, .003, 4, 1):
        r = .027-k
        ring = [(x, .457+k, .625-r)]
        for i in range(17):
            a = pi*(i/16-.5)
            ring.append((x, .523+r*cos(a), .625+r*sin(a)))
        ring.append((x, .457+k, .625+r))
        rings.append(ring)
    _loft(b, rings, RAIL)
    if tablet:
        def cap(d, r, n):
            return [(d, .523+r*cos(i*tau/n), .625+r*sin(i*tau/n))
                    for i in range(n)]

        _loft(b, [cap(-.031, .0148, 6), cap(-.030, .016, 6), cap(-.028, .016, 6)], RAIL)
        _loft(b, [cap(d, r, 24) for d, r in ((-.0314, .0094), (-.032, .010),
                                              (-.032, .0108), (-.0315, .0115),
                                              (-.0305, .0115))], RAIL)
        # The opposite cheek has a smaller metal pin in a dark surround.
        _loft(b, [cap(.028, .010, 20), cap(.0295, .010, 20), cap(.030, .009, 20)], BLACK)
        _loft(b, [cap(.029, .005, 12), cap(.0306, .005, 12), cap(.031, .004, 12)], RAIL)
    if side:
        # Red aisle closure with a polished metal return and a round plaque.
        # Y64 shows 7排 near (3752, 2149), separate from the seat numbers.
        y0, z0, radius = .29, .50, .025
        face = len(b.f)+1
        ring = [(side*radius*cos(i*tau/32), radius*sin(i*tau/32)) for i in range(32)]
        _loft(b, [[(side*d, y0+y, z0+z) for y, z in ring] for d in (.028, .032)], RAIL)
        b.indices[face] = b.slots.setdefault(TAG, len(b.slots))
        b.print_uv[face] = [(.5+side*y/(2*radius), .5+z/(2*radius)) for y, z in ring]
        for y in (y0-.021, y0+.021):
            b.rod((side*.031, y, z0), (side*.033, y, z0), .0018, RAIL, 10, .0015)


def build_rows(room):
    """Add closed tiers, linked seat prototypes and shared arms to a collection."""
    b = Kit('Y64 · 弧形阶梯', room)
    _finishes(b)
    _numbers(b.mat(TAG))
    _tiers(b)
    b.flush()
    cache = {}
    counts = {'seats': 0, 'arms': 0}
    rng = Random(640)
    for row in range(len(ROWS)):
        group = bpy.data.collections.new(f'Y64 · 第 {row+1:02d} 排')
        room.children.link(group)
        start = 0
        for bank, count, origin in banks(row):
            variants = rng.sample(range(VARIANTS), count)
            for j in range(2*count+1):
                chair = j % 2
                kind = '座椅' if chair else '扶手'
                side = -1 if j == 0 else 1 if j == 2*count else 0
                variant = variants[j//2] if chair else side
                key = (kind, variant)
                if key not in cache:
                    b = Kit(f'Y64 · {kind} {variant:02d}', group)
                    (_seat if chair else _arm)(b, variant)
                    obj = b.flush()
                    mesh = cache[key] = obj.data
                    mesh['part'] = kind
                    mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
                    mesh.set_sharp_from_angle(angle=.78)
                else:
                    obj = bpy.data.objects.new(kind, cache[key])
                    group.objects.link(obj)
                obj.name = f'Y64 · {row+1:02d} · {bank} · {kind} {j//2+1:02d}'
                obj.location, obj.rotation_euler.z = point(row, origin+j*WIDTH/2)
                if chair or side:
                    obj[INDEX] = start+j//2+1 if chair else row+49
                counts['seats' if chair else 'arms'] += 1
            start += count
    return dict(rows=len(ROWS), variants=VARIANTS, **counts)
