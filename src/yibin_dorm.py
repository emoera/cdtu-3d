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
        (WALL, '#f1efea', .79, 0)
    ):
        mat = b.define(name, colour, rough, metal)
        if name in (WOOD, BOARD, EDGE):
            _grain(mat, colour)
    from yibin_dorm_floor import finish
    finish(b, FLOOR)


def shell(b):
    """Doorway is at -Y. Both room and balcony floor planes are z=0."""
    b.box((0, 1, -.065), (3.84, 7.84, .09), '#8c8073')
    for side in (-1, 1):
        b.box((side*1.86, 0, 1.55), (.12, 5.6, 3.10), WALL)
        b.box((side*1.795, 0, .04), (.01, 5.6, .08), '#a2988e')
    b.box((0, 1, 3.16), (3.84, 7.84, .12), WALL)
    from yibin_dorm_floor import lay
    lay(b, FLOOR)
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
            _balcony_door(b, y)
    _services(b)


def _balcony_door(b, y):
    """Y38, 00:10.5 and 00:50.5 looking out, 01:22.5 looking back."""
    from yibin_furniture import _turn

    # Thin parallel glass. Trace room reflections at both interfaces but
    # neglect the sub-mm offset of transmitted rays in this frontal view.
    tree = b.define(GLASS, '#fcfefd', .045, 1.).node_tree
    surface = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]
    gloss = surface.links[0].from_node
    if gloss.type == 'BSDF_PRINCIPLED':
        clear = tree.nodes.new('ShaderNodeBsdfTransparent')
        clear.inputs[0].default_value = (.962, .993, .979, 1)
        # Undo the Fresnel node's internal IOR flip on exit because the
        # straight-through approximation keeps the exterior angle.
        geo = tree.nodes.new('ShaderNodeNewGeometry')
        index = tree.nodes.new('ShaderNodeMapRange')
        index.inputs['To Min'].default_value = 1.52
        index.inputs['To Max'].default_value = 1/1.52
        fresnel = tree.nodes.new('ShaderNodeFresnel')
        mix = tree.nodes.new('ShaderNodeMixShader')
        tree.links.new(geo.outputs['Backfacing'], index.inputs[0])
        tree.links.new(index.outputs[0], fresnel.inputs['IOR'])
        tree.links.new(fresnel.outputs[0], mix.inputs[0])
        tree.links.new(clear.outputs[0], mix.inputs[1])
        tree.links.new(gloss.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], surface)
        for node, x, z in ((geo, -820, 530), (index, -610, 530), (fresnel, -400, 530),
                           (clear, -400, 290), (gloss, -410, 125), (mix, 10, 270)):
            node.location = (x, z)

    def glaze(x, z, w, h):
        b.box((x, y, z), (w, .006, h), GLASS)
        for s in (-1, 1):
            b.box((x+s*(w/2-.004), y, z), (.008, .029, h), 'rubber')
            b.box((x, y, z+s*(h/2-.004)), (w-.016, .029, .008), 'rubber')

    glaze(0, 2.23, 1.036, .296)
    b.box((0, y, .008), (1.036, .137, .016), TRIM)
    # Stops behind both leaves, including the overlap on the passive stile.
    for z in (.024, 2.022):
        b.box((0, y+.037, z), (1.036, .02, .016), TRIM)
    b.box((.004, y+.033, 1.023), (.032, .012, 1.982), TRIM)
    for s in (-1, 1):
        b.box((s*.509, y+.037, 1.023), (.018, .02, 1.982), TRIM)
        for x in (.025, .488):
            b.box((s*x, y, 1.023), (.046, .054, 2.004), TRIM)
        for z, h in ((.05825, .0745), (1.99475, .0605)):
            b.box((s*.2565, y, z), (.417, .054, h), TRIM)
        glaze(s*.2565, 1.03, .417, 1.869)
        for z in (.186, 1.82):
            # Inward hinges project beyond the room-side jamb.
            b.box((s*.505, y-.05, z), (.026, .046, .058), TRIM)
            _turn(b, (s*.518, y-.077, z), (0, 0, 1),
                  ((-.057, .008, STEEL), (-.054, .01, TRIM),
                   (.054, .01, TRIM), (.057, .008, STEEL)), 12)

    # Single operating leaf. Lever length, plate and hardware finishes are
    # estimates. The long paired pulls in Y55 are on a lobby entrance.
    lever = b.define('yb_dorm_lever', '#65635e', .26, .67)
    for s in (-1, 1):
        def point(x, d, z):
            return (-.026+x, y+s*d, z)

        b.box(point(0, .032, 1.016), (.035, .01, .18), lever)
        b.rod(point(0, .037, .972), point(0, .041, .972), .009, STEEL, 12)
        b.box(point(0, .041, .972), (.002, .001, .009), TRIM)
        _turn(b, point(0, .037, 1.054), (0, s, 0),
              ((0., .015, STEEL), (.006, .015, STEEL), (.008, .011, TRIM),
               (.034, .011, lever)), 12)
        _path(b, [point(x, d, 1.054) for x, d in
                  ((0., .070), (-.002, .079), (-.007, .085), (-.015, .087),
                   (-.113, .087), (-.129, .083))], _ellipse(.022, .026, 12),
              lever, (0, 0, 1))


