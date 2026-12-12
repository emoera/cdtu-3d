"""Training centre beside the long-span workshop. Coordinates in plan metres.

+X runs to the right, +Y up the page. S/N/E/W below denote *paper* sides.
The assembler places each Kit independently. The exterior schedule contains
only opening centres, widths, blind coverage, niches and curtain divisions.

Sections are estimates. The exterior stair rises from -.4 through 1.7 and
3.8 in equal runs, suggesting 5.9 at the granite terrace. The curtain note
gives 4.3 m. Window tags suggest 4.3 / 2.7 / 3.3 m openings. Sills, roof
build-ups, glazing profiles, blinds' positions and roof furniture are inferred.
"""
import json
from itertools import pairwise
from math import ceil
from pathlib import Path
from random import Random

ORIGINS = {'S06': (114.3, 35.4), 'S07': (53.5, 9.), 'S07C': (88.6, 6.1)}
LEVELS = (0., 5.9, 10.2, 14.5, 18.8, 23.4)
_PLAN = json.loads((Path(__file__).resolve().parents[1] /
                    'data/yibin/survey/training.json').read_text(encoding='utf-8'))
_MULLIONS = _PLAN['mullions']
# Party lines at the two ends of the four-storey link.
LEFT, RIGHT = 80.55, 96.6
ROOF = LEVELS[-1]


def _divide(a, b, n):
    return [a+(b-a)*i/n for i in range(n+1)]


class _Wing:
    def __init__(self, b, zone):
        self.b, self.zone, self.lod = b, zone, b.lod
        self.x, self.y = ORIGINS[zone]
        self.rng = Random(1101 + list(ORIGINS).index(zone))

    def pt(self, x, y, z):
        return x-self.x, y-self.y, z

    def block(self, x, y, r, t, z, h, mat):
        if min(r-x, t-y, h-z) > .0001:
            self.b.box(self.pt((x+r)/2, (y+t)/2, (z+h)/2), (r-x, t-y, h-z), mat)

    def line(self, a, b, radius=.038, mat='frame'):
        self.b.rod(self.pt(*a), self.pt(*b), radius, mat, n=6)

    def patch(self, pts, mat):
        self.b.face([self.pt(*p) for p in pts], mat)

    def plate(self, bounds, z, mat='concrete', depth=.24):
        self.block(*bounds, z-depth, z, mat)
        if mat == 'cdtuf_roof' and self.lod < 2:
            x, y, r, t = bounds
            for u in _divide(x, r, ceil((r-x)/6.2))[1:-1]:
                self.patch([(u, y, z+.004), (u+.03, y, z+.004),
                            (u+.03, t, z+.004), (u, t, z+.004)], 'training_seam')
            for v in _divide(y, t, ceil((t-y)/6.2))[1:-1]:
                self.patch([(x, v, z+.006), (r, v, z+.006),
                            (r, v+.03, z+.006), (x, v+.03, z+.006)], 'training_seam')

    def parapet(self, bounds, z, rise=.8, thick=.28):
        x, y, r, t = bounds
        for rect in [(x, y, r, y+thick), (x, t-thick, r, t),
                     (x, y+thick, x+thick, t-thick), (r-thick, y+thick, r, t-thick)]:
            self.block(*rect, z, z+rise-.065, 'plaster')
            self.block(*rect, z+rise-.065, z+rise, 'frame')

    def housing(self, x, y, w, d, h):
        """Parapet-set stair head with a vented end and folded flashing."""
        top = ROOF+h
        self.block(x, y, x+w, y+d, ROOF, top, 'plaster')
        self.block(x-.12, y-.12, x+w+.12, y+d+.12, top, top+.105, 'cdtuf_zinc')
        self.plate((x+.1, y+.1, x+w-.1, y+d-.1), top+.12, 'cdtuf_roof', .015)
        self.block(x+.4, y-.07, x+w-.4, y, top-1.29, top-.35, 'frame')
        if self.lod < 2:
            for i in range(8):
                a = top-1.26+i*.117
                self.block(x+.4, y-.12, x+w-.4, y-.055, a, a+.038, 'steel')

    def roof_vent(self, x, y):
        """Small roof projections estimated from aerial imagery."""
        self.block(x, y, x+2.1, y+1.6, ROOF, ROOF+.21, 'stone')
        self.block(x+.22, y+.22, x+1.88, y+1.38, ROOF+.21, ROOF+.78, 'steel')
        self.block(x+.08, y+.08, x+2.02, y+1.52, ROOF+.78, ROOF+.91, 'cdtuf_zinc')
        if self.lod < 2:
            for i in range(4):
                z = ROOF+.26+i*.125
                self.block(x+.2, y+.17, x+1.9, y+1.44, z, z+.049, 'cdtuf_zinc')

    def deck(self, bounds, z):
        """Raised boards above a flat warm roof."""
        self.plate(bounds, z, 'training_deck')
        if self.lod == 2:
            return
        x, y, r, t = bounds
        for a in _divide(y, t, ceil((t-y)/.198))[1:-1]:
            self.patch([(x, a, z+.004), (r, a, z+.004),
                        (r, a+.012, z+.004), (x, a+.012, z+.004)], 'darkbrick')


