"""Y03 activity centre. Local +X points upstage, +Y to the audience's left.

001 locates the side doors and back screen. Both plans show the two stair
recesses cut into the curved apron. The section, finishes and stage equipment
are estimates from 007 and the oblique performance view. Screens are idle.
"""
from itertools import pairwise
from math import asin, ceil, cos, sin, tau

_RADIUS = 21.80
_LIP = 8.10
_PORTAL = 11.02
_REAR = 25.56
_JAMB = 9.235
_CLEAR = 8.04


def _veneer(mat, deck):
    """Use the kit's metric planar UVs for the boards and wall panels."""
    if not getattr(mat, 'node_tree', None):
        return
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g = Graph(mat.node_tree)
    uv = g.node('TexCoord', -1570, 320, '板面米制坐标').outputs['UV']
    boards = g.node('TexBrick', -1170, 590, '舞台木地板' if deck else '台口木饰面')
    boards.offset = .41 if deck else 0.
    boards.offset_frequency = 2
    col = mat.diffuse_color
    for name, value in [('Vector', uv), ('Color1', col),
                        ('Color2', tuple(v*.89 for v in col[:3])+(1.,)),
                        ('Mortar', tuple(v*.56 for v in col[:3])+(1.,)),
                        ('Scale', 1.), ('Mortar Size', .0012 if deck else .0024),
                        ('Mortar Smooth', .64), ('Brick Width', 2.1 if deck else 1.18),
                        ('Row Height', .123 if deck else 1.01)]:
        g.set(boards.inputs[name], value)
    along = g.vec('MULTIPLY', uv, (1., 24., 1.) if deck else (20., 1., 1.), -1330, -70)
    grain = g.noise(along, 3.8, 3., -1090, -70, '木纹')
    colour = g.mix(boards.outputs['Color'], grain, .27, -735, 450, 'MULTIPLY')
    g.set(p.inputs['Base Color'], colour)
    g.set(p.inputs['Roughness'], g.remap(grain, .23, .77, .27 if deck else .4,
                                         .46 if deck else .62, -698, 80))
    relief = g.op('SUBTRACT', grain, boards.outputs['Fac'], -695, -190)
    g.set(p.inputs['Normal'], g.bump(relief, .23, .00065, -405, -170))


def _materials(b):
    for name, colour, rough, metal in (
            ('maple', '#d2a478', .35, 0.), ('panel', '#c4976e', .51, 0.),
            ('nosing', '#ac7d55', .43, 0.), ('joints', '#745641', .62, 0.),
            ('wall', '#8a715e', .81, 0.), ('metal', '#747477', .39, .68),
            ('rail', '#37373d', .38, .4), ('black', '#17171b', .65, 0.),
            ('grille', '#29292e', .74, .15), ('led', '#21242b', .48, .08),
            ('velvet', '#611a31' if b.lod == 2 else '#36101f', .92, 0.), ('legs', '#29252e', .95, 0.),
            ('lens', '#f3e9d6', .25, 0.)):
        mat = b.define('stage_'+name, colour, rough, metal)
        if b.lod < 2 and name in ('maple', 'panel'):
            _veneer(mat, name == 'maple')
        if not getattr(mat, 'node_tree', None):
            continue
        if name in ('velvet', 'legs'):
            mat['soft_fabric'] = True
            p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Sheen Weight'].default_value = .21 if name == 'velvet' else .08
            p.inputs['Sheen Tint'].default_value = mat.diffuse_color
        elif name == 'lens':
            p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value = (1., .85, .65, 1.)
            p.inputs['Emission Strength'].default_value = 2.6


def _arc(axis, angle, inset, z):
    r = _RADIUS-inset
    return _LIP+_RADIUS-r*cos(angle), axis+r*sin(angle), z


