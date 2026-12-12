"""Tip-up seats in the Yibin student centre, facing local +X.

One support between neighbouring seats, plus one at each aisle end. Shapes,
upholstery, spring covers and fittings are estimates from the auditorium photo.
The caller places linked copies of the two meshes at the row pitch.
"""
from math import cos, sin, tau

BEECH = 'yb_seat_beech'
DRILLED = 'yb_seat_perforated'
RIM = 'yb_seat_ply'
METAL = 'yb_seat_casting'
COVER = 'yb_seat_ebony'
WIRE = 'yb_seat_wire'
FELT = 'yb_seat_felt'
SEAM = 'yb_seat_seam'


def _velour(b, variant):
    colours = ('#ae2932', '#b42c35', '#a92832')
    index = variant % len(colours)
    name = f'yb_seat_velour_{index}'
    mat = b.define(name, colours[index], .81)
    if b.lod >= 2 or not getattr(mat, 'node_tree', None) or mat.get('soft_fabric'):
        return name
    from lookdev import Graph
    mat['soft_fabric'] = True
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coords = g.node('TexCoord', -1460, 220).outputs['Object']
    nap = g.noise(coords, 47., 3., -1220, 470, '绒面倒顺毛')
    fleck = g.noise(coords, 830., 1.8, -1220, 60, '短绒纤维')
    shade = g.remap(nap, .26, .75, .93, 1.07, -975, 500)
    dye = g.mix(mat.diffuse_color, shade, 1., -715, 500, 'MULTIPLY')
    lint = g.remap(fleck, .25, .75, .77, 1.23, -957, 170)
    g.set(p.inputs['Base Color'], g.mix(dye, lint, .82, -430, 435, 'MULTIPLY'))
    g.set(p.inputs['Normal'], g.bump(fleck, .28, .00039, -490, -25))
    g.set(p.inputs['Sheen Weight'], .23)
    g.set(p.inputs['Sheen Roughness'], .64)
    g.set(p.inputs['Sheen Tint'], tuple(c**.39 for c in mat.diffuse_color))
    g.set(p.inputs['Specular IOR Level'], .24)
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
    xyz = g.node('TexCoord', -2060, 130).outputs['Object']
    grain = g.vec('MULTIPLY', xyz, (.56, 3.7, .29), -1770, 500)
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


def _pad(b, profile, mat, bow, seams=False):
    """Each section gives Z, rear X, front X and half width in metres."""
    # A pair of channels compresses the foam down the front. Roll the
    # covering continuously around the bolsters and across the plywood.
    half = [(.0, 1.)]
    if seams:
        half.extend(((.28, 1.), (.316, .991), (.328, .954), (.336, .954),
                     (.35, .991), (.41, 1.)))
    half.extend(((.68, 1.), (.845, .986), (.923, .947), (.978, .84),
                 (1., .645), (1., .265), (.985, .13), (.938, .044),
                 (.846, .0), (.54, .0)))
    outline = half + [(0., 0.)] + [(-s, t) for s, t in reversed(half[1:])]
    rings = []
    for z, rear, front, w in profile:
        rings.append([(rear + t*(front-rear) + bow*(s*w/.223)**2, s*w, z)
                      for s, t in outline])
    _loft(b, rings, mat)
    if seams:
        thread = b.define(SEAM, '#791b26', .85)
        if getattr(thread, 'node_tree', None):
            thread['soft_fabric'] = True
        slot = b.slots.setdefault(SEAM, len(b.slots))
        n = len(outline)
        for i in range(1, len(rings)):
            b.indices[-i*n+3] = b.indices[-i*n+n-4] = slot


def _shell(b, rows, bow, folded=False):
    """Bent veneer. Keep a solid unperforated border around the tip-up pan."""
    direction = 1 if folded else -1
    span = (-1., -.982, -.938, -.876, -.61, -.31, 0., .31, .61, .876, .938, .982, 1.)
    width = .208
    n = len(span)
    verts = []
    for i, (z, x) in enumerate(rows):
        for s in span:
            radius = {1.: .023, .982: .011, .938: .003}.get(abs(s), 0.)
            dz = radius if i == 0 else -radius if i == len(rows)-1 else 0.
            y = s*width
            verts.append((x + bow*(y/.223)**2 + direction*.31*dz, y, z+dz))
    count = len(verts)
    verts.extend((x-.011*direction, y, z) for x, y, z in verts[:count])
    finishes = {BEECH: [], DRILLED: [], RIM: []}
    for i in range(len(rows)-1):
        for j in range(n-1):
            k = i*n+j
            face = (k, k+1, k+n+1, k+n)
            if not folded:
                face = face[::-1]
            holes = folded and 2 < j < n-4 and 0 < i < len(rows)-2
            finishes[DRILLED if holes else BEECH].append(face)
            finishes[BEECH].append(tuple(v+count for v in face[::-1]))
    edge = (list(range(n)) + list(range(2*n-1, count, n)) +
            list(range(count-2, count-n-1, -1)) + list(range(count-2*n, 0, -n)))
    for j, k in zip(edge, edge[1:]+edge[:1]):
        face = (k, j, j+count, k+count)
        finishes[RIM].append(face if folded else face[::-1])
    # Keep the bent surface watertight across the two veneer finishes.
    faces = [face for group in finishes.values() for face in group]
    b.mesh(verts, faces, BEECH)
    b.indices[-len(faces):] = [b.slots.setdefault(mat, len(b.slots))
                               for mat, group in finishes.items() for _ in group]


