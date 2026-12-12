"""Ground floor of the Yibin library, local metres.

Y30 at 00:10.5 shows a tall white planter, foliage climbing a dark support
and grey skirting below pale stone. The plants at 00:11 are denser. The
species, pot profile, stone cuts and ceiling junction are interpretations.
"""
from math import cos, pi, sin, tau
from random import Random


def _stone(b):
    """Pale horizontal beds, with a different slice of stone on each course."""
    from lookdev import Graph
    from yibin_lobby import _stone_cut
    m = b.define('lib_pier', '#e5e1d8', .276)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Base Color'].is_linked:
        return
    g = Graph(m.node_tree)
    pos = g.node('TexCoord', -2780, 640).outputs['Object']
    cut = _stone_cut(g, pos)
    planes = g.vec('MULTIPLY', cut, (1.2, 1.16, 7.4), -1660, 470)
    bands = g.noise(planes, 1.76, 4.2, -1330, 470, '石材层理')
    pattern = g.remap(bands, .30, .69, .87, 1.12, -977, 470)
    tone = g.mix(m.diffuse_color, pattern, .82, -639, 455, 'MULTIPLY')
    g.set(p.inputs['Base Color'], tone)
    g.set(p.inputs['Roughness'], g.remap(bands, .25, .74, .212, .34, -642, 168))


def column(b, x, y, width, floor, ceiling, stone):
    if b.lod == 2:
        b.box((x, y, (floor+ceiling)/2), (width, width, ceiling-floor), stone)
        return

    # Chamfer the vertical arrises and return the edges of each panel into
    # real joints. The backing continues through the recess at the soffit.
    def course(low, high, inset, mat):
        r = width/2-inset
        if b.lod:
            b.box((x, y, (low+high)/2), (2*r, 2*r, high-low), mat)
            return
        vertices, faces = [], []
        for h, a in ((low, r-.004), (low+.004, r), (high-.004, r), (high, r-.004)):
            k = len(vertices)
            c = a-.009
            vertices.extend((x+u, y+v, h) for u,v in (
                (-a,-c), (-c,-a), (c,-a), (a,-c), (a,c), (c,a), (-c,a), (-a,c)))
            if k:
                for i in range(8):
                    j = (i+1) % 8
                    faces.append((k-8+i, k-8+j, k+j, k+i))
        faces.extend((tuple(reversed(range(8))), tuple(range(k, k+8))))
        b.mesh(vertices, faces, mat)

    _stone(b)
    b.box((x, y, (floor+ceiling)/2), (width-.042, width-.042, ceiling-floor), 'lib_plaster')
    course(floor+.008, floor+.138, .005, 'lib_step')
    step = (ceiling-.035-floor-.143)/5
    for i in range(5):
        low = floor+.143+i*step
        course(low, low+step-.004, 0, 'lib_pier')
    course(ceiling-.013, ceiling, .007, 'silver')


def _leaf_material(b):
    from lookdev import Graph
    m = b.define('lib_pothos', '#568035', .396)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Base Color'].is_linked:
        return
    m['soft_fabric'] = True  # smooth only the connected faces of each blade
    g = Graph(m.node_tree)
    xyz = g.node('TexCoord', -1720, 170)
    leaf = g.node('NewGeometry', -1500, 590).outputs['Random Per Island']
    green = g.mix((.024,.092,.015,1.), (.15,.312,.041,1.), leaf, -1080, 590)
    patches = g.noise(xyz.outputs['Object'], 31., 2.2, -1410, 306, '叶面斑纹')
    flecks = g.remap(patches, .46, .78, 0., .37, -1090, 320)
    green = g.mix(green, (.278,.401,.072,1.), flecks, -800, 445)
    axis = g.node('SeparateXYZ', -1430, -65)
    g.set(axis.inputs[0], xyz.outputs['UV'])
    distance = g.op('ABSOLUTE', axis.outputs[0], 0, -1130, -65)
    rib = g.remap(distance, .003, .023, 1., 0., -869, -65, '叶片中脉')
    green = g.mix(green, (.339,.458,.119,1.), rib, -553, 420)
    g.set(p.inputs['Base Color'], green)
    g.set(p.inputs['Normal'], g.bump(rib, .38, .00046, -517, -120))
    g.set(p.inputs['Roughness'], g.remap(patches, .31, .77, .32, .49, -543, 140))
    back = g.node('BsdfTranslucent', 26, -230, '叶背透光')
    g.set(back.inputs[0], green)
    mix = g.node('MixShader', 328, 176)
    for i, socket in enumerate((.24, p.outputs[0], back.outputs[0])):
        g.set(mix.inputs[i], socket)
    output = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    output.location = (573, 175)
    g.set(output.inputs[0], mix.outputs[0])


