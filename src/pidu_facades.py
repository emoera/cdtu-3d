"""Procedural architecture wings for CDTU Pidu Campus (中信大道二段1号).

Metric local coordinates: origin at footprint centre, +Z up, -Y primary front.
build(b, kind, w, d, h, floors, seed=0, entrance=True, courtyard=None)
matches the shared tools/build.py contract across all three LOD levels (0, 1, 2).
"""

from math import atan2, cos, pi, sin, sqrt, tau
from random import Random

KINDS = (
    "teaching", "curved_teaching", "lab", "office", "activity", "canteen",
    "dorm", "apartment", "bridge", "service", "training", "rotunda", "gym",
    "library_wing", "dewu", "admin", "jiagong", "jiagong_tower",
)

_PALETTE = {
    "pd_cream": ("#e2dcd0", 0.72, 0.0),
    "pd_ivory": ("#ece8de", 0.62, 0.0),
    "pd_granite_beige": ("#cbc7bc", 0.64, 0.0),
    "pd_plaster": ("#dad6cc", 0.74, 0.0),
    "pd_stone": ("#c5beb2", 0.68, 0.0),
    "pd_plinth": ("#8f8b84", 0.76, 0.0),
    "pd_redbrick": ("#a64638", 0.78, 0.0),
    "pd_dewu_red": ("#9a3830", 0.72, 0.0),
    "pd_honglou_red": ("#c8563e", 0.68, 0.0),
    "pd_yunming_red": ("#a85848", 0.70, 0.0),
    "pd_ac_cage": ("#4b372b", 0.62, 0.24),
    "pd_led_red": ("#e81c18", 0.22, 0.0),
    "pd_led_frame": ("#282424", 0.42, 0.35),
    "pd_changhong_orange": ("#c85538", 0.60, 0.04),
    "pd_taupe_stone": ("#c5b8b4", 0.64, 0.0),
    "pd_champagne_stone": ("#dfd3be", 0.58, 0.0),
    "pd_teal_glass": ("#1f5c6e", 0.10, 0.42),
    "pd_changhong_glass": ("#2c6a7a", 0.11, 0.38),
    "pd_changhong_roof": ("#b5bfc7", 0.32, 0.62),
    "pd_changhong_gold": ("#f6ce73", 0.28, 0.54),
    "pd_silver_glass": ("#7197ac", 0.10, 0.48),
    "pd_mansard_blue": ("#3c6094", 0.42, 0.30),
    "pd_gate_blue": ("#455f82", 0.46, 0.26),
    "pd_dorm_blue": ("#46689c", 0.44, 0.24),
    "pd_dorm_accent": ("#d9633b", 0.68, 0.0),
    "pd_crimson": ("#7c2924", 0.62, 0.06),
    "pd_greybrick": ("#6d6c6a", 0.80, 0.0),
    "pd_terracotta": ("#b16448", 0.72, 0.0),
    "pd_roof": ("#8e8e8a", 0.82, 0.0),
    "pd_steel_roof": ("#3a5a7c", 0.36, 0.52),
    "pd_roof_tile": ("#4a4e52", 0.74, 0.0),
    "pd_louver": ("#8a6149", 0.48, 0.35),
    "pd_metal": ("#5c656b", 0.38, 0.58),
    "pd_bronze": ("#6b4c39", 0.36, 0.56),
    "pd_soffit": ("#c7baa6", 0.64, 0.04),
    "pd_curtain": ("#859290", 0.84, 0.0),
    "pd_window_aluminium": ("#b5bbb8", 0.36, 0.34),
    "pd_window_graphite": ("#59646b", 0.36, 0.28),
    "pd_window_sky": ("#8196a4", 0.24, 0.20),
    "pd_window_slate": ("#657c8b", 0.25, 0.18),
    "pd_window_shade": ("#516774", 0.27, 0.20),
    "pd_window_teal": ("#457582", 0.24, 0.18),
    "pd_window_blind": ("#c5c1af", 0.83, 0.0),
    "pd_glass": ("#416270", 0.13, 0.36),
    "pd_glass_dark": ("#243844", 0.12, 0.42),
    "pd_clear_glass": ("#6b8f9c", 0.08, 0.26),
    "pd_solar": ("#1f3045", 0.18, 0.44),
}


def _palette(b):
    for name, (hexcol, rough, metal) in _PALETTE.items():
        b.define(name, hexcol, rough, metal)


def _centers(length, n):
    for i in range(n):
        yield length * ((i + 0.5) / n - 0.5)


class _Wall:
    """Local elevation frame on one side of a box: u right, out outward, z up."""

    def __init__(self, b, length, half_depth, angle=0.0):
        self.b, self.length, self.r, self.a = b, length, half_depth, angle
        self.lod = b.lod
        self.c, self.s = cos(angle), sin(angle)

    def pt(self, u, out, z):
        return (
            self.c * u + self.s * (out + self.r),
            self.s * u - self.c * (out + self.r),
            z,
        )

    def box(self, u, out, z, w, d, h, m):
        if min(w, d, h) > 0.002:
            self.b.box(self.pt(u, out, z), (w, d, h), m, self.a)

    def sheet(self, u, out, z, w, h, m):
        a0, a1, z0, z1 = u - w * 0.5, u + w * 0.5, z - h * 0.5, z + h * 0.5
        self.b.face(
            [self.pt(a0, out, z0), self.pt(a1, out, z0), self.pt(a1, out, z1), self.pt(a0, out, z1)],
            m,
        )

    def line(self, p0, p1, r=0.025, m="steel", n=6):
        self.b.rod(self.pt(*p0), self.pt(*p1), r, m, n=n)

    def grid(self, u, out, z, w, h, cols, rows, m="frame", rim=0.065):
        for i in range(cols + 1):
            self.box(u + w * (i / cols - 0.5), out, z, rim, 0.08, h + rim, m)
        for j in range(rows + 1):
            self.box(u, out + 0.01, z + h * (j / rows - 0.5), w, 0.07, rim, m)


def _sides(b, w, d):
    return [
        _Wall(b, length, depth * 0.5, k * pi * 0.5)
        for k, (length, depth) in enumerate(((w, d), (d, w), (w, d), (d, w)))
    ]


def _ring(b, w, d, hole, z0, z1, mat):
    if not hole:
        b.box((0, 0, (z0 + z1) * 0.5), (w, d, z1 - z0), mat)
        return
    ix, iy = hole
    ix = min(ix, w - 5.0)
    iy = min(iy, d - 5.0)
    if ix <= 2.0 or iy <= 2.0:
        b.box((0, 0, (z0 + z1) * 0.5), (w, d, z1 - z0), mat)
        return
    z, h = (z0 + z1) * 0.5, z1 - z0
    for s in (-1, 1):
        b.box((s * (ix + w) * 0.25, 0, z), ((w - ix) * 0.5, d, h), mat)
        b.box((0, s * (iy + d) * 0.25, z), (ix, (d - iy) * 0.5, h), mat)


def _hollow_shell(b, w, d, z0, z1, mat, thick=0.38, front_gap=0.0):
    """4-sided hollow perimeter wall shell so interior geometry built inside (w-2*thick, d-2*thick) is never buried."""
    h = z1 - z0
    zc = (z0 + z1) * 0.5
    y = (d - thick) * .5
    b.box((0, y, zc), (w, thick, h), mat)
    if front_gap:
        for sx in (-1, 1):
            b.box((sx * (w + front_gap) / 4, -y, zc), ((w - front_gap) / 2, thick, h), mat)
    else:
        b.box((0, -y, zc), (w, thick, h), mat)
    for sx in (-1, 1):
        b.box((sx * (w * 0.5 - thick * 0.5), 0.0, zc), (thick, max(0.2, d - 2.0 * thick), h), mat)


def _downspouts(b, w, d, h):
    """Exterior vertical rainwater downspouts with mounting collars & splash elbows at building corners (lod==0)."""
    if b.lod > 0 or h < 4.0:
        return
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx * (w * 0.5 + 0.06)
            py = sy * (d * 0.5 - 0.55)
            b.cylinder((px, py, h * 0.5), 0.048, h - 0.35, "frame", n=6)
            b.box((px + sx * 0.06, py, 0.22), (0.16, 0.10, 0.10), "frame")


def _plaque_title(kit_name):
    """Extract authentic verified Pidu building name for exterior entrance fascia plaques (ZERO Yibin names!)."""
    if not kit_name:
        return ""
    for title in ("德五楼", "允明楼", "甲工楼", "文澄楼", "天工楼", "行政楼", "实训中心", "致远居"):
        if title in kit_name:
            return " ".join(title)
    return ""


def _backed_pane(glass, tone):
    """The unlit backs of solid wings need a daylight tint in the web model."""
    if glass == "pd_teal_glass":
        return "pd_window_teal"
    if tone < .18:
        return "pd_window_sky"
    if tone < (.55 if glass == "pd_glass_dark" else .32):
        return "pd_window_shade"
    return "pd_window_slate"


def _ribbon_grid(f, u, depth, z, w, h, cols, pier_interval=0):
    """Mullions and transom for an uninterrupted strip of glazing."""
    frame = "pd_window_graphite"
    if f.lod == 2:
        for k in range(1, cols):
            if pier_interval and k % pier_interval == 0:
                continue
            f.sheet(u + w * (k / cols - .5), depth + .032, z, .061, h, frame)
        f.sheet(u, depth + .044, z + h * .23, w, .066, frame)
    else:
        f.grid(u, depth + .034, z, w, h, cols, 1, frame, .058)
        f.box(u, depth + .047, z + h * .23, w, .08, .06, frame)


