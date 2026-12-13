"""Tip-up seats in the Yibin student centre, facing local +X.

One support between neighbouring seats, plus one at each aisle end. Shapes,
upholstery, spring covers and fittings are estimates from the auditorium photo.
The caller places linked copies of the seat variants and arm at the row pitch.
"""
from math import atan2, cos, exp, hypot, sin, tau

BEECH = 'yb_seat_beech'
DRILLED = 'yb_seat_perforated'
RIM = 'yb_seat_ply'
METAL = 'yb_seat_casting'
CAP = 'yb_seat_cast_cap'
SOCKET = 'yb_seat_socket'
COVER = 'yb_seat_ebony'
MOULDING = 'yb_seat_moulding'
WIRE = 'yb_seat_wire'
FELT = 'yb_seat_felt'
SEAM = 'yb_seat_seam'
VELOUR = ('#a73844', '#ac3b45', '#a33540')
# The neck roll follows the same transverse curve as its plywood backing.
BACK_BOW = .032
LOWER_BACK = ((.278, -.134), (.429, -.151))


def _cut(g, xyz, x, y):
    """A different cut from the same bolt or veneer sheet on each instance."""
    seed = g.node('ObjectInfo', x, y, '每件的裁切起点').outputs['Random']
    offset = g.vec('SCALE', (.79, 1.46, .53), seed, x+211, y)
    return g.vec('ADD', xyz, offset, x+428, y)


def _velour(b, variant):
    name = f'yb_seat_velour_{variant}'
    mat = b.define(name, VELOUR[variant], .81)
    if b.lod >= 2 or not getattr(mat, 'node_tree', None) or mat.get('soft_fabric'):
        return name
    from lookdev import Graph
    mat['soft_fabric'] = True
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coords = g.node('TexCoord', -2360, 445).outputs['Object']
    cloth = _cut(g, coords, -2360, 100)
    pile = g.vec('MULTIPLY', cloth, (1., 1.3, .67), -1690, 510)
    nap = g.noise(pile, 19., 3., -1440, 585, '绒面倒顺毛')
    shade = g.remap(nap, .26, .75, .78, 1.18, -1130, 636)
    g.set(p.inputs['Sheen Weight'], g.remap(nap, .28, .71, .35, .16, -790, 806))
    dye = g.mix(mat.diffuse_color, shade, 1., -818, 546, 'MULTIPLY')
    # Close up, the pile breaks up the regular diagonal ribs of the ground
    # fabric. Both contribute to the surface normal.
    thread = g.vec('DOT_PRODUCT', cloth, (2730., 3910., 2220.), -1690, -100)
    rib = g.op('SINE', thread, 0., -1440, -235)
    fibre = g.noise(cloth, 615., 1.7, -1440, 114, '短绒纤维')
    relief = g.op('ADD', fibre, g.op('MULTIPLY', rib, .095, -1180, -225), -913, 67)
    lint = g.remap(relief, .20, .80, .65, 1.35, -665, 143)
    # The woven rib alone averages out at three metres. Model broader
    # pressure marks where the pile has been brushed in another direction.
    pressure = g.vec('MULTIPLY', cloth, (18., 12., 48.), -1675, -676)
    brushed = g.noise(pressure, 1.45, 3.6, -1390, -628, '压绒')
    nap_colour = g.remap(brushed, .28, .69, .87, 1.125, -1150, -582)
    g.set(p.inputs['Roughness'], g.remap(brushed, .28, .69, .86, .60, -820, -573))
    dye = g.mix(dye, nap_colour, .82, -628, 642, 'MULTIPLY')
    g.set(p.inputs['Base Color'], g.mix(dye, lint, .86, -403, 435, 'MULTIPLY'))
    g.set(p.inputs['Normal'], g.bump(relief, .38, .00065, -472, -86))
    g.set(p.inputs['Sheen Roughness'], .72)
    g.set(p.inputs['Sheen Tint'], tuple(c**.48 for c in mat.diffuse_color))
    g.set(p.inputs['Specular IOR Level'], .17)
    return name


