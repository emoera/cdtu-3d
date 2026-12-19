"""A ridden, low step-through electric scooter for the two campuses.

Geometry only. Units are metres, +Z is up, -Y is forward. Put the two wheel
meshes at (0, FRONT_Y or REAR_Y, RADIUS) and roll each about its local X.
Both builders append to a campuskit.Kit without flushing it.
"""

from math import copysign, cos, sin, tau

from mathutils import Vector

FRONT_Y = -.596
REAR_Y = .591
RADIUS = .228
_DECK = .214

# Dedicated materials keep smoothing local to these meshes. The Kit uses the
# soft_fabric flag for continuous normals across connected faces of any kind.
_TYRE = 'scooter_tyre'
_TRIM = 'scooter_trim'
_METAL = 'scooter_alloy'
_DARK = 'scooter_graphite'
_VISOR = 'scooter_smoke'
_TAIL = 'scooter_tail'
_AMBER = 'scooter_amber'
_LENS = 'scooter_lens'
_PALE = 'scooter_piping'
_BAG = 'scooter_canvas'


def _finish(b, name, colour, rough=.7, metal=0, coat=0, glow=0):
    mat = b.define(name, '#' + colour, rough, metal)
    if not mat.get('soft_fabric'):
        mat['soft_fabric'] = True
        if coat or glow:
            shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            if coat:
                shader.inputs['Coat Weight'].default_value = coat
                shader.inputs['Coat Roughness'].default_value = .16
            if glow:
                shader.inputs['Emission Color'].default_value = mat.diffuse_color
                shader.inputs['Emission Strength'].default_value = glow
    return name


def _running_gear(b):
    _finish(b, _TYRE, '252529', .8)
    _finish(b, _TRIM, '252a30', .43, .09)
    _finish(b, _METAL, 'adb2b5', .28, .78)
    _finish(b, _DARK, '474e52', .36, .58)


def _palette(b, variant):
    _running_gear(b)
    _finish(b, _VISOR, '243b49', .145, .49, .56)
    _finish(b, _TAIL, 'c62428', .205, .21, .47, .35)
    _finish(b, _AMBER, 'e49c42', .23, .23, .31)
    _finish(b, _LENS, 'b4c7cd', .14, .57, .58)
    _finish(b, _PALE, 'dddcd2', .68)
    _finish(b, _BAG, '344551', .85)
    # Matching shell, helmet, windbreaker, yoke, trousers and upholstery.
    colours = (
        ('6ca8a3', 'f1e9d9', 'c7783b', '985337', '344152', '4c3933'),
        ('eee3cd', '334852', '45667f', '2a425e', '807866', '342e34'),
        ('8f3431', 'd9dad2', '51736a', '334841', '414647', '312e30'),
        ('465568', 'bc5332', 'b9b1a1', '62645b', '434956', '493730'),
    )[variant % 4]
    return tuple(_finish(b, 'scooter_' + key + '_' + colour, colour, *spec)
                 for colour, (key, spec) in zip(colours, (
                     ('paint', (.235, .24, .51)), ('helmet', (.24, .14, .46)),
                     ('jacket', (.79,)), ('yoke', (.77,)), ('pants', (.85,)),
                     ('saddle', (.55,)))))


def _surface(b, rings, mat, *, bands=None, loop=False):
    """Join sections ordered counterclockwise about the direction of travel.

    Each band shares vertices with the next one, even at a material change.
    """
    n = len(rings[0])
    count = n * len(rings)
    faces = []
    for a in range(0, count if loop else count-n, n):
        for i in range(n):
            j = a + (i+1) % n
            faces.append((a+i, j, (j+n) % count, (a+i+n) % count))
    if not loop:
        faces.extend((tuple(reversed(range(n))), tuple(range(count-n, count))))
    start = len(b.f)
    b.mesh([v for row in rings for v in row], faces, mat)
    for row, colour in (bands or {}).items():
        slot = b.slots.setdefault(colour, len(b.slots))
        i = start + row*n
        b.indices[i:i+n] = [slot]*n
        if not loop and row == 0:
            b.indices[-2] = slot
        if not loop and row == len(rings)-2:
            b.indices[-1] = slot


def _oval(n, power):
    # Superellipses allow a rounded body panel and an elliptical sleeve to use
    # the same sweep without approximating either with stacks of spheres.
    def scale(v):
        return copysign(abs(v)**power, v) if abs(v) > 1e-9 else 0.
    return [(scale(cos(tau*i/n)), scale(sin(tau*i/n))) for i in range(n)]


