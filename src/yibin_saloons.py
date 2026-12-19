"""Yibin saloons for Cycles, in metres, facing -Y.

Road cars keep the tyre contact coordinates used by yibin_traffic. The
three campus finishes have different roof lines on the same running gear.
All geometry, including the transparent panes, moves as one linked mesh.
"""
from math import cos, pi, radians, sin, tau

from props import _loft, _ring, _rodline
from yibin_vehicles import MPV, SUV, Body, Finish, _finish, _pane

# Illustrative parked cars. Short rear overhang, swept glass hatch and
# extended luggage roof respectively. They never enter the traffic pool.
COMPACT = Body(4.10, 1.75, 1.514, 2.55, .303, .884, -1.24, -.515, 1.25, 1.861)
LIFTBACK = Body(4.56, 1.81, 1.436, 2.76, .337, .937, -1.455, -.55, .608, 1.988)
TOURER = Body(4.64, 1.84, 1.583, 2.74, .341, .968, -1.311, -.558, 1.62, 2.11)
CROSSOVER = Body(4.48, 1.85, 1.604, 2.68, .344, .972, -1.32, -.566, 1.367, 1.98)
_TALL = CROSSOVER, MPV, SUV
_LONG_ROOF = TOURER, MPV, SUV, CROSSOVER

# Keep the ring road's white EV, graphite and silver cars in their original order.
_CAMPUS = Body(4.62, 1.826, 1.464, 2.77, .325, .901, -1.26, -.49, .89, 1.67)
_ROAD = (
    Finish(_CAMPUS._replace(cowl=-1.39, header=-.57, roof_end=.70, sill=1.91),
           'e2e3e1', '869ba0', electric=True),
    Finish(_CAMPUS, '39414b', 'a6babb'),
    Finish(_CAMPUS._replace(height=1.495, header=-.53, roof_end=1.00, sill=1.77),
           'c5c9ce', '93a7a8'),
)


def _grid(b, rows, material, reverse=False):
    """Connected quads keep reflections continuous across material boundaries."""
    n = len(rows[0])
    faces, materials = [], []
    for j in range(len(rows)-1):
        for i in range(n-1):
            k = n*j+i
            face = (k, k+1, k+1+n, k+n)
            faces.append(face[::-1] if reverse else face)
            materials.append(material(j, i))
    b.mesh([p for row in rows for p in row], faces, materials[0])
    b.indices[-len(faces):] = [b.slots.setdefault(m, len(b.slots)) for m in materials]