def _monitor(b, axis, z, angle):
    """A low return wedge follows the local tangent. Grille faces the performer."""
    x, y, _ = _arc(axis, angle, .455, z)

    def pt(u, v, h):
        return x+u*cos(angle)+v*sin(angle), y-u*sin(angle)+v*cos(angle), z+h

    side = ((-.249, .014), (.226, .014), (.251, .059), (-.042, .347),
            (-.184, .347), (-.249, .285))
    n = len(side)
    b.mesh([pt(u, v, h) for v in (-.336, .336) for u, h in side],
           [tuple(range(n)), tuple(reversed(range(n, 2*n)))] +
           [(j, j+n, (j+1) % n+n, (j+1) % n) for j in range(n)], 'stage_black')
    b.face([pt(u, v, h) for u, h, v in ((.238, .078, -.316), (.238, .078, .316),
                                         (-.019, .331, .316), (-.019, .331, -.316))],
           'stage_grille')
    if b.lod < 2:
        for v in (-.248, .248):
            b.box(pt(-.013, v, .008), (.357, .042, .016), 'stage_black', -angle)
        for v in (-.337, .337):
            b.box(pt(-.096, v, .156), (.174, .006, .061), 'stage_rail', -angle)
            b.box(pt(-.096, v*1.014, .154), (.141, .005, .038), 'stage_black', -angle)
        # Short patch lead to a flush floor pocket on the centre-line side.
        s = 1 if angle < 0 else -1
        b.box(pt(-.101, s*.578, .002), (.156, .234, .004), 'stage_rail', -angle)
        b.box(pt(-.101, s*.578, .004), (.141, .213, .004), 'stage_grille', -angle)
        if not b.lod:
            lead = [pt(u, s*v, h) for u, v, h in (
                (-.060, .333, .099), (-.060, .378, .099), (-.051, .409, .086),
                (-.028, .448, .041), (-.019, .485, .017), (-.030, .548, .013),
                (-.066, .583, .012), (-.111, .583, .012))]
            for a, c in pairwise(lead):
                b.rod(a, c, .006, 'stage_black', n=6)


def _apron(b, axis, floor):
    """Concentric treads and fascia. Their radial cheeks meet the deck cutouts."""
    z = floor+.90
    end, lower, upper = (asin(y/_RADIUS) for y in (9.54, 6.71, 8.02))
    edge = []

    def band(angles, a, h, c, k, mat):
        # Profile traverses from the bottom towards the top, then upstage.
        verts = [_arc(axis, t, r, s) for t in angles for r, s in ((a, h), (c, k))]
        b.mesh(verts, [(j, j+1, j+3, j+2) for j in range(0, len(verts)-2, 2)], mat)

    limits = [-end, -upper, -lower, lower, upper, end]
    for i, (start, stop) in enumerate(pairwise(limits)):
        count = ceil((stop-start)*_RADIUS/(.49 if b.lod == 2 else .17))
        if i == 2:
            count += count % 2
        angles = [start+(stop-start)*j/count for j in range(count+1)]
        inset = 0.
        if i in (1, 3):
            for j in range(5):
                h = floor+j*.18
                band(angles, inset, h, inset, h+.18, 'stage_panel')
                if j == 4:
                    break
                band(angles, inset, h+.18, inset+.24, h+.18, 'stage_maple')
                if b.lod < 2:
                    band(angles, inset+.022, h+.182, inset+.038, h+.182, 'stage_nosing')
                for t in (start, stop):
                    section = [(inset+.24, h+.18), (inset+.24, z), (inset, z)]
                    if not j:
                        section.extend(((0., z-.052), (.014, z-.052), (.014, h+.18)))
                    else:
                        section.append((inset, h+.18))
                    cheek = [_arc(axis, t, r, s) for r, s in section]
                    b.face(cheek[::-1] if t == start else cheek, 'stage_panel')
                inset += .24
        else:
            band(angles, .021, floor, .021, floor+.064, 'stage_joints')
            band(angles, .021, floor+.064, .014, floor+.064, 'stage_nosing')
            band(angles, .014, floor+.064, .014, z-.052, 'stage_panel')
            band(angles, .014, z-.052, 0., z-.052, 'stage_nosing')
            band(angles, 0., z-.052, 0., z, 'stage_maple')
            for t in (start, stop):
                # Close the recessed toe and the edge below the projecting lip.
                cap = z-.052 if abs(t) == end else floor+.18
                face = [_arc(axis, t, r, h) for r, h in (
                    (0., floor), (.021, floor), (.021, floor+.064),
                    (.014, floor+.064), (.014, cap), (0., cap))]
                b.face(face if t == start else face[::-1], 'stage_panel')
        edge.extend(_arc(axis, t, inset, z) for t in angles)
    corners = [(_PORTAL, axis+s*10., z) for s in (-1, 1)]
    b.face(corners + edge[::-1], 'stage_maple')
    for s, tip, corner in ((-1, edge[0], corners[0]), (1, edge[-1], corners[1])):
        side = [tip[:2]+(floor,), corner[:2]+(floor,), corner, tip]
        b.face(side if s < 0 else side[::-1], 'stage_panel')
        for y in (2.14, 5.94):
            t = asin(s*y/_RADIUS)
            b.box(_arc(axis, t, .018, floor+.408), (.06, .823, .684), 'stage_black', -t)
            b.box(_arc(axis, t, -.013, floor+.408), (.01, .766, .626), 'stage_grille', -t)
            if not b.lod:
                for j in range(28):
                    b.box(_arc(axis, t, -.02, floor+.115+j*.0216),
                          (.006, .756, .004), 'stage_black', -t)
            _monitor(b, axis, z, asin(s*(y-.36)/_RADIUS))


