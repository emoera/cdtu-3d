"""Furniture for the detached Y56 study. See docs/yibin/lecture.md.

Layout follows the 2020 pair. The lectern profiles and upholstery draw
on closer 2023/24 school views of similar rooms. All dimensions estimated.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector

from lookdev import Graph
from yibin_lecture import METAL, STAGE, TABLE, TV, _loft, _pad, _round

TOP = STAGE + .764
HIDE = 'Y56 · 主席椅软包'
VENEER = 'Y56 · 深色木饰面'
CASE = 'Y56 · 显示器后壳'


def _finishes(b):
    b.define(CASE, '#191c21', .43)
    for name, tint in ((HIDE, '#202123'), (VENEER, '#46231f')):
        mat = b.define(name, tint, .4)
        p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Roughness'].is_linked:
            continue
        g = Graph(mat.node_tree)
        pos = g.node('TexCoord', -1580, 240).outputs['Object']
        if name == HIDE:
            grain = g.noise(pos, 410., 2., -1240, -82, '皮面压纹')
            polish = g.noise(pos, 9., 2.7, -1240, 220, '软包光泽')
            p.inputs['Sheen Weight'].default_value = .11
            p.inputs['Sheen Tint'].default_value = (.21, .23, .26, 1.)
        else:
            island = g.node('NewGeometry', -1600, -155).outputs['Random Per Island']
            offset = g.vec('SCALE', (1., 5., 1.), island, -1400, -155)
            shifted = g.vec('ADD', pos, offset, -1200, 250)
            cut = g.vec('MULTIPLY', shifted, (9., 9., .8), -1000, 251)
            grain = polish = g.noise(cut, 5., 3.4, -800, 210, '立面纵切木纹')
            stain = g.remap(grain, .24, .77, .79, 1.2, -597, 523)
            g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, stain, 1., -375, 523, 'MULTIPLY'))
            p.inputs['Coat Weight'].default_value = .21
            p.inputs['Coat Roughness'].default_value = .24
        g.set(p.inputs['Roughness'], g.remap(polish, .18, .81, .31, .48, -483, 184))
        g.set(p.inputs['Normal'], g.bump(grain, .16, .00031, -477, -131))


def _lectern(b):
    x, y = -3.96, -1.68
    # Splayed foot, tapering stem and two stepped collars.
    profile = ((0, .726, .582), (.048, .726, .582), (.058, .704, .558),
               (.071, .658, .522), (.094, .658, .522), (.11, .636, .50),
               (.742, .45, .394), (.773, .528, .442), (.824, .528, .442),
               (.833, .508, .424), (.845, .528, .442), (.908, .528, .442),
               (.964, .662, .518))
    _loft(b, [[(x+a, y+c, STAGE+z) for a, c in _round(w, d, .013)]
              for z, w, d in profile], VENEER)
    _pad(b, x, y, STAGE+.99, .852, .596, .052, .015, TABLE)
    # An arched front lip stands proud of the writing surface.
    rings = []
    for i in range(-10, 11):
        top = 1.192-.048*(i/10)**2
        rings.append([(x+.0426*i, y+u, STAGE+v) for u, v in
                      ((-.298, 1.016), (-.259, 1.016), (-.259, top), (-.298, top))])
    _loft(b, rings, VENEER)
    for side in (-1, 1):
        _loft(b, [[(x+side*.408+dx, y+u, STAGE+v) for u, v in
                   ((-.259, 1.016), (.298, 1.016), (.298, 1.061), (-.259, 1.144))]
                  for dx in (-.018, .018)], VENEER)


def _trim(b, x, y, outline):
    """Closed mitred moulding with a raised bead and an inset inner edge."""
    section = ((1., 0.), (1., .012), (.98, .022), (.94, .022), (.90, .012), (.90, 0.))
    verts = [(x+u*s, y-d, .566+v*s) for s, d in section for u, v in outline]
    faces = []
    for i in range(0, len(verts), 4):
        j = (i+4) % len(verts)
        for k in range(4):
            m = (k+1) % 4
            faces.append((i+k, i+m, j+m, j+k))
    b.mesh(verts, faces, TABLE)


def _desk(b, x):
    y = -1.82
    # Three desks stand edge to edge with a fine joint between their tops.
    for sign in (-1, 1):
        b.box((x+sign*.686, y, STAGE+.345), (.084, .731, .69), VENEER)
    b.box((x, y-.337, .57), (1.288, .056, .62), VENEER)
    _trim(b, x, y-.365, ((.582, .224), (-.582, .224), (-.582, -.224), (.582, -.224)))
    _trim(b, x, y-.365, ((.243, 0.), (0., .105), (-.243, 0.), (0., -.105)))
    # Stepped nosing with a shadow line below the top.
    profile = ((-.074, 1.456, .736), (-.057, 1.456, .736), (-.051, 1.462, .75),
               (-.044, 1.462, .75), (-.038, 1.456, .74), (-.031, 1.468, .78),
               (-.009, 1.468, .78), (0, 1.453, .764))
    _loft(b, [[(x+a, y+c, TOP+z) for a, c in _round(w, d, .012)]
              for z, w, d in profile], TABLE)


def _back(b, x, y, centre):
    """Loft a padded back with rolled shoulders and curved stitched channels."""
    levels = (0, .04, .12, .24, .32, .38, .43, .462, .48, .499, .54, .58,
              .615, .638, .65, .671, .70, .765, .83, .91, .96, .982, .995, 1.)
    # A deeper headrest in the middle chair. The other two have raised wings.
    shoulder = .025 if centre else -.045
    rings = []
    for t in levels:
        cap = max(0., (t-.91)/.09)
        roll = 1.-sqrt(max(0., 1.-cap*cap))
        half = .301-.028*t-.043*roll
        z = .617+t*(.681 if centre else .641)
        rear = y+.133*t
        fade = min(1., 4*t, 6*(1-t))
        ring = []
        for i in range(-16, 17):
            u = sin(i*pi/32)
            seam = .65+.19*max(0., abs(u)-.55)
            bow = shoulder*u*u*exp(-((t-.65)/.21)**2)
            # Press the leather into the seams. Gather the insert between them.
            edge = .57+max(0., t-.70)**2*4.
            crease = exp(-((abs(u)-edge)/.065)**2)
            insert = 1. if centre else max(0., min(1., (.64-abs(u))*10))
            stitch = exp(-((t-seam)/.031)**2)+exp(-((t-.48)/.03)**2)
            gather = sin(28*u+2*t+x)*.006*exp(-((t-.57)/.115)**2)
            depth = .117+.049*u*u+.025*exp(-((t-.84)/.145)**2)
            depth -= .04*roll+.055*abs(u)**14
            depth -= (.019*crease+(.019*stitch+gather)*insert)*fade
            lift = (bow-.049*u*u*exp(-((t-.48)/.097)**2))*fade
            ring.append((x+half*u, rear-depth, z+lift))
        for u in (1., .96, .88, .55, 0., -.55, -.88, -.96, -1.):
            ring.append((x+half*u, rear-.042*u*u-.017*roll, z))
        rings.append(ring)
    _loft(b, rings, HIDE)


def _chair(b, x, y, centre):
    # Feet, seat rails and curved wooden arms, mostly hidden by the desks.
    for side in (-1, 1):
        sx = x+side*.273
        for leg in (y-.409, y-.021):
            b.box((sx, leg, STAGE+.28), (.043, .046, .56), VENEER)
        b.box((sx, y-.215, .556), (.05, .342, .058), VENEER)
        _loft(b, [[(sx+dx, y-.215+u, .777+v-.04*(u/.49)**2)
                   for u, v in _round(.49, .062, .024)]
                  for dx in (-.031, .031)], TABLE)
    _pad(b, x, y-.24, .617, .548, .506, .109, .066, HIDE)
    _back(b, x, y, centre)


def _monitor(b, x, y):
    _pad(b, x, y, TOP+.012, .253, .193, .024, .032, CASE)
    _pad(b, x, y-.054, TOP+.134, .104, .051, .22, .012, METAL)
    b.rod((x-.062, y-.034, TOP+.227), (x+.062, y-.034, TOP+.227), .027, CASE, 16)

    # The audience sees the curved back shell. The glass faces the speaker.
    def panel(profile, mat):
        rings = []
        for d, w, h, r in profile:
            rings.append([(x+a, y+d-.11*c, TOP+.237+c) for a, c in _round(w, h, r)])
        _loft(b, rings, mat)

    panel(((.049, .527, .311, .01), (.027, .527, .311, .01), (.019, .51, .3, .016),
           (-.002, .402, .206, .033), (-.012, .247, .156, .044)), CASE)
    panel(((.053, .499, .28, .004), (.049, .499, .28, .004)), TV)
    for i in range(-12, 13):
        b.box((x+.011*i, y-.014, TOP+.337), (.005, .004, .009), METAL)

    # Route a short lead into a flush cable sleeve on the desk.
    rings = []
    for i in range(17):
        t = i/16
        p = Vector((x-.072-.114*t*(2-t), y-.075*t-.022*sin(pi*t),
                    TOP+.002+.176*(1-t)-.021*sin(pi*t)))
        axis = Vector((-.228*(1-t), -.075-.022*pi*cos(pi*t),
                       -.176-.021*pi*cos(pi*t))).normalized()
        u = axis.cross(Vector((0., 1., 0.))).normalized()
        v = axis.cross(u)
        rings.append([p+.004*(u*cos(j*tau/8)+v*sin(j*tau/8)) for j in range(8)])
    _loft(b, rings, CASE)
    b.cylinder((x-.186, y-.075, TOP+.002), .028, .004, METAL, 20)


def _microphone(b, x, y):
    _pad(b, x, y, TOP+.017, .124, .167, .034, .035, CASE)
    b.cylinder((x, y, TOP+.049), .019, .03, METAL, 12, .014)
    # Bend towards the speaker. Orient the rings normal to the centreline.
    start = Vector((x, y, TOP+.064))
    across = Vector((.8, -.6, 0.))
    rings = []
    for i in range(11):
        t = i/10
        p = start+Vector((.081*t*t, .108*t*t, .252*t-.064*t*t))
        axis = Vector((.162*t, .216*t, .252-.128*t)).normalized()
        v = axis.cross(across)
        rings.append([p+.007*(across*cos(j*tau/10)+v*sin(j*tau/10)) for j in range(10)])
    _loft(b, rings, METAL)
    b.rod(p, p+.039*axis, .011, METAL, 12, .016)
    b.rod(p+.039*axis, p+.104*axis, .021, CASE, 16, .018)
    b.sphere(p+.104*axis, .018, CASE, 12, 6)


def furniture(b):
    _finishes(b)
    _lectern(b)
    for x in (-1.5, -.03, 1.44):
        _desk(b, x)
    for x, y in ((-1.04, -.815), (.042, -.838), (1.18, -.797)):
        _chair(b, x, y, abs(x) < .1)
    _monitor(b, -1.797, -1.88)
    _microphone(b, -.576, -1.853)
