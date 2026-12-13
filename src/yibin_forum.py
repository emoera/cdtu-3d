"""Y64 · library lecture hall, local study in metres.

Origin below the centre of the main screen at the finished stage, audience
looking along +Y, +X to their right. See tools/fit_yibin_forum.py for the
photographic scale assumption. No campus placement or event imagery.
"""
from math import cos, pi, sin, sqrt

from campuskit import Kit, linear
from lookdev import Graph
from yibin_forum_rows import DEPTH, WALK_Z, HALF, ROWS, STAGE_DEPTH, level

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
            g.set(p.inputs['Emission Strength'], {STRIP: 32., LIGHT: 28., MARK: 2.}[name])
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
    b.box((0., (WALL-DEPTH)*.5, WALK_Z-.12), (2*HALF, DEPTH+WALL, .24), FLOOR)
    d = STAGE_DEPTH
    for offset, z0, z1, mat in (
        (0., WALK_Z, -.036, VENEER), (.017, -.036, -.012, TRIM),
        (.021, -.012, 0., FLOOR),
    ):
        ribbon(b, WING, [(d+offset, APRON, z0), (-WALL, 0., z0),
                         (-WALL, 0., z1), (d+offset, APRON, z1)], mat)
    # Short treads at either end of the raised apron, as glimpsed in Y37.
    for side in (-1, 1):
        for i in range(1, 3):
            top = WALK_Z*i/3
            rings = []
            for j in range(9):
                x = (WING-.94+j*.94/8)*side
                y = -arc(x, d, APRON) - .26*i
                rings.append([(x, y, WALK_Z), (x, y+.26, WALK_Z),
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
    for j in range(14):
        w = WING/7.
        x = (j-6.5)*w
        for h0, h1 in ((.083, SOFFIT-.663), (SOFFIT-.663, SOFFIT)):
            b.box((x, WALL+.018, (h0+h1)*.5), (w-.0028, .036, h1-h0-.0028), LINING)
    b.box((0., WALL+.012, .041), (2*WING, .043, .082), TRIM)
    for s in (-1, 1):
        x = s*WING
        cut = arc(x, STAGE_DEPTH, APRON)
        b.box((x+s*.072, (WALL-cut)*.5, HEIGHT*.5), (.144, WALL+cut, HEIGHT), VENEER)
        door(b, x+s*.015, -.342, 0., -s*pi/2, .88)
        b.box((s*(HALF+WING)*.5, -cut+.063, HEIGHT*.5),
              (HALF-WING, .126, HEIGHT-2*WALK_Z), SLOTTED)
        b.box((s*(HALF+.067), -(DEPTH+cut)*.5, HEIGHT*.5),
              (.128, DEPTH-cut, HEIGHT-2*WALK_Z), '#c79059')
        # Keep the fine acoustic battens as individual solids. Their grooves
        # stay legible at grazing incidence in the reverse view.
        count = round((DEPTH-cut)/.052)
        pitch = (DEPTH-cut)/count
        for j in range(count):
            b.box((s*(HALF+.001), -cut-(j+.5)*pitch, HEIGHT*.5),
                  (.005, pitch-.0019, HEIGHT-2*WALK_Z), SLOTTED)
        # Splayed transition and wall mount by the side monitor.
        span = -5.14 + cut
        ramp = []
        for a in (0., 1.):
            v = -cut+a*span
            u = s*(WING+(HALF-WING)*a)
            ramp.append([(u+s*i, v, h) for i, h in
                         ((0., WALK_Z), (.121, WALK_Z), (.121, HEIGHT), (0., HEIGHT))])
        sweep(b, ramp if s > 0 else [ring[::-1] for ring in ramp], SLOTTED)
    b.box((0., -DEPTH-.07, HEIGHT*.5), (2*HALF, .14, HEIGHT-2*WALK_Z), VENEER)
    for i in range(12):
        b.box(((i-5.5)*HALF/6, -DEPTH+.026, HEIGHT*.5),
              (HALF/6-.004, .052, HEIGHT-2*WALK_Z), SLOTTED)


def gallery(b):
    # Rear centreline estimated on the y=-14.46 m plane. A one-metre
    # change in the assumed depth moves the right-hand jamb by 0.68 m.
    z = level(len(ROWS)-1)
    x0, width = -1.51, 6.02
    height = LIP_Z-z-.044
    b.box((x0, -DEPTH+.112, z+height*.5), (width, .13, height), VENEER)
    # Projecting slatted return and the narrow light reveals on each edge.
    for i in range(202):
        b.box((x0+(i-100.5)*width/202, -DEPTH+.1935, z+height*.5),
              (width/202-.0018, .033, height), SLOTTED)
    b.box((x0, -DEPTH+.186, z+.051), (width, .066, .102), TRIM)
    for side in (-1, 1):
        b.box((x0+side*(width/2+.012), -DEPTH+.105, z+height*.5),
              (.020, .09, height), TRIM)
    # Two lintels in Y66b. In Y66c, an additional grey leaf is visible
    # beside the opening on the audience's right. Keep all leaves shut.
    for x, w in ((2.06, .997), (-5.44, 1.234)):
        door(b, x, -DEPTH+.092, z, pi, w)
    grey = b.define('Y66 · 灰色门扇', '#808b8e', .46)
    b.box((3.239, -DEPTH+.071, z+.996), (.939, .038, 1.992), TRIM)
    b.box((3.239, -DEPTH+.097, z+.979), (.888, .024, 1.956), grey.name)
    b.box((3.599, -DEPTH+.123, z+.966), (.128, .029, .021), TRIM)
    for x in (-6.36, 3.94):
        b.box((x, -DEPTH+.079, z+height*.5), (.078, .052, height), VENEER)
        b.box((x, -DEPTH+.095, z+height*.5), (.017, .022, height), TRIM)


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
            hinge = (s*8.15, y+.104, z+dz)
            for v, u in (((s*8.93, y+.139, z+dz), hinge), (hinge, (x, y+.029, z+dz))):
                b.rod(v, u, .019, BLACK, 10)
            b.cylinder(hinge, .031, .057, BLACK, 20)
        for dx in (0., .29, .73):
            u = s*(8.93-dx)
            b.rod((u, y+.118, z-.104), (u, y+.118, z+.104), .014, BLACK, 12)
        b.box((x, y+.032, z), (.327, .027, .234), BLACK, angle)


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


def _conference_chair(b, x, y, wood):
    """One Y64 place, facing -Y. The side frame follows the Y66c silhouette."""
    # Two bent uprights, a low stretcher and a shallow dip along the arm.
    # The concealed rails and the joinery are inferred.
    for side in (-1, 1):
        u = x+side*.238

        def timber(profile, half=.018):
            sweep(b, [[(xx, y+d, z) for d, z in profile] for xx in (u-half, u+half)], wood)

        timber(((-.229, 0.), (-.198, 0.), (-.178, .125), (-.164, .252),
                (-.157, .404), (-.151, .423), (-.112, .463), (-.092, .492),
                (-.081, .529), (-.078, .629), (-.115, .629), (-.118, .543),
                (-.127, .508), (-.144, .483), (-.177, .452), (-.190, .432),
                (-.194, .410), (-.199, .26), (-.211, .122)))
        timber(((.240, 0.), (.278, 0.), (.243, .160), (.216, .345),
                (.198, .494), (.194, .638), (.123, .638), (.132, .527),
                (.167, .343), (.204, .155)))
        timber(((.128, .640), (.191, .640), (.201, .721), (.249, .883),
                (.256, .923), (.254, 1.011), (.25, 1.023), (.237, 1.031),
                (.210, 1.031), (.199, 1.022), (.195, 1.011), (.195, .930),
                (.187, .888), (.142, .736)), .013)
        timber(((-.231, .612), (-.218, .607), (-.203, .610), (-.176, .621),
                (-.142, .623), (-.036, .614), (.055, .609), (.205, .611),
                (.205, .642), (.064, .638), (-.025, .643), (-.145, .655),
                (-.195, .655), (-.222, .648), (-.236, .636), (-.238, .623)), .025)
        b.box((u, y, .353), (.032, .371, .059), wood)
        for d, z, offset in ((-.208, .631, .025), (.173, .625, .025),
                             (-.180, .323, .018), (.199, .278, .018)):
            b.rod((u+side*(offset-.004), y+d, z), (u+side*(offset+.003), y+d, z),
                  .009, wood, 10, .007)
    for d, h in ((-.167, .353), (.207, .278)):
        b.box((x, y+d, h), (.46, .032, .058), wood)

    # A rolled seat front and two transverse seams. The creases ease out
    # at the side bolsters, visible just inside the uprights in Y66c.
    seat = ((-.231, .393), (-.219, .379), (-.202, .373), (.166, .373),
            (.179, .405), (.172, .444), (.13, .458), (.025, .454),
            (.003, .452), (-.007, .442), (-.017, .452), (-.038, .455),
            (-.052, .452), (-.062, .444), (-.072, .455), (-.133, .466),
            (-.185, .469), (-.211, .465), (-.229, .452), (-.237, .431), (-.237, .41))
    # Sweeping one continuous cover keeps the back closed between the
    # central pad, narrow roll and headrest seen in the Y64 front view.
    back = ((.165, .343), (.218, .343), (.23, .353), (.235, .377),
            (.216, .573), (.215, .654), (.229, .743), (.271, .888),
            (.279, .927), (.280, .997), (.287, 1.024), (.282, 1.046),
            (.268, 1.062), (.246, 1.071), (.206, 1.071), (.186, 1.063),
            (.174, 1.046), (.17, 1.020), (.164, .951), (.166, .922),
            (.179, .905), (.190, .898), (.166, .891), (.151, .880),
            (.146, .861), (.153, .848), (.174, .837), (.149, .824),
            (.135, .803), (.111, .727), (.100, .662), (.104, .590),
            (.12, .506), (.15, .446), (.159, .365))
    seat_rings, back_rings = [], []
    # Lateral positions, edge rounding and the stitched transition between
    # the central panel and the two vertical side bolsters.
    shoulder = ((.063, 0., 0.), (.109, 0., 0.), (.126, 0., .25),
                (.132, 0., 1.), (.138, 0., .28), (.156, 0., 0.),
                (.194, 0., 0.), (.207, .002, 0.), (.217, .007, 0.), (.221, .016, 0.))
    span = [(-v, e, k) for v, e, k in reversed(shoulder)]+[(0., 0., 0.)]+list(shoulder)
    for dx, edge, crease in span:
        r = (dx/.221)**2
        ring = []
        for d, z in seat:
            if z > .44:
                if -.08 < d < .01:
                    z += (.455-z)*min(1., max(0., (abs(dx)-.115)/.05))
                z += .004*r-.005*crease
            ring.append((x+dx, y+d*(1.-edge*3.), .42+(z-.42)*(1.-edge*18.)))
        seat_rings.append(ring)

        ring = []
        for d, z in back:
            if d < .20 and .44 < z < 1.04:
                # The narrow roll stops short of the shoulder panels.
                if .80 < z < .96:
                    weight = min(1., max(0., (abs(dx)-.115)/.03))
                    d += (.135+.18*(z-.803)-d)*weight
                d += .006*crease*min(1., (z-.44)/.09, (1.04-z)/.07)
            mid = .18+.045*min(1., max(0., (z-.70)/.23))
            depth = mid+(d-mid)*(1.-edge*16.)-.023*r
            inset = max(0., (.50-z)/.157)-max(0., (z-.98)/.091)
            ring.append((x+dx*1.04, y+depth, z+edge*inset))
        back_rings.append(ring)
    sweep(b, seat_rings, CHAIR)
    sweep(b, back_rings, CHAIR)


def conference(b):
    x, y, w = TABLE_X, TABLE_Y, TABLE_W
    # Keep the continuous top and its fitted corners. Y66c shows a raised,
    # sloping strip on the audience edge and a shelf below the writing surface.
    b.box((x, y+.276, .689), (w, .56, .046), DEEP)
    sweep(b, [[(xx, y+d, z) for d, z in
               ((-.003, .708), (.054, .708), (.054, .720), (.013, .736), (-.003, .736))]
              for xx in (x-w/2+.002, x+w/2-.002)], DEEP)
    # Three matching front panels per unit in Y66a, three units across
    # in Y64. The side cut-out and open pigeonholes follow the reverse view.
    unit = w/3
    side = [(.034, 0.), (.541, 0.), (.541, .133)]
    side.extend((.541-.096*sin(i*pi/18), .133+.437*i/18) for i in range(1, 18))
    side.extend(((.541, .570), (.541, .667), (.034, .667)))
    for j in (-1, 0, 1):
        u = x+j*unit
        b.box((u, y+.026, .333), (unit-.005, .036, .666), DEEP)
        b.box((u, y+.244, .578), (unit-.065, .41, .018), DEEP)
        for s in (-1, 1):
            end = u+s*(unit/2-.018)
            sweep(b, [[(xx, y+d, z) for d, z in side] for xx in (end-.015, end+.015)], DEEP)
            b.box((u+s*unit/6, y+.243, .626), (.017, .399, .082), DEEP)
        for k in (-1, 0, 1):
            centre = u+k*unit*.311
            # The sloping top of each proud panel catches a line of light.
            sweep(b, [[(xx, y+d, z) for d, z in
                       ((-.010, .202), (.012, .19), (.012, .563), (-.010, .55))]
                      for xx in (centre-.274, centre+.274)], DEEP)
    wood = b.define('Y64 · 会议椅木架', '#653727', .30)
    for i in range(8):
        _conference_chair(b, x+(i-3.5)*w/8, y+.716, wood)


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
# separately from the shallow reveal at the front. The rear closing panel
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


def downlight(b, x, y, z, *, blank=False):
    """Rolled white rim around a recessed lens or a grey circular insert."""
    enamel = b.define('Y64 · 白漆灯框', '#e3e2dc', .38, .12)
    face = b.define('Y64 · 圆形灰网', '#a6a49d', .63) if blank else LIGHT
    inner, outer = (.069, .093) if blank else (.061, .080)
    # Revolve a solid section, leaving the small step in front of the lens.
    n = 32
    profile = ((inner, -.005), (inner+.004, -.012), (outer-.004, -.012),
               (outer, -.008), (outer, .002))
    verts = [(x+r*cos(2*pi*i/n), y+r*sin(2*pi*i/n), z+h)
             for r, h in profile for i in range(n)]
    faces = [tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))]
    for j in range(0, len(verts)-n, n):
        for i in range(n):
            a, c = j+i, j+(i+1) % n
            faces.append((a, c, c+n, a+n))
    b.mesh(verts, faces, enamel)
    b.cylinder((x, y, z-.005), inner, .002, face, n)


