"""Detail pass for linked, moving cars in Cycles. Units are metres, nose is -Y."""
from math import cos, sin, tau

from yibin_vehicles import _finish


def _surface(b, strips, finish, reverse=False, closed=False):
    """An indexed strip across changing metalwork, keeping the normals shared."""
    n = len(strips[0])
    faces, materials = [], []
    omit = False
    for j in range(len(strips) - (not closed)):
        for i in range(n - 1):
            mat = finish(j, i) if callable(finish) else finish
            if mat is None:
                omit = True
                continue
            a = j*n + i
            c = (j+1) % len(strips)*n + i
            face = (a, c, c+1, a+1)
            faces.append(face[::-1] if reverse else face)
            materials.append(mat)
    vertices = [p for row in strips for p in row]
    if omit:
        used = sorted({k for face in faces for k in face})
        remap = {old: new for new, old in enumerate(used)}
        vertices = [vertices[k] for k in used]
        faces = [tuple(remap[k] for k in face) for face in faces]
    b.mesh(vertices, faces, materials[0])
    b.indices[-len(faces):] = [b.slots.setdefault(m, len(b.slots)) for m in materials]


# Width (mm), profile (%), rim diameter (in). These combinations match the
# existing wheel-centre heights to within 2 mm. Keep the planned radius for
# kinematics and mesh contact, including the front wheels in a bend.
_SIZES = {.303: (205, 55, 15), .325: (215, 50, 17), .337: (215, 50, 18),
          .341: (205, 55, 18), .344: (215, 60, 17)}


def _rubber(b, name, colour, rough):
    """Local contact shading follows the road, independent of wheel phase."""
    mat = b.define(name, colour, rough)
    if b.lod < 2:
        tree = mat.node_tree
        p = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if not p.inputs['Base Color'].is_linked:
            ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
            ao.location = (-420, 360)
            ao.samples = 3
            ao.inputs['Distance'].default_value = .056
            ao.inputs['Color'].default_value = mat.diffuse_color
            tree.links.new(ao.outputs['Color'], p.inputs['Base Color'])
    return mat