def _shell(b, axis, floor):
    z = floor+.90
    # Backstage floor and return walls. Leave both side door reveals open.
    b.box(((_PORTAL+_REAR)/2, axis, (floor+z)/2), (_REAR-_PORTAL, 28.2, .90), 'stage_maple')
    b.box((_REAR-.11, axis, (z+16.45)/2), (.22, 28.2, 16.45-z), 'stage_wall')
    for s in (-1, 1):
        y = axis+s*13.99
        for a, c, h in ((_PORTAL, 18.87, z), (18.87, 20.67, z+2.40),
                        (20.67, _REAR-.22, z)):
            b.box(((a+c)/2, y, (h+16.45)/2), (c-a, .22, 16.45-h), 'stage_wall')
        for d in (-1, 1):
            b.box((19.77+d*.44, y, z+1.17), (.877, .072, 2.34), 'stage_joints')
            if b.lod < 2:
                b.box((19.77+d*.45, y-s*.041, z+1.18), (.836, .017, 2.30), 'stage_nosing')
                b.box((19.77+d*.087, y-s*.084, z+1.075), (.033, .083, .362), 'stage_metal')
                b.box((19.77+d*.885, y-s*.079, z+1.173), (.062, .129, 2.346), 'stage_joints')
        b.box((19.77, y-s*.079, z+2.37), (1.8, .129, .06), 'stage_joints')
        if b.lod < 2:
            for a, c in ((11.65, 18.87), (20.67, _REAR-.22)):
                b.box(((a+c)/2, y-s*.117, z+.106), (c-a, .021, .212), 'stage_joints')
    # Back wall screen, idle. The narrow rectangle on 001 spans about 151 px.
    b.box((24.522, axis, z+3.52), (.276, 15.1, 7.04), 'stage_black')
    b.box((24.372, axis, z+3.67), (.024, 14.93, 6.56), 'stage_led')
    if b.lod < 2:
        for i in range(-4, 5):
            b.box((25., axis+i*1.72, z+3.52), (.68, .104, 6.92), 'stage_rail')
        b.box((24.372, axis, z+.28), (.024, 15.02, .043), 'stage_rail')


