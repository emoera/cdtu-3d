"""Balcony of the freestanding Y38 study, seen from the room looking +Y.

BV116Kq6wED6, 00:58–01:18. The taps, long basin and its two drains,
mirror flanked by shelves, drying rail and separate frosted doors belong
to this example. The film explicitly allows a reversed layout. Dimensions,
finishes, the window divisions and concealed plumbing are interpretations.
"""
from math import cos, sin, tau

from yibin_furniture import _ellipse, _loft, _path, _rect, _turn


TILE = 'yb_wash_glaze'
GROUT = 'yb_wash_grout'
STONE = 'yb_wash_counter'
FRAME = 'yb_wash_enamel'
CHROME = 'yb_wash_chrome'
STEEL = 'yb_wash_brushed'
SEAL = 'yb_wash_seal'
FROST = 'yb_wash_frost'
MIRROR = 'yb_wash_mirror'
CABINET = 'yb_wash_cabinet'
CURTAIN = 'yb_wash_curtain'


def _finishes(b):
    for name, tint, rough, metal in (
        (TILE, '#d6d3cc', .27, 0), (GROUT, '#acaaa3', .7, 0),
        (STONE, '#ecebe4', .22, 0), (FRAME, '#e5e6e0', .26, .12),
        (CHROME, '#d0d3d0', .135, .95), (STEEL, '#abaeac', .29, .88),
        (SEAL, '#43474a', .52, 0), (MIRROR, '#f0f5f4', .021, 1.),
        (CABINET, '#b2b7b9', .35, .21),
    ):
        b.define(name, tint, rough, metal)
    b.define(CURTAIN, '#4d7083', .87)['soft_fabric'] = True
    mat = b.define(FROST, '#ccd9d8', .42)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Transmission Weight'].default_value = .56


def _envelope(b):
    # Clear main opening for incident daylight. Separate high light over WC.
    for side in (-1, 1):
        b.box((side*1.865, 3.86, 1.55), (.11, 2.12, 3.1), GROUT)
        for i in range(4):
            for j in range(10):
                b.box((side*1.805, 3.05+.5*i, .155+.31*j), (.01, .498, .308), TILE)
    b.box((0, 4.86, .48), (3.62, .12, .96), TILE)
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
    x = -1.694
    _turn(b, (x, y, .81), (0, 0, 1), (
        (0, .033, SEAL), (.002, .033, SEAL), (.006, .034, CHROME),
        (.009, .029, CHROME), (.015, .026, CHROME), (.11, .021, CHROME),
        (.125, .021, CHROME), (.129, .018, STEEL), (.132, .021, CHROME),
        (.149, .021, CHROME), (.152, .019, CHROME)), 24)
    _path(b, [(x+d, y, z) for d, z in (
        (.015, .92), (.055, .91), (.087, .895), (.1, .882), (.105, .87),
    )], _ellipse(.03, .024, 16), CHROME, (0, 1, 0))
    b.rod((x+.104, y, .871), (x+.108, y, .862), .011, STEEL, 16)
    b.rod((x, y, .955), (x+.057, y, .96), .006, CHROME, 16, .004)


def _vanity(b):
    # One closed counter and inset trough. The profiles turn back down inside
    # the rim, leaving the two drains visible from above as at 01:02.5.
    shapes = (
        (.602, .598, 1.856, .012, 0, STONE),
        (.781, .598, 1.856, .012, 0, STONE),
        (.784, .622, 1.88, .014, 0, STONE),
        (.805, .622, 1.88, .014, 0, STONE),
        (.81, .612, 1.87, .010, 0, STONE),
        (.81, .389, 1.36, .012, .033, STONE),
        (.804, .378, 1.35, .010, .033, STEEL),
        (.648, .359, 1.33, .018, .033, STEEL),
        (.632, .326, 1.30, .024, .033, STEEL),
    )
    rows = [([(-1.489+dx+x, 3.8+y, z) for x, y in _rect(w, d, r)], m)
            for z, w, d, r, dx, m in shapes]
    _loft(b, rows, STONE)
    b.box((-1.788, 3.8, .837), (.024, 1.87, .054), STONE)
    for y in (3.526, 4.074):
        _tap(b, y)
        _turn(b, (-1.456, y, .632), (0, 0, 1), (
            (0, .042, STEEL), (.003, .041, CHROME), (.004, .034, CHROME),
            (.002, .029, SEAL), (.002, .021, STEEL)), 24)
        for i in range(6):
            a = i*tau/6
            b.cylinder((-1.456+.015*cos(a), y+.015*sin(a), .6343), .003, .001, SEAL)
        _path(b, [(-1.456, y, .603), (-1.456, y, .47), (-1.46, y, .45),
                  (-1.48, y, .435), (-1.5, y, .43), (-1.80, y, .43)],
              _ellipse(.045, .045, 16), FRAME, (0, 1, 0))
    b.box((-1.78, 3.8, 1.47), (.04, 1.15, .848), CABINET)
    b.box((-1.7575, 3.8, 1.47), (.005, 1.14, .838), MIRROR)
    for y in (3.067, 4.533):
        b.box((-1.79, y, 1.47), (.02, .316, .848), CABINET)
        for dy in (-.151, .151):
            b.box((-1.711, y+dy, 1.47), (.138, .014, .848), CABINET)
        for z in (1.053, 1.47, 1.887):
            b.box((-1.711, y, z), (.138, .288, .014), CABINET)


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
            b.cylinder((.774, y+.358, z), .011, .118, STEEL)
        b.rod((.78, y-.323, .944), (.737, y-.323, .944), .017, FRAME)
        b.rod((.737, y-.323, .944), (.737, y-.204, .944), .012, FRAME, 16, .008)
    b.box((.78, 2.86, 1.32), (.016, .088, .088), FRAME)
    for y in (2.842, 2.878):
        b.box((.77, y, 1.32), (.009, .034, .057), STONE)


def build(b):
    """Append the balcony. Caller supplies floor, ceiling and bedroom wall."""
    _finishes(b)
    _envelope(b)
    _curtain(b)
    _vanity(b)
    _cubicles(b)