def grille(b, x, y, z, width=.49):
    frame = b.define('Y64 · 风口白框', '#d7d5cd', .44, .08)
    recess = b.define('Y64 · 风口内衬', '#756e65', .78)
    b.box((x, y, z-.005), (width, .36, .014), recess)
    for side in (-1, 1):
        b.box((x, y+side*.172, z-.011), (width, .016, .024), frame)
        b.box((x+side*(width/2-.009), y, z-.011), (.018, .328, .024), frame)
    for j in range(-6, 7):
        b.box((x, y+j*.025, z-.016), (width-.036, .009, .010), frame)


def ceiling(b):
    # Overlap the apron and run right through the short side returns.
    b.box((0., (WALL-DEPTH)/2, HEIGHT), (2*HALF, DEPTH+WALL, .16), PLASTER)
    ribbon(b, HALF, [(5.49, 14., 4.24), (-WALL, 0., 4.343),
                     (-WALL, 0., 4.44), (5.49, 14., 4.336)], PLASTER)
    # Y66c shows a shallow lit return with grilles behind the gold brow.
    # The adjacent ceiling faces leave only a narrow gap here.
    front, radius = 5.47, 14.
    ribbon(b, HALF, [(front+.064, radius, LIP_Z+.085), (front+.018, radius, LIP_Z+.085),
                     (front+.018, radius, LIP_Z+.114), (front+.064, radius, LIP_Z+.114)], STRIP)
    for j in range(-3, 4):
        _slot_grille(b, front, radius, j*.145, low=.027, high=.114)
    d, r = COVES[-1]
    ribbon(b, HALF, [(DEPTH-.183, 0., LIP_Z), (d, r, LIP_Z),
                     (d, r, LIP_Z+.09), (DEPTH-.183, 0., LIP_Z+.09)], PLASTER)
    for lo, hi in ((-HALF, -4.52), (1.50, HALF)):
        b.box(((lo+hi)*.5, -DEPTH+.165, LIP_Z-.016), (hi-lo, .024, .03), STRIP)
    b.box((-1.51, -DEPTH+.229, LIP_Z-.014), (6.02, .022, .029), STRIP)
    for i in range(-5, 6):
        downlight(b, i*1.705, -13.02, LIP_Z)
    # Five rectangular grilles visible above the two rear doors and return.
    for i in range(-2, 3):
        grille(b, i*2.30, -DEPTH+.796, LIP_Z, .71)


