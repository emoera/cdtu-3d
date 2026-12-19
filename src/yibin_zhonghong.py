"""Zhonghong name wall and the blue A/B wing signs on the plaza side.

Built in each wing's own frame, after yibin_facades has drawn the wing,
so the facade's seeds and openings stay as they are.

The December 2026 photos in GitHub issue #4 show a white stone wall at the
inner corner of the plaza, where the lake wing (A) meets the north court
wing (B). It runs from the paving up to the third-floor band, has dark
vertical joints and carries the name in blue characters. Pairs of blue
discs reading "A" "区" and "B" "区" hang on each wing's entrance glass.
The two-storey B entrance is between deep stone jambs with a gold soffit.

None of this is surveyed. Widths, heights and letter sizes are estimated
from the photos against the 4.425 m storey height of the model, so treat
them as approximate. The web build (LOD 2) keeps the wall, the letters,
the signs, the main curtain-wall grids and the lobby frame.
"""

from math import cos, sin, radians, hypot

LAKE = ('waterside', 44.8, 14.5)
NORTH = ('waterside', 42.4, 36.5)

# Photo 43 of issue #4 is nearly square on to the wall. Scaled from the
# 4.425 m storeys beside it, the wall rises about two storeys, to the band
# under the third-floor windows, and is about 1.25 times as wide as it is
# tall, in eight slabs. The passage takes the bay between it and the
# north wing. All estimates, not survey dimensions.
WALL_RIGHT = 5.3     # lake wing x of the wall's right end, seen from the plaza
WALL_WIDTH = 11.2
WALL_DEPTH = 0.42
JOINTS = 8
# Reprojecting photo 43 onto the existing building planes. See
# tools/fit_yibin_zhonghong.py for the assumptions and residuals.
B_CENTRE = -8.4
B_HALF = 3.7
A_SPAN = (-8.77, WALL_RIGHT)
A_AXIS = sum(A_SPAN)*.5 + (A_SPAN[1]-A_SPAN[0])/12

LETTER = 1.8         # character height
LETTER_PITCH = 3.2
BLUE = '#1f56b8'


def _materials(b):
    b.define('zh_namestone', '#d9d6cf', .78)
    b.define('zh_joint', '#3a3b3d', .55, .35)
    b.define('zh_blue', BLUE, .45)
    b.define('zh_sign', '#2a63c9', .38)
    b.define('zh_letter_white', '#f4f4f2', .5)
    b.define('zh_gold', '#af8549', .42, .55)
    b.define('zh_alu', '#303035', .28, .62)
    b.define('zh_strip', '#335a99', .42)
    for i, colour in enumerate(('#48586a','#435668','#4a5a6b','#465768','#2d3641')):
        b.define('glass_zh%d' % i, colour)
    b.define('zh_soil', '#4b3d2e', .95)
    b.define('zh_granite', '#9d9a94', .72)


def _sign(b, x, y, z, letter, facing):
    """Two blue discs, the wing letter and 区, on the entrance glass."""
    rot = 3.14159265 if facing > 0 else 0.
    # Seen from +y, local +x runs to the viewer's left.
    lead = .483 if facing > 0 else -.442
    for u, ch in ((x + lead, letter), (x - lead, '区')):
        b.rod((u, y, z), (u, y + .025 * facing, z), .32, 'zh_sign', n=28)
        b.text(ch, (u, y + .03 * facing, z), .38, 'zh_letter_white', rot=rot, depth=.008)


def _curtain(b, span, face, pitch, letter, facing):
    """Two-storey glazed entrances. Joints line up with the two blue discs."""
    is_a = letter == 'A'
    left, right = span
    length, center = right-left, (left+right)*.5
    door = A_AXIS if is_a else B_CENTRE
    cols = 12 if is_a else 8
    dx = length / cols
    top = 2*pitch - .22
    plane = face + (.104 if is_a else .395)*facing
    zdisc = 4.98 if is_a else 4.69
    cuts = (.04,2.52,3.83,5.71,7.24,top)
    # Slim transoms in front of each insulating unit cast their own shadows.
    for i in range(cols):
        x = left + dx*(i+.5)
        for r,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
            doorpane = r == 0 and abs(x-door)<1.99*dx
            inset = .058 if doorpane else .0015*((i+3*r)%4)
            pane = plane - facing*inset
            colour = 4 if doorpane else (3*i+5*r+i*r)%4
            b.box((x,pane,(lo+hi)*.5),(dx-.016,.018,hi-lo-.012),'glass_zh%d'%colour)
            if r == 0:
                b.box((x,pane+facing*.017,1.007),(dx-.024,.009,.061),'zh_strip')
                if doorpane:
                    # Four leaves in two pairs with satin steel D pulls.
                    xh = x+(.5*dx-.106)*(1 if x<door-dx or door<x<door+dx else -1)
                    b.box((x,pane+facing*.02,.084),(dx-.026,.04,.088),'zh_alu')
                    if b.lod < 2:
                        yf = pane+facing*.145
                        b.rod((xh,yf,.807),(xh,yf,1.69),.016,'steel',n=10)
                        for z in (.843,1.655):
                            b.rod((xh,pane,z),(xh,yf,z),.011,'steel',n=8)
        if b.lod < 2:
            b.box((x,plane+facing*.056,top-.109),(dx-.011,.16,.123),'zh_alu')
    for j in range(cols+1):
        b.box((left+j*dx,plane+facing*.012,top/2),(.06,.117,top),'zh_alu')
    for z in cuts:
        b.box((center,plane+facing*.022,z),(length,.123,.063),'zh_alu')
    # Deep folded bronze soffit between the piers, divided at mullion centres.
    reach = 1.47 if is_a else 1.25
    b.box((center,face+facing*reach/2,top+.112),(length+.075,reach,.224),'zh_gold')
    if b.lod < 2:
        for i in range(1,cols):
            b.box((left+i*dx,face+facing*reach/2,top-.006),(.012,reach,.013),'zh_joint')
    if not is_a:
        for sign in (-1,1):
            x = center+sign*(B_HALF+.27)
            b.box((x,face-.494,top*.5),(.545,1.215,top),'zh_namestone')
            if b.lod<2:
                for j in range(1,7):
                    b.box((x,face-1.103,top*j/7),(.545,.007,.013),'zh_joint')
    _sign(b,door,plane+facing*.083,zdisc,letter,facing)


