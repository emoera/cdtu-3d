"""Balcony of the freestanding Y38 study, seen from the room looking +Y.

BV116Kq6wED6, 00:58–01:18. The taps, long basin and its two drains,
mirror flanked by shelves, drying rail and separate frosted doors belong
to this example. The film explicitly allows a reversed layout. Y55 (first
triptych, centre) also shows the tap silhouette and continuous mirror.
Dimensions, finishes, splash marks, fasteners, tap and waste profiles,
window divisions and concealed plumbing are interpretations.
"""
from math import sin, tau

from mathutils import geometry

from yibin_furniture import _ellipse, _loft, _path, _rect, _turn


TILE = 'yb_wash_glaze'
GROUT = 'yb_wash_grout'
STONE = 'yb_wash_counter'
FRAME = 'yb_wash_enamel'
CHROME = 'yb_wash_chrome'
STEEL = 'yb_wash_brushed'
BOWL = 'yb_wash_bowl'
SEAL = 'yb_wash_seal'
FROST = 'yb_wash_frost'
MIRROR = 'yb_wash_mirror'
CABINET = 'yb_wash_cabinet'
CURTAIN = 'yb_wash_curtain'
TAPS = (3.526, 4.074)


def _surface(mat, scale, variation, spots=False):
    """Metre-space mottling. Faint dried splash edges only affect the gloss."""
    tree = mat.node_tree
    p = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    base = p.inputs['Base Color']
    if base.is_linked:
        return
    coords = tree.nodes.new('ShaderNodeTexCoord')
    coords.location = (-1050, 200)

    def field(frequency, height, values, socket):
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.location = (-830, height)
        noise.inputs['Scale'].default_value = frequency
        noise.inputs['Detail'].default_value = 3.
        tree.links.new(coords.outputs['Object'], noise.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        ramp.location = (-590, height)
        stops = ramp.color_ramp.elements
        for i, (pos, value) in enumerate(values):
            stop = stops[i] if i < 2 else stops.new(pos)
            stop.position = pos
            stop.color = value
        tree.links.new(noise.outputs['Fac'], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], socket)

    field(scale, 230, [(pos, tuple(c*factor for c in base.default_value[:3])+(1.,))
                       for pos, factor in ((.24, 1-variation), (.76, 1+variation))], base)
    if spots:
        rough = p.inputs['Roughness']
        r = rough.default_value
        field(48., -220, [(pos, (v, v, v, 1.)) for pos, v in
                          ((.636, r), (.68, r+.012), (.705, r+.078), (.739, r+.022))], rough)


def _finishes(b):
    for name, tint, rough, metal in (
        (TILE, '#d5d0ca', .22, 0), (GROUT, '#ada99f', .7, 0),
        (STONE, '#eceae0', .18, 0), (FRAME, '#e5e6e0', .26, .12),
        (CHROME, '#bababa', .085, 1.), (STEEL, '#abaeac', .27, .88),
        (BOWL, '#a9a49c', .32, .82),
        (SEAL, '#373a3a', .52, 0), (MIRROR, '#ebf0ed', .021, 1.),
        (CABINET, '#b2b7b9', .35, .21),
    ):
        mat = b.define(name, tint, rough, metal)
        if name == TILE:
            _surface(mat, 7., .071)
        if name == BOWL:
            _surface(mat, 19., .074, spots=True)
        if name == STONE:
            _surface(mat, 165., .059, spots=True)
    b.define(CURTAIN, '#4d7083', .87)['soft_fabric'] = True
    mat = b.define(FROST, '#ccd9d8', .42)
    _surface(mat, 10., .07, spots=True)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Transmission Weight'].default_value = .56


