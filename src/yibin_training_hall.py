"""S08 training workshop, in metres about the middle of the 1-1 … 1-11 grid.

+X is right and +Y up on the ground plan. The local origin corresponds to
(44, 60.75) in the survey. Wall returns, columns, door and window widths/positions
follow the plan. Nominal opening heights use the last two digits of the tags.
The three pale gables are visible in Y31 at 15–16 s. The dark transverse bands
occur every second column bay in the overhead view. Whether they admit light
is uncertain. Pitch, heights, finishes, trusses and sash divisions are estimates.
"""
import yibin_rooms as rooms


FLOOR = 0.  # shared with the ground floor of S06/S07
X = tuple(i * 8.8 for i in range(-5, 6))
Y = (-33.75, -11.25, 11.25, 33.75)
RIDGES = (-22.5, 0., 22.5)
EAVE = 9.66
CREST = 12.72  # 12.80 including the ridge cap
HEAD = EAVE - .16
UPPER_SILL = 5.68
# C1045 insertions, measured widths .95 m. Both long walls use this row.
SLOTS = (9.725, 16.675, 18.525, 25.475, 36.125, 43.075, 44.925,
         51.875, 62.525, 69.475, 71.325, 78.275, 80.125, 87.075)


class _Wall:
    """Along-wall distances stay in drawing order on both sides."""
    def __init__(self, b, side, end=False):
        self.b, self.side, self.end = b, side, end
        self.axis = 44 if end else 33.75
        self.plane = .30 if end else .10

    def point(self, u, out, z):
        v = self.side * (self.axis + out)
        return (v, u, z) if self.end else (u, v, z)

    def box(self, u, out, z, w, depth, h, mat):
        size = (depth, w, h) if self.end else (w, depth, h)
        self.b.box(self.point(u, out, z), size, mat)

    def pane(self, u, out, z, w, h, mat):
        pts = [self.point(u+du*w/2, out, z+dz*h/2)
               for du, dz in ((-1,-1), (1,-1), (1,1), (-1,1))]
        self.b.face(pts if self.end == (self.side > 0) else pts[::-1], mat)

    def panel(self, left, right, low=FLOOR):
        if right-left < .001:
            return
        w, u = right-left, (left+right)/2
        top = HEAD if self.end else UPPER_SILL
        self.box(u, self.plane, (top+low)/2, w, .30, top-low, 'room_wash')
        if low == FLOOR:
            self.plinth(u, w)

    def plinth(self, u, w):
        self.box(u, self.plane+.16, .18, w-.008, .02, .66, 'room_skirt')

    def upper(self, u):
        # The visible portion of the eave in Y31 at 13.5 s and 15.5 s
        # suggests a row of high lights. Their continuation is inferred.
        low, high = UPPER_SILL, 7.87
        w = 7.90
        z = (low+high)/2
        web = self.b.lod == 2
        self.box(u, .10, (HEAD+high)/2, w, .30, HEAD-high, 'room_wash')
        self.pane(u, .06, z, w, high-low, 'glass_dark' if web else 'glass_room3')
        if web:
            return
        for i in range(-3, 4):
            self.box(u+i*(w-.067)/6, .076, z, .067, .109, high-low, 'frame')
        for h in (low+.035, high-.535, high-.035):
            self.box(u, .087, h, w-.04, .11, .061, 'frame')
        self.box(u, .167, low-.023, w, .247, .059, 'stone')

    def light(self, u, w, h, door=False, sill=0.):
        """Recessed single-sheet glass, with a separate operable pair at doors."""
        low, out = FLOOR+sill, self.plane
        web = self.b.lod == 2
        if self.end and not door:
            out = .30 if self.side > 0 else .40
        glass = 'glass_dark' if web else 'glass_room1' if door else 'glass_room2'
        self.pane(u, out, low+h/2, w, h, glass)
        bars = (-1, 0, 1) if door or w > 2 else (-1, 1)
        if web:
            if door or w > 2:
                self.pane(u, out+.02, low+h/2, .085, h, 'frame')
            return
        for i in bars:
            self.box(u+i*(w-.06)/2, out, low+h/2, .06, .11, h, 'frame')
        rails = [.04, h-.04]
        if door:
            rails += [2.31]
        elif h > 4:
            rails += [1.54, 3.05]
        for z in rails:
            self.box(u, out+.012, low+z, w-.04, .103, .07, 'frame')
        if not door:
            self.box(u, out+.053, low+.022, w+.045, .274, .05, 'stone')
            return
        self.box(u, out+.063, low+1.36, w-.09, .012, .053, 'white')
        self.box(u, out, low+.012, w-.04, .36, .024, 'steel')
        for sign in (-1, 1):
            x = u+sign*.12
            self.box(x, out+.115, low+1.11, .034, .036, .58, 'silver')
            if not self.b.lod:
                for z in (.89, 1.33):
                    self.box(x, out+.06, low+z, .026, .10, .026, 'silver')

    def shutter(self, u):
        """JLM4845. The rolling curtain sits behind the outer reveals."""
        self.box(u, .22, FLOOR+2.25, 4.8, .058, 4.5, 'hall_shutter')
        for side in (-1, 1):
            self.box(u+2.36*side, .28, FLOOR+2.24, .09, .18, 4.48, 'frame')
        self.box(u, .31, FLOOR+.06, 4.66, .08, .12, 'frame')
        if self.b.lod == 2:
            return
        self.box(u, -.021, FLOOR+4.68, 5., .45, .45, 'steel')
        for i in range(1, 41):
            self.box(u, .252, FLOOR+.109*i, 4.66, .021, .018, 'steel')

    def infill(self, left, right, openings):
        cursor = left
        for u, w, h, kind in sorted(openings):
            self.panel(cursor, u-w/2)
            # Sill elevation is not dimensioned in the plan.
            sill = .65 if kind == 'C1045' else 0.
            if sill:
                self.box(u, self.plane, FLOOR+sill/2, w, .30, sill, 'room_wash')
                self.plinth(u, w)
            self.panel(u-w/2, u+w/2, FLOOR+h+sill)
            if kind == 'JLM4845':
                self.shutter(u)
            elif kind == 'LMC7945':
                for sign in (-1, 1):
                    self.light(u+sign*2.975, 1.95, h)
                    self.light(u+sign, 2., h, door=True)
            else:
                self.light(u, w, h, kind.startswith('LM'), sill)
            cursor = u+w/2
        self.panel(cursor, right)


