"""Y66b/c rear wall. Joined white backing and raised red faces, in metres."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'assets/forum/letters.json'
LINES = ('深入学习贯彻落实党的二十大精神', '强化政治引领　奋力担当作为')
CENTRE = (-1.51, -14.390, 3.062)
BACKING, RED = 'Y64 · 立体字白衬', 'Y64 · 立体字红面'


def _letter(b, glyph, u, v):
    """The rim is shared by the two steps. No hidden coincident caps."""
    x, y, z = CENTRE
    lower, upper, white, red = [], [], [], []
    # Artwork runs along -X and up Z as seen from the stage (+Y normal).
    # One index space for the return walls, duplicated at their upper ends.
    m = sum(map(len, glyph['base']))
    n = m + sum(map(len, glyph['ink']))
    rim, face = y+.015, y+.022
    for key, faces, low, high in (('base', white, y, rim), ('ink', red, rim, face)):
        for loop in glyph[key]:
            start = len(lower)
            for i, (a, c) in enumerate(loop):
                j, k = start+i, start+(i+1) % len(loop)
                faces.append((j, k, k+n, j+n))
                px, pz = x-u-a*.0001, z+v+c*.0001
                lower.append((px, low, pz))
                upper.append((px, high, pz))
    white.extend(tuple(reversed(f)) for f in glyph['back'])
    white.extend(tuple(i+n if i < m else i for i in f) for f in glyph['rim'])
    red.extend(tuple(i+n for i in f) for f in glyph['front'])
    b.mesh(lower+upper, white+red, BACKING)
    slot = b.slots.setdefault(RED, len(b.slots))
    b.indices[-len(red):] = [slot]*len(red)


def build(b):
    """Append the complete inscription to a campuskit.Kit, leaving flush to the caller."""
    letters = json.loads(DATA.read_text(encoding='utf-8'))
    b.define(BACKING, '#f5f3ee', .43)
    b.define(RED, '#b82032', .36)
    half_span = (len(LINES[0])-1)*.3305/2
    for i, char in enumerate(LINES[0]):
        _letter(b, letters[char], i*.3305-half_span, .2715)
    # Same outer alignment as the first line. The central gap is wider
    # than the regular advance, but narrower than an extra full character.
    left, right = LINES[1].split('　')
    for first, word in ((-half_span, left), (half_span-(len(right)-1)*.395, right)):
        for i, char in enumerate(word):
            _letter(b, letters[char], first+i*.395, -.2715)