def _beech(b, name):
    mat = b.define(name, '#c48f5d', .39)
    if b.lod >= 2 or not getattr(mat, 'node_tree', None):
        return
    from lookdev import Graph
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    xyz = g.node('TexCoord', -2600, 130).outputs['Object']
    cut = _cut(g, xyz, -2600, 620)
    grain = g.vec('MULTIPLY', cut, (.56, 3.7, .29), -1770, 500)
    streak = g.noise(grain, 38., 3.5, -1460, 520, '榉木纹理')
    brightness = g.remap(streak, .24, .79, .79, 1.16, -1180, 530)
    tone = g.mix(mat.diffuse_color, brightness, 1., -937, 556, 'MULTIPLY')
    g.set(p.inputs['Coat Weight'], .22)
    g.set(p.inputs['Coat Roughness'], .27)
    if name == DRILLED:
        # A tapered dark bore with a bright lip on the outer face. Index in
        # object metres, compensating for the slope of the folded seat.
        across = g.vec('DOT_PRODUCT', xyz, (0., tau/.024, 0.), -1770, 155)
        along = g.vec('DOT_PRODUCT', xyz, (0., 0., tau/.0225), -1770, -98)
        a = g.op('COSINE', across, 0., -1480, 155)
        c = g.op('COSINE', along, 0., -1480, -98)
        phase = g.op('ADD', a, c, -1180, 68)
        height = g.remap(phase, 1.54, 1.84, 1., 0., -937, 126, '吸声孔口')
        tone = g.mix((.035, .013, .008, 1.), tone, height, -506, 544)
        g.set(p.inputs['Normal'], g.bump(height, .67, .003, -467, 12))
    else:
        g.set(p.inputs['Normal'], g.bump(streak, .15, .00033, -467, 12))
    g.set(p.inputs['Base Color'], tone)


def _loft(b, rings, mat):
    """Successive CCW sections, including a cap at each end."""
    n = len(rings[0])
    top = (len(rings)-1)*n
    faces = [tuple(reversed(range(n))), tuple(range(top, top+n))]
    for i in range(0, top, n):
        for j in range(n):
            k = (j+1) % n
            faces.append((i+j, i+k, i+k+n, i+j+n))
    b.mesh([v for ring in rings for v in ring], faces, mat)


def _back(b, mat, variant):
    """Wrap three stitched panels over the lumbar support and into the neck."""
    # Z, rear X, front X and half width, in metres.
    profile = (
        (.249, -.104, -.081, .171), (.261, -.122, -.056, .2),
        (.283, -.128, -.043, .216), (.322, -.134, -.037, .221),
        (.428, -.144, -.040, .223), (.522, -.159, -.048, .223),
        (.624, -.183, -.075, .223), (.711, -.206, -.110, .222),
        (.795, -.230, -.148, .222), (.862, -.248, -.170, .222),
        (.878, -.253, -.177, .219), (.89, -.249, -.197, .207))
    # Each channel bottoms out in a narrow welt. Above the waist the foam
    # rebounds to either side of the stitching, then tucks under the pillow.
    half = ((0., 1.), (.205, .995), (.289, .981), (.322, .963),
            (.327, .944), (.337, .944), (.344, .965), (.368, .981),
            (.458, 1.), (.655, 1.014), (.839, .995), (.93, .947),
            (.98, .84), (1., .645), (1., .265), (.985, .13),
            (.938, .044), (.846, .0), (.54, .0))
    outline = half + ((0., 0.),) + tuple((-s, t) for s, t in reversed(half[1:]))
    rings = []
    # Vary lumbar thickness, lateral offset of the stitching and take-up.
    swell, shift, tension = ((0., 0., .0015), (-.0022, -.00154, -.0008),
                             (.0034, .00238, .0021))[variant]
    for z, rear, front, w in profile:
        height = (z-.60)/.22
        ring = []
        for s, t in outline:
            seam = exp(-((abs(s)-.332)/.077)**2)
            pull = tension*cos(6.*height+5.*s)
            # Side bolsters and back shell keep their common hard points.
            x = rear + t*(front-rear) + .029*(s*w/.223)**2
            x += t*(seam*pull + swell*(1.-s*s)*exp(-height**2))
            y = w*s + t*seam*(shift + .0012*sin(4.*height+6.*s))
            ring.append((x, y, z))
        rings.append(ring)
    _loft(b, rings, mat)
    slot = b.slots.setdefault(SEAM, len(b.slots))
    n = len(outline)
    for i in range(1, len(rings)):
        b.indices[-i*n+4] = b.indices[-i*n+n-5] = slot