def _envelope(b):
    # Clear main opening for incident daylight. Separate high light over WC.
    for side in (-1, 1):
        b.box((side*1.861, 3.86, 1.55), (.118, 2.12, 3.1), GROUT)
        for i in range(4):
            for j in range(10):
                b.box((side*1.805, 3.05+.5*i, .155+.31*j), (.01, .498, .308), TILE)
    # Continue the coursing around the wash end and under the sill. Keep
    # mortar just behind the glaze to avoid centimetre-deep shadow lines.
    b.box((-1.186, 2.802, 1.55), (1.232, .004, 3.1), GROUT)
    b.box((0, 4.858, .48), (3.62, .124, .96), GROUT)
    for y, direction, count, levels in ((2.8, 1, 3, 10), (4.8, -1, 8, 3)):
        for i in range(count):
            left = -1.8+.5*i
            right = min(left+.5, -.57 if direction > 0 else 1.8)
            for j in range(levels):
                b.box(((left+right)/2, y+.003*direction, .155+.31*j),
                      (right-left-.002, .006, .308), TILE)
    b.box((0, 4.797, .945), (3.6, .006, .028), TILE)
    b.box((0, 4.86, 2.95), (3.62, .12, .30), TILE)
    for x, w in ((-1.735, .15), (.811, .30), (1.735, .15)):
        b.box((x, 4.86, 1.88), (w, .12, 1.84), TILE)
    b.box((1.3105, 4.86, 1.185), (.699, .12, .45), TILE)
    for left, right, sill in ((-1.66, .661, .96), (.961, 1.66, 1.41)):
        mid = (left+right)/2
        span = right-left
        b.box((mid, 4.822, sill+.015), (span, .196, .03), STONE)
        for z in (sill+.055, 2.35, 2.775):
            b.box((mid, 4.855, z), (span, .075, .05), FRAME)
        for x in (left+.025, right-.025, mid):
            if x == mid and left > 0:
                continue
            b.box((x, 4.85, (sill+2.83)/2), (.05, .072, 2.77-sill), FRAME)
        if left > 0:
            b.box((mid, 4.85, 2.105), (span-.1, .008, 1.23), FROST)
        else:
            for x in (left+.056, mid-.031, mid+.031, right-.056):
                b.box((x, 4.847, 1.6825), (.012, .025, 1.285), SEAL)
            for z in (1.046, 2.319):
                b.box((mid, 4.847, z), (span-.1, .025, .012), SEAL)
    # Wall sockets and the drying rail reflected in the cabinet.
    for x in (-1.794, .783):
        b.rod((x-.006, 4.27, 2.57), (x+.006, 4.27, 2.57), .042, STEEL, 20)
    b.rod((-1.79, 4.27, 2.57), (.78, 4.27, 2.57), .012, CHROME, 16)


def _curtain(b):
    """The gathered blue panel at the wash end of the sill, 01:04.5."""
    b.box((-.5, 4.754, 2.827), (2.32, .093, .054), FRAME)
    for i in range(7):
        b.cylinder((-1.61+.065*i, 4.754, 2.777), .006, .046, STEEL)
    # Curved pleats widen and twist towards the hem. Join both faces at the
    # edges so the free edge reads correctly from the doorway and in reflection.
    n = 72
    rows = []
    for z in (1.035, 1.064, 1.21, 1.62, 2.13, 2.49, 2.71, 2.755):
        t = (2.755-z)/1.72
        points = []
        for i in range(n+1):
            u = i/n
            x = -1.61+u*(.39+.092*t*t)
            a = tau*6*u + .31*sin(tau*2*u) + .4*t*sin(tau*3*u+t)
            y = 4.754 - (.022+.006*t)*sin(a) - .008*t*sin(tau*u)
            points.append((x, y, z))
        ring = points+[(x, y+.003, z) for x, y, z in reversed(points)]
        rows.append((ring, CURTAIN))
    _loft(b, rows, CURTAIN)


def _tap(b, y):
    # Cylindrical pillar and side lever, 01:00.5. The slightly different
    # lever angles and underside of the aerator are inferred.
    x = -1.694
    _turn(b, (x, y, .81), (0, 0, 1), (
        (0, .033, SEAL), (.002, .033, SEAL), (.003, .034, CHROME),
        (.006, .034, CHROME), (.009, .028, CHROME), (.013, .024, CHROME),
        (.018, .022, CHROME), (.123, .021, CHROME), (.126, .019, CHROME),
        (.129, .017, STEEL), (.132, .016, SEAL), (.133, .021, CHROME),
        (.155, .021, CHROME), (.157, .019, CHROME), (.158, .015, CHROME)), 32)
    _path(b, [(x+d, y, z) for d, z in (
        (.013, .916), (.044, .914), (.059, .911), (.072, .905), (.083, .896),
        (.092, .884), (.099, .87), (.103, .858),
    )], _ellipse(.029, .026, 20), CHROME, (0, 1, 0))
    _turn(b, (x+.103, y, .858), (.32, 0, -.95), (
        (-.003, .014, CHROME), (.001, .014, CHROME), (.002, .012, SEAL),
        (.004, .013, CHROME), (.012, .013, CHROME), (.014, .011, STEEL),
        (.014, .009, STEEL), (.011, .008, SEAL)), 20)
    _turn(b, (x, y, .954), (.32 if y < 3.8 else .12, 1, -.24), (
        (.015, .006, CHROME), (.023, .006, CHROME), (.026, .0048, CHROME),
        (.063, .005, CHROME), (.066, .004, CHROME)), 16)


