"""Y64 · candidate library lecture hall, local study in metres.

Origin below the centre of the main screen at the finished stage, audience
looking along +Y, +X to their right. See tools/fit_yibin_forum.py for the
photographic scale assumption. No campus placement or event imagery.
"""
from math import cos, pi, sin, sqrt

from campuskit import Kit, linear
from lookdev import Graph
from yibin_forum_rows import DEPTH, FLOOR_Z, HALF, ROWS, STAGE_DEPTH, level

# Nominal values derived from the photographic study. All hidden returns,
# the rear aisle, service doors and sound/lighting hardware are estimates.
SCREEN = (6.1233, 2.6976, .7381)
SOFFIT = 3.50
HEIGHT = 4.64
FLOOR = 'Y64 · 橡木地板'
SLOTTED = 'Y64 · 竖纹吸声板'
LINING = 'Y64 · 背景墙'
VENEER = 'Y64 · 浅木饰面'
BRASS = 'Y64 · 浅金台口'
DEEP = 'Y64 · 深红木饰面'
CHAIR = 'Y64 · 黑色软包'
CLOTH = 'Y64 · 音箱网面'
BLACK = 'Y64 · 黑漆'
TRIM = 'Y64 · 金属收边'
DISPLAY = 'Y64 · 主屏息屏'
TV = 'Y64 · 侧屏息屏'
PLASTER = 'Y64 · 哑白吊顶'
LIGHT = 'Y64 · 筒灯'
STRIP = 'Y64 · 隐藏灯带'
MARK = 'Y64 · 指示灯'


def finishes():
    b = Kit()
    for name, color, rough, metal in (
        (FLOOR, '#d7a271', .41, 0.),
        (SLOTTED, '#cb965f', .52, 0.),
        (LINING, '#cbc6bd', .58, 0.),
        (VENEER, '#cc8c50', .44, 0.),
        (BRASS, '#d9b872', .46, .162),
        (DEEP, '#441817', .29, 0.),
        (CHAIR, '#27231f', .43, 0.),
        (CLOTH, '#1d1b1a', .60, 0.),
        (BLACK, '#181819', .39, .29),
        (TRIM, '#c0af98', .31, .67),
        (DISPLAY, '#22252c', .49, 0.),
        (TV, '#111217', .17, 0.),
        (PLASTER, '#f0eee8', .69, 0.),
        (LIGHT, '#fffaf4', .24, 0.),
        (STRIP, '#fff4de', .32, 0.),
        (MARK, '#caffcb', .40, 0.),
    ):
        mat = b.define(name, color, rough, metal)
        g = Graph(mat.node_tree)
        p = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if name in (STRIP, LIGHT, MARK):
            g.set(p.inputs['Emission Color'], mat.diffuse_color)
            g.set(p.inputs['Emission Strength'], {STRIP: 27., LIGHT: 13., MARK: 2.}[name])
        if name in (TV, DEEP):
            g.set(p.inputs['Coat Weight'], .45)
            g.set(p.inputs['Coat Roughness'], .14)
        if name in (SLOTTED, VENEER, DEEP, FLOOR, BRASS, LINING, CHAIR, CLOTH, PLASTER):
            vec = g.node('TexCoord', -1610, 110).outputs['Object']
            if name in (SLOTTED, VENEER, DEEP, FLOOR):
                scale = (1.9, 52., 5.) if name == FLOOR else (42., 46., 2.)
                vec = g.vec('MULTIPLY', vec, scale, -1360, 140)
                tex = g.noise(vec, 1.44, 3., -1040, 130, '顺纹')
                amount = g.remap(tex, .24, .76, .77, 1.16, -772, 265)
                base = mat.diffuse_color
                if name == FLOOR:
                    brick = g.node('TexBrick', -1190, 605, '错缝薄木板')
                    brick.offset = .34
                    brick.offset_frequency = 3
                    for k, v in [('Vector', g.node('TexCoord', -1470, 627).outputs['Object']),
                                 ('Scale', 1.), ('Mortar Size', .0006), ('Brick Width', 1.13),
                                 ('Row Height', .109), ('Color1', linear('#d09868')),
                                 ('Color2', linear('#e6b886')), ('Mortar', linear('#a57655'))]:
                        g.set(brick.inputs[k], v)
                    base = brick.outputs['Color']
                g.set(p.inputs['Base Color'], g.mix(base, amount, 1., -401, 309, 'MULTIPLY'))
            else:
                scale = 270. if name in (CHAIR, CLOTH) else 8.
                tex = g.noise(vec, scale, 2., -906, 132, '织面与漆面起伏')
                g.set(p.inputs['Roughness'], g.remap(tex, .23, .78, rough-.09, rough+.09, -510, 190))
            g.set(p.inputs['Normal'], g.bump(tex, .16, .00058, -332, -158))