def _rack(b):
    """Shallow wire pocket and an open cup holder for the row behind."""
    b.define(WIRE, '#343239', .44, .49)
    for side in (-1, 1):
        y = side*.112
        b.rod((-.126, y, .293), (-.188, y, .279), .004, WIRE, 5)
        b.rod((-.188, y, .279), (-.213, y, .431), .004, WIRE, 5)
        b.rod((-.213, y, .431), (-.135, y, .431), .004, WIRE, 5)
    for x, z in ((-.188, .279), (-.213, .431)):
        b.rod((x, -.112, z), (x, .112, z), .0045, WIRE, 6)
    # Clip the diagonal wires against the four sides of the pocket.
    for side in (-1, 1):
        for j in range(-6, 3):
            y = j*.04
            lo, hi = max(0., -.112-y), min(.152, .112-y)
            a, c = [(-.188-.025*t/.152, side*(y+t), .279+t) for t in (lo, hi)]
            b.rod(a, c, .00195, WIRE, 4)
    b.box((-.158, .164, .354), (.096, .043, .043), COVER)
    rings = []
    for z, radius in ((.289, .035), (.397, .043), (.401, .043), (.401, .039), (.295, .031)):
        rings.append([(-.242+radius*cos(j*tau/16), .164+radius*sin(j*tau/16), z)
                      for j in range(16)])
    _loft(b, rings, COVER)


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


def chair(b, variant=0):
    """Upholstery, back and folded pan of one chair. Leave placement to the caller."""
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
    b.define(RIM, '#dfb77e', .44)
    b.define(COVER, '#29262b', .54)
    _pad(b, (
        (.249, -.104, -.081, .171), (.261, -.122, -.056, .2),
        (.283, -.128, -.043, .216), (.322, -.134, -.037, .221),
        (.428, -.144, -.040, .223), (.522, -.159, -.056, .223),
        (.654, -.191, -.097, .222), (.781, -.225, -.143, .222),
        (.862, -.248, -.165, .222), (.883, -.253, -.174, .219),
        (.901, -.249, -.197, .207)), velvet, .032, seams=True)
    _pad(b, (
        (.878, -.221, -.193, .188), (.881, -.239, -.174, .211),
        (.888, -.249, -.158, .22), (.906, -.256, -.148, .223),
        (.93, -.262, -.146, .223), (.979, -.276, -.158, .223),
        (1.003, -.281, -.167, .221), (1.021, -.278, -.178, .213),
        (1.033, -.264, -.192, .20), (1.039, -.248, -.208, .179),
        (1.04, -.236, -.22, .154)), velvet, .027)
    _shell(b, ((.278, -.134), (.429, -.151), (.526, -.166), (.659, -.198),
               (.788, -.234), (.889, -.259), (1.009, -.288)), .032)
    _pad(b, (
        (.244, .023, .058, .178), (.251, .004, .076, .202),
        (.27, -.007, .088, .217), (.299, -.007, .098, .222),
        (.403, .023, .132, .223), (.55, .073, .184, .223),
        (.615, .099, .206, .223), (.639, .113, .209, .22),
        (.657, .128, .205, .213), (.669, .144, .194, .2),
        (.675, .158, .177, .172)), velvet, -.012)
    _shell(b, ((.27, .092), (.302, .104), (.595, .206), (.629, .218)), -.012, True)
    _rack(b)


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


def arm(b):
    """Shared floor mount, pivot covers and arm cap for two adjacent seats."""
    b.define(COVER, '#29262b', .54)
    b.define(METAL, '#c3c5ca', .3, .65)
    _beech(b, BEECH)
    if b.lod >= 2:
        _plate(b, ((-.063, 0.), (.095, 0.), (.116, .263), (.253, .263),
                   (.245, .63), (-.126, .63), (-.115, .321)), .033, COVER)
        _plate(b, ((-.117, .628), (.257, .628), (.257, .669),
                   (.18, .669), (-.117, .669)), .039, BEECH, {1: METAL, 2: METAL})
        _plate(b, ((-.108, .401), (.113, .363), (.113, .427)), .059, COVER)
        return
    b.define(FELT, '#16171b', .75)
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
    _plate(b, ((-.089, .257), (.218, .257), (.238, .27), (.246, .292),
               (.245, .645), (-.117, .645), (-.128, .36)), .028, COVER)
    _plate(b, ((.207, .258), (.228, .258), (.245, .266), (.253, .283),
               (.249, .63), (.222, .63), (.224, .291)), .031, METAL)
    _plate(b, ((.243, .276), (.254, .276), (.25, .611), (.235, .611)), .026, COVER)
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
    _rail(b, -.133, .259, .61, .636, .02, METAL, .036)
    _rail(b, -.132, .194, .63, .67, .018, BEECH)
    _rail(b, .177, .264, .613, .669, .014, METAL, .038)
    for sign in (-1, 1):
        for y, radius, mat in ((.0383, .015, COVER), (.0387, .012, METAL), (.039, .005, FELT)):
            b.rod((.232, sign*(y-.001), .642), (.232, sign*y, .642),
                  radius, mat, 10 if mat != FELT else 6)
    b.box((.214, 0., .669), (.019, .011, .001), COVER)
