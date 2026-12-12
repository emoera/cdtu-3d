"""Yibin saloons for Cycles, in metres, facing -Y.

Road cars keep the tyre contact coordinates used by yibin_traffic. The
three campus finishes have different roof lines on the same running gear.
All geometry, including the transparent panes, moves as one linked mesh.
"""
from math import cos, pi, radians, sin, tau

from props import _loft, _ring, _rodline
from yibin_vehicles import Body, Finish, _finish, _pane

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


def _wheel(b, side, x, y, r, count, alloy):
    # Revolve the tread, sidewall and bead about the physical axle. A sample
    # at six o'clock at the tread centre keeps the lowest vertex at z=0.
    profile = [(-.090, .63), (-.104, .83), (-.094, .967), (-.071, .997),
               (0., 1.), (.070, .997), (.094, .968), (.106, .856),
               (.104, .74), (.099, .657), (.084, .63)]
    n = 24

    def point(offset, radius, angle):
        return x+side*offset, y+r*radius*cos(angle), r+r*radius*sin(angle)

    verts = [point(u, rad, tau*j/n) for j in range(n) for u, rad in profile]
    m = len(profile)
    faces = []
    for j in range(n):
        for i in range(m):
            a, c = j*m+i, ((j+1)%n)*m+i
            step = (i+1)%m-i
            faces.append((a, c, c+step, a+step)[::side])
    b.mesh(verts, faces, 'rubber')
    hub = point(.096, 0., 0.)
    b.rod(point(-.094, 0., 0.), point(.063, 0., 0.), .65*r, 'black', n=n)
    b.rod(point(.062, 0., 0.), point(.072, 0., 0.), .49*r, 'steel', n=16)
    _ring(b, hub, .637*r, .014, alloy, n, 5)
    # Slightly twisted cast spokes with a recessed brake disc behind them.
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    faces.extend((j, (j+1)%4, 4+(j+1)%4, 4+j) for j in range(4))
    for i in range(count):
        angle = tau*i/count
        spokes = [point(.102, .117, angle-.40), point(.102, .117, angle+.40),
                  point(.092, .641, angle+.18), point(.092, .641, angle+.007)]
        back = [(a-.029*side, c, d) for a, c, d in spokes]
        b.mesh(spokes+back, [f[::side] for f in faces], alloy)
    b.rod(point(.071, 0., 0.), point(.111, 0., 0.), .178*r, alloy, n=12, r2=.145*r)
    b.rod(point(.110, 0., 0.), point(.114, 0., 0.), .084*r, 'steel', n=10)


def _body(b, f, axles, track, paint, trim):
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
    b.box((0., 0., .366), (1.37*w, 2*d-.46, .419), 'rubber')
    alloy = _finish(b, 'b3b9be', .227, .84, .25)
    count = 5 if f.electric else 8 if f.colour in ('c5c9ce', 'afb5b9') else 6
    for s in (-1, 1):
        for axle in axles:
            _wheel(b, s, s*track/2, axle, r, count, alloy)
        b.box((s*.97*w, sum(axles)/2, .21), (.059, car.wheelbase-2*r-.13, .064), trim)
        for y in (car.cowl+.33, .13, axles[1]-r-.082):
            _rodline(b, [(s*.992*w, y-.046, .23), (s*.998*w, y-.02, .45),
                         (s*1.001*w, y, z+.026*y-.084),
                         (s*.975*w, y, z+.026*y-.037)], .004, 'frame', 4)
        for y in (-.019, axles[1]-r-.183):
            h = z+.026*y-.106
            b.sphere((s*w, y, h-.009), (.012, .09, .027), 'frame', n=8, rings=4)
            b.sphere((s*(w+.011), y, h), (.018, .091, .021),
                     paint if f.electric else alloy, n=8, rings=4)