def sweep(b, rings, mat):
    """Closed loft. Each section winds CCW as seen from the end of the sweep."""
    n, m = len(rings[0]), len(rings)
    faces = [tuple(reversed(range(n))), tuple(range(n*(m-1), n*m))]
    for i in range(0, n*(m-1), n):
        for j in range(n):
            k, nxt = i+j, i+(j+1) % n
            faces.append((k, nxt, nxt+n, k+n))
    b.mesh([p for ring in rings for p in ring], faces, mat)


def arc(x, centre, radius):
    """Signed distance from the screen; the crown projects towards the audience."""
    return centre + sqrt(radius*radius - x*x) - radius


def ribbon(b, half, profile, mat, count=96):
    """Section entries are (centre depth, radius, z), ordered CCW in y/z."""
    rings = []
    for i in range(count+1):
        x = (2.*i/count - 1.) * half
        rings.append([(x, -arc(x, d, r) if r else -d, z) for d, r, z in profile])
    sweep(b, rings, mat)


# The stage is narrower than the seating area. The side returns hide the
# transition from one width to the other in the oblique reference.
WING = 7.212
APRON = 12.686
WALL = .15
TABLE_X = .307
TABLE_Y = -2.35
TABLE_W = 6.295
ARRAY_X = 5.10
ARRAY_Y = -2.76


def deck(b):
    b.box((0., (WALL-DEPTH)*.5, FLOOR_Z-.12), (2*HALF, DEPTH+WALL, .24), FLOOR)
    d = STAGE_DEPTH
    for offset, z0, z1, mat in (
        (0., FLOOR_Z, -.036, VENEER), (.017, -.036, -.012, TRIM),
        (.021, -.012, 0., FLOOR),
    ):
        ribbon(b, WING, [(d+offset, APRON, z0), (-WALL, 0., z0),
                         (-WALL, 0., z1), (d+offset, APRON, z1)], mat)
    # Short treads at either end of the raised apron, as glimpsed in Y37.
    for side in (-1, 1):
        for i in range(1, 3):
            top = FLOOR_Z*i/3
            rings = []
            for j in range(9):
                x = (WING-.94+j*.94/8)*side
                y = -arc(x, d, APRON) - .26*i
                rings.append([(x, y, FLOOR_Z), (x, y+.26, FLOOR_Z),
                              (x, y+.26, top), (x, y, top)])
            sweep(b, rings[::side], FLOOR)
            sweep(b, [[(x, y+u, top+z) for u, z in
                       ((-.003, -.023), (.012, -.023), (.012, .001), (-.003, .001))]
                      for ((x, y, _), *_) in rings[::side]], TRIM)


def door(b, x, y, z, rot, width):
    c, s = cos(rot), sin(rot)

    def add(u, v, h, w, d, t, mat):
        b.box((x+c*u-s*v, y+s*u+c*v, z+h), (w, d, t), mat, rot)

    add(0., 0., 1.025, width, .058, 2.05, VENEER)
    for side in (-1, 1):
        add(side*(width/2+.017), -.04, 1.029, .039, .144, 2.058, VENEER)
    add(0., -.041, 2.075, width+.074, .149, .042, VENEER)
    add(width*.36, -.039, .931, .047, .026, .139, TRIM)
    add(width*.33, -.087, .944, .094, .024, .019, TRIM)
    add(width*.36, -.067, .944, .018, .057, .021, TRIM)
    add(0., -.025, 2.202, .28, .053, .126, '#245c3c')
    add(-.035, -.054, 2.202, .054, .009, .069, MARK)
    add(.055, -.054, 2.202, .078, .009, .014, MARK)