def _name_wall(b, w, d, h, floors):
    """Stone slab at the lake wing's north-west end on the plaza face."""
    pitch = h / floors
    top = 2 * pitch + .2
    face = d * .5
    x = WALL_RIGHT + WALL_WIDTH * .5
    y = face + WALL_DEPTH * .5
    b.box((x, y, top * .5), (WALL_WIDTH, WALL_DEPTH, top), 'zh_namestone')
    # Dark joints between the eight stone panels, slightly proud of the slab.
    for i in range(1 if b.lod < 2 else JOINTS, JOINTS):
        u = x - WALL_WIDTH * .5 + WALL_WIDTH * i / JOINTS
        b.box((u, y + WALL_DEPTH * .5, top * .5), (.052, .02, top - .1), 'zh_joint')
    b.box((x, y, top + .04), (WALL_WIDTH + .08, WALL_DEPTH + .08, .08), 'zh_joint')
    # Read from the plaza (+y), so the text turns half a revolution.
    z = top - 1.9
    for i, ch in enumerate('仲弘楼'):
        u = x + (1 - i) * LETTER_PITCH
        b.text(ch, (u, y + WALL_DEPTH * .5 + .02, z), LETTER, 'zh_blue',
               rot=3.14159265, depth=.05)
    # The A entrance glazing sits just past the wall, under the arcade.
    _curtain(b, A_SPAN, face, pitch, 'A', 1)


# Plaza planting by the name wall, after photos 42 and 43 of issue #4.
# All in the lake wing's frame: x along its plaza face, the inner corner
# at x = 22.4, the face at y = 7.25 and the plaza at y > 7.25. The name
# wall runs from x = 5.3 to 16.5 and the passage from 16.5 to 22. The
# north wing's plaza face runs near x = 22 towards +y. Sizes and
# spacing are estimates.
BEDS = (
    # (x0, x1, y0, y1, kerb height): soil beds edged in grey stone.
    (3.4, 16.3, 7.75, 10.35, .25),   # along the foot of the wall
    (5.4, 8.5, 20.6, 23.7, .18),     # square bed on the open paving
    (20.3, 21.6, 10.35, 18., .25),   # along the north wing towards B
    (20.3, 21.6, 27.3, 33.25, .25),  # beyond the B entrance
)
BLOCKS = (
    # (x, y, length, width, height, along x): granite benches.
    (9.45, 23.34, 1.8, .64, .39, True),
    (9.45, 20.96, 1.8, .64, .39, True),
    (8.87, 22.15, 1.64, .64, .39, False),
    (19.91, 28.91, 2.64, .64, .39, False),
)
PASSAGE = (16.3, 22.2)   # lake wing x, kept clear of older props
B_END = 6.7              # north wing x where its plaza face meets the lake wing


def _hedge_runs():
    """(x, y, z, heading, scale) in the soil behind the stone coping."""
    x0, x1, _, y1, h = BEDS[0]
    for i in range(11):
        yield x0+1.07+i*(x1-x0-2.14)/10, y1-.54, h, 0, .83
    x0, x1, y0, y1, h = BEDS[1]
    for i in range(3):
        for j in range(5):
            yield x0+.86+i*(x1-x0-1.72)/2, y0+.44+j*(y1-y0-.88)/4, h, 0, .68
    for x0, x1, y0, y1, h in BEDS[2:]:
        n = round((y1-y0-2.2)/1.1)
        for j in range(n+1):
            yield (x0+x1)/2, y0+1.1+j*(y1-y0-2.2)/n, h, 90, .86


def _planters(b):
    """Stone kerbs and soil for the beds and the granite benches."""
    for x0, x1, y0, y1, h in BEDS:
        cx, cy, lx, ly = (x0+x1)*.5, (y0+y1)*.5, x1-x0, y1-y0
        b.box((cx, cy, h*.5-.06), (lx, ly, h+.12), 'stone')
        b.box((cx, cy, h+.002), (lx-.4, ly-.4, .02), 'zh_soil')
    for x, y, length, width, h, along in BLOCKS:
        size = (length, width, h) if along else (width, length, h)
        b.box((x, y, h*.5), size, 'zh_granite')


