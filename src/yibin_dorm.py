"""One unassigned four-person room, in metres. No campus placement.

Y38, BV116Kq6wED6, 00:22–24 (empty inset), 00:28–46, 01:18–20 and
01:28–01:34 (empty furniture). The end captions say .8 × 1.9 m for the bed
and mention a personal .9 × 2.0 m mattress. Here the former is a nominal
sleeping surface. The outer frame, room, tile pitch and colours are estimates.
Y55, the 2024-08-28 repost dt_5524524439950959294, shows four storage
steps, but the finger pulls differ. Follow Y38 for the recessed metal cups.
Y46 describes classroom furniture. It supplies no dimensions for this room.
"""
from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from campuskit import Kit
from yibin_furniture import _ellipse, _grain, _path, _rect

WOOD = 'yb_dorm_maple'
EDGE = 'yb_dorm_edge'
BOARD = 'yb_dorm_pine'
IVORY = 'yb_dorm_cream'
STEEL = 'yb_dorm_steel'
TRIM = 'yb_dorm_frame'
WALL = 'yb_dorm_plaster'
LAMP = 'yb_dorm_diffuser'
FLOOR = 'yb_dorm_tile_'
GLASS = 'yb_dorm_clear'


class RoomKit(Kit):
    """Give each board its own cut of the packed laminate, including edge bands."""

    def __init__(self, name, collection, seed):
        super().__init__(name, collection)
        self.cuts = Random(seed)

    def mesh(self, verts, faces, mat):
        start = len(self.f)
        super().mesh(verts, faces, mat)
        if mat not in (WOOD, BOARD, EDGE):
            return
        # One sheet spans about 2.6 m along its grain. Keep the full cut,
        # including the entrance jamb, inside the image without repetition.
        low = tuple(map(min, zip(*verts)))
        extent = [max(a)-lo for a, lo in zip(zip(*verts), low)]
        length, width, _ = sorted(extent, reverse=True)
        du = self.cuts.uniform(.335, .393)
        dv = self.cuts.uniform(.88, 1.04)
        skew = self.cuts.uniform(-.009, .009)
        u = self.cuts.uniform(.004, .996-length*du)
        v = self.cuts.uniform(.028, .972-width*dv)
        for index in range(start, len(self.f)):
            points = [Vector(self.v[k]) for k in self.f[index]]
            normal = (points[1]-points[0]).cross(points[2]-points[0])
            omit = max(range(3), key=lambda a: abs(normal[a]))
            # Project the broad faces consistently, including every section
            # of the curved through-slot in a chair back.
            a, c = sorted((i for i in range(3) if i != omit),
                          key=extent.__getitem__, reverse=True)
            self.print_uv[index] = [(u+(p[a]-low[a])*du,
                                     v+(p[c]-low[c])*dv+(p[a]-low[a])*skew)
                                    for p in points]


def finishes(b):
    for name, colour, rough, metal in (
        (WOOD, '#dfb789', .43, 0), (EDGE, '#cda676', .47, 0),
        (BOARD, '#c68c56', .63, 0), (IVORY, '#eee8d6', .32, .16),
        (STEEL, '#b7b9bc', .24, .82), (TRIM, '#393b3e', .34, .41),
        (WALL, '#f1efea', .79, 0), (LAMP, '#fffcf0', .26, 0)
    ):
        mat = b.define(name, colour, rough, metal)
        if name in (WOOD, BOARD, EDGE):
            _grain(mat, colour)
        if name == LAMP:
            p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value = (1, .93, .80, 1)
            p.inputs['Emission Strength'].default_value = 14.
    for i, tint in enumerate(('#beaa92', '#b19e87', '#c2ae98', '#baa895')):
        _grain(b.define(FLOOR+str(i), tint, .34), tint)
    mat = b.define(GLASS, '#d9e6e1', .14, .78)
    tree = mat.node_tree
    surface = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]
    if surface.links[0].from_node.type == 'BSDF_PRINCIPLED':
        gloss = surface.links[0].from_node
        clear = tree.nodes.new('ShaderNodeBsdfTransparent')
        clear.inputs[0].default_value = (.978, .991, .987, 1)
        mix = tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .028
        tree.links.new(clear.outputs[0], mix.inputs[1])
        tree.links.new(gloss.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], surface)


