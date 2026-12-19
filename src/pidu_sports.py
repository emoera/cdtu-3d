"""Pidu Campus athletic facilities (OSM-registered metric coordinates).

build(kit, osm_id) appends geometry to a Kit placed at each facility's MRR centre.
Covers all 6 OSM sports sites:
  - 515578723: 主田径场与两层膜顶看台 (400m track, football pitch, blue/yellow/red seats, P15)
  - 515578725: 室外标准游泳池及池岸设施
  - 515578726: 西区足球场 (turf pitch, goals, floodlights, fence)
  - 515578727: 西区室外篮球场 (4 full courts, hoops, floodlights, fence)
  - 515578728: 南区室外篮球与排球场群 (8 courts along south campus)
  - 1304965480: 西区白色气膜羽毛球/综合馆 (cable-braced inflatable air-dome, P16)
"""

from math import acos, atan2, ceil, cos, hypot, pi, radians, sin, sqrt
import props

TAU = pi * 2.0
GROUND = 0.055
INLAY = 0.056
KEY = 0.057
MARK = 0.0585

# Rotation (degrees) aligning local +Y with each OSM polygon's long axis.
ANGLES = {
    515578723: 0.390,
    515578725: -31.916,
    515578726: 147.917,
    515578727: 147.618,
    515578728: -121.653,
    1304965480: 58.564,
}


class _Frame:
    """Local metric frame transform delegating directly to campuskit.Kit."""

    def __init__(self, b, x=0.0, y=0.0, z=0.0, angle=0.0):
        if isinstance(b, _Frame):
            x, y, z = b.xyz((x, y, z))
            angle += b.angle
            b = b.b
        self.b = b
        self.lod = b.lod
        self.define = b.define
        self.x, self.y, self.z = x, y, z
        self.c, self.s = cos(angle), sin(angle)
        self.angle = angle

    def xyz(self, p):
        x, y, z = p
        return (self.x + self.c * x - self.s * y, self.y + self.s * x + self.c * y, self.z + z)

    def box(self, loc, size, mat, rot=0.0):
        self.b.box(self.xyz(loc), size, mat, rot + self.angle)

    def rod(self, p, q, r, mat, n=8, r2=None):
        self.b.rod(self.xyz(p), self.xyz(q), r, mat, n=n, r2=r2)

    def cylinder(self, p, r, h, mat, n=12, r2=None):
        self.b.cylinder(self.xyz(p), r, h, mat, n=n, r2=r2)

    def mesh(self, verts, faces, mat):
        self.b.mesh([self.xyz(p) for p in verts], faces, mat)

    def face(self, verts, mat):
        self.b.face([self.xyz(p) for p in verts], mat)


def _paint(b):
    for name, color in (
        ("track", "b14a3d"),
        ("track_edge", "933e33"),
        ("apron", "576f65"),
        ("court_blue", "3d6f99"),
        ("court_sky", "2d8fd5"),
        ("court_navy", "1c4578"),
        ("court_green", "42735f"),
        ("court_red", "b8614a"),
        ("turf1", "3a7935"),
        ("turf2", "549043"),
        ("pool_water", "3795ad"),
        ("pool_tile", "cfd8db"),
        ("fence", "2b433c"),
        ("windbreak_blue", "1d3e6e"),
        ("tank_blue", "1f6ab5"),
        ("dugout_red", "b43c30"),
        ("seat_blue", "265588"),
        ("seat_yellow", "e8be42"),
        ("seat_red", "b93a32"),
        ("membrane", "efeae0"),
        ("dome", "f5f6f3"),
        ("dome_skylight", "e1ebf0"),
        ("dome_blue", "205396"),
        ("scoreboard", "1e2429"),
        ("led_amber", "f0b840"),
        ("surround", "7d827a"),
    ):
        metal = 0.45 if name == "fence" else 0.02
        rough = 0.14 if name == "pool_water" else (0.42 if metal > 0.2 else 0.76)
        b.define("ps_" + name, "#" + color, rough, metal)
    b.define("pd_clear_glass", "#6b8f9c", 0.08, 0.26)


def _line(b, x0, y0, x1, y1, z=MARK, width=0.072, mat="white"):
    dx, dy = x1 - x0, y1 - y0
    ln = hypot(dx, dy)
    if ln < 1e-4:
        return
    w = width * 0.5 / ln
    a, c = dy * w, -dx * w
    b.face([(x0 + a, y0 + c, z), (x1 + a, y1 + c, z), (x1 - a, y1 - c, z), (x0 - a, y0 - c, z)], mat)


def _arc(b, x, y, r, z=MARK, w=0.07, begin=0.0, end=TAU, mat="white"):
    steps = max(10, ceil((end - begin) * sqrt(max(0.5, r)) * (5, 3, 2)[min(b.lod, 2)]))
    v = []
    for i in range(steps + 1):
        t = begin + (end - begin) * i / steps
        for d in (r - w * 0.5, r + w * 0.5):
            v.append((x + d * cos(t), y + d * sin(t), z))
    b.mesh(v, [(j, j + 1, j + 3, j + 2) for j in range(0, steps * 2, 2)], mat)


def _quad(b, x, y, w, d, z, mat):
    a, c = w * 0.5, d * 0.5
    b.face([(x - a, y - c, z), (x + a, y - c, z), (x + a, y + c, z), (x - a, y + c, z)], mat)