def _envelope(b, side):
    wall = _Wall(b, side)
    lights = [(u-44, .95, 4.5, 'C1045') for u in SLOTS]
    lights += [(u-44, 2., 4.5, 'LM2045') for u in (30.7, 57.6535)]
    if side < 0:
        lights.append((4.4-44, 7.9, 4.5, 'LMC7945'))
    for x in X:
        # The 900 mm wraps at the columns project 300 mm past the infill.
        wall.box(x, .4, (HEAD+FLOOR)/2, .90, .30, HEAD-FLOOR, 'room_column')
        wall.box(x, .38, .20, .92, .36, .68, 'room_skirt')
        if x != X[-1]:
            wall.infill(x+.45, x+8.35, [a for a in lights if x < a[0] < x+8.8])
            wall.upper(x+4.4)
    wall.box(0, .37, HEAD-.27, 88.96, .40, .54, 'room_column')
    wall.box(0, .359, HEAD-.576, 88.95, .409, .072, 'hall_reveal')
    wall.box(0, .28, HEAD+.08, 89., .56, .16, 'hall_reveal')

    end = _Wall(b, side, end=True)
    for y in Y:
        shift = .125 if y < -30 else -.125 if y > 30 else 0.
        end.box(y+shift, .425, (HEAD+FLOOR)/2,
                1.-2*abs(shift), .05, HEAD-FLOOR, 'room_column')
    for y in RIDGES:
        openings = [(y, 4.8, 4.5, 'JLM4845')]
        for sign in (-1, 1):
            openings += [(y+sign*4.7, 2., 3., 'LM2030'),
                         (y+sign*8.25, 2.8, 4.5, 'curtain')]
            # Short fins on the drawing extend 1.35 m beyond 1-1 and 1-11.
            for offset in (2.75, 6.65):
                u = y+sign*offset
                end.box(u, .90, 2.447, .40, .90, 5.18, 'room_column')
                end.box(u, .896, 5.06, .413, .907, .046, 'hall_shutter')
        end.infill(y-10.75, y+10.75, openings)
        # Closed triangular end wall rising from the horizontal eave line.
        tri = [(y-11.25, HEAD), (y+11.25, HEAD), (y, CREST-.16)]
        verts = [(side*44.30+dx, v, z) for dx in (-.15, .15) for v, z in tri]
        b.mesh(verts, [(2,1,0), (3,4,5), (0,1,4,3), (1,2,5,4), (2,0,3,5)], 'room_wash')
    end.box(0, .405, HEAD-.275, 67.56, .28, .53, 'room_column')
    end.box(0, .399, HEAD-.576, 67.56, .28, .072, 'hall_reveal')