def shell(b):
    """Doorway is at -Y. Both room and balcony floor planes are z=0."""
    b.box((0, 1, -.065), (3.84, 7.84, .09), '#8c8073')
    for side in (-1, 1):
        b.box((side*1.86, 0, 1.55), (.12, 5.6, 3.10), WALL)
        b.box((side*1.795, 0, .04), (.01, 5.6, .08), '#a2988e')
    b.box((0, 1, 3.16), (3.84, 7.84, .12), WALL)
    # Large joints with a lengthwise wood pattern visible in the 00:22.5 inset.
    rng = Random(38)
    for j in range(7):
        for i in range(20):
            w = .18 - (.002 if i%4 in (0, 3) else .0002)
            b.box((-1.71+i*.18, -2.4+j*.80, -.01), (w, .7975, .02),
                  FLOOR+str(rng.randrange(4)))
            u, v = rng.random(), rng.random()
            b.print_uv[len(b.f)-5] = [(u, v), (u, v+.4), (u+.78, v+.4), (u+.78, v)]
    b.box((0, 3.8, -.01), (3.6, 2., .02), '#c6c6c4')
    for end, half, mat in ((-1, .50, WOOD), (1, .57, TRIM)):
        y = end*2.74
        for s in (-1, 1):
            b.box((s*(.9+half/2), y, 1.55), (1.8-half, .12, 3.10), WALL)
            b.box((s*(half-.026), y, 1.215), (.052, .138, 2.43), mat)
        b.box((0, y, 2.765), (2*half, .12, .67), WALL)
        for z in (2.056, 2.404):
            b.box((0, y, z), (2*half-.104, .095, .052), mat)
        if end == -1:
            b.box((0, y, 2.23), (.895, .015, .296), '#aabfc0')
            for z in (.206, 1.004, 1.824):
                b.cylinder((-.447, y+.022, z), .008, .11, STEEL)
            b.box((0, y, 1.017), (.89, .044, 2.02), WOOD)
            b.box((.365, y+.027, .947), (.039, .012, .201), STEEL)
            b.rod((.365, y+.027, .977), (.365, y+.091, .977), .013, STEEL, 16)
            b.rod((.365, y+.091, .977), (.25, y+.091, .977), .011, STEEL, 16)
        else:
            b.box((0, y, 2.23), (1.036, .006, .296), GLASS)
            b.box((0, y, .008), (1.037, .137, .016), TRIM)
            for side in (-1, 1):
                for z in (.186, 1.82):
                    b.cylinder((side*.515, y-.024, z), .008, .105, TRIM)
                for x in (.025, .488):
                    b.box((side*x, y, 1.023), (.046, .054, 2.004), TRIM)
                b.box((side*.2565, y, 1.03), (.417, .006, 1.869), GLASS)
                for z in (.065, 1.995):
                    b.box((side*.2565, y, z), (.417, .054, .061), TRIM)
                b.box((side*.022, y-.054, 1.04), (.023, .056, .18), TRIM)
    _services(b)


def _services(b):
    # Wall-mounted split unit and short conduit above the glazed doors.
    b.box((0, 2.563, 2.777), (.935, .235, .304), IVORY)
    b.box((0, 2.446, 2.795), (.904, .02, .215), 'white')
    b.box((0, 2.445, 2.661), (.835, .021, .044), '#53514d')
    for z in (2.65, 2.668):
        b.box((0, 2.426, z), (.821, .031, .006), IVORY)
    b.box((-.626, 2.672, 2.708), (.08, .018, .08), 'white')
    _path(b, [(-.548+.078*cos(i*pi/12), 2.643, 2.711-.155*sin(i*pi/12))
              for i in range(13)], _ellipse(.011, .011, 10), IVORY, (0, 1, 0))
    b.cylinder((0, .26, 3.074), .224, .052, IVORY, 64)
    b.sphere((0, .26, 3.048), (.214, .214, .045), LAMP, 64, 12)
    # Caged ceiling fan visible at 01:18.5, modelled at rest.
    y = -.822
    b.cylinder((0, y, 3.003), .063, .194, IVORY, 32)
    b.cylinder((0, y, 2.89), .052, .132, 'white', 32)
    for i in range(3):
        a = tau*i/3
        b.box((.126*cos(a), y+.126*sin(a), 2.88), (.167, .073, .01), '#b5bab7', a+.15)
    for z, r in ((2.93, .24), (2.873, .25), (2.831, .217), (2.809, .145)):
        b.mesh([((r+u)*cos(i*tau/48), y+(r+u)*sin(i*tau/48), z+v)
                for i in range(48) for u, v in _ellipse(.005, .005, 8)],
               [(i*8+j, (i+1)%48*8+j, (i+1)%48*8+(j+1)%8, i*8+(j+1)%8)
                for i in range(48) for j in range(8)], IVORY)
    for i in range(36):
        u, v = cos(i*tau/36), sin(i*tau/36)
        _path(b, [(r*u, y+r*v, z) for r, z in
                  ((.046, 2.804), (.145, 2.809), (.217, 2.831), (.25, 2.873),
                   (.24, 2.93), (.06, 2.97))], _ellipse(.003, .003, 6), IVORY, (-v, u, 0))
    b.cylinder((0, y, 2.805), .05, .014, IVORY, 28)