def _window(f, u, z, w, h, depth, glass, rng, dark=False, clear_back=False):
    """Separate continuous glazing, opening lights and the upper transom."""
    web = f.lod == 2
    tone = rng.random()
    pane = "pd_clear_glass" if clear_back else glass
    if web and not clear_back:
        pane = _backed_pane(glass, tone)
    frame = "pd_window_graphite" if dark else "pd_window_aluminium"
    n = max(2, round(w / 1.04))
    upper, lower, transom = z + h / 2, z - h / 2, z + .215 * h
    if web and not clear_back:
        # A recessed opaque surround trims all four edges in a single quad.
        # It must never sit behind a classroom or dining-room window.
        f.sheet(u, depth - .012, z, w + .10, h + .12, "pd_window_graphite")
    f.sheet(u, depth, z, w, h, pane)
    if z > 4.6 and tone < .21:
        # Partially lowered blinds on a single light. Keep genuine interiors
        # behind the glass. On solid wall cores only the outer tint is visible.
        pitch = w / n
        x = u + pitch * (rng.randrange(n) + .5 - n / 2)
        drop = h * rng.uniform(.38, .84)
        blind = "pd_window_blind" if tone < .105 else "pd_curtain"
        f.sheet(x, depth + (-.085 if clear_back else .009), upper - drop / 2,
                pitch - .04, drop, blind)
    if web:
        # Three-dimensional sashes for every web opening would cost dozens
        # of vertices per bar. Use raised strips and a sloping sill instead.
        for k in range(1, n):
            f.sheet(u + w * (k / n - .5), depth + .026, z, .061, h, frame)
        f.sheet(u, depth + .034, transom, w, .068, frame)
        if clear_back:
            f.b.face([f.pt(u + side * (w / 2 + .035), depth + out, lower + dz)
                      for side, out, dz in ((-1, .21, -.035), (1, .21, -.035),
                                             (1, -.02, .035), (-1, -.02, .035))], "pd_stone")
        return

    for k in range(n + 1):
        x = u + w * (k / n - .5)
        rim = .084 if k in (0, n) else .052
        f.box(x, depth + .033, z, rim, .102, h + .04, frame)
    for zz in (upper, transom, lower):
        f.box(u, depth + .044, zz, w + .08, .094, .064, frame)
    f.box(u, depth + .11, lower - .049, w + .14, .32, .075, "stone")
    f.box(u, depth + .089, upper + .057, w + .12, .25, .076, "pd_stone")
    if not f.lod:
        f.box(u, depth + .197, upper + .014, w + .08, .03, .024, "pd_window_graphite")
        f.box(u, depth + .229, lower - .094, w + .10, .037, .021, "pd_window_aluminium")


def _ac_unit(f, u, z, depth):
    f.box(u, depth, z, 0.80, 0.30, 0.54, "pd_cream")
    f.box(u, depth - 0.02, z - 0.33, 0.96, 0.40, 0.07, "concrete")
    if f.lod < 2:
        f.sheet(u - 0.10, depth + 0.155, z, 0.42, 0.42, "frame")


def _open_glazed_entry(f, u, out, span, sill, head, top, glass="pd_clear_glass"):
    """Fixed sidelights and two sliding leaves parked on their own track."""
    half = min(1.12, span * .24)
    h = head - sill
    for sign in (-1, 1):
        width = span / 2 - half
        center = u + sign * (half + width / 2)
        f.sheet(center, out, sill + h / 2, width, h, glass)
        f.grid(center, out + .035, sill + h / 2, width, h, max(1, round(width / 1.2)), 1, "frame", .05)
        leaf = u + sign * 1.5 * half
        f.sheet(leaf, out + .107, sill + h / 2, half, h - .06, glass)
        f.grid(leaf, out + .125, sill + h / 2, half, h - .08, 1, 1, "frame", .048)
        if f.lod < 2:
            x = u + sign * (half + .13)
            f.line((x, out + .215, sill + .79), (x, out + .215, sill + 1.53), .018, "silver", n=6)
            for z in (sill + .83, sill + 1.49):
                f.line((x, out + .105, z), (x, out + .215, z), .013, "silver", n=5)
    f.box(u, out + .08, head, span, .22, .12, "frame")
    if top > head + .12:
        f.sheet(u, out, (head + top) / 2, span, top - head, glass)
        f.grid(u, out + .035, (head + top) / 2, span, top - head, max(2, round(span / 1.25)), 1, "frame", .05)


def _entrance_portico(f, u, span, fl_h, accent="pd_crimson", plaque="", *, walk_span=0.):
    canopy = min(3.55, fl_h * 0.92)
    width = min(span + 1.4, f.length - 0.8)
    f.box(u, 0.95, canopy + 0.16, width + 0.20, 2.25, 0.34, accent)
    f.box(u, 0.95, canopy - 0.04, width, 2.10, 0.10, "pd_soffit")
    if walk_span:
        # A single level landing runs from the last tread to the terrazzo.
        f.box(u, .41, .06, width + .4, 2.82, .12, "stone")
        f.box(u, 2.02, .03, width + .4, .40, .06, "concrete")
        _open_glazed_entry(f, u, -.05, walk_span, .12, 2.91, canopy - .09)
        f.box(u, -.05, (canopy + .33 + fl_h) / 2, walk_span, .18, fl_h - canopy - .33, "pd_cream")
    else:
        f.box(u, 0.80, 0.11, width + 0.4, 2.10, 0.22, "stone")
        f.box(u, 2.02, 0.055, width + 0.4, 0.40, 0.11, "concrete")
        # The solid ground-floor plinth of a residential wing projects
        # 6 cm past the footprint. Keep the closed lobby glazing outside it.
        f.sheet(u, .095, 0.22 + (canopy - 0.35) * 0.5, span, canopy - 0.35, "pd_clear_glass")
        n = max(2, round(span / 1.8) * 2)
        f.grid(u, .142, 0.22 + (canopy - 0.35) * 0.5, span, canopy - 0.35, n, 1, "frame", 0.06)
    if f.lod < 2:
        for s in (-1, 1):
            f.box(u + s * (width * 0.5 - 0.28), 1.65, canopy * 0.5, 0.22, 0.22, canopy, "pd_stone")
            f.box(u + s * 0.25 * span, 0.85, canopy - 0.10, 0.55, 0.14, 0.04, "light")
            # Stainless steel vertical double-door push/pull handles
            if not walk_span:
                f.line((u + s * 0.16, .224, 0.95), (u + s * 0.16, .224, 1.78), 0.018, "silver", n=5)
                for z in (.99, 1.74):
                    f.line((u + s * .16, .095, z), (u + s * .16, .224, z), .012, "silver", n=5)
        if plaque and abs(f.a) < 1e-4:
            f.b.text(plaque, (u, -f.r - 2.16, canopy + 0.20), 0.48, "gold", rot=0.0, depth=0.04)


def _yunming_portico(f, fl_h):
    """Yunming Building monumental portico (允明楼, P03-18): wide granite stairway w/ sloped white cheek walls,
    4 tall brick-red square columns (#A85848), thick off-white entablature w/ gold 3D 「允 明 楼」,
    dark-charcoal horizontal LED ticker (#282424), sloped glass clerestory skylight ribbon & 3 brick-brown portals."""
    span = min(17.5, f.length * 0.34)
    col_h = fl_h * 1.92
    # Wide light-grey granite entrance stairway rising to terrace + sloped white cheek walls
    n_steps = 8 if f.lod < 2 else 4
    for sk in range(n_steps):
        sy = 2.0 + sk * 0.42
        sh = max(0.12, 1.35 * (1.0 - sk / n_steps))
        f.box(0.0, sy, sh * 0.5, span + 1.2, 0.44, sh, "stone")
    for sgn in (-1, 1):
        f.box(sgn * (span * 0.5 + 0.85), 3.3, 0.68, 0.46, 3.6, 1.36, "pd_ivory")
    # 4 tall brick-red square monumental columns (#A85848) supporting thick off-white entablature
    for cu in (-span * 0.46, -span * 0.16, span * 0.16, span * 0.46):
        f.box(cu, 1.75, 1.35 + (col_h - 1.35) * 0.5, 0.86, 0.86, col_h - 1.35, "pd_yunming_red")
        f.box(cu, 1.75, 1.55, 1.02, 1.02, 0.40, "pd_stone")
    # Thick off-white entablature (#DCD8CE) + full-width dark-charcoal LED ticker (#282424)
    f.box(0.0, 1.25, col_h + 0.72, span + 1.6, 2.75, 1.44, "pd_ivory")
    f.box(0.0, 2.66, col_h + 0.16, span + 0.8, 0.14, 0.48, "pd_led_frame")
    # Sloped glass clerestory skylight ribbon crowning the portico frieze
    f.box(0.0, 1.05, col_h + 1.72, span + 0.6, 2.10, 0.58, "pd_clear_glass")
    f.grid(0.0, 2.12, col_h + 1.72, span + 0.6, 0.58, 6, 1, "frame", 0.055)
    # Teal-tinted glazed lobby with 3 brick-brown entrance door portals
    f.sheet(0.0, -0.02, 1.35 + (col_h - 1.55) * 0.5, span - 1.2, col_h - 1.55, "pd_changhong_glass")
    for du in (-span * 0.30, 0.0, span * 0.30):
        f.box(du, 0.04, 1.35 + 1.25, 2.35, 0.18, 2.50, "pd_yunming_red")
        f.sheet(du, 0.14, 1.35 + 1.18, 1.85, 2.20, "pd_clear_glass")
        if f.lod < 2:
            for shx in (-0.16, 0.16):
                f.line((du + shx, 0.18, 2.15), (du + shx, 0.18, 2.95), 0.018, "silver", n=5)
    if f.lod < 2 and abs(f.a) < 1e-4:
        f.b.text("允  明  楼", (0.0, -f.r - 2.72, col_h + 0.88), 0.78, "gold", rot=0.0, depth=0.06)


