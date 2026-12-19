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

LAKE = ('waterside', 44.8, 14.5)
NORTH = ('waterside', 42.4, 36.5)

WALL_WIDTH = 9.0     # estimated from the six panels in the photos
WALL_DEPTH = 0.42
JOINTS = 6
LETTER = 1.55        # character height, estimated
BLUE = '#1f56b8'


def _materials(b):
    b.define('zh_namestone', '#d9d6cf', .78)
    b.define('zh_joint', '#3a3b3d', .55, .35)
    b.define('zh_blue', BLUE, .45)
    b.define('zh_sign', '#2a63c9', .38)
    b.define('zh_letter_white', '#f4f4f2', .5)
    b.define('zh_gold', '#b48d43', .42, .55)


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
    top = 3 * pitch
    face = d * .5
    x = w * .5 - WALL_WIDTH * .5 - .15
    y = face + WALL_DEPTH * .5
    b.box((x, y, top * .5), (WALL_WIDTH, WALL_DEPTH, top), 'zh_namestone')
    # Dark joints between the six stone panels, slightly proud of the slab.
    for i in range(1 if b.lod < 2 else JOINTS, JOINTS):
        u = x - WALL_WIDTH * .5 + WALL_WIDTH * i / JOINTS
        b.box((u, y + WALL_DEPTH * .5, top * .5), (.07, .02, top - .1), 'zh_joint')
    b.box((x, y, top + .04), (WALL_WIDTH + .08, WALL_DEPTH + .08, .08), 'zh_joint')
    # Read from the plaza (+y), so the text turns half a revolution.
    z = top - 2.3
    for i, ch in enumerate('仲弘楼'):
        u = x + (1 - i) * 2.6
        b.text(ch, (u, y + WALL_DEPTH * .5 + .02, z), LETTER, 'zh_blue',
               rot=3.14159265, depth=.05)
    # The A entrance glazing sits just past the wall, under the arcade.
    _sign(b, x - WALL_WIDTH * .5 - 2.2, face + .05, 3.15, 'A', 1)


def build(b, kind, w, d, h, floors):
    """Add Zhonghong details to a wing. Returns the number of items added."""
    key = (kind, w, d)
    if key not in (LAKE, NORTH):
        return 0
    _materials(b)
    if key == LAKE:
        _name_wall(b, w, d, h, floors)
        return 2
    # B: the two-storey lobby at the road end of the plaza face (-y).
    x = -w * .5 + 5.2
    glass = _lobby(b, x, -d * .5, h / floors)
    _sign(b, x, glass - .1, 5.4, 'B', -1)
    return 2