def _wheel(b, side, x, y, car, count, alloy):
    # Revolve the tread, sidewall and bead about the physical axle. A sample
    # at six o'clock at the tread centre keeps the lowest vertex at z=0.
    profile = [(-.090, .63), (-.104, .83), (-.094, .967), (-.071, .997),
               (0., 1.), (.070, .997), (.094, .968), (.106, .856),
               (.104, .74), (.099, .657), (.084, .63)]
    n = 24
    r = car.radius
    aero = car is LIFTBACK
    angles = [tau*j/n for j in range(n)]
    loaded = car in _TALL or aero
    if loaded:
        # Static deflection gives a flat tread contact about 10 by 14 cm.
        # The additional two sections lie either side of six o'clock.
        angles = sorted([*angles, 1.5*pi-.15, 1.5*pi+.15])

    def point(offset, radius, angle):
        z = r+r*radius*sin(angle)
        return x+side*offset, y+r*radius*cos(angle), max(0., z-.006) if loaded else z

    verts = [point(u, rad, angle) for angle in angles for u, rad in profile]
    m = len(profile)
    faces = []
    for j in range(len(angles)):
        for i in range(m):
            a, c = j*m+i, ((j+1)%len(angles))*m+i
            step = (i+1)%m-i
            faces.append((a, c, c+step, a+step)[::side])
    b.mesh(verts, faces, 'rubber')
    hub = point(.096, 0., 0.)
    if car in (CROSSOVER, LIFTBACK):
        # Seat the rotor inside the barrel. Leave depth between the worn
        # steel and the cast face so the spokes can shade the disc.
        steel = b.define('yb_parked_rotor', '#575958', .46, .79)
        b.rod(point(-.094, 0., 0.), point(-.009, 0., 0.), .65*r, 'black', n=n)
        b.rod(point(-.01, 0., 0.), point(.018, 0., 0.), .47*r, steel, n=n)
        b.rod(point(.017, 0., 0.), point(.08, 0., 0.), .23*r, 'black', n=16)
    else:
        b.rod(point(-.094, 0., 0.), point(.063, 0., 0.), .65*r, 'black', n=n)
        b.rod(point(.062, 0., 0.), point(.072, 0., 0.), .49*r, 'steel', n=16)
    _ring(b, hub, .637*r, .014, alloy, n, 5)
    # Slightly twisted cast spokes with a recessed brake disc behind them.
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    faces.extend((j, (j+1)%4, 4+(j+1)%4, 4+j) for j in range(4))
    root = {9: .312, 10: .28}.get(count, .40)
    leading, trailing = (.473, -.286) if aero else (.18, .007)
    for i in range(count):
        angle = tau*i/count
        spokes = [point(.102, .117, angle-root), point(.102, .117, angle+root),
                  point(.092, .641, angle+leading), point(.092, .641, angle+trailing)]
        back = [(a-.029*side, c, d) for a, c, d in spokes]
        b.mesh(spokes+back, [f[::side] for f in faces], alloy)
        if aero:
            b.face([point(.104, .17, angle+.095), point(.104, .17, angle+.39),
                    point(.095, .62, angle+.45), point(.095, .62, angle+.31)][::-side], 'silver')
    b.rod(point(.071, 0., 0.), point(.111, 0., 0.), .178*r, alloy, n=12, r2=.145*r)
    b.rod(point(.110, 0., 0.), point(.114, 0., 0.), .084*r, 'steel', n=10)
    if car in (CROSSOVER, LIFTBACK):
        for j in range(5):
            b.rod(point(.108, .119, tau*j/5), point(.114, .119, tau*j/5),
                  .008, 'black', n=6)


def _underbody(b, car, axles, track, trim, *, steer=False):
    """Fit a battery case or sump guard above the original tyre plane."""
    a, r = car.wheelbase/2, car.radius
    if car is LIFTBACK:
        b.box((0., 0., .149), (1.445, 2*(a-r-.05), .064), trim)
    else:
        b.box((0., -a, .156), (.94 if steer else 1.186, .83, .052), trim)
    for s in (-1, 1):
        x = s*track/2
        for y in axles:
            # Lower wishbone from the subframe to the inboard knuckle.
            inset = (.195 if y < 0 else .148) if steer else .07
            for delta in (-.194, .194):
                b.rod((x*.56, y+delta, .183), (x-s*inset, y, .15), .031, trim)
            if car is CROSSOVER:
                # A flexible flap hung from the trailing edge of the arch.
                top = y+r+.048
                _loft(b, [[(x+s*u, top+v, z) for u, z in
                           ((-.105, .113), (-.105, .244), (.077, .244), (.071, .113))][::s]
                          for v in (0., .018)], 'rubber')