def _hvac_chiller_bank(b, cx, cy, z0, units, rot=0.0, duct_dx=0.0):
    """Multi-unit rooftop HVAC chiller array on steel dunnage with top exhaust fans & insulated ductwork."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, dz):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + dz)

    span = units * 2.35
    # Raised steel dunnage rails
    for sv in (-0.82, 0.82):
        b.box(pt(0.0, sv, 0.14), (span + 0.5, 0.14, 0.28), "frame", rot=rot)
    for i in range(units):
        u = (i - (units - 1) * 0.5) * 2.35
        b.box(pt(u, 0.0, 0.98), (1.95, 1.75, 1.42), "silver", rot=rot)
        b.box(pt(u, 0.0, 1.74), (2.02, 1.82, 0.10), "frame", rot=rot)
        if b.lod < 2:
            # Side intake louvers & twin circular top exhaust fan shrouds
            for sv in (-0.88, 0.88):
                b.box(pt(u, sv, 0.95), (1.55, 0.06, 0.92), "pd_metal", rot=rot)
            for fu in (-0.46, 0.46):
                b.cylinder(pt(u + fu, 0.0, 1.86), 0.34, 0.20, "frame", n=10)
                b.cylinder(pt(u + fu, 0.0, 1.92), 0.26, 0.08, "black", n=10)
    # Insulated galvanized supply/return ductwork manifold running toward penthouse
    if b.lod < 2 and abs(duct_dx) > 2.5:
        d_mid = duct_dx * 0.5
        d_len = abs(duct_dx)
        b.box(pt(d_mid, -1.25, 0.58), (d_len, 0.55, 0.48), "silver", rot=rot)
        b.box(pt(d_mid, -1.25, 0.20), (d_len * 0.92, 0.10, 0.36), "frame", rot=rot)
        # Parallel chilled-water pipe run
        p0 = pt(0.0, -1.70, 0.44)
        p1 = pt(duct_dx, -1.70, 0.44)
        b.rod(p0, p1, 0.09, "steel", n=6)


def _rooftop_skylight(b, cx, cy, z0, sw, sd, rot=0.0):
    """Raised glazed atrium skylight with dark aluminum curb & mullion ribs."""
    b.box((cx, cy, z0 + 0.30), (sw + 0.35, sd + 0.35, 0.60), "pd_plinth", rot=rot)
    b.box((cx, cy, z0 + 0.68), (sw, sd, 0.22), "pd_glass_dark", rot=rot)
    if b.lod < 2:
        c, s = cos(rot), sin(rot)
        ribs = max(3, int(round(sw / 2.2)))
        for k in range(ribs + 1):
            u = (k / ribs - 0.5) * sw
            b.box((cx + u * c, cy + u * s, z0 + 0.80), (0.09, sd + 0.12, 0.12), "frame", rot=rot)
        b.box((cx, cy, z0 + 0.82), (sw + 0.12, 0.14, 0.14), "frame", rot=rot)


def _roof(b, w, d, h, hole, seed, kind):
    rng = Random(seed + 71)
    parapet = 1.15 if kind in ("dorm", "apartment") else 0.92
    _ring(b, w, d, hole, h - 0.06, h + 0.04, "pd_roof")
    for i, f in enumerate(_sides(b, w, d)):
        span = f.length - (0.36 if i % 2 else 0.0)
        f.box(0, -0.11, h + parapet * 0.5, span, 0.22, parapet, "pd_cream")
        f.box(0, -0.11, h + parapet + 0.04, span + 0.10, 0.32, 0.085, "pd_crimson" if kind in ("teaching", "lab", "office") else "frame")
        if b.lod < 2:
            # Inner stepped parapet coping lip
            f.box(0, -0.24, h + 0.18, max(1.0, span - 0.4), 0.14, 0.28, "pd_plinth")
    # Rooftop stair/elevator penthouses & mechanical plant
    if not hole and min(w, d) > 10.0 and kind not in ("bridge", "service"):
        pw, pd_ = min(7.6, w * 0.22), min(5.4, d * 0.28)
        px = (w * 0.26) if w > 28 else 0.0
        b.box((px, 0, h + 1.50), (pw, pd_, 3.0), "pd_plaster")
        b.box((px, 0, h + 3.06), (pw + 0.32, pd_ + 0.32, 0.16), "frame")
        b.box((px, 0, h + 3.16), (pw + 0.10, pd_ + 0.10, 0.08), "pd_roof")
        if b.lod < 2:
            b.box((px, -pd_ * 0.5 - 0.02, h + 1.15), (1.10, 0.08, 2.20), "frame")
            b.box((px, pd_ * 0.5 + 0.02, h + 1.85), (pw * 0.62, 0.08, 0.72), "pd_metal")
        # Solar water heaters on dorms & apartments (Chengdu campus signature)
        if kind in ("dorm", "apartment") and b.lod < 2:
            cols = max(2, int((w - 6.0) / 5.5))
            for u in _centers(w - 6.0, cols):
                if abs(u - px) < pw * 0.65:
                    continue
                b.box((u, -d * 0.16, h + 0.95), (2.4, 1.35, 0.08), "pd_solar")
                b.cylinder((u, -d * 0.16 + 0.52, h + 1.32), 0.22, 2.35, "silver", n=8)
                for s in (-1, 1):
                    b.rod((u + s * 0.9, -d * 0.16 - 0.55, h + 0.05), (u + s * 0.9, -d * 0.16 + 0.52, h + 1.12), 0.03, "steel", n=5)
        elif kind == "canteen":
            # Canteen (东肆餐厅) rich roofscape: dual penthouses, central glazed skylights, kitchen exhausts & HVAC chiller arrays
            if w > 40.0:
                b.box((-px, d * 0.12, h + 1.35), (pw * 0.85, pd_ * 0.85, 2.7), "pd_plaster")
                b.box((-px, d * 0.12, h + 2.76), (pw * 0.90, pd_ * 0.90, 0.14), "frame")
            # Twin glazed atrium skylights along central roof spine
            for su in (-w * 0.14, w * 0.08):
                _rooftop_skylight(b, su, -d * 0.14, h, min(11.5, w * 0.16), min(5.4, d * 0.16))
            # HVAC chiller banks & ductwork manifolds
            units = max(3, min(6, int(w / 14.0)))
            _hvac_chiller_bank(b, -w * 0.24, -d * 0.22, h, units, duct_dx=w * 0.18)
            if b.lod < 2:
                _hvac_chiller_bank(b, w * 0.02, d * 0.24, h, max(2, units - 1), duct_dx=px - w * 0.02)
                # Kitchen stainless exhaust hoods, cyclone ducts & vent stacks
                for vi in range(4):
                    vx = -w * 0.34 + vi * 5.2
                    vy = d * 0.26
                    b.cylinder((vx, vy, h + 0.95), 0.52, 1.85, "silver", n=10)
                    b.cylinder((vx, vy, h + 2.02), 0.72, 0.32, "steel", n=10, r2=0.18)
                    b.box((vx, vy - 1.3, h + 0.55), (1.1, 1.8, 0.65), "silver")
                # Maintenance walkway pads across flat roof membrane
                b.box((0.0, 0.0, h + 0.06), (w - 5.0, 1.4, 0.05), "pd_plinth")
                b.box((0.0, 0.0, h + 0.06), (1.4, d - 5.0, 0.05), "pd_plinth")
        elif kind in ("lab", "teaching", "office"):
            # Multi-unit HVAC chillers, skylights, fume vents & walkways
            units = max(2, min(5, int(w / 18.0)))
            _hvac_chiller_bank(b, -w * 0.22, d * 0.12, h, units, duct_dx=(px + w * 0.22) * 0.65 if w > 30 else 0.0)
            if b.lod < 2:
                if min(w, d) >= 18.0:
                    _rooftop_skylight(b, 0.0, -d * 0.18, h, min(9.5, w * 0.22), min(4.2, d * 0.18))
                if kind == "lab":
                    # Laboratory fume-hood rooftop exhaust stacks & ventilator units
                    n_stacks = max(3, min(8, int(w / 11.0)))
                    for su in _centers(w - 10.0, n_stacks):
                        if abs(su - px) < pw * 0.7:
                            continue
                        b.cylinder((su, d * 0.28, h + 0.85), 0.26, 1.70, "steel", n=8)
                        b.cylinder((su, d * 0.28, h + 1.80), 0.36, 0.22, "frame", n=8, r2=0.14)
                b.box((0.0, -d * 0.02, h + 0.06), (w - 4.0, 1.1, 0.045), "pd_plinth")
        # Rooftop perimeter maintenance safety guardrail on mechanical roofs (lod==0)
        if b.lod == 0 and kind in ("canteen", "lab", "teaching", "training") and min(w, d) >= 16.0:
            gw, gd = w - 2.2, d - 2.2
            for sy in (-1, 1):
                b.box((0.0, sy * gd * 0.5, h + 1.18), (gw, 0.045, 0.045), "silver")
            for sx in (-1, 1):
                b.box((sx * gw * 0.5, 0.0, h + 1.18), (0.045, gd, 0.045), "silver")


def _courtyard_gallery(b, hole, fl_h, floors):
    ix, iy = hole
    b.box((0, 0, 0.04), (ix + 2.4, iy + 2.4, 0.08), "paving")
    for k, f in enumerate(_sides(b, ix, iy)):
        f.r = -f.r
        segs = max(2, round(f.length / 4.2))
        for j in range(segs + 1):
            u = (j / segs - 0.5) * f.length
            f.box(u, -0.18, fl_h * floors * 0.5, 0.34, 0.36, fl_h * floors, "pd_cream")
        for i in range(1, floors):
            z = i * fl_h
            f.box(0, -0.05, z + 0.98, f.length, 0.07, 0.06, "frame")
            f.box(0, -0.05, z + 0.12, f.length, 0.12, 0.24, "pd_stone")
            f.sheet(0, -0.95, z + fl_h * 0.52, f.length - 0.8, fl_h * 0.48, "pd_glass")
        f.box(0, -0.10, fl_h * floors + 0.38, f.length, 0.20, 0.76, "pd_cream")


def _academic(b, kind, w, d, h, floors, seed, entrance, courtyard):
    """Teaching, Lab, and Office wings in Pidu stone/cream/brick vocabulary."""
    rng = Random(seed)
    n = max(1, int(floors))
    fl_h = h / n
    hole = tuple(courtyard) if courtyard and isinstance(courtyard, (list, tuple)) and len(courtyard) == 2 else None

    # Hollow perimeter plinth & spandrel shell so classroom/lab interiors are unobstructed inside!
    has_interior = kind in ("teaching", "lab") and not hole
    if has_interior:
        _hollow_shell(b, w + 0.06, d + 0.06, 0.0, min(1.05, fl_h * 0.30), "pd_plinth", thick=0.40)
    else:
        _ring(b, w - 0.36, d - 0.36, hole, 0.0, h, "pd_cream" if kind != "lab" else "pd_stone")
        _ring(b, w + 0.06, d + 0.06, hole, 0.0, min(1.05, fl_h * 0.30), "pd_plinth")

    wall_mat = "pd_cream" if kind == "office" else ("pd_stone" if kind == "lab" else "pd_plaster")
    band_mat = "pd_redbrick" if kind == "teaching" else ("pd_greybrick" if kind == "lab" else "pd_stone")
    glass_mat = "pd_glass_dark" if kind == "office" else "pd_glass"

    for side_i, f in enumerate(_sides(b, w, d)):
        bays = max(2, round(f.length / (4.4 if kind == "office" else 4.0)))
        bay_w = f.length / bays
        for i in range(n):
            z0 = i * fl_h
            z1 = (i + 1) * fl_h
            spandrel_h = fl_h * 0.34
            f.box(0, -0.06, z0 + spandrel_h * 0.5, f.length + 0.02, 0.28, spandrel_h, band_mat if i == 0 else wall_mat)
            if i == n - 1:
                f.box(0, -0.02, z1 - 0.18, f.length + 0.12, 0.30, 0.36, "pd_crimson" if kind == "teaching" else "pd_stone")
            for j in range(bays + 1):
                u = (j / bays - 0.5) * f.length
                pier_w = 0.72 if j in (0, bays) else (0.56 if kind == "office" else 0.48)
                f.box(u, -0.04, (z0 + z1) * 0.5, pier_w, 0.30, fl_h, wall_mat)
            for j, u in enumerate(_centers(f.length, bays)):
                if side_i == 0 and entrance and i == 0 and abs(u) < min(4.8, f.length * 0.22):
                    continue
                win_w = max(1.2, bay_w - 0.62)
                win_h = fl_h * 0.58
                win_z = z0 + spandrel_h + win_h * 0.5
                _window(f, u, win_z, win_w, win_h, -0.14, glass_mat, rng, dark=(kind == "office"), clear_back=has_interior)
                if kind == "lab" and f.lod < 2 and i >= 1 and j % 2 == 0:
                    for lv in range(3):
                        lu = u + (lv - 1) * (win_w * 0.28)
                        f.box(lu, 0.05, win_z, 0.06, 0.22, win_h + 0.15, "pd_louver")

        if side_i == 0 and entrance and f.length > 9.0:
            if b.name and "允明楼" in b.name and f.length >= 30.0:
                _yunming_portico(f, fl_h)
            else:
                _entrance_portico(f, 0.0, min(7.6, f.length * 0.30), fl_h, "pd_crimson" if kind == "teaching" else "pd_bronze", plaque=_plaque_title(b.name))
                if n >= 2:
                    f.sheet(0.0, -0.06, fl_h * 1.48, min(7.2, f.length * 0.26), fl_h * 0.85, "pd_clear_glass" if has_interior else "pd_glass_dark")
                    f.grid(0.0, 0.01, fl_h * 1.48, min(7.2, f.length * 0.26), fl_h * 0.85, 4, 2, "frame", 0.06)

    if hole:
        _courtyard_gallery(b, hole, fl_h, n)
    _downspouts(b, w, d, h)
    _roof(b, w, d, h, hole, seed, kind)
    if has_interior:
        try:
            import pidu_interiors
            pidu_interiors.build_classroom_lab_interior(b, kind, w, d, h, n, seed=seed)
        except ImportError:
            pass


def _curved_teaching(b, w, d, h, floors, seed, entrance):
    """Curved academic wing (允明楼西侧弧形翼楼) fitting inside (w, d)."""
    n = max(2, int(floors))
    fl_h = h / n
    segs = (16, 12, 8)[min(2, b.lod)]
    thick = min(14.0, d * 0.48)
    # Construct a gentle convex arc spanning [-w/2, w/2] in X and curving in Y
    sag = max(3.5, d - thick)
    pts_in, pts_out = [], []
    for i in range(segs + 1):
        t = i / segs
        ang = (t - 0.5) * (pi * 0.58)
        cx = (t - 0.5) * (w - thick * 0.4)
        cy = sag * (0.5 - 0.5 * cos((t - 0.5) * pi)) - d * 0.5 + thick * 0.5
        nx, ny = -sin(ang) * 0.45, cos(ang)
        ln = max(1e-4, sqrt(nx * nx + ny * ny))
        nx, ny = nx / ln, ny / ln
        pts_in.append((cx - nx * thick * 0.5, cy - ny * thick * 0.5))
        pts_out.append((cx + nx * thick * 0.5, cy + ny * thick * 0.5))

    # Build faceted curved shell per storey with alternating stone bands and continuous ribbon glass
    for i in range(segs):
        p0, p1 = pts_in[i], pts_in[i + 1]
        q0, q1 = pts_out[i], pts_out[i + 1]
        # An independent local wall frame for each chord keeps the muntins
        # flush with the glass on both the convex and concave elevations.
        for (ax, ay), (bx, by) in ((p0, p1), (q1, q0)):
            theta = atan2(by - ay, bx - ax)
            length = sqrt((bx - ax) ** 2 + (by - ay) ** 2)
            f = _Wall(b, length, ax * sin(theta) - ay * cos(theta), theta)
            mid = ax * f.c + ay * f.s + length * .5
            for fl in range(n):
                _ribbon_grid(f, mid, 0, (fl + .68) * fl_h, length, fl_h * .64,
                             max(2, round(length / 1.35)))
        # Roof and floor slab quads
        b.face([(p0[0], p0[1], 0.0), (p1[0], p1[1], 0.0), (q1[0], q1[1], 0.0), (q0[0], q0[1], 0.0)], "pd_plinth")
        b.face([(p0[0], p0[1], h), (q0[0], q0[1], h), (q1[0], q1[1], h), (p1[0], p1[1], h)], "pd_roof")
        for fl in range(n):
            z0 = fl * fl_h
            z_sp = z0 + fl_h * 0.36
            z1 = (fl + 1) * fl_h
            # Spandrel band (inner & outer curved walls)
            b.face([(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z_sp), (p0[0], p0[1], z_sp)], "pd_plinth" if fl == 0 else "pd_cream")
            b.face([(q1[0], q1[1], z0), (q0[0], q0[1], z0), (q0[0], q0[1], z_sp), (q1[0], q1[1], z_sp)], "pd_plinth" if fl == 0 else "pd_cream")
            # Continuous curved ribbon glazing (clear architectural glass revealing curved classroom interior!)
            b.face([(p0[0], p0[1], z_sp), (p1[0], p1[1], z_sp), (p1[0], p1[1], z1), (p0[0], p0[1], z1)], "pd_clear_glass")
            b.face([(q1[0], q1[1], z_sp), (q0[0], q0[1], z_sp), (q0[0], q0[1], z1), (q1[0], q1[1], z1)], "pd_clear_glass")
        # Parapet band
        b.face([(p0[0], p0[1], h), (p1[0], p1[1], h), (p1[0], p1[1], h + 0.9), (p0[0], p0[1], h + 0.9)], "pd_crimson")
        b.face([(q1[0], q1[1], h), (q0[0], q0[1], h), (q0[0], q0[1], h + 0.9), (q1[0], q1[1], h + 0.9)], "pd_crimson")
        # Vertical stone piers at segment joints
        for pt in (p0, q0):
            b.box((pt[0], pt[1], (h + 0.9) * 0.5), (0.42, 0.42, h + 0.9), "pd_stone")
    # Close both end gables
    for p, q, flip in ((pts_in[0], pts_out[0], False), (pts_in[-1], pts_out[-1], True)):
        quad = [(p[0], p[1], 0.0), (q[0], q[1], 0.0), (q[0], q[1], h + 0.9), (p[0], p[1], h + 0.9)]
        b.face(quad if not flip else quad[::-1], "pd_cream")
    try:
        import pidu_interiors
        pidu_interiors.build_classroom_lab_interior(b, "curved_teaching", w, d, h, n, seed=seed)
    except ImportError:
        pass


def _dorm(b, kind, w, d, h, floors, seed, entrance):
    """Student dormitories (致远居一至六舍, P12): crisp white walls, royal-blue Mansard roof trim,
    orange-red balcony stripes, hollow ground lobby & upper loft-bed/desk interiors."""
    rng = Random(seed)
    n = max(2, int(floors))
    fl_h = h / n
    is_apt = kind == "apartment"
    if not is_apt:
        # Ground plinth collar only — upper balcony walls use open piers & spandrels so 上床下桌 rooms show through clear doors!
        _hollow_shell(b, w, d, 0.0, 0.55, "pd_plinth", thick=0.38)
    else:
        b.box((0, 0, h * 0.5), (w - 0.55, d - 0.55, h), "pd_cream")
        b.box((0, 0, fl_h * 0.5), (w, d, fl_h), "pd_stone")

    for side_i, f in enumerate(_sides(b, w, d)):
        long_side = f.length >= max(w, d) * 0.72
        bays = max(2, round(f.length / 3.8))
        bay_w = f.length / bays
        for i in range(n):
            z0 = i * fl_h
            z1 = (i + 1) * fl_h
            if long_side and i >= 1:
                if not is_apt:
                    # Horizontal floor spandrel + ceiling lintel along balcony wall (leaves sliding door openings genuinely open!)
                    f.box(0.0, -0.34, z0 + 0.16, f.length - 0.4, 0.24, 0.32, "white")
                    f.box(0.0, -0.34, z1 - 0.18, f.length - 0.4, 0.24, 0.36, "white")
                for j, u in enumerate(_centers(f.length, bays)):
                    if j == bays // 2 and bays >= 7:
                        f.box(u, 0.05, (z0 + z1) * 0.5, bay_w * 0.96, 0.36, fl_h, "pd_dorm_accent" if not is_apt else "pd_redbrick")
                        f.sheet(u, .27, (z0 + z1) * .5, bay_w * .42, fl_h * .76,
                                "pd_window_slate" if b.lod == 2 else "pd_glass")
                        f.sheet(u, .29, z0 + .62 * fl_h, bay_w * .42, .07, "pd_window_aluminium")
                        if f.lod < 2:
                            f.grid(u, .30, (z0 + z1) * .5, bay_w * .42, fl_h * .76, 2, 1,
                                   "pd_window_graphite", .052)
                        continue
                    f.box(u, -0.05, z0 + 0.08, bay_w - 0.08, 0.65, 0.16, "white" if not is_apt else "pd_cream")
                    fin_m = "pd_dorm_accent" if (not is_apt and j % 3 == 1) else ("white" if not is_apt else "pd_cream")
                    f.box(u - bay_w * 0.5, 0.02, (z0 + z1) * 0.5, 0.26, 0.68, fl_h, fin_m)
                    if not is_apt:
                        # Recessed balcony wall piers flanking sliding glass door so rooms stay framed without blocking glass
                        f.box(u - bay_w * 0.42, -0.34, (z0 + z1) * 0.5, bay_w * 0.16, 0.24, fl_h, "white")
                        f.box(u + bay_w * 0.42, -0.34, (z0 + z1) * 0.5, bay_w * 0.16, 0.24, fl_h, "white")
                    f.box(u, 0.22, z0 + 0.52, bay_w - 0.22, 0.12, 0.88, "pd_ivory")
                    if f.lod < 2:
                        f.box(u, 0.24, z0 + 1.08, bay_w - 0.24, 0.05, 0.05, "steel")
                    # Sliding balcony doors behind the parapet. The apartment
                    # core is at -.275, leaving room in front for both tracks.
                    pane = "pd_clear_glass"
                    if is_apt:
                        pane = _backed_pane("pd_glass", rng.random()) if f.lod == 2 else "pd_glass"
                    f.sheet(u, -.24, z0 + fl_h * .54, bay_w * .68, fl_h * .68, pane)
                    if f.lod == 2:
                        f.sheet(u, -.208, z0 + fl_h * .54, .075, fl_h * .68, "pd_window_aluminium")
                    else:
                        f.grid(u, -.202, z0 + fl_h * .54, bay_w * .68, fl_h * .68, 2, 1,
                               "pd_window_aluminium", .054)
                        f.box(u, -.195, z0 + fl_h * .76, bay_w * .68, .073, .052, "pd_window_aluminium")
                    if f.lod < 2 and (j + i) % 2 == 0:
                        _ac_unit(f, u + bay_w * 0.30, z0 + 0.56, 0.28)
            else:
                if i == 0 and not is_apt:
                    # Hollow ground-floor pier & spandrel wall leaving -Y entrance lobby clear
                    f.box(0, -0.05, z0 + 0.45, f.length, 0.26, 0.90, "pd_plinth")
                    f.box(0, -0.05, z1 - 0.28, f.length, 0.26, 0.56, "pd_plinth")
                    for j in range(bays + 1):
                        u_p = (j / bays - 0.5) * f.length
                        f.box(u_p, -0.05, (z0 + z1) * 0.5, 0.48, 0.28, fl_h, "pd_plinth")
                else:
                    f.box(0, -0.05, (z0 + z1) * 0.5, f.length, 0.22, fl_h, "pd_plinth" if i == 0 else ("white" if not is_apt else "pd_cream"))
                for j, u in enumerate(_centers(f.length, bays)):
                    if side_i == 0 and entrance and i == 0 and abs(u) < 3.6:
                        continue
                    _window(f, u, z0 + fl_h * 0.56, min(2.4, bay_w * 0.58), fl_h * 0.50, .105, "pd_glass", rng, clear_back=(not is_apt and i == 0))
        if side_i == 0 and entrance and f.length > 8.0:
            _entrance_portico(f, 0.0, min(5.4, f.length * 0.25), fl_h, "pd_dorm_accent" if not is_apt else "pd_crimson", plaque=_plaque_title(b.name) if not is_apt else "")
    _downspouts(b, w, d, h)
    _roof(b, w, d, h, None, seed, kind)
    # Iconic Royal-Blue Perimeter Mansard Sloped Roof Trim (#2E5CA8) around Zhiyuan student dorms (P12!)
    # Exact closed 45-degree mitred 8-vertex collar (ZERO overlapping corner lips in Pidu-1171!)
    if not is_apt:
        skirt_h = 1.62
        inset = 1.05
        hw0, hd0 = w * 0.5 + 0.34, d * 0.5 + 0.34
        hw1, hd1 = max(1.0, w * 0.5 - inset), max(1.0, d * 0.5 - inset)
        z0_m, z1_m = h - 0.14, h + skirt_h
        v_col = [
            (-hw0, -hd0, z0_m), (hw0, -hd0, z0_m), (hw0, hd0, z0_m), (-hw0, hd0, z0_m),
            (-hw1, -hd1, z1_m), (hw1, -hd1, z1_m), (hw1, hd1, z1_m), (-hw1, hd1, z1_m),
        ]
        b.mesh(v_col, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "pd_dorm_blue")
        for f in _sides(b, w + 0.72, d + 0.72):
            f.box(0.0, -0.10, z0_m - 0.11, f.length, 0.22, 0.22, "white")
        try:
            import pidu_interiors
            pidu_interiors.build_dorm_room_interior(b, w, d, h, n, seed=seed)
        except ImportError:
            pass


def _canteen(b, w, d, h, floors, seed, entrance):
    """Student dining hall (东肆餐厅 / 学生食堂): hollow perimeter piers & clear dining windows for full interior!"""
    rng = Random(seed)
    n = max(2, int(floors))
    fl_h = h / n
    # Keep the stone piers either side of the central bay. Cut every lower
    # course back to the same reveal as the sliding door assembly.
    front_bays = max(3, round(w / 5.2))
    walk_span = w / front_bays * (1 if front_bays % 2 else 2) - .52 if entrance else 0.
    _hollow_shell(b, w + 0.1, d + 0.1, 0.0, 0.90, "pd_plinth", thick=.45, front_gap=walk_span)
    for side_i, f in enumerate(_sides(b, w, d)):
        bays = max(3, round(f.length / 5.2))
        bay_w = f.length / bays
        for i in range(n):
            z0 = i * fl_h
            entry_row = side_i == 0 and entrance and i == 0
            if entry_row:
                wing = (f.length + .16 - walk_span) / 2
                for sign in (-1, 1):
                    f.box(sign * (walk_span + wing) / 2, -.02, .42, wing, .36, .84, "pd_cream")
            else:
                f.box(0, -0.02, z0 + 0.42, f.length + 0.16, 0.36, 0.84, "pd_terracotta" if i == 1 else "pd_cream")
            for j in range(bays + 1):
                u = (j / bays - 0.5) * f.length
                if entry_row and abs(u) < walk_span / 2:
                    continue
                f.box(u, 0.02, z0 + fl_h * 0.5, 0.52, 0.36, fl_h, "pd_stone")
            for j, u in enumerate(_centers(f.length, bays)):
                if entry_row and abs(u) < walk_span / 2:
                    continue
                _window(f, u, z0 + fl_h * 0.58, bay_w - 0.65, fl_h * 0.66, -0.10, "pd_glass", rng, clear_back=True)
        f.box(0, 0.65, h - 0.15, f.length + 1.2, 1.4, 0.28, "pd_crimson")
        if side_i == 0 and entrance:
            _entrance_portico(f, 0.0, min(9.0, f.length * 0.32), fl_h, "pd_crimson", walk_span=walk_span)
            if b.lod < 2:
                canopy = min(3.55, fl_h * 0.92)
                b.box((0.0, -d * 0.5 - 2.12, canopy + 0.62), (7.6, 0.16, 1.05), "pd_crimson")
                b.text("东 肆 餐 厅", (0.0, -d * 0.5 - 2.24, canopy + 0.62), 0.72, "gold", rot=0.0, depth=0.06)
    _downspouts(b, w, d, h)
    _roof(b, w, d, h, None, seed, "canteen")
    try:
        import pidu_interiors
        pidu_interiors.build_canteen_interior(b, w, d, h, n)
    except ImportError:
        pass


def _changhong_mark(b, x, y, z, radius=1.24):
    """P02-27. Use the school's actual circular mark from the project masthead."""
    import bpy
    from base64 import b64decode
    from campuskit import Kit
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from xml.etree import ElementTree

    mat = b.define("pd_changhong_mark", "#f0c364", .31, .40)
    nodes = mat.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    if not shader.inputs['Base Color'].is_linked:
        # The original PNG in mark.svg contains the badge followed by a
        # wordmark. Keep the PNG intact and select the badge with UVs only.
        svg = Path(__file__).resolve().parents[1] / 'pages' / 'mark.svg'
        element = ElementTree.parse(svg).find('{http://www.w3.org/2000/svg}image')
        uri = element.attrib['{http://www.w3.org/1999/xlink}href']
        data = b64decode(uri.split(',', 1)[1])
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'CDTU-logo.png'
            path.write_bytes(data)
            image = bpy.data.images.load(str(path))
            image.pack()
        image.filepath_raw = '//CDTU-logo.png'
        image["source"] = "https://www.cdtu.edu.cn/images/logo.png"
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-700, 280)
        tex.image = image
        # A standard texture × base-colour factor survives GLTFLoader and
        # applies the same gold finish to the enamel in both renderers.
        tint = nodes.new("ShaderNodeMix")
        tint.location = (-400, 280)
        tint.data_type = 'RGBA'
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.
        tint.inputs[7].default_value = mat.diffuse_color
        mat.node_tree.links.new(tex.outputs['Color'], tint.inputs[6])
        mat.node_tree.links.new(tint.outputs[2], shader.inputs['Base Color'])
    n = 36 if b.lod == 2 else 72
    b.rod((x, y + .145, z), (x, y - .028, z), radius, "pd_changhong_gold", n=n)
    # Keep the printed face separate. Adding a UV layer to the entire web
    # auditorium splits shared vertices on thousands of upholstered panels.
    badge = Kit(b.name + " · 校徽", b.collection, b.lod, b.parent, uv=False)
    disk = [(cos(i * tau / n), sin(i * tau / n)) for i in range(n)]
    badge.print_uv[0] = [((35.5 + 32 * u) / 310, (34.5 + 32 * v) / 70) for u, v in disk]
    badge.face([(x + radius * .962 * u, y - .036, z + radius * .962 * v) for u, v in disk], mat.name)
    b.objects.append(badge.flush())