def _split_unit(b):
    """Curved fascia and recessed outlet. No unit model is legible at 01:18.5."""
    from yibin_furniture import _loft

    case = b.define('yb_dorm_abs', '#f6f5ed', .23)
    throat = b.define('yb_dorm_duct', '#504e48', .62)

    def extrusion(left, right, profile, mat):
        _loft(b, [([(x, y, z) for y, z in profile], mat) for x in (left, right)], mat)

    # Follow the side section of the casing, leaving room for the outlet.
    body = ((2.562, 2.625), (2.662, 2.625), (2.679, 2.64), (2.679, 2.913),
            (2.666, 2.926), (2.504, 2.926), (2.478, 2.911), (2.463, 2.88),
            (2.455, 2.84), (2.455, 2.789), (2.463, 2.737), (2.474, 2.701))
    extrusion(-.437, .437, body, IVORY)
    end = body+((2.49, 2.665), (2.518, 2.64))
    for side in (-1, 1):
        rings = ((.437, 1.), (.451, 1.), (.462, .972), (.467, .903))
        _loft(b, [([(side*x, 2.562+(y-2.562)*k, 2.776+(z-2.776)*k)
                    for y, z in end], IVORY) for x, k in rings[::side]], IVORY)
    fascia = ((2.48, 2.704), (2.489, 2.918), (2.48, 2.917), (2.463, 2.906),
              (2.449, 2.88), (2.441, 2.843), (2.44, 2.811), (2.444, 2.769),
              (2.452, 2.734), (2.465, 2.706))
    _loft(b, [([(x, y+rim, z) for y, z in fascia], case)
              for x, rim in ((-.434, .009), (-.428, .002), (-.414, 0.),
                             (.414, 0.), (.428, .002), (.434, .009))], case)
    extrusion(-.419, .419, ((2.474, 2.7), (2.56, 2.625),
                            (2.565, 2.627), (2.477, 2.704)), throat)
    # Two banks of vertical guides and the curved deflector on three arms.
    for side in (-1, 1):
        for i in range(8):
            b.box((side*(.027+i*.051), 2.508, 2.671), (.004, .045, .05),
                  '#908e81', side*.28)
    for x in (-.411, 0., .411):
        b.rod((x, 2.53, 2.661), (x, 2.498, 2.643), .005, IVORY)
    extrusion(-.421, .421, ((2.466, 2.658), (2.49, 2.641), (2.514, 2.632),
                            (2.547, 2.625), (2.549, 2.63), (2.516, 2.638),
                            (2.494, 2.647), (2.469, 2.663)), case)
    b.box((-.626, 2.672, 2.708), (.08, .018, .08), 'white')
    b.box((-.626, 2.652, 2.708), (.033, .023, .042), IVORY)
    _path(b, [(-.448, 2.643, 2.725)] +
          [(-.545+.081*cos(i*pi/14), 2.643, 2.695-.161*sin(i*pi/14))
           for i in range(15)], _ellipse(.009, .009, 8), IVORY, (0, 1, 0))


