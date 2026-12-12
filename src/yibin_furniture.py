"""Three separate study models for the 2025 Yibin classroom procurement.

Dimensions in metres. Place the projection of the worktop centre at (0,0,0),
with seats to +Y facing -Y. The caller owns Kit.flush() and scene placement.

The procurement requirements, pp. 17–18, describe nominal dimensions and
minimum sections. Colours, grain, fittings, welds, foot profiles, adjustment
holes, caster type, back rake and the return mechanism are interpretations.
All structural sections show their exterior envelopes. Neither the hidden
wall gauges nor a moving mechanism are simulated.
"""
from math import cos, pi, radians, sin, tau

from mathutils import Vector

KINDS = ('DY-7963', 'DY-7970', 'DY-7926')

# Keep the finishes separate from the existing furnished classroom.
FRAME = 'yb_furn_powder_blue_black'
PAINT = 'yb_furn_powder_pearl'
ALLOY = 'yb_furn_zinc'
STEEL = 'yb_furn_burnished'
DARK = 'yb_furn_anthracite'
RUBBER = 'yb_furn_elastomer'
BLUE = 'yb_furn_moulded_blue'
PVC = 'yb_furn_pvc'
PLY = 'yb_furn_ply'
GLUE = 'yb_furn_ply_heart'
WOOD = 'yb_furn_melamine'
SEAT = 'yb_furn_fire_laminate'