def _loft(b, mat, sections, n=12, power=.72, *, along_y=False, bands=None):
    """Rows are (z, x, y, half-width, half-depth), or (y, x, z, w, h)."""
    outline = _oval(n, power)
    if along_y:
        rings = [[(x+u*w, y, z-v*h) for u, v in outline] for y, x, z, w, h in sections]
    else:
        rings = [[(x+u*w, y+v*d, z) for u, v in outline] for z, x, y, w, d in sections]
    _surface(b, rings, mat, bands=bands)


def _tube(b, mat, sections, n=8, *, axis=(1, 0, 0), bands=None, folds=()):
    """Variable section along a bent centreline, including sleeves and rails."""
    points = [Vector(r[:3]) for r in sections]
    tangents = [(q-p).normalized() for p, q in zip(points, points[1:])]
    rings = []
    outline = _oval(n, 1.)
    for i, (p, row) in enumerate(zip(points, sections)):
        tangent = (tangents[max(0, i-1)] + tangents[min(i, len(tangents)-1)]).normalized()
        minor = tangent.cross(Vector(axis)).normalized()
        major = minor.cross(tangent)
        a, d = row[3], row[-1]
        ring = [p + major*(a*u) + minor*(d*v) for u, v in outline]
        if i in folds:
            # Fabric gathers obliquely around bent joints and elastic cuffs.
            for j, (u, v) in enumerate(outline):
                wrinkle = .059*sin(3*tau*j/n+i) + .028*sin(5*tau*j/n-i)
                ring[j] += (ring[j]-p)*wrinkle + tangent*(.006*(u-v))
        rings.append(ring)
    _surface(b, rings, mat, bands=bands)
    return rings


def _lathe(b, profile, n, mat, *, bands=None, loop=False):
    unit = _oval(n, 1.)
    _surface(b, [[(x, r*y, r*z) for y, z in unit] for x, r in profile],
             mat, bands=bands, loop=loop)


def wheel(b, front=True):
    """One rotating wheel around the origin. The caliper stays on the fork."""
    _running_gear(b)
    near = b.lod < 2
    n = 36 if near else 20  # Exact ground contact at each level of detail.
    if near:
        # Crown, sidewall, two polished rim edges and recessed alloy barrel.
        shoulder = [(.017, .226), (.032, .219), (.044, .202), (.046, .179),
                    (.041, .16), (.035, .15), (.037, .145), (.034, .137),
                    (.023, .134)]
        profile = [(0, RADIUS)] + shoulder + [(-x, r) for x, r in reversed(shoulder)]
        bands = {6: _METAL, 7: _METAL, 8: _DARK, 9: _DARK, 10: _DARK,
                 11: _METAL, 12: _METAL}
    else:
        profile = [(0, RADIUS), (.038, .214), (.045, .17), (.032, .144),
                   (.025, .133), (-.025, .133), (-.032, .144), (-.045, .17), (-.038, .214)]
        bands = {3: _METAL, 4: _DARK, 5: _METAL}
    _lathe(b, profile, n, _TYRE, loop=True, bands=bands)

    # A direct-drive motor fills most of the rear wheel. The front has five
    # swept alloy spokes and a separate disc, leaving daylight through the rim.
    hub = .042 if front else .104
    if near:
        _lathe(b, [(-.048, .022), (-.045, hub*.84), (-.037, hub), (.037, hub),
                   (.045, hub*.84), (.048, .022)], 20, _DARK, bands={1: _METAL, 3: _METAL})
    else:
        b.rod((-.045, 0, 0), (.045, 0, 0), hub, _DARK, n=12)

    count = 5 if front else 6
    for j in range(count):
        a = tau*(j+.18)/count
        start = a - (.45 if front else .15)
        if near:
            rows = []
            for r, t, w, d in [(hub*.86, start, .017, .018),
                               ((hub+.135)/2, (start+a)/2+.056, .011, .016),
                               (.14, a, .015, .019)]:
                rows.append([(x*d, r*cos(t)-y*w*sin(t), r*sin(t)+y*w*cos(t))
                             for x, y in [(-1, -1), (-1, 1), (1, 1), (1, -1)]])
            _surface(b, rows, 'steel', bands={1: 'silver'})
        else:
            b.rod((0, .87*hub*cos(start), .87*hub*sin(start)),
                  (0, .14*cos(a), .14*sin(a)), .019, 'silver', n=4, r2=.014)
    if near and front:
        _lathe(b, [(-.051, .091), (-.046, .091), (-.046, .068), (-.051, .068)],
               28, 'silver', loop=True)
        for j in range(5):
            a = tau*j/5
            b.rod((-.047, .036*cos(a), .036*sin(a)),
                  (-.047, .076*cos(a+.24), .076*sin(a+.24)), .009, 'steel', n=4)
    if near and not front:
        for s in (-1, 1):
            b.rod((s*.039, 0, 0), (s*.049, 0, 0), .057, 'frame', n=16)