def _body(b, f, axles, track, paint, trim, *, fixed_wheels=True):
    car = f.body
    w, d, z, r = car.width/2, car.length/2, car.belt, car.radius
    # Offset the lower edge over each arch while holding the shoulder line
    # independent of the wheel opening. Round both bumpers in plan and section.
    spans = [(-d, .52, .266, z-.198), (-d+.016, .707, .227, z-.174),
             (-d+.052, .844, .196, z-.150), (-d+.113, .925, .184, z-.137),
             (-d+.212, .971, .181, z-.126)]
    for axle in axles:
        if axle > 0:
            spans += [(y, .998, .177, z+.026*y) for y in (-.59, .13, .69)]
        for i in range(13):
            angle = pi*i/12
            y = axle-(r+.051)*cos(angle)
            low = .177 if i in (0, 12) else r+(r+.043)*sin(angle)
            spans.append((y, 1., low, z+.026*y+.112*min(0., y-car.cowl)))
    spans += [(d-.224, .985, .181, z+.051), (d-.113, .947, .204, z+.043),
              (d-.049, .863, .230, z+.028), (d-.014, .721, .250, z-.008),
              (d, .54, .290, z-.039)]
    rings = []
    for y, width, low, h in spans:
        x = -w*width
        # Roll the apron under the bumper and the bonnet over its leading
        # edge. Fade this shaping out well before reaching the wheel arches.
        roll = max(0., 1.-(d-abs(y))/.41) * (1. if y > 0 else -1.)
        half = [(.793*x, y-.125*roll, low), (.923*x, y-.073*roll, low+.012),
                (.979*x, y-.022*roll, low+.041), (.996*x, y, .64*low+.36*(h-.062)),
                (x, y, h-.084), (.992*x, y-.004*roll, h-.055),
                (.966*x, y-.014*roll, h-.035), (.903*x, y-.028*roll, h-.018),
                (.79*x, y-.043*roll, h-.012), (.69*x, y-.063*roll, h-.004),
                (.45*x, y-.078*roll, h)]
        rings.append(half+[(-x0, y0, z0) for x0, y0, z0 in reversed(half)])
    # Both ends are curved surfaces. Bridge matched points along each
    # contour so the front and rear caps also carry smooth normals.
    n = len(rings[0])
    faces = []
    for j in range(len(rings)-1):
        for i in range(n):
            a, c = j*n+i, j*n+(i+1)%n
            faces.append((a, c, c+n, a+n))
    for i in range(n//2-1):
        face = (i, n-1-i, n-2-i, i+1)
        faces.append(face)
        faces.append(tuple(n*(len(rings)-1)+k for k in reversed(face)))
    b.mesh([point for ring in rings for point in ring], faces, paint)
    if fixed_wheels:
        b.box((0., 0., .366), (1.37*w, 2*d-.46, .419), 'rubber')
    else:
        from car_detail import floorpan
        floorpan(b, car, axles)
    if car in (CROSSOVER, LIFTBACK):
        _underbody(b, car, axles, track, trim, steer=not fixed_wheels)
    colour = {LIFTBACK: '424853', CROSSOVER: 'b9bec3', MPV: '9da2a6'}.get(car, 'b3b9be')
    alloy = _finish(b, colour, .227, .84, .25)
    count = 5 if f.electric else 8 if f.colour in ('c5c9ce', 'afb5b9') else 6
    count = {COMPACT: 9, CROSSOVER: 7, MPV: 10}.get(car, count)
    for s in (-1, 1):
        if fixed_wheels:
            for axle in axles:
                _wheel(b, s, s*track/2, axle, car, count, alloy)
        b.box((s*.97*w, sum(axles)/2, .21), (.059, car.wheelbase-2*r-.13, .064),
              paint if car is COMPACT else trim)
        if not fixed_wheels and b.lod == 2:
            from car_detail import arches
            arches(b, s, car, axles, trim, trim if car in (TOURER, SUV, CROSSOVER) else paint)
        elif car in (TOURER, SUV, CROSSOVER):
            for axle in axles:
                arch = [(s*w, axle-(r+.063)*cos(pi*i/12), r+(r+.053)*sin(pi*i/12))
                        for i in range(13)]
                _rodline(b, [(*arch[0][:2], .219), *arch, (*arch[-1][:2], .219)], .023, trim)
            b.box((s*w, 0., .258), (.012, car.wheelbase-2*r-.178, .021), 'silver')
        if car is MPV:
            # Sliding door guide and inset running board.
            b.box((s*w, 1.37, z-.144), (.011, 1.266, .023), trim)
            b.box((s*.99*w, 0., .217), (.038, 2.17, .047), 'steel')
        if not fixed_wheels:
            from car_detail import web_doors
            web_doors(b, s, car, axles, paint, trim)
            continue
        leading = car.cowl+.33
        for y in (leading, .13, axles[1]-r-.082):
            _rodline(b, [(s*.992*w, y-.046, .23), (s*.998*w, y-.02, .45),
                         (s*1.001*w, y, z+.026*y-.084),
                         (s*.975*w, y, z+.026*y-.037)], .004, 'frame', 4)
        for y in (-.019, axles[1]-r-.183):
            h = z+.026*y-.106
            b.sphere((s*w, y, h-.009), (.012, .09, .027), 'frame', n=8, rings=4)
            b.sphere((s*(w+.011), y, h), (.018, .091, .021),
                     paint if f.electric else alloy, n=8, rings=4)


def _glasshouse(b, f, paint, trim, *, moving=False):
    if moving:
        import car_detail
    car = f.body
    w, h, z = car.width/2, car.height, car.belt
    c, p, q, v = car.cowl, car.header, car.roof_end, car.sill
    t = {COMPACT: .814, LIFTBACK: .746, TOURER: .828, CROSSOVER: .781,
         SUV: .814, MPV: .847}.get(car, .759 if f.electric else .775)
    # A separate laminate keeps the specular response of the moving cars
    # unchanged. Broaden the reflection on the taller, steeper windscreen.
    front = _pane(b, 'bececf', .114) if car in _TALL else _pane(b, 'd5e6e5', .057)
    tint = f.glass if f in _ROAD else '8b9ea3' if f.electric else 'a3b6b8'
    if car in _TALL:
        tint = {MPV: '77888e', CROSSOVER: 'a5bfba'}.get(car, '8b9da0')
    elif car is TOURER:
        tint = '738488'
    elif car is COMPACT:
        tint = 'bfd0cb'
    rear = _pane(b, tint, .062)
    skylight = _pane(b, '49545b', .045) if f.electric else paint
    # Longitudinal position, semi-width, crown height and sweep at the sides.
    # The edge of this surface is also the exact top edge of each side pane.
    rows = [
        (c-.046, .905, z+.026*c-.006, .142),
        (c, .904, z+.026*c+.027, .14),
        (c+.25*(p-c), max(.869, t+.04), .698*z+.302*h, .117),
        (c+.60*(p-c), max(.820, t+.028), .36*z+.64*h, .089),
        (p, t+.011, h-.080, .046),
        (p+.041, t+.005, h-.065, .038),
        (p+.149, t, h-.032, .019),
        (.067, t-.004, h, 0.),
        (.191, t-.004, h, 0.),
        (q-.153, t, h-.023, -.013),
        (q, t+.014, h-.063, -.032),
        (q+.048, t+.022, h-.082, -.039),
        (q+.41*(v-q), max(.823, t+.037), .365*z+.635*h+.052, -.07),
        (q+.76*(v-q), max(.866, t+.046), .72*z+.28*h+.088, -.095),
        (v, .905, z+.026*v+.038, -.127),
        (v+.061, .903, z+.026*v-.002, -.14),
    ]
    if car is LIFTBACK:
        # Keep the slope continuous through the panoramic roof and rear
        # screen. A notchback's short header would leave a second crown.
        drop = h-rows[-2][2]
        for i in range(9, len(rows)-2):
            y, width, _, sweep = rows[i]
            fraction = (y-rows[8][0])/(v-rows[8][0])
            rows[i] = y, width, h-drop*fraction*(.25+.75*fraction), sweep
    u = (-1., -.914, -.881, -.796, -.54, -.29, 0., .29, .54, .796, .881, .914, 1.)
    subdivisions = 3 if moving and not b.lod else 1
    columns = [x+(y-x)*j/subdivisions for x, y in zip(u, u[1:])
               for j in range(subdivisions)] + [u[-1]]
    skin = [[(w*a*x, y+sweep*x*x, k-.046*x*x) for x in columns]
            for y, a, k, sweep in rows]

    def finish(j, i):
        i //= subdivisions
        edge = min(i, len(u)-2-i)
        if edge == 0:
            return paint
        if car is LIFTBACK and 5 <= j <= 9:
            return trim if edge == 1 else skylight
        if 5 <= j <= 9:
            return skylight if 6 <= j <= 8 and edge >= 3 else paint
        if edge == 1 or j in (0, 4, 10, 14):
            return trim
        return front if j < 4 else rear

    _grid(b, skin, finish)
    if moving:
        car_detail.wipers(b, skin, trim)
    elif car in (CROSSOVER, LIFTBACK):
        # Follow the actual rake and sweep of the lower laminate. Keep
        # the two blades staggered where they overlap in the centre.
        for start, height in ((2, .34), (6, .135)):
            blade = []
            for i in range(start, start+5):
                x, y, k = [lo+height*(hi-lo) for lo, hi in zip(skin[1][i], skin[2][i])]
                blade.append((x, y-.008, k+.008))
            _rodline(b, blade, .009, trim)
            x, y, k = skin[1][start+3]
            b.rod((x, y-.009, k+.006), blade[2], .012, trim, r2=.008)
    for s in (-1, 1):
        top = [row[0] if s < 0 else row[-1] for row in skin]
        if car in _LONG_ROOF:
            # Extra quarter light over the luggage compartment. Subdivide
            # the roof edge without changing its curvature.
            start, end = top[8:10]
            fractions = (.538, .598) if car is MPV else (.615, .697)
            top[9:9] = [tuple(x+u*(y-x) for x, y in zip(start, end)) for u in fractions]
        bottom = [(s*.926*w, y, z+.026*y-.061) for x, y, k in top]
        if car is LIFTBACK:
            x, y, k = bottom[12]
            bottom[12] = x, y+.235, k+.026*.235
        # Round the side panes outward and form flush B pillars between panes.
        side = [[(x+(a-x)*v+s*.047*v*(1-v), y+(u-y)*v, k+(h-k)*v)
                 for (x, y, k), (a, u, h) in zip(bottom, top)]
                for v in (0., .088, .52, .922, 1.)]

        def window(j, i):
            if car in _TALL and i < 2:
                return trim
            if i < 2 or i >= len(top)-3 or (car is LIFTBACK and i >= 12):
                return paint
            if i == 7 or j in (0, 3) or (car in _LONG_ROOF and i == 9):
                return trim
            return front if i < 7 else rear

        _grid(b, side, window, s < 0)
        if moving:
            car_detail.surround(b, s, top, bottom, paint, trim,
                                not f.electric and car is not COMPACT)
        else:
            if car in _TALL:
                _rodline(b, top[1:3], .023, trim)
            _rodline(b, top[2 if car in _TALL else 1:-1], .023, paint)
            _rodline(b, [(x, y, k+.045) for x, y, k in bottom[1:-1]], .01,
                     trim if f.electric or car is COMPACT else 'silver', n=5)
        if car in (TOURER, SUV):
            x = s*.88*t*w
            rail = h+(.03 if car is SUV else .024)
            _rodline(b, [(x, p+.06, h-.104), (x, p+.26, rail),
                         (x, q-.31, rail), (x, q-.102, h-.082)], .021, 'silver')
            for u in (p+.26, .49, q-.31):
                b.box((x, u, h-.019), (.054, .134, .075), trim)
        y = c+.469
        if moving and not b.lod:
            car_detail.mirror(b, s, w, y, z, car not in _TALL,
                              trim if car is LIFTBACK else paint, trim)
            continue
        b.rod((s*w*.88, y, z+.019), (s*w*1.06, y, z+.107), .033, trim)
        mirror = 1.05*w if car in _TALL else 1.057*w
        b.sphere((s*mirror, y, z+.127), (.093 if car in _TALL else .108, .088, .068),
                 trim if car is LIFTBACK else paint, n=12)
        b.sphere((s*mirror, y+.052, z+.126), (.092, .048, .053), trim, n=10)
        b.sphere((s*mirror, y+.081, z+.126), (.082, .023, .046), 'silver', n=10)

    if car is COMPACT or car in _LONG_ROOF:
        # A short overhang shades the top of the rear screen. Recess the
        # third stop light into its trailing edge.
        lip = []
        for y, width, k in ((q-.141, t-.02, h-.027), (q+.109, t+.017, h-.044),
                            (q+.175, t-.014, h-.063)):
            a = width*w
            lip.append([(-a, y, k-.068), (-a, y, k-.044), (-a*.62, y, k-.012),
                        (0., y, k), (a*.62, y, k-.012), (a, y, k-.044), (a, y, k-.068)])
        _loft(b, lip, paint)
        b.box((0., q+.174, h-.094), (.42, .007, .024), 'red')

    if moving:
        from car_cabin import cabin
        cabin(b, f, trim, skin, car is COMPACT or car in _LONG_ROOF)
        return
    # Leave the seat backs visible through the glass, with a dark shelf below.
    _loft(b, [[(-.87*w, y, z-.084), (-.87*w, y, z+.026*y+.018),
               (.87*w, y, z+.026*y+.018), (.87*w, y, z-.084)]
              for y in (c+.088, v-.112)], trim)
    fabric = b.define('yb_seat_sand', '#79695d', .86) if f.electric else 'black'
    second = 1.031 if car is COMPACT or car in _LONG_ROOF else q+.099
    seats = (p+.47, .533, 1.493) if car is MPV else (p+.47, second)
    for y in seats:
        for s in (-1, 1):
            x = .438*w*s
            b.sphere((x, y, z+.08), (.221, .104, .154), fabric, n=10, rings=5)
            b.sphere((x, y+.043, z+.263), (.119, .073, .102), fabric, n=10, rings=5)
    b.box((0., c+.34, z+.034), (1.54*w, .29, .066), trim)
    b.box((0., p+.072, h-.153), (.228, .048, .064), trim)


def _plate(b, end, d, h, electric, plate, trim, clear):
    b.box((0., end*(d+.010), h), (.469, .045, .158), trim)
    b.box((0., end*(d+.035), h), (.441, .009, .133), plate)
    if clear is None:
        return
    # Broken strokes suggest type at road distance. No real registration.
    bars = ((0, .035, .032, .009), (0, 0, .032, .009), (0, -.035, .032, .009),
            (-.016, .017, .009, .035), (.016, .017, .009, .035),
            (-.016, -.017, .009, .035), (.016, -.017, .009, .035))
    marks = ('3456', '01235', '046', '01346', '013456', '01456', '12356', '026')
    n = 8 if electric else 7
    for i, strokes in enumerate(marks[:n]):
        for bar in strokes:
            dx, dz, width, height = bars[int(bar)]
            x = -end*(.40*((i+.5)/n-.5) + dx)
            b.face([(x+a*width, end*(d+.041), h+dz+c*height)
                    for a, c in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))][::-end],
                   trim if electric else clear)


