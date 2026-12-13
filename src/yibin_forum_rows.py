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
    # shared by each nosing and its riser. The shell supplies row 1.
    sections = []
    for j in range(-96, 97):
        x = HALF*j/96

        def y(rad):
            return RADIUS-FIRST-sqrt(rad*rad-x*x)

        profile = [(-DEPTH, FLOOR_Z)]
        trim = []
        for i in range(1, len(ROWS)):
            r, z = RADIUS+PITCH*(i-1)+.082, level(i)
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
        (RED, '#bb102f', .8, 0), (WOOD, '#dc9658', .39, 0),
        (PLY, '#edc889', .38, 0), (ARM, '#c27231', .34, 0),
        (RAIL, '#bfc2c2', .3, .63), (BLACK, '#191619', .34, 0),
        (NET, '#242025', .77, 0), (TAG, '#6e573e', .20, .94),
    ):
        m = b.define(name, tint, rough, metal)
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if name not in (RED, WOOD, ARM) or p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        pos = g.node('TexCoord', -2060, 40).outputs['Object']
        seed = g.node('ObjectInfo', -2060, 428).outputs['Random']
        offset = g.vec('SCALE', (3.85, 2.71, 8.3), seed, -1830, 340)
        coord = g.vec('ADD', offset, pos, -1630, 32)
        cloud = g.noise(coord, 4.3, 2.5, -1400, 301)
        if name == RED:
            pile = g.noise(coord, 533., 2., -860, -321, '绒毛')
            p.inputs['Sheen Tint'].default_value = (.65, .21, .15, 1.)
            p.inputs['Specular IOR Level'].default_value = .14
            g.set(p.inputs['Sheen Weight'], g.remap(cloud, .2, .75, .09, .26, -634, 65))
            g.set(p.inputs['Normal'], g.bump(pile, .29, .00053, -369, -144))
            value = g.remap(cloud, .16, .77, .7, 1.1, -915, 345)
        else:
            warp = g.vec('SCALE', (.039, 0., .027), cloud, -1150, 110)
            wood = g.vec('ADD', coord, warp, -954, 61)
            vec = g.vec('MULTIPLY', wood, (16., 1.5, .67), -760, 34)
            grain = g.noise(vec, 5., 3., -575, -94, '纵切木皮')
            value = g.remap(grain, .17, .79, .76, 1.18, -345, 321)
            g.set(p.inputs['Normal'], g.bump(grain, .14, .00033, -328, -210))
            p.inputs['Coat Weight'].default_value = .28
            g.set(p.inputs['Coat Roughness'], g.remap(cloud, .2, .77, .2, .38, -333, 89))
        shade = g.remap(seed, 0., 1., .87, 1.12, -733, 670)
        tint = g.op('MULTIPLY', value, shade, -114, 478)
        g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, tint, 1., 72, 370, 'MULTIPLY'))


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
    # The rear of the foam follows the two pitches of the veneer. The
    # horizontal seam visible in the distant wing is rolled into the front.
    profile = ((.017, .31), (.042, .304), (.076, .314), (.091, .353),
               (.103, .508), (.103, .65), (.092, .733), (.081, .768),
               (.066, .779), (.08, .783), (.093, .795), (.094, .856),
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
        ring = []
        for d, z in profile:
            h = z + max(0., (z-.89)/.116)*(lift-edge)
            h += max(0., (.42-z)/.116)*edge
            h += .002*sin(4.*t+phase)*exp(-((z-.78)/.05)**2)
            u = x*(1.-.099*min(1., max(0., (.785-z)/.10)))
            depth = .051+(d-.051)*(1.-.68*abs(t)**20)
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
    angle = rng.uniform(-.045, .045)
    z0 = rng.uniform(.399, .407)
    x0 = .151

    def mount(x, y, z):
        return x0+x*cos(angle)-y*sin(angle), .102+y*cos(angle)+x*sin(angle), z0+z

    # Closed section from outside the bottom, around the lip and down
    # the inside wall to the base. Black open cups sit to the right of the net.
    _loft(b, [[mount(r*cos(j*tau/24), r*sin(j*tau/24), z) for j in range(24)]
              for r, z in ((.038, -.042), (.041, -.04), (.048, .038), (.049, .041),
                           (.048, .043), (.046, .044), (.044, .042), (.037, -.035),
                           (.035, -.037))], BLACK)
    # Seat the bracket a few millimetres inside each of the two shells.
    _loft(b, [[(x, .145, z0-.012), (x, _back(x, z0-.012)+.006, z0-.012),
               (x, _back(x, z0+.012)+.006, z0+.012), (x, .147, z0+.012)]
              for x in (x0-.012, x0+.012)], BLACK)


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
    g.set(p.inputs['Metallic'], g.remap(ink, .0, 1., .94, .04, -163, -76))
    g.set(p.inputs['Roughness'], g.remap(ink, 0., 1., .19, .53, -164, -286))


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
    for w, z, thickness, d, mat in ((.409, .45, .079, .416, RED),
                                    (.405, .45, .018, .463, WOOD)):
        first = len(b.v)
        _pad(b, 0., 0., 0., w, .35, thickness, .049, mat)
        for k in range(first, len(b.v)):
            x, y, h = b.v[k]
            b.v[k] = (x, d+.33*y-.944*h, z+.944*y+.33*h)


def _arm(b, side):
    _pad(b, 0., .30, .011, .057, .385, .022, .018, RAIL)
    for y in (.155, .444):
        b.cylinder((0., y, .024), .012, .007, BLACK, 12)
        b.cylinder((0., y, .029), .008, .005, RAIL, 6)
    b.box((0., .30, .174), (.043, .21, .309), RAIL)
    b.box((0., .30, .17), (.044, .166, .267), BLACK)
    def panel(x, width, depth, height, radius, finish):
        first = len(b.v)
        _pad(b, x, .338, .45, width, depth, height, radius, finish)
        for j in range(first, len(b.v)):
            u, v, z = b.v[j]
            b.v[j] = u, v+(.61-z)*(.34-v)*.81, z

    panel(0., .052, .367, .32, .019, RAIL)
    _pad(b, 0., .335, .63, .057, .369, .044, .022, ARM)
    b.rod((-.03, .523, .624), (.03, .523, .624), .031, RAIL, 24)
    b.rod((-.031, .523, .624), (.031, .523, .624), .01, BLACK, 16)
    if side:
        # Red aisle closure with a polished metal return and a round plaque.
        panel(.026*side, .006, .343, .289, .002, RED)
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