def _fender(b, front, mat):
    """Domed guards with a short nose and an extended trailing edge."""
    y = FRONT_Y if front else REAR_Y
    start, stop = (.39, 2.52) if front else (.015, 2.69)
    near = b.lod < 2
    steps = 15 if near else 7
    # The steering tyre sweeps a wider envelope, so it has a shallow lip.
    lip = .236 if front else .215
    section = [(-.065, lip), (-.063, .244), (-.045, .25), (0, .258),
               (.045, .25), (.063, .244), (.065, lip), (.048, lip+.004),
               (.033, .242), (0, .245), (-.033, .242), (-.048, lip+.004)]
    if not near:
        section = [(-.065, lip), (0, .265), (.065, lip), (0, .241)]
    rings = []
    for i in range(steps+1):
        t = start + (stop-start)*i/steps
        width = .78 if i in (0, steps) else 1.
        rings.append([(x*width, y+r*cos(t), RADIUS+r*sin(t)) for x, r in reversed(section)])
    _surface(b, rings, mat)


def _suspension(b, paint):
    near = b.lod < 2
    n = 10 if near else 6
    _fender(b, True, paint)
    _fender(b, False, _TRIM)
    for y in (FRONT_Y, REAR_Y):
        b.rod((-.108, y, RADIUS), (.108, y, RADIUS), .013, 'steel', n=n)
    b.rod((-.096, -.531, .464), (.096, -.531, .464), .011, 'steel', n=n)
    for s in (-1, 1):
        x = s*.095
        # Steering fork and trailing arms stay still as the wheel hubs turn.
        b.rod((x, -.601, .21), (x, -.538, .438), .026, _DARK, n=n)
        b.rod((x, -.552, .392), (x, -.478, .654), .017, _METAL, n=n)
        b.rod((s*.084, REAR_Y+.019, .224), (s*.084, .151, .294), .032, _DARK, n=n, r2=.042)
        bottom = (s*.115, .558, .235)
        top = (s*.142, .643, .557)
        b.rod(bottom, top, .024, _TRIM, n=n)
        if near:
            b.rod((x, -.558, .369), (x, -.549, .404), .028, _TRIM, n=10)
            b.rod((x, -.55, .404), (x, -.547, .415), .028, _METAL, n=10)
            b.rod((s*.077, .557, .24), (s*.135, .557, .24), .015, 'steel', n=8)
            b.rod(bottom, (s*.122, .585, .334), .028, _METAL, n=10)
            coil = []
            for j in range(39):
                u = j/38
                t = tau*5*u
                coil.append((s*(.122+.013*u)+.029*cos(t), .585+.044*u+.029*sin(t),
                             .333+.163*u-.008*sin(t), .005))
            _tube(b, _DARK, coil, 4, axis=(0, 0, 1))
    if near:
        _tube(b, _TRIM, [(-.089, -.57, .267, .019), (-.092, -.532, .275, .018),
                         (-.095, -.512, .25, .017)], 8)
        # Folded centre stand, tucked under the pivot while in motion.
        for s in (-1, 1):
            b.rod((s*.122, .157, .231), (s*.128, .365, .156), .012, 'frame', n=6)
            b.rod((s*.128, .362, .157), (s*.128, .396, .163), .018, 'frame', n=6)