def _activity(b, w, d, h, floors, seed, entrance):
    from pidu_changhong_envelope import build
    build(b, w, d, h, floors, _Wall, _changhong_mark, _open_glazed_entry)


def _training(b, w, d, h, floors, seed, entrance):
    """Engineering training hall / industrial workshops (产教融合 / 实训车间): hollow perimeter for CNC/robotics interior!"""
    rng = Random(seed)
    n = max(1, int(floors))
    # Open horizontal grey-brick spandrel bands + plinth leaving upper & lower workshop windows genuinely clear for CNC/gantry visibility!
    _hollow_shell(b, w + 0.08, d + 0.08, 0.0, 1.10, "concrete", thick=0.40)
    _hollow_shell(b, w - 0.3, d - 0.3, 1.10, h * 0.18 if n >= 2 else h * 0.58, "pd_greybrick", thick=0.34)
    if n >= 2:
        _hollow_shell(b, w - 0.3, d - 0.3, h * 0.42, h * 0.59, "pd_greybrick", thick=0.34)
    _hollow_shell(b, w - 0.3, d - 0.3, h * 0.85, h, "pd_greybrick", thick=0.34)
    for side_i, f in enumerate(_sides(b, w, d)):
        bays = max(3, round(f.length / 6.0))
        bay_w = f.length / bays
        for j in range(bays + 1):
            u = (j / bays - 0.5) * f.length
            f.box(u, 0.06, h * 0.5, 0.50, 0.32, h, "pd_stone")
        for j, u in enumerate(_centers(f.length, bays)):
            _window(f, u, h * 0.72, bay_w - 0.7, h * 0.26, -0.10, "pd_glass", rng, dark=True, clear_back=True)
            if side_i == 0 and j == bays // 2:
                f.box(u, -0.02, 2.2, min(4.4, bay_w - 0.8), 0.14, 4.2, "pd_metal")
                if b.lod < 2:
                    b.text("实 训 中 心", (u, -d * 0.5 - 0.18, 4.75), 0.62, "gold", rot=0.0, depth=0.05)
            elif n >= 2:
                _window(f, u, h * 0.30, bay_w - 0.8, h * 0.24, -0.10, "pd_glass", rng, dark=True, clear_back=True)
    monitors = max(2, round(d / 11.5))
    pitch = d / monitors
    # Colored-steel ribbed industrial roof decking (彩钢屋面, N5100012024001046) over training factory
    b.box((0.0, 0.0, h + 0.05), (w - 0.6, d - 0.6, 0.06), "pd_steel_roof")
    for i in range(monitors):
        yc = (i + 0.5) * pitch - d * 0.5
        mw = w - 2.4
        md = pitch * 0.52
        b.box((0, yc, h + 0.72), (mw, md, 1.44), "pd_steel_roof")
        b.box((0, yc, h + 1.48), (mw + 0.24, md + 0.24, 0.10), "pd_steel_roof")
        b.box((0, yc - md * 0.5 - 0.02, h + 0.72), (mw - 0.4, 0.08, 1.18), "pd_glass_dark")
        if b.lod < 2:
            # Standing-seam colored-steel corrugation ribs along sawtooth monitors
            n_ribs = max(10, int(mw / 3.2))
            for ri in range(n_ribs + 1):
                rx = (ri / n_ribs - 0.5) * mw
                b.box((rx, yc, h + 1.56), (0.09, md + 0.14, 0.10), "silver")
                if ri % 2 == 0:
                    b.box((rx, yc - md * 0.5 - 0.05, h + 0.72), (0.08, 0.08, 1.24), "frame")
            n_vents = max(3, int(mw / 16.0))
            for vx in _centers(mw - 12.0, n_vents):
                if abs(vx - w * 0.26) < 6.0:
                    continue
                b.cylinder((vx, yc + md * 0.12, h + 1.88), 0.48, 0.72, "silver", n=10)
                b.cylinder((vx, yc + md * 0.12, h + 2.34), 0.68, 0.28, "steel", n=10, r2=0.20)
            if i < monitors - 1:
                yv = yc + pitch * 0.5
                if i % 2 == 0:
                    _hvac_chiller_bank(b, -w * 0.22, yv, h, max(3, min(5, int(w / 24.0))), duct_dx=w * 0.28)
                    _hvac_chiller_bank(b, w * 0.16, yv, h, max(2, min(4, int(w / 32.0))), duct_dx=-w * 0.14)
                else:
                    _rooftop_skylight(b, -w * 0.18, yv, h, min(14.0, w * 0.14), min(2.6, pitch * 0.24))
                    _rooftop_skylight(b, w * 0.14, yv, h, min(14.0, w * 0.14), min(2.6, pitch * 0.24))
                    b.box((0.0, yv, h + 0.42), (w * 0.68, 0.62, 0.52), "silver")
    _downspouts(b, w, d, h)
    _roof(b, w, d, h, None, seed, "training")
    try:
        import pidu_interiors
        pidu_interiors.build_classroom_lab_interior(b, "training", w, d, h, n, seed=seed)
    except ImportError:
        pass