def _cushion(b, mat, variant, folded=False):
    """Loft across the seat, keeping the sewn end panel continuous round the roll."""
    # CCW XZ profiles seen from -Y. The plywood side stays fixed as the
    # foam settles. Measure depth from the sloping midline of each pad.
    if folded:
        profile = ((.023, .244), (.058, .244), (.076, .251), (.088, .27),
                   (.098, .299), (.132, .403), (.184, .55), (.209, .624),
                   (.212, .648), (.206, .666), (.193, .678), (.175, .683),
                   (.155, .682), (.135, .676), (.118, .659), (.102, .625),
                   (.071, .55), (.023, .403), (-.007, .299), (-.007, .27),
                   (.004, .251))
        cx, cz, rake, bow, half_height = .095, .464, .33, -.012, .219
    else:
        profile = ((-.231, .874), (-.191, .874), (-.171, .877), (-.156, .886),
                   (-.147, .902), (-.146, .927), (-.153, .964), (-.164, .998),
                   (-.175, 1.019), (-.189, 1.031), (-.209, 1.038), (-.236, 1.04),
                   (-.259, 1.036), (-.275, 1.026), (-.281, 1.007),
                   (-.277, .979), (-.262, .93), (-.256, .906), (-.25, .887))
        cx, cz, rake, bow, half_height = -.214, .957, -.27, BACK_BOW, .083
        # Quadratic B-spline through the foam section. Sample the exposed
        # edge of the pillow more tightly than the part tucked behind the
        # plywood. This also rounds both end panels and the inset welt.
        rounded = []
        for i, (x, z) in enumerate(profile):
            x0, z0 = profile[i-1]
            x1, z1 = profile[(i+1) % len(profile)]
            steps = 1
            if not b.lod and 2 <= i <= 14:
                steps = 3 if 8 <= i <= 12 else 2
            for j in range(steps):
                u = j/steps
                a, c = .5*(1.-u)**2, .5*u*u
                rounded.append((x+a*(x0-x)+c*(x1-x), z+a*(z0-z)+c*(z1-z)))
        profile = rounded
    # First value is half span, second is the roll-off at that section.
    # The 1.2 mm undercut gathers the cover just before the sewn side panel.
    shoulder = ((.203, .004), (.213, .009))
    if not folded and not b.lod:
        shoulder = ((.196, .0026), (.203, .004), (.209, .0063), (.213, .009), (.216, .012))
    half = ((0., 0.), (.058, 0.), (.107, 0.), (.153, .0004), (.185, .0015),
            *shoulder, (.218, .015), (.219, .017), (.2178, .018), (.2196, .0194),
            (.222, .027), (.223, .038))
    rings = []
    pressure = (.0026, .0065, .0048)[variant]
    bias = (.12, -.22, .31)[variant]
    for y, rim in tuple(reversed(half)) + tuple((-y, r) for y, r in half[1:]):
        s = y/.223
        settle = pressure*exp(-((s-bias)/.42)**2)
        # Small differences in the take-up at the two sewn ends survive
        # even when the folded pads all rest at the same stop.
        gather = bias*.009*sin(13.*s+variant)*s*s
        # Variation in the cover tension changes the radius at each end.
        inset = rim*(1.+bias*s*.38)
        ring = []
        for x, z in profile:
            dz = z-cz
            depth = x-cx-rake*dz
            h = dz/half_height
            rise = dz-inset*h - settle*.54*max(0., h)**2
            exposed = max(0., (-1 if folded else 1)*depth/.06)
            sag = exposed*(settle*(1.-h*h)+gather)
            face = depth*(1.-inset/.06) + (sag if folded else -sag)
            ring.append((cx+rake*rise + face+bow*s*s, y, cz+rise))
        rings.append(ring)
    _loft(b, rings, mat)


def _ply(b):
    """Exposed glued plies run parallel to the curved veneer."""
    mat = b.define(RIM, '#dfb77e', .44)
    if not b.uv or not getattr(mat, 'node_tree', None) or mat.get('soft_fabric'):
        return
    from lookdev import Graph
    mat['soft_fabric'] = True
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = g.node('TexCoord', -1500, 60).outputs['UV']
    across = g.vec('DOT_PRODUCT', uv, (0., 3.*tau, 0.), -1280, 110)
    ply = g.op('COSINE', across, 0., -1010, 110)
    glue = g.remap(ply, -.98, -.37, .59, 1., -748, 138, '胶合板层纹')
    g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, glue, 1., -477, 136, 'MULTIPLY'))
    g.set(p.inputs['Coat Weight'], .21)