def _blade(b, rng, origin, angle, length, lift):
    """Sweep a cupped, twisting blade along a curved midrib, down to one tip."""
    x, y, z = origin
    c, s = cos(angle), sin(angle)
    bend = rng.uniform(.98, 1.68)
    twist = rng.uniform(-.68, .68)
    width = length*rng.uniform(.31, .431)
    curl = rng.uniform(.13, .29)
    rows = (.105, .29, .50, .71, .87) if not b.lod else (.17, .405, .73)
    sides = (-1., -.53, 0., .53, 1.) if not b.lod else (-1., 0., 1.)
    n = len(sides)
    verts, uv, faces = [origin], [(0., 0.)], []
    for t in (*rows, 1.):
        slope = lift-bend*t
        along = length*(sin(lift)-sin(slope))/bend
        rise = length*(cos(slope)-cos(lift))/bend
        k = len(verts)
        if t == 1.:
            verts.append((x+c*along, y+s*along, z+rise))
            uv.append((0., t))
        else:
            spread = sin(pi*t)**.65*(1.33-.79*t)
            roll = twist*(t+.28)
            for side in sides:
                u = side*spread
                offset = width*u
                dip = width*side*u*(curl+.065*sin(10*t+side))
                across = offset*cos(roll)+dip*sin(roll)
                high = offset*sin(roll)-dip*cos(roll)
                # The two lobes turn back on either side of the petiole.
                fwd = along-high*sin(slope)-length*abs(u)*max(.0, .24-.86*t)
                verts.append((x+c*fwd-s*across, y+s*fwd+c*across,
                              z+rise+high*cos(slope)))
                uv.append((u, t))
        for j in range(n-1):
            a = k-n+j
            if k == 1:
                faces.append((0, k+j, k+j+1))
            elif t == 1.:
                faces.append((a, k, a+1))
            else:
                faces.append((a, k+j, k+j+1, a+1))
    for i, face in enumerate(faces):
        b.print_uv[len(b.f)+i] = [uv[v] for v in face]
    b.mesh(verts, faces, 'lib_pothos')


def _loam(b):
    from lookdev import Graph
    m = b.define('lib_loam', '#4d3a29', .94)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Base Color'].is_linked:
        return
    g = Graph(m.node_tree)
    pos = g.node('TexCoord', -1370, 335).outputs['Object']
    grain = g.noise(pos, 144., 3.2, -1050, 334, '盆土颗粒')
    flecks = g.remap(grain, .32, .78, 0., 1., -780, 380)
    tone = g.mix((.023,.014,.008,1.), (.166,.094,.039,1.), flecks, -516, 410)
    g.set(p.inputs['Base Color'], tone)
    g.set(p.inputs['Normal'], g.bump(grain, .63, .003, -481, 133))


def _planter(b, x, y, floor):
    from yibin_gatework import _turn

    # White glazed body with a recessed foot, a flared lip and an
    # inner return down to the planting medium, 37 mm below the rim.
    n = 28 if not b.lod else 16
    profile = ((0.,.098), (0.,.106), (.003,.109), (.012,.109), (.016,.116),
               (.022,.119), (.047,.122), (.502,.165), (.538,.168), (.548,.171),
               (.556,.171), (.561,.168), (.562,.164), (.562,.158), (.56,.155),
               (.555,.154), (.537,.154), (.504,.151), (.026,.105))
    if b.lod:
        profile = tuple(profile[i] for i in (0, 1, 3, 5, 6, 8, 10, 12, 13, 15, 17, 18))
    _turn(b, lambda u,v,z: (x+u,y+v,floor+z), profile, n, 'lib_ceramic')
    b.cylinder((x,y,floor+.2725), .106, .505, 'lib_loam', n, .154)
    if not b.lod:
        rng = Random(349+int(10*x))
        for j in range(19):
            angle, radius = tau*rng.random(), rng.uniform(.032,.137)
            point = (x+radius*cos(angle), y+radius*sin(angle), floor+.525)
            size = rng.uniform(.005,.013)
            b.sphere(point, (size,.77*size,.53*size), 'lib_loam' if j%3 else 'soil', 5, 2)


def plants(b, floor):
    from yibin_gatework import _smooth
    _leaf_material(b)
    _loam(b)
    _smooth(b, 'lib_ceramic', '#efeee9', .265, .23)
    b.define('lib_vine', '#78903e', .59)
    facets = 3 if b.lod else 4
    rng = Random(105)
    for x,y in ((-5.76,12.85), (5.76,12.85), (-4.91,-13.11), (6.79,-13.11)):
        _planter(b, x, y, floor)
        height = rng.uniform(1.05, 1.21)
        z = floor+.525
        b.cylinder((x,y,z+.46*height), .033, height, 'yb_stacks', 9, .024)
        for vine in range(3):
            turn = vine*tau/3+rng.uniform(-.43,.43)
            count = (16 if y>0 else 13)-2*vine
            last = (x+.033*cos(turn), y+.033*sin(turn), z-.018)
            for j in range(count):
                # Crowded new growth near the top and longer internodes
                # nearer the pot. The growing tips lean away from the stake.
                t = 1-(1-(j+1)/count)**1.43
                turn += rng.uniform(.47,.95)
                radius = .038-.01*t+.049*t**5
                node = (x+radius*cos(turn), y+radius*sin(turn),
                        z+height*(1-.063*vine)*t)
                b.rod(last, node, .008, 'lib_vine', facets, .007)
                last = node
                a = turn+rng.uniform(-.98,.98)
                reach = rng.uniform(.072,.149)
                base = (node[0]+reach*cos(a), node[1]+reach*sin(a),
                        node[2]+rng.uniform(.016,.079)+.044*t)
                b.rod(node, base, .0046, 'lib_vine', facets, .003)
                length = rng.uniform(.219,.292)*(1.-.186*t**4)
                _blade(b, rng, base, a+rng.uniform(-.47,.47), length,
                       rng.uniform(-.31,.37)+.74*t**5)
