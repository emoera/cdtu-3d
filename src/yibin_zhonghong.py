"""Zhonghong name wall and the blue A/B wing signs on the plaza side.

Built in each wing's own frame, after yibin_facades has drawn the wing,
so the facade's seeds and openings stay as they are.

The December 2026 photos in GitHub issue #4 show a white stone wall at the
inner corner of the plaza, where the lake wing (A) meets the north court
wing (B). It runs from the paving up to the third-floor band, has dark
vertical joints and carries the name in blue characters. Pairs of blue
discs reading "A" "区" and "B" "区" hang on each wing's entrance glass.
At the road end of the B wing a two-storey glazed lobby sits inside a deep
gold box frame.

None of this is surveyed. Widths, heights and letter sizes are estimated
from the photos against the 4.425 m storey height of the model, so treat
them as approximate. The web build (LOD 2) keeps the wall, the letters,
the signs and the lobby frame, and drops the stone joints and mullions.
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
LETTER = 1.8         # character height
LETTER_PITCH = 3.2
BLUE = '#1f56b8'


def _materials(b):
    b.define('zh_namestone', '#d9d6cf', .78)
    b.define('zh_joint', '#3a3b3d', .55, .35)
    b.define('zh_blue', BLUE, .45)
    b.define('zh_sign', '#2a63c9', .38)
    b.define('zh_letter_white', '#f4f4f2', .5)
    b.define('zh_gold', '#b48d43', .42, .55)
    b.define('zh_soil', '#4b3d2e', .95)
    b.define('zh_granite', '#9d9a94', .72)


def _sign(b, x, y, z, letter, facing):
    """Two blue discs, the wing letter and 区, on the entrance glass."""
    rot = 3.14159265 if facing > 0 else 0.
    # Seen from +y, local +x runs to the viewer's left.
    lead = .3 if facing > 0 else -.3
    for u, ch in ((x + lead, letter), (x - lead, '区')):
        b.rod((u, y, z), (u, y + .025 * facing, z), .26, 'zh_sign', n=28)
        b.text(ch, (u, y + .03 * facing, z), .3, 'zh_letter_white', rot=rot, depth=.008)


def _lobby(b, x, face, pitch):
    """Two-storey glazed lobby in a gold box frame, on the -y face (B)."""
    width, reach, rise = 7.4, 1.25, 2 * pitch
    y = face - reach * .5
    b.box((x, y, rise - .17), (width, reach, .34), 'zh_gold')
    for s in (-1, 1):
        b.box((x + s * (width - .3) * .5, y, rise * .5), (.3, reach, rise), 'zh_gold')
    # Glass set 0.35 m behind the frame's outer edge, with slim mullions.
    glass = face - .37
    inner = width - .6
    b.box((x, glass, (rise - .34) * .5), (inner, .03, rise - .34), 'glass_dark')
    if b.lod >= 2:
        return glass
    cols = 6
    for i in range(cols + 1):
        u = x - inner * .5 + inner * i / cols
        b.box((u, glass - .05, (rise - .34) * .5), (.06, .08, rise - .34), 'frame')
    for zz in (2.6, pitch, rise - .4):
        b.box((x, glass - .05, zz), (inner, .08, .07), 'frame')
    return glass


def _name_wall(b, w, d, h, floors):
    """Stone slab at the lake wing's north-west end on the plaza face."""
    pitch = h / floors
    top = 2 * pitch + .2
    face = d * .5
    x = WALL_RIGHT + WALL_WIDTH * .5
    y = face + WALL_DEPTH * .5
    b.box((x, y, top * .5), (WALL_WIDTH, WALL_DEPTH, top), 'zh_namestone')
    # Dark joints between the six stone panels, slightly proud of the slab.
    for i in range(1 if b.lod < 2 else JOINTS, JOINTS):
        u = x - WALL_WIDTH * .5 + WALL_WIDTH * i / JOINTS
        b.box((u, y + WALL_DEPTH * .5, top * .5), (.07, .02, top - .1), 'zh_joint')
    b.box((x, y, top + .04), (WALL_WIDTH + .08, WALL_DEPTH + .08, .08), 'zh_joint')
    # Read from the plaza (+y), so the text turns half a revolution.
    z = top - 1.9
    for i, ch in enumerate('仲弘楼'):
        u = x + (1 - i) * LETTER_PITCH
        b.text(ch, (u, y + WALL_DEPTH * .5 + .02, z), LETTER, 'zh_blue',
               rot=3.14159265, depth=.05)
    # The A entrance glazing sits just past the wall, under the arcade.
    _sign(b, x - WALL_WIDTH * .5 - 2.2, face + .05, 3.15, 'A', 1)