class _Side:
    """Distances along a facade always increase with the plan coordinate.

    Depth is measured into the building. Returns and heads are solid.
    Glazing is a single transparent pane across the otherwise empty opening.
    """
    def __init__(self, wing, side, plane, floor):
        self.w, self.side, self.plane, self.floor = wing, side, plane, floor
        self.vert = side in 'EW'
        self.sign = 1 if side in 'SW' else -1
        self.low, self.high = LEVELS[floor:floor+2]

    def point(self, u, d, z):
        v = self.plane + d*self.sign
        return (v, u, z) if self.vert else (u, v, z)

    def box(self, a, b, lo, hi, depth, back, mat='frame'):
        x, y, _ = self.point(a, depth, lo)
        r, t, _ = self.point(b, back, hi)
        self.w.block(min(x, r), min(y, t), max(x, r), max(y, t), lo, hi, mat)

    def sheet(self, a, b, lo, hi, d, mat):
        pts = [self.point(u, d, z) for u, z in ((a, lo), (b, lo), (b, hi), (a, hi))]
        self.w.patch(pts if self.side in 'SE' else reversed(pts), mat)

    def bar(self, a, b, lo, hi, d, mat='frame'):
        if self.w.lod == 0:
            self.box(a, b, lo, hi, d-.052, d+.032, mat)
        else:
            self.sheet(a, b, lo, hi, d-.028, mat)

    def blind(self, a, b, lo, hi, d):
        # The roller head stays above the light. Adjacent openings have
        # independent drops, even where the schedule groups them in one run.
        rng = self.w.rng
        draw = rng.choice((.04, .05, .08, .15, .33, .52, .74, .95))
        end = hi-draw*(hi-lo)
        mat = rng.choice(('training_pvc', 'training_pvc', 'training_shade'))
        if self.w.lod == 2:
            if draw > .1:
                self.sheet(a, b, end, hi, d, mat)
            return
        self.sheet(a, b, end, hi, d, mat)
        self.box(a, b, end, end+.035, d-.019, d+.018, 'steel')
        if self.w.lod == 0:
            self.box(a, b, hi-.076, hi+.034, d-.057, d+.057, 'cdtuf_zinc')

    def light(self, a, b, lo, hi, d, shade):
        self.sheet(a, b, lo, hi, d, 'glass_room'+str(self.w.rng.choice((1, 2, 2, 3, 3, 4))))
        if shade:
            self.blind(a+.021, b-.021, lo, hi, d+.17)
        if self.w.lod == 2:
            return
        cols = max(1, round((b-a)/.86))
        for u in _divide(a, b, cols):
            self.bar(u-.031, u+.031, lo, hi, d)
        for z in (lo+.032, hi-.032, hi-.65):
            self.bar(a, b, z-.031, z+.031, d-.012)
        if hi-lo > 3.2:
            self.bar(a, b, lo+.81, lo+.866, d-.012)
        # Reveal depth is set by the measured 300 mm secondary skin.
        self.box(a, b, lo-.04, lo+.012, -.04, d+.03, 'cdtuf_zinc')
        if self.w.lod == 0:
            self.box(a, b, hi-.055, hi, -.042, d, 'stone')

    def doors(self, a, b, height, d, *, opened=False):
        """Paired leaves with a transom. LM heights refer to the aperture."""
        z, c = self.low, (a+b)/2
        rail = z+min(height-.12, 2.42)
        if height > 2.9:
            self.sheet(a, b, rail, z+height, d, 'glass_room2')
        else:
            self.box(a, b, rail, z+height, d-.045, d+.045, 'steel')
        for x in (a, b):
            self.box(x-.042, x+.042, z, z+height, d-.063, d+.047)
        self.box(a, b, rail-.046, rail+.046, d-.065, d+.06)
        if height > 3.6:
            self.bar(a, b, rail+1.04, rail+1.104, d)
        if opened:
            # The two leaves swing out from the centre pair of the vestibule.
            for x in (a+.055, b-.055):
                self.box(x-.023, x+.023, z+.075, rail-.045, d-(c-a)+.04, d, 'glass_room2')
                self.box(x-.04, x+.04, z+.04, rail-.04, d-(c-a), d-(c-a)+.054)
                self.box(x-.04, x+.04, z+.05, z+.17, d-(c-a), d)
        else:
            self.sheet(a, b, z, rail, d, 'glass_room1')
            self.box(c-.036, c+.036, z, rail, d-.055, d+.048)
            self.box(a, b, z+.01, z+.128, d-.063, d+.031, 'steel')
            if self.w.lod < 2:
                for x in (c-.103, c+.103):
                    self.box(x-.017, x+.017, z+.81, z+1.43, d-.127, d-.018, 'silver')

    def grille(self, a, b, lo, hi, d):
        # The plan shows a second return behind the outer masonry module.
        # A pale ventilated grille is an interpretation of its street face.
        self.box(a, b, lo, hi, d, d+.11, 'training_reveal')
        if self.w.lod == 2:
            return
        for u in (a+.036, b-.036):
            self.bar(u-.036, u+.036, lo, hi, d-.06, 'cdtuf_zinc')
        for z in _divide(lo+.04, hi, ceil((hi-lo)/.15))[:-1]:
            self.sheet(a+.035, b-.035, z, z+.08, d-.082, 'cdtuf_zinc')

    def curtain(self, a, b, grid, d=0., *, shades=(), doors=(), fins=False, continuous=False):
        """Storey glass and projecting mullion caps, clipped to the jambs."""
        lo, hi = self.low, self.high
        bars = _MULLIONS[grid] if isinstance(grid, str) else grid
        pts = [a]+[x for x in bars if a+.12 < x < b-.12]+[b]
        for x, y in pairwise(pts):
            c = (x+y)/2
            if any(abs(c-u) < .015 for u in doors):
                self.doors(x, y, hi-lo-.35, d, opened=(c == 88.5))
                continue
            self.sheet(x, y, lo, hi, d, 'glass_room'+str(self.w.rng.choice((2, 3, 3, 4))))
            if any(s < c < e for s, e in shades):
                self.blind(x+.017, y-.017, lo+.07, min(hi, lo+4.3), d+.21)
        for i, x in enumerate(pts):
            self.bar(x-.04, x+.04, lo, hi, d)
            if fins and i and i < len(pts)-1:
                self.box(x-.047, x+.047, lo+.09, hi-.31, d-.29, d-.01, 'cdtuf_zinc')
        if not continuous:
            self.box(a, b, hi-.32, hi-.009, d-.068, d+.42, 'training_spandrel')
        for z in (hi-1.06, hi-.319):
            self.bar(a, b, z-.034, z+.034, d-.019)
        if not doors and self.w.lod < 2:
            self.bar(a, b, lo+.89, lo+.95, d-.019)

    def wall(self, a, b, *, doors=(), glass=(), schedule=True, depth=None):
        """Fill only the opaque intervals, leaving true window and door holes."""
        # Stop the wall just under the upper finish. The slab extends into
        # its backing, with no coplanar sill or deck faces at the junction.
        k, z, top = self.floor, self.low, self.high-.008
        thick = (.52 if k else .20) if depth is None else depth
        recess = .4 if thick >= .5 else .1
        mat = 'plaster' if k else 'stone'
        holes = [(c-width/2, c+width/2, 'door', h) for c, width, h in doors]
        holes += [(p, q, 'screen', props) for p, q, *props in glass]
        if schedule:
            key = self.w.zone+'_'+self.side
            for u, width, blind in _PLAN['windows'][k].get(key, ()):
                if a <= u < b:
                    holes.append((u-width/2, u+width/2, 'window', blind))
            for u in _PLAN['niches'][k].get(key, ()):
                if a <= u < b:
                    holes.append((u-.7, u+.7, 'niche', None))
        end = a
        for p, q, kind, prop in sorted(holes):
            if p < end-.002 or q > b+.002:
                raise ValueError((self.w.zone, self.side, k+1, p, q, end, b))
            if p > end+.001:
                self.box(end, p, z, top, 0, thick, mat)
                if self.w.lod == 0 and k and p-end > 1.4:
                    for u in _divide(end, p, round((p-end)/.84))[1:-1]:
                        self.sheet(u-.008, u+.008, z, top, -.003, 'stone')
            if kind == 'niche':
                self.box(p, q, z, z+.8, 0, thick, mat)
                self.box(p, q, top-.8, top, 0, thick, mat)
                self.grille(p, q, z+.8, top-.8, recess)
            elif kind == 'window':
                height = (4.3, 2.7, 2.7, 2.7, 3.3)[k]
                if k == 0 and q-p < .7:
                    height = 2.5
                if k == 0 and self.side == 'W' and 54 < (p+q)/2 < 55:
                    height = 2.7
                low = z+.8
                self.box(p, q, z, low, 0, thick, mat)
                self.box(p, q, low+height, top, 0, thick, mat)
                self.light(p, q, low, low+height, recess, prop)
            elif kind == 'door':
                self.box(p, q, z+prop, top, 0, thick, mat)
                self.doors(p, q, prop, recess)
            else:
                grid, inset, shades = prop
                self.curtain(p, q, grid, inset, shades=shades)
            end = q
        if b > end+.001:
            self.box(end, b, z, top, 0, thick, mat)
        if not k:
            edge = a
            for p, q, kind, _ in sorted(holes):
                if kind not in ('door', 'screen'):
                    continue
                if p > edge:
                    self.box(edge, p, -.09, .28, -.029, 0., 'room_skirt')
                edge = q
            if edge < b:
                self.box(edge, b, -.09, .28, -.029, 0., 'room_skirt')
        elif self.w.lod < 2:
            # Narrow joint along the slab. Leave a break at recessed glass.
            edge = a
            for p, q, *_ in glass:
                if p > edge:
                    self.sheet(edge, p, top-.035, top-.012, -.004, 'stone')
                edge = q
            if edge < b:
                self.sheet(edge, b, top-.035, top-.012, -.004, 'stone')