def wheel(b, side, r, electric):
    """Revolve a tyre, rim and ventilated disc about the unmodified spin axis.

    There is no static flat spot on the rotating mesh. A continuous central
    land has vertices at the exact rolling radius even between shoulder cuts.
    """
    from car_marks import lettering
    near = b.lod < 2
    width, profile, inches = _SIZES[r]
    half = width*.0005
    bead = inches*.0127/r
    lip = bead+.032
    stock = _rubber(b, 'auto_tyre', '#1d1e20', .62)
    land = _rubber(b, 'auto_tread', '#292a2b', .79)
    groove = b.define('auto_groove', '#111214', .87)
    relief = b.define('auto_sidewall_relief', '#313235', .49)
    barrel = b.define('auto_barrel', '#232528', .32, .66)
    rotor = b.define('auto_disc', '#797978', .41, .83)
    alloy = _finish(b, '414850' if electric else '747c82', .26, .89, .36)
    cut = _finish(b, 'cbd0d3', .206, .88, .36)

    def point(depth, radius, a):
        return side*depth, r*radius*cos(a), r*radius*sin(a)

    def turn(section, n):
        _surface(b, [[point(x, radius, tau*j/n) for x, radius, _ in section]
                     for j in range(n)], lambda j, i: section[i][2], side < 0, True)

    def axis(x):
        return side*x, 0., 0.

    # Pressure pushes the sidewall outboard of the wheel lip. The shoulder
    # curves in to a 156-164 mm contact band. Four main drainage grooves and
    # staggered lateral slots stop short of the central rolling rib.
    if near:
        tyre = [(-.88, bead, stock), (-.99, .79, stock), (-.97, .91, stock),
                (-.91, .961, land), (-.84, .989, land), (-.75, .996, land)]
        for x in (-.565, -.18, .18, .565):
            tyre.extend(((x-.044, .999, groove), (x-.026, .979, groove),
                         (x+.026, .979, groove), (x+.044, .999, land)))
            if x == -.18:
                tyre.append((0., 1., land))
        tyre.extend([(.75, .996, land), (.84, .989, land), (.91, .961, land),
                     (.958, .929, stock), (.98, .909, stock), (.982, .899, groove),
                     (.975, .892, stock), (.995, .887, stock), (1., .869, stock),
                     (1., lip+.033, stock), (.985, lip+.026, groove),
                     (.989, lip+.021, stock), (.986, lip+.014, stock),
                     (.943, lip, stock), (.885, bead, stock), (-.88, bead, stock)])

        def block(j, x, radius):
            # The same topology runs through the slots and both shoulders.
            # With 32 blocks, central land sagitta is at most 0.104 mm.
            t = abs(x)
            phase, depth = j, 0.
            if .219 < t < .957:
                q = j % 4
                sweep = ((t-.61)*4.9 if t > .55 else .92-(t-.22)*3.2)
                phase = j-q+(0., .34, .69, 1.04)[q]+sweep+(.71 if x < 0. else 0.)
                if q in (1, 2) and radius > .98:
                    depth = .0047 if t > .55 else .0032
            return point(x*half, radius-depth/r, tau*phase/128)

        def tread(j, i):
            x, h, mat = tyre[i]
            if mat == land and j % 4 == 1 and min(abs(x), abs(tyre[i+1][0])) > .219:
                return groove
            return mat

        _surface(b, [[block(j, x, h) for x, h, _ in tyre] for j in range(128)],
                 tread, side < 0, True)
    else:
        turn([(-.88*half, bead, stock), (-half, .837, stock), (-.86*half, .979, land),
              (-.70*half, .996, land), (-.417*half, .999, groove),
              (-.341*half, .999, land), (0., 1., land), (.341*half, .999, groove),
              (.417*half, .999, land), (.70*half, .996, land),
              (.86*half, .979, stock), (.965*half, .914, stock), (half, .869, stock),
              (half, lip+.033, stock), (.94*half, lip, stock),
              (.88*half, bead, stock), (-.88*half, bead, stock)], 32)

    # Embossed markings are outward on both sides and rotate with the tyre.
    label_radius = (.869+lip+.033)*.5*r
    for angle, word in ((0., f'{width}/{profile} R{inches}'), (tau*.5, 'RADIAL')):
        def stamp(x, y, lift):
            a = angle+x/label_radius
            return (side*(half+.00076+lift), side*(label_radius+y)*sin(a),
                    (label_radius+y)*cos(a))

        lettering(b, word, stamp, relief, .0113, .0178, .0022, .0162)
    if near:
        for quarter in (-1, 1):
            for j in range(23):
                a = quarter*tau*.25+(j-11)*.028
                y = label_radius
                b.face([(side*(half+.00055), side*(y+dy)*sin(a+da), (y+dy)*cos(a+da))
                        for da, dy in ((-.009, -.007), (0., -.007),
                                       (.009, .007), (0., .007))], relief)
    # Dark barrel, diamond-cut flange, separate rotor and a dished centre.
    width = half-.006
    if near:
        turn([(-width, lip, barrel), (width-.011, lip, alloy),
              (width, lip+.002, cut), (width+.003, lip-.004, cut),
              (width+.003, lip-.021, alloy), (width, lip-.029, alloy),
              (width-.017, lip-.045, barrel), (-width, lip-.045, barrel),
              (-width, lip, barrel)], 64)
    else:
        turn([(-width, lip, barrel), (width, lip, cut),
              (width, lip-.034, barrel), (-width, lip-.034, barrel)], 28)
    n = 48 if near else 16
    b.rod(axis(-.087), axis(-.064), (lip-.038)*r, barrel, n=n)
    b.rod(axis(-.034), axis(.004), .481*r, rotor, n=n)
    b.rod(axis(.003), axis(.064), .219*r, barrel, n=n//2)
    if near:
        turn([(.002, .47, barrel), (.005, .47, rotor), (.005, .46, barrel),
              (.005, .457, rotor), (.005, .34, barrel), (.005, .336, rotor),
              (.005, .29, barrel), (.005, .263, barrel), (.001, .262, barrel)], 48)
        b.rod(point(width-.006, lip-.038, .54), point(width+.003, lip-.095, .54),
              .004, stock, n=8, r2=.0033)
    # The two forks meet toward the hub. Cut face, bevel, shadow and rear
    # web share edges. A caliper would need a separate, non-spinning node.
    for j in range(5):
        phase = j*tau/5
        for fork in (-1, 1):
            if near:
                stations = [(.134, .151, .125, -.013), (.263, .108, .114, -.002),
                            (.381, .081, .147, .002), (lip-.099, .102, .23, 0.),
                            (lip-.021, .118, .264, -.006)]
                section = ((-.034, -1), (-.006, -1.), (-.001, -.76), (.001, -.42),
                           (0., .74), (-.005, 1.), (-.034, 1.), (-.034, -1))
            else:
                stations = [(.144, .125, .129, -.01), (.334, .09, .135, 0.),
                            (lip-.021, .114, .264, -.006)]
                section = ((-.026, -1.), (0., -.76), (0., .76),
                           (-.026, 1.), (-.026, -1.))
            strips = []
            for radius, span, sweep, depth in stations:
                if electric:
                    span *= 1.32
                a = phase + fork*sweep + (.195 if electric else .052)*radius
                strips.append([point(width+depth+dx, radius, a+span*v) for dx, v in section])
            _surface(b, strips, lambda j, i: cut if i == (3 if near else 1) else alloy, side < 0)
        a = phase + tau/10
        b.rod(point(width-.004, .137, a), point(width+.003, .137, a),
              .0108, barrel, n=12 if near else 6)
        if near:
            b.rod(point(width+.003, .137, a), point(width+.005, .137, a),
                  .0068, rotor, n=6)
    b.rod(axis(.056), axis(width), r*.204, alloy, n=n, r2=r*.174)
    b.rod(axis(width-.001), axis(width+.004), r*.094, cut, n=n//2)
    b.rod(axis(width+.003), axis(width+.005), r*.081, barrel, n=n//2)


def lacquer(b, colour):
    """A slightly granular metallic base under an independent smooth clear coat."""
    from lookdev import Graph

    mat = b.define('auto_metallic_' + colour, '#' + colour, .274, .46)
    tree = mat.node_tree
    if any(n.type == 'TEX_NOISE' for n in tree.nodes):
        return mat
    p = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Coat Weight'].default_value = 1.
    p.inputs['Coat IOR'].default_value = 1.53
    p.inputs['Coat Roughness'].default_value = .085
    graph = Graph(tree)
    local = graph.node('TexCoord', -1180, 30).outputs['Object']
    grain = graph.noise(local, 670., 1.5, -920, 30, '金属底漆')
    rough = graph.remap(grain, .19, .81, .236, .338, -620, 30)
    graph.set(p.inputs['Roughness'], rough)
    peel = graph.noise(local, 126., 2., -920, -320, '清漆')
    graph.set(p.inputs['Coat Normal'], graph.bump(peel, .22, .000026, -590, -320, '橘皮纹'))
    return mat


def _mix(a, b, t):
    return tuple(x+(y-x)*t for x, y in zip(a, b))


def _side(car, axles):
    """Longitudinal stations along each flank, through the three door gaps."""
    radius, d = car.radius, car.length/2
    fore, aft = axles
    yield -d+.298, .177, False, 0., 0.
    for axle in axles:
        start, stop = axle-radius-.051, axle+radius+.051
        if axle == aft:
            left = max(car.cowl+.32, fore+radius+.114)
            right = aft-radius-.106
            for y, rake in ((left, .018), (.125, .026), (right, .03)):
                for dy, depth in ((-.012, 0.), (-.0043, .0008), (-.0023, .0052),
                                  (.0023, .0052), (.0043, .0008), (.012, 0.)):
                    yield y+dy, .177, False, depth, rake
        yield start-.031, .177, False, 0., 0.
        yield start-.006, .177, True, 0., 0.
        for j in range(25):
            t = tau*j/48
            yield axle-(radius+.051)*cos(t), radius+(radius+.043)*sin(t), True, 0., 0.
        yield stop+.006, .177, True, 0., 0.
        yield stop+.031, .177, False, 0., 0.
    yield d-.298, .177, False, 0., 0.


def _flank(car, station):
    y, low, arch, depth, rake = station
    h = car.belt+.026*y+.112*min(0., y-car.cowl)
    w = car.width*.5
    # Above the wheel the hem turns into the liner, below the doors it
    # rolls in under the rocker. The swage line runs through both fenders.
    rise = h-low-.118
    points = [(low, .017), (low+.006, .006), (low+.015, .001),
              (low+.027, 0.), (low+.042, .002), (low+.053, .006),
              (low+.063, .008), (low+.071, .01),
              (low+.081+(rise-.081)*.13, .015),
              (low+.081+(rise-.081)*.50, .012),
              (low+.081+(rise-.081)*.88, .006),
              (h-.118, .005), (h-.107, .003), (h-.101, .004),
              (h-.077, .009), (h-.054, .018), (h-.036, .034), (h-.024, .057)]
    if rise < .12:
        for i in range(11):
            z, inset = points[i]
            z = low+min(z-low, .081)*rise/.12 if i < 8 else low+rise*(.72, .81, .92)[i-8]
            points[i] = z, inset
    result = []
    for i, (z, inset) in enumerate(points):
        t = (z-low)/(h-low)
        if arch and i < 8:
            inset += .006
        elif i < 8:
            inset += (.030, .030, .029, .027, .019, .011, .007, .003)[i]
        # Fold both outer corners back into the sill and roll in the edge
        # of each door. The seam terminates at the rocker, above the floor.
        shift = rake*t*t
        seam = depth if i >= 6 else 0.
        if rake and i < 10:
            toe = .045 if rake == .018 else -.045 if rake == .03 else 0.
            shift += toe*(1. if i <= 6 else (.34, .043, 0.)[i-7])
            if i in (5, 6):
                z, inset = low+(.057 if i == 5 else .062), .021
            elif i in (7, 8, 9):
                inset += (.002, .009, .003)[i-7]
        result.append((w-inset-seam, y+shift, z+.026*shift))
    return result


def _fascia(car, end, u):
    """Sweep the bumper around the corner. Rows 11–13 form the lamp opening."""
    d, w, z = car.length/2, car.width/2, car.belt
    front = end < 0
    inset = .044*u**2+.096*u**8+.158*u**25
    y = end*(d-inset)
    top = z+(.026*y+.112*min(0., y-car.cowl) if front else .047)
    low = .195 if front else .228
    centre = top-(.171-.061*u*u if front else .186-.026*u)
    depth = (.132 if front else .119) * (1.-.66*(max(0., u-.81)/.16)**2)
    # Shorter inner edge and a swept tip leave room for the fender return.
    depth = max(.023, depth * (1.-.45*max(0., 1.-abs(u-.46)/.062)**2))
    a, c = centre-.5*depth, centre+.5*depth
    heights = [low, low+.012, low+.032, low+.047, low+.059, low+.131,
               low+.141, low+.152, low+.165, (low+.165+a)/2,
               a-.011, a, centre, c, c+.007, (c+top-.026)*.5, top-.027, top-.016]
    cutback = (.104, .063, .049, .043, .042, .013, .006, .002, 0.,
               .005, .014, .015, .022, .032, .036, .046, .062, .092)
    face = [(u*(w-.016), y-end*depth, h) for depth, h in zip(cutback, heights)]
    # Taper both lower cooling intakes into the apron, forming a small lip
    # around each opening and sloping shoulders either side of the plate.
    for k in (3, 4, 5, 6, 7, 8):
        x, y, h = face[k]
        if .44 < u < .67:
            x += .041*(7-k)/4
        if .67 <= u <= .903:
            x += .030*(7-k)/4
            h += .028*(u-.67)/.233
        face[k] = x, y, h
    x, y, h = face[-1]
    face[-1] = u*(w-.057), y, h
    if u > .966:
        side = _flank(car, (end*(d-.298), .177, False, 0., 0.))
        face = [_mix(a, b, (u-.966)/.034) for a, b in zip(face, side)]
    return face


def web_optics(b, side, f, path, trim, bright, lens):
    """Thin nested bezels and side prisms fitted to the browser lens path."""
    w, d, z = f.body.width*.5, f.body.length*.5, f.body.belt

    def on_lens(t, height, depth):
        j = min(int(t), len(path)-2)
        x, inset, k, span = _mix(path[j], path[j+1], t-j)
        return side*w*x, -d+inset-depth, z+k+span*height

    for j in (1, 2):
        r = min(.035, path[j][3]*.234)
        rings = []
        for k in range(12):
            a = tau*k/12
            strip = []
            for scale, depth in ((1.04, .009), (1., .014), (.78, .015), (.56, .014)):
                dx = r*scale*cos(a)/w
                length = path[j+1][0]-path[j][0] if dx >= 0. else path[j][0]-path[j-1][0]
                t = j+dx/length
                strip.append(on_lens(t, -.07+r*scale*sin(a)/path[j][3], depth))
            rings.append(strip)
        _surface(b, rings, lambda j, i: (trim, bright, lens)[i], side < 0, True)
        b.face([row[-1] for row in rings][::side], trim)
    end = len(path)-1
    _surface(b, [[on_lens(t, -.259, .011), on_lens(t, .158, .012)]
                 for t in (end-1.22, end-1., end-.74, end-.53, end-.28)],
             lambda j, i: lens if j%2 else trim, side < 0)
    if f.electric:
        # Echo the narrow nose insert of the Cycles shell.
        edge = on_lens(0., .126, .004)
        rows = []
        for t in (0., .61, 1.):
            rows.append([(edge[0]*t, edge[1]+.006*(1.-t*t), edge[2]-.006*(1.-t*t)+dz)
                         for dz in (-.014, .003, .0075, .012)])
        _surface(b, rows, lambda j, i: lens if i == 1 else trim, side < 0)
        if side > 0:
            b.sphere((0., edge[1]+.006, edge[2]-.006), (.046, .011, .021),
                     lens, n=10, rings=4)


def _handle(b, s, x, y, z, paint, trim):
    """A shallow finger cup and bridged pull with a separate fixed end."""
    near = b.lod < 2
    n = 20 if near else 10
    pocket = []
    for j in range(n):
        u, v = cos(tau*j/n), sin(tau*j/n)
        dy, dz = .097*u, .033*v
        pocket.append([(s*(x+dx), y+dy*k, z+(dz+.026*dy)*k)
                       for dx, k in ((-.008, 1.), (.002, .90), (.0005, .73), (.0005, .02))])
    _surface(b, pocket, lambda j, i: trim if i == 2 else paint, s < 0, True)
    b.face([row[-1] for row in pocket][::s], trim)
    pull = []
    # Sweep a painted pull out of the panel, leaving space behind the grip.
    rings = ((-.099, -.001, .25), (-.089, .009, .83), (-.068, .018, 1.),
             (-.032, .024, .93), (.035, .024, .92), (.061, .018, .94),
             (.064, .018, .95), (.082, .011, .95), (.096, -.002, .48))
    if not near:
        rings = rings[::2]
    for dy, dx, k in rings:
        n = 10 if near else 6
        pull.append([(s*(x+dx+.011*k*cos(tau*j/n)), y+dy,
                      z+.005+.026*dy+.014*k*sin(tau*j/n)) for j in range(n+1)])
    _surface(b, pull, lambda j, i: trim if near and j == 5 else paint, s < 0)
    b.face(pull[0][:-1][::s], paint)
    b.face(pull[-1][:-1][::-s], paint)
    if near:
        b.rod((s*(x+.033), y+.012, z+.004), (s*(x+.035), y+.012, z+.004),
              .0029, trim, n=8)


def web_doors(b, s, car, axles, paint, trim):
    """Raked cuts matching the simplified browser shell and its sill."""
    w, r = car.width*.5, car.radius
    first = max(car.cowl+.32, axles[0]+r+.114)
    last = axles[1]-r-.106
    for y, toe in ((first, .05), (.125, 0.), (last, -.05)):
        h = car.belt+.026*y
        rows = [(w*.984, y+toe, .241), (w*.985, y+toe*.36, .25),
                (w*.989, y+toe*.04, .276), (w*.998, y, .64*.177+.36*(h-.062)),
                (w*1.001, y+.021, h-.084), (w*.994, y+.025, h-.055),
                (w*.968, y+.027, h-.035), (w*.932, y+.03, h-.024)]
        _surface(b, [[(s*x, a+dy, z) for dy in (-.003, .003)] for x, a, z in rows],
                 trim, s > 0)
    b.rod((s*w*.99, first+.05, .241), (s*w*.99, last-.05, .241), .003, trim, n=4)
    for y in (-.028, axles[1]-r-.247):
        _handle(b, s, w-.001, y, car.belt+.026*y-.14, paint, trim)


def coachwork(b, f, axles, paint, trim, cladding):
    car, w = f.body, .5*f.body.width
    # Match both ends to the same flank stations. Narrow relief bands are
    # built into the steel so that panel gaps cannot float off the door.
    sections = list(_side(car, axles))
    side = [_flank(car, k) for k in sections]
    u = (0., .12, .26, .38, .418, .44, .46, .48, .52, .57, .62, .67,
         .72, .765, .791, .797, .815, .84, .872, .903, .928, .949, .966, .986, 1.)
    ends = {e: [_fascia(car, e, a) for a in u] for e in (-1, 1)}
    for s in (-1, 1):
        def reflect(rows):
            return [[(s*x, y, z) for x, y, z in strip] for strip in rows]

        # Run the hood shut line back to the cowl, either side of a subtly
        # raised rib. Corresponding edge vertices exactly match each fender.
        deck = [[row[-1] for row in ends[-1]]]
        for row in side[1:-1]:
            x, y, k = row[-1]
            crown = []
            for a in u:
                dz = .024*(1.-a*a)
                if y < car.cowl:
                    dz += .013*max(0., 1.-abs(a-.72)*7.)
                    if .790 < a < .798:
                        dz -= .003
                # Sink the upper skin inside the glasshouse. The seat pans
                # and centre tunnel now lie below the waist of each door.
                well = max(0., min(1., (y-car.cowl-.065)/.193,
                                   (axles[1]-.012-y)/.268, (.952-a)/.099))
                # Leave the same clearance as the arch liner, including
                # the forward edge swept by a tyre at full steering lock.
                floor_z = max(.471, row[0][2]+.021)
                crown.append((a*x, y, k+dz-well*(k+dz-floor_z)))
            deck.append(crown)
        deck.append([row[-1] for row in ends[1]])
        floor = b.define('auto_carpet', '#242428', .93)

        def topcoat(j, i):
            y = .5*(deck[j][0][1]+deck[j+1][0][1])
            if car.cowl+.036 < y < car.sill-.098 and u[i] < .949:
                return floor
            return trim if u[i] == .791 and y < car.cowl else paint

        _surface(b, reflect(deck), topcoat, s > 0)

        def finish(j, i):
            if i >= 6 and min(sections[j][3], sections[j+1][3]) > .004:
                return trim
            if i == 5 and sections[j][4] and sections[j+1][4]:
                return trim
            if i == 0 or (cladding and i < 5):
                return trim
            return paint

        _surface(b, reflect(side), finish, s < 0)
        # The dark recessed returns span the full width of the tyre. No
        # patch of polished paint faces down into the wheel opening.
        liner = [[row[0], (w-.082, row[0][1], row[0][2]+.007),
                  (w-.425, row[0][1], row[0][2]+.012)] for row in side]
        _surface(b, reflect(liner), trim, s > 0)
        for e, strips in ends.items():
            _bumper(b, f, e, s, u, reflect(strips), paint, trim)
        arches(b, s, car, axles, trim, trim if cladding else paint)
        for y in (-.028, axles[1]-car.radius-.247):
            k = car.belt+.026*y-.14
            _handle(b, s, w-.0054, y, k, paint, trim)
    floorpan(b, car, axles)


def floorpan(b, car, axles):
    """Keep the floor behind the swept volume of the steered front tyres."""
    from props import _loft
    w, d = car.width/2, car.length/2
    fore, aft = axles
    panels = [(-d+.23, w-.43), (fore+car.radius+.062, w-.43),
              (fore+car.radius+.225, w-.24), (aft-car.radius-.225, w-.24),
              (aft-car.radius-.062, w-.30), (d-.23, w-.30)]
    _loft(b, [[(-a, y, .1565), (-a, y, .453), (a, y, .453), (a, y, .1565)]
              for y, a in panels], 'rubber')


def _offset(p, end, distance):
    return p[0], p[1]+end*distance, p[2]


def _lamp(b, end, s, opening, trim):
    """Bow a thin cover over a black tub, projectors and reflector strips."""
    from yibin_vehicles import _pane

    front = end < 0
    lens = _pane(b, 'edf3f6' if front else 'f75a53', .042)
    bright = _finish(b, 'dee4e8', .196, .62, .47)
    optic = _finish(b, '536878', .077, .48, 1.)
    red = _finish(b, 'd81923', .18, .42, .82)
    guide = b.define('auto_running_light', '#dfebec', .192, .24)
    p = next(n for n in guide.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value = guide.diffuse_color
    p.inputs['Emission Strength'].default_value = 1.35
    near = []
    for row in opening:
        a, c = row[11], row[13]
        near.append([_offset(_mix(a, c, t), end, depth)
                     for t, depth in ((0., 0.), (.055, .003), (.24, .008),
                                      (.49, .011), (.79, .008), (.946, .004), (1., 0.))])
    _surface(b, near, lambda j, i: trim if i in (0, 5) else lens, s == end)
    for k in (0, -1):
        lip = [[row[k], _offset(row[k], end, -.057)] for row in near]
        _surface(b, lip, trim, (s == end) != (k == 0))
        join = [[p, _offset(p, end, -.057)] for p in near[k]]
        _surface(b, join, trim, (s == end) == (k == 0))
    strips = []
    for row in near:
        strips.append([_offset(_mix(row[0], row[-1], t), end, d)
                       for t, d in ((.053, -.003), (.17, -.008), (.27, -.039),
                                    (.66, -.039), (.72, -.014), (.748, -.003),
                                    (.911, -.003), (.951, -.01))])
    layers = ((bright, bright, trim, bright, trim, guide, bright) if front else
              (red, red, bright, trim, red, red, red))
    _surface(b, strips, lambda j, i: layers[i], s == end)
    _surface(b, [[_offset(row[k], end, -.057) for k in (0, -1)] for row in near],
             trim, s == end)
    def place(t, level, depth):
        # Interpolate inside the actual opening, including the wraparound.
        j = min(int(t), len(near)-2)
        pair = [_mix(row[0], row[-1], level) for row in near[j:j+2]]
        return _offset(_mix(*pair, t-j), end, depth)

    if not front:
        # A recessed reversing-light bar and separate vertical LED guides.
        _surface(b, [[place(t, .281, -.013), place(t, .411, -.01)]
                     for t in (1., 2., 3., 4., 5.)], bright, s == end)
        for j in range(19):
            t = .73+j*.788
            k = .46 if t < 5.2 else .286
            _surface(b, [[place(t+dt, k, depth), place(t+dt+.081, .661, depth)]
                         for dt, depth in ((0., -.028), (.12, -.006), (.48, -.006),
                                           (.56, -.026))], red, s == end)
        return

    # Turn the reflector bowls and paired aspheric projector lenses into
    # their own seats. Their axes follow the local tangent of each housing.
    smoke = _finish(b, '263240', .138, .58, .84)
    inner = _finish(b, '8298ab', .103, .64, .8)
    amber = _finish(b, 'df8c38', .192, .41, .83)
    for j in (3, 6):
        x, y, z = near[j][3]
        left, right = near[j-1][3], near[j+1][3]
        slope = (right[1]-left[1])/(right[0]-left[0])
        radius = .038 if j == 3 else .034
        profile = ((1.06, -.047, smoke), (1.04, -.031, bright), (1., -.022, bright),
                   (.96, -.017, inner), (.898, -.016, trim), (.858, -.019, bright),
                   (.796, -.018, bright), (.745, -.022, smoke), (.72, -.028, inner),
                   (.63, -.032, bright), (.608, -.027, optic), (.553, -.021, optic),
                   (.389, -.016, smoke), (.206, -.014, smoke), (.047, -.0135, smoke))
        rings = []
        for i in range(28):
            a = tau*i/28
            arc = []
            for k, (size, depth, _) in enumerate(profile):
                dx = radius*size*cos(a)
                facet = .0012*(i%2) if k in (7, 8) else 0.
                arc.append((x+dx, y+slope*dx+(depth+facet)*end, z-.008+radius*size*sin(a)))
            rings.append(arc)
        _surface(b, rings, lambda i, k: profile[k][2], False, True)
        b.face([row[-1] for row in rings], smoke)

    # Individual prisms behind a continuous cover terminate the upper light
    # guide. The outboard amber return is a reflector, not a flashing signal.
    for j in range(8):
        t = 7.62+j*.96
        k = .29 if j < 6 else .242
        _surface(b, [[place(t+dt, k, depth), place(t+dt+.21, .639, depth)]
                     for dt, depth in ((0., -.036), (.1, -.012), (.41, -.01), (.64, -.035))],
                 lambda i, k: (amber if j >= 6 else inner) if i == 1 else bright, s == end)
    _surface(b, [[place(j, .095, -.001), place(j, .141, .001)]
                 for j in range(1, len(near)-1)], inner, s == end)


def _nose(b, end, s, strips, u, electric, trim, dark, bright, paint):
    """Follow the pressed sheet with narrow reveals, louvres and a lip."""
    front = end < 0
    edge = u.index(.46)
    # The bonnet line ends just below the swept side shut lines.
    if front:
        gap = []
        for t, row in zip(u[:u.index(.791)+1], strips):
            sweep = .45+.48*max(0., (t-.72)/.071)**2
            gap.append([_offset(_mix(row[16], row[17], sweep+dt), end, .0008)
                        for dt in (-.06, .06)])
        _surface(b, gap, trim, s == end)
    else:
        # A return from the sill into the lamp and the tailgate release.
        line = [[_offset(_mix(row[8], row[9], t), end, .001)
                 for t in (.155, .183)] for row in strips[:u.index(.62)+1]]
        _surface(b, line, trim, s == end)
        line = [_mix(strips[u.index(.62)][8], strips[u.index(.62)][9], .17),
                _mix(strips[u.index(.67)][8], strips[u.index(.67)][9], .304),
                strips[u.index(.72)][9], *(strips[u.index(.72)][j] for j in (10, 11))]
        _bead(b, [_offset(p, end, .001) for p in line], .002, .002, trim, n=5)
        rows = [[_offset(_mix(row[9], row[10], t), end, depth)
                 for t, depth in ((.85, -.001), (.90, .009), (.965, .008), (.99, -.001))]
                for row in strips[:2]]
        _surface(b, rows, lambda j, i: trim if not i else paint, s == end)
    if electric:
        # Tinted insert joins the light housings. Fit a small flush sensor
        # to the centre, kept clear of the plate and the two light guides.
        insert = _finish(b, '293945' if front else '7c1522', .156, .36, .8)
        accent = bright if front else _finish(b, 'de2637', .17, .52, .68)
        rows = []
        for row in strips[:edge+1]:
            scale = .031/(row[13][2]-row[12][2])
            rows.append([_offset(_mix(row[12], row[13], t*scale), end, depth)
                         for t, depth in ((.08, -.0008), (.18, .002), (.67, .003),
                                          (.80, .003), (.95, .002), (1., -.0008))])
        _surface(b, rows, lambda j, i: accent if i == 2 else insert, s == end)
    if s > 0:
        x, y, z = _mix(strips[0][12], strips[0][13], .25 if front else .23)
        b.sphere((0., y+end*.004, z), (.048, .011, .022), bright, n=16, rings=6)
        b.sphere((0., y+end*.008, z), (.041, .010, .017), trim, n=16, rings=6)
        b.rod((0., y+end*.016, z), (0., y+end*.019, z), .007, dark, n=12)
    if front:
        # The radiator and both corner ducts sit under slats, stepped in
        # depth to catch a narrow highlight even under an overcast sky.
        for outer in (False, True):
            bank = (strips[u.index(.67):u.index(.903)+1] if outer else
                    strips[:u.index(.52)+1])
            for ht in (.135, .397, .662):
                rows = [[_offset(_mix(row[4], row[5], ht+t), end, dy)
                         for t, dy in ((0., 0.), (.043, .007), (.099, .006), (.178, .0005))]
                        for row in bank]
                _surface(b, rows, lambda j, i: 'frame' if i == 2 else trim, s == end)
        # Subtle parking sensors set in the painted shoulder above each duct.
        for t in (.38, .815):
            row = strips[u.index(t)]
            x, y, z = _mix(row[9], row[10], .34)
            b.rod((x, y+.005, z), (x, y-.003, z), .0076, trim, n=12)
            b.rod((x, y-.003, z), (x, y-.0038, z), .0064, paint, n=12)


def _bumper(b, f, end, s, u, strips, paint, trim):
    front = end < 0
    bright = _finish(b, 'b8bdc3', .183, .91, .33)
    dark = b.define('auto_intake', '#0d1015', .45)
    reflector = _finish(b, 'b01a22', .158, .48, .67)
    grille = front and not f.electric
    start, stop = u.index(.46), u.index(.966)
    # Leave an actual hole in the pressed bumper. Its edges are the precise
    # opening used by the tub and the curved transparent cover below.
    def material(j, i):
        if start <= j < stop and 11 <= i < 13:
            return None
        if front and i < 2:
            return trim
        if front and 3 <= i < 7 and u[j] < .52:
            return dark
        if 3 <= i < 7 and .67 <= u[j] < .903:
            return trim if front or i != 5 else reflector
        if grille and 8 <= i < 14 and u[j] < .46:
            return bright if i in (8, 13) else dark
        return paint

    _surface(b, strips, material, s == end)
    _lamp(b, end, s, strips[start:stop+1], trim)
    _nose(b, end, s, strips, u, f.electric, trim, dark, bright, paint)
    if front:
        for k in (4, 5):
            lip = [[_offset(row[k], end, .004), _offset(_mix(row[k], row[k+1], .14), end, .008)]
                   for row in strips[:u.index(.52)+1]]
            _surface(b, lip, bright if k == 4 else trim, s == end)
    if grille:
        for j in range(1, 10):
            x = j*abs(strips[start][9][0])/9.75
            k = next(i for i in range(start) if abs(strips[i+1][9][0]) >= x)
            a, c = strips[k], strips[k+1]
            t = (s*x-a[9][0])/(c[9][0]-a[9][0])
            points = [_offset(_mix(a[i], c[i], t), end, .005) for i in (9, 10, 12, 13)]
            for p, q in zip(points, points[1:]):
                b.rod(p, q, .006, bright, n=6)


def _bead(b, path, width, height, finish, n=8):
    """Continuous elliptical section following glass and roof edges."""
    from mathutils import Vector

    points = [Vector(p) for p in path]
    strips = []
    for i, p in enumerate(points):
        tangent = (points[min(i+1, len(points)-1)] - points[max(0, i-1)]).normalized()
        axis = Vector((1, 0, 0)) if abs(tangent.x) < .8 else Vector((0, 1, 0))
        v = axis.cross(tangent).normalized()
        u = tangent.cross(v)
        strips.append([p+u*(width*cos(tau*j/n))+v*(height*sin(tau*j/n))
                       for j in range(n+1)])
    _surface(b, strips, finish)
    b.face(strips[0][:-1], finish)
    b.face(strips[-1][:-1][::-1], finish)


def wipers(b, skin, trim):
    """Overlap two bowed blades just above the swept lower windscreen."""
    step = (len(skin[0])-1)//12
    for start, height in ((2, .31), (6, .152)):
        blade = []
        for i in range(start*step, (start+4)*step+1):
            x, y, k = _mix(skin[1][i], skin[2][i], height)
            blade.append((x, y-.006, k+.007))
        _bead(b, blade, .009, .006, trim, 4 if b.lod else 8)
        x, y, z = skin[1][(start+3)*step]
        pivot = x, y-.01, z+.008
        tip = blade[len(blade)//2]
        hinge = tuple(x+d for x, d in zip(_mix(pivot, tip, .61), (0., -.021, .009)))
        b.rod(pivot, hinge, .009, trim, n=6, r2=.007)
        b.rod(hinge, tip, .007, trim, n=6)
        if not b.lod:
            b.rod((x, y, z), pivot, .015, trim, n=10)
            b.box(tip, (.046, .019, .018), trim)


def surround(b, s, top, bottom, paint, trim, bright):
    """A single roof return plus an uninterrupted rubber glass run."""
    segments = 6 if b.lod else 12
    _bead(b, top, .017, .015, paint, segments)
    _bead(b, [(x+s*.012, y, z-.013) for x, y, z in top[1:-1]],
          .008, .007, trim, segments)
    seal = [(x+s*.004, y, k+.047) for x, y, k in bottom[1:-1]]
    _bead(b, seal, .014, .011, trim, segments)
    if bright:
        _bead(b, [(x+s*.011, y, k+.004) for x, y, k in seal],
              .006, .005, 'silver', segments)


def mirror(b, s, w, y, z, wide, paint, trim):
    """Swept mirror cap with a black rebate, convex mirror and inset repeater."""
    x = 1.057*w if wide else 1.05*w
    r = .108 if wide else .093
    b.rod((s*w*.881, y+.016, z+.019), (s*x, y+.034, z+.107),
          .037, trim, n=10, r2=.024)
    rings = []
    profile = ((-.087, .18), (-.079, .47), (-.052, .809), (-.007, .967),
               (.011, .987), (.036, 1.), (.065, .973), (.083, .913),
               (.089, .849), (.082, .816), (.088, .421), (.091, .024))
    for j in range(24):
        u, v = cos(tau*j/24), sin(tau*j/24)
        u, v = u*abs(u)**-.2 if u else 0., v*abs(v)**-.2 if v else 0.
        rings.append([(s*(x+r*u*k), y+dy-.012*u*k, z+.127+(.064*v+.007*u)*k)
                      for dy, k in profile])

    glass = _finish(b, 'b0bcc4', .07, .95, .26)

    def finish(j, i):
        if i >= 9:
            return glass
        if i == 3 and j in (0, 23):
            return 'silver'
        return trim if i >= 6 or 12 <= j < 23 else paint

    _surface(b, rings, finish, s > 0, True)
    b.face([strip[0] for strip in rings][::s], paint)
    b.face([strip[-1] for strip in rings][::-s], 'silver')


def arches(b, s, car, axles, trim, material):
    """Roll a lip radially around the opening, returning into a dark well."""
    w, r = car.width*.5, car.radius
    profile = ((0., .022), (.002, .008), (.005, .002), (.011, 0.),
               (.022, .001), (.031, .005), (.036, .014))
    steps = 12 if b.lod else 24
    if b.lod:
        profile = ((0., .048), (.008, .008), (.02, .002), (.044, .024))
    for axle in axles:
        rows = []
        for j in range(steps+1):
            a = tau*j/(2*steps)
            rows.append([(s*(w-x), axle-(r+.051+dh)*cos(a), r+(r+.043+dh)*sin(a))
                         for dh, x in profile])
        for i in (0, -1):
            low = [(x, y+(.006 if i else -.006), .178) for x, y, z in rows[i]]
            rows.insert(0 if not i else len(rows), low)
        _surface(b, rows, lambda j, i: trim if i == 0 else material, s < 0)
        inside = [(s*(w-.425), row[0][1], row[0][2]+.014) for row in rows]
        b.face(inside[::-s], trim)