def _glasshouse(b, f, paint, trim):
    car = f.body
    w, h, z = car.width/2, car.height, car.belt
    c, p, q, v = car.cowl, car.header, car.roof_end, car.sill
    t = .759 if f.electric else .775
    front = _pane(b, 'd5e6e5', .057)
    tint = f.glass if f in _ROAD else '8b9ea3' if f.electric else 'a3b6b8'
    rear = _pane(b, tint, .062)
    skylight = _pane(b, '49545b', .045) if f.electric else paint
    # Longitudinal position, semi-width, crown height and sweep at the sides.
    # The edge of this surface is also the exact top edge of each side pane.
    rows = [
        (c-.046, .905, z+.026*c-.006, .142),
        (c, .904, z+.026*c+.027, .14),
        (c+.25*(p-c), .869, .698*z+.302*h, .117),
        (c+.60*(p-c), .820, .36*z+.64*h, .089),
        (p, t+.011, h-.080, .046),
        (p+.041, t+.005, h-.065, .038),
        (p+.149, t, h-.032, .019),
        (.067, t-.004, h, 0.),
        (.191, t-.004, h, 0.),
        (q-.153, t, h-.023, -.013),
        (q, t+.014, h-.063, -.032),
        (q+.048, t+.022, h-.082, -.039),
        (q+.41*(v-q), .823, .365*z+.635*h+.052, -.07),
        (q+.76*(v-q), .866, .72*z+.28*h+.088, -.095),
        (v, .905, z+.026*v+.038, -.127),
        (v+.061, .903, z+.026*v-.002, -.14),
    ]
    u = (-1., -.914, -.881, -.796, -.54, -.29, 0., .29, .54, .796, .881, .914, 1.)
    skin = [[(w*a*x, y+sweep*x*x, k-.046*x*x) for x in u]
            for y, a, k, sweep in rows]

    def finish(j, i):
        edge = min(i, len(u)-2-i)
        if edge == 0:
            return paint
        if 5 <= j <= 9:
            return skylight if 6 <= j <= 8 and edge >= 3 else paint
        if edge == 1 or j in (0, 4, 10, 14):
            return trim
        return front if j < 4 else rear

    _grid(b, skin, finish)
    for s in (-1, 1):
        top = [row[0] if s < 0 else row[-1] for row in skin]
        bottom = [(s*.926*w, y, z+.026*y-.061) for x, y, k in top]
        # Round the side panes outward and form flush B pillars between panes.
        side = [[(x+(a-x)*v+s*.047*v*(1-v), y, k+(h-k)*v)
                 for (x, y, k), (a, _, h) in zip(bottom, top)]
                for v in (0., .088, .52, .922, 1.)]

        def window(j, i):
            if i in (0, 1, 13, 14):
                return paint
            if i == 7 or j in (0, 3):
                return trim
            return front if i < 7 else rear

        _grid(b, side, window, s < 0)
        _rodline(b, top[1:-1], .023, paint)
        _rodline(b, [(x, y, k+.045) for x, y, k in bottom[1:-1]], .01,
                 trim if f.electric else 'silver', n=5)
        y = c+.469
        b.rod((s*w*.88, y, z+.019), (s*w*1.06, y, z+.107), .033, trim)
        b.sphere((s*w*1.057, y, z+.127), (.108, .088, .068), paint, n=12)
        b.sphere((s*w*1.057, y+.052, z+.126), (.092, .048, .053), trim, n=10)
        b.sphere((s*w*1.057, y+.081, z+.126), (.082, .023, .046), 'silver', n=10)

    # Leave the seat backs visible through the glass, with a dark shelf below.
    _loft(b, [[(-.87*w, y, z-.084), (-.87*w, y, z+.026*y+.018),
               (.87*w, y, z+.026*y+.018), (.87*w, y, z-.084)]
              for y in (c+.088, v-.112)], trim)
    fabric = b.define('yb_seat_sand', '#79695d', .86) if f.electric else 'black'
    for y in (p+.47, q+.099):
        for s in (-1, 1):
            x = .438*w*s
            b.sphere((x, y, z+.08), (.221, .104, .154), fabric, n=10, rings=5)
            b.sphere((x, y+.043, z+.263), (.119, .073, .102), fabric, n=10, rings=5)
    b.box((0., c+.34, z+.034), (1.54*w, .29, .066), trim)
    b.box((0., p+.072, h-.153), (.228, .048, .064), trim)


def _plate(b, end, d, h, electric, plate, trim, clear):
    b.box((0., end*(d+.010), h), (.469, .045, .158), trim)
    b.box((0., end*(d+.035), h), (.441, .009, .133), plate)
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


def _lamps(b, f, trim):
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
    for end, path in ((-1, nose), (1, tail)):
        def layer(j, i):
            if j in (0, 4):
                return trim
            if end < 0:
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
            # Low outboard reflectors at the rear and recessed front vents.
            path2 = ((.565, -.007, .404), (.694, .003, .412), (.824, .034, .43),
                     (.90, .083, .443))
            rows = [[(s*w*x, end*(d-inset+.007), h+delta)
                     for x, inset, h in path2] for delta in (-.083, -.025, .002)]
            _grid(b, rows, lambda j, i: ruby if j and end > 0 else trim, s == end)
        _plate(b, end, d, .441 if end < 0 else .577, f.electric, plate, trim, clear)
        b.box((0., end*(d-.015), .328), (1.07*w, .051, .085), trim)
        b.box((0., end*(d+.011), .334), (.997*w, .006, .012), 'steel')
    if f.electric:
        b.box((0., d+.006, z-.127), (.844*w, .018, .032), ruby)
        b.box((0., d+.016, z-.116), (.832*w, .006, .012), red)
    else:
        b.box((0., -d, z-.353), (.85*w, .037, .221), trim)
        for j in range(3):
            b.box((0., -d-.021, z-.265-.045*j), (.829*w, .008, .011), 'steel')
        b.box((0., d+.007, z-.119), (.881*w, .016, .017), 'silver')
    b.sphere((0., d+.022, z-.15), (.051, .018, .031), 'silver', n=10, rings=4)


def saloon_mesh(name, f, collection, campus=False):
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
    _lamps(b, f, trim)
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