def _tower_base(w):
    """Two recessed entries face one another across the width at J/K."""
    from yibin_training_fitout import ground
    z = LEVELS[1]
    for x0, x1, y0, y1 in ((RIGHT, 132.45, -.35, 12.8), (96.1, 132.45, 12.8, 47.8),
                            (98.9, 131.55, 47.8, 50.125), (98.9, 132.45, 50.125, 50.65),
                            (96.1, 132.45, 50.65, 71.65)):
        ground(w,x0,y0,x1,y1)
    _Side(w, 'S', -.35, 0).wall(RIGHT, 132.45)
    _Side(w, 'N', 71.65, 0).wall(96.1, 132.45)
    east = _Side(w, 'E', 132.45, 0)
    east.wall(-.15, 47.8, doors=((3.4875, 1.7, 5.1),))
    east.wall(50.125, 71.45)
    _Side(w, 'E', 131.55, 0).wall(47.8, 50.125, doors=((49.0125, 1.8, 5.1),))
    west = _Side(w, 'W', 96.1, 0)
    west.wall(12.8, 47.8, doors=((17., 1.7, 5.1), (46., 1.7, 5.1)))
    west.wall(50.65, 71.45)
    _Side(w, 'W', 98.9, 0).wall(47.8, 50.65, doors=((49.225, 1.7, 5.1),))
    for x, r, end in ((96.1, 98.9, 50.65), (131.55, 132.45, 50.125)):
        w.block(x, 47.6, r, 47.8, 0., z, 'stone')
        w.block(x, end, r, end+.2, 0., z, 'stone')
    # Close just the shallow offset at the back of the entrance recess.
    w.block(96.1, 12.8, RIGHT, 13., 0., z, 'stone')
    w.block(RIGHT, -.6, RIGHT+.2, -.35, 0., z, 'stone')
    for a, b in ((-.35, 6.2), (11.8, 12.8)):
        w.block(RIGHT, a, RIGHT+.2, b, 0., z, 'stone')


