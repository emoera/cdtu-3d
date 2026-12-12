"""Atrium side of the ground-floor entrance, Y57 photos 1 and 2.

Looking out towards the gates, the pair of screens is on the right (-X).
Dimensions, pitch and the hidden parts of the stands are estimates. These
are separate from the terminals with scanning shelves in Y30 at 00:26.5.
"""
from math import cos, pi, sin
from random import Random

from yibin_atrium import _sweep
from yibin_gatework import _turn


def _display(b):
    """Use the blue field in the wider view. No interface text is legible."""
    from lookdev import Graph
    m = b.define('lib_display', '#167dda', .14)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Emission Color'].is_linked:
        return
    g = Graph(m.node_tree)
    uv = g.node('TexCoord', -1400, 170).outputs['UV']
    delta = g.vec('SUBTRACT', uv, (.46, .57, 0.), -1150, 170)
    r2 = g.vec('DOT_PRODUCT', delta, delta, -940, 170)
    glow = g.remap(r2, .0, .21, 1., 0., -735, 170)
    colour = g.mix((.005, .046, .505, 1.), (.005, .34, .97, 1.), glow, -502, 174)
    g.set(p.inputs['Base Color'], (.005, .012, .018, 1.))
    g.set(p.inputs['Emission Color'], colour)
    g.set(p.inputs['Emission Strength'], .31)


def _kiosk(b, x, floor):
    y, z = -13.47, floor+1.106
    c, s = cos(pi/6), sin(pi/6)

    def point(u, v, depth):
        # Measure depth perpendicular to the glass, positive into the case.
        return x+u, y+c*v-s*depth, z-s*v-c*depth

    def layer(profile, mat):
        sections = []
        for depth, width, height in profile:
            sections.append([point(i*width, j*height, depth)
                             for i,j in ((-1,-1), (1,-1), (1,1), (-1,1))])
        _sweep(b, sections, mat, False)

    # Thin metal edge between the flush black border and the sloping back.
    layer(((.0,.599,.351), (.003,.602,.354), (.017,.602,.354)), 'lib_bezel')
    layer(((.017,.602,.354), (.02,.602,.354)), 'steel')
    layer(((.02,.602,.354), (.056,.602,.354), (.082,.568,.32)), 'lib_enamel')
    uv = ((0,0), (1,0), (1,1), (0,1))
    b.print_uv[len(b.f)] = uv
    b.face([point((u-.5)*1.114, (v-.5)*.6266, -.001) for u,v in uv], 'lib_display')

    # The full top edge of the bent pedestal bears against the inclined back.
    def top(v):
        return z-(s*v+.082)/c

    profile = ((-.087,floor+.035), (.085,floor+.035), (.196,top(.196)),
               (-.182,top(-.182)), (-.182,floor+.774))
    _sweep(b, [[(x+u,y+v,h) for v,h in profile] for u in (.301,-.301)],
           'lib_enamel', False)
    b.box((x,y,floor+.004), (.748,.54,.008), 'yb_rubber')
    b.box((x,y,floor+.0215), (.766,.558,.027), 'lib_enamel')


def _stand(b, floor):
    # The white folded stand and the blue edge are clear in the higher view.
    # The print cannot be read. Leave the insert unlettered.
    x, y = -5.726, -13.308
    profile = ((-.235,.0), (.198,.0), (.198,.025), (-.192,.025),
               (.03,.43), (-.137,1.223), (-.17,1.218), (-.002,.431), (-.235,.028))
    _sweep(b, [[(x+u,y+v,floor+h) for v,h in profile] for u in (.35,-.35)],
           'lib_pearl', False)
    b.box((x,y+.029,floor+.437), (.702,.008,.013), 'lib_blue')

    def patch(u, h, width, height, mat):
        depth = .031 if mat == 'white' else .0315
        points = []
        for i,j in ((1,-1), (-1,-1), (-1,1), (1,1)):
            z = h+j*height/2
            points.append((x+u+i*width/2,y+depth-(z-.43)*.167/.793,floor+z))
        b.face(points, mat)

    # Keep only the paired blue blocks and pale yellow fields of the print.
    patch(0.,.915,.642,.539,'white')
    b.define('lib_ink', '#497395', .59)
    b.define('lib_ochre_ink', '#e4c471', .59)
    for side in (-1,1):
        for j in range(5):
            patch(side*.242,.786+.034*j,.104,.028,'lib_ink')
    patch(-.041,.884,.287,.058,'lib_ochre_ink')
    patch(-.092,.701,.074,.072,'lib_ochre_ink')


def planter_detail(b, floor):
    """Use the existing stake and stay inside the silhouette of the Y30 pot."""
    from yibin_library_hall import _blade
    x, y = -4.91, -13.11
    _turn(b, lambda u,v,h: (x+u,y+v,floor+h),
          ((0.,.108), (0.,.153), (.003,.157), (.023,.16), (.027,.157),
           (.027,.152), (.01,.149), (.008,.108)), 28 if not b.lod else 16, 'lib_pearl')

    # A denser crown and a few pendent leaves beneath it in the Y57 side view.
    rng = Random(571)
    for j in range(12):
        a = pi + j*2.4
        z = floor+.74+.79*(j/11)**.74
        base = x+.068*cos(a), y+.068*sin(a), z+.04
        b.rod((x,y,z), base, .004, 'lib_vine', 4, .003)
        _blade(b, rng, base, a, rng.uniform(.196,.24), -.16+.81*j/11)


def entrance_bay(b, floor, ceiling):
    """Stay behind the jamb and preserve the existing Y30 planter centre."""
    b.define('lib_bezel', '#111316', .16)
    b.define('lib_enamel', '#1c1c1e', .31, .34)
    _display(b)
    _stand(b, floor)
    for x in (-6.761, -8.024):
        _kiosk(b, x, floor)

    # Three bays of horizontally bedded stone, grey skirting and a concealed
    # warm strip. The jamb itself still ends at x=-5.27.
    step = (ceiling-floor-.14)/5
    for i in range(3):
        x = -5.45-(i+.5)*1.43
        b.box((x,-13.922,floor+.07), (1.427,.016,.134), 'lib_step')
        for j in range(5):
            z = floor+.14+(j+.5)*step
            b.box((x,-13.92,z), (1.427,.02,step-.004), 'lib_pier')
    for x in (-5.461,-9.729):
        b.box((x,-13.906,(ceiling+floor)/2), (.022,.012,ceiling-floor), 'silver')
    b.box((-7.595,-13.736,ceiling-.042), (4.29,.06,.084), 'lib_plaster')
    b.box((-7.595,-13.778,ceiling-.027), (4.29,.024,.054), 'lib_cove')