def _bodywork(b, paint, saddle):
    near = b.lod < 2
    n = 16 if near else 8
    # Floor, foot pads and the inward sweep of the leg shield. Each shoe
    # touches the same top plane, so swapping LOD keeps the rider planted.
    _loft(b, paint, [(.121, 0, -.052, .16, .238), (.145, 0, -.063, .199, .254),
                     (.194, 0, -.072, .204, .259), (.207, 0, -.071, .199, .252)],
          n, .35, bands={0: _TRIM})
    _loft(b, _TYRE, [(.201, 0, -.069, .193, .249), (_DECK, 0, -.069, .193, .246)],
          n, .32)
    _loft(b, paint, [
        (.146, 0, -.268, .177, .054), (.218, 0, -.283, .204, .059),
        (.34, 0, -.314, .205, .058), (.489, 0, -.405, .214, .084),
        (.554, 0, -.477, .214, .127), (.731, 0, -.479, .21, .121),
        (.822, 0, -.468, .172, .086), (.847, 0, -.457, .132, .063),
    ], n, .67, bands={6: _TRIM})
    if near:
        # Dark inner leg shield, inset spine and a pair of front signals.
        _loft(b, _TRIM, [(.23, 0, -.254, .166, .024), (.389, 0, -.325, .191, .03),
                         (.551, 0, -.387, .199, .042), (.756, 0, -.396, .186, .044),
                         (.819, 0, -.417, .161, .041)], 16)
        _loft(b, _DARK, [(.464, 0, -.505, .021, .018), (.552, 0, -.578, .05, .035),
                         (.745, 0, -.566, .07, .042), (.815, 0, -.53, .084, .031)], 12)
        for s in (-1, 1):
            for dx in (-.04, 0, .04):
                b.rod((s*(.117+dx), -.25, .213), (s*(.117+dx), .058, .213),
                      .0025, 'frame', n=4)
    for s in (-1, 1):
        rows = [(s*.131, -.586, .69, .009), (s*.142, -.586, .729, .014),
                (s*.152, -.558, .775, .007)]
        if near:
            _tube(b, _TRIM, [(x, y+.007, z, r+.006) for x, y, z, r in rows], 8)
        _tube(b, _AMBER, rows, 8 if near else 5)
    # Load-bearing undertray and fairing rising over the motor wheel.
    _loft(b, _TRIM, [(.054, 0, .249, .136, .094), (.171, 0, .292, .183, .16),
                     (.273, 0, .347, .183, .166), (.4, 0, .48, .163, .068),
                     (.705, 0, .567, .141, .042)], n, .56, along_y=True)
    _loft(b, paint, [
        (.045, 0, .367, .108, .153), (.08, 0, .416, .153, .222),
        (.167, 0, .433, .196, .237), (.285, 0, .49, .208, .184),
        (.453, 0, .58, .21, .127), (.629, 0, .608, .197, .115),
        (.764, 0, .631, .157, .091), (.821, 0, .655, .095, .048),
    ], n, .58, along_y=True)
    # Curved saddle pan with a separate rear bolster and a dark seam.
    _loft(b, saddle, [
        (.027, 0, .65, .061, .026), (.064, 0, .666, .124, .064),
        (.15, 0, .69, .166, .07), (.286, 0, .705, .18, .059),
        (.405, 0, .721, .182, .06), (.487, 0, .75, .183, .067),
        (.666, 0, .759, .17, .057), (.727, 0, .751, .138, .044),
        (.75, 0, .743, .093, .026),
    ], n, .68, along_y=True, bands={4: _TRIM} if near else None)
    _loft(b, _TAIL, [(.764, 0, .647, .144, .045), (.818, 0, .643, .119, .037),
                     (.831, 0, .644, .088, .024)], n, .65, along_y=True)
    _tube(b, _TRIM, [(0, .772, .574, .077, .023), (0, .84, .433, .075, .016),
                     (0, .864, .325, .061, .012)], n)
    rail = [(.146, .454, .716, .018), (.199, .526, .744, .019),
            (.199, .662, .763, .017), (.173, .753, .773, .017), (.098, .794, .772, .017)]
    if not near:
        rail = [rail[i] for i in (0, 2, 3, 4)]
    _tube(b, _DARK, [(-x, y, z, r) for x, y, z, r in rail] +
          [(0, .8, .771, .017)] + list(reversed(rail)), 8 if near else 4, axis=(0, 0, 1))
    if near:
        _loft(b, _TAIL, [(.857, 0, .368, .048, .017), (.878, 0, .369, .048, .013)],
              8, .52, along_y=True)
        for s in (-1, 1):
            _tube(b, _AMBER, [(s*.128, .772, .58, .013), (s*.134, .799, .58, .02),
                              (s*.139, .818, .58, .014)])
            _tube(b, _METAL, [(s*.203, .284, .435, .003), (s*.212, .436, .556, .005),
                              (s*.198, .628, .611, .004), (s*.164, .738, .625, .003)], 5)