def _tower_side(w, k):
    upper = k > 1
    z, h = LEVELS[k:k+2]
    south = ((109.65, 118.95, 'tower_s', .55, ()),) if upper else ()
    north = ((122.95, 131.25, 'tower_n', .55, ((123., 131.),)),) if upper else ()
    _Side(w, 'S', -1.15, k).wall(RIGHT, 132.75, glass=south, depth=.58)
    _Side(w, 'N', 71.95, k).wall(95.8, 132.75, glass=north, depth=.58)
    east = _Side(w, 'E', 132.75, k)
    if not upper:
        east.wall(-.57, 71.37)
    else:
        east.wall(-.57, 38.15)
        east.wall(50.65, 71.37)
        # Storey 4 has a timber terrace behind a second glazed screen.
        # Storey 5 steps back to the inner glazing line, open above the deck.
        if k < 4:
            _Side(w, 'E', 132.2, k).curtain(38.15, 50.65, 'tower_e',
                                            shades=((38.15, 50.65),), fins=True)
        if k >= 3:
            _Side(w, 'E', 128.4, k).curtain(38.15, 50.65, 'tower_e5',
                                            shades=((38.15, 50.65),) if k == 4 else ())
        back = 128.31 if k >= 3 else 132.12
        for y in (37.92, 50.65):
            w.block(back, y, 132.75, y+.23, z, h, 'plaster')
    west = [(16.1, 18.3, 'tower_w', .55, ()), (44.7, 47.6, 'tower_w', .55, ())]
    if k == 4:
        west.append((48.875, 70.55, 'tower_w5', .55, ((51., 70.55),)))
    _Side(w, 'W', 95.8, k).wall(12.8, 71.37, glass=west, depth=.58)
    w.block(95.8, 12.8, RIGHT, 13.05, z, h, 'plaster')
    end = _Side(w, 'W', RIGHT-.012, k)
    if k == 4:
        end.wall(-.57, 12.8, doors=((8.6087, 2., 4.35),), schedule=False, depth=.22)
    elif k == 1:
        end.wall(-.57, 6.25, schedule=False, depth=.22)
        end.wall(11.75, 12.8, schedule=False, depth=.22)
    elif k == 2:
        end.wall(-.57, 12.8, doors=((7.95, 2., 3.),), schedule=False, depth=.22)
    else:
        end.wall(-.57, 12.8, schedule=False, depth=.22)