def _bridge(b, w, d, h, floors):
    """Elevated glazed corridor / connecting link between wings (glazing always on the LONG faces!)."""
    n = max(1, int(floors))
    fl_h = h / n
    z_start = fl_h if n >= 2 else 0.0
    # A solid core at -.09 used to cover the glazing at -.10. Build only
    # the short end walls and the floors, leaving daylight through the link.
    for s in (-1, 1):
        z = (h + z_start) / 2
        if w >= d:
            b.box((s * (w / 2 - .18), 0, z), (.30, d - .18, h - z_start), "pd_cream")
        else:
            b.box((0, s * (d / 2 - .18), z), (w - .18, .30, h - z_start), "pd_cream")
    for i in range(1 if n >= 2 else 0, n):
        b.box((0, 0, i * fl_h + .11), (w - .16, d - .16, .22), "pd_soffit")
    # Put continuous ribbon glazing & structural piers on the long sides (handles both W>=D and D>W corridors!)
    if w >= d:
        long_faces = (_Wall(b, w, d * 0.5, 0.0), _Wall(b, w, d * 0.5, pi))
        long_len = w
    else:
        long_faces = (_Wall(b, d, w * 0.5, pi * 0.5), _Wall(b, d, w * 0.5, -pi * 0.5))
        long_len = d

    for f in long_faces:
        bays = max(2, round(f.length / 4.2))
        for i in range(1 if n >= 2 else 0, n):
            z0 = i * fl_h
            # Horizontal spandrel & continuous recessed ribbon window
            f.box(0.0, -0.02, z0 + fl_h * 0.16, f.length + 0.04, 0.24, fl_h * 0.32, "pd_cream")
            f.box(0, -.04, z0 + fl_h * .95, f.length, .22, fl_h * .10, "pd_cream")
            f.sheet(0, -.10, z0 + fl_h * .61, f.length - .58, fl_h * .58, "pd_clear_glass")
            _ribbon_grid(f, 0, -.10, z0 + fl_h * .61, f.length, fl_h * .58, bays * 3, 3)
        for j in range(bays + 1):
            u = (j / bays - 0.5) * f.length
            pw = 0.65 if j in (0, bays) else 0.42
            f.box(u, 0.02, (z_start + h) * 0.5, pw, 0.28, h - z_start, "pd_stone")
        f.box(0.0, 0.02, h - 0.16, f.length + 0.12, 0.30, 0.32, "pd_crimson")

    if n >= 2:
        cols = max(2, round(long_len / 6.5))
        for u in _centers(long_len - 1.6, cols):
            for s in (-1, 1):
                if w >= d:
                    b.cylinder((u, s * (d * 0.5 - 0.45), fl_h * 0.5), 0.26, fl_h, "pd_stone", n=10)
                else:
                    b.cylinder((s * (w * 0.5 - 0.45), u, fl_h * 0.5), 0.26, fl_h, "pd_stone", n=10)
    b.box((0, 0, h + 0.35), (w + 0.1, d + 0.1, 0.70), "pd_cream")
    b.box((0, 0, h + 0.73), (w + 0.16, d + 0.16, 0.08), "frame")