def _frame(plan, key=LAKE):
    for row in plan['buildings']:
        if row['kind'] == key[0] and tuple(row['size'][:2]) == key[1:]:
            return row['pose']
    return None


def _local(pose, x, y):
    px, py, a = pose
    c, s = cos(radians(a)), sin(radians(a))
    dx, dy = x-px, y-py
    return c*dx + s*dy, -s*dx + c*dy


def _world(pose, x, y):
    px, py, a = pose
    c, s = cos(radians(a)), sin(radians(a))
    return px + c*x - s*y, py + s*x + c*y


def props(plan, ground=.134):
    """Plant rows to append to plan['props'], in the build loop's format."""
    pose = _frame(plan)
    if not pose:
        return []
    rows = []
    a = pose[2]

    def add(kind, x, y, z, yaw, scale, variant=0):
        rows.append([kind, *[round(v, 3) for v in _world(pose, x, y)],
                     round(ground+z, 3), round(yaw % 360, 2), scale, 1, variant])

    for i, (x, y, z, heading, scale) in enumerate(_hedge_runs()):
        add('hedge', x, y, z, a+heading+180*(i % 2), scale, i % 2)
    # The small leafless clump in the square bed is built in
    # yibin_zhonghong_plaza, below the sightline to the lettering.
    for x, y, scale in ((13.9, 9.02, .92), (9.7, 9.02, .87), (20.95, 14.0, .74)):
        add('topiary', x, y, .25, a+37*x, scale)
    return rows


def clears(plan, x, y, margin=.6):
    """True where an older plaza prop would stand in the new beds."""
    pose, north = _frame(plan), _frame(plan, NORTH)
    if not pose:
        return False
    u, v = _local(pose, x, y)
    if hypot(u-14, v-8) > 30:
        return False
    if PASSAGE[0] < u < PASSAGE[1] and -LAKE[2]*.5-.6 < v < LAKE[2]*.5+1.2:
        return True
    if north:
        # Props left inside the arcade that the new stone front closes.
        p, q = _local(north, x, y)
        if -NORTH[1]*.5 < p < B_END and -NORTH[2]*.5-.3 < q < -NORTH[2]*.5+1.9:
            return True
    boxes = [(x0, x1, y0, y1) for x0, x1, y0, y1, _ in BEDS]
    for bx, by, length, width, _, along in BLOCKS:
        hx, hy = (length/2, width/2) if along else (width/2, length/2)
        boxes.append((bx-hx, bx+hx, by-hy, by+hy))
    return any(x0-margin < u < x1+margin and y0-margin < v < y1+margin
               for x0, x1, y0, y1 in boxes)


def _b_front(b, w, d, pitch):
    """North wing plaza face between the road end and the inner corner.

    Photos 41 and 43 show no open arcade here: a white stone wall flush
    with the floors above, with windows in deep gold box frames, and the
    two-storey lobby with two visible window bays towards the corner.
    """
    face = -d * .5
    y = face + .13
    top = pitch - .075
    # Leave the glazed centre entirely free. Keep a pair of gold-framed
    # openings on each side, as in the close oblique views of the B wing.
    sill, head, wide = .9, 3.1, 2.4
    sections = ((-w*.5, B_CENTRE-B_HALF, (-19.03,-14.83)),
                (B_CENTRE+B_HALF, B_END, (-1.83, 3.56)))
    windows = []
    for x0,x1,pair in sections:
        edges = [x0] + [e for c in pair for e in (c-wide*.5,c+wide*.5)] + [x1]
        for lo, hi in zip(edges[::2], edges[1::2]):
            b.box(((lo+hi)*.5, y, top*.5), (hi-lo, .26, top), 'zh_namestone')
        windows.extend(pair)
    for c in windows:
        b.box((c, y, sill*.5), (wide, .26, sill), 'zh_namestone')
        b.box((c, y, (head+top)*.5), (wide, .26, top-head), 'zh_namestone')
        b.box((c, y+.05, (sill+head)*.5), (wide-.1, .02, head-sill), 'glass_dark')
        out = face - .16
        for z in (sill-.06, head+.06):
            b.box((c, out, z), (wide+.24, .58, .12), 'lake_trim')
        for s_ in (-1, 1):
            b.box((c + s_*(wide*.5+.06), out, (sill+head)*.5), (.12, .58, head-sill+.24), 'lake_trim')


def build(b, kind, w, d, h, floors):
    """Add Zhonghong details to a wing. Returns the number of items added."""
    key = (kind, w, d)
    if key not in (LAKE, NORTH):
        return 0
    _materials(b)
    if key == LAKE:
        _name_wall(b, w, d, h, floors)
        _planters(b)
        return 3
    _curtain(b,(B_CENTRE-B_HALF, B_CENTRE+B_HALF),-d*.5,h/floors,'B',-1)
    _b_front(b, w, d, h / floors)
    return 3