def _cockpit(b, paint, alternate):
    near = b.lod < 2
    n = 16 if near else 8
    b.rod((0, -.464, .78), (0, -.449, 1.006), .044, _DARK, n=n)
    _loft(b, paint, [(-.574, 0, 1., .109, .094), (-.519, 0, 1.009, .136, .113),
                     (-.443, 0, 1.015, .168, .103), (-.392, 0, 1.014, .137, .079),
                     (-.373, 0, 1.007, .093, .048)], n, .85, along_y=True, bands={3: _TRIM})
    shape = .61 if alternate else .96
    _loft(b, _TRIM, [(-.608, 0, .998, .087, .079), (-.591, 0, .998, .102, .094),
                     (-.56, 0, .998, .105, .098)], n, shape, along_y=True, bands={0: _METAL})
    if near:
        # Stepped projector, dark reflector well and peripheral running light.
        _loft(b, _LENS, [(-.63, 0, .998, .029, .027), (-.626, 0, .998, .044, .04),
                         (-.619, 0, .998, .048, .045), (-.616, 0, .998, .063, .057),
                         (-.612, 0, .998, .074, .068), (-.609, 0, .998, .084, .077),
                         (-.598, 0, .998, .087, .08)], 24, shape, along_y=True,
              bands={0: 'light', 1: _METAL, 2: _DARK, 4: 'light', 5: _TRIM})
        _loft(b, _TRIM, [(1.071, 0, -.421, .105, .059), (1.102, 0, -.424, .106, .058),
                         (1.116, 0, -.424, .093, .051)], 16, .66)
        _loft(b, _VISOR, [(1.115, 0, -.424, .084, .045),
                          (1.119, 0, -.424, .077, .042)], 16)
    else:
        _loft(b, 'light', [(-.622, 0, .998, .054, .049), (-.613, 0, .998, .08, .073),
                           (-.599, 0, .998, .086, .079)], n, shape, along_y=True)
    for s in (-1, 1):
        b.rod((s*.084, -.448, 1.009), (s*.23, -.397, 1.016), .019, _DARK, n=8)
        b.rod((s*.2, -.402, 1.016), (s*.337, -.37, 1.02), .021, _TYRE, n=8)
        _tube(b, _TRIM, [(s*.181, -.42, 1.016, .01), (s*.23, -.45, 1.15, .009),
                         (s*.302, -.452, 1.197, .008)], 8 if near else 5, axis=(0, 1, 0))
        _loft(b, _TRIM, [(-.479, s*.334, 1.202, .052, .03),
                         (-.46, s*.337, 1.202, .073, .045),
                         (-.437, s*.337, 1.202, .075, .045),
                         (-.432, s*.337, 1.202, .067, .037)], n, .8,
              along_y=True, bands={2: _METAL})
        if near:
            _loft(b, _METAL, [(-.433, s*.337, 1.202, .066, .036),
                              (-.43, s*.337, 1.202, .063, .034)], 12, .82, along_y=True)
            b.rod((s*.183, -.416, 1.016), (s*.219, -.399, 1.016), .031, _TRIM, n=10)
            _tube(b, _METAL, [(s*.192, -.417, 1.014, .01), (s*.216, -.457, 1.012, .008),
                              (s*.26, -.449, 1.01, .006), (s*.319, -.428, 1.006, .006)],
                  6, axis=(0, 0, 1))


def _shoe(b, s, ankle, upper):
    """The sole, toebox, lacing and ankle share an offset and toe-out angle."""
    near = b.lod < 2
    n = 14 if near else 8

    def pt(x, y, z):
        return (s*(.122 + x - .082*y), ankle+y, _DECK+z)

    rows = [
        (0., -.068, .048, .126), (.009, -.069, .052, .132),
        (.027, -.069, .053, .132), (.052, -.067, .051, .128),
        (.068, -.051, .049, .106), (.083, -.018, .045, .074),
        (.106, -.002, .043, .051), (.114, 0, .039, .047),
    ]
    if not near:
        rows = [rows[i] for i in (0, 2, 3, 5, 7)]
    sections = []
    for h, y, w, d in rows:
        x, y, z = pt(0, y, h)
        sections.append((z, x, y, w, d))
    _loft(b, upper, sections, n, .72,
          bands={0: _TYRE, 1: _PALE, 6: _TRIM} if near else {0: _PALE})
    if near:
        _tube(b, _PALE, [(*pt(.048, -.119, .047), .004), (*pt(.05, -.063, .041), .006),
                         (*pt(.044, -.021, .067), .005), (*pt(.041, .008, .071), .004)], 5)
        for i, z in enumerate((.076, .08, .084, .091)):
            y = -.126+.017*i
            _tube(b, _PALE, [(*pt(-.028, y, z-.009), .0025), (*pt(0, y-.002, z), .0025),
                             (*pt(.028, y-.004, z-.009), .0025)], 5, axis=(0, 1, 0))