def _shell(b, rows, bow, folded=False):
    """Bent veneer with rounded corners and a rolled 1.2 mm lip."""
    direction = 1 if folded else -1
    width, radius, depth = .208, .023, .011
    steps, center = (5, 8) if folded or b.lod else (8, 12)
    # The last straight section is tangent to each quadrant. Carry these
    # sections to both faces and to the smaller radius on each bevel.
    def surface(inset, offset):
        r = radius-inset
        middle = width-radius
        arc = [(middle+r*sin(j*tau/(4*steps)), radius-r*cos(j*tau/(4*steps)))
               for j in range(steps+1)]
        span = [(-y, h) for y, h in reversed(arc)]
        span.extend((middle*(2*j/center-1.), inset) for j in range(1, center))
        span.extend(arc)
        verts = []
        for i, (z, x) in enumerate(rows):
            for y, h in span:
                dz = h if i == 0 else -h if i == len(rows)-1 else 0.
                verts.append((x + bow*(y/.223)**2 + direction*(.31*dz-offset), y, z+dz))
        return verts

    bevel = .0012
    verts = surface(bevel, 0.)
    count, n = len(verts), 2*steps+center+1
    verts.extend((x-depth*direction, y, z) for x, y, z in verts[:count])
    finishes = {BEECH: [], DRILLED: [], RIM: []}
    for i in range(len(rows)-1):
        for j in range(n-1):
            k = i*n+j
            face = (k, k+1, k+n+1, k+n)
            if not folded:
                face = face[::-1]
            holes = folded and steps <= j < steps+center and 0 < i < len(rows)-2
            finishes[DRILLED if holes else BEECH].append(face)
            finishes[BEECH].append(tuple(v+count for v in face[::-1]))
    edge = (list(range(n)) + list(range(2*n-1, count, n)) +
            list(range(count-2, count-n-1, -1)) + list(range(count-2*n, 0, -n)))
    prev, v0 = edge, 0.
    start = len(b.f) + len(finishes[BEECH]) + len(finishes[DRILLED])
    for offset in (bevel, depth-bevel, depth):
        if offset < depth:
            plane = surface(0., offset)
            inside = list(range(len(verts), len(verts)+len(edge)))
            verts.extend(plane[v] for v in edge)
        else:
            inside = [v+count for v in edge]
        uv = ((1., v0), (0., v0), (0., offset/depth), (1., offset/depth))
        for i, j in enumerate(prev):
            k = (i+1) % len(edge)
            face = (prev[k], j, inside[i], inside[k])
            if b.uv:
                b.print_uv[start+len(finishes[RIM])] = uv if folded else uv[::-1]
            finishes[RIM].append(face if folded else face[::-1])
        prev, v0 = inside, offset/depth
    # Keep the bent surface watertight across the two veneer finishes.
    faces = [face for group in finishes.values() for face in group]
    b.mesh(verts, faces, BEECH)
    b.indices[-len(faces):] = [b.slots.setdefault(mat, len(b.slots))
                               for mat, group in finishes.items() for _ in group]


def _anchor(y, z):
    """Seat the pocket and cup fittings 5 mm into the 11 mm bent shell."""
    (z0, x0), (z1, x1) = LOWER_BACK
    return (x0+(x1-x0)*(z-z0)/(z1-z0)+BACK_BOW*(y/.223)**2+.005, y, z)


def _wire(b, path, radius, sides):
    """Sweep a bent strand without joints at the diamond crossings."""
    dy = path[-1][1]-path[0][1]
    dz = path[-1][2]-path[0][2]
    scale = radius/hypot(dy, dz)
    section = [(radius*cos(i*tau/sides), dz*scale*sin(i*tau/sides),
                -dy*scale*sin(i*tau/sides)) for i in range(sides)]
    _loft(b, [[(x+u, y+v, z+w) for u, v, w in section] for x, y, z in path], WIRE)