def _ceiling_lamp(b):
    from yibin_furniture import _turn

    # Opal cover with a less luminous edge where the rim screens the LEDs.
    mat = b.define(LAMP, '#fffcf0', .36)
    tree = mat.node_tree
    p = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if not p.inputs['Emission Strength'].is_linked:
        p.inputs['Emission Color'].default_value = (1, .93, .80, 1)
        coords = tree.nodes.new('ShaderNodeTexCoord')
        radius = tree.nodes.new('ShaderNodeVectorMath')
        radius.operation = 'DISTANCE'
        radius.inputs[1].default_value = (0., .26, 3.045)
        falloff = tree.nodes.new('ShaderNodeMapRange')
        falloff.interpolation_type = 'SMOOTHSTEP'
        for k, value in enumerate((.135, .216, 14., .52), 1):
            falloff.inputs[k].default_value = value
        coords.location, radius.location, falloff.location = (-900, -180), (-680, -180), (-465, -180)
        tree.links.new(coords.outputs['Object'], radius.inputs[0])
        tree.links.new(radius.outputs['Value'], falloff.inputs[0])
        tree.links.new(falloff.outputs[0], p.inputs['Emission Strength'])
    _turn(b, (0., .26, 0.), (0, 0, 1),
          ((3.003, .081, LAMP), (3.006, .144, LAMP), (3.013, .183, LAMP),
           (3.021, .202, LAMP), (3.032, .212, LAMP), (3.044, .216, LAMP),
           (3.057, .216, LAMP), (3.057, .222, IVORY), (3.061, .225, IVORY),
           (3.075, .225, IVORY), (3.078, .22, IVORY), (3.078, .21, '#9f9887'),
           (3.086, .21, '#9f9887'), (3.086, .218, IVORY), (3.10, .218, IVORY)), 64)