def walls(b):
    # Shallow joints, skirting and the narrow band above the display.
    b.box((0., WALL+.09, SOFFIT*.5), (2.*WING, .11, SOFFIT), '#8c8076')
    for j in range(12):
        w = WING/6.
        x = (j-5.5)*w
        for h0, h1 in ((.083, SOFFIT-.663), (SOFFIT-.663, SOFFIT)):
            b.box((x, WALL+.018, (h0+h1)*.5), (w-.0028, .036, h1-h0-.0028), LINING)
    b.box((0., WALL+.012, .041), (2*WING, .043, .082), TRIM)
    for s in (-1, 1):
        x = s*WING
        cut = arc(x, STAGE_DEPTH, APRON)
        b.box((x+s*.072, (WALL-cut)*.5, HEIGHT*.5), (.144, WALL+cut, HEIGHT), VENEER)
        door(b, x+s*.015, -.342, 0., -s*pi/2, .88)
        b.box((s*(HALF+WING)*.5, -cut+.063, HEIGHT*.5),
              (HALF-WING, .126, HEIGHT-2*FLOOR_Z), SLOTTED)
        b.box((s*(HALF+.067), -(DEPTH+cut)*.5, HEIGHT*.5),
              (.128, DEPTH-cut, HEIGHT-2*FLOOR_Z), '#c79059')
        # Keep the fine acoustic battens as individual solids. Their grooves
        # stay legible at grazing incidence in the reverse view.
        count = round((DEPTH-cut)/.052)
        pitch = (DEPTH-cut)/count
        for j in range(count):
            b.box((s*(HALF+.001), -cut-(j+.5)*pitch, HEIGHT*.5),
                  (.005, pitch-.0019, HEIGHT-2*FLOOR_Z), SLOTTED)
        # Splayed transition and wall mount by the side monitor.
        span = -5.14 + cut
        ramp = []
        for a in (0., 1.):
            v = -cut+a*span
            u = s*(WING+(HALF-WING)*a)
            ramp.append([(u+s*i, v, h) for i, h in
                         ((0., FLOOR_Z), (.121, FLOOR_Z), (.121, HEIGHT), (0., HEIGHT))])
        sweep(b, ramp if s > 0 else [ring[::-1] for ring in ramp], SLOTTED)
    b.box((0., -DEPTH-.07, HEIGHT*.5), (2*HALF, .14, HEIGHT-2*FLOOR_Z), VENEER)
    for i in range(12):
        b.box(((i-5.5)*HALF/6, -DEPTH+.026, HEIGHT*.5),
              (HALF/6-.004, .052, HEIGHT-2*FLOOR_Z), SLOTTED)


def gallery(b):
    # Y37 suggests a shallow central return beneath the rear light slot.
    # Leave its finish blank. The lettering and location are unconfirmed.
    z, width = level(len(ROWS)-1), 8.96
    height = LIP_Z-z-.044
    b.box((0., -DEPTH+.112, z+height*.5), (width, .13, height), VENEER)
    for i in range(8):
        b.box(((i-3.5)*width/8, -DEPTH+.191, z+height*.5),
              (width/8-.004, .036, height), SLOTTED)
    b.box((0., -DEPTH+.182, z+.051), (width, .064, .102), TRIM)
    for side in (-1, 1):
        b.box((side*(width/2+.036), -DEPTH+.084, z+height*.5), (.036, .067, height), TRIM)
        door(b, side*5.88, -DEPTH+.091, z, 0., 1.093)


def displays(b):
    w, h, low = SCREEN
    z = low+h*.5
    b.box((0., WALL*.5, z), (w, WALL, h), BLACK)
    b.box((0., -.003, z), (w-.118, .006, h-.118), DISPLAY)
    for s in (-1, 1):
        angle = -s*.92
        x, y, z = s*7.42, -4.27, 2.63
        b.box((x, y, z), (1.28, .066, .742), BLACK, angle)
        b.box((x+.036*sin(angle), y-.036*cos(angle), z), (1.245, .008, .708), TV, angle)
        b.box((s*8.93, y+.138, z), (.064, .26, .28), BLACK)
        for dz in (-.085, .085):
            b.rod((s*8.93, y+.139, z+dz), (x, y+.029, z+dz), .019, BLACK)