def _counter(b):
    # The top now meets the side returns at y=2.806 and 4.794. The drain
    # centres and rim height stay fixed. Form the liner and cups in one shell.
    shapes = (
        (.602, .594, 1.98, .012, 0, STONE),
        (.606, .598, 1.984, .012, 0, STONE),
        (.779, .598, 1.984, .012, 0, STONE),
        (.782, .598, 1.984, .012, 0, GROUT),
        (.782, .617, 1.986, .014, 0, STONE),
        (.785, .622, 1.988, .014, 0, STONE),
        (.805, .622, 1.988, .014, 0, STONE),
        (.809, .618, 1.986, .012, 0, STONE),
        (.81, .612, 1.984, .010, 0, STONE),
        (.81, .397, 1.368, .019, .033, STONE),
        (.809, .392, 1.363, .017, .033, STONE),
        (.806, .389, 1.36, .015, .033, STONE),
        (.80, .389, 1.36, .015, .033, STONE),
        (.798, .389, 1.36, .015, .033, SEAL),
        (.798, .382, 1.353, .017, .033, STEEL),
        (.796, .378, 1.349, .018, .033, BOWL),
        (.654, .359, 1.33, .022, .033, BOWL),
        (.644, .354, 1.325, .023, .033, BOWL),
        (.637, .343, 1.314, .025, .033, BOWL),
        (.633, .326, 1.297, .026, .033, BOWL),
        (.632, .314, 1.285, .026, .033, BOWL),
    )
    verts, faces, mats = [], [], []

    def strip(previous, points, finish):
        ring = list(range(len(verts), len(verts)+len(points)))
        verts.extend(points)
        if previous:
            for i in range(len(ring)):
                faces.append((previous[i-1], previous[i], ring[i], ring[i-1]))
                mats.append(finish)
        return ring

    rim = None
    for index, (z, w, d, r, dx, mat) in enumerate(shapes):
        rim = strip(rim, [(-1.489+dx+x, 3.8+y, z) for x, y in _rect(w, d, r)], mat)
        if index == 0:
            faces.append(tuple(reversed(rim)))
            mats.append(STONE)
    def circle(y, z, radius):
        return [(-1.456+u, y+v, z) for u, v in _ellipse(2*radius, 2*radius)]

    contours = [rim]
    for y in TAPS:
        cup = strip(None, circle(y, .632, .052), BOWL)
        contours.append(cup[::-1])
        for z, r, mat in (
            (.63, .046, BOWL), (.63, .043, SEAL),
            (.632, .041, STEEL), (.632, .036, CHROME), (.629, .032, CHROME),
            (.626, .031, STEEL), (.612, .031, STEEL), (.61, .028, SEAL),
        ):
            cup = strip(cup, circle(y, z, r), mat)
        faces.append(tuple(cup))
        mats.append(SEAL)
    # Fill just the flat web between the two openings, normal upward.
    indices = [i for ring in contours for i in ring]
    for tri in geometry.tessellate_polygon([[verts[i] for i in ring] for ring in contours]):
        a, c, d = (indices[i] for i in tri)
        x, y, _ = verts[a]
        u, v, _ = verts[c]
        s, t, _ = verts[d]
        faces.append((a, c, d) if (u-x)*(t-y) > (v-y)*(s-x) else (a, d, c))
        mats.append(BOWL)
    start = len(b.f)
    b.mesh(verts, faces, STONE)
    b.indices[start:] = [b.slots.setdefault(m, len(b.slots)) for m in mats]


def _vanity(b):
    _counter(b)
    b.box((-1.788, 3.8, .837), (.024, 1.988, .054), STONE)
    b.rod((-1.776, 2.83, .81), (-1.776, 4.77, .81), .003, GROUT, 12)
    for y in (2.818, 4.782):
        b.box((-1.486, y, .837), (.58, .024, .054), STONE)
    for y in TAPS:
        _tap(b, y)
        # Crosspiece down inside the waste. Its profile and coupling are
        # conjectural. The two open recesses themselves are visible at 01:02.5.
        for dx, dy in ((.031, 0), (0, .031)):
            b.box((-1.456, y, .615), (2*dx+.003, 2*dy+.003, .004), STEEL)
        b.cylinder((-1.456, y, .618), .005, .003, STEEL, 12)
        b.cylinder((-1.456, y, .583), .033, .04, FRAME, 20)
        _path(b, [(-1.456, y, .603), (-1.456, y, .47), (-1.46, y, .45),
                  (-1.48, y, .435), (-1.5, y, .43), (-1.80, y, .43)],
              _ellipse(.045, .045, 16), FRAME, (0, 1, 0))