def _lamps(b, f, trim, parked, *, sample=None):
    car = f.body
    w, d, z = car.width/2, car.length/2, car.belt
    ruby = _finish(b, 'ab1121', .158, .23, .77)
    red = _finish(b, 'ed3236', .145, .21, .81)
    lens = _finish(b, '92a3ae', .142, .75, .63)
    clear = _finish(b, 'edeef1', .17, .38, .61)
    plate = b.define('yb_plate_green', '#80bd84', .30) if f.electric else b.define(
        'yb_plate_blue', '#1b4f95', .33)
    # Width, inset from the bumper, lens centre height and lens depth.
    nose = [(.43, -.008, -.278, .081), (.526, -.012, -.267, .091),
            (.701, .003, -.249, .091), (.82, .033, -.226, .089),
            (.905, .092, -.196, .077), (.959, .189, -.168, .040)]
    tail = [(.40, -.009, -.136, .061), (.531, -.012, -.131, .100),
            (.710, .001, -.118, .124), (.849, .032, -.108, .124),
            (.939, .097, -.097, .090), (.979, .209, -.093, .032)]
    if car is COMPACT:
        # Teardrop headlamps and deeper corner clusters on the short hatch.
        nose = [(.481, -.008, -.296, .052), (.561, -.009, -.282, .122),
                (.701, .003, -.264, .153), (.82, .033, -.248, .145),
                (.905, .092, -.209, .101), (.955, .187, -.163, .021)]
        tail = [(.605, -.009, -.155, .117), (.71, .001, -.145, .221),
                (.849, .032, -.143, .237), (.939, .097, -.124, .176),
                (.979, .209, -.101, .052)]
    elif car is LIFTBACK:
        # Slender upper light guides wrap past the bonnet shut line.
        nose = [(x, y, k+.018, depth*.56) for x, y, k, depth in nose]
        tail = [(x, y, k, depth*.62) for x, y, k, depth in tail]
    elif car is CROSSOVER:
        nose = [(.449, -.009, -.278, .052), (.526, -.012, -.269, .112),
                (.701, .003, -.264, .128), (.82, .033, -.244, .136),
                (.905, .084, -.213, .101), (.969, .185, -.166, .04)]
    elif car in (TOURER, SUV, MPV):
        nose = [(.508, -.009, -.291, .126), (.701, .003, -.282, .147),
                (.82, .033, -.269, .143), (.905, .084, -.254, .137),
                (.969, .185, -.209, .061)]
        tail = [(.37, -.009, -.128, .051), (.531, -.012, -.128, .064),
                (.71, .001, -.135, .071), (.801, .021, -.172, .188),
                (.939, .097, -.166, .218), (.979, .209, -.122, .072)]
    for end, path in ((-1, nose), (1, tail)):
        def layer(j, i):
            if j in (0, 4):
                return trim
            if end < 0:
                if sample:
                    return clear if j == 3 else trim
                if car in (TOURER, SUV):
                    return clear if j in (1, 3) else lens
                return clear if j == 3 else trim if j == 1 else lens
            return red if j == 3 else clear if j == 1 and i in (1, 2) else ruby

        for s in (-1, 1):
            rows = [[(s*w*x, end*(d-inset-bow), z+height+u*depth)
                     for x, inset, height, depth in path]
                    for u, bow in ((-.55, 0.), (-.49, -.003), (-.27, -.009),
                                   (.19, -.01), (.47, -.006), (.53, 0.))]
            _grid(b, rows, layer, s == end)
            for j in (0, -1):
                edge = rows[j]
                inner = [(x*.997, y-end*.044, h+(.022 if j == 0 else -.022))
                         for x, y, h in edge]
                _grid(b, [edge, inner], lambda j, i: trim, (s == end) != (j == 0))
            if sample and end < 0:
                from car_detail import web_optics
                web_optics(b, s, f, path, trim, clear, lens)
            elif b.lod == 2 and end < 0:
                # The web model substitutes two shallow bezels for the
                # optical assembly and transmissive covers used by Cycles.
                for x, inset, height, depth in path[1:3]:
                    r = min(.035, depth*.234)
                    p = s*w*x, -d+inset-.005, z+height-.067*depth
                    q = p[0], p[1]-.006, p[2]
                    b.rod(p, q, r, 'silver', n=10)
                    b.rod(q, (q[0], q[1]-.0015, q[2]), r*.68, trim, n=10)
            # Low outboard reflectors at the rear and recessed front vents.
            path2 = ((.565, -.007, .404), (.694, .003, .412), (.824, .034, .43),
                     (.90, .083, .443))
            if end < 0 and car is LIFTBACK:
                path2 = ((.675, .002, .481), (.766, .022, .489), (.824, .034, .50),
                         (.90, .083, .537))
            depth = .168 if car is LIFTBACK and end < 0 else .083
            rows = [[(s*w*x, end*(d-inset+.007), h+delta)
                     for x, inset, h in path2] for delta in (-depth, -.025, .002)]
            _grid(b, rows, lambda j, i: ruby if j and end > 0 else trim, s == end)
        # Leave the plate face blank on parked cars, including close-ups.
        mount = d-.016 if car in _TALL else d
        if sample:
            from car_marks import plate as sample_plate
            sample_plate(b, end, mount, .441 if end < 0 else .577, f.electric, sample, trim)
        else:
            _plate(b, end, mount, .441 if end < 0 else .577, f.electric, plate,
                   trim, None if parked else clear)
        b.box((0., end*(d-.015), .328), (1.07*w, .051, .085), trim)
        b.box((0., end*(d+.011), .334), (.997*w, .006, .012), 'steel')
    if f.electric:
        b.box((0., d+.006, z-.127), (.844*w, .018, .032), ruby)
        b.box((0., d+.016, z-.116), (.832*w, .006, .012), red)
    elif car is CROSSOVER:
        # Taper the intake into the shoulders of the nose. Carry the
        # slats around the curved face and under its bright upper lip.
        sections = ((.309, .528), (.43, .576), (.463, .666), (.443, .716))
        columns = [i/8 for i in range(-8, 9)]
        grille = [[(u*width*w, -d-.011+.009*u*u, h+.018*u*u)
                   for u in columns] for width, h in sections]
        _grid(b, grille, lambda j, i: trim)
        for strip in list(zip(*grille))[1:-1]:
            _rodline(b, strip, .007, 'steel', n=5)
        _rodline(b, grille[-1], .011, 'silver')
        for edge in (0, -1):
            _rodline(b, [row[edge] for row in grille], .012, 'steel')
        b.sphere((0., -d-.015, .645), (.059, .010, .04), 'silver', n=12, rings=4)
    elif car in (TOURER, SUV):
        b.box((0., -d, z-.376), (.999*w, .037, .295), trim)
        for j in range(-7, 8):
            b.box((.055*j, -d-.019, z-.376), (.012, .011, .268), 'steel')
        b.box((0., -d-.019, z-.238), (.966*w, .011, .017), 'silver')
    elif car is MPV:
        b.box((0., -d, z-.392), (.995*w, .025, .358), trim)
        for j in range(5):
            b.box((0., -d-.016, z-.23-.048*j), (.966*w, .008, .016), 'steel')
    else:
        b.box((0., -d, z-.353), (.85*w, .037, .221), trim)
        for j in range(3):
            b.box((0., -d-.021, z-.265-.045*j), (.829*w, .008, .011), 'steel')
        b.box((0., d+.007, z-.119), (.881*w, .016, .017), 'silver')
    badge = .006 if sample else {CROSSOVER: .015, SUV: .016, MPV: .006}.get(car, .022)
    b.sphere((0., d+badge, z-.15), (.051, .018, .031), 'silver', n=10, rings=4)