def _service(b, w, d, h, floors, seed, entrance):
    rng = Random(seed)
    b.box((0, 0, h * 0.5), (w, d, h), "pd_plaster")
    b.box((0, 0, 0.35), (w + 0.06, d + 0.06, 0.70), "pd_plinth")
    for f in _sides(b, w, d):
        bays = max(1, round(f.length / 4.2))
        for u in _centers(f.length, bays):
            _window(f, u, h * 0.56, min(2.0, f.length / bays * 0.55), min(1.6, h * 0.42), .055, "pd_glass", rng)
    b.box((0, 0, h + 0.28), (w + 0.14, d + 0.14, 0.56), "pd_roof")


def _rotunda(b, w, d, h, floors):
    r = min(w, d) * 0.5
    n = (24, 18, 12)[min(2, b.lod)]
    b.cylinder((0, 0, 0.35), r + 0.4, 0.70, "stone", n=n)
    b.cylinder((0, 0, h * 0.5), r * 0.94, h, "pd_glass", n=n)
    b.cylinder((0, 0, h + 0.4), r + 0.3, 0.80, "pd_cream", n=n)
    b.cylinder((0, 0, h + 1.1), r * 0.75, 0.90, "pd_roof", n=n, r2=r * 0.55)
    cols = max(8, round(r * 1.4))
    for i in range(cols):
        a = 2 * pi * i / cols
        b.cylinder((r * 0.98 * cos(a), r * 0.98 * sin(a), h * 0.5), 0.22, h, "pd_cream", n=8)