def _slot_grille(b, d, r, angle, low=.042, high=.144):
    """A tangent frame with two banks of narrow blades in the lit riser."""
    frame = b.define('Y64 · 风口白框', '#d7d5cd', .44, .08)
    recess = b.define('Y64 · 风口内衬', '#756e65', .78)
    s, c = sin(angle), cos(angle)
    x, y = r*s, -arc(r*s, d, r)

    def part(u, v, h, w, depth, height, mat=frame):
        b.box((x+c*u-s*v, y+s*u+c*v, LIP_Z+h), (w, depth, height), mat, angle)

    mid, clear = (low+high)*.5, high-low-.016
    # A pale casing faces the light channel. Only its stage-facing throat
    # is dark, leaving a continuous line of light over the top rail.
    part(0., .004, mid, .520, .018, clear+.008)
    part(0., .015, mid, .512, .004, clear, recess)
    for side in (-1, 1):
        part(0., .022, mid+side*(clear+.008)*.5, .528, .024, .008)
        part(side*.260, .022, mid, .008, .024, clear)
    part(0., .026, mid, .011, .024, clear)
    for i in range(-2, 3):
        part(0., .024, mid+i*clear/6, .512, .018, .005)


def cove(b, index):
    # A sloped reflector behind the visible front lip of the next panel.
    # Its leading edge hides the emitter when looking towards the stage.
    d, r = COVES[index]
    f, t = COVES[index-1] if index else (5.47, 14.)
    h = LIP_Z
    ribbon(b, HALF, [(d+.257, r, h+RISE), (f, t, h), (f, t, h+.073),
                     (d+.257, r, h+RISE+.073)], PLASTER)
    # White return between the two bright edges seen from the stage. Keep
    # the lower emitter above the top of the following panel, including
    # the thicker flat ceiling at the last cove.
    base = .092 if index == len(COVES)-1 else .079
    ribbon(b, HALF, [(d+.105, r, h+.070), (d+.082, r, h+.070),
                     (d+.082, r, h+.170), (d+.105, r, h+.170)], PLASTER)
    for inset, low, high in ((.035, base, base+.017), (-.032, .146, .153)):
        ribbon(b, HALF, [(d+.083, r, h+low), (d+inset, r, h+low),
                         (d+inset, r, h+high), (d+.083, r, h+high)], STRIP)
    trim = b.define('Y64 · 弧顶收口', '#d5c7b1', .49, .08)
    ribbon(b, HALF, [(d+.008, r, h-.009), (d-.005, r, h-.009),
                     (d-.005, r, h+.067), (d+.008, r, h+.067)], trim)
    # The second and fourth reveals have paired grilles in the reverse
    # photograph. Continue the visible rhythm into the obscured wings.
    if index in (1, 3):
        for j in range(-3, 4):
            _slot_grille(b, d, r, j*.145)

    def underside(x, depth):
        start, end = arc(x, f, t), arc(x, d, r)
        return h+RISE*(depth-start)/(end+.257-start)

    # Angular pitch, offset and fractional depth from 19 Y64 lamp centres.
    # Hidden fixtures and the position of the small fittings are estimates.
    n, pitch, offset, fraction = (
        (10, .132, -.016, .523), (8, .136, -.009, .529),
        (8, .133, -.007, .534), (6, .139, -.001, .544),
    )[index]
    for i in range(n):
        a = (i-.5*(n-1))*pitch+offset
        x = (r-.705)*sin(a)
        start, end = arc(x, f, t), arc(x, d, r)
        y = -(start+fraction*(end-start))
        first = len(b.v)
        downlight(b, x, y, 0.)
        if abs(i-.5*(n-1)) == 1.5:
            downlight(b, x, -(start+.20*(end-start)), 0., blank=True)
        u = x+(.31 if x > 0 else -.31)
        b.cylinder((u, y, -.002), .039, .008, TRIM, 20)
        b.cylinder((u, y, -.024), .011, .039, TRIM)
        b.cylinder((u, y, -.044), .018, .005, TRIM, 16)
        # Seat each rim on the rising surface across its full footprint.
        for k in range(first, len(b.v)):
            u, v, z = b.v[k]
            b.v[k] = u, v, z+underside(u, -v)