def _base(b, w, d, mat):
    b.box((0, 0, GROUND - 0.14), (w, d, 0.28), mat)


def _fence(b, x0, y0, x1, y1, h=4.0, gate=False):
    length = hypot(x1 - x0, y1 - y0)
    f = _Frame(b, x0, y0, 0.0, atan2(y1 - y0, x1 - x0))
    if gate and length > 8.0:
        _fence(f, 0.0, 0.0, length * 0.5 - 1.2, 0.0, h)
        _fence(f, length * 0.5 + 1.2, 0.0, length, 0.0, h)
        f.box((length * 0.5, 0.0, 2.5), (2.4, 0.07, 0.07), "ps_fence")
        return
    n = max(1, ceil(length / 4.0))
    for i in range(n + 1):
        f.box((length * i / n, 0.0, h * 0.5), (0.075, 0.075, h), "ps_fence")
    for z in (0.20, h * 0.5, h):
        f.box((length * 0.5, 0.0, z), (length, 0.05, 0.055), "ps_fence")
    if b.lod < 2:
        spacing = 0.28 if b.lod == 0 else 0.55
        for i in range(1, int(length / spacing)):
            x = i * spacing
            f.box((x, 0.0, h * 0.5), (0.015, 0.015, h - 0.25), "ps_fence")


def _enclose(b, w, d, h=4.0):
    for s in (-1, 1):
        _fence(b, s * w * 0.5, -d * 0.5, s * w * 0.5, d * 0.5, h, gate=True)
        _fence(b, -w * 0.5, s * d * 0.5, w * 0.5, s * d * 0.5, h)


def _floodlight(b, x, y, angle, height=15.0, stadium=False):
    f = _Frame(b, x, y, 0.0, angle)
    f.cylinder((0, 0, 0.45), 0.42 if stadium else 0.30, 0.90 if stadium else 0.70, "concrete")
    f.cylinder((0, 0, height * 0.5), 0.24 if stadium else 0.16, height, "silver", n=10 if stadium else 8, r2=0.11 if stadium else 0.085)
    if stadium and b.lod < 2:
        # Elevated maintenance service platform & safety cage below luminaire rack
        f.box((0.0, 0.12, height - 2.15), (2.5, 1.05, 0.12), "steel")
        for sx in (-1.20, 1.20):
            f.box((sx, 0.12, height - 1.60), (0.05, 1.05, 1.02), "frame")
        f.box((0.0, 0.62, height - 1.12), (2.5, 0.05, 0.05), "frame")
        rows = ((5, height - 0.10), (5, height - 0.72), (4, height - 1.34))
    else:
        rows = ((3, height - 0.15), (2, height - 0.75))
    for n, z in rows:
        f.box((0, 0, z), (0.58 * n, 0.10, 0.09), "frame")
        for i in range(n):
            dx = (i - (n - 1) * 0.5) * 0.55
            f.box((dx, -0.18, z - 0.12), (0.36, 0.24, 0.24), "steel")
            f.box((dx, -0.31, z - 0.12), (0.30, 0.04, 0.20), "light")


def _basketball(b, mat="ps_court_blue"):
    _quad(b, 0, 0, 15.0, 28.0, INLAY, mat)
    for s in (-1, 1):
        _line(b, s * 7.5, -14.0, s * 7.5, 14.0)
    b.cylinder((0, 0, KEY - 0.0005), 1.80, 0.001, "ps_court_red", n=24)
    _arc(b, 0, 0, 1.80)
    _line(b, -7.5, 0, 7.5, 0, MARK + 0.0002)
    for s in (-1, 1):
        f = _Frame(b, angle=0.0 if s > 0 else pi)
        _line(f, -7.5, 14.0, 7.5, 14.0)
        _quad(f, 0, 11.1, 4.9, 5.8, KEY, "ps_court_red")
        _line(f, -2.45, 8.2, 2.45, 8.2)
        _arc(f, 0, 8.2, 1.8, MARK, begin=pi, end=TAU)
        t = acos(6.60 / 6.75)
        _arc(f, 0, 12.425, 6.75, MARK, begin=pi + t, end=TAU - t)
        for side in (-1, 1):
            _line(f, side * 2.45, 8.2, side * 2.45, 14.0)
            _line(f, side * 6.60, 14.0, side * 6.60, 12.425 - 6.75 * sin(t))
        props.build(_Frame(f, 0.0, 14.65, GROUND), "hoop", seed=1)


def _volleyball(b):
    _quad(b, 0, 0, 9.0, 18.0, INLAY, "ps_court_green")
    for s in (-1, 1):
        _line(b, s * 4.5, -9.0, s * 4.5, 9.0)
        _line(b, -4.5, s * 9.0, 4.5, s * 9.0)
        _line(b, -4.5, s * 3.0, 4.5, s * 3.0)
    _line(b, -4.5, 0.0, 4.5, 0.0)
    for s in (-1, 1):
        b.cylinder((s * 5.0, 0.0, 1.25), 0.04, 2.50, "frame", n=8)
    b.box((0.0, 0.0, 2.40), (10.0, 0.03, 0.06), "white")
    b.box((0.0, 0.0, 1.95), (9.8, 0.015, 0.85), "frame")