def _tower_slab(w, k):
    """Separate the open courtyard from the longer glazed atrium.

    Assemble each ring as rectangular strips. No underlying plate crosses
    the openings. The courtyard starts one floor above grade and steps out
    at its far end above the second floor.
    """
    z = LEVELS[k]
    mat = 'cdtuf_roof' if k == 5 else 'concrete'
    x, r = 109.55, 119.05
    atrium = (12.25, 31.) if k == 1 else (8.95, 30.9)
    court_end = 47.6 if k == 2 else 50.65
    step = 128.31 if k >= 3 else 132.65
    for rect in ((RIGHT, -1.05, x, 12.8), (95.9, 12.8, x, 71.85),
                 (r, -1.05, 132.65, 38.15), (r, 38.15, step, 50.65),
                 (r, 50.65, 132.65, 71.85),
                 (x, -.46 if 3 <= k < 5 else -1.05, r, atrium[0]),
                 (x, atrium[1], r, 38.1), (x, court_end, r, 71.85)):
        w.plate(rect, z, mat)
    if k == 1:
        w.deck((x, 38.1, r, court_end), z)
    if k == 3:
        w.deck((128.31, 38.15, 132.13, 50.65), z)


def _court(w, k):
    """Windows visible down the open light well."""
    end = 47.6 if k == 1 else 50.65
    for side, plane in (('E', 109.55), ('W', 119.05)):
        row = _Side(w, side, plane, k)
        row.wall(38.1, end, glass=((38.1, 44.1, _divide(38.1, 44.1, 5), .15, ()),
                                  (44.7, end-.15, _divide(44.7, end-.15, 4), .15, ())),
                 schedule=False, depth=.38)
    row = _Side(w, 'N', 38.1, k)
    row.wall(109.55, 119.05, glass=((109.55, 119.05, _divide(109.55, 119.05, 7), .15, ()),),
             schedule=False, depth=.3)
    row = _Side(w, 'S', end, k)
    if k == 1:
        row.curtain(109.55, 119.05, _divide(109.55, 119.05, 7))
        return
    lo, hi = LEVELS[k:k+2]
    start = 109.55
    for i in range(6):
        u = 110.8+i*1.4
        row.box(start, u-.35, lo, hi, 0., .32, 'plaster')
        row.box(u-.35, u+.35, lo, lo+.95, 0., .32, 'plaster')
        row.box(u-.35, u+.35, lo+3.35, hi, 0., .32, 'plaster')
        row.light(u-.35, u+.35, lo+.95, lo+3.35, .2, True)
        start = u+.35
    row.box(start, 119.05, lo, hi, 0., .32, 'plaster')


def _atrium(w):
    # Edge kerbs and balustrades are visible through the long rooflight.
    for k, z in enumerate(LEVELS[1:-1], 1):
        y, t = (12.25, 31.) if k == 1 else (8.95, 30.9)
        for side, v, a, b in (('E', 109.55, y, t), ('W', 119.05, y, t),
                              ('N', y, 109.55, 119.05), ('S', t, 109.55, 119.05)):
            row = _Side(w, side, v, k)
            row.box(a, b, z, z+.12, 0., .126, 'stone')
            row.box(a, b, z+1.08, z+1.14, 0., .108)
            row.sheet(a, b, z+.12, z+1.09, .052, 'glass_room0')
            if w.lod < 2:
                for u in _divide(a, b, ceil((b-a)/1.45)):
                    row.box(u-.021, u+.021, z+.09, z+1.08, .018, .086, 'steel')
    w.parapet((109.28, 8.68, 119.32, 31.17), ROOF, .41, .27)
    w.parapet((109.28, 37.83, 119.32, 50.92), ROOF, .64, .27)
    # Shallow two-pitch glazing on steel rafters, clear to the gallery below.
    grid = _divide(8.76, 31.09, 14)
    for x, r, z, h in ((109.36, 114.3, ROOF+.41, ROOF+1.06),
                       (114.3, 119.24, ROOF+1.06, ROOF+.41)):
        for a, b in pairwise(grid):
            w.patch([(x, a, z), (r, a, h), (r, b, h), (x, b, z)], 'glass_room3')
        for y in grid:
            w.line((x, y, z), (r, y, h), .066)
        for i in range(4):
            u, v = x+(r-x)*i/4, z+(h-z)*i/4
            w.line((u, grid[0], v), (u, grid[-1], v), .052 if i else .094)
    for y, sign in ((grid[0], 1), (grid[-1], -1)):
        end = [(109.36, y, ROOF+.41), (119.24, y, ROOF+.41), (114.3, y, ROOF+1.06)]
        w.patch(end[::sign], 'glass_room4')
    w.line((119.24, grid[0], ROOF+.41), (119.24, grid[-1], ROOF+.41), .094)