def _legs(b, trousers, alternate):
    near = b.lod < 2
    _loft(b, trousers, [(.754, 0, .207, .121, .102), (.788, 0, .212, .159, .132),
                        (.854, 0, .206, .176, .133), (.924, 0, .203, .153, .107)],
          16 if near else 8, .87)
    for s in (-1, 1):
        ankle = -.024 + (.004 if alternate else -.004)*s
        _shoe(b, s, ankle, _BAG if alternate else trousers)
        # The knee turns around a generous radius so a single trouser mesh
        # follows both the outside of the bend and the compressed inner seam.
        leg = [
            (.122, ankle, .313, .041, .045), (.122, ankle-.006, .338, .05, .051),
            (.124, ankle-.012, .352, .053, .055), (.124, ankle-.016, .366, .049, .052),
            (.128, ankle-.028, .388, .063, .063), (.13, ankle-.042, .41, .056, .054),
            (.137, ankle-.071, .504, .064, .068), (.146, ankle-.098, .597, .064, .067),
            (.153, -.144, .654, .071, .07), (.154, -.15, .693, .071, .078),
            (.155, -.145, .731, .076, .079), (.153, -.125, .763, .077, .078),
            (.151, -.089, .781, .078, .076), (.147, -.049, .791, .078, .079),
            (.137, .018, .803, .082, .087), (.117, .122, .819, .089, .095),
            (.09, .203, .84, .089, .095), (.082, .263, .843, .082, .076),
        ]
        if not near:
            leg = [leg[i] for i in (0, 2, 6, 8, 10, 12, 14, 15, 17)]
        rows = _tube(b, trousers, [(s*x, y, z, w, d) for x, y, z, w, d in leg],
                     12 if near else 8, bands={0: _TRIM},
                     folds=(2, 4, 5, 8, 9, 12, 14) if near else ())
        if near:
            _tube(b, trousers, [(*row[0 if s > 0 else 6], .002) for row in rows[3:-1]], 5)


def _arms(b, jacket, yoke, rise):
    near = b.lod < 2
    for s in (-1, 1):
        sleeve = [
            (.143, .081, 1.32+rise, .031, .047),
            (.169, .075, 1.304+rise, .056, .08),
            (.188, .07, 1.282+rise, .069, .083),
            (.196, .062, 1.243+rise, .076, .078),
            (.218, .041, 1.164, .068, .071), (.23, .024, 1.129, .069, .069),
            (.235, .018, 1.117, .063, .065), (.24, .014, 1.1, .072, .068),
            (.247, .005, 1.077, .065, .061), (.252, -.014, 1.043, .067, .063),
            (.254, -.043, 1.022, .067, .064), (.256, -.079, 1.015, .066, .063),
            (.257, -.128, 1.016, .064, .063), (.258, -.191, 1.023, .057, .055),
            (.26, -.244, 1.029, .052, .05), (.26, -.26, 1.031, .056, .055),
            (.26, -.279, 1.033, .05, .047), (.26, -.289, 1.033, .042, .041),
            (.26, -.32, 1.035, .04, .039),
        ]
        if not near:
            sleeve = [sleeve[i] for i in (0, 2, 3, 5, 8, 10, 12, 15, 18)]
        bands = {0: yoke, 1: yoke, 2: yoke, 17: yoke} if near else {0: yoke, 1: yoke, 7: yoke}
        _tube(b, jacket, [(s*x, y, z, w, d) for x, y, z, w, d in sleeve], 12 if near else 8,
              bands=bands, folds=(4, 5, 7, 8, 11, 14, 15, 16) if near else ())
        # The gloved palm arches over the grip. Fingertips curl below the
        # handle, with the opposing thumb tucked under its inboard edge.
        glove = [(-.428, s*.265, 1.011, .031, .018), (-.412, s*.266, 1.019, .044, .035),
                 (-.383, s*.268, 1.031, .047, .036), (-.357, s*.267, 1.035, .045, .032),
                 (-.327, s*.262, 1.036, .037, .029), (-.302, s*.26, 1.037, .034, .029)]
        _loft(b, _TRIM, glove, 10 if near else 6, .77, along_y=True,
              bands={2: _BAG, 3: _BAG})
        if near:
            for i, x in enumerate((.235, .255, .275, .295)):
                offset = .215*(x-.265)
                _tube(b, _TRIM, [(s*x, -.404+offset, 1.038, .011),
                                 (s*x, -.419+offset, 1.022, .0115),
                                 (s*x, -.415+offset, 1.001, .0105),
                                 (s*x, -.398+offset, .993+i*.001, .009)], 6)
            _tube(b, _TRIM, [(s*.237, -.356, 1.028, .018), (s*.223, -.376, 1.005, .016),
                             (s*.227, -.397, .993, .013)], 8)
            _tube(b, yoke, [(s*.257, -.277, 1.078, .003), (s*.259, -.249, 1.08, .004),
                            (s*.262, -.192, 1.078, .004)], 5)