def _pitch(b, ridge, sign, x, w, start, stop, top, thickness, mat):
    """An inclined solid on the plane of one roof slope. Distances from ridge."""
    slope = (CREST-EAVE)/11.25
    a, c = sorted((sign*start, sign*stop))
    verts = [(x+dx, ridge+v, CREST-abs(v)*slope+dz)
             for dz in (top-thickness, top) for dx, v in
             ((-w/2, a), (w/2, a), (w/2, c), (-w/2, c))]
    b.mesh(verts, [(3,2,1,0), (4,5,6,7), (0,1,5,4),
                   (1,2,6,5), (2,3,7,6), (3,0,4,7)], mat)


def _roof(b):
    # In the overhead image each dark transverse line follows a pair of
    # opposite slopes. Keep the strips flush and avoid adding raised lanterns.
    cuts = X[2:-1:2]
    for y in RIDGES:
        for sign in (-1, 1):
            left = -44.58
            for x in cuts:
                _pitch(b, y, sign, (left+x-.60)/2, x-.60-left, 0, 11.25,
                       0, .16, 'hall_sheet')
                _pitch(b, y, sign, x, 1.2, 0, 11.25, 0, .16, 'hall_band')
                if b.lod < 2:
                    for dx in (-.6, .6):
                        _pitch(b, y, sign, x+dx, .081, .176, 11.14,
                               .071, .097, 'hall_trim')
                left = x+.6
            _pitch(b, y, sign, (left+44.58)/2, 44.58-left, 0, 11.25,
                   0, .16, 'hall_sheet')
            length = 11.26 if y*sign > 0 else 11.25
            for side in (-1, 1):
                _pitch(b, y, sign, side*44.53, .14, 0, length, .056, .282, 'hall_trim')
            _pitch(b, y, sign, 0, 89.19, 0, .214, .08, .092, 'hall_cap')
            if not b.lod:
                for i in range(-60, 61):
                    x = i * 8.8/12
                    if all(abs(x-c) > .64 for c in cuts):
                        _pitch(b, y, sign, x, .036, .216, 11.13, .033, .043, 'hall_cap')
    for i, y in enumerate(Y):
        gutter = y if i in (1,2) else y+(-.231 if y < 0 else .231)
        # Drip edges enclose the gutter and close the two transverse ends.
        b.box((0, gutter, EAVE+.044), (89.16, .72, .098), 'hall_reveal')
        for s in (-1, 1):
            b.box((0, gutter+.33*s, EAVE+.099), (89.19, .055, .188), 'hall_trim')
            b.box((44.55*s, gutter, EAVE+.103), (.078, .625, .181), 'hall_trim')