def _rack(b, variant):
    """Wire pocket with a fixed mounting pitch and varying mesh tension."""
    wire = b.define(WIRE, '#343239', .44, .49)
    if getattr(wire, 'node_tree', None):
        wire['soft_fabric'] = True
    bow, sag, bias = ((.004, .002, .0), (.020, .014, -.32), (.011, .008, .41))[variant]

    def point(y, t):
        u, v = y/.112, t/.152
        # The upper rail flexes a little. All strands meet the same rails,
        # with the greatest slack slightly off centre below the opening.
        slack = (1-u*u)*(1+bias*u)*v*(4*(1-v)+.19)
        x = -.188-.025*v-bow*slack+.009*bias*u*v
        return x, y+.010*bias*slack, .279+t-sag*slack

    for side in (-1, 1):
        y = side*.112
        toe, lip = point(y, 0.), point(y, .152)
        b.rod(_anchor(y, .293), toe, .004, WIRE, 5)
        b.rod(toe, lip, .004, WIRE, 5)
        b.rod(lip, _anchor(y, .431), .004, WIRE, 5)
    b.rod(point(-.112, 0.), point(.112, 0.), .0045, WIRE, 6)
    _wire(b, [point(.112*j/3, .152) for j in range(-3, 4)], .0045, 6)
    # Both diagonals pass through common knots every half pitch.
    knots = [.020*k for k in range(1, 8, 2 if b.lod else 1)]
    for side in (-1, 1):
        for j in range(-6, 3):
            y = j*.04
            lo, hi = max(0., -.112-y), min(.152, .112-y)
            steps = [lo, *(t for t in knots if lo < t < hi), hi]
            _wire(b, [point(side*(y+t), t) for t in steps], .00195, 4)


def _cup(b, variant):
    """A tapered cup and bracket on the same slightly pitched mounting."""
    tilt, offset = ((.0, .0), (.034, -.0025), (-.022, .002))[variant]
    def mount(x, y, z):
        return (-.242+x*cos(tilt)+(z-.354)*sin(tilt), .164+y,
                .354+offset+(z-.354)*cos(tilt)-x*sin(tilt))

    bracket = []
    for z in (.333, .375):
        radius = .035+.008*(z-.289)/.108
        a, c = (mount(radius-.0026, y, z) for y in (-.010, .010))
        bracket.append((a, _anchor(.143, a[2]), _anchor(.185, c[2]), c))
    _loft(b, bracket, COVER)
    rings = []
    n = 16 if b.lod else 24
    for z, r in ((.289, .033), (.291, .035), (.394, .043), (.396, .044),
                 (.399, .044), (.401, .042), (.401, .040), (.399, .039),
                 (.297, .031), (.295, .029)):
        rings.append([mount(r*cos(j*tau/n), r*sin(j*tau/n), z) for j in range(n)])
    _loft(b, rings, MOULDING)


def _plate(b, xz, w, mat, trim=None):
    """Extrude a CCW XZ section from -Y to +Y."""
    n = len(xz)
    vertices = [(x, y, z) for y in (-w, w) for x, z in xz]
    faces = [tuple(range(n)), tuple(reversed(range(n, n*2)))]
    for i in range(n):
        j = (i+1) % n
        faces.append((j, i, i+n, j+n))
    b.mesh(vertices, faces, mat)
    if trim:
        for i, finish in trim.items():
            b.indices[i-n] = b.slots.setdefault(finish, len(b.slots))


def _moulding(b):
    mat = b.define(MOULDING, '#27262a', .46)
    if getattr(mat, 'node_tree', None):
        mat['soft_fabric'] = True  # Smooth the rolled rubber edges only.


def _spring_cover(b):
    """A rolled channel over the front of the black spring housing."""
    # In the side elevation a short circular return under the panel meets
    # the long parabolic bow tangentially. The bow is vertical at the cap.
    run, rise = .055, .340
    turn = atan2(rise, 2*run)
    radius = .022/(1-cos(turn))
    x0 = .199-radius*sin(turn)
    corner, span = (4, 8) if b.lod else (7, 15)
    path = [(x0-.011, .257, 0.)]
    for i in range(corner):
        a = turn*i/corner
        path.append((x0+radius*sin(a), .257+radius*(1-cos(a)), a))
    for i in range(span+1):
        u = 1-i/span
        path.append((.254-run*u*u, .619-rise*u, atan2(rise, 2*run*u)))

    # Follow the same normals for the casing, both metal lips and the
    # narrow black insert. Independent offsets in X kinked the lower bend.
    edge = [(x-.010*sin(a), z+.010*cos(a)) for x, z, a in path[1:]]
    _plate(b, ((-.089, .257), (x0-.011, .257), *edge,
               (-.117, .619), (-.128, .36)), .028, COVER)
    half = ((.013, .029), (.0124, .0305), (.011, .031), (.004, .031),
            (.002, .030), (.002, .026), (.0005, .025), (0., .023))
    if b.lod:
        half = (half[0], half[2], *half[3:6], half[-1])
    section = tuple((d, -w) for d, w in half) + tuple(reversed(half))
    rings = [[(x-d*sin(a), y, z+d*cos(a)) for d, y in section] for x, z, a in path]
    start = len(b.f)
    _loft(b, rings, CAP)
    strip = b.slots.setdefault(MOULDING, len(b.slots))
    lip = next(i for i, (d, w) in enumerate(half) if w <= .026)
    for i in range(start+2, len(b.f), len(section)):
        for j in range(lip, len(section)-1-lip):
            b.indices[i+j] = strip