def _tower(w):
    _tower_base(w)
    for k in range(1, 6):
        _tower_slab(w, k)
        if k < 5:
            _tower_side(w, k)
            _court(w, k)
    _atrium(w)
    # Follow the notch above the fourth-floor side terrace.
    for rect in ((RIGHT, -1.05, 132.65, -.77), (95.9, 71.57, 132.65, 71.85),
                 (RIGHT, -.77, RIGHT+.28, 13.08), (95.9, 12.8, RIGHT, 13.08),
                 (95.9, 13.08, 96.18, 71.57), (132.37, -.77, 132.65, 37.87),
                 (132.37, 50.93, 132.65, 71.57), (128.03, 37.87, 132.65, 38.15),
                 (128.03, 50.65, 132.65, 50.93), (128.03, 38.15, 128.31, 50.65)):
        w.block(*rect, ROOF, ROOF+.73, 'plaster')
        w.block(*rect, ROOF+.73, ROOF+.8, 'frame')
    w.housing(97.8, 13.1, 7.65, 4.85, 2.86)
    w.housing(97.8, 44.55, 7.65, 3.46, 2.56)
    for x in (106.2, 106.85):
        # Two small roof pipes near the stepped head, off the glazed cap.
        w.b.cylinder(w.pt(x, 15.7, ROOF+.42), .12, .84, 'steel')
        w.b.cylinder(w.pt(x, 15.7, ROOF+.865), .19, .072, 'cdtuf_zinc')


def _columns(w):
    """Edge piers visible behind clear lights. Interior fit-out is separate."""
    for k, (z, h) in enumerate(pairwise(LEVELS)):
        half = .30 if k else .35
        if w.zone == 'S06':
            ys = (0., 6., 12., 18.55, 24.6, 31.2, 37.8, 44.4, 51., 57.6, 64.2, 70.8)
            pts = [(x, y) for x in (97., 131.6) for y in ys
                   if k < 3 or (x, y) != (131.6, 44.4)]
            pts += [(x, y) for x in (106., 109.3, 119.3, 122.6) for y in (0., 70.8)]
        else:
            pts = [(x, y) for x in (26.8, 29.8, 38.2, 46.6, 55., 63.4, 71.8, 80.2)
                   for y in (0., 18.)]
            pts += [(80.2, 9.), (80.2, 12.)]
        for x, y in pts:
            # The ground floor south wall is flush to the outside of the posts.
            v = max(y-half, -.145) if not k and w.zone == 'S06' else y-half
            w.block(x-half, v, x+half, y+half, z, h-.24, 'room_column')


def _stairs(w):
    """Outside flight TJ1 to the granite terrace, three sets of 14 risers.

    The lower approach is brought up to the model's level campus paving.
    Retain the 1.7 and 3.8 m landings, 300 mm going and 1.5 m platforms.
    """
    x, r = 13.85, 16.8
    levels = (-.04, 1.7, 3.8, LEVELS[1])
    w.plate((13.28, -3.15, 17.24, -1.7), levels[0], 'stone', .28)
    for j, y in enumerate((-1.7, 3.7, 9.1)):
        z, top = levels[j:j+2]
        for i in range(13):
            a, b = y+i*.3, y+(i+1)*.3
            h = z+(top-z)*(i+1)/14
            w.block(x, a, r, b, max(-.32, h-.39), h, 'paving')
            if w.lod < 2:
                w.block(x, a-.013, r, a+.022, h-.025, h+.003, 'steel')
        if j < 2:
            w.plate((x, y+3.9, r, y+5.4), top, 'paving')
        for u in (x, r):
            # Supporting cheek on each side of the rising slab.
            for off in (-.08, .08):
                w.patch([(u+off, y, -.12), (u+off, y+3.9, -.12),
                         (u+off, y+3.9, top), (u+off, y, z)], 'stone')
            w.patch([(u-.08, y, z), (u+.08, y, z), (u+.08, y+3.9, top),
                     (u-.08, y+3.9, top)], 'stone')
            w.line((u, y, z+1.1), (u, y+3.9, top+1.1))
            if j < 2:
                for s in (-1, 1):
                    a = u-.08 if s == -1 else u+.08
                    w.patch([(a, y+3.9, -.12), (a, y+5.4, -.12), (a, y+5.4, top),
                             (a, y+3.9, top)], 'stone')
                w.line((u, y+3.9, top+1.1), (u, y+5.4, top+1.1))
            for i in range(14 if w.lod < 2 else 4):
                f = i/(13 if w.lod < 2 else 3)
                v = y+3.9*f
                t = z+(top-z)*f
                w.line((u, v, t), (u, v, t+1.1), .021, 'steel')
    # Terrace paving wraps around the top landing.
    z = LEVELS[1]
    w.plate((13.21, 13., 17.15, 18.89), z, 'paving')
    w.plate((17.15, -4.29, 26.27, 18.89), z, 'paving')
    w.block(13.21, 13., 13.48, 18.89, z, z+.98, 'plaster')
    w.block(13.48, 18.62, 26.27, 18.89, z, z+.98, 'plaster')
    w.block(17.15, -4.29, 17.42, 12.92, z, z+.98, 'plaster')
    if w.lod < 2:
        for u in _divide(17.55, 25.95, 9):
            w.block(u-.012, -4.22, u+.012, 18.61, z, z+.005, 'stone')
        for v in _divide(-4., 18.4, 24):
            w.block(17.55, v-.009, 25.95, v+.009, z, z+.006, 'stone')