def _football_lines(b, w=68.0, d=105.0, large=True):
    hw, hd = w * 0.5, d * 0.5
    goal = 7.32 if large else 5.5
    box_d = 16.5 if large else 12.0
    pen = 11.0 if large else 8.5
    circ = 9.15 if large else 7.0
    _arc(b, 0, 0, circ, MARK, 0.11)
    _line(b, -hw, 0, hw, 0, MARK, 0.11)
    for s in (-1, 1):
        f = _Frame(b, angle=0.0 if s > 0 else pi)
        _line(f, -hw, hd, hw, hd, MARK, 0.11)
        _line(f, hw, -hd, hw, hd, MARK, 0.11)
        for dep in (box_d, 5.5 if large else 4.0):
            x = dep + goal * 0.5
            _line(f, -x, hd - dep, x, hd - dep, MARK, 0.11)
            for side in (-1, 1):
                _line(f, side * x, hd, side * x, hd - dep, MARK, 0.11)
        props.build(_Frame(f, 0.0, hd, INLAY), "goal")


def _track_shell(b, r, z, mat):
    half = 42.195
    n = (72, 52, 36)[min(2, b.lod)]
    outline = [
        (r * cos(a), s * half + r * sin(a))
        for s, start in ((1, 0.0), (-1, pi))
        for a in (start + pi * i / n for i in range(n + 1))
    ]
    count = len(outline)
    v = [(x, y, h) for h in (z - 0.35, z) for x, y in outline]
    f = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
    f.extend((i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count))
    b.mesh(v, f, mat)


def _grandstand(b):
    """Pidu main stadium 2-tier grandstand (515578723, P15): arched tubular steel space-frame trusses,
    tensioned white membrane canopy, central glazed VIP/press box, 4 vomitory portals, tiered
    blue/yellow/red spectator seats, front safety railing, and north-end LED scoreboard."""
    front = -49.6
    depth, rise = 0.82, 0.44
    floor = 0.25
    tiers = 12
    rear = floor + tiers * rise

    b.box((-55.2, 0.0, 0.08), (12.4, 108.0, 0.36), "concrete")
    b.box((-60.6, 0.0, rear * 0.5), (2.4, 105.0, rear), "plaster")
    # Front trackside concrete safety parapet & stainless railing along entire grandstand
    b.box((front + 0.35, 0.0, 0.55), (0.28, 103.0, 0.96), "concrete")
    if b.lod < 2:
        b.box((front + 0.35, 0.0, 1.18), (0.06, 103.0, 0.06), "silver")
        for py in range(-50, 52, 4):
            b.cylinder((front + 0.35, float(py), 1.02), 0.03, 0.36, "silver", n=6)

    # Two-tier seating with blue base + yellow/red accent blocks & concrete cross-aisle steps (P15)
    for i in range(tiers):
        x = front - depth * (i + 0.5)
        z = floor + (i + 1) * rise
        b.box((x, 0.0, z * 0.5), (depth, 102.0, z), "concrete")
        seat_mat = "ps_seat_blue"
        if i in (4, 5):
            seat_mat = "ps_seat_yellow"
        elif i in (9, 10):
            seat_mat = "ps_seat_red"
        for yc in (-37.0, -13.0, 13.0, 37.0):
            # Leave recessed openings for 4 spectator vomitory portals on upper tiers (i >= 8)
            if i >= 8 and abs(yc) in (13.0, 37.0):
                b.box((x - 0.05, yc - 6.6, z + 0.14), (0.45, 7.2, 0.28), seat_mat)
                b.box((x - 0.05, yc + 6.6, z + 0.14), (0.45, 7.2, 0.28), seat_mat)
            else:
                b.box((x - 0.05, yc, z + 0.14), (0.45, 20.5, 0.28), seat_mat)

    # 4 Spectator Vomitory Portals (观众入口通道) with dark entry recesses & stainless guardrails
    if b.lod < 2:
        for vy in (-37.0, -13.0, 13.0, 37.0):
            vx = front - depth * 9.8
            vz = floor + 9.2 * rise
            b.box((vx - 1.2, vy, vz + 0.95), (2.4, 3.8, 2.2), "frame")
            b.box((vx, vy, vz + 2.15), (2.6, 4.2, 0.26), "concrete")
            for sy in (-1.95, 1.95):
                b.box((vx + 0.4, vy + sy, vz + 0.65), (2.2, 0.16, 1.05), "concrete")
                b.box((vx + 0.4, vy + sy, vz + 1.24), (2.2, 0.05, 0.05), "silver")

    # Central Glazed VIP / Press & Broadcast Box (主席台 / 播音室) crowning upper rear tier
    b.box((-59.8, 0.0, rear + 1.95), (4.4, 15.6, 3.8), "plaster")
    b.box((-57.58, 0.0, rear + 2.10), (0.14, 13.6, 2.35), "pd_clear_glass")
    b.box((-59.2, 0.0, rear + 3.98), (5.8, 16.6, 0.32), "ps_dugout_red")
    if b.lod < 2:
        for mu in (-6.6, -3.3, 0.0, 3.3, 6.6):
            b.box((-57.52, mu, rear + 2.10), (0.08, 0.08, 2.40), "frame")
        # Podium counter inside VIP glass box
        b.box((-58.2, 0.0, rear + 0.95), (0.85, 9.0, 1.05), "wood")

    # Multi-Bay Exposed Arched Tubular Steel Space-Frame Trusses & Tensioned Membrane Canopy (P15!)
    bays = 10
    span_y = 88.0
    for j in range(bays + 1):
        y = (j / bays - 0.5) * span_y
        # Rear concrete anchor buttress + vertical steel mast
        b.box((-62.6, y, rear * 0.5), (1.4, 0.75, rear + 0.6), "concrete")
        b.cylinder((-60.4, y, rear + 3.9), 0.25, 7.8, "white", n=8)
        # Inclined rear tie-back tension rod down to concrete buttress
        b.rod((-60.4, y, rear + 7.5), (-63.0, y, 0.6), 0.075, "steel", n=6)
        # Arched twin-chord cantilevered steel truss projecting out over the seating bowl
        p_r_top = (-60.4, y, rear + 7.5)
        p_m_top = (-53.5, y, rear + 9.6)
        p_f_top = (-46.2, y, rear + 9.8)
        p_r_bot = (-60.4, y, rear + 5.6)
        p_m_bot = (-53.5, y, rear + 8.3)
        p_f_bot = (-46.8, y, rear + 9.55)
        b.rod(p_r_top, p_m_top, 0.14, "white", n=6)
        b.rod(p_m_top, p_f_top, 0.13, "white", n=6)
        b.rod(p_r_bot, p_m_bot, 0.11, "white", n=6)
        b.rod(p_m_bot, p_f_bot, 0.10, "white", n=6)
        if b.lod < 2:
            # Diagonal space-frame web struts between upper & lower truss chords
            b.rod(p_r_bot, p_m_top, 0.06, "silver", n=5)
            b.rod(p_m_bot, p_f_top, 0.055, "silver", n=5)
            b.rod(p_m_bot, p_m_top, 0.06, "silver", n=5)
        if j < bays:
            y1 = ((j + 1) / bays - 0.5) * span_y
            ym = (y + y1) * 0.5
            # Longitudinal steel purlins tying bays together
            if b.lod < 2:
                b.rod((-53.5, y, rear + 9.55), (-53.5, y1, rear + 9.55), 0.075, "silver", n=5)
                b.rod((-46.2, y, rear + 9.75), (-46.2, y1, rear + 9.75), 0.085, "white", n=5)
            # Scalloped arched tensioned white membrane panel between truss ribs
            p00 = (-61.0, y, rear + 7.4)
            p10 = (-46.2, y, rear + 9.8)
            p01 = (-61.0, y1, rear + 7.4)
            p11 = (-46.2, y1, rear + 9.8)
            pm0 = (-53.5, ym, rear + 9.95)
            b.mesh([p00, p10, p11, p01, pm0], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "ps_membrane")

    # Stadium Digital LED Scoreboard (电子计分牌) at north end of athletics track (+Y)
    sb_y = 94.5
    for sx in (-4.2, 4.2):
        b.cylinder((sx, sb_y, 3.8), 0.24, 7.6, "steel", n=8)
    b.box((0.0, sb_y, 6.2), (11.4, 0.65, 4.6), "ps_scoreboard")
    b.box((0.0, sb_y - 0.35, 6.2), (10.4, 0.08, 3.6), "black")
    if b.lod < 2:
        b.box((0.0, sb_y - 0.40, 7.3), (7.6, 0.04, 0.45), "ps_led_amber")
        b.box((-2.4, sb_y - 0.40, 5.8), (2.2, 0.04, 1.05), "ps_led_amber")
        b.box((2.4, sb_y - 0.40, 5.8), (2.2, 0.04, 1.05), "ps_led_amber")