def chair(b, variant=0):
    """Upholstery, back and folded pan of one chair. Leave placement to the caller."""
    variant %= len(VELOUR)
    velvet = _velour(b, variant)
    _beech(b, BEECH)
    if b.lod >= 2:
        _plate(b, ((-.13, .27), (-.039, .27), (-.053, .525), (-.164, .869),
                   (-.147, .909), (-.17, 1.04), (-.288, 1.04), (-.278, .925),
                   (-.156, .479)), .222, velvet, {7: BEECH, 8: BEECH})
        _plate(b, ((-.002, .251), (.091, .251), (.226, .633), (.199, .675),
                   (.143, .675), (.117, .648)), .221, velvet, {1: BEECH})
        return
    _beech(b, DRILLED)
    _ply(b)
    b.define(COVER, '#29262b', .54)
    _moulding(b)
    thread = b.define(SEAM, '#751e2e', .85)
    if getattr(thread, 'node_tree', None):
        thread['soft_fabric'] = True
    _back(b, velvet, variant)
    _cushion(b, velvet, variant)
    _shell(b, (*LOWER_BACK, (.526, -.166), (.659, -.198),
               (.788, -.234), (.889, -.259), (1.009, -.288)), BACK_BOW)
    _cushion(b, velvet, variant, folded=True)
    _shell(b, ((.27, .092), (.302, .104), (.595, .206), (.629, .218)), -.012, True)
    _rack(b, variant)
    _cup(b, variant)


def _rail(b, start, end, bottom, top, radius, mat, width=.037):
    """Rounded arm cap, with a shallow rolled bevel on both long edges."""
    rings = []
    for z, inset in ((bottom, .004), (bottom+.004, 0.), (top-.005, 0.), (top, .005)):
        ring = []
        for j, (x, sy) in enumerate(((end-radius, 1), (start+radius, 1),
                                     (start+radius, -1), (end-radius, -1))):
            for k in range(3):
                angle = (j+k/2)*tau/4
                ring.append((x+(radius-inset)*cos(angle),
                             sy*(width-radius)+(radius-inset)*sin(angle), z))
        rings.append(ring)
    _loft(b, rings, mat)


def _socket(b):
    """Rotate the recessed Allen key impression independently on linked arms."""
    mat = b.define(SOCKET, '#ac9784', .34, .74)
    if not getattr(mat, 'node_tree', None):
        return
    from lookdev import Graph
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    seed = g.node('ObjectInfo', -2540, 182).outputs['Random']
    local = g.node('TexCoord', -2540, 575).outputs['Object']
    turn = g.node('VectorRotate', -2080, 482, '装配角度')
    turn.rotation_type = 'Y_AXIS'
    g.set(turn.inputs['Vector'], local)
    g.set(turn.inputs['Center'], (.234, 0., .64))
    g.set(turn.inputs['Angle'], g.op('MULTIPLY', seed, tau, -2300, 114))
    delta = g.vec('SUBTRACT', turn.outputs[0], (.234, 0., .64), -1870, 482)
    # Largest projection onto the three pairs of opposite flat normals.
    facets = []
    for j in range(3):
        t = tau*j/6
        d = g.vec('DOT_PRODUCT', delta, (cos(t), 0., sin(t)), -1650, 850-290*j)
        facets.append(g.op('ABSOLUTE', d, 0., -1440, 850-290*j))
    d = g.op('MAXIMUM', facets[0], facets[1], -1220, 830)
    d = g.op('MAXIMUM', d, facets[2], -1020, 570)
    height = g.remap(d, .0029, .0043, 0., 1., -775, 553, '内六角')
    patina = g.mix((.355, .196, .096, 1.), (.45, .47, .49, 1.), seed, -915, 920)
    tone = g.mix((.034, .019, .012, 1.), patina, height, -482, 730)
    g.set(p.inputs['Base Color'], tone)
    g.set(p.inputs['Roughness'], g.remap(seed, 0., 1., .39, .22, -639, 152))
    g.set(p.inputs['Normal'], g.bump(height, .94, .0028, -424, -88))