def _luggage(b, rows, rise, alternate):
    """Trace straps on the jacket and continue them over the shoulders."""
    near = b.lod < 2
    n = 14 if near else 8
    if alternate:
        # Messenger bag, slung across the small of the back.
        _loft(b, _BAG, [(.888, -.037, .35, .134, .036), (.907, -.044, .352, .168, .059),
                        (1.045, -.031, .326, .174, .064), (1.104, -.021, .311, .166, .05),
                        (1.121, -.017, .305, .138, .031)], n, .48, bands={2: _TRIM})
        if near:
            _tube(b, _PALE, [(-.171, .384, 1.047, .003), (-.036, .393, 1.047, .003),
                             (.106, .384, 1.047, .003)], 5, axis=(0, 0, 1))
    else:
        _loft(b, _BAG, [(.946, 0, .346, .104, .045), (.964, 0, .351, .14, .076),
                        (1.018, 0, .347, .152, .084), (1.225, 0, .298, .148, .088),
                        (1.296, 0, .263, .131, .073), (1.327, 0, .244, .089, .042)],
              n, .65, bands={0: _TRIM})
        _loft(b, _BAG, [(.984, 0, .418, .093, .022), (1.012, 0, .428, .121, .037),
                        (1.107, 0, .404, .124, .038), (1.133, 0, .394, .107, .025)],
              n, .57, bands={2: _TRIM})
        if near:
            _tube(b, _TRIM, [(-.042, .262, 1.307, .009), (-.039, .269, 1.35, .008),
                             (0, .264, 1.363, .008), (.039, .269, 1.35, .008),
                             (.042, .262, 1.307, .009)], 6, axis=(0, 1, 0))
            _tube(b, _PALE, [(-.09, .437, 1.114, .003), (0, .44, 1.114, .004),
                             (.09, .437, 1.114, .003)], 5, axis=(0, 0, 1))
            _tube(b, _TRIM, [(-.14, .301, 1.133, .004), (-.136, .265, 1.24, .004),
                             (-.106, .253, 1.308, .004), (0, .257, 1.328, .004),
                             (.106, .253, 1.308, .004), (.136, .265, 1.24, .004),
                             (.14, .301, 1.133, .004)], 5, axis=(0, 1, 0))

    for s in ((1,) if alternate else (-1, 1)):
        # Walk down the front of the torso using the same section exponent.
        strap = [(s*.104, .269, 1.085 if alternate else 1.254, .025, .012),
                 (s*.109, .197, 1.323+rise, .026, .012),
                 (s*.121, .123, 1.36+rise, .027, .012),
                 (s*.12, .036, 1.357+rise, .027, .012),
                 (s*.116, -.001, 1.34+rise, .027, .012)]
        for z, _, y, w, d in reversed(rows):
            if z < .991 or z > 1.332+rise:
                continue
            f = (z-.99)/(.344+rise)
            u = (-.92+1.58*f) if alternate else .95-.31*f
            offset = d * (1-abs(u)**(2/.88))**(.88/2)
            strap.append((s*w*u, y-offset-.004, z, .024, .011))
        a = -1 if alternate else s
        strap.extend([(a*.179, .139, .98, .017, .009),
                      (a*.162, .243, .967, .017, .009), (a*.119, .34, .985, .017, .009)])
        _tube(b, _TRIM, strap, 8 if near else 5)


def _torso(b, jacket, yoke, rise, alternate):
    near = b.lod < 2
    # A forward lean from the pelvis, compressed fabric above the waistband,
    # a wider shoulder yoke and a gathered standing collar.
    rows = [
        (.86, 0, .206, .157, .115), (.887, 0, .201, .168, .125),
        (.902, 0, .203, .185, .138), (.921, 0, .198, .187, .14),
        (.952, 0, .177, .176, .126), (.971, 0, .181, .182, .13),
        (.997, 0, .169, .178, .122), (1.059, 0, .16, .171, .118),
        (1.147, 0, .132, .18, .133), (1.228, 0, .106, .195, .138),
        (1.266+rise, 0, .096, .205, .134), (1.312+rise, 0, .091, .214, .118),
        (1.336+rise, 0, .087, .187, .104), (1.357+rise, 0, .083, .129, .09),
        (1.364+rise, 0, .077, .087, .074),
    ]
    if not near:
        rows = [rows[i] for i in (0, 2, 6, 7, 8, 10, 11, 13, 14)]
    start = 10 if near else 5
    bands = {i: yoke for i in range(start, len(rows)-1)}
    bands[0] = yoke
    _loft(b, jacket, rows, 20 if near else 12, .88, bands=bands)
    _loft(b, yoke, [(1.321+rise, 0, .084, .104, .093), (1.348+rise, 0, .079, .112, .101),
                    (1.39+rise, 0, .066, .104, .095), (1.399+rise, 0, .066, .092, .084)],
          16 if near else 8, .87)
    _tube(b, _TRIM, [(0, .074, 1.365+rise, .071, .076),
                     (0, .048, 1.49+rise, .073, .083)], 12 if near else 8)
    _tube(b, _TRIM, [(0, y-d-.002, z, .004) for z, _, y, w, d in rows[:-2]], 5 if near else 4)
    if near:
        for s in (-1, 1):
            _tube(b, yoke, [(s*.088, .068, .923, .004), (s*.12, .077, .973, .005),
                            (s*.142, .088, 1.029, .004)], 5)
        b.rod((0, -.034, 1.274+rise), (0, -.038, 1.244+rise), .005, 'silver', n=5)
    _luggage(b, rows, rise, alternate)