def _stadium(b):
    _track_shell(b, 48.4, GROUND - 0.01, "ps_track_edge")
    _track_shell(b, 47.8, GROUND, "ps_track")
    half = 42.195

    def edge(y):
        return min(35.8, sqrt(max(0.0, 36.3 ** 2 - max(0.0, abs(y) - half) ** 2)))

    for i in range(26):
        y0 = -54.6 + i * 109.2 / 26
        y1 = y0 + 109.2 / 26
        x0, x1 = edge(y0), edge(y1)
        b.face([(-x0, y0, INLAY), (x0, y0, INLAY), (x1, y1, INLAY), (-x1, y1, INLAY)], "ps_turf1" if i % 2 else "ps_turf2")
    _football_lines(b, 68.0, 105.0, large=True)
    for i in range(9):
        r = 36.5 + 1.22 * i
        for sign, start in ((-1, pi), (1, 0.0)):
            _arc(b, 0, sign * half, r, MARK, 0.09 if i == 0 else 0.055, start, start + pi)
            _line(b, sign * r, -half, sign * r, half, MARK, 0.09 if i == 0 else 0.055)
    _grandstand(b)
    for y in (-44.0, 44.0):
        _floodlight(b, -48.5, y, -pi * 0.5, 22.0, stadium=True)
        _floodlight(b, 48.5, y, pi * 0.5, 22.0, stadium=True)