def _proscenium(b, axis, z):
    """Veneered masonry opening, bevelled soffit and unlit horizontal display."""
    top = z+8.3
    for s in (-1, 1):
        y = axis+s*(_JAMB+14.1)/2
        b.box((_PORTAL+.345, y, (top+z)/2), (.69, 14.1-_JAMB, top-z), 'stage_panel')
        if b.lod < 2:
            y = axis+s*(_JAMB+.012)
            b.box((_PORTAL+.39, y, z+3.984), (.584, .032, 7.968), 'stage_nosing')
            b.box((_PORTAL+.669, y-s*.023, z+3.984), (.061, .025, 7.968), 'stage_rail')
    b.box((_PORTAL+.345, axis, (16.50+top)/2), (.69, 28.2, 16.50-top), 'stage_panel')
    # Splayed head projects over the narrow metal capping and the display.
    profile = [(_PORTAL, top), (_PORTAL+.115, top-.35),
               (_PORTAL+.675, top-.35), (_PORTAL+.675, top)]
    b.mesh([(x, axis+dy, h) for dy in (-_JAMB, _JAMB) for x, h in profile],
           [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
            (2, 6, 7, 3), (3, 7, 4, 0)], 'stage_nosing')
    b.box((11.43, axis, top-.44), (.328, 18.43, .18), 'stage_metal')
    b.box((11.489, axis, top-.839), (.238, 18.40, .618), 'stage_black')
    b.box((11.36, axis, top-.839), (.02, 18.30, .54), 'stage_led')
    if b.lod < 2:
        for i in range(-7, 8):
            b.box((11.262, axis+i*1.18, top-.44), (.009, .013, .18), 'stage_rail')


def _traveller(b, x, y0, y1, bottom, top):
    """Pleats hanging from closely spaced carriers, weighted along the bottom.

    The depth and the gathering tape are estimated. A fold may open out as
    it descends, but the lateral position of each carrier stays fixed.
    """
    waves = round((y1-y0)/.18)
    n = waves*(18 if not b.lod else 12)
    levels = (0., .006, .011, .019, .032, .056, .094, .16, .27,
              .43, .63, .82, .93, .979, 1.)
    if b.lod:
        levels = (0., .01, .027, .06, .13, .29, .54, .78, .93, 1.)
    vertices, faces = [], []
    for j,h in enumerate(levels):
        fall = 1.-h
        for i in range(n+1):
            u = i/n
            # Alternate tightly gathered folds with wider, relaxed ones.
            a = tau*waves*u
            t = 13.6*u+.71*y0
            carrier = a+.66*sin(1.12*t)+.43*sin(2.38*t+.1)
            drift = 1.03*sin(1.61*t+.45)+.53*cos(.88*t)
            hem = .5*sin(1.24*t+.3)+.42*cos(2.81*t)
            phase = carrier+fall*drift+fall**4*.67*sin(2.26*t+.3)
            # Soft diagonal creases near the weighted returns.
            crease = .024*fall**6*sin(2.71*t+24.*h+.4*sin(a))
            fullness = .079+.015*sin(t+2.3)+.011*sin(2.69*t+h)+.012*fall
            depth = fullness*(sin(phase)+.19*sin(2*phase+.56)+.13*cos(.73*t))
            depth += crease+.017*fall*sin(.4*t+1.5*h)
            if h<.011:
                depth += .003*sin(tau*h/.022)
            v = y0+(y1-y0)*u+.044*fall*sin(tau*u)*sin(9*u+y0)
            # Bottom corners open a little under the tension of the hem.
            v += fall**2 * (.043*u**5-.063*(1.-u)**5)
            v += fall**4 * .018*sin(8.*u-9.*h)
            slack = (.033+.021*hem+.019*cos(phase)+.014*sin(.62*t))*fall**3
            vertices.append((x+depth, v, bottom+(top-bottom)*h+max(.001*fall,slack)))
            k = len(vertices)-1
            if i and j:
                faces.append((k-n-2,k-1,k,k-n-1))
    # The lower 65 mm turn behind the face. Do not extend the final
    # segment vertically through the boards at the bottom of the stage.
    k = len(vertices)
    for i in range(n+1):
        px,py,pz = vertices[i]
        vertices.append((px+.005,py,pz+.001))
        vertices.append((px+.007,py,pz+.066))
        if i:
            f=k+2*i
            faces += [(i-1,i,f,f-2),(f-2,f,f+1,f-1)]
    b.mesh(vertices,faces,'stage_velvet')