def saloon_mesh(name, f, collection, campus=False, parked=False):
    import bpy
    from campuskit import Kit

    car = f.body
    axles = (-1.395, 1.375) if campus else (-car.wheelbase/2, car.wheelbase/2)
    track = 1.58 if campus else car.width-.218
    b = Kit(name, collection, lod=1, uv=False)
    paint = _finish(b, f.colour, .237 if f.electric else .266, .19 if f.electric else .41, .73)
    trim = b.define('yb_car_trim', '#15181a', .374)
    _body(b, f, axles, track, paint, trim)
    _glasshouse(b, f, paint, trim)
    _lamps(b, f, trim, parked)
    template = b.flush()
    mesh = template.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(43))
    mesh.update()
    bpy.data.objects.remove(template, do_unlink=True)
    return mesh


def install_road(scene, plan):
    """Replace linked road meshes before animate() adds and routes traffic."""
    meshes = {}
    for i, (kind, _, _, z, _, _, level, seed) in enumerate(plan['props']):
        if kind != 'car' or z >= .13 or level >= 2:
            continue
        obj = scene.objects[f'car · {i:04d}']
        model = seed % len(_ROAD)
        if model not in meshes:
            meshes[model] = saloon_mesh('环路轿车 · '+str(model), _ROAD[model],
                                        obj.users_collection[0], campus=True)
        obj.data = meshes[model]