def _swimming_pool(b):
    """50m Olympic pool + warm-up pool + lane ropes, backstroke flags, starting blocks,
    stainless ladders, lifeguard chairs & articulated Changing Pavilion (515578725)."""
    _base(b, 64.0, 86.0, "ps_pool_tile")
    # Main 50 x 25m competition pool recessed cleanly inside 4 perimeter white coping curbs (ZERO coplanar Z-fighting!)
    for sy_c in (-1, 1):
        b.box((-6.0, sy_c * 25.4, GROUND + 0.05), (26.6, 0.80, 0.10), "white")
    for sx_c in (-1, 1):
        b.box((-6.0 + sx_c * 12.9, 0.0, GROUND + 0.05), (0.80, 50.0, 0.10), "white")
    b.box((-6.0, 0.0, GROUND + 0.035), (25.0, 50.0, 0.04), "ps_pool_water")
    # 7 floating competition wave-breaker lane divider ropes (泳道线: red 5m ends + alternating blue/yellow/white floats)
    for i in range(1, 8):
        lx = -6.0 - 12.5 + i * (25.0 / 8.0)
        rope_mat = "ps_seat_yellow" if i in (3, 4, 5) else "ps_seat_blue"
        b.rod((lx, -24.8, GROUND + 0.09), (lx, -19.8, GROUND + 0.09), 0.055, "ps_seat_red", n=6)
        b.rod((lx, -19.8, GROUND + 0.09), (lx, 19.8, GROUND + 0.09), 0.055, rope_mat, n=6)
        b.rod((lx, 19.8, GROUND + 0.09), (lx, 24.8, GROUND + 0.09), 0.055, "ps_seat_red", n=6)
    if b.lod < 2:
        # 5 m backstroke turn pennant flag lines at both ends of 50 m pool
        for fy in (-20.0, 20.0):
            for sx in (-19.4, 7.4):
                b.cylinder((sx, fy, GROUND + 1.25), 0.04, 2.50, "silver", n=6)
            b.rod((-19.4, fy, GROUND + 2.38), (7.4, fy, GROUND + 2.38), 0.015, "white", n=4)
            for k in range(18):
                fx = -18.2 + k * 1.44
                b.box((fx, fy, GROUND + 2.24), (0.22, 0.02, 0.28), "ps_seat_red" if k % 2 == 0 else "ps_seat_blue")
        # Angled competition starting blocks with blue non-slip tops at all 8 lanes
        for i in range(8):
            bx = -6.0 - 12.5 + (i + 0.5) * (25.0 / 8.0)
            for sy in (-25.7, 25.7):
                b.box((bx, sy, GROUND + 0.30), (0.50, 0.56, 0.52), "white")
                b.box((bx, sy, GROUND + 0.60), (0.58, 0.66, 0.08), "ps_seat_blue")
        # Stainless steel pool entry ladders along side decks
        for lx in (-18.6, 6.6):
            for ly in (-14.0, 14.0):
                for dy_l in (-0.28, 0.28):
                    b.cylinder((lx, ly + dy_l, GROUND + 0.45), 0.025, 0.90, "silver", n=6)
        # 2 Elevated White Lifeguard Chairs + red lifebuoys flanking competition pool
        for lg_x, lg_y in ((-21.8, 0.0), (9.8, 0.0)):
            b.box((lg_x, lg_y, GROUND + 0.85), (0.95, 0.95, 1.70), "white")
            b.box((lg_x, lg_y, GROUND + 1.82), (0.72, 0.68, 0.14), "ps_seat_blue")
            b.box((lg_x + (0.32 if lg_x > 0 else -0.32), lg_y, GROUND + 2.25), (0.10, 0.68, 0.72), "ps_seat_blue")
            b.cylinder((lg_x, lg_y + 0.56, GROUND + 1.25), 0.34, 0.10, "ps_seat_red", n=10)

    # Secondary training pool on east deck (4 perimeter coping curbs + recessed water, ZERO coplanar Z-fighting!)
    for sy_c in (-1, 1):
        b.box((18.0, -10.0 + sy_c * 13.2, GROUND + 0.05), (14.8, 0.40, 0.10), "white")
    for sx_c in (-1, 1):
        b.box((18.0 + sx_c * 7.2, -10.0, GROUND + 0.05), (0.40, 26.0, 0.10), "white")
    b.box((18.0, -10.0, GROUND + 0.035), (14.0, 26.0, 0.04), "ps_pool_water")
    # Articulated Changing & Shower Pavilion (更衣淋浴房) with pitched canopy, clerestory glass & outdoor showers
    b.box((18.0, 22.0, 2.3), (16.0, 22.0, 4.6), "plaster")
    b.box((18.0, 22.0, 0.40), (16.4, 22.4, 0.80), "concrete")
    b.box((9.95, 22.0, 2.3), (0.14, 16.0, 2.8), "pd_clear_glass")
    b.box((17.0, 22.0, 4.85), (19.2, 24.4, 0.34), "ps_dome_blue")
    if b.lod < 2:
        for sy_p in (13.0, 19.0, 25.0, 31.0):
            b.cylinder((8.2, sy_p, 2.35), 0.14, 4.7, "silver", n=8)
        # Poolside stainless outdoor shower posts
        for sy_s in (14.0, 17.5, 21.0):
            b.cylinder((9.2, sy_s, GROUND + 1.15), 0.04, 2.30, "silver", n=6)
    _enclose(b, 63.2, 85.2, 3.2)