def _steps(b):
    # Four 325 mm risers plus the step onto the bed, shared by both desks.
    b.box((0, .468, .033), (.431, .85, .066), EDGE)
    for i in range(4):
        z = (i+1)*.325
        front = .911-i*.208
        b.box((0, (front+.024)/2, z-.011), (.454, front-.024, .022), IVORY)
        b.box((0, front-.013, z-.17), (.441, .021, .294), WOOD)
        for s in (-1, 1):
            b.box((s*.217, front-.12, z-.1735), (.02, .200, .303), EDGE)
        b.box((0, front-.001, z-.074), (.104, .007, .041), STEEL)
        b.box((0, front+.003, z-.071), (.087, .002, .025), TRIM)
        b.box((0, front+.007, z-.063), (.086, .011, .01), STEEL)
    _path(b, [(-.127, .052, 1.30), (-.127, .052, 1.631), (-.12, .052, 1.65),
              (-.10, .052, 1.657), (.10, .052, 1.657), (.12, .052, 1.65),
              (.127, .052, 1.631), (.127, .052, 1.30)], _ellipse(.024, .024),
          IVORY, (0, 1, 0))


def _bunk(b, s):
    # 01:30.5. Long bare softwood boards rest on steel cross rails.
    cx = s*1.238
    for x in (.258, 2.218):
        for y in (.057, .91):
            # Inferred slip-on foot, rod socket and removable corner fitting.
            b.box((s*x, y, .859), (.054, .054, 1.67), IVORY)
            b.box((s*x, y, .013), (.059, .059, .026), TRIM)
            b.box((s*x, y, .027), (.058, .058, .004), '#767269')
            b.cylinder((s*x, y, 1.703), .018, .03, IVORY, 20)
            b.cylinder((s*x, y, 1.718), .012, .003, STEEL, 16)
            b.cylinder((s*x, y, 2.185), .01, .989, IVORY, 14)
            b.cylinder((s*x, y, 2.666), .015, .036, IVORY, 16)
            b.sphere((s*x, y, 2.682), (.015, .015, .006), IVORY, 16, 6)
        for z in (1.573, 1.623):
            b.rod((s*x, .936, z), (s*x, .939, z), .0085, STEEL, 16, .006)
            b.rod((s*x, .939, z), (s*x, .9396, z), .003, TRIM, 6)
        b.rod((s*x, .057, 2.676), (s*x, .91, 2.676), .009, IVORY, 12)
        b.box((s*x, .4835, 1.615), (.042, .80, .076), IVORY)
        for y in (.057, .30, .66, .91):
            b.cylinder((s*x, y, 1.797), .011, .334, IVORY)
        b.rod((s*x, .057, 1.964), (s*x, .91, 1.964), .012, IVORY, 16)
    for y in (.057, .91):
        b.rod((s*.258, y, 2.676), (s*2.218, y, 2.676), .009, IVORY, 12)
        b.box((cx, y, 1.597), (1.906, .042, .105), IVORY)
    for j in range(3):
        b.box((cx, .934, 1.56+.029*j), (1.906, .008, .01), IVORY)
    for i in range(7):
        b.box((cx+.287*(i-3), .483, 1.607), (.033, .83, .047), '#888377')
    for i in range(8):
        b.box((cx, .133+.1*i, 1.64), (1.9, .0985, .02), BOARD if i%3 else EDGE)
    # Rounded aisle guard stops short of the stair landing.
    b.box((s*1.395, .915, 1.736), (1.557, .018, .151), WOOD)
    for z in (1.662, 1.811):
        b.box((s*1.395, .915, z), (1.574, .027, .016), IVORY)
    rail = [(s*.606, .915, 1.646)]
    rail += [(s*(.679-.073*cos(i*pi/16)), .915, 1.891+.073*sin(i*pi/16))
             for i in range(9)]
    rail += [(s*(2.111+.073*sin(i*pi/16)), .915, 1.891+.073*cos(i*pi/16))
             for i in range(9)]
    rail.append((s*2.184, .915, 1.646))
    _path(b, rail, _ellipse(.026, .026), IVORY, (0, 1, 0))
    for x in (1.15, 1.64):
        b.cylinder((s*x, .915, 1.883), .009, .142, IVORY)