def _helmet(b, shell, rise, variant):
    near = b.lod < 2
    n = 24 if near else 12
    start = len(b.v)
    # Opaque chin bar, ear coverage, padded rim and a smoked curved visor.
    # No facial geometry or personal identifiers.
    rows = [
        (1.427, .026, .088, .116), (1.437, .018, .103, .137),
        (1.449, .014, .109, .145), (1.482, .014, .116, .152),
        (1.523, .021, .123, .145), (1.579, .026, .126, .143),
        (1.627, .026, .12, .138), (1.659, .032, .106, .116),
        (1.688, .038, .077, .085), (1.704, .039, .044, .048),
        (1.709, .04, .019, .023),
    ]
    if not near:
        rows = [rows[i] for i in (0, 2, 3, 5, 6, 8, 10)]
    _loft(b, shell, [(z+rise, 0, y, w, d) for z, y, w, d in rows], n, .96, bands={0: _TRIM})
    visor = [(1.475, .119, .167, .05), (1.484, .127, .177, .047),
             (1.536, .132, .18, .013), (1.602, .13, .171, -.007),
             (1.622, .126, .16, -.017), (1.628, .123, .151, -.017)]
    if not near:
        visor = [visor[i] for i in (0, 1, 2, 4, 5)]
    rings = []
    for z, w, d, pitch in visor:
        row = []
        for i in range(n+1):
            a = 2.85*(i/n-.5)
            row.append((w*sin(a), .024-d*cos(a), z+rise+pitch*(1-cos(a))))
        rings.append(row)
    _surface(b, rings, _VISOR, bands={0: _TRIM, len(visor)-2: _TRIM})
    if near:
        for s in (-1, 1):
            b.rod((s*.118, .003, 1.565+rise), (s*.135, .003, 1.565+rise),
                  .024, _TRIM, n=14)
            b.rod((s*.132, .003, 1.565+rise), (s*.137, .003, 1.565+rise),
                  .012, 'steel', n=10)
            _tube(b, _TRIM, [(s*.042, -.091, 1.643+rise, .004),
                             (s*.045, -.067, 1.663+rise, .006),
                             (s*.041, -.034, 1.687+rise, .003)], 6)
        _loft(b, _TRIM, [(1.45+rise, 0, -.129, .018, .007),
                         (1.464+rise, 0, -.132, .029, .008),
                         (1.472+rise, 0, -.13, .032, .007)], 10, .7)
        _tube(b, _TRIM, [(-.054, .161, 1.584+rise, .004), (0, .168, 1.58+rise, .006),
                         (.054, .161, 1.584+rise, .004)], 6, axis=(0, 0, 1))

    # A little head pitch and yaw around the neck. Leave the visor, pivots
    # and vents locked together. The padded rim rises towards the nape.
    pitch, yaw = ((.061, -.035), (.095, .012), (.04, .067), (.076, -.072))[variant % 4]
    for i in range(start, len(b.v)):
        x, y, z = b.v[i]
        z += max(0., 1.51+rise-z)*.8*(y+.12)
        y, z = y-.03, z-1.54-rise
        y, z = cos(pitch)*y-sin(pitch)*z, sin(pitch)*y+cos(pitch)*z
        b.v[i] = (cos(yaw)*x-sin(yaw)*y, .03+sin(yaw)*x+cos(yaw)*y, 1.54+rise+z)


def body(b, variant=0):
    """Build the fixed components and a clothed adult commuter in the saddle."""
    paint, shell, jacket, yoke, trousers, saddle = _palette(b, variant)
    alternate = bool(variant % 2)
    rise = .021 if alternate else 0.
    _suspension(b, paint)
    _bodywork(b, paint, saddle)
    _cockpit(b, paint, alternate)
    _legs(b, trousers, alternate)
    _torso(b, jacket, yoke, rise, alternate)
    _arms(b, jacket, yoke, rise)
    _helmet(b, shell, rise, variant)