def _tennis_court(b):
    """Vibrant sky-blue inner court + navy surround + net & posts (P20)."""
    _quad(b, 0.0, 0.0, 16.0, 32.0, INLAY, "ps_court_navy")
    _quad(b, 0.0, 0.0, 10.97, 23.77, KEY, "ps_court_sky")
    hw, hd = 5.485, 11.885
    sw = 4.115  # singles sidelines
    sl = 6.40   # service line
    for s in (-1, 1):
        _line(b, s * hw, -hd, s * hw, hd)
        _line(b, s * sw, -hd, s * sw, hd)
        _line(b, -hw, s * hd, hw, s * hd)
        _line(b, -sw, s * sl, sw, s * sl)
    _line(b, 0.0, -sl, 0.0, sl)
    # Center net posts & mesh tape
    for s in (-1, 1):
        b.cylinder((s * (hw + 0.9), 0.0, 0.56), 0.045, 1.12, "frame", n=8)
    b.box((0.0, 0.0, 1.02), (hw * 2.0 + 1.8, 0.03, 0.06), "white")
    b.box((0.0, 0.0, 0.54), (hw * 2.0 + 1.6, 0.015, 0.90), "frame")


def _dugout_gazebo(b, x, y, rot=0.0):
    """Small red-roofed dugout gazebo along West Football Pitch east touchline (P20)."""
    f = _Frame(b, x, y, 0.0, rot)
    f.box((0.0, 0.0, 0.08), (2.4, 5.4, 0.16), "concrete")
    for sy in (-2.3, 2.3):
        for sx in (-0.95, 0.95):
            f.cylinder((sx, sy, 1.32), 0.055, 2.48, "frame", n=6)
    # Player bench inside dugout
    f.box((0.45, 0.0, 0.48), (0.50, 4.4, 0.07), "wood")
    f.box((0.72, 0.0, 0.85), (0.06, 4.4, 0.55), "wood")
    # Pitched brick-red gazebo roof
    hl, hw = 3.1, 1.55
    z0, z1 = 2.52, 3.25
    v = [
        (-hw, -hl, z0), (hw, -hl, z0), (hw, hl, z0), (-hw, hl, z0),
        (0.0, -hl * 0.92, z1), (0.0, hl * 0.92, z1),
    ]
    f.mesh(v, [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (0, 3, 2, 1)], "ps_dugout_red")


def _west_soccer(b):
    """West Campus Football Pitch (515578726, P20): alternating emerald stripes, red perimeter track strip,
    dark-blue lower windbreak fence & 2 red-roofed dugout gazebos along east touchline."""
    # Red perimeter track strip framing the entire football pitch (P20!)
    _base(b, 74.0, 110.0, "ps_track")
    _quad(b, 0.0, 0.0, 68.0, 102.0, INLAY - 0.0005, "ps_turf1")
    for i in range(16):
        y = (i - 7.5) * 6.35
        if i % 2 == 0:
            _quad(b, 0.0, y, 67.6, 6.35, INLAY, "ps_turf2")
    _football_lines(b, 62.0, 96.0, large=True)
    _enclose(b, 73.2, 109.2, 5.2)
    # Dark-blue lower windbreak skirt wrapped cleanly around the lower 1.8 m of the perimeter fence (P20!)
    for s in (-1, 1):
        b.box((s * 36.65, 0.0, 0.95), (0.06, 108.8, 1.80), "ps_windbreak_blue")
        b.box((0.0, s * 54.65, 0.95), (73.0, 0.06, 1.80), "ps_windbreak_blue")
    # Two small red-roofed dugout gazebos along the east touchline (-X in 147.9° local frame) (P20!)
    for dy_g in (-16.0, 16.0):
        _dugout_gazebo(b, -34.8, dy_g, rot=0.0)
    for sx in (-35.5, 35.5):
        for y in (-34.0, 0.0, 34.0):
            _floodlight(b, sx, y, -pi * 0.5 if sx < 0 else pi * 0.5, 14.5)


def _west_basketball(b):
    """West Campus Basketball Courts (515578727): 4 full courts."""
    _base(b, 51.0, 63.0, "ps_apron")
    for sx in (-12.0, 12.0):
        for sy in (-15.5, 15.5):
            _basketball(_Frame(b, sx, sy), mat="ps_court_blue")
    _enclose(b, 50.4, 62.4, 4.0)
    for sx in (-24.5, 24.5):
        for sy in (-24.0, 24.0):
            _floodlight(b, sx, sy, -pi * 0.5 if sx < 0 else pi * 0.5, 12.5)


def _south_courts(b):
    """South Campus Basketball & Volleyball Complex (515578728): 6 basketball + 2 volleyball."""
    _base(b, 62.0, 138.0, "ps_apron")
    for y in (-50.0, -18.0, 14.0):
        for x in (-15.5, 15.5):
            _basketball(_Frame(b, x, y), mat="ps_court_green")
    for x in (-14.0, 14.0):
        _volleyball(_Frame(b, x, 50.0))
    _enclose(b, 61.2, 137.2, 4.0)
    for sx in (-29.8, 29.8):
        for y in (-55.0, -18.0, 18.0, 55.0):
            _floodlight(b, sx, y, -pi * 0.5 if sx < 0 else pi * 0.5, 13.0)


def _airlock_stations(count, length):
    """Keep south jambs in both membrane grids even at the coarsest LOD."""
    stations = {i / count for i in range(count + 1)}
    for x in (-3.10, -2.82, 2.82, 3.10):
        stations.add(.5 + x / length)
    return sorted(stations)