def _services(b):
    _split_unit(b)
    _ceiling_lamp(b)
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
    """Y38 00:54.5 and 01:30.5, Y55 first image. Joints and wear inferred."""
    from yibin_furniture import _loft, _turn

    start = len(b.v)
    tube = 'yb_dorm_chair_steel'
    band = 'yb_dorm_chair_ply'
    boot = 'yb_dorm_chair_rubber'
    b.define(band, '#bd9064', .52)
    b.define(boot, '#423f39', .69)
    tree = b.define(tube, '#c6c6c3', .29, .76).node_tree
    steel = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if not steel.inputs['Roughness'].is_linked:
        # Patchy polish on the tubes. Object coordinates keep the marks on
        # the metal when moving a bed group and avoid seams at each bend.
        coord = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 19
        noise.inputs['Detail'].default_value = 4
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        for node, dx in ((coord, 860), (noise, 640), (ramp, 370)):
            node.location = (steel.location.x-dx, steel.location.y)
        for stop, pos, rough in zip(ramp.color_ramp.elements, (.29, .71), (.227, .331)):
            stop.position = pos
            stop.color = (rough, rough, rough, 1)
        tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], steel.inputs['Roughness'])

    # Rolled edges on the 18 mm seat. Keep the same footprint and height.
    seat = []
    for z, inset, mat in ((.426, .003, WOOD), (.427, .0008, WOOD),
                          (.429, 0, band), (.441, 0, band),
                          (.443, .0008, band), (.444, .003, WOOD)):
        seat_rim = _rect(.370-2*inset, .367-2*inset, .042-inset, 6)
        seat.append(([(x+u, y+v, z) for u, v in seat_rim], mat))
    _loft(b, seat, WOOD)

    def back(u, z):
        return y+.164+.18*(z-.52)-.009*(u/.177)**2

    for s in (-1, 1):
        a = x+s*.167
        # Smooth 44 mm shoulders. A short straight tangency on each end
        # keeps the cross section circular through the bend.
        bow = [(.188, .016), (.165, .357)]
        bow += [(.120+.044*cos(j*pi/16), .371+.044*sin(j*pi/16))
                for j in range(9)]
        bow.append((.106, .415))
        _path(b, [(a, y-v, z) for v, z in bow] +
              [(a, y+v, z) for v, z in reversed(bow)], _ellipse(.022, .022, 16), tube)
        for end in (-1, 1):
            # Tapered elastomer sleeve with a worn heel and raised top lip.
            _turn(b, (a, y+end*.188, 0), (0, 0, 1),
                  ((0, .012, 'rubber'), (.002, .014, 'rubber'),
                   (.005, .014, boot), (.020, .013, boot),
                   (.021, .014, boot), (.023, .014, boot), (.024, .012, boot)), 14)
        # The back posts curl around the seat instead of piercing it. Fix
        # them to the sitting side of the back, keeping the rear face clear.
        u = s*.158
        post = [(a, y+v, z) for v, z in ((.168, .34), (.184, .376),
                                         (.19, .4), (.192, .422), (.191, .445),
                                         (.186, .462), (.176, .478))]
        post += [(x+s*.163, y+.156, .495), (x+s*.160, y+.148, .505)]
        post += [(x+u, back(u, z)-.012, z) for z in (.517, .531, .705)]
        _path(b, post, _ellipse(.020, .020, 14), tube)
        for z in (.548, .68):
            _turn(b, (x+u, back(u, z), z), (0, -1, .18),
                  ((-.001, .011, STEEL), (.002, .011, STEEL), (.006, .009, tube)), 12)
        b.rod(post[-1], (x+u, back(u, .708)-.012, .708), .010, TRIM, 14, .008)
    for end in (-1, 1):
        v = y+end*.173
        # Flare each end into the leg at the height of the stretcher.
        _turn(b, (x, v, .231), (1, 0, 0),
              ((-.162, .010, STEEL), (-.156, .009, tube), (-.152, .008, tube),
               (.152, .008, tube), (.156, .009, tube), (.162, .010, STEEL)), 14)

    # Wrap the bevels into the handhold. The two broad faces and their
    # curved returns form a single board with one continuous cut of laminate.
    def rim(slot, inset):
        w, h, r, z = (.127, .031, .015, .773) if slot else (.354, .305, .02, .672)
        return [(u, z+v) for u, v in _rect(w-2*inset, h-2*inset, r-inset, 5, 6)]

    rows = []
    for slot in (False, True):
        sign = -1 if slot else 1
        for depth, inset in ((.016, .006), (.016, .003), (.015, .0008), (.013, 0),
                             (.003, 0), (.001, .0008), (0, .003), (0, .006)):
            rows.append((rim(slot, sign*inset), .016-depth if slot else depth,
                         band if 0 < depth < .016 else WOOD))
        for t in (.25, .5, .75):
            middle = [((1-t)*u+t*a, (1-t)*z+t*c)
                      for (u, z), (a, c) in zip(rim(slot, sign*.006), rim(not slot, -sign*.006))]
            rows.append((middle, .016 if slot else 0, WOOD))
    n = len(rows[0][0])
    first = len(b.f)
    b.mesh([(x+u, back(u, z)+depth, z) for row, depth, _ in rows for u, z in row],
           [(i*n+j, i*n+(j+1)%n, (i+1)%len(rows)*n+(j+1)%n, (i+1)%len(rows)*n+j)
            for i in range(len(rows)) for j in range(n)], WOOD)
    b.indices[first:] = [b.slots[mat] for _, _, mat in rows for _ in range(n)]

    # A rigid placement after UV assignment leaves the grain fixed to the chair.
    co, si = cos(turn), sin(turn)
    for k in range(start, len(b.v)):
        u, v, z = b.v[k]
        b.v[k] = (x+(u-x)*co-(v-y)*si, y+(u-x)*si+(v-y)*co, z)


def _desk(b, s, side):
    def board(x, y, z, w, d, h, mat=WOOD):
        b.box((s*x, y, z), (w, d, h), mat)

    def lock(x, z, face=.654):
        from yibin_furniture import _loft
        # Y38 00:28.5. Infer the stepped bezel and inset keyway.
        profile = ((-.001, .018, TRIM), (.001, .018, TRIM),
                   (.002, .018, STEEL), (.004, .016, STEEL), (.005, .012, STEEL),
                   (.009, .012, STEEL), (.0105, .011, STEEL), (.0105, .009, TRIM),
                   (.010, .008, TRIM), (.010, .0075, STEEL), (.0104, .007, STEEL))
        rows = [(depth, _ellipse(2*r, 2*r, 16), mat) for depth, r, mat in profile]
        rows += [(.0104, _ellipse(.003, .011, 16), STEEL),
                 (.008, _ellipse(.0025, .010, 16), 'black')]
        _loft(b, [([(s*x+u, face+d, z-v) for u, v in rim], mat)
                  for d, rim, mat in rows], TRIM)

    # Wardrobe at outer end. Stair end incorporates the short return bookcase.
    board(2.018, .348, .766, .410, .582, 1.532, EDGE)
    board(2.018, .649, .793, .398, .021, 1.466)
    lock(1.868, .821, face=.6595)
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