def _mirror(b):
    # One undivided mirror with narrow retainers.
    b.box((-1.78, 3.8, 1.47), (.04, 1.15, .848), CABINET)
    b.box((-1.7575, 3.8, 1.47), (.005, 1.14, .832), MIRROR)
    for z in (1.05, 1.89):
        b.box((-1.756, 3.8, z), (.015, 1.15, .013), STEEL)
        b.rod((-1.748, 3.226, z), (-1.748, 4.374, z), .0025, CHROME, 12)
    for y in (3.067, 4.533):
        b.box((-1.79, y, 1.47), (.02, .316, .848), CABINET)
        for dy in (-.151, .151):
            b.box((-1.711, y+dy, 1.47), (.138, .014, .848), CABINET)
        for z in (1.053, 1.47, 1.887):
            b.box((-1.711, y, z), (.138, .288, .014), CABINET)
        # The top rail across each shelf back and small mounting points
        # can be seen at 01:04.5. Fastener head details are estimates.
        b.box((-1.777, y, 1.842), (.006, .288, .076), CABINET)
        for z, x in ((1.1, -1.78), (1.844, -1.774)):
            for dy in (-.098, .098):
                _turn(b, (x, y+dy, z), (1, 0, 0), (
                    (0, .007, STEEL), (.002, .007, STEEL),
                    (.003, .004, CHROME), (.002, .002, SEAL)), 10)


def _cubicles(b):
    # Closed, as seen in the mirror. Window-side cubicle has its own light.
    b.box((1.344, 3.8, 1.55), (.912, .075, 3.1), TILE)
    b.box((.838, 3.8, 2.655), (.1, 2, .89), TILE)
    for y, w in ((2.86, .12), (3.8, .12), (4.74, .12)):
        b.box((.838, y, 1.105), (.1, w, 2.21), TILE)
    for y in (3.33, 4.27):
        for dy in (-.385, .385):
            b.box((.804, y+dy, 1.105), (.07, .05, 2.21), FRAME)
        for z in (.024, 2.186):
            b.box((.804, y, z), (.07, .72, .048), FRAME)
        for dy in (-.327, .327):
            b.box((.802, y+dy, 1.105), (.046, .058, 2.106), FRAME)
        for z in (.087, .953, 2.123):
            b.box((.802, y, z), (.046, .596, .07), FRAME)
        for j in range(10):
            b.box((.803, y, .1618+.0796*j), (.018, .596, .0785), FRAME)
        b.box((.802, y, 1.538), (.008, .596, 1.1), FROST)
        for dy in (-.292, .292):
            b.box((.791, y+dy, 1.538), (.025, .012, 1.1), CABINET)
        for z in (.994, 2.082):
            b.box((.791, y, z), (.025, .572, .012), CABINET)
        for z in (.24, 1.96):
            b.cylinder((.774, y+.358, z), .0075, .122, STEEL)
            for dz in (-.041, 0, .041):
                b.cylinder((.774, y+.358, z+dz), .011, .038, CHROME, 16)
        # Curved handles and spindle plates visible directly at 01:10.5.
        b.box((.775, y-.323, .922), (.009, .037, .138), FRAME)
        _turn(b, (.772, y-.323, .944), (-1, 0, 0), (
            (0, .017, STEEL), (.004, .017, FRAME), (.007, .014, FRAME),
            (.011, .011, STEEL), (.017, .011, FRAME)), 16)
        _path(b, [(x, y+dy, z) for x, dy, z in (
            (.757, -.323, .944), (.735, -.323, .944), (.722, -.321, .94),
            (.715, -.317, .931), (.712, -.304, .902), (.714, -.294, .867),
            (.721, -.293, .839),
        )], _ellipse(.02, .024, 16), FRAME, (0, 1, 0))
    b.box((.78, 2.86, 1.32), (.016, .088, .088), FRAME)
    for y in (2.842, 2.878):
        b.box((.77, y, 1.32), (.009, .034, .057), STONE)


def build(b):
    """Append the balcony. Caller supplies floor, ceiling and bedroom wall."""
    _finishes(b)
    _envelope(b)
    _curtain(b)
    _vanity(b)
    _mirror(b)
    _cubicles(b)