def arrays(b):
    for side in (-1, 1):
        x = ARRAY_X*side
        y = ARRAY_Y
        b.cylinder((x, y, SOFFIT-.18), .023, .36, BLACK, 16)
        b.box((x, y, SOFFIT-.32), (.61, .42, .025), BLACK)
        for s in (-1, 1):
            b.rod((x, y, SOFFIT-.228), (x+s*.25, y, SOFFIT-.319), .011, TRIM, 8)
        z = SOFFIT-.354
        # Aim successive cabinets progressively down towards the front rows.
        # Share the lower front edge as the hinge of the next box.
        y -= .202
        for h, angle in ((.36, .01), (.21, .08), (.203, .17), (.19, .34), (.175, .58)):
            c, s = cos(angle), sin(angle)

            def box(xx, dy, dz, width, depth, height, mat):
                rings = []
                for u in (-width/2, width/2):
                    rings.append([(x+xx+u, y+c*v-s*w, z+s*v+c*w)
                                  for v, w in ((dy-depth/2, dz-height/2), (dy+depth/2, dz-height/2),
                                               (dy+depth/2, dz+height/2), (dy-depth/2, dz+height/2))])
                sweep(b, rings, mat)

            box(0., .19, -.5*h, .60, .38, h-.011, BLACK)
            box(0., -.008, -.5*h, .578, .017, h-.024, CLOTH)
            box(0., -.018, -.8*h, .029, .005, .014, TRIM)
            for xx in (-.306, .306):
                box(xx, .21, -.5*h, .014, .068, h+.024, BLACK)
                box(xx, .278, -.63*h, .016, .16, .042, BLACK)
            y += h*s
            z -= h*c
        for d in (4.92, 11.39):
            b.box((side*(HALF-.15), -d, 3.37), (.225, .262, .399), BLACK, side*.30)
            b.box((side*(HALF-.036), -d+.066, 3.38), (.093, .092, .161), BLACK)


def conference(b):
    # Eight visible places at a long dark table, without temporary objects.
    x, y, w = TABLE_X, TABLE_Y, TABLE_W
    b.box((x, y+.276, .689), (w, .56, .046), DEEP)
    b.box((x, y+.044, .333), (w-.064, .053, .666), DEEP)
    b.box((x, y+.017, .056), (w-.058, .024, .112), DEEP)
    pitch = w/8
    for i in range(9):
        u = x+(i-4)*pitch
        if i % 2 == 0:
            b.box((u+(4-i)*.015, y+.28, .333), (.042, .508, .666), DEEP)
        if i == 8:
            break
        u += .5*pitch
        b.box((u, y+.012, .392), (pitch-.109, .018, .394), DEEP)
        cy = y+.716
        for s in (-1, 1):
            for t in (-1, 1):
                sweep(b, [[(u+s*q+du, cy+t*r+dv, h) for du, dv in
                           ((-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02))]
                          for q, r, h in ((.216, .198, 0.), (.207, .154, .416))], DEEP)
            b.box((u+s*.240, cy, .635), (.044, .425, .038), DEEP)
            b.box((u+s*.240, cy-.186, .523), (.034, .034, .224), DEEP)
        b.box((u, cy, .423), (.485, .408, .094), CHAIR)
        for h0, h1 in ((.461, .667), (.673, .917), (.923, 1.071)):
            rings = []
            for k in range(-6, 7):
                r = k/6
                rings.append([(u+r*.246, cy+.141+.134*h-.047*r*r+dy, h)
                              for dy, h in ((-.04, h0), (.045, h0), (.045, h1), (-.04, h1))])
            sweep(b, rings, CHAIR)


def lectern(b):
    # Plain blue insert; no crest or event text.
    x, y = -4.62, -2.43
    b.box((x, y, .031), (.696, .53, .062), DEEP)
    for profile, mat in (
        (((.056, .274, -.212, .203), (.973, .352, -.244, .214)), DEEP),
        (((.113, .254, -.221, -.209), (.949, .334, -.253, -.238)), '#174889'),
        (((.961, .352, -.247, .216), (1.099, .412, -.292, .259)), DEEP),
    ):
        sweep(b, [[(x-u, y+v, h), (x+u, y+v, h), (x+u, y+w, h), (x-u, y+w, h)]
                  for h, u, v, w in profile], mat)
    b.box((x, y-.265, 1.119), (.817, .05, .043), DEEP)
    b.box((x, y+.033, 1.115), (.443, .223, .035), BLACK)


# Centre depth and horizontal radius of the four cove lips, grouped
# separately from the unlit reveal at the front. The rear closing panel
# and the unseen side of the coves are modelled by continuity.
COVES = ((7.13, 16.29), (8.78, 18.11), (10.44, 20.53), (12.07, 21.79))
BROW = (3.87, 12.91)
LIP_Z = 4.125
RISE = .181