def _grain(mat, colour):
    """Pack a repeatable one-metre sheet of decorative grain into the blend."""
    import bpy
    import numpy as np
    from campuskit import linear

    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if bsdf.inputs['Base Color'].is_linked:
        return
    n = 512
    y, x = np.mgrid[:n, :n].astype('f') * (tau/n)
    phase = y + .023*np.sin(x + 3*y) + .017*np.cos(2*x - 4*y)
    phase += .09*np.sin(x + .3*np.cos(2*y)) * np.sin(3*y)**6
    rng = np.random.default_rng(7963)
    grain = .994 + .03*np.cos(4*y + np.sin(x)) + rng.normal(0, .012, (n, n))
    for freq in (11, 23, 43, 68, 97, 143):
        stripe = np.cos(freq*phase + np.sin(3*x + (freq//3)*y))
        grain += .019*stripe - .042*np.maximum(0, stripe)**8
    pixels = np.ones((n, n, 4), dtype='f')
    pixels[:, :, :3] = np.clip(grain[:, :, None] * linear(colour)[:3], 0, 1)**(1/2.2)
    image = bpy.data.images.new(mat.name, n, n, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    node = mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    node.location = (bsdf.location.x-370, bsdf.location.y)
    mat.node_tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])


def _finishes(b, kind):
    for name, colour, rough, metal in (
        (FRAME, '#34424b', .36, .24), (PAINT, '#c1c9ca', .36, .23),
        (STEEL, '#67737b', .34, .74), (ALLOY, '#c3c6c5', .27, .79),
        (DARK, '#313b43', .53, 0), (RUBBER, '#20272b', .75, 0),
        (BLUE, '#326b8e', .42, 0), (PVC, '#af8056', .44, 0),
        (PLY, '#deb381', .46, 0), (GLUE, '#905e3d', .48, 0),
        (WOOD, '#e1bf91', .43, 0), (SEAT, '#bb7647', .39, 0)
    ):
        if kind != KINDS[0] and name in (PLY, GLUE, SEAT):
            continue
        mat = b.define(name, colour, rough, metal)
        if name in (WOOD, SEAT) and getattr(b, 'uv', True):
            _grain(mat, colour)


def smooth(mesh):
    """Optional after Kit.flush(). Keep flats crisp at tube and nut caps."""
    mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=radians(48))
    mesh.update()


def _rect(w, d, r, steps=4, straight=1):
    """CCW rounded rectangle, with optional subdivision on straight runs."""
    ring = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(steps+1):
            a = (i + j/steps)*pi/2
            ring.append((sx*(w/2-r)+r*cos(a), sy*(d/2-r)+r*sin(a)))
        x, y = ring[-1]
        for j in range(1, straight):
            f = 1 - 2*j/straight
            ring.append((x, f*y) if i % 2 else (f*x, y))
    return ring


def _loft(b, rows, base):
    """One closed shell. Each row carries the finish leading *to* that row."""
    n = len(rows[0][0])
    verts = [p for row, _ in rows for p in row]
    faces = [tuple(reversed(range(n)))]
    mats = [base]
    for k, (_, mat) in enumerate(rows[1:]):
        for j in range(n):
            i = k*n+j
            h = k*n+(j+1) % n
            faces.append((i, h, h+n, i+n))
        mats += [mat]*n
    faces.append(tuple(range(len(verts)-n, len(verts))))
    mats.append(rows[-1][1])
    # Retain shared vertices across narrow laminate bands and recessed edges.
    start = len(b.f)
    b.mesh(verts, faces, base)
    b.indices[start:] = [b.slots.setdefault(m, len(b.slots)) for m in mats]


def _turn(b, p, axis, profile, n=20):
    """Revolve (station, radius, finish) about an arbitrary axis."""
    p, w = Vector(p), Vector(axis).normalized()
    u = w.orthogonal().normalized()
    v = w.cross(u)
    radial = [u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    rows = [([p+w*z+t*r for t in radial], m) for z, r, m in profile]
    _loft(b, rows, profile[0][2])


def _bolt(b, p, axis, size=.008):
    # Captive washer, chamfered hex nut and short stud.
    p, d = Vector(p), Vector(axis).normalized()
    _turn(b, p, d, ((-.20*size, size, STEEL), (.16*size, size, STEEL),
                   (.23*size, .91*size, ALLOY)), 12)
    _turn(b, p, d, ((.21*size, .73*size, ALLOY), (.67*size, .73*size, ALLOY),
                   (.78*size, .60*size, ALLOY), (.78*size, .38*size, STEEL),
                   (.86*size, .35*size, STEEL)), 6)


def _path(b, points, section, mat, guide=(1, 0, 0)):
    pts = [Vector(p) for p in points]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        v = t.cross(Vector(guide)).normalized()
        u = v.cross(t)
        rows.append(([p+x*u+y*v for x, y in section], mat))
    _loft(b, rows, mat)


def _ellipse(w, d, n=24):
    return [(w*.5*cos(i*tau/n), d*.5*sin(i*tau/n)) for i in range(n)]


def _plate(b, x, y, profiles, mat, steps=4):
    rows = [([(x+u, y+v, z) for u, v in _rect(w, d, r, steps)], mat)
            for z, w, d, r in profiles]
    _loft(b, rows, mat)


def _panel(b, place, w, d, thick, r, ply=False):
    """Rounded MDF or formed plywood. place maps the front face at local z=0."""
    face, edge = (SEAT, PLY) if ply else (WOOD, BLUE)
    rows = []

    def ring(z, inset, mat, shrink=1):
        rim = _rect(w-2*inset, d-2*inset, r-inset, 5, 6 if ply else 1)
        rows.append(([place(x*shrink, y*shrink, z) for x, y in rim], mat))

    if ply:
        for i in range(1, 9):
            ring(-thick, .0015, face, i/9)
        ring(-thick, .0015, face)
        ring(.0005-thick, .0004, edge)
        for j in range(8):
            ring(.001-thick+j*(thick-.002)/7, 0, GLUE if j%2 else edge)
        ring(-.0005, .0004, edge)
        ring(0, .0015, edge)
        for i in reversed(range(1, 9)):
            ring(0, .0015, face, i/9)
    else:
        for z, inset in ((-thick, .008), (-thick, .004), (.001-thick, .0015),
                         (.004-thick, 0), (-.004, 0), (-.001, .0015),
                         (0, .004), (0, .008)):
            ring(z, inset, edge)
        # The top face is coplanar with the inner lip.
        ring(0, .009, face)
    _loft(b, rows, face)


def _desktop(b, trapezoid):
    # The trapezoid depth of .500 is inferred. The long edge faces +Y.
    # 7963 uses one continuous .560 x .400 writing area per seat.
    w, d, top, thick = ((1.160, .500, .750, .025) if trapezoid
                         else (1.120, .400, .770, .020))
    rows = []
    for lift, inset, m in ((0, .002, WOOD), (.0007, .0006, PVC), (.002, 0, PVC),
                           (thick-.002, 0, PVC), (thick-.0007, .0006, PVC),
                           (thick, .002, PVC), (thick, .003, WOOD)):
        rim = _rect(w-2*inset, d-2*inset, .0013 if trapezoid else .013-inset, 6)
        if trapezoid:
            # Ends of both straight runs coincide with the nominal widths
            # at the theoretical sharp corners. Round the four arrises in plan.
            rim = [(x*(1-.560*(d/2-inset-y)/((d-2*inset)*(w-2*inset))), y)
                   for x, y in rim]
            scale = (w/2-inset)/max(x for x, _ in rim)
            rim = [(x*scale, y) for x, y in rim]
        rows.append(([(x, y, top-thick+lift) for x, y in rim], m))
    _loft(b, rows, WOOD)


def _foot(b, x, y):
    """Pressed floor shoe, oval welded neck and two exposed fixing nuts."""
    for off in (-.133, .133):
        _plate(b, x, y+off, ((0, .056, .056, .009), (.004, .062, .062, .010)), RUBBER)
    _plate(b, x, y, ((.003, .068, .340, .014), (.007, .068, .340, .014),
                     (.010, .064, .336, .012), (.012, .056, .328, .010)), FRAME)
    _plate(b, x, y, ((.011, .055, .213, .023), (.017, .053, .199, .024),
                     (.033, .050, .135, .024), (.038, .045, .091, .022)), FRAME)
    for off in (-.133, .133):
        _bolt(b, (x, y+off, .012), (0, 0, 1), .012)
    _path(b, [(x, y, .037), (x, y, .040)], _ellipse(.042, .082), STEEL)


def _tip_seat(b, x, angle):
    """Inferred torsion return about a horizontal axle. Two static poses."""
    # Seat net 430 x 380 x 12. The unladen centre is 430 mm high when open.
    # Both the seat and its underslung rails rotate about the very same axle.
    c, s = cos(angle), sin(angle)

    def tip(u, v, z):
        return (x+u, .539+(v-.539)*c-(z-.397)*s, .397+(v-.539)*s+(z-.397)*c)

    def seat(u, v, z):
        roll = .013*(u/.215)**2+.006*(v/.190)**2-.009*max(0, -v/.190)**8
        return tip(u, .416+v, .430+roll+z)

    def back(u, v, z):
        return x+u, .675+.125*v-.020*(u/.230)**2-z, .678+v

    _panel(b, seat, .430, .380, .012, .035, True)
    _panel(b, back, .460, .460, .010, .042, True)
    _path(b, [(x+u, .539, .270) for u in (-.238, .238)],
          _rect(.040, .080, .005), FRAME, (0, 1, 0))
    b.rod((x-.262, .539, .397), (x+.262, .539, .397), .012, STEEL, 24)
    for sign in (-1, 1):
        a = x+sign*.241
        _foot(b, a, .539)
        _path(b, [(a, .539, .033), (a, .539, .411)], _ellipse(.040, .080), FRAME)
        # Bearings and plastic bump stop on the outer face of each upright.
        _turn(b, (a, .539, .397), (sign, 0, 0),
              ((-.025, .027, DARK), (.019, .027, DARK), (.022, .025, DARK),
               (.022, .020, FRAME), (.025, .019, FRAME)), 24)
        _bolt(b, (a+.025*sign, .539, .397), (sign, 0, 0), .011)
        _path(b, [(a, .563, .370), (a, .613, .401), (x+sign*.215, .654, .435),
                  (x+sign*.177, .657, .466), (x+sign*.161, .661, .496),
                  (x+sign*.161, .701, .816)], _rect(.026, .022, .004), FRAME)
        for v in (-.144, .111):
            p = back(.161*sign, v, 0)
            b.rod((p[0], p[1]+.008, p[2]), (p[0], p[1]+.020, p[2]), .015, DARK, 16)
            _turn(b, p, (0, -1, .125), ((-.002, .009, STEEL), (.0005, .009, STEEL),
                                         (.0017, .007, ALLOY), (.0022, .004, ALLOY)), 12)
            _bolt(b, (p[0], p[1]+.0295, p[2]), (0, 1, -.125))
        u = sign*.144
        # Rounded support runners, rubber seats, button heads and locknuts.
        run = [tip(u, y, z) for y, z in ((.270, .411), (.345, .409),
                                         (.463, .408), (.539, .404), (.584, .412))]
        _path(b, run, _rect(.029, .019, .004), FRAME)
        for v in (-.119, .127):
            p = seat(u, v, 0)
            _turn(b, p, (0, -s, c), ((-.002, .008, STEEL), (.0003, .008, STEEL),
                                      (.0016, .006, ALLOY), (.002, .004, ALLOY)), 12)
            b.rod(seat(u, v, -.028), seat(u, v, -.009), .012, DARK, 16)
            _bolt(b, tip(u, .416+v, .399 if v < 0 else .395), (0, s, -c))
        _turn(b, (x+u, .539, .397), (sign, 0, 0),
              ((-.016, .016, FRAME), (.016, .016, FRAME), (.018, .014, FRAME)), 16)
        # Return spring wound around the axle. One tail bears on the fixed
        # crossbar. The free end catches the underside of the moving rail.
        coil = [(x+sign*.078, .555, .306)]
        for j in range(113):
            t = j/112
            coil.append((x+sign*(.078+.046*t), .539+.016*cos((7*tau+angle)*t),
                         .397+.016*sin((7*tau+angle)*t)))
        coil += [tip(sign*.137, .554, .398)]
        _path(b, coil, _ellipse(.004, .004, 7), ALLOY)


def _double(b):
    _desktop(b, False)
    for x in (-.492, .492):
        _foot(b, x, -.035)
        _path(b, [(x, -.035, .034), (x, -.035, .745)], _ellipse(.040, .080), FRAME)
        _plate(b, x, 0, ((.730, .045, .232, .013), (.743, .056, .340, .014),
                         (.747, .064, .353, .016), (.750, .064, .353, .016)), FRAME)
        for y in (-.152, .152):
            _bolt(b, (x, y, .743), (0, 0, -1))
        _path(b, [(x, -.035, .725), (x, -.035, .732)], _ellipse(.043, .085), STEEL)
    _path(b, [(x, -.035, .690) for x in (-.492, .492)],
          _rect(.040, .080, .005), FRAME, (0, 1, 0))
    _tip_seat(b, -.280, 0)
    _tip_seat(b, .280, radians(-76))


def _caster(b, x, y, swivel, brake):
    # 50 mm twin wheels sit slightly behind the swivel axis. Independent
    # orientations help reveal the separate fork, tread and axle surfaces.
    u = Vector((cos(swivel), sin(swivel), 0))
    v = Vector((-sin(swivel), cos(swivel), 0))

    def p(a, d, z):
        return Vector((x, y, z))+a*u+d*v

    _turn(b, (x, y, 0), (0, 0, 1), ((.047, .015, DARK), (.052, .018, DARK),
          (.056, .018, DARK), (.056, .010, ALLOY), (.060, .010, ALLOY),
          (.060, .017, STEEL), (.064, .017, STEEL), (.064, .024, DARK),
          (.066, .026, DARK), (.076, .026, DARK), (.078, .025, DARK)), 24)
    _path(b, [p(0, d, z) for d, z in ((.018, .018), (.018, .026), (.015, .035),
           (.007, .042), (0, .050))], _rect(.014, .022, .004), DARK, u)
    for sign in (-1, 1):
        axle = p(0, .018, .025)
        # Sidewalls, tread bevels, inset plastic hubs and metal axle cap.
        _turn(b, axle, sign*u, ((.008, .022, DARK), (.009, .024, RUBBER),
              (.011, .025, RUBBER), (.0125, .025, RUBBER), (.0128, .0244, RUBBER),
              (.0135, .0244, RUBBER), (.0138, .025, RUBBER), (.0162, .025, RUBBER),
              (.0165, .0244, RUBBER), (.0172, .0244, RUBBER), (.0175, .025, RUBBER),
              (.019, .025, RUBBER), (.021, .024, RUBBER),
              (.022, .022, RUBBER), (.022, .018, DARK), (.021, .017, DARK),
              (.021, .014, DARK), (.022, .013, DARK), (.022, .008, DARK),
              (.023, .007, STEEL), (.023, .005, ALLOY), (.024, .004, ALLOY)), 32)
    b.rod(p(-.016, .018, .025), p(.016, .018, .025), .004, STEEL, 12)
    if brake:
        _path(b, [p(0, d, z) for d, z in ((.003, .047), (.014, .055),
               (.025, .056), (.045, .055))], _rect(.030, .006, .002), DARK, u)
        for j in range(4):
            d = .029+j*.004
            b.rod(p(-.013, d, .058), p(.013, d, .058), .00095, STEEL, 8)


def _mobile(b):
    _desktop(b, True)
    corners = ((-.258, -.185), (.258, -.185), (.456, .175), (-.456, .175))
    for i, (x, y) in enumerate(corners):
        _caster(b, x, y, radians((155, 100, 35, -29)[i]), i >= 2)
        # Circular 50 mm post, mounting collar, weld bead and four through
        # fixings in a radiused, pressed steel mounting flange.
        _turn(b, (x, y, 0), (0, 0, 1), ((.074, .025, PAINT), (.083, .025, PAINT),
              (.083, .0254, ALLOY), (.086, .0254, ALLOY), (.086, .025, PAINT),
              (.669, .025, PAINT), (.671, .027, PAINT), (.675, .028, PAINT),
              (.715, .028, PAINT), (.718, .029, PAINT), (.720, .033, PAINT),
              (.721, .034, PAINT)), 32)
        _plate(b, x, y, ((.7195, .086, .086, .010), (.721, .089, .089, .011),
                         (.725, .089, .089, .011)), PAINT)
        for a in (-.032, .032):
            for d in (-.032, .032):
                _bolt(b, (x+a, y+d, .720), (0, 0, -1), .006)
        j, k = corners[(i+1) % 4]
        _path(b, [(x, y, .698), (j, k, .698)], _rect(.038, .018, .003),
              PAINT, (0, 0, 1))


def _writing_top(b):
    """PE overmoulding, 40 mm front wrist rest and a real recessed pen tray."""
    rows = []
    # Dimensions are to the outside of the moulding. The taper is confined
    # to the upper and lower arrises. The flat centre stays at 730 mm.
    for z, side, wrist, mat in (
            (.710, .006, .009, WOOD), (.711, .003, .005, BLUE),
            (.713, .001, .002, BLUE), (.716, 0, 0, BLUE),
            (.722, 0, 0, BLUE), (.726, .001, .004, BLUE),
            (.729, .003, .016, BLUE), (.730, .005, .029, BLUE),
            (.730, .010, .040, BLUE)):
        rim = _rect(.600-2*side, .400-side-wrist, .031-side, 8)
        rows.append(([(u, v+(side-wrist)/2, z) for u, v in rim], mat))
    for w, d, z, mat in ((.322, .041, .730, WOOD), (.314, .033, .730, BLUE),
                         (.310, .029, .729, BLUE), (.305, .024, .725, BLUE),
                         (.301, .020, .723, BLUE), (.294, .013, .722, BLUE)):
        rim = _rect(w, d, d*.48, 8)
        rows.append(([(u, v-.152, z) for u, v in rim], mat))
    _loft(b, rows, WOOD)


def _drawer(b):
    # One bent sheet with an open mouth to +Y. Interior volume clears
    # .450 x .300 x .150 even behind the rolled lip and above the fillet.
    rows = []
    for z, w, d, r in ((.549, .452, .318, .004), (.550, .459, .321, .006),
                       (.552, .463, .323, .008), (.555, .466, .325, .010),
                       (.708, .466, .325, .010), (.708, .4644, .3242, .0092),
                       (.555, .4644, .3242, .0092), (.5527, .4617, .3223, .0073),
                       (.5508, .4584, .3202, .0052), (.5498, .452, .3172, .0032)):
        # Half-round corners only on the closed -Y end of the pan. Keep
        # corresponding points along the mouth aligned across the sheet.
        rim = _rect(w, d, r, 5)
        rim = [(-w/2, .158)] + [(x, .158-d/2+y) for x, y in rim[12:]] + [(w/2, .158)]
        rows.append([(x, y, z) for x, y in rim])
    # The inner and outer U profiles meet at the upper flange and lip.
    n = len(rows[0])
    faces = [tuple(reversed(range(n))), tuple(range(9*n, 10*n))]
    for k in range(9):
        for j in range(n-1):
            i = k*n+j
            faces.append((i, i+1, i+n+1, i+n))
    for i in range(4):
        j = 9-i
        faces.extend(((i*n, (i+1)*n, (j-1)*n, j*n),
                      ((i+1)*n-1, (j+1)*n-1, j*n-1, (i+2)*n-1)))
    faces.append((0, 9*n, 10*n-1, n-1))
    b.mesh([p for row in rows for p in row], faces, PAINT)
    lip = [(-.232, .158, .707), (-.232, .158, .558), (-.231, .158, .554),
           (-.228, .158, .551), (-.224, .158, .550), (.224, .158, .550),
           (.228, .158, .551), (.231, .158, .554), (.232, .158, .558),
           (.232, .158, .707)]
    _path(b, lip, _ellipse(.006, .006, 12), PAINT, (0, 1, 0))
    for sign in (-1, 1):
        _plate(b, sign*.236, -.006, ((.707, .011, .306, .004),
                                     (.710, .011, .306, .004)), PAINT)
        # Offset the two bag hooks from the vertical uprights.
        x = sign*.233
        _plate(b, x, .102, ((.619, .004, .040, .0015),
                             (.658, .004, .040, .0015)), STEEL)
        for y in (.091, .113):
            _bolt(b, (x+sign*.002, y, .648), (sign, 0, 0), .005)
        points = [(x+sign*a, .102, z) for a, z in (
            (.001, .633), (.010, .629), (.012, .619), (.012, .586),
            (.014, .579), (.019, .575), (.025, .573), (.031, .575),
            (.036, .579), (.038, .586), (.038, .601))]
        _path(b, points, _ellipse(.008, .008, 12), STEEL, (0, 1, 0))
        _turn(b, points[-1], (0, 0, 1), ((-.010, .004, BLUE), (-.009, .005, BLUE),
              (-.008, .0054, BLUE), (0, .0054, BLUE), (.002, .005, BLUE),
              (.004, .0036, BLUE), (.005, .0018, BLUE)), 16)


def _shoe(b, x, y, sign):
    """Moulded wraparound PP end cap and ribbed contact patch."""
    rim = _ellipse(.066, .038)
    # Travel towards -Y so the radial basis is X,Z at either end.
    rows = []
    for d, scale in ((-.023, .94), (-.021, 1), (-.017, 1), (-.016, .97),
                     (-.014, .97), (-.013, 1), (.015, 1), (.019, .94), (.021, .78)):
        rows.append(([(x+u*scale, y+sign*d, .020+v*scale) for u, v in rim], DARK))
    _loft(b, rows if sign < 0 else rows[::-1], DARK)
    for i in (-2, -1, 0, 1, 2):
        _plate(b, x, y+i*.007, ((0, .043, .005, .002),
                                (.008, .048, .005, .002)), RUBBER, 2)


def _frame(b, chair):
    # Table shown 60 mm above minimum, chair 40 mm above minimum.
    # The stepped stem, collars and the positions of the pins are inferred.
    half, y, reach, underside = ((.164, .418, .176, .382) if chair
                                  else (.257, 0, .178, .710))
    collar = .239 if chair else .445
    bar = .337 if chair else .520
    _path(b, [(x, y, bar) for x in (-half, half)],
          _ellipse(.020, .049), PAINT, (0, 1, 0))
    for sign in (-1, 1):
        x = half*sign
        _path(b, [(x, y+dy, .020) for dy in (-reach, reach)],
              _ellipse(.060, .030), PAINT)
        for end in (-1, 1):
            _shoe(b, x, y+end*reach, end)
        _path(b, [(x, y, .025), (x, y, collar)], _ellipse(.030, .060), PAINT)
        # A fillet following the intersection of the two oval tubes.
        weld = []
        for spread, rise in ((.002, -.001), (.0023, .0004), (.0016, .0016),
                             (.0005, .0022), (-.0004, .0021)):
            ring = [(x+u, y+v, .020+.015*(1-(u/.030)**2)**.5+rise)
                    for u, v in _ellipse(.030+2*spread, .060+2*spread, 32)]
            weld.append((ring, PAINT))
        _loft(b, weld, PAINT)
        _path(b, [(x, y, collar-.018), (x, y, underside-.003)],
              _ellipse(.020, .049), STEEL)
        rows = []
        for dh, w, d in ((-.014, .030, .060), (-.012, .033, .063),
                         (-.010, .033, .063), (-.009, .032, .062), (-.008, .033, .063),
                         (-.007, .033, .063), (-.006, .032, .062), (-.005, .033, .063),
                         (-.003, .033, .063), (0, .032, .062), (.002, .026, .055)):
            rows.append(([(x+u, y+v, collar+dh) for u, v in _ellipse(w, d)], DARK))
        _loft(b, rows, DARK)
        # Pin adjustment locations. Dark inset centres indicate unused holes.
        pitch = .020 if chair else .030
        for j in (-1, 0, 1, 2):
            h = collar-.070+j*pitch if chair else collar-.096+j*pitch
            if j == 0:
                _bolt(b, (x+.015*sign, y, h), (sign, 0, 0), .009)
                _bolt(b, (x-.015*sign, y, h), (-sign, 0, 0), .007)
            else:
                _turn(b, (x, y, h), (sign, 0, 0),
                      ((.014, .0048, STEEL), (.0152, .0048, STEEL),
                       (.0153, .0038, DARK), (.0151, .0035, RUBBER)), 16)
        _plate(b, x, y, ((underside-.022, .023, .265, .008),
                         (underside-.010, .031, .294, .012),
                         (underside-.005, .038, .322, .012),
                         (underside, .038, .322, .012)), PAINT)
        for d in (-.144, .144):
            _bolt(b, (x, y+d, underside-.011), (0, 0, -1), .0065)
        if chair:
            _path(b, [(x, y+d, z) for d, z in (
                 (.085, .369), (.163, .369), (.179, .372), (.192, .379),
                 (.201, .390), (.205, .403), (.207, .419), (.236, .739))],
                 _rect(.020, .020, .003), PAINT)
            # Plastic plugs close the square back posts.
            _plate(b, x, y+.236, ((.737, .0205, .0205, .0035),
                                  (.742, .0205, .0205, .0035),
                                  (.744, .017, .017, .002)), DARK)


def _adjustable(b):
    _writing_top(b)
    _drawer(b)
    _frame(b, False)
    _frame(b, True)
    _panel(b, lambda x, y, z: (x, .418+y, .400+z), .400, .360, .018, .030)

    def back(x, y, z):
        return x, .604+.091*(y+.085)-z, .661+y

    _panel(b, back, .400, .170, .018, .021)
    for x in (-.164, .164):
        for v in (-.045, .045):
            p = back(x, v, 0)
            _turn(b, p, (0, -1, .091), ((-.002, .008, STEEL),
                                         (.0003, .008, STEEL),
                                         (.0016, .006, ALLOY),
                                         (.002, .004, ALLOY)), 12)
            b.rod(back(x, v, -.017), back(x, v, -.030), .011, DARK, 16)
            _bolt(b, back(x, v, -.045), (0, 1, -.091), .007)


def build(b, kind):
    """Append one model to a campuskit.Kit. Return no objects or scene data."""
    if kind not in KINDS:
        raise ValueError(f'Unknown Yibin furniture model {kind!r}')
    _finishes(b, kind)
    {KINDS[0]: _double, KINDS[1]: _mobile, KINDS[2]: _adjustable}[kind](b)