def _frame(b):
    """The grid and the two runs of 200 mm partitions are from the plan."""
    for y in Y:
        for x in X:
            b.box((x, y, (FLOOR+HEAD)/2), (.8, 1., HEAD-FLOOR), 'room_column')
        if abs(y) < 12:
            for side in (-1, 1):
                b.box((30.8*side, y, (HEAD+FLOOR)/2), (26.4, .20, HEAD-FLOOR), 'room_wash')
            b.box((0, y, HEAD-.34), (88., .35, .68), 'room_column')
    if b.lod == 2:
        return
    for y in RIDGES:
        # A tied, pitched truss bears on each opposing pair of columns.
        for x in X:
            b.box((x, y, 8.68), (.224, 22.5, .202), 'hall_trim')
            for sign in (-1, 1):
                _pitch(b, y, sign, x, .20, 0, 11.25, -.26, .20, 'hall_trim')
                if not b.lod:
                    for i in range(4):
                        p = (x, y+sign*i*2.8125, CREST-.36-i*(CREST-EAVE)/4)
                        toe = (x, y+sign*(i+1)*2.8125, 8.68)
                        b.rod(p, toe, .074, 'hall_trim', n=6)
                        if i or sign > 0:
                            b.rod((x, p[1], 8.68), p, .054, 'steel', n=6)
        for sign in (-1, 1):
            for i in range(1, 8):
                _pitch(b, y, sign, 0, 88., i*1.40625-.05, i*1.40625+.05,
                       -.16, .115, 'hall_trim')
        if not b.lod:
            for offset in (-5.15, 5.15):
                # The plan gives design illuminance but no luminaire schedule.
                b.box((0, y+offset, 8.553), (87.7, .124, .076), 'steel')
                for i in range(20):
                    x = (i-9.5)*4.4
                    b.box((x, y+offset, 8.485), (1.28, .245, .062), 'hall_trim')
                    b.box((x, y+offset, 8.445), (1.22, .213, .021), 'room_spot')


def _returns(b):
    """Short enclosed sections of the plan against the dividing walls.

    Keep the two cross-aisles between them clear. Represent only the outer
    surfaces, with the three M1123 doors identified on the two interior runs.
    """
    for sign in (-1, 1):
        for x in (-16.25, -10.15, 10.15, 16.25):
            b.box((x, sign*12.30, 1.59), (3.48, 2.30, 3.18), 'room_wash')
            b.box((x, sign*12.30, 3.21), (3.53, 2.34, .06), 'concrete')
    b.box((-16.25, -32.725, 1.59), (3.48, 1.95, 3.18), 'room_wash')
    b.box((-16.25, -32.725, 3.21), (3.53, 1.97, .06), 'concrete')
    for x, y, facing in ((-9.95, -13.45, -1), (-9.95, 13.45, 1), (16.45, 11.15, -1)):
        b.box((x, y, 1.15), (1.10, .073, 2.30), 'frame')
        b.box((x, y+facing*.041, 1.12), (1.00, .017, 2.24), 'hall_shutter')
        b.box((x+.31, y+facing*.083, 1.05), (.166, .078, .034), 'silver')


def build(b):
    """Append the single-storey hall to the caller's Kit, without placement."""
    rooms.palette(b)
    b.define('hall_sheet', '#e9e8e2', .44, .14)
    b.define('hall_cap', '#f0f0ed', .38, .23)
    b.define('hall_trim', '#b4b9b8', .45, .43)
    b.define('hall_band', '#77878a', .31, .21)
    b.define('hall_reveal', '#535c60', .72, .08)
    b.define('hall_shutter', '#909a9e', .38, .37)
    # No epoxy hatch is shown in this part of the ground floor.
    b.box((0, 0, (FLOOR-.16)/2), (88.90, 68., FLOOR+.16), 'concrete')
    _frame(b)
    if b.lod < 2:
        _returns(b)
    for side in (-1, 1):
        _envelope(b, side)
    _roof(b)