def proscenium(b):
    front, radius = BROW
    z = SOFFIT
    ribbon(b, WING, [(front, radius, z), (-WALL, 0., z), (-WALL, 0., z+.105),
                     (front, radius, z+.105)], PLASTER)
    ribbon(b, WING, [(front+.026, radius, z-.012), (front-.11, radius, z-.012),
                     (front+.21, radius, 4.346), (front+.45, radius, 4.346)], BRASS)
    for d, h in ((front+.026, z-.01), (front+.45, 4.337)):
        ribbon(b, WING, [(d+.007, radius, h), (d-.014, radius, h),
                         (d-.014, radius, h+.023), (d+.018, radius, h+.023)], '#b98f5a')
    for i in range(-3, 3):
        downlight(b, (i+.5)*2.081, -.821, z)
    for x in (-2.31, 2.31):
        grille(b, x, -2.19, z)


def downlight(b, x, y, z):
    b.cylinder((x, y, z-.007), .087, .023, '#c9c5ba', 20)
    b.cylinder((x, y, z-.021), .073, .007, '#adaba1', 20)
    b.cylinder((x, y, z-.026), .062, .006, LIGHT, 20)


def grille(b, x, y, z):
    b.box((x, y, z-.008), (.49, .36, .018), '#d7d5cd')
    b.box((x, y, z-.018), (.449, .329, .006), '#807a70')
    for j in range(-6, 7):
        b.box((x, y+j*.024, z-.025), (.443, .013, .009), '#cecbc0')


def ceiling(b):
    # Overlap the apron and run right through the short side returns.
    b.box((0., (WALL-DEPTH)/2, HEIGHT), (2*HALF, DEPTH+WALL, .16), PLASTER)
    ribbon(b, HALF, [(5.49, 14., 4.24), (-WALL, 0., 4.343),
                     (-WALL, 0., 4.44), (5.49, 14., 4.336)], PLASTER)
    d, r = COVES[-1]
    ribbon(b, HALF, [(DEPTH-.183, 0., LIP_Z), (d, r, LIP_Z),
                     (d, r, LIP_Z+.09), (DEPTH-.183, 0., LIP_Z+.09)], PLASTER)
    for s in (-1, 1):
        b.box((s*(HALF+4.48)/2, -DEPTH+.159, LIP_Z+.048), (HALF-4.48, .042, .051), STRIP)
    b.box((0., -DEPTH+.217, LIP_Z-.014), (8.96, .024, .029), STRIP)
    for i in range(-5, 6):
        downlight(b, i*1.705, -13.02, LIP_Z)
        if i % 2:
            grille(b, i*1.705, -DEPTH+.796, LIP_Z)


def cove(b, index):
    # A sloped reflector behind the visible front lip of the next panel.
    # Its leading edge hides the emitter when looking towards the stage.
    d, r = COVES[index]
    f, t = COVES[index-1] if index else (5.47, 14.)
    h = LIP_Z
    ribbon(b, HALF, [(d+.257, r, h+RISE), (f, t, h), (f, t, h+.073),
                     (d+.257, r, h+RISE+.073)], PLASTER)
    ribbon(b, HALF, [(d+.256, r, h+.035), (d+.075, r, h+.035),
                     (d+.075, r, h+.185), (d+.256, r, h+.186)], STRIP)
    ribbon(b, HALF, [(d+.008, r, h-.009), (d-.005, r, h-.009),
                     (d-.005, r, h+.067), (d+.008, r, h+.067)], '#d5c7b1')
    # Downlights follow a fan. Vary angular spacing instead of repeating
    # a straight row at each depth. Also show the flush sound diffusers.
    n = (10, 8, 8, 6)[index]
    for i in range(n):
        a = (i-.5*(n-1))*(.135 if index < 3 else .14)
        x = (r-.705)*sin(a)
        start, end = arc(x, f, t), arc(x, d, r)
        y = start*.399 + end*.601
        z = h+RISE*(y-start)/(end+.257-start)
        downlight(b, x, -y, z)
        if i % 3 == 1:
            x += .54
            y = .5*(arc(x, f, t)+arc(x, d, r))
            b.cylinder((x, -y, h+.065), .098, .043, '#dad8cf', 20)
            b.cylinder((x, -y, h+.042), .081, .006, '#aba79f', 20)
        if i % 2:
            b.cylinder((x-.23, -y+.017, h+.052), .029, .104, TRIM)