# Plaza planting by the name wall, after photos 42 and 43 of issue #4.
# All in the lake wing's frame: x along its plaza face, the inner corner
# at x = 22.4, the face at y = 7.25 and the plaza at y > 7.25. The name
# wall runs from x = 5.3 to 16.5 and the passage from 16.5 to 22. The
# north wing's plaza face runs along x = 22.8 towards +y. Sizes and
# spacing are estimates.
BEDS = (
    # (x0, x1, y0, y1, kerb height): soil beds edged in grey stone.
    (3.4, 16.3, 7.75, 9.5, .25),     # along the foot of the wall
    (5.8, 12.8, 10.3, 12.4, .5),     # the raised block in front
    (20.3, 21.6, 13.6, 25.8, .25),   # along the north wing towards B
)
BLOCKS = (
    # (x, y, length, width, height, along x): granite benches.
    (14.6, 10.9, 3.0, .65, .45, True),
    (3.4, 11.2, 2.2, .6, .45, True),
)
PASSAGE = (16.3, 22.2)   # lake wing x, kept clear of older props
B_END = 6.7              # north wing x where its plaza face meets the lake wing


def _hedge_runs():
    """(x0, x1, y, z) runs of clipped hedge along x."""
    return (
        (3.8, 15.9, 8.95, .25),
        (6.2, 12.4, 11.5, .5),
        (6.2, 12.4, 12.05, .5),
    )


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

    for x0, x1, y, z in _hedge_runs():
        n = max(1, round((x1-x0)/1.85))
        for i in range(n):
            add('hedge', x0+(x1-x0)*(i+.5)/n, y, z, a, .98)
    # The hedge along the north wing runs in y.
    for i in range(6):
        add('hedge', 20.95, 15.0+i*1.85, .25, a+90, .98)
    # Round evergreens at the foot of the wall and by the north wing, and
    # the bare tree at the back of the raised block (a ginkgo stands in).
    for x, y, scale in ((14.6, 8.6, .8), (10.4, 8.6, .75), (20.95, 14.0, .74)):
        add('topiary', x, y, .25, a+37*x, scale)
    add('ginkgo', 9.4, 10.8, .5, a+20, .92, 1)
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
    two-storey lobby near the road end.
    """
    face = -d * .5
    y = face + .13
    top = pitch - .075
    lobby = (-w * .5 + 1.5, -w * .5 + 8.9)
    b.box(((-w*.5 + lobby[0])*.5, y, top*.5), (lobby[0] + w*.5, .26, top), 'zh_namestone')
    x0, x1 = lobby[1], B_END
    sill, head, wide = .9, 3.1, 2.4
    windows = (-9.4, -4.9, -.4, 4.1)
    edges = [x0] + [e for c in windows for e in (c - wide*.5, c + wide*.5)] + [x1]
    for lo, hi in zip(edges[::2], edges[1::2]):
        b.box(((lo+hi)*.5, y, top*.5), (hi-lo, .26, top), 'zh_namestone')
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
    # B: the two-storey lobby at the road end of the plaza face (-y).
    x = -w * .5 + 5.2
    glass = _lobby(b, x, -d * .5, h / floors)
    _sign(b, x, glass - .1, 5.4, 'B', -1)
    _b_front(b, w, d, h / floors)
    return 3