def _gym(b, w, d, h, floors):
    """Pidu Indoor Gymnasium (体育馆): arched metal roof + stone colonnade."""
    wall_h = h * 0.74
    b.box((0, 0, wall_h * 0.5), (w - 0.3, d - 0.3, wall_h), "pd_cream")
    b.box((0, 0, 0.55), (w + 0.3, d + 0.3, 1.10), "pd_plinth")
    for side_i, f in enumerate(_sides(b, w, d)):
        bays = max(4, round(f.length / 5.5))
        for j in range(bays + 1):
            u = (j / bays - 0.5) * f.length
            f.box(u, 0.12, wall_h * 0.5, 0.58, 0.45, wall_h, "pd_stone")
        f.sheet(0.0, 0.02, wall_h * 0.76, f.length - 1.2, wall_h * 0.30, "pd_glass_dark")
        f.grid(0.0, 0.08, wall_h * 0.76, f.length - 1.2, wall_h * 0.30, bays * 2, 1, "frame", 0.06)
        if side_i == 0:
            _entrance_portico(f, 0.0, min(10.0, f.length * 0.35), 4.2, "pd_metal")
    # Vaulted arched steel roof over main span
    segs = (14, 10, 6)[min(2, b.lod)]
    rise = h - wall_h
    for i in range(segs):
        t0, t1 = i / segs - 0.5, (i + 1) / segs - 0.5
        y0, y1 = t0 * (d + 1.2), t1 * (d + 1.2)
        z0 = wall_h + rise * (1.0 - 4.0 * t0 * t0)
        z1 = wall_h + rise * (1.0 - 4.0 * t1 * t1)
        x0, x1 = -w * 0.5 - 0.4, w * 0.5 + 0.4
        b.mesh(
            [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1),
             (x0, y0, z0 - 0.35), (x1, y0, z0 - 0.35), (x1, y1, z1 - 0.35), (x0, y1, z1 - 0.35)],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3), (1, 5, 6, 2), (0, 3, 7, 4)],
            "silver" if i % 2 == 0 else "pd_roof",
        )


def _wing_offices(f, u, width, bays, floor, rng, corners):
    """Shallow window-side offices in the two solid front wings."""
    from pidu_library import strip
    pitch = width / bays
    for j in range(bays):
        # Furniture in each corner room belongs to just one of its windows.
        if j in corners:
            continue
        x = u + (j+.5-bays/2)*pitch
        left = -1 if rng.random() < .5 else 1
        t = rng.random()
        if t < .14:
            continue
        if t < .59:
            # Modest shelving against the return wall. Only the upper
            # shelves can be seen above the stone sill at street height.
            x += left*.21
            strip(f, x, -2.04, floor+1.03, 1.27, 2.06, "pd_lib_oak", .085)
            for i in range(3):
                z = floor+1.02+i*.34
                strip(f, x, -1.72, z, 1.29, .038, "pd_lib_oak", .34)
                for k in range(3):
                    m = rng.choice(("pd_lib_linen", "pd_lib_files", "pd_lib_sage", "pd_lib_canvas"))
                    dz = rng.uniform(.19, .31)
                    strip(f, x+(k-1)*.37, -1.81, z+dz/2+.014, .35, dz, m, .24)
            for side in (-1, 1):
                f.box(x+side*.627, -1.90, floor+1.04, .035, .40, 2.08, "pd_lib_oak")
            if f.lod < 2:
                f.box(x, -1.90, floor+2.05, 1.29, .40, .04, "pd_lib_oak")
        else:
            # Desks are set back enough that curtains and moving sashes clear.
            dx = left*rng.uniform(.04, .35)
            f.box(x, -1.31, floor+.76, 1.50, .75, .065, "pd_lib_oak")
            f.box(x+dx, -1.17, floor+1.17, .55, .054, .32, "pd_lib_rail")
            f.box(x+dx, -1.17, floor+.93, .09, .04, .31, "pd_lib_slide")
            if f.lod == 2:
                strip(f, x, -1.26, floor+.37, 1.28, .74, "pd_lib_oak")
            else:
                for side in (-1, 1):
                    f.box(x+side*.665, -1.31, floor+.37, .055, .64, .74, "pd_lib_oak")
                f.box(x+dx, -1.17, floor+.81, .29, .21, .034, "pd_lib_slide")
                f.box(x-left*.41, -1.38, floor+.96, .21, .29, .34, "pd_lib_files")


def _library_wing(b, w, d, h, floors, seed):
    """P08 and BV1ZD4y1i71g at 31 s. A five-storey block and a short return."""
    from pidu_library import palette, row, roof

    palette(b)
    # In the plan the last 7 x 10.5 m of each bounding box overlaps the
    # main reading room. Turn the annex at that corner instead of filling it.
    inward = 1 if "东前翼" in b.name else -1
    width = w - 7.42
    link = w-width
    run = d/2 + .15
    cx = -inward * link/2
    ax, ay = inward * width/2, (run-d)/2
    n = max(2, int(floors))
    pitch = (34.20-1.10)/9
    top = 1.10 + n*pitch
    rng, rooms = Random(seed), Random(seed+913)
    front, right, back, left = _sides(b, w, d)
    outside, inside = (left, right) if inward == 1 else (right, left)
    faces = ((front, cx, width, 4), (back, -cx, width, 4), (outside, 0, d, 6),
             (front, ax, link, 2), (inside, inward*ay, run, 3))

    for x, y, a, c in ((cx, 0, width, d), (ax, ay, link, run)):
        b.box((x, y, .55), (a, c, 1.10), "pd_plinth")
        for i in range(1, n):
            b.box((x, y, 1.01+i*pitch), (a, c-.72, .18), "pd_lib_return")
        b.box((x, y, top-.055), (a+.18, c+.18, .22), "pd_lib_deck")
    # Continuous L-shaped backing at 2.15 m. The outside corner rooms
    # receive daylight from both windows without a wall across either one.
    recess = 2.15
    b.box((cx+inward*recess/2, 0., (top+1.10)/2),
          (width-recess, d-2*recess, top-1.10), "pd_lib_return")
    b.box((ax-inward*recess/2, ay+recess/2, (top+1.10)/2),
          (link-recess, run-recess, top-1.10), "pd_lib_return")
    b.box((inward*(w/2-link+.21), d/4+.075, top/2),
          (.42, d/2-.15, top), "pd_lib_pier")
    b.box((ax, .48, top/2), (link, .66, top), "pd_lib_return")
    for f, u, span, bays in faces:
        corners = (0, bays-1) if f is outside else ()
        if f is inside:
            corners = (0 if inward == 1 else bays-1,)
        for i in range(n):
            floor = 1.10+i*pitch
            upper = i == n-1
            row(f, u, span, bays, span/bays-(.79 if upper else .98),
                floor, floor+pitch, .015, rng, "attic" if upper else "office")
            _wing_offices(f, u, span, bays, floor, rooms, corners)
        for j in range(bays+1):
            x = u + (j/bays-.5)*span
            edge = j in (0, bays)
            if edge:
                x += (.19 if not j else -.19)
            f.box(x, .09, (top+1.1)/2, .49 if edge else .43, .42, top-1.1, "pd_lib_pier")
            if not edge:
                f.box(x, -1.44, (top+1.1)/2, .12, 1.53, top-1.1, "pd_lib_return")
        for z, rise in ((top-pitch, .26), (top-.06, .40)):
            f.box(u, .065, z, span+.20, .87, rise, "pd_lib_arris")
    # The low wings have their own stepped coping. The short return meets
    # the stone tower below it.
    roof(b, cx, 0., top+.14, width+.40, d+.45, max(1.9, h-top-.39), 1.18)
    for f, u, span, _ in faces[-2:]:
        f.box(u, -.016, top+.33, span, .32, .45, "pd_lib_arris")
        f.box(u, -.016, top+.57, span+.08, .42, .066, "pd_lib_flashing")


def _dewu(b, w, d, h, floors, seed, entrance):
    """Dewu Building (德五楼, P08/P11/P19): hollow perimeter for tiered classroom interiors + bold brick-red
    (#B84433) frieze, end walls & piers + projecting 5F silver-blue glazed central atrium + rooftop pergola."""
    rng = Random(seed)
    n = max(2, int(floors))
    fl_h = h / n
    _hollow_shell(b, w + 0.12, d + 0.12, 0.0, 1.10, "pd_plinth", thick=0.40)

    for side_i, f in enumerate(_sides(b, w, d)):
        long_face = f.length >= max(w, d) * 0.65
        bays = max(3, round(f.length / 4.2))
        bay_w = f.length / bays
        for i in range(n):
            z0 = i * fl_h
            z1 = (i + 1) * fl_h
            sp_h = fl_h * 0.32
            sp_mat = "pd_dewu_red" if i == 0 else "pd_ivory"
            f.box(0, -0.06, z0 + sp_h * 0.5, f.length + 0.04, 0.28, sp_h, sp_mat)
            if i == n - 1:
                f.box(0, 0.04, z1 - 0.55, f.length + 0.28, 0.42, 1.15, "pd_dewu_red")
            for j in range(bays + 1):
                u = (j / bays - 0.5) * f.length
                is_end = j in (0, bays)
                is_accent = is_end or (long_face and j % 3 == 0)
                pw = 1.15 if is_end else (0.68 if is_accent else 0.46)
                f.box(u, 0.02 if is_accent else -0.04, (z0 + z1) * 0.5, pw, 0.38 if is_accent else 0.30, fl_h, "pd_dewu_red" if is_accent else "pd_ivory")
            for j, u in enumerate(_centers(f.length, bays)):
                if long_face and abs(u) < min(6.0, f.length * 0.14):
                    continue
                _window(f, u, z0 + sp_h + fl_h * 0.34, max(1.2, bay_w - 0.64), fl_h * 0.58, -0.14, "pd_glass", rng, clear_back=True)

        if long_face and f.length >= 28.0:
            atr_w = min(11.6, f.length * 0.24)
            # The mullions sit at 1.75 m. Glaze the outer frame rather than
            # suspending its bars more than 80 cm away from the curtain wall.
            f.box(0.0, 1.64, h * 0.50, atr_w - 0.22, 0.16, h - 0.4, "pd_silver_glass")
            f.grid(0.0, 1.75, h * 0.50, atr_w - 0.4, h - 0.6, max(4, round(atr_w / 1.8)), n * 2, "silver", 0.065)
            for sgn in (-1, 1):
                f.box(sgn * (atr_w * 0.5 + 0.35), 0.90, h * 0.52, 0.95, 2.05, h + 0.6, "pd_dewu_red")
            f.box(0.0, 1.10, h + 0.35, atr_w + 1.8, 2.35, 0.85, "pd_dewu_red")
            # Glowing red scrolling LED header (#E81C18) above vestibule + mid-glass gold 「德五楼」 sign (P03-20!)
            if side_i == 0:
                f.box(0.0, 1.82, fl_h * 0.96, atr_w * 0.78, 0.16, 0.56, "pd_led_frame")
                f.box(0.0, 1.91, fl_h * 0.96, atr_w * 0.72, 0.04, 0.38, "pd_led_red")
                if b.lod < 2:
                    b.text("德 五 楼", (0.0, -d * 0.5 - 1.92, h * 0.54), 0.76, "gold", rot=0.0, depth=0.06)
                    b.text("德 五 楼", (0.0, -d * 0.5 - 2.35, h + 0.35), 0.72, "gold", rot=0.0, depth=0.06)

    _downspouts(b, w, d, h)
    _roof(b, w, d, h, None, seed, "teaching")
    if b.lod < 2:
        perg_z = h + 2.35
        pw_p = w - 2.4
        pd_p = d - 2.4
        for sx in (-1, 1):
            b.box((sx * pw_p * 0.42, 0.0, perg_z), (0.38, pd_p * 0.82, 0.42), "pd_stone")
            for ky in (-0.38, 0.0, 0.38):
                b.box((sx * pw_p * 0.42, ky * pd_p, h + 1.18), (0.36, 0.36, 2.35), "pd_stone")
        n_beams = max(4, int(round(pd_p / 5.5)))
        for by_u in _centers(pd_p * 0.78, n_beams):
            b.box((0.0, by_u, perg_z), (pw_p * 0.86, 0.30, 0.36), "pd_stone")
    try:
        import pidu_interiors
        pidu_interiors.build_classroom_lab_interior(b, "dewu", w, d, h, n, seed=seed)
    except ImportError:
        pass