def _bar_base(w):
    z = LEVELS[1]
    for rect in ((13.85, 0., 17.8, 18.35), (17.8, -3.3, 79.85, 18.35),
                 (29.6, 18.35, 79.85, 18.85), (79.85, -.6, LEFT, 18.85)):
        w.plate(rect, 0., 'concrete', .4)
    south = _Side(w, 'S', -3.3, 0)
    south.wall(17.8, 79.85, doors=((22.2, 1.8, 2.8), (43.3, 1.8, 3.),))
    w.block(17.8, -3.1, 18., 13., 0., z-.24, 'stone')
    w.block(13.85, 12.8, 17.8, 13., 0., z-.23, 'stone')
    w.block(13.85, 13., 14.05, 18.15, 0., z-.24, 'stone')
    w.block(79.65, -3.1, 79.85, -.6, 0., z, 'stone')
    w.block(79.85, -.6, LEFT, -.4, 0., z, 'stone')
    _Side(w, 'N', 18.35, 0).wall(13.85, 29.6, doors=((16.8, 1.8, 2.8),
                                                    (25.5, 1.8, 2.8)))
    w.block(29.6, 18.15, 29.8, 18.65, 0., z, 'stone')
    _Side(w, 'N', 18.85, 0).wall(29.6, LEFT, doors=((31.3396, 1.7, 5.1),
                                                   (78.4, 1.7, 5.1)))
    # Folded aluminium wraps the front of the single-storey projection.
    for p, q in ((17.35, 17.8), (19.45, 21.3), (29.1, 30.5),
                 (37.5, 38.9), (71.05, 72.5), (79.15, LEFT)):
        w.block(p, -4.35, q, -3.3, -.23, z-.35, 'cdtuf_zinc')
    w.plate((26.27, -4.29, LEFT, -.42), z, 'cdtuf_roof')
    w.plate((26.27, 18.42, LEFT, 18.89), z, 'cdtuf_roof')
    w.block(17.15, -4.36, LEFT, -4.29, z-.48, z+.15, 'cdtuf_zinc')
    w.block(17.15, -4.3, 26.27, -4.06, z, z+.98, 'plaster')
    w.block(26.27, -4.29, LEFT, -4.08, z, z+.33, 'stone')
    w.block(LEFT-.2, -4.29, LEFT, -.6, z, z+.33, 'stone')
    w.block(26.27, -4.06, 26.48, -.6, z, z+.98, 'plaster')
    for x, r in ((23.1, 27.3), (31.9, 36.1), (40.3, 44.5), (74., 77.65)):
        w.block(x, -4.15, x+.1, -3.3, .12, z-.42, 'steel')
        w.block(r-.1, -4.15, r, -3.3, .12, z-.42, 'steel')
    # A long plain bay on the plan between the two groups of openings.
    if w.lod < 2:
        for u in _divide(45.9, 71.05, 15)[1:-1]:
            south.sheet(u-.012, u+.012, 0., z-.3, -.005, 'darkbrick')
        for v in (1.3, 2.7, 4.1):
            south.sheet(45.9, 71.05, v, v+.019, -.008, 'darkbrick')
    _stairs(w)


def _bar_upper(w, k):
    z, h = LEVELS[k:k+2]
    if k == 1:
        # The second floor has continuous glazing on three sides, set back
        # from the heavier cladding on the upper storeys.
        w.plate((26.27, -.42, LEFT, 18.42), z)
        _Side(w, 'S', -.6, k).curtain(26.2, LEFT, 'bar_s2', shades=((26., 80.),), fins=True)
        _Side(w, 'N', 18.6, k).wall(26.2, LEFT, glass=(
            (26.2, 30.05, 'bar_n2', 0., ()), (32.15, 75.65, 'bar_n2', 0., ((32., 62.),)),
            (77.05, 79.55, 'bar_n2', 0., ())), depth=.25)
        west = _Side(w, 'W', 26.2, k)
        west.wall(-.6, 18.6, doors=((3.0113, 2., 3.94), (7.254, 1.6, 2.4), (10.25, 1.6, 2.4)),
                  glass=((-.6, 2.0113, 'bar_w2', 0., ((0., 2.),)),
                         (4.0113, 6.454, 'bar_w2', 0., ((4., 7.),)),
                         (8.054, 9.45, 'bar_w2', 0., ()), (11.05, 18.6, 'bar_w2', 0., ())),
                  depth=.2)
    else:
        w.plate((25.75, -1.05, LEFT, 19.05), z)
        south, north, west = [], [(27.05, 29.55, (28.3,), .55, ())], []
        if k == 4:
            south.append((26.2, 35.33, 'bar_s5', .55, ((26., 35.33),)))
            north.append((31.96, 46.25, 'bar_n5', .55, ((31.96, 46.25),)))
            west.append((-.6, 5.65, 'bar_w5', .55, ((-.6, 5.65),)))
        west.append((9.45, 15.6, 'bar_w5' if k == 4 else 'bar_w3', .55, ()))
        north.append((77.05, 79.55, (78.45,), .55, ()))
        _Side(w, 'S', -1.15, k).wall(26.2 if k == 4 else 25.65, LEFT,
                                     glass=south, depth=.55)
        _Side(w, 'N', 19.15, k).wall(25.65, LEFT, glass=north, depth=.55)
        _Side(w, 'W', 25.65, k).wall(-.6, 18.6, glass=west, depth=.55)
    if k == 4:
        _Side(w, 'E', LEFT+.012, k).wall(-.6, 12.8, doors=((7.45, 2., 4.35),),
                                         schedule=False, depth=.2)
    elif k == 2:
        _Side(w, 'E', LEFT, k).wall(-.6, 12.8, doors=((7.5, 2., 3.),),
                                    schedule=False, depth=.2)
    elif k == 1:
        w.block(LEFT-.2, -.57, LEFT, 6.25, z, h, 'plaster')
        w.block(LEFT-.2, 8.85, LEFT, 12.8, z, h, 'plaster')
    else:
        w.block(LEFT-.2, -.6, LEFT, 12.8, z, h, 'plaster')