def _drape(b, x, y0, y1, bottom, top, front=False):
    """Hanging cloth with irregular pleats, a small flare and a weighted hem."""
    if front and b.lod < 2:
        return _traveller(b, x, y0, y1, bottom, top)
    steps = (8, 6, 4)[b.lod]
    waves = round((y1-y0)/(.18 if front else .28))
    n = waves*steps
    levels = ((0., .056, .33, .69, .957, 1.), (0., .31, .88, 1.), (0., 1.))[b.lod]
    points, faces = [], []
    for j, h in enumerate(levels):
        for i in range(n+1):
            u = i/n
            a = tau*waves*u
            phase = a+.36*sin(3.1*a/10+x)+.44*(1.-h)*sin(16.*u+x)
            fold = sin(phase)+.23*sin(2.*phase+.66)+.14*cos(3.2*a/10)
            depth = (.083 if front else .069)*(1.16-.29*h)
            y = y0+u*(y1-y0)+.027*sin(tau*u)*sin(4.*u+x)*(1.-h)
            hem = (.016+.013*cos(phase))*(1.-h)**10
            points.append((x+depth*fold, y, bottom+(top-bottom)*h+hem))
            if i and j:
                k = j*(n+1)+i
                faces.append((k-n-2, k-1, k, k-n-1))
    b.mesh(points, faces, 'stage_velvet' if front else 'stage_legs')


def _fly(b, axis, z):
    b.box((18.635, axis, 16.38), (13.85, 27.76, .14), 'stage_black')
    if b.lod < 2:
        for i in range(18):
            b.box((12.02+.77*i, axis, 16.23), (.083, 27.76, .16), 'stage_rail')
        for i in range(-6, 7):
            b.box((18.635, axis+i*2.17, 16.08), (13.85, .16, .14), 'stage_rail')
    for j, x in enumerate((11.96, 14.68, 17.42, 20.41, 23.13)):
        upper = z+8.90
        for s in (-1, 1):
            a = axis+s*(_CLEAR if not j else 8.26-.139*j)
            c = axis+s*(10.21 if not j else 11.38)
            _drape(b, x, min(a, c), max(a, c), z+.008, upper, front=not j)
        b.box((x+.176, axis, upper-.60), (.072, 22.86, 1.20), 'stage_black')
        b.box((x+.084, axis, upper+.064), (.31, 23.16, .128), 'stage_rail')
        if b.lod < 2:
            for dy in (-10.85, -4.34, 4.34, 10.85):
                b.cylinder((x+.08, axis+dy, (upper+16.03)/2), .017, 16.03-upper,
                           'stage_rail', n=6)
        if j == 4 or (b.lod == 2 and j > 1):
            continue
        _lights(b, axis, x+1.21, z+7.73)


def _lights(b, axis, x, z):
    """A row of work lights with fork mounts under a suspended lighting bar."""
    b.box((x, axis, z), (.17, 21.96, .14), 'stage_rail')
    for i in (-4, -1, 1, 4):
        b.box((x, axis+i*2.17, (z+16.03)/2), (.036, .036, 16.03-z), 'stage_rail')
    for j in range(-6, 7):
        y = axis+j*1.528
        if b.lod == 2:
            b.box((x, y, z-.287), (.265, .24, .49), 'stage_black')
            b.box((x, y, z-.537), (.174, .164, .013), 'stage_lens')
            continue
        n = 12 if not b.lod else 8
        for s in (-1, 1):
            b.box((x, y+s*.149, z-.213), (.062, .032, .312), 'stage_rail')
        b.rod((x, y-.179, z-.347), (x, y+.179, z-.347), .033, 'stage_metal', n=8)
        d = .141 if j % 2 else -.093
        b.rod((x-d, y, z-.163), (x+d, y, z-.58), .094, 'stage_black', n=n, r2=.14)
        b.rod((x+.92*d, y, z-.563), (x+1.075*d, y, z-.595), .151, 'stage_rail', n=n)
        b.rod((x+1.075*d, y, z-.595), (x+1.106*d, y, z-.602), .098, 'stage_lens', n=n)


def stage(b, axis, floor):
    """Append the built-in stage to a local activity-centre Kit."""
    _materials(b)
    _shell(b, axis, floor)
    _apron(b, axis, floor)
    _proscenium(b, axis, floor+.90)
    _fly(b, axis, floor+.90)