def _alloy(b):
    cap = b.define(CAP, '#bdcad4', .31, .68)
    if getattr(cap, 'node_tree', None):
        cap['soft_fabric'] = True  # Kit.flush smooths this material only.
        p = next(n for n in cap.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if not p.inputs['Roughness'].is_linked:
            from lookdev import Graph
            g = Graph(cap.node_tree)
            local = g.node('TexCoord', -2470, 642).outputs['Object']
            xyz = _cut(g, local, -2420, 72)
            abrasion = g.vec('MULTIPLY', xyz, (1.9, 14., 9.), -1660, 190)
            hairline = g.noise(abrasion, 83., 2., -1210, -250, '拉丝')
            tarnish = g.noise(xyz, 43., 4.6, -1600, 508, '手部接触')
            wear = g.mix(tarnish, hairline, .22, -925, 152)
            # Neighbouring caps have different amounts of hand polishing.
            seed = g.node('ObjectInfo', -1310, -535, '表面抛光').outputs['Random']
            polish = g.remap(seed, 0., 1., -.066, .076, -1020, -535)
            satin = g.remap(wear, .25, .74, .21, .47, -710, 69)
            g.set(p.inputs['Roughness'], g.op('ADD', satin, polish, -372, 85))
            tint = g.remap(tarnish, .24, .75, .78, 1.09, -971, 519)
            g.set(p.inputs['Base Color'], g.mix(cap.diffuse_color, tint, 1., -504, 478, 'MULTIPLY'))
            grain = g.bump(hairline, .17, .000114, -583, -260)
            # Slightly uneven hand-polished areas break up the reflection
            # of the ceiling strip on each otherwise identical casting.
            finish = g.bump(tarnish, .24, .00078, -331, -312)
            g.set(finish.node.inputs['Normal'], grain)
            g.set(p.inputs['Normal'], finish)


def _recess(b, face):
    """Replace one flat top quad with an oval recess and its rolled lip."""
    corners = b.f.pop(face)
    b.indices.pop(face)
    ring = corners
    for rx, ry, z, mat in ((.0116, .0063, .671, CAP), (.0104, .0052, .671, CAP),
                           (.0094, .0042, .670, CAP), (.0094, .0042, .6685, COVER)):
        inner = list(range(len(b.v), len(b.v)+16))
        for i in range(16):
            a = (i+2)*tau/16
            b.v.append((.206+rx*cos(a), ry*sin(a), z))
        # The quad starts at +X,+Y. Each corner spans one quadrant on
        # the first ring. Subsequent rings have matching vertex counts.
        stride = len(inner)//len(ring)
        for i, v in enumerate(ring):
            edge = tuple(inner[j % 16] for j in range((i+1)*stride, i*stride-1, -1))
            b.f.append((v, ring[(i+1) % len(ring)], *edge))
            b.indices.append(b.slots[mat])
        ring = inner
    b.f.append(tuple(ring))
    b.indices.append(b.slots[FELT])


def _end_cap(b):
    """Rolled alloy nose over the wood arm, with a pivot on each cheek."""
    rings = []
    # The upper bearing radius continues down to a short flat underside.
    # Leave flats either side of the bevel for a narrow reflected strip.
    cheek = ((.029, .0), (.034, .0), (.037, .0013), (.0385, .004), (.0385, .006))
    for y, inset in tuple(reversed(cheek)) + tuple((-y, r) for y, r in cheek):
        # Twelve facets on the round nose. The intermediate points along
        # the flat align the cheek with the other half of the pivot ring.
        ring = [(x, y, .609+inset) for x in (.157+inset, .166, .195, .217)]
        for k in range(13):
            angle = (k/6-1)*tau/4
            ring.append((.234+(.031-inset)*cos(angle), y, .64+(.031-inset)*sin(angle)))
        rim = len(ring)
        ring.extend((x, y, .671-inset) for x in (.220, .192, .171, .157+inset))
        ring.extend((.157+inset, y, z) for z in (.661, .64, .619))
        rings.append(ring)
    # Turn the flat cheek into a countersunk seat, gasket and screw head.
    # The profile runs continuously between the two socket faces so no
    # part of a screw floats or disappears into an overlapping flat cap.
    _socket(b)
    profile = ((.0385, .0154, CAP), (.0385, .014, CAP),
               (.03725, .0127, CAP), (.0371, .0117, COVER),
               (.03825, .0104, CAP), (.03844, .00955, CAP))
    n = len(rings[0])
    for y, r, _ in profile:
        # Vertex 10 is the forward tip of the semicircle.
        ring = [(.234+r*cos((j-10)*tau/n), y, .64+r*sin((j-10)*tau/n))
                for j in range(n)]
        rings.insert(0, ring)
        rings.append([(x, -y, z) for x, y, z in ring])
    start = len(b.f)
    _loft(b, rings, CAP)
    b.indices[start:start+2] = [b.slots.setdefault(SOCKET, len(b.slots))]*2
    for j, (_, _, mat) in enumerate(profile):
        for k in (len(profile)-1-j, len(rings)-1-len(profile)+j):
            offset = start+2+k*n
            b.indices[offset:offset+n] = [b.slots[mat]]*n
    _recess(b, start+2+(len(rings)//2-1)*n+rim)
    for sign in (-1, 1):
        # Joint behind the circular cheek, visible on the close arms in 007.
        b.box((.187, sign*.0385, .64), (.00085, .0003, .050), METAL)


def arm(b):
    """Shared floor mount, pivot covers and arm cap for two adjacent seats."""
    b.define(COVER, '#29262b', .54)
    b.define(METAL, '#bac5ce', .35, .62)
    _beech(b, BEECH)
    if b.lod >= 2:
        _plate(b, ((-.063, 0.), (.095, 0.), (.116, .263), (.253, .263),
                   (.245, .63), (-.126, .63), (-.115, .321)), .033, COVER)
        _plate(b, ((-.117, .628), (.257, .628), (.257, .669),
                   (.18, .669), (-.117, .669)), .039, BEECH, {1: METAL, 2: METAL})
        _plate(b, ((-.108, .401), (.113, .363), (.113, .427)), .059, COVER)
        return
    b.define(FELT, '#16171b', .75)
    _moulding(b)
    _alloy(b)
    _rail(b, -.131, .181, .0, .019, .021, COVER)
    _rail(b, -.118, .169, .012, .028, .018, METAL)
    for x in (-.092, .14):
        b.cylinder((x, 0., .03), .012, .005, COVER, 8)
        b.cylinder((x, 0., .034), .0085, .005, METAL, 6)
    # The inclined foot disappears into a black spring casing. A bright
    # folded channel follows the front of the side panel to the arm pad.
    _plate(b, ((-.05, .022), (.095, .022), (.113, .057), (.102, .297),
               (-.074, .305), (-.06, .071)), .031, METAL)
    _plate(b, ((-.035, .035), (.078, .035), (.075, .284), (-.048, .287)), .032, COVER)
    _spring_cover(b)
    _plate(b, ((-.109, .278), (.066, .278), (.095, .304), (.096, .57),
               (.079, .611), (-.145, .611), (-.122, .349)), .033, METAL)
    _plate(b, ((-.098, .293), (.059, .293), (.082, .313), (.082, .563),
               (.069, .594), (-.127, .594), (-.109, .352)), .034, COVER)
    for x, z, r in ((-.072, .448, .025), (.078, .397, .04)):
        # On an aisle end, the outboard face of the pivot is a closed cap.
        b.rod((x, -.057, z), (x, .057, z), r, COVER, 12)
        for sign in (-1, 1):
            b.rod((x, sign*.057, z), (x, sign*.058, z), r*.65, METAL, 8)
            b.rod((x, sign*.058, z), (x, sign*.059, z), r*.27, FELT, 6)
    _rail(b, -.133, .185, .615, .635, .016, METAL, .036)
    _rail(b, -.132, .174, .63, .67, .018, BEECH)
    _end_cap(b)