def _bar(w):
    _bar_base(w)
    for k in range(5):
        if k:
            _bar_upper(w, k)
        end = 18.65 if k == 0 else 18.6
        _Side(w, 'E', 80.8, k).wall(12.8, end, glass=((12.8, 17.75, 'bar_e', 0., ()),),
                                    schedule=False, depth=.3)
        w.block(LEFT, end, 80.8, end+.2, LEVELS[k], LEVELS[k+1], 'plaster')
        w.block(LEFT-.025, 12.8, 80.8, 12.91, LEVELS[k], LEVELS[k+1], 'frame')
    w.plate((25.75, -1.05, LEFT, 19.05), ROOF, 'cdtuf_roof')
    w.parapet((25.75, -1.05, LEFT, 19.05), ROOF)
    w.housing(26.74, 9.53, 3.32, 8.4, 2.61)
    w.housing(76.44, 9.47, 3.35, 8.5, 2.67)
    for x in (54., 56.4, 69.1, 71.5):
        w.roof_vent(x, 11.5)


def _link(w):
    """Two full floors, a double-height upper hall and an open roof walk."""
    for k, z in enumerate(LEVELS[:4]):
        if k != 3:
            w.plate((LEFT, -.44, RIGHT, 12.64), z, depth=.38 if not k else .24)
        for side, plane, grid in (('S', -.6, 'link_s'), ('N', 12.8, 'link_n')):
            row = _Side(w, side, plane, k)
            blinds = ((80.7, 96.45),) if k in (1, 3) else ()
            doors = (86.7, 88.5, 90.3) if k == 0 and side == 'S' else ()
            row.curtain(LEFT, RIGHT, grid, shades=blinds, doors=doors, continuous=(k == 2))
        for y in (0., 6., 12.):
            w.block(95.75, y-.32, 96.45, y+.32, z, LEVELS[k+1]-.01, 'plaster')
    for y in (-.6, 12.64):
        w.block(LEFT, y, RIGHT, y+.16, -.38, 0., 'room_skirt')
    z = LEVELS[4]
    w.deck((LEFT, -.44, RIGHT, 12.64), z)
    for side, y, key in (('S', -.6, 'link_s'), ('N', 12.8, 'link_n')):
        row = _Side(w, side, y, 3)
        row.box(LEFT, RIGHT, z, z+.54, 0., .19, 'training_spandrel')
        row.box(LEFT, RIGHT, z+.54, z+.6, -.035, .213, 'steel')
        row.sheet(LEFT, RIGHT, z+.6, z+1.12, .1, 'glass_room1')
        row.box(LEFT, RIGHT, z+1.12, z+1.165, .054, .144)
        for x in _MULLIONS[key]:
            row.box(x-.024, x+.024, z+.53, z+1.13, .071, .136, 'steel')


def build(b, zone):
    """Append exactly one exterior to a Kit, leaving flush to the assembler."""
    from yibin_rooms import palette
    palette(b)
    b.define('cdtuf_zinc', '#b1b5b5', .43, .48)
    b.define('cdtuf_roof', '#999895', .76)
    b.define('training_pvc', '#bbbcb3', .78)
    b.define('training_shade', '#979e9c', .79)
    b.define('training_spandrel', '#374650', .32, .34)
    b.define('training_reveal', '#879197', .64, .26)
    b.define('training_seam', '#74726e', .78)
    b.define('training_deck', '#9e8063', .75)
    w = _Wing(b, zone)
    {'S06': _tower, 'S07': _bar, 'S07C': _link}[zone](w)
    if zone != 'S07C':
        _columns(w)