def _admin(b, w, d, h, floors, seed, entrance):
    """Administration Building (行政楼, P08): 3F light-stone office wings + slate-blue gable roof w/ brick-red gable accents."""
    _academic(b, "office", w, d, h, floors, seed, entrance, None)
    ridge_h = min(4.2, min(w, d) * 0.28)
    hl, hw = w * 0.5 + 0.55, d * 0.5 + 0.55
    if w >= d:
        v = [
            (-hl, -hw, h + 0.85), (hl, -hw, h + 0.85), (hl, hw, h + 0.85), (-hl, hw, h + 0.85),
            (-hl * 0.98, 0.0, h + 0.85 + ridge_h), (hl * 0.98, 0.0, h + 0.85 + ridge_h),
        ]
        b.mesh(v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 3, 2, 1)], "pd_gate_blue")
        b.mesh(v, [(3, 0, 4), (1, 2, 5)], "pd_dewu_red")
        b.box((0.0, 0.0, h + 0.85 + ridge_h + 0.12), (w + 1.0, 0.32, 0.24), "pd_ivory")
    else:
        v = [
            (-hl, -hw, h + 0.85), (hl, -hw, h + 0.85), (hl, hw, h + 0.85), (-hl, hw, h + 0.85),
            (0.0, -hw * 0.98, h + 0.85 + ridge_h), (0.0, hw * 0.98, h + 0.85 + ridge_h),
        ]
        b.mesh(v, [(1, 2, 5, 4), (3, 0, 4, 5), (0, 3, 2, 1)], "pd_gate_blue")
        b.mesh(v, [(0, 1, 4), (2, 3, 5)], "pd_dewu_red")
        b.box((0.0, 0.0, h + 0.85 + ridge_h + 0.12), (0.32, d + 1.0, 0.24), "pd_ivory")


def _jiagong(b, w, d, h, floors, seed, entrance, tower=False):
    """Jiagong Hall (甲工楼, P10): hollow perimeter for CNC/robotics & lab interiors + pure-white wide vertical
    shading fins + warm brick-red ground colonnade (and dense white-louvre 8F rear research tower)."""
    rng = Random(seed)
    n = max(2, int(floors))
    fl_h = h / n
    _hollow_shell(b, w - 0.15, d - 0.15, 0.0, 0.65, "pd_dewu_red" if not tower else "pd_stone", thick=0.40)

    for side_i, f in enumerate(_sides(b, w, d)):
        long_side = f.length >= max(w, d) * 0.65
        bays = max(4, round(f.length / (3.4 if tower else 4.2)))
        bay_w = f.length / bays
        for i in range(n):
            z0 = i * fl_h
            z1 = (i + 1) * fl_h
            if i == 0 and not tower:
                f.sheet(0.0, -0.85, z0 + fl_h * 0.5, f.length - 1.2, fl_h - 0.3, "pd_clear_glass")
                _ribbon_grid(f, 0, -.85, z0 + fl_h * .5, f.length - 1.2, fl_h - .3, bays * 3)
                f.box(0.0, 0.05, z1 - 0.28, f.length + 0.15, 0.45, 0.56, "pd_dewu_red")
                for j in range(bays + 1):
                    u = (j / bays - 0.5) * f.length
                    f.box(u, 0.08, z0 + fl_h * 0.5, 0.66, 0.66, fl_h, "pd_dewu_red")
                if side_i == 0 and b.lod < 2:
                    b.text("甲 工 楼", (0.0, -d * 0.5 - 0.34, z1 - 0.28), 0.68, "gold", rot=0.0, depth=0.05)
            else:
                sp_h = fl_h * 0.30
                f.box(0, -0.10, z0 + sp_h * 0.5, f.length, 0.28, sp_h, "pd_champagne_stone" if tower else "pd_stone")
                for u in _centers(f.length, bays):
                    _window(f, u, z0 + sp_h + fl_h * 0.35, max(1.1, bay_w - 0.55), fl_h * 0.62, -0.18, "pd_teal_glass" if tower else "pd_glass_dark", rng, dark=True, clear_back=not tower)

        if tower and not long_side:
            for sgn in (-1, 1):
                f.box(sgn * (f.length * 0.5 - 1.1), 0.12, h * 0.5, 2.2, 0.48, h + 0.4, "pd_champagne_stone")
        else:
            fin_step = 1.65 if tower else 2.65
            n_fins = max(6, int(round(f.length / fin_step)))
            z_start_fin = 0.0 if tower else fl_h
            fin_h = h - z_start_fin + 0.85
            if b.lod < 2 or not tower:
                for k in range(n_fins + 1):
                    u = (k / n_fins - 0.5) * (f.length - 0.4)
                    f.box(u, 0.22, z_start_fin + fin_h * 0.5, 0.16 if tower else 0.24, 0.68 if tower else 0.58, fin_h, "white")
            else:
                for k in range(0, n_fins + 1, 2):
                    u = (k / n_fins - 0.5) * (f.length - 0.4)
                    f.box(u, 0.22, z_start_fin + fin_h * 0.5, 0.24, 0.58, fin_h, "white")
        f.box(0.0, 0.18, h + 0.45, f.length + 0.3, 0.65, 0.88, "white")
    if tower:
        # Curved champagne-stone architectural corner wing + left rooftop open steel pergola (P02-13!)
        cr = min(4.8, min(w, d) * 0.26)
        b.cylinder((-w * 0.5 + cr * 0.35, -d * 0.5 + cr * 0.35, h * 0.5), cr, h + 0.4, "pd_champagne_stone", n=16 if b.lod < 2 else 10)
        for fl in range(1, n):
            b.cylinder((-w * 0.5 + cr * 0.35, -d * 0.5 + cr * 0.35, fl * fl_h + fl_h * 0.52), cr + 0.06, fl_h * 0.46, "pd_teal_glass", n=16 if b.lod < 2 else 10)
        if b.lod < 2:
            # Left (-X) rooftop open steel pergola framing terrace
            px0, px1 = -w * 0.46, -w * 0.08
            py0, py1 = -d * 0.36, d * 0.36
            pz_top = h + 2.85
            for cx_p in (px0, (px0 + px1) * 0.5, px1):
                for cy_p in (py0, 0.0, py1):
                    b.cylinder((cx_p, cy_p, h + 1.42), 0.12, 2.85, "steel", n=6)
            for cy_p in (py0, py1):
                b.box(((px0 + px1) * 0.5, cy_p, pz_top), (px1 - px0 + 0.6, 0.20, 0.24), "steel")
            n_pg = 6
            for pi_p in range(n_pg + 1):
                ux_p = px0 + (px1 - px0) * pi_p / n_pg
                b.box((ux_p, 0.0, pz_top + 0.12), (0.14, py1 - py0 + 0.6, 0.18), "steel")
    _downspouts(b, w, d, h)
    _roof(b, w, d, h, None, seed, "lab")
    try:
        import pidu_interiors
        pidu_interiors.build_classroom_lab_interior(b, "jiagong_tower" if tower else "jiagong", w, d, h, n, seed=seed)
    except ImportError:
        pass


def build(b, kind, w, d, h, floors, seed=0, entrance=True, courtyard=None):
    """Build one Pidu architectural wing in local metric coordinates."""
    _palette(b)
    if kind in ("teaching", "lab", "office"):
        _academic(b, kind, w, d, h, floors, seed, entrance, courtyard)
    elif kind == "library_wing":
        _library_wing(b, w, d, h, floors, seed)
    elif kind == "dewu":
        _dewu(b, w, d, h, floors, seed, entrance)
    elif kind == "admin":
        _admin(b, w, d, h, floors, seed, entrance)
    elif kind == "jiagong":
        _jiagong(b, w, d, h, floors, seed, entrance, tower=False)
    elif kind == "jiagong_tower":
        _jiagong(b, w, d, h, floors, seed, entrance, tower=True)
    elif kind == "curved_teaching":
        _curved_teaching(b, w, d, h, floors, seed, entrance)
    elif kind in ("dorm", "apartment"):
        _dorm(b, kind, w, d, h, floors, seed, entrance)
    elif kind == "canteen":
        _canteen(b, w, d, h, floors, seed, entrance)
    elif kind == "activity":
        _activity(b, w, d, h, floors, seed, entrance)
    elif kind == "training":
        _training(b, w, d, h, floors, seed, entrance)
    elif kind == "bridge":
        _bridge(b, w, d, h, floors)
    elif kind == "rotunda":
        _rotunda(b, w, d, h, floors)
    elif kind == "gym":
        _gym(b, w, d, h, floors)
    else:
        _service(b, w, d, h, floors, seed, entrance)