def _chair(b, x, y, turn):
    start = len(b.v)
    # Bent tubular legs and the oblong through-slot in the plywood back.
    b.box((x, y, .435), (.37, .367, .018), WOOD)
    for s in (-1, 1):
        a = x+s*.167
        _path(b, [(a, y+v, z) for v, z in (
            (-.188, .016), (-.164, .375), (-.156, .397), (-.14, .411),
            (-.12, .415), (.12, .415), (.14, .411), (.156, .397),
            (.164, .375), (.188, .016))], _ellipse(.022, .022, 14), STEEL)
        for v in (-.188, .188):
            b.cylinder((a, y+v, .011), .013, .022, TRIM)
        b.rod((a, y+.148, .402), (a, y+.209, .739), .01, STEEL, 14)
    for v in (-.17, .17):
        b.rod((x-.17, y+v, .231), (x+.17, y+v, .231), .008, STEEL, 14)
    rings = []
    for w, h, r, z, depth in ((.354, .305, .02, .672, .016),
                               (.354, .305, .02, .672, 0),
                               (.127, .031, .015, .773, 0),
                               (.127, .031, .015, .773, .016)):
        rings.append([(x+u, y+.164+.18*(z+v-.52)+depth, z+v)
                      for u, v in _rect(w, h, r, 7)])
    n = len(rings[0])
    b.mesh(sum(rings, []), [(i*n+j, i*n+(j+1)%n, (i+1)%4*n+(j+1)%n, (i+1)%4*n+j)
                           for i in range(4) for j in range(n)], WOOD)
    # A rigid placement after UV assignment leaves the grain fixed to the chair.
    co, si = cos(turn), sin(turn)
    for k in range(start, len(b.v)):
        u, v, z = b.v[k]
        b.v[k] = (x+(u-x)*co-(v-y)*si, y+(u-x)*si+(v-y)*co, z)


def _desk(b, s, side):
    def board(x, y, z, w, d, h, mat=WOOD):
        b.box((s*x, y, z), (w, d, h), mat)

    def lock(x, z):
        b.rod((s*x, .653, z), (s*x, .668, z), .018, STEEL, 20)
        board(x, .669, z, .003, .003, .016, TRIM)

    # Wardrobe at outer end. Stair end incorporates the short return bookcase.
    board(2.018, .348, .766, .410, .582, 1.532, EDGE)
    board(2.018, .649, .793, .398, .021, 1.466)
    lock(1.868, .821)
    board(.30, .481, .766, .020, .874, 1.532)
    board(1.804, .348, .766, .022, .599, 1.532)
    board(.274, .477, .766, .038, .884, 1.532, EDGE)
    board(.393, .639, .766, .17, .018, 1.532)
    board(1.051, .048, 1.139, 1.484, .016, .783, '#e2d4c5')
    board(1.051, .354, .738, 1.486, .60, .024)
    board(1.051, .658, .738, 1.485, .01, .024, STEEL)
    board(1.051, .072, .792, 1.485, .028, .084)
    board(1.051, .21, 1.252, 1.485, .31, .017)
    board(1.104, .21, 1.396, .017, .31, .27)
    for z in (1., 1.252):
        board(.426, .498, z, .234, .264, .017)
    board(1.59, .342, .313, .407, .585, .626, EDGE)
    board(1.59, .342, .674, .384, .585, .104, EDGE)
    board(.929, .342, .674, .890, .585, .104, EDGE)
    board(1.59, .644, .329, .395, .02, .543)
    lock(1.44, .51)
    for x, w in ((1.59, .395), (.929, .904)):
        board(x, .644, .665, w, .02, .113)
        lock(x, .681)
    for x in (.837, 1.098, 1.44):
        board(x, .0615, 1.012, .083, .011, .083, 'white')
        for off in (-.012, .012):
            board(x+off, .068, 1.026, .0035, .002, .008, TRIM)
            board(x+1.27*off, .068, 1.001, .004, .002, .008, TRIM)
    # Four independent chair poses, all tucked under the worktops.
    _chair(b, s*.937+.016*side, .633+.019*s+.011*side, .027*s+.041*side)


def pair(b, side):
    """Local X runs along the wall. Local Y goes from the wall to the aisle."""
    _steps(b)
    for s in (-1, 1):
        _bunk(b, s)
        _desk(b, s, side)