def _air_dome(b):
    """Broadwell Gen-5 White Air-Dome Badminton Hall (1304965480, P16/P20, 2023):
    3,200 m² inflated pillow-arched tunnel dome (~74x38 m, apex 11.6 m) with diagonal orthogonal
    diamond steel-cable lattice, ClearStrong® translucent daylight ridge strip, royal-blue CDTU emblem
    + lettering on lower south slope, 2 adjoining sky-blue/navy fenced outdoor tennis courts at NW end,
    and grey corrugated blower/HVAC house + dual blue tanks at SE corner.
    """
    # Place dome center at local (-14.0, 0.0) so +X stays clear of 西区实训楼 A (+34 m)
    # and NW tennis courts sit cleanly at u = -71..-53 inside open campus lawn!
    cx_d = -14.0
    L, W, H = 72.0, 38.0, 11.6
    df = _Frame(b, cx_d, 0.0, 0.0, 0.0)

    # Cast the low slab separately from the four anchoring walls. The south
    # wall stops at the jambs of the airlock, clear of the sports floor.
    df.box((0.0, 0.0, GROUND - 0.14), (L + 3.0, W + 3.0, 0.28), "concrete")
    df.box((0, W / 2, .52), (L + .70, .70, 1.04), "concrete")
    wing = (L + .70 - 6.20) / 2
    for sign in (-1, 1):
        df.box((sign * L / 2, 0, .52), (.70, W - .70, 1.04), "concrete")
        df.box((sign * (3.1 + wing / 2), -W / 2, .52), (wing, .70, 1.04), "concrete")

    # Pressurized Broadwell Gen-5 barrel/pillow-arched tunnel dome shell with rounded end domes
    nx = (24, 16, 10)[min(2, b.lod)]
    ny = (16, 12, 8)[min(2, b.lod)]

    def dome_pt(u, v):
        # u in [0, 1] along length L (X); v in [0, 1] across width W (Y)
        px = (u - 0.5) * L
        py = (v - 0.5) * W
        # Cross-section arch across Y (pillow barrel profile), tapering smoothly near X ends
        ang_y = (v - 0.5) * pi
        cy = max(0.0, cos(ang_y))
        # Flat-topped longitudinal barrel profile with rounded pillow ends over outer 18% of length
        ex = abs(u - 0.5) * 2.0
        if ex > 0.68:
            t_end = (ex - 0.68) / 0.32
            cx = max(0.0, cos(t_end * pi * 0.5))
        else:
            cx = 1.0
        # Subtle inflated diamond pillow puff between diagonal cable crossings
        puff = 0.14 * abs(sin((u * 10.0 + v * 6.0) * pi) * sin((u * 10.0 - v * 6.0) * pi))
        arch = (cy ** 0.58) * (cx ** 0.52)
        pz = 1.0 + (H - 1.0) * arch + puff * arch
        if v == 0 and abs(px) <= 2.83:
            pz = 3.70  # fix the membrane and the diagonal cables to the airlock roof
        return (px, py, pz)

    us = _airlock_stations(nx, L)
    verts = [dome_pt(u, j / ny) for j in range(ny + 1) for u in us]
    stride = len(us)
    body_faces = []
    sky_faces = []
    for j in range(ny):
        v_mid = (j + 0.5) / ny
        is_ridge = abs(v_mid - 0.5) < 0.13
        for i in range(stride - 1):
            u_mid = (us[i] + us[i + 1]) / 2
            k = j * stride + i
            q = (k, k + 1, k + 1 + stride, k + stride)
            # ClearStrong® translucent daylight ridge strip along central crown (P20!)
            if is_ridge and 0.16 < u_mid < 0.84:
                sky_faces.append(q)
            else:
                body_faces.append(q)
    df.mesh(verts, body_faces, "ps_dome")
    if sky_faces:
        df.mesh(verts, sky_faces, "ps_dome_skylight")

    # Crisp Diagonal Orthogonal Diamond Steel-Cable Lattice (斜向正交菱形钢缆格网, P16/P20 signature!)
    if b.lod < 2:
        step = 1 if b.lod == 0 else 2
        # Family A: u + v = const; Family B: u - v = const (45° diagonal diamond lattice across dome!)
        for k_sum in range(2, nx + ny - 1, 2 * step):
            pts_a = []
            for i in range(nx + 1):
                j = k_sum - i
                if 0 <= j <= ny:
                    p = dome_pt(i / nx, j / ny)
                    pts_a.append((p[0], p[1], p[2] + 0.055))
            for p0, p1 in zip(pts_a, pts_a[1:]):
                df.rod(p0, p1, 0.036, "steel", n=4)
        for k_diff in range(-(ny - 2), nx - 1, 2 * step):
            pts_b = []
            for i in range(nx + 1):
                j = i - k_diff
                if 0 <= j <= ny:
                    p = dome_pt(i / nx, j / ny)
                    pts_b.append((p[0], p[1], p[2] + 0.055))
            for p0, p1 in zip(pts_b, pts_b[1:]):
                df.rod(p0, p1, 0.036, "steel", n=4)

        # Royal-blue CDTU circular emblem + bold royal-blue 「成都工業學院」 branding on lower south (-Y) slope (P20!)
        # Align cleanly along exact outward surface normal so circular badge never clips convex membrane
        em_p = dome_pt(0.42, 0.14)
        em_up = dome_pt(0.42, 0.17)
        em_dn = dome_pt(0.42, 0.11)
        ty_e, tz_e = em_up[1] - em_dn[1], em_up[2] - em_dn[2]
        tl_e = hypot(ty_e, tz_e) or 1.0
        ny_e, nz_e = -tz_e / tl_e, ty_e / tl_e  # outward (-Y, +Z) unit normal

        def _em_pt(off):
            return (em_p[0], em_p[1] + ny_e * off, em_p[2] + nz_e * off)

        df.rod(_em_pt(0.10), _em_pt(0.24), 1.45, "ps_dome_blue", n=24)
        df.rod(_em_pt(0.16), _em_pt(0.28), 1.02, "ps_dome", n=22)
        df.rod(_em_pt(0.20), _em_pt(0.32), 0.58, "ps_dome_blue", n=20)
        # Curvature-hugging royal-blue architectural text ribbons beside emblem on south slope
        for v0, v1, lift in ((0.115, 0.165, 0.15), (0.072, 0.095, 0.15)):
            p00 = dome_pt(0.48, v0)
            p10 = dome_pt(0.66, v0)
            p11 = dome_pt(0.66, v1)
            p01 = dome_pt(0.48, v1)
            q_pts = [
                (p[0], p[1] + ny_e * lift, p[2] + nz_e * lift)
                for p in (p00, p10, p11, p01)
            ]
            # Outward (-Y/+Z) normal via (+X) x (+Y, +Z) = (0, -dz, +dy)
            df.face([q_pts[0], q_pts[1], q_pts[2], q_pts[3]], "ps_dome_blue")

    # Two sets of doors shown open for the static walkthrough. Both leaves
    # retract beside the fixed sidelights, with no panel across the route.
    from pidu_facades import _Wall, _open_glazed_entry
    from pidu_interiors import build_airdome_interior
    build_airdome_interior(df, w=L, d=W, apex=H)
    south = -W / 2
    # The site mesh here is bare lawn. A short approach pad bridges the
    # last 84 mm from the turf to the sports finish (root height .012 m).
    df.box((0, south - 4.80, 0.), (4.60, 1.60, .084), "concrete")
    df.box((0, south - 2.75, GROUND - .14), (6.4, 2.50, .28), "concrete")
    _quad(df, 0, south - 1.45, 6.2, 5.10, .072, "pdi_pvc_surround")
    for sign in (-1, 1):
        df.box((sign * 2.95, south - 1.675, 1.725), (.30, 4.25, 3.45), "stone")
        df.box((sign * 3.00, south + .885, 1.062), (.40, .87, 2.02), "pdi_dome_concrete")
        df.box((sign * 3.20, south + 1.40, 1.062), (.80, .16, 2.02), "pdi_dome_concrete")
    df.box((0, south - 1.675, 3.575), (6.20, 4.25, .25), "stone")
    f = _Wall(df, 6.2, -south)
    for out in (3.64, .05):
        _open_glazed_entry(f, 0, out, 5.60, .072, 2.82, 3.45)

    # Grey corrugated blower/HVAC mechanical house + dual bright-blue air/water tanks at SE corner (P20!)
    bx_m, by_m = L * 0.5 + 3.4, -W * 0.5 + 6.5
    df.box((bx_m, by_m, 1.65), (4.8, 7.6, 3.30), "silver")
    df.box((bx_m, by_m, 3.36), (5.1, 7.9, 0.16), "steel")
    df.box((bx_m - 2.45, by_m, 1.60), (0.85, 2.2, 1.80), "steel")  # inflation duct collar into dome
    for ty_off in (-5.6, -8.2):
        df.cylinder((bx_m + 0.3, by_m + ty_off, 1.45), 1.05, 2.90, "ps_tank_blue", n=14)
        df.cylinder((bx_m + 0.3, by_m + ty_off, 2.96), 1.12, 0.12, "silver", n=14)

    # Two Vibrant Sky-Blue / Navy Fenced Outdoor Tennis Courts directly adjoining NW (-X) end of Air-Dome (P20!)
    tf = _Frame(b, cx_d - L * 0.5 - 20.5, 0.0, 0.0, 0.0)
    tf.box((0.0, 0.0, GROUND - 0.14), (35.5, 36.0, 0.28), "ps_court_navy")
    for sx in (-8.4, 8.4):
        _tennis_court(_Frame(tf, sx, 0.0))
    _enclose(tf, 34.8, 35.2, 4.0)
    for sx in (-16.8, 16.8):
        for sy in (-12.0, 12.0):
            _floodlight(tf, sx, sy, -pi * 0.5 if sx < 0 else pi * 0.5, 11.5)


def build(b, osm_id):
    """Build one Pidu sports facility centred at origin and rotated to its OSM heading."""
    _paint(b)
    key = int(osm_id) if str(osm_id).isdigit() else osm_id
    frame = _Frame(b, angle=radians(ANGLES[key]))
    if key == 515578723:
        _stadium(frame)
    elif key == 515578725:
        _swimming_pool(frame)
    elif key == 515578726:
        _west_soccer(frame)
    elif key == 515578727:
        _west_basketball(frame)
    elif key == 515578728:
        _south_courts(frame)
    elif key == 1304965480:
        _air_dome(frame)
    else:
        raise KeyError(f"Unknown Pidu sports facility: {osm_id}")
