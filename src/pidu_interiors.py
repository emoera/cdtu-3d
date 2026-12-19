"""Building interiors for CDTU Pidu Campus (中信大道二段1号) in local metric coordinates (+Z up, -Y front).

All geometry is self-contained, respects multi-LOD (`b.lod` in {0, 1, 2}), uses strictly
`pdi_*` module-prefixed materials (never mutating shared materials), and stays cleanly
inset inside exterior architectural envelopes to prevent z-fighting.

Public entry points:
  1. build_library_interior(b, w=62.0, d=44.0, h=46.0, floors=11)
  2. build_changhong_interior(b, w=38.0, d=38.0, h=17.5, floors=3)
  3. build_canteen_interior(b, w=80.0, d=46.0, h=14.2, floors=3)
  4. build_memorial_interior(b, w=36.0, d=28.0, h=8.8)
  5. build_classroom_lab_interior(b, kind, w, d, h, floors, seed=0)
  6. build_airdome_interior(b, w=72.0, d=38.0, apex=11.6)
  7. build_dorm_room_interior(b, w, d, h, floors, seed=0)
"""

from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

# ---------------------------------------------------------------------------
# Module-prefixed PBR material palette (`pdi_*` ONLY — never mutates shared)
# ---------------------------------------------------------------------------

_BASE_MATS = {
    # Stone, marble, terrazzo, floors
    "pdi_marble_cream": ("#ece5d7", 0.18, 0.0),
    "pdi_marble_vein": ("#dad1c0", 0.22, 0.0),
    "pdi_marble_dark": ("#3a3836", 0.20, 0.06),
    "pdi_travertine": ("#e3d6bf", 0.24, 0.0),
    "pdi_terrazzo": ("#cfc9bc", 0.28, 0.0),
    "pdi_tile_col": ("#dfd9cc", 0.26, 0.0),
    "pdi_stone_plinth": ("#5c5a56", 0.56, 0.0),
    "pdi_stone_light": ("#bdb7aa", 0.54, 0.0),
    "pdi_epoxy_lab": ("#63736c", 0.34, 0.0),
    "pdi_floor_class": ("#d5cec2", 0.42, 0.0),
    "pdi_carpet_dark": ("#2d2328", 0.92, 0.0),
    "pdi_carpet_aisle": ("#4c3840", 0.88, 0.0),
    "pdi_pvc_green": ("#2b8e58", 0.40, 0.0),
    "pdi_pvc_surround": ("#1b5c3d", 0.48, 0.0),
    "pdi_dome_sand": ("#d2c19e", 0.44, 0.0),
    "pdi_dome_concrete": ("#8a8c8e", 0.62, 0.0),
    "pdi_dome_blue_skirt": ("#1b3278", 0.56, 0.0),
    "pdi_court_line": ("#f5f6f1", 0.36, 0.0),
    "pdi_pingpong_blue": ("#1d4e89", 0.32, 0.0),
    # Wood, timber, acoustic panels
    "pdi_oak_warm": ("#bc8b57", 0.38, 0.0),
    "pdi_oak_light": ("#d2a978", 0.40, 0.0),
    "pdi_mahogany": ("#5c311e", 0.36, 0.0),
    "pdi_birch": ("#dcc298", 0.40, 0.0),
    "pdi_timber_dark": ("#3d2417", 0.50, 0.0),
    "pdi_stage_wood": ("#72492c", 0.34, 0.0),
    "pdi_acoustic_back": ("#1c1b1e", 0.90, 0.0),
    "pdi_acoustic_cloud": ("#ebe5d8", 0.66, 0.0),
    # Plaster, textiles, curtains
    "pdi_plaster_warm": ("#eee8db", 0.72, 0.0),
    "pdi_plaster_white": ("#f2f1ec", 0.68, 0.0),
    "pdi_crimson_velvet": ("#7a121a", 0.88, 0.0),
    "pdi_crimson_deep": ("#4b0c12", 0.90, 0.0),
    "pdi_curtain_green": ("#18422e", 0.84, 0.0),
    "pdi_dome_liner": ("#f2f4f1", 0.64, 0.0),
    "pdi_bed_sheet": ("#dde6f0", 0.82, 0.0),
    "pdi_quilt_blue": ("#4c77a8", 0.84, 0.0),
    "pdi_quilt_warm": ("#c98a5b", 0.84, 0.0),
    "pdi_parchment": ("#f2ead6", 0.74, 0.0),
    "pdi_museum_red": ("#6b1b19", 0.68, 0.0),
    # Metals, industrial, equipment
    "pdi_brass": ("#cca04c", 0.25, 0.86),
    "pdi_bronze": ("#61452e", 0.29, 0.80),
    "pdi_stainless": ("#c5cacf", 0.22, 0.88),
    "pdi_steel_dark": ("#30353a", 0.38, 0.70),
    "pdi_truss_black": ("#212428", 0.42, 0.64),
    "pdi_cnc_body": ("#d8dfe4", 0.34, 0.36),
    "pdi_cnc_blue": ("#245c96", 0.32, 0.30),
    "pdi_robot_orange": ("#e8681f", 0.30, 0.36),
    "pdi_safety_yellow": ("#e5b528", 0.38, 0.06),
    "pdi_greenboard": ("#1f4d39", 0.58, 0.0),
    # Canteen colorful chairs & signage accents
    "pdi_chair_coral": ("#d95c43", 0.44, 0.0),
    "pdi_chair_sky": ("#3b85b8", 0.44, 0.0),
    "pdi_chair_sage": ("#53966e", 0.44, 0.0),
    "pdi_chair_mustard": ("#dca334", 0.44, 0.0),
    "pdi_stall_crimson": ("#a62120", 0.44, 0.04),
    "pdi_stall_amber": ("#c87928", 0.46, 0.04),
    "pdi_stall_jade": ("#256e57", 0.46, 0.04),
    "pdi_stall_navy": ("#24497a", 0.46, 0.04),
    "pdi_canteen_screen": ("#6e352a", 0.46, 0.45),
    "pdi_booth_teal": ("#2e6570", 0.78, 0.0),
    "pdi_cushion_beige": ("#e6dfd0", 0.80, 0.0),
    "pdi_plenum_charcoal": ("#24272b", 0.84, 0.0),
    # Book spines
    "pdi_book_0": ("#8f2b2b", 0.70, 0.0),
    "pdi_book_1": ("#24406e", 0.70, 0.0),
    "pdi_book_2": ("#c49138", 0.70, 0.0),
    "pdi_book_3": ("#2e6142", 0.70, 0.0),
    "pdi_book_4": ("#61253c", 0.70, 0.0),
    "pdi_book_5": ("#d2c8b2", 0.70, 0.0),
    'pdi_honey_oak': ('#c48b45', 0.38, 0.0),
    'pdi_maple_panel': ('#d4be8a', 0.4, 0.0),
    'pdi_acoustic_offwhite': ('#ecebe6', 0.7, 0.0),
    'pdi_pillow_white': ('#f7f5ef', 0.88, 0.0),
    'pdi_stack_grey': ('#858b92', 0.4, 0.42),
    'pdi_seat_blue': ('#3a66b8', 0.8, 0.0),
    'pdi_cobalt_cab': ('#346ce0', 0.34, 0.32),
    'pdi_duct_beige': ('#c4c09e', 0.46, 0.28),
    'pdi_sofa_grey': ('#7d8287', 0.86, 0.0),
    'pdi_hydrant_red': ('#c81e24', 0.36, 0.25),
    'pdi_cnc_green': ('#1e7a52', 0.32, 0.28),
    'pdi_epoxy_bay': ('#2a7c56', 0.28, 0.0),
    'pdi_tool_red': ('#b82924', 0.36, 0.34),
    'pdi_ink_muted': ('#6a6258', 0.72, 0.0),
}

_GLASS_MATS = {
    # (hex, rough, metal, alpha, transmission)
    "pdi_glass_clear": ("#d8eaf0", 0.07, 0.04, 0.25, 0.80),
    "pdi_skylight_glass": ("#e8f4fa", 0.09, 0.02, 0.20, 0.86),
    "pdi_net_mesh": ("#2b3034", 0.72, 0.0, 0.50, 0.45),
    'pdi_curtain_sheer': ('#f3efe6', 0.86, 0.0, 0.68, 0.3),
}

_EMIT_MATS = {
    # (hex, rough, strength_hq, strength_web)
    "pdi_lamp_warm": ("#ffe0a3", 0.25, 16.0, 1.8),
    "pdi_led_white": ("#f5f9ff", 0.22, 11.0, 1.6),
    "pdi_cove_warm": ("#ffe5b8", 0.30, 6.5, 1.4),
    "pdi_menu_glow": ("#fff4da", 0.26, 6.0, 1.4),
    "pdi_stage_led": ("#2c6ab5", 0.24, 4.2, 1.3),
    "pdi_smart_screen": ("#d4eaf8", 0.22, 2.8, 1.2),
    "pdi_spot_beam": ("#fff5dc", 0.18, 28.0, 2.0),
    "pdi_exit_green": ("#2ae072", 0.26, 5.5, 1.4),
    "pdi_dome_uplight": ("#fff8ec", 0.20, 18.0, 1.8),
    'pdi_laptop_screen': ('#162842', 0.22, 1.35, 1.0),
    'pdi_led_gold_accent': ('#e0b252', 0.24, 2.4, 1.2),
    'pdi_led_cyan': ('#2874cc', 0.24, 2.1, 1.1),
}

_BOOK_MATS = ("pdi_book_0", "pdi_book_1", "pdi_book_2", "pdi_book_3", "pdi_book_4", "pdi_book_5")
_CHAIR_MATS = ("pdi_chair_coral", "pdi_chair_sky", "pdi_chair_sage", "pdi_chair_mustard")
_STALL_MATS = ("pdi_stall_crimson", "pdi_stall_amber", "pdi_stall_jade", "pdi_stall_navy")


def _palette(b):
    """Register all pdi_* materials safely without mutating any shared material."""
    for name, (hexcol, rough, metal) in _BASE_MATS.items():
        b.define(name, hexcol, rough, metal)

    for name, (hexcol, rough, metal, alpha, trans) in _GLASS_MATS.items():
        m = b.define(name, hexcol, rough, metal)
        if m is not None:
            m.diffuse_color = (*m.diffuse_color[:3], alpha)
            if getattr(m, "node_tree", None):
                p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if p:
                    if "Alpha" in p.inputs:
                        p.inputs["Alpha"].default_value = alpha
                    if "Transmission Weight" in p.inputs and b.lod < 2:
                        p.inputs["Transmission Weight"].default_value = trans
                    if "IOR" in p.inputs:
                        p.inputs["IOR"].default_value = 1.50

    for name, (hexcol, rough, s_hq, s_web) in _EMIT_MATS.items():
        m = b.define(name, hexcol, rough, 0.0)
        if m is not None and getattr(m, "node_tree", None):
            p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if p and "Emission Color" in p.inputs:
                p.inputs["Emission Color"].default_value = m.diffuse_color
                p.inputs["Emission Strength"].default_value = s_web if b.lod >= 2 else s_hq


# ---------------------------------------------------------------------------
# Low-level geometric helpers (compatible with both Kit and pidu_sports._Frame)
# ---------------------------------------------------------------------------

def _box(b, center, size, mat, rot=0.0):
    if min(abs(size[0]), abs(size[1]), abs(size[2])) <= 1e-4:
        return
    b.box(center, size, mat, rot)


def _quad(b, x, y, w, d, z, mat):
    hw, hd = abs(w) * 0.5, abs(d) * 0.5
    if hw <= 1e-4 or hd <= 1e-4:
        return
    b.face([(x - hw, y - hd, z), (x + hw, y - hd, z), (x + hw, y + hd, z), (x - hw, y + hd, z)], mat)


def _line_xy(b, x0, y0, x1, y1, z, width, mat):
    dx, dy = x1 - x0, y1 - y0
    ln = hypot(dx, dy)
    if ln <= 1e-4 or width <= 1e-4:
        return
    hw = width * 0.5 / ln
    nx, ny = dy * hw, -dx * hw
    b.face(
        [(x0 + nx, y0 + ny, z), (x1 + nx, y1 + ny, z), (x1 - nx, y1 - ny, z), (x0 - nx, y0 - ny, z)],
        mat,
    )


def _uv_sphere(b, center, radii, mat, n=10, rings=6):
    """Kit + _Frame compatible UV sphere using b.mesh() directly."""
    cx, cy, cz = center
    rx, ry, rz = (radii, radii, radii) if isinstance(radii, (int, float)) else radii
    n = max(6, int(n))
    rings = max(4, int(rings))
    verts = [(cx, cy, cz - rz)]
    faces = []
    for j in range(1, rings):
        v = pi * (j / rings - 0.5)
        cv, sv = cos(v), sin(v)
        for i in range(n):
            u = tau * i / n
            verts.append((cx + rx * cos(u) * cv, cy + ry * sin(u) * cv, cz + rz * sv))
            last = (j - 1) * n + 1
            k = last + i
            m = last + (i + 1) % n
            faces.append((0, m, k) if j == 1 else (k - n, m - n, m, k))
            if j == rings - 1:
                faces.append((k, m, last + n))
    verts.append((cx, cy, cz + rz))
    b.mesh(verts, faces, mat)


def _ring_slab(b, cx, cy, ow, od, iw, id_, z0, z1, mat, vx=None, vy=None):
    """Rectangular floor/ceiling slab centered at (cx, cy) with a void centered at (vx, vy)."""
    h = z1 - z0
    if h <= 1e-4:
        return
    zc = (z0 + z1) * 0.5
    vx = cx if vx is None else vx
    vy = cy if vy is None else vy
    ox0, ox1 = cx - ow * 0.5, cx + ow * 0.5
    oy0, oy1 = cy - od * 0.5, cy + od * 0.5
    ix0 = max(ox0 + 0.6, vx - iw * 0.5)
    ix1 = min(ox1 - 0.6, vx + iw * 0.5)
    iy0 = max(oy0 + 0.6, vy - id_ * 0.5)
    iy1 = min(oy1 - 0.6, vy + id_ * 0.5)
    if ix1 - ix0 <= 0.4 or iy1 - iy0 <= 0.4:
        _box(b, (cx, cy, zc), (ow, od, h), mat)
        return
    # Left (-X) & right (+X) full-depth strips
    if ix0 > ox0 + 1e-3:
        _box(b, ((ox0 + ix0) * 0.5, cy, zc), (ix0 - ox0, od, h), mat)
    if ox1 > ix1 + 1e-3:
        _box(b, ((ix1 + ox1) * 0.5, cy, zc), (ox1 - ix1, od, h), mat)
    # Front (-Y) & rear (+Y) strips between ix0 and ix1
    if iy0 > oy0 + 1e-3:
        _box(b, ((ix0 + ix1) * 0.5, (oy0 + iy0) * 0.5, zc), (ix1 - ix0, iy0 - oy0, h), mat)
    if oy1 > iy1 + 1e-3:
        _box(b, ((ix0 + ix1) * 0.5, (iy1 + oy1) * 0.5, zc), (ix1 - ix0, oy1 - iy1, h), mat)


def _bookshelf(b, cx, cy, z0, length, depth, height, rot, rng):
    """Multi-tier tall neoclassical mahogany bookshelf populated with varied book blocks."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    # Outer frame & back panel
    _box(b, pt(0.0, 0.0, 0.06), (length, depth, 0.12), "pdi_mahogany", rot)
    _box(b, pt(0.0, 0.0, height - 0.06), (length + 0.06, depth + 0.06, 0.12), "pdi_mahogany", rot)
    _box(b, pt(0.0, 0.0, height * 0.5), (length - 0.08, 0.04, height - 0.12), "pdi_mahogany", rot)
    for su in (-0.5, 0.5):
        _box(b, pt(su * (length - 0.06), 0.0, height * 0.5), (0.06, depth, height - 0.12), "pdi_mahogany", rot)

    # Low perimeter cases are visible over the tables from the reading camera.
    # They have three usable tiers and an aisle-facing side at local +Y.
    if height <= 1.34:
        from pidu_reading_detail import book_row
        for t in range(3):
            base = .12 + t * (height-.24) / 3
            if t:
                _box(b, pt(0, 0, base), (length-.08, depth-.02, .032), "pdi_oak_warm", rot)

            def point(u, v, h):
                return pt(u, v, base+.017+h)

            book_row(b, point, length-.15, depth, .32,
                     round(cx*10000 + cy*100) + t, faces=(1,))
        return

    tiers = 5 if b.lod == 0 else (4 if b.lod == 1 else 3)
    usable_h = height - 0.24
    tier_h = usable_h / tiers
    for t in range(tiers):
        zt = 0.12 + t * tier_h
        if t > 0:
            _box(b, pt(0.0, 0.0, zt), (length - 0.08, depth - 0.02, 0.032), "pdi_oak_warm", rot)
        if b.lod == 2:
            # Lightweight continuous book block per tier
            mat = _BOOK_MATS[(t + rng.randrange(len(_BOOK_MATS))) % len(_BOOK_MATS)]
            _box(b, pt(0.0, 0.0, zt + tier_h * 0.44), (length - 0.18, depth * 0.72, tier_h * 0.70), mat, rot)
        else:
            # Varied book groups on both sides of double-sided rack
            bays = max(3, int(round(length / (0.48 if b.lod == 0 else 0.78))))
            step = (length - 0.18) / bays
            for k in range(bays):
                if rng.random() < 0.08:
                    continue  # authentic natural book gap
                u = (k + 0.5) * step - (length - 0.18) * 0.5
                bh = tier_h * rng.uniform(0.56, 0.80)
                bw = step * rng.uniform(0.76, 0.96)
                for side in (-1.0, 1.0):
                    mat = _BOOK_MATS[rng.randrange(len(_BOOK_MATS))]
                    _box(b, pt(u, side * (depth * 0.26), zt + 0.02 + bh * 0.5), (bw, depth * 0.36, bh), mat, rot)


def _reading_table(b, cx, cy, z0, length, width, rot=0.0):
    """Library wooden reading table with brass reading lamps & wooden chairs."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    th = 0.76
    _box(b, pt(0.0, 0.0, th), (length, width, 0.055), "pdi_oak_warm", rot)
    # Center wooden cable/privacy divider spine
    _box(b, pt(0.0, 0.0, th + 0.14), (length - 0.16, 0.045, 0.24), "pdi_mahogany", rot)
    # Table legs
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            _box(b, pt(su * (length * 0.44), sv * (width * 0.40), th * 0.5), (0.065, 0.065, th - 0.03), "pdi_mahogany", rot)

    # Warm brass banker/reading lamps along center spine
    n_lamps = max(2, int(round(length / 1.45))) if b.lod == 0 else (2 if b.lod == 1 else 1)
    for i in range(n_lamps):
        u = ((i + 0.5) / n_lamps - 0.5) * (length - 0.5)
        b.cylinder(pt(u, 0.0, th + 0.28), 0.065, 0.03, "pdi_brass", n=8 if b.lod == 0 else 6)
        b.cylinder(pt(u, 0.0, th + 0.44), 0.018, 0.30, "pdi_brass", n=6)
        _box(b, pt(u, 0.0, th + 0.60), (0.28, 0.14, 0.09), "pdi_brass", rot)
        _box(b, pt(u, 0.0, th + 0.55), (0.24, 0.10, 0.03), "pdi_lamp_warm", rot)

    # Chairs on both sides
    if b.lod < 2:
        n_seats = max(2, int(round(length / 0.85))) if b.lod == 0 else max(2, int(round(length / 1.15)))
        for side in (-1.0, 1.0):
            for i in range(n_seats):
                u = ((i + 0.5) / n_seats - 0.5) * (length - 0.35)
                v = side * (width * 0.5 + 0.28)
                _box(b, pt(u, v, 0.45), (0.44, 0.42, 0.045), "pdi_oak_light", rot)
                _box(b, pt(u, v + side * 0.19, 0.68), (0.44, 0.04, 0.42), "pdi_mahogany", rot)
                if b.lod == 0:
                    for lx in (-0.18, 0.18):
                        for ly in (-0.17, 0.17):
                            _box(b, pt(u + lx, v + ly, 0.22), (0.035, 0.035, 0.44), "pdi_steel_dark", rot)
                else:
                    _box(b, pt(u, v, 0.22), (0.34, 0.32, 0.44), "pdi_steel_dark", rot)


def _balustrade_run(b, p0, p1, z0, h=1.08):
    """Neoclassical bronze handrail & clear glass balustrade between p0 and p1."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    ln = hypot(dx, dy)
    if ln < 0.2:
        return
    ang = atan2(dy, dx)
    mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    # Low stone curb & bronze top rail
    _box(b, (mx, my, z0 + 0.06), (ln, 0.14, 0.12), "pdi_stone_light", ang)
    _box(b, (mx, my, z0 + h), (ln + 0.04, 0.07, 0.055), "pdi_brass", ang)
    # Clear tempered glass panel
    _box(b, (mx, my, z0 + 0.12 + (h - 0.16) * 0.5), (ln - 0.04, 0.022, h - 0.16), "pdi_glass_clear", ang)
    # Bronze balusters/stanchions
    if b.lod < 2:
        step = 1.6 if b.lod == 0 else 2.6
        n = max(2, int(round(ln / step)))
        for i in range(n + 1):
            t = i / n
            px, py = x0 + dx * t, y0 + dy * t
            _box(b, (px, py, z0 + h * 0.5), (0.055, 0.055, h), "pdi_brass", ang)


# ---------------------------------------------------------------------------
# 1. Library Multi-Story Sunlit Neoclassical Atrium (515578724)
# ---------------------------------------------------------------------------

def build_library_interior(b, w=62.0, d=44.0, h=46.0, floors=11):
    """Sunlit 3-story neoclassical Library atrium (515578724): marble foyer, curved circulation desk,
    ceremonial stair to 2F, galleries with bronze and glass balustrades, reading tables with brass
    lamps, and coffered skylight. An inferred rear stair connects the library galleries to 7F."""
    from interior_links import library_links, library_slab
    from pidu_library import tower_widths
    _palette(b)
    rng = Random(515578724)
    lod = min(2, max(0, int(b.lod)))

    # Match exterior floor heights from pidu_landmarks.library()
    podium_h = min(34.2, h * 0.75)
    n_ext = max(3, min(9, int(floors) - 2 if floors >= 5 else int(floors)))
    fl_h = (podium_h - 1.10) / n_ext  # ~3.68 m
    z1 = 1.12
    z2 = z1 + fl_h
    z3 = z1 + 2.0 * fl_h
    # Crown 3-story sunlit atrium cleanly below 4F floor slab (z4 = 1.10 + 3*fl_h = 12.13 m)
    z_ceil = z1 + 2.95 * fl_h  # ~11.97 m coffered atrium skylight ceiling

    iw = max(14.0, w - 3.6)
    id_ = max(14.0, d - 3.6)
    void_w = iw * 0.48
    void_d = id_ * 0.50

    # P03 locates the library on 2F–7F. Only cut the inferred rear stair
    # in this wing, where there is an unoccupied stack of identical bays.
    link = (w, d, floors) == (62.0, 44.0, 11)
    levels = [z2,z3]

    def gallery(width, depth, sw, sd, bottom, top, material, opening):
        if link and opening:
            library_slab(b,width,depth,sw,sd,bottom,top,material)
        else:
            _ring_slab(b,0,0,width,depth,sw,sd,bottom,top,material)

    # --- 1F Marble-tiled foyer floor with dark-granite inlaid carpet borders ---
    _box(b, (0.0, 0.0, z1 - 0.08), (iw, id_, 0.16), "pdi_marble_cream")
    # Decorative geometric marble inlay grid & center medallion
    _quad(b, 0.0, 0.0, void_w + 1.2, void_d + 1.2, z1 + 0.005, "pdi_marble_dark")
    _quad(b, 0.0, 0.0, void_w + 0.3, void_d + 0.3, z1 + 0.009, "pdi_marble_cream")
    _quad(b, 0.0, -id_ * 0.25, 4.4, id_ * 0.48, z1 + 0.007, "pdi_marble_vein")
    if lod < 2:
        b.cylinder((0.0, -3.2, z1 + 0.011), 2.35, 0.008, "pdi_marble_dark", n=24 if lod == 0 else 14)
        b.cylinder((0.0, -3.2, z1 + 0.014), 1.95, 0.008, "pdi_marble_cream", n=24 if lod == 0 else 14)
        b.cylinder((0.0, -3.2, z1 + 0.017), 0.75, 0.008, "pdi_brass", n=20 if lod == 0 else 12)
        # Marble tile scoring strips
        if lod == 0:
            for xi in range(-6, 7):
                ux = xi * (iw / 13.0)
                _line_xy(b, ux, -id_ * 0.49, ux, id_ * 0.49, z1 + 0.003, 0.03, "pdi_marble_vein")
            for yi in range(-4, 5):
                uy = yi * (id_ / 9.0)
                _line_xy(b, -iw * 0.49, uy, iw * 0.49, uy, z1 + 0.003, 0.03, "pdi_marble_vein")

    # --- Perimeter classical interior plaster walls & wainscoting (inset inside exterior shell) ---
    wall_h = z_ceil - z1
    wall_zc = z1 + wall_h * 0.5
    # Rear (+Y) and side (-X, +X) interior walls with classical pilaster rhythm
    _box(b, (0.0, id_ * 0.5, wall_zc), (iw, 0.28, wall_h), "pdi_plaster_warm")
    for sx in (-1.0, 1.0):
        _box(b, (sx * iw * 0.5, 0.0, wall_zc), (0.28, id_, wall_h), "pdi_plaster_warm")
        # Wainscoting & dado cornice on 1F
        _box(b, (sx * (iw * 0.5 - 0.16), 0.0, z1 + 0.60), (0.08, id_ - 0.4, 1.20), "pdi_mahogany")
    # Front (-Y) interior surround leaving wide grand glazed portico opening clear in center
    open_w = min(iw * 0.44, 20.0)
    side_fw = (iw - open_w) * 0.5
    for sx in (-1.0, 1.0):
        _box(b, (sx * (open_w * 0.5 + side_fw * 0.5), -id_ * 0.5, wall_zc), (side_fw, 0.28, wall_h), "pdi_plaster_warm")
    # Glazed lobby transom beam over entry
    _box(b, (0.0, -id_ * 0.5, z2 + 0.45), (open_w, 0.34, 0.90), "pdi_stone_light")
    _box(b, (0.0, -id_ * 0.5, z3 + (z_ceil - z3) * 0.5), (open_w, 0.26, z_ceil - z3), "pdi_plaster_warm")

    # --- 2F & 3F Mezzanine Balconies wrapping the central atrium void ---
    for zf in (z2, z3):
        gallery(iw,id_,void_w,void_d,zf-.24,zf,"pdi_marble_cream",zf == z3)
        # Classical projecting stone fascia & warm cove light under each balcony edge
        for sy in (-1.0, 1.0):
            _box(b, (0.0, sy * (void_d * 0.5 + 0.08), zf - 0.12), (void_w + 0.5, 0.28, 0.32), "pdi_stone_light")
            _box(b, (0.0, sy * (void_d * 0.5 + 0.18), zf - 0.29), (void_w - 0.4, 0.10, 0.04), "pdi_cove_warm")
        for sx in (-1.0, 1.0):
            _box(b, (sx * (void_w * 0.5 + 0.08), 0.0, zf - 0.12), (0.28, void_d + 0.5, 0.32), "pdi_stone_light")
            _box(b, (sx * (void_w * 0.5 + 0.18), 0.0, zf - 0.29), (0.10, void_d - 0.4, 0.04), "pdi_cove_warm")

        # Bronze & glass balustrades around the atrium opening (leave +Y stair opening on 2F)
        hv_w, hv_d = void_w * 0.5 + 0.08, void_d * 0.5 + 0.08
        _balustrade_run(b, (-hv_w, -hv_d), (hv_w, -hv_d), zf)
        _balustrade_run(b, (-hv_w, -hv_d), (-hv_w, hv_d), zf)
        _balustrade_run(b, (hv_w, -hv_d), (hv_w, hv_d), zf)
        if zf == z2:
            # Leave openings on +Y balcony for the twin upper flights of the ceremonial grand stair
            _balustrade_run(b, (-hv_w, hv_d), (-7.0, hv_d), zf)
            _balustrade_run(b, (-5.6, hv_d), (5.6, hv_d), zf)
            _balustrade_run(b, (7.0, hv_d), (hv_w, hv_d), zf)
        else:
            _balustrade_run(b, (-hv_w, hv_d), (hv_w, hv_d), zf)

    # --- Neoclassical Colonnade Columns rising 1F..3F around atrium void ---
    col_n_x = 5 if lod < 2 else 3
    col_n_y = 4 if lod < 2 else 3
    col_segs = 14 if lod == 0 else (10 if lod == 1 else 6)
    cx_ring = void_w * 0.5 + 0.85
    cy_ring = void_d * 0.5 + 0.85
    col_pts = []
    for i in range(col_n_x):
        ux = (i / (col_n_x - 1) - 0.5) * (cx_ring * 2.0)
        col_pts.append((ux, -cy_ring))
        col_pts.append((ux, cy_ring))
    for j in range(1, col_n_y - 1):
        uy = (j / (col_n_y - 1) - 0.5) * (cy_ring * 2.0)
        col_pts.append((-cx_ring, uy))
        col_pts.append((cx_ring, uy))

    for px, py in col_pts:
        # Base plinth + shaft + Corinthian-inspired stepped capital
        _box(b, (px, py, z1 + 0.30), (0.86, 0.86, 0.60), "pdi_marble_dark")
        _box(b, (px, py, z1 + 0.72), (0.76, 0.76, 0.24), "pdi_stone_light")
        b.cylinder((px, py, z1 + 0.84 + (wall_h - 1.44) * 0.5), 0.32, wall_h - 1.44, "pdi_plaster_warm", n=col_segs)
        _box(b, (px, py, z_ceil - 0.42), (0.88, 0.88, 0.36), "pdi_stone_light")
        _box(b, (px, py, z_ceil - 0.16), (1.02, 1.02, 0.18), "pdi_brass")

    # --- Curved Circulation / Service Desk on 1F foyer (centered near -Y approach) ---
    desk_cy = -6.8
    desk_r = 4.6
    desk_segs = 12 if lod == 0 else (8 if lod == 1 else 5)
    for k in range(desk_segs):
        a0 = -pi * 0.78 + (pi * 0.56) * (k / desk_segs)
        a1 = -pi * 0.78 + (pi * 0.56) * ((k + 1) / desk_segs)
        am = (a0 + a1) * 0.5
        seg_len = desk_r * (a1 - a0) + 0.06
        dx, dy = desk_r * cos(am), desk_cy + desk_r * sin(am)
        ang = am + pi * 0.5
        # Wood counter body, marble transaction top, warm glowing under-counter cove strip
        _box(b, (dx, dy, z1 + 0.50), (seg_len, 0.92, 0.96), "pdi_mahogany", ang)
        _box(b, (dx, dy, z1 + 1.02), (seg_len + 0.05, 1.08, 0.08), "pdi_marble_cream", ang)
        _box(b, (dx + 0.48 * cos(am), dy + 0.48 * sin(am), z1 + 0.88), (seg_len - 0.04, 0.05, 0.06), "pdi_cove_warm", ang)
        if lod < 2 and k % 2 == 1:
            # Staff computer monitors on desk
            mx, my = (desk_r - 0.18) * cos(am), desk_cy + (desk_r - 0.18) * sin(am)
            _box(b, (mx, my, z1 + 1.24), (0.48, 0.05, 0.30), "pdi_steel_dark", ang)
            _box(b, (mx, my, z1 + 1.24), (0.42, 0.06, 0.24), "pdi_smart_screen", ang)

    # --- Ceremonial Central Grand Staircase (1F -> Mid-Landing -> Twin Symmetrical Flights to 2F) ---
    st_y0 = 1.6
    st_y1 = void_d * 0.5 - 3.6
    z_mid = z1 + fl_h * 0.50
    n_low = 12
    run_low = max(2.4, st_y1 - st_y0)
    step_d = run_low / n_low
    step_h = (z_mid - z1) / n_low
    stair_w = 4.4
    for i in range(n_low):
        sy = st_y0 + (i + 0.5) * step_d
        sz = z1 + (i + 1) * step_h
        _box(b, (0.0, sy, z1 + (sz - z1) * 0.5), (stair_w, step_d + 0.02, sz - z1), "pdi_marble_cream")
        if lod == 0:
            _box(b, (0.0, sy - step_d * 0.48, sz - 0.015), (stair_w - 0.12, 0.04, 0.025), "pdi_brass")
    # Sloped marble stringers & bronze handrails on lower flight
    for sx in (-1.0, 1.0):
        b.rod((sx * (stair_w * 0.5 + 0.08), st_y0, z1 + 0.96), (sx * (stair_w * 0.5 + 0.08), st_y1, z_mid + 0.96), 0.045, "pdi_brass", n=8 if lod < 2 else 5)
        b.rod((sx * (stair_w * 0.5 + 0.08), st_y0, z1 + 0.25), (sx * (stair_w * 0.5 + 0.08), st_y1, z_mid + 0.25), 0.09, "pdi_stone_light", n=6)
    # Grand mid-landing platform
    land_d = 2.8
    land_y = st_y1 + land_d * 0.5
    _box(b, (0.0, land_y, z_mid - 0.14), (stair_w + 3.2, land_d, 0.28), "pdi_marble_cream")
    _box(b, (0.0, land_y, z1 + (z_mid - z1) * 0.5), (stair_w + 1.8, land_d - 0.6, z_mid - z1 - 0.2), "pdi_plaster_warm")
    _balustrade_run(b, (-stair_w * 0.5 - 1.5, st_y1 + land_d - 0.08), (stair_w * 0.5 + 1.5, st_y1 + land_d - 0.08), z_mid)
    # Twin symmetrical upper flights splitting left (-X) and right (+X) then up to 2F balcony
    n_hi = 10
    for sx in (-1.0, 1.0):
        ux0 = sx * (stair_w * 0.5 + 0.8)
        ux1 = sx * 5.6
        dx_s = (ux1 - ux0) / n_hi
        dh_s = (z2 - z_mid) / n_hi
        for i in range(n_hi):
            px = ux0 + (i + 0.5) * dx_s
            pz = z_mid + (i + 1) * dh_s
            _box(b, (px, land_y + 0.2, pz - 0.12), (abs(dx_s) + 0.04, 2.2, 0.24), "pdi_marble_cream")
        b.rod((ux0, land_y - 0.85, z_mid + 0.96), (ux1, land_y - 0.85, z2 + 0.96), 0.042, "pdi_brass", n=8 if lod < 2 else 5)
        b.rod((ux0, land_y + 1.25, z_mid + 0.96), (ux1, land_y + 1.25, z2 + 0.96), 0.042, "pdi_brass", n=8 if lod < 2 else 5)

        # 1.40 m wide return landings lead into the openings in the 2F railing.
        lip = land_y - .9
        back = void_d * .5
        _box(b, (sx*6.3, (lip + back) * .5, z2 - .12),
             (1.4, back - lip, .24), "pdi_marble_cream")
        _balustrade_run(b, (ux1, lip), (sx*7.0, lip), z2)
        _balustrade_run(b, (sx*7.0, lip), (sx*7.0, back+.08), z2)
        _balustrade_run(b, (ux1, land_y + 1.3), (ux1, back+.08), z2)

    # The photograph fixes the furniture, not the floor or wing.
    from pidu_reading_detail import reading_bay
    photo_bay = (iw - void_w) * .5 > 14.5 and id_ >= 39.0
    if photo_bay:
        reading_bay(b, iw * .38, z2, z3 - .24)

    # --- Gallery shelves and tables outside the photographed reading bay ---
    wing_w = (iw - void_w) * 0.5
    for fl_idx, zf in enumerate((z1, z2, z3)):
        if lod == 2 and fl_idx == 2:
            # Keep LOD 2 lightweight: populate 1F & 2F shelves/tables, skip redundant 3F micro-furniture
            continue
        # Left (-X) and right (+X) gallery wings: alternating bookshelves and sunlit reading tables
        n_rows = 5 if lod == 0 else (4 if lod == 1 else 2)
        for sx in (-1.0, 1.0):
            observed = photo_bay and sx > 0 and fl_idx == 1
            # Perimeter tall wall bookshelves along outer ±X walls
            shelf_x = sx * (iw * 0.5 - 0.65)
            shelf_count = 6 if observed else n_rows
            for r in range(shelf_count):
                uy = ((r + .5) / shelf_count - .5) * (id_ - 4)
                length = min(3.4, (id_-5) / shelf_count - .35)
                _bookshelf(b, shelf_x, uy, zf, length, .58,
                           1.32 if observed else min(2.65, fl_h-.7), pi * .5, rng)
            if observed:
                continue
            # Mid-wing double-sided bookshelves & reading tables
            inner_x = sx * (void_w * 0.5 + wing_w * 0.42)
            for r in range(n_rows):
                uy = ((r + 0.5) / n_rows - 0.5) * (id_ - 5.0)
                if (r + fl_idx) % 2 == 0:
                    _reading_table(b, inner_x, uy, zf, min(3.6, wing_w * 0.55), 1.32, rot=0.0)
                else:
                    _bookshelf(b, inner_x, uy, zf, min(3.4, wing_w * 0.52), 0.64, min(2.35, fl_h - 0.9), 0.0, rng)
        # Rear (+Y) gallery reading tables on 2F & 3F overlooking the atrium
        if fl_idx >= 1:
            ry = (void_d * 0.5 + id_ * 0.5) * 0.5
            for tx in (-void_w * 0.30, 0.0, void_w * 0.30):
                _reading_table(b, tx, ry, zf, 3.8, 1.35, rot=0.0)

    # --- Coffered Classical Skylight Ceiling & Bronze Chandeliers ---
    # Keep the perimeter ceiling below the occupied fourth floor slab.
    cap = 1.14 + 3*fl_h - .12 if link else z_ceil + .35
    gallery(iw,id_,void_w-.8,void_d-.8,z_ceil,cap,"pdi_plaster_warm",True)
    # Recessed coffered beam grid across the skylight opening
    sky_w, sky_d = void_w - 0.8, void_d - 0.8
    nx_cof = 6 if lod == 0 else (4 if lod == 1 else 3)
    ny_cof = 4 if lod == 0 else (3 if lod == 1 else 2)
    for i in range(nx_cof + 1):
        ux = (i / nx_cof - 0.5) * sky_w
        _box(b, (ux, 0.0, z_ceil + 0.22), (0.34, sky_d + 0.4, 0.52), "pdi_stone_light")
        if lod < 2:
            _box(b, (ux, 0.0, z_ceil - 0.05), (0.14, sky_d + 0.2, 0.06), "pdi_brass")
    for j in range(ny_cof + 1):
        uy = (j / ny_cof - 0.5) * sky_d
        _box(b, (0.0, uy, z_ceil + 0.22), (sky_w + 0.4, 0.34, 0.52), "pdi_stone_light")
        if lod < 2:
            _box(b, (0.0, uy, z_ceil - 0.05), (sky_w + 0.2, 0.14, 0.06), "pdi_brass")
    # Translucent skylight glazing deck crowning the coffers
    _quad(b, 0.0, 0.0, sky_w + 0.4, sky_d + 0.4, z_ceil + 0.52, "pdi_skylight_glass")

    # Suspended neoclassical bronze ring chandeliers hanging into the sunlit atrium
    if lod < 2:
        ch_positions = ((-void_w * 0.24, -1.5), (0.0, -1.5), (void_w * 0.24, -1.5)) if lod == 0 else ((0.0, -1.5),)
        for ch_x, ch_y in ch_positions:
            z_ring = z_ceil - 2.35
            b.rod((ch_x, ch_y, z_ceil + 0.15), (ch_x, ch_y, z_ring + 0.12), 0.03, "pdi_brass", n=6)
            segs_c = 16 if lod == 0 else 10
            rad_c = 1.45
            for k in range(segs_c):
                a0, a1 = tau * k / segs_c, tau * (k + 1) / segs_c
                p0 = (ch_x + rad_c * cos(a0), ch_y + rad_c * sin(a0), z_ring)
                p1 = (ch_x + rad_c * cos(a1), ch_y + rad_c * sin(a1), z_ring)
                b.rod(p0, p1, 0.055, "pdi_bronze", n=6)
                if k % 2 == 0:
                    _uv_sphere(b, (p0[0], p0[1], z_ring + 0.14), 0.095, "pdi_lamp_warm", n=8, rings=5)

    # The six reading bays are between the two broad stone stair towers.
    cw_front = 2 * tower_widths(w)[1]
    # Recessed diffusers are switched in pairs of bays during the day.
    diffuser = b.define("pdi_library_diffuser", "#f3f0e1", .38, 0.)
    if getattr(diffuser, "node_tree", None):
        p = next(n for n in diffuser.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Emission Color"].default_value = diffuser.diffuse_color
        p.inputs["Emission Strength"].default_value = 1.6 if lod < 2 else .33

    def fixture(x, y, height, on, angle=0.):
        if lod == 2:
            # The ceiling closes each recess. Only its visible face is needed.
            hw, hd = ((.60, .085) if angle == 0 else (.085, .60))
            b.face([(x+dx, y+dy, height-.035) for dx,dy in
                    ((-hw,-hd),(-hw,hd),(hw,hd),(hw,-hd))],
                   "pdi_library_diffuser" if on else "pdi_plaster_white")
            return
        _box(b, (x, y, height-.05), (1.32, .26, .095), "pdi_stone_light", angle)
        _box(b, (x, y, height-.10), (1.20, .17, .016),
             "pdi_library_diffuser" if on else "pdi_plaster_white", angle)

    circuits = Random(515578724)
    up_iw = max(14.0, w - 2.6)
    up_id = max(14.0, d - 2.6)
    shaft_w = min(void_w + 1.2, up_iw - 8.0)
    shaft_d = min(void_d + 1.2, up_id - 8.0)
    upper_fls = list(range(3, n_ext))
    for fl in upper_fls:
        zf = 1.10 + fl * fl_h + 0.04
        zc = zf + fl_h - 0.28
        if zc > podium_h - 0.10:
            break
        # Perimeter reading gallery floor & ceiling ring slabs (zero obstruction over central skylight!)
        gallery(up_iw,up_id,shaft_w,shaft_d,zf-.12,zf,"pdi_marble_cream",fl <= 6)
        gallery(up_iw,up_id,shaft_w,shaft_d,zc,zc+.10,"pdi_plaster_warm",fl < 6)
        # Take the edge of the gallery slab out to the deep stone reveals.
        # This also closes the perimeter at the full-height corner lights.
        for s in (-1, 1):
            _box(b, (0., s*(up_id/2+.30), zf-.09), (up_iw, .60, .18), "pdi_stone_light")
            _box(b, (s*(up_iw/2+.30), 0., zf-.09), (.60, up_id+1.2, .18), "pdi_stone_light")
        if fl <= 6:
            levels.append(zf)

        # 6 front (-Y) pilaster-framed reading bays directly behind the 6 tall vertical glazing columns
        y_front_tbl = -up_id * 0.5 + 1.75
        y_front_shf = -up_id * 0.5 + 4.35
        n_cols_f = 6
        active = [circuits.random() < .36 for _ in range(3)]
        for ci in range(n_cols_f):
            ux = ((ci + 0.5) / n_cols_f - 0.5) * cw_front
            fixture(ux, y_front_tbl+.38, zc, active[ci//2])
            if lod == 2:
                # Lightweight web silhouette: table top + warm glowing brass lamp + rear book block
                _box(b, (ux, y_front_tbl, zf + 0.76), (2.8, 1.10, 0.06), "pdi_oak_warm")
                _box(b, (ux, y_front_tbl, zf + 1.24), (.33, .13, .08),
                     "pdi_lamp_warm" if active[ci//2] else "pdi_brass")
                if ci % 2 == 0:
                    _box(b, (ux, y_front_shf, zf + 1.25), (2.6, 0.50, 2.35), "pdi_mahogany")
            else:
                # Full reading table w/ warm brass study lamps + tall populated bookshelf behind
                _reading_table(b, ux, y_front_tbl, zf, 3.0, 1.18, rot=0.0)
                if lod == 0 or ci % 2 == (fl % 2):
                    _bookshelf(b, ux, y_front_shf, zf, 3.0, 0.56, min(2.45, fl_h - 0.9), 0.0, rng)

        # Slender neoclassical interior columns framing front/rear reading bays
        if lod < 2:
            for ci in range(n_cols_f + 1):
                px = (ci / n_cols_f - 0.5) * cw_front
                b.cylinder((px, -up_id * 0.5 + 3.05, zf + (zc - zf) * 0.5), 0.20, zc - zf, "pdi_plaster_warm", n=10 if lod == 0 else 6)

        # Flanking shoulder (-Y left/right), side (±X), and rear (+Y) upper reading lights & stacks
        for sx in (-1.0, 1.0):
            for j in range(-3, 4):
                fixture(sx*(up_iw*.5-2.3), j*(up_id-8.)/7, zc, circuits.random() < .35, pi/2)
            if lod < 2:
                n_side = 4 if lod == 0 else 2
                for si in range(n_side):
                    uy = ((si + 0.5) / n_side - 0.5) * (up_id - 8.0)
                    if (si + fl) % 2 == 0:
                        _reading_table(b, sx * (up_iw * 0.5 - 1.95), uy, zf, 2.8, 1.12, rot=pi * 0.5)
                    else:
                        _bookshelf(b, sx * (up_iw * 0.5 - 3.8), uy, zf, 2.8, 0.54, min(2.35, fl_h - 0.9), pi * 0.5, rng)
        for j in range(-4, 5):
            fixture(j*(up_iw-10.)/9, up_id*.5-2.4, zc, circuits.random() < .35)
        if lod == 0:
            for rx in (-cw_front * 0.34, 0.0, cw_front * 0.34):
                _reading_table(b, rx, up_id * 0.5 - 1.95, zf, 3.2, 1.18, rot=0.0)

    if link:
        library_links(b, levels, levels[-1]+fl_h-.28, shaft_w, shaft_d)


# ---------------------------------------------------------------------------
# 2. Changhong Hall Full Raked Auditorium (770603785)
# ---------------------------------------------------------------------------

def build_changhong_interior(b, w=38.0, d=38.0, h=17.5, floors=3):
    """Auditorium in the front 38 × 38 m of the longer Changhong complex.

    The foyer faces local -Y (the southeast short elevation). The building
    parent carries the site rotation for the room and all linked seat banks.
    """
    from pidu_changhong_detail import auditorium, palette, stage_audio
    import pidu_changhong_room as room

    _palette(b)
    palette(b)
    room.finishes(b)
    lod = min(2, max(0, int(b.lod)))

    wall_h = h * 0.76  # fits cleanly beneath exterior barrel roof (~13.3 m)
    z0 = 0.94  # sits cleanly on exterior 0.90 m granite podium
    z_ceil = wall_h - 0.35

    aud_w = min(w - 4.0, 25.8)
    id_ = max(18.0, d - 3.0)
    y_front = -id_ * 0.5
    y_back = id_ * 0.5

    # --- Front entrance foyer behind -Y curtain wall (y = y_front .. y_front + 5.2) ---
    foyer_d = 5.2
    foyer_half = min(w*.5 - .92, 18.08)
    y_aud_back = y_front + foyer_d
    _box(b, (0.0, y_front + foyer_d * 0.5, z0 - 0.06),
         (2*foyer_half, foyer_d, 0.12), "pdi_marble_cream")
    # The acoustic partition and two stairways follow the aisles in auditorium().
    # --- Proscenium Stage at +Y end facing audience ---
    stage_d = min(9.2, id_ * 0.28)
    y_stage_front = y_back - stage_d
    room.passages(b, aud_w*.5, foyer_half, y_aud_back, y_stage_front, y_back, z0, z_ceil)
    z_stage = z0 + 1.15  # ~2.09 m elevated hardwood stage deck
    prosc_w = min(aud_w * 0.50, 12.72)
    prosc_h = min(z_ceil - z_stage - 1.4, 8.2)

    # Stone apron with two six-step side stairs. Screen and theatrical fittings
    # follow the 2024 installation photos rather than a specific event.
    _box(b, (0, (y_stage_front + y_back) / 2, (z_stage + z0) / 2),
         (aud_w-.28, stage_d, z_stage-z0), "pdi_stage_wood")
    room.apron(b, y_stage_front, z0, z_stage, prosc_w+1.25)
    for sx in (-1, 1):
        for st in range(6):
            sh = (6-st) * (z_stage-z0) / 6
            _box(b, (sx*(prosc_w/2+1.35), y_stage_front-.60-st*.30, z0+sh/2),
                 (1.45, .30, sh), "pdi_ch_aisle")
        _box(b, (sx*(prosc_w/2+1.35), y_stage_front-.225, (z_stage+z0)/2),
             (1.45, .45, z_stage-z0), "pdi_ch_aisle")
    stage_audio(b, y_stage_front, z_stage, z0, prosc_w, prosc_h)

    # Proscenium arch surround walls flanking the stage opening
    cheek_w = (aud_w - prosc_w) * 0.5
    for sx in (-1.0, 1.0):
        _box(b, (sx * (prosc_w * 0.5 + cheek_w * 0.5), y_stage_front + 0.30, z0 + (z_ceil - z0) * 0.5), (cheek_w, 0.65, z_ceil - z0), "pdi_ch_wall")
        _box(b, (sx * (prosc_w * 0.5 + 0.28), y_stage_front + 0.05, z_stage + prosc_h * 0.5), (0.55, 0.78, prosc_h + 0.4), "pdi_ch_marble")
    # Proscenium header beam
    head_h = max(0.8, z_ceil - (z_stage + prosc_h))
    _box(b, (0.0, y_stage_front + 0.30, z_stage + prosc_h + head_h * 0.5), (prosc_w + 1.2, 0.72, head_h), "pdi_ch_marble")
    # Stage rear dark wall & acoustic wing walls
    _box(b, (0.0, y_back, z0 + (z_ceil - z0) * 0.5), (aud_w, 0.30, z_ceil - z0), "pdi_acoustic_back")

    from pidu_changhong_detail import stage_curtains
    stage_curtains(b, y_stage_front, z_stage, prosc_w, prosc_h)

    # Empty house. The event lighting in the reference is temporary.
    led_w = min(prosc_w - 4.2, 16.5)
    led_h = min(prosc_h - 1.6, 6.2)
    room.screens(b, led_w, led_h, y_back - 1.35, z_stage + .85 + led_h * .5, z_ceil)
    # Offset podium on audience left, as seen from the rear of the hall.

    pod_x, pod_y = -3.8, y_stage_front + .54
    _box(b, (pod_x, pod_y, z_stage + 0.56), (0.86, 0.62, 1.12), "pdi_mahogany")
    _box(b, (pod_x, pod_y, z_stage + 1.16), (0.96, 0.70, 0.08), "pdi_oak_warm")
    # No emblem or text can be read with certainty in the front view.
    _box(b, (pod_x, pod_y-.317, z_stage+.602), (.747,.021,.944), "pdi_ch_veneer")
    if lod < 2:
        for s in (-1,1):
            _box(b,(pod_x+s*.387,pod_y-.318,z_stage+.602),(.015,.04,.953),"pdi_ch_trim")
        _box(b,(pod_x,pod_y-.333,z_stage+1.068),(.79,.044,.021),"pdi_ch_trim")
        b.rod((pod_x - 0.15, pod_y - 0.12, z_stage + 1.20), (pod_x - 0.08, pod_y + 0.06, z_stage + 1.48), 0.012, "pdi_steel_dark", n=6)
        b.rod((pod_x + 0.15, pod_y - 0.12, z_stage + 1.20), (pod_x + 0.08, pod_y + 0.06, z_stage + 1.48), 0.012, "pdi_steel_dark", n=6)

    auditorium(b, aud_w, y_aud_back, y_stage_front, z0, z_ceil)
    _box(b, (0, (y_aud_back + y_back)/2, z_ceil+.15),
         (aud_w+.4, y_back-y_aud_back+.4, .28), "pdi_acoustic_back")

    room.rigging(b, y_stage_front, z_stage, prosc_w, prosc_h, z_ceil)


# ---------------------------------------------------------------------------
# 3. Bright 2-Story Dongsi Canteen (东肆餐厅, 770603817)
# ---------------------------------------------------------------------------

def _canteen_table_set(b, cx, cy, z0, seats=4, chair_mat="pdi_cushion_beige", lod=0):
    """P02-37 cafe-modern Dongsi Canteen dining table: light-oak top on crisp white square pedestal
    legs + white-framed chairs w/ curved light-oak backrests & pale-beige cushioned seats."""
    length = 1.40 if seats == 4 else 2.02
    width = 0.78
    th = 0.75
    _box(b, (cx, cy, z0 + th), (length, width, 0.045), "pdi_oak_light")
    # Crisp white square pedestal legs & stretcher bar (P02-37)
    for sx in (-length * 0.36, length * 0.36):
        _box(b, (cx + sx, cy, z0 + th * 0.5), (0.065, 0.065, th - 0.04), "pdi_plaster_white")
        _box(b, (cx + sx, cy, z0 + 0.03), (0.09, width * 0.72, 0.045), "pdi_plaster_white")
    _box(b, (cx, cy, z0 + 0.24), (length * 0.72, 0.045, 0.045), "pdi_plaster_white")

    per_side = seats // 2
    if lod == 2:
        for sy in (-1.0, 1.0):
            _box(b, (cx, cy + sy * (width * 0.5 + 0.24), z0 + 0.44), (length * 0.88, 0.34, 0.06), chair_mat)
        return

    for sy in (-1.0, 1.0):
        for k in range(per_side):
            ux = cx + ((k + 0.5) / per_side - 0.5) * (length - 0.22)
            uy = cy + sy * (width * 0.5 + 0.26)
            # Pale-beige cushioned seat + light-oak curved backrest on white frame (P02-37)
            _box(b, (ux, uy, z0 + 0.44), (0.40, 0.38, 0.05), chair_mat)
            _box(b, (ux, uy + sy * 0.18, z0 + 0.72), (0.42, 0.04, 0.26), "pdi_oak_light")
            if lod == 0:
                for lx in (-0.16, 0.16):
                    _box(b, (ux + lx, uy + sy * 0.16, z0 + 0.38), (0.03, 0.03, 0.72), "pdi_plaster_white")
                    _box(b, (ux + lx, uy - sy * 0.15, z0 + 0.22), (0.03, 0.03, 0.43), "pdi_plaster_white")
            else:
                _box(b, (ux, uy, z0 + 0.22), (0.30, 0.28, 0.42), "pdi_plaster_white")


def _canteen_booth_set(b, cx, cy, z0, lod=0):
    """P02-37 dark-teal upholstered booth banquettes paired w/ light-oak table & diagonal steel-slat divider."""
    # Back-to-back / facing dark-teal upholstered banquettes
    for sy in (-1.0, 1.0):
        _box(b, (cx, cy + sy * 0.92, z0 + 0.24), (1.85, 0.56, 0.48), "pdi_booth_teal")
        _box(b, (cx, cy + sy * 1.14, z0 + 0.68), (1.85, 0.16, 0.78), "pdi_booth_teal")
    _box(b, (cx, cy, z0 + 0.75), (1.76, 0.78, 0.045), "pdi_oak_light")
    for sx in (-0.58, 0.58):
        _box(b, (cx + sx, cy, z0 + 0.37), (0.07, 0.07, 0.72), "pdi_plaster_white")
    # Dark terracotta-brown diagonal steel-slat divider screen flanking booth bay (P02-37)
    _box(b, (cx, cy + 1.26, z0 + 1.15), (1.92, 0.05, 0.06), "pdi_canteen_screen")
    _box(b, (cx, cy + 1.26, z0 + 2.15), (1.92, 0.05, 0.06), "pdi_canteen_screen")
    if lod < 2:
        n_sl = 6 if lod == 0 else 4
        for k in range(n_sl):
            u0 = cx - 0.88 + (k / n_sl) * 1.50
            b.rod((u0, cy + 1.26, z0 + 1.18), (u0 + 0.36, cy + 1.26, z0 + 2.12), 0.018, "pdi_canteen_screen", n=4)


def build_canteen_interior(b, w=80.0, d=46.0, h=14.2, floors=3):
    """Cafe-modern Dongsi Canteen (东肆餐厅, 770603817, photo-matched P02-37):
    charcoal plenum w/ warm-oak open ceiling grid, central row of tall white cylindrical pendants &
    black dome pendants, diagonal terracotta-brown steel-slat divider screens, dark-teal upholstered
    side booth banquettes, light-oak tables on white square legs w/ oak-back beige-cushioned chairs,
    white serving fascia beams w/ bold red stall numbers above backlit dish lightboxes & sneeze guards."""
    _palette(b)
    lod = min(2, max(0, int(b.lod)))
    n_fl = max(2, int(floors))
    fl_h = h / n_fl
    iw = max(18.0, w - 2.0)
    id_ = max(16.0, d - 2.0)

    # Central double-height stairwell void (connecting 1F -> 2F dining halls)
    void_w, void_d = min(10.5, iw * 0.18), min(8.2, id_ * 0.22)
    void_cy = -2.0

    # Populate 1F & 2F in full detail (3F gets clean floor slab + columns + ceiling lights)
    active_floors = min(n_fl, 3) if lod == 0 else 2

    for fl in range(active_floors):
        zf = 0.12 + fl * fl_h
        z_ceil = zf + fl_h - 0.30
        is_detail = fl < 2

        # Terrazzo tiled floor slab (ring around center stair void on 2F)
        if fl == 1:
            _ring_slab(b, 0.0, 0.0, iw, id_, void_w, void_d, zf - 0.18, zf, "pdi_terrazzo", vx=0.0, vy=void_cy)
            hvw, hvd = void_w * 0.5 + 0.06, void_d * 0.5 + 0.06
            for side in (-1, 1):
                _balustrade_run(b, (side*2.16, void_cy + hvd), (side*hvw, void_cy + hvd), zf, 1.05)
            _balustrade_run(b, (-hvw, void_cy - hvd), (hvw, void_cy - hvd), zf, 1.05)
            _balustrade_run(b, (-hvw, void_cy - hvd), (-hvw, void_cy + hvd), zf, 1.05)
            _balustrade_run(b, (hvw, void_cy - hvd), (hvw, void_cy + hvd), zf, 1.05)
        else:
            _box(b, (0.0, 0.0, zf - 0.05), (iw, id_, 0.10), "pdi_terrazzo")

        # P02-37 Charcoal upper ceiling plenum + warm-oak open beam ceiling grid
        if fl == 0:
            _ring_slab(b, 0.0, 0.0, iw, id_, void_w, void_d, z_ceil, z_ceil + 0.14, "pdi_plenum_charcoal", vx=0.0, vy=void_cy)
        else:
            _box(b, (0.0, 0.0, z_ceil + 0.07), (iw, id_, 0.14), "pdi_plenum_charcoal")
        if is_detail and lod < 2:
            gx_n = 10 if lod == 0 else 6
            gy_n = 6 if lod == 0 else 4
            for gx in range(gx_n):
                ux = ((gx + 0.5) / gx_n - 0.5) * (iw - 2.0)
                if fl == 0 and abs(ux) < void_w * 0.52:
                    continue
                _box(b, (ux, 0.0, z_ceil - 0.16), (0.12, id_ - 2.0, 0.22), "pdi_oak_warm")
            for gy in range(gy_n):
                uy = ((gy + 0.5) / gy_n - 0.5) * (id_ - 2.0)
                if fl == 0 and abs(uy - void_cy) < void_d * 0.52:
                    continue
                _box(b, (0.0, uy, z_ceil - 0.16), (iw - 2.0, 0.12, 0.22), "pdi_oak_warm")

        # Structural Tiled Columns on regular structural grid
        col_nx = max(4, int(round(iw / 9.2)))
        col_ny = max(3, int(round(id_ / 9.2)))
        for ix in range(col_nx):
            cx = ((ix + 0.5) / col_nx - 0.5) * (iw - 8.0)
            for iy in range(col_ny):
                cy = ((iy + 0.5) / col_ny - 0.5) * (id_ - 10.0)
                if abs(cx) < void_w * 0.62 and abs(cy - void_cy) < void_d * 0.62:
                    continue
                _box(b, (cx, cy, zf + (fl_h - 0.30) * 0.5), (0.68, 0.68, fl_h - 0.30), "pdi_tile_col")
                _box(b, (cx, cy, zf + 0.16), (0.74, 0.74, 0.32), "pdi_stainless")
                if lod == 0:
                    _box(b, (cx, cy, zf + 1.35), (0.72, 0.72, 0.06), "pdi_stainless")

        # --- P02-37 Serving Hatches along +Y Wall: Clean White Fascia Beams + Bold Red Stall Numbers ---
        hatch_y = id_ * 0.5 - 3.6
        _box(b, (0.0, id_ * 0.5 - 0.25, zf + (fl_h - 0.30) * 0.5), (iw - 1.0, 0.32, fl_h - 0.30), "pdi_plaster_white")
        # Continuous crisp white serving fascia bulkhead beam (P02-37)
        _box(b, (0.0, hatch_y - 0.20, zf + 3.12), (iw - 4.0, 0.36, 0.96), "pdi_plaster_white")
        n_stalls = max(6, int(round((iw - 6.0) / 6.2)))
        stall_w = (iw - 6.0) / n_stalls
        for si in range(n_stalls):
            sx = ((si + 0.5) / n_stalls - 0.5) * (iw - 6.0)
            _box(b, (sx, hatch_y, zf + 0.44), (stall_w - 0.24, 0.92, 0.88), "pdi_tile_col")
            _box(b, (sx, hatch_y - 0.08, zf + 0.91), (stall_w - 0.18, 1.12, 0.06), "pdi_stainless")
            _box(b, (sx, hatch_y - 0.34, zf + 1.32), (stall_w - 0.42, 0.03, 0.74), "pdi_glass_clear")
            if lod < 2:
                for p_off in (-0.42, 0.0, 0.42):
                    _box(b, (sx + p_off * (stall_w - 0.5), hatch_y - 0.34, zf + 1.34), (0.04, 0.04, 0.82), "pdi_stainless")
                n_trays = 5 if lod == 0 else 3
                for tr in range(n_trays):
                    tx = sx + ((tr + 0.5) / n_trays - 0.5) * (stall_w - 1.1)
                    _box(b, (tx, hatch_y + 0.10, zf + 0.96), (0.48, 0.38, 0.08), "pdi_stainless")
            # Bold red stall number emblem on white serving fascia + glowing dish menu lightbox directly below (P02-37!)
            _box(b, (sx - stall_w * 0.34, hatch_y - 0.40, zf + 3.16), (0.72, 0.06, 0.58), "pdi_stall_crimson")
            _box(b, (sx + 0.35, hatch_y - 0.40, zf + 3.16), (stall_w - 1.65, 0.05, 0.44), "pdi_menu_glow")
            _box(b, (sx, hatch_y - 0.24, zf + 2.38), (stall_w - 0.48, 0.06, 0.52), "pdi_menu_glow")

        # --- Tray-Return Stations + P02-37 Dark-Teal Booth Banquettes & Terracotta Steel-Slat Screens ---
        if is_detail:
            for side in (-1.0, 1.0):
                rx = side * (iw * 0.5 - 1.45)
                # Tray return station near kitchen end
                _box(b, (rx, id_ * 0.22, zf + 0.52), (1.15, 3.6, 1.04), "pdi_stainless")
                _box(b, (rx - side * 0.22, id_ * 0.22, zf + 1.42), (0.62, 3.2, 0.72), "pdi_steel_dark")
                _box(b, (rx - side * 0.65, id_ * 0.22, zf + 0.42), (0.48, 1.6, 0.84), "pdi_stall_jade")
                # Side bay dark-teal upholstered booth banquettes w/ terracotta diagonal steel-slat dividers (P02-37!)
                bx_booth = side * (iw * 0.5 - 3.6)
                n_booths = 4 if lod == 0 else (3 if lod == 1 else 2)
                for bi in range(n_booths):
                    by_b = -id_ * 0.38 + ((bi + 0.5) / n_booths) * (id_ * 0.54)
                    _canteen_booth_set(b, bx_booth, by_b, zf, lod=lod)

        # --- Organized Central Rows of Light-Oak Tables w/ White Frames & Beige-Cushioned Chairs (P02-37) ---
        if is_detail:
            y_dine_min = -id_ * 0.5 + 3.8
            y_dine_max = hatch_y - 3.6
            x_span = iw - 14.5  # leave side bays clear for dark-teal banquettes
            nx_t = max(4, int(x_span / (4.1 if lod == 0 else (4.8 if lod == 1 else 8.8))))
            ny_t = max(3, int((y_dine_max - y_dine_min) / (3.4 if lod == 0 else (4.2 if lod == 1 else 7.2))))
            for ix in range(nx_t):
                tx = ((ix + 0.5) / nx_t - 0.5) * x_span
                for iy in range(ny_t):
                    ty = y_dine_min + ((iy + 0.5) / ny_t) * (y_dine_max - y_dine_min)
                    if abs(tx) < void_w * 0.65 and abs(ty - void_cy) < void_d * 0.68:
                        continue
                    if abs(tx) < 2.1 and ty < void_cy:
                        continue
                    if abs(abs(tx) - 8.6) < 2.3 and 3.4 < ty < 8.4:
                        continue
                    seats = 6 if (ix % 3 == 1) else 4
                    _canteen_table_set(b, tx, ty, zf, seats=seats, chair_mat="pdi_cushion_beige", lod=lod)

            # Open see-through diagonal terracotta-brown steel-slat divider screens & mid-bay teal booths (P02-37!)
            if lod < 2:
                for sx in (-1.0, 1.0):
                    for sy_sc in (-10.8, 7.2):
                        # Open 4-bar terracotta steel frame (top, bottom, left, right) — zero opaque backing!
                        _box(b, (sx * 8.6, sy_sc, zf + 0.08), (3.8, 0.09, 0.14), "pdi_canteen_screen")
                        _box(b, (sx * 8.6, sy_sc, zf + 2.52), (3.8, 0.09, 0.10), "pdi_canteen_screen")
                        for ex in (-1.86, 1.86):
                            _box(b, (sx * 8.6 + ex, sy_sc, zf + 1.30), (0.09, 0.09, 2.52), "pdi_canteen_screen")
                        # Open diagonal steel slats
                        n_diag = 9 if lod == 0 else 6
                        for di in range(n_diag):
                            du = sx * 8.6 - 1.72 + (di / max(1, n_diag - 1)) * 2.95
                            b.rod((du, sy_sc, zf + 0.14), (du + 0.48, sy_sc, zf + 2.48), 0.024, "pdi_canteen_screen", n=5)
                # Visible dark-teal upholstered booth banquette pair tucked right behind the west/east feature screens!
                for sx in (-1.0, 1.0):
                    _canteen_booth_set(b, sx * 8.6, 5.4, zf, lod=lod)

        # --- P02-37 Tall White Cylindrical Pendants (Center Spine) + Black Dome Pendants + Linear LEDs ---
        n_bars_y = 5 if lod < 2 else 3
        n_bars_x = 6 if lod == 0 else (4 if lod == 1 else 3)
        bar_len = (iw - 10.0) / n_bars_x - 1.2
        for iy in range(n_bars_y):
            ly = -id_ * 0.42 + (iy / max(1, n_bars_y - 1)) * (id_ * 0.80)
            for ix in range(n_bars_x):
                lx = ((ix + 0.5) / n_bars_x - 0.5) * (iw - 8.0)
                if fl == 0 and abs(lx) < void_w * 0.55 and abs(ly - void_cy) < void_d * 0.55:
                    continue
                if is_detail and lod < 2 and abs(lx) < 18.0 and iy in (1, 2, 3):
                    # Tall white cylindrical pendant lamps along central dining spine (P02-37!)
                    b.rod((lx, ly, z_ceil), (lx, ly, z_ceil - 0.52), 0.015, "pdi_steel_dark", n=4)
                    b.cylinder((lx, ly, z_ceil - 0.86), 0.12, 0.68, "pdi_plaster_white", n=10 if lod == 0 else 6)
                    b.cylinder((lx, ly, z_ceil - 1.21), 0.10, 0.04, "pdi_lamp_warm", n=10 if lod == 0 else 6)
                elif is_detail and lod < 2 and abs(lx) >= 16.0:
                    # Black dome pendant lamps over outer & booth bays (P02-37!)
                    b.rod((lx, ly, z_ceil), (lx, ly, z_ceil - 0.72), 0.015, "pdi_truss_black", n=4)
                    b.cylinder((lx, ly, z_ceil - 0.88), 0.24, 0.26, "pdi_truss_black", n=10 if lod == 0 else 6, r2=0.07)
                    b.cylinder((lx, ly, z_ceil - 1.00), 0.18, 0.03, "pdi_lamp_warm", n=8 if lod == 0 else 6)
                else:
                    _box(b, (lx, ly, z_ceil - 0.28), (bar_len, 0.14, 0.07), "pdi_truss_black")
                    _box(b, (lx, ly, z_ceil - 0.32), (bar_len - 0.08, 0.10, 0.03), "pdi_led_white")

    # --- Central Open Staircase connecting 1F -> 2F Dining Halls ---
    z1 = 0.12
    z2 = z1 + fl_h
    n_st = 26
    st_y0 = void_cy - void_d * 0.44
    st_y1 = void_cy + void_d * 0.50
    st_run = st_y1 - st_y0
    st_w = min(4.2, void_w - 1.6)
    for k in range(n_st):
        sy = st_y0 + (k + 0.5) * (st_run / n_st)
        sz = z1 + (k + 1) * (fl_h / n_st)
        _box(b, (0.0, sy, sz - 0.09), (st_w, st_run / n_st + 0.04, 0.18), "pdi_terrazzo")
    for sx in (-1.0, 1.0):
        # Diagonal steel stringers + stainless handrails + glass side guards
        b.rod((sx * (st_w * 0.5 + 0.06), st_y0, z1 + 0.05), (sx * (st_w * 0.5 + 0.06), st_y1, z2 + 0.05), 0.09, "pdi_steel_dark", n=6)
        b.rod((sx * (st_w * 0.5 + 0.06), st_y0, z1 + 1.02), (sx * (st_w * 0.5 + 0.06), st_y1, z2 + 1.02), 0.038, "pdi_stainless", n=8 if lod < 2 else 5)


# ---------------------------------------------------------------------------
# 4. Chen Yi Memorial Park Exhibition Hall (M)
# ---------------------------------------------------------------------------

def _wall_vitrine(b, cx, cy, z0, length, rot=0.0, lod=0):
    """Illuminated museum display vitrine cabinet with glass hood & bronze/parchment relics."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    _box(b, pt(0.0, 0.0, 0.44), (length, 0.72, 0.88), "pdi_mahogany", rot)
    _box(b, pt(0.0, 0.0, 0.90), (length + 0.04, 0.76, 0.04), "pdi_parchment", rot)
    # Clear glass vitrine hood + bronze corner mullions
    _box(b, pt(0.0, 0.0, 1.56), (length - 0.04, 0.68, 1.28), "pdi_glass_clear", rot)
    _box(b, pt(0.0, 0.0, 2.22), (length + 0.04, 0.76, 0.07), "pdi_timber_dark", rot)
    _box(b, pt(0.0, 0.0, 2.16), (length - 0.24, 0.20, 0.03), "pdi_lamp_warm", rot)
    if lod < 2:
        for su in (-0.48, 0.48):
            for sv in (-0.32, 0.32):
                _box(b, pt(su * length, sv, 1.56), (0.035, 0.035, 1.28), "pdi_brass", rot)
        # Historical document scrolls, bound volumes & bronze artifact blocks inside vitrine
        n_items = 4 if lod == 0 else 2
        for i in range(n_items):
            u = ((i + 0.5) / n_items - 0.5) * (length - 0.6)
            _box(b, pt(u, 0.0, 0.98), (0.38, 0.28, 0.12), "pdi_stone_plinth", rot)
            if i % 2 == 0:
                _box(b, pt(u, 0.0, 1.07), (0.30, 0.22, 0.04), "pdi_parchment", rot)
            else:
                b.cylinder(pt(u, 0.0, 1.18), 0.09, 0.26, "pdi_bronze", n=8 if lod == 0 else 6)


def build_memorial_interior(b, w=36.0, d=28.0, h=8.8):
    """Chen Yi Memorial Park (M) exhibition hall: open central bay,
    central glass cases & wall vitrines, dark timber columns & exposed Sichuan roof rafters, and
    warm gallery track spotlights. Positioned to align exactly with pidu_landmarks.memorial()."""
    _palette(b)
    lod = min(2, max(0, int(b.lod)))

    # Align exact Main Hall coordinates to pidu_landmarks.memorial() when full courtyard size is passed
    if d > 16.0:
        main_w = w * 0.78
        main_d = 9.2
        cx = w * 0.5 - main_w * 0.5 - 0.6
        cy = -d * 0.5 + main_d * 0.5 + 0.8
    else:
        main_w, main_d = w, d
        cx, cy = 0.0, 0.0

    iw = max(10.0, main_w - 1.2)
    id_ = max(6.4, main_d - 1.2)
    z0 = 0.54
    z_eave = min(h * 0.60, 4.95)
    z_ridge = min(h * 0.88, 7.45)

    # Timber floor laid over the stone slab. Central passage remains clear.
    _box(b, (cx, cy, z0 - 0.06), (iw, id_, 0.12), "pdi_stone_light")
    from pidu_memorial_detail import augment_gallery
    augment_gallery(b, cx, cy, iw, id_, z0, z_eave, lod)
    # Warm heritage plaster interior walls (rear -Y & gable ends ±X; open arches on +Y courtyard side)
    _box(b, (cx, cy - id_ * 0.5, z0 + (z_eave - z0) * 0.5), (iw, 0.24, z_eave - z0), "pdi_plaster_warm")
    for sx in (-1.0, 1.0):
        _box(b, (cx + sx * iw * 0.5, cy, z0 + (z_eave - z0) * 0.5), (0.24, id_, z_eave - z0), "pdi_plaster_warm")
        # Triangular gable wall up to exposed Sichuan roof ridge
        gx = cx + sx * (iw * 0.5)
        tri = [(gx, cy - id_ * 0.5, z_eave), (gx, cy + id_ * 0.5, z_eave), (gx, cy, z_ridge)]
        b.face(tri if sx < 0 else tri[::-1], "pdi_plaster_warm")

    # Simple unlettered red and brass backdrop facing the open floor
    _box(b, (cx, cy - id_ * 0.5 + 0.22, z0 + 2.15), (6.4, 0.18, 3.80), "pdi_museum_red")
    _box(b, (cx, cy - id_ * 0.5 + 0.34, z0 + 2.15), (5.8, 0.06, 3.30), "pdi_brass")
    _box(b, (cx, cy - id_ * 0.5 + 0.38, z0 + 2.15), (5.5, 0.05, 3.00), "pdi_museum_red")

    # Intentionally open gallery. Neither the position nor a 1:1 portrait
    # is verified. Do not substitute a stylised head, pedestal or barrier.
    # Wall vitrines stay outside the open central bay.
    for sx in (-1.0, 1.0):
        vx = cx + sx * min(iw * 0.29, 7.6)
        _wall_vitrine(b, vx, cy - id_ * 0.5 + 0.65, z0, min(4.6, iw * 0.18), rot=0.0, lod=lod)
        _wall_vitrine(b, cx + sx * (iw * 0.5 - 0.65), cy, z0, min(3.8, id_ * 0.48), rot=-sx * pi * 0.5, lod=lod)

    # --- Dark Sichuan Timber Columns & Exposed Chuandou (穿斗式) Roof Rafters ---
    bays = max(5, int(round(iw / 4.2)))
    col_segs = 12 if lod == 0 else (8 if lod == 1 else 6)
    for i in range(bays + 1):
        ux = cx + (i / bays - 0.5) * (iw - 1.2)
        for sy in (-1.0, 1.0):
            if sy > 0 and abs(ux - cx) < 1.0:
                continue  # central entrance bay
            py = cy + sy * (id_ * 0.5 - 0.55)
            # Carved stone drum plinth + dark Sichuan timber column
            b.cylinder((ux, py, z0 + 0.16), 0.24, 0.32, "pdi_stone_plinth", n=col_segs)
            b.cylinder((ux, py, z0 + 0.32 + (z_eave - z0 - 0.32) * 0.5), 0.16, z_eave - z0 - 0.32, "pdi_timber_dark", n=col_segs)
        # Main transverse timber tie-beam (穿枋) & king-post truss (瓜柱) rising to ridge
        _box(b, (ux, cy, z_eave - 0.12), (0.22, id_ - 0.7, 0.28), "pdi_timber_dark")
        _box(b, (ux, cy, (z_eave + z_ridge) * 0.5), (0.20, 0.20, z_ridge - z_eave), "pdi_timber_dark")
        if lod < 2:
            # Upper collar beam & queen struts
            z_col = z_eave + (z_ridge - z_eave) * 0.50
            _box(b, (ux, cy, z_col), (0.18, id_ * 0.48, 0.20), "pdi_timber_dark")
            for sy in (-1.0, 1.0):
                _box(b, (ux, cy + sy * id_ * 0.22, (z_eave + z_col) * 0.5), (0.16, 0.16, z_col - z_eave), "pdi_timber_dark")
        # Angled principal roof rafters (椽/桁) from eave up to ridge
        for sy in (-1.0, 1.0):
            b.rod((ux, cy + sy * (id_ * 0.5 - 0.25), z_eave + 0.02), (ux, cy, z_ridge - 0.05), 0.10, "pdi_timber_dark", n=6)

    # Longitudinal ridge purlin, mid purlins, and exposed closely-spaced Sichuan common rafters
    _box(b, (cx, cy, z_ridge - 0.08), (iw - 0.4, 0.24, 0.26), "pdi_timber_dark")
    for frac in (0.33, 0.67):
        py_off = (id_ * 0.5 - 0.30) * frac
        pz_p = z_ridge - (z_ridge - z_eave) * frac
        for sy in (-1.0, 1.0):
            _box(b, (cx, cy + sy * py_off, pz_p), (iw - 0.4, 0.16, 0.18), "pdi_timber_dark")
    # Closely-spaced exposed white-painted common roof rafters (P02-29) & dark timber roof boarding above
    n_raf = max(14, int(iw / 0.72)) if lod == 0 else (max(10, int(iw / 1.35)) if lod == 1 else 6)
    for k in range(n_raf):
        rx = cx + ((k + 0.5) / n_raf - 0.5) * (iw - 0.8)
        for sy in (-1.0, 1.0):
            b.rod((rx, cy + sy * (id_ * 0.5 - 0.15), z_eave + 0.14), (rx, cy, z_ridge + 0.06), 0.055, "pdi_plaster_white", n=5)
    # Continuous dark Sichuan timber roof deck sheathing directly above rafters (encloses interior cleanly)
    x0_r, x1_r = cx - iw * 0.5, cx + iw * 0.5
    b.face([(x0_r, cy - id_ * 0.5, z_eave + 0.22), (x1_r, cy - id_ * 0.5, z_eave + 0.22), (x1_r, cy, z_ridge + 0.18), (x0_r, cy, z_ridge + 0.18)], "pdi_timber_dark")
    b.face([(x1_r, cy + id_ * 0.5, z_eave + 0.22), (x0_r, cy + id_ * 0.5, z_eave + 0.22), (x0_r, cy, z_ridge + 0.18), (x1_r, cy, z_ridge + 0.18)], "pdi_timber_dark")

    # P02-29 Multi-Arm Warm Brass Heritage Chandeliers suspended along central nave
    if lod < 2:
        ch_xs = (cx - 6.8, cx, cx + 6.8) if lod == 0 else (cx,)
        n_arms = 8 if lod == 0 else 6
        for chx in ch_xs:
            chy = cy + 0.95
            chz = z_eave - 0.65
            b.rod((chx, chy, z_ridge - 0.12), (chx, chy, chz), 0.025, "pdi_brass", n=6)
            b.cylinder((chx, chy, chz), 0.10, 0.20, "pdi_brass", n=8)
            for ak in range(n_arms):
                ang_a = tau * ak / n_arms
                ax, ay = chx + 0.72 * cos(ang_a), chy + 0.72 * sin(ang_a)
                b.rod((chx, chy, chz - 0.04), (ax, ay, chz + 0.06), 0.018, "pdi_brass", n=5)
                _uv_sphere(b, (ax, ay, chz + 0.16), 0.075, "pdi_lamp_warm", n=8, rings=5)

    # --- Warm Gallery Track Spotlights suspended beneath tie-beams ---
    for sy in (-1.0, 1.0):
        ty = cy + sy * (id_ * 0.24)
        tz = z_eave - 0.58
        _box(b, (cx, ty, tz), (iw - 2.6, 0.07, 0.07), "pdi_truss_black")
        n_sp = 10 if lod == 0 else (6 if lod == 1 else 4)
        for k in range(n_sp):
            sx_l = cx + ((k + 0.5) / n_sp - 0.5) * (iw - 3.6)
            b.rod((sx_l, ty, tz - 0.04), (sx_l, ty - sy * 0.16, tz - 0.24), 0.065, "pdi_truss_black", n=8 if lod == 0 else 6)
            b.rod((sx_l, ty - sy * 0.15, tz - 0.23), (sx_l, ty - sy * 0.19, tz - 0.27), 0.052, "pdi_spot_beam", n=8 if lod == 0 else 6)


# ---------------------------------------------------------------------------
# 5. Classroom & Engineering Lab Bays (dewu/teaching/curved_teaching/jiagong/training/lab)
# ---------------------------------------------------------------------------

def _classroom_bay(b, cx, cy, z0, bw, bd, fl_h, rot=0.0, lod=0, rng=None):
    """Single furnished lecture classroom bay: greenboard + smart screen, teacher podium,
    tiered rows of lecture desks/chairs, ceiling projector & linear LED strips."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    ceil_z = fl_h - 0.24
    # Teaching wall at +V end (u along board width, v into classroom depth)
    wall_v = bd * 0.5 - 0.14
    _box(b, pt(0.0, wall_v, (fl_h - 0.24) * 0.5), (bw - 0.12, 0.14, fl_h - 0.24), "pdi_plaster_warm", rot)

    # Wide matte Greenboard + central luminous Interactive Smart Screen
    gb_w = min(bw - 1.2, 4.8)
    _box(b, pt(0.0, wall_v - 0.10, 1.56), (gb_w, 0.045, 1.32), "pdi_greenboard", rot)
    _box(b, pt(0.0, wall_v - 0.13, 0.89), (gb_w + 0.06, 0.08, 0.045), "pdi_stainless", rot)
    _box(b, pt(0.0, wall_v - 0.13, 1.56), (min(2.05, gb_w * 0.44), 0.05, 1.18), "pdi_steel_dark", rot)
    _box(b, pt(0.0, wall_v - 0.16, 1.56), (min(1.92, gb_w * 0.40), 0.03, 1.06), "pdi_smart_screen", rot)

    # Raised wooden teacher podium + lectern desk
    _box(b, pt(0.0, wall_v - 0.95, 0.10), (min(bw - 1.4, 4.4), 1.35, 0.20), "pdi_oak_light", rot)
    _box(b, pt(-0.85, wall_v - 1.02, 0.68), (1.15, 0.62, 0.96), "pdi_oak_warm", rot)
    if lod == 0:
        _box(b, pt(-0.65, wall_v - 0.95, 1.30), (0.44, 0.05, 0.28), "pdi_smart_screen", rot)

    # Tiered rows of lecture desks & benches facing teaching wall (+V)
    avail_d = max(2.2, bd - 2.6)
    n_rows = max(3, int(avail_d / 1.15)) if lod == 0 else (max(2, int(avail_d / 1.55)) if lod == 1 else 2)
    row_pitch = avail_d / n_rows
    desk_w = min(bw - 1.6, 5.6)
    for r in range(n_rows):
        rv = wall_v - 2.25 - r * row_pitch
        tier_z = 0.0 if r < 2 else (r - 1) * 0.12
        if tier_z > 0.01:
            _box(b, pt(0.0, rv - 0.15, tier_z * 0.5), (bw - 0.4, row_pitch + 0.04, tier_z), "pdi_floor_class", rot)
        # Split into left & right desk banks with narrow center aisle
        for sx in (-1.0, 1.0):
            bank_w = desk_w * 0.44
            bu = sx * (bank_w * 0.5 + 0.36)
            _box(b, pt(bu, rv, tier_z + 0.75), (bank_w, 0.46, 0.04), "pdi_birch", rot)
            _box(b, pt(bu, rv + 0.20, tier_z + 0.48), (bank_w - 0.06, 0.03, 0.48), "pdi_oak_light", rot)
            if lod < 2:
                # Legs & student bench/chairs
                for su in (-0.44, 0.44):
                    _box(b, pt(bu + su * bank_w, rv, tier_z + 0.37), (0.04, 0.40, 0.74), "pdi_steel_dark", rot)
                _box(b, pt(bu, rv - 0.42, tier_z + 0.44), (bank_w - 0.08, 0.34, 0.045), "pdi_birch", rot)
                _box(b, pt(bu, rv - 0.58, tier_z + 0.66), (bank_w - 0.08, 0.035, 0.34), "pdi_steel_dark", rot)
                if lod == 0 and rng is not None and rng.random() < 0.55:
                    mat_b = _BOOK_MATS[rng.randrange(len(_BOOK_MATS))]
                    _box(b, pt(bu + rng.uniform(-0.3, 0.3), rv, tier_z + 0.79), (0.28, 0.20, 0.04), mat_b, rot)

    # Ceiling-mounted data projector + glowing linear LED light strips
    if lod < 2:
        b.cylinder(pt(0.0, wall_v - 2.6, ceil_z - 0.24), 0.03, 0.46, "pdi_steel_dark", n=6)
        _box(b, pt(0.0, wall_v - 2.6, ceil_z - 0.50), (0.38, 0.32, 0.14), "pdi_plaster_white", rot)
    n_lights = 3 if lod < 2 else 2
    for li in range(n_lights):
        lv = -bd * 0.34 + (li / max(1, n_lights - 1)) * (bd * 0.64)
        _box(b, pt(0.0, lv, ceil_z - 0.04), (min(bw - 1.4, 4.2), 0.14, 0.05), "pdi_led_white", rot)


def _cnc_machine(b, cx, cy, z0, rot=0.0, lod=0):
    """CNC vertical machining center enclosure with viewing window & control console."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    _box(b, pt(0.0, 0.0, 1.05), (2.25, 1.65, 2.10), "pdi_cnc_body", rot)
    _box(b, pt(0.0, -0.84, 0.42), (2.28, 0.06, 0.84), "pdi_cnc_blue", rot)
    # Dark viewing window into illuminated CNC machining bay
    _box(b, pt(-0.18, -0.83, 1.38), (1.15, 0.08, 0.86), "pdi_steel_dark", rot)
    _box(b, pt(-0.18, -0.86, 1.38), (1.02, 0.04, 0.74), "pdi_glass_clear", rot)
    if lod < 2:
        # Interior spindle glow & side HMI control console
        _box(b, pt(-0.18, -0.68, 1.65), (0.80, 0.08, 0.06), "pdi_led_white", rot)
        _box(b, pt(0.86, -0.94, 1.36), (0.44, 0.24, 0.62), "pdi_steel_dark", rot)
        _box(b, pt(0.86, -1.07, 1.46), (0.34, 0.03, 0.26), "pdi_smart_screen", rot)
        if lod == 0:
            # Top status signal tower light
            b.cylinder(pt(0.92, -0.68, 2.26), 0.035, 0.32, "pdi_steel_dark", n=8)
            b.cylinder(pt(0.92, -0.68, 2.44), 0.042, 0.12, "pdi_exit_green", n=8)


def _robotics_cell(b, cx, cy, z0, rot=0.0, lod=0):
    """6-axis orange industrial robotics arm cell with safety-yellow perimeter railings."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    # Heavy steel robot pedestal & rotating turret
    _box(b, pt(0.0, 0.0, 0.32), (0.86, 0.86, 0.64), "pdi_steel_dark", rot)
    b.cylinder(pt(0.0, 0.0, 0.82), 0.26, 0.36, "pdi_robot_orange", n=10 if lod == 0 else 6)
    # Articulated shoulder, lower arm, elbow, forearm & wrist gripper
    p_sh = pt(0.0, 0.0, 1.00)
    p_el = pt(0.28, -0.45, 1.88)
    p_wr = pt(0.75, -0.82, 1.56)
    p_ee = pt(0.88, -0.94, 1.24)
    b.rod(p_sh, p_el, 0.13, "pdi_robot_orange", n=8 if lod == 0 else 6)
    b.rod(p_el, p_wr, 0.10, "pdi_robot_orange", n=8 if lod == 0 else 6)
    b.rod(p_wr, p_ee, 0.055, "pdi_steel_dark", n=6)
    if lod == 0:
        _uv_sphere(b, p_el, 0.15, "pdi_truss_black", n=8, rings=5)
        _uv_sphere(b, p_wr, 0.11, "pdi_truss_black", n=8, rings=5)
    # Workpiece fixture table in front of robot
    _box(b, pt(0.92, -0.95, 0.45), (0.95, 0.78, 0.90), "pdi_steel_dark", rot)
    _box(b, pt(0.92, -0.95, 0.92), (0.98, 0.82, 0.05), "pdi_stainless", rot)
    # Safety-yellow perimeter guard posts & rails
    if lod < 2:
        hw, hd = 1.65, 1.55
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                _box(b, pt(sx * hw, sy * hd, 0.56), (0.07, 0.07, 1.12), "pdi_safety_yellow", rot)
            _box(b, pt(sx * hw, 0.0, 1.04), (0.05, hd * 2.0, 0.06), "pdi_safety_yellow", rot)
        _box(b, pt(0.0, hd, 1.04), (hw * 2.0, 0.05, 0.06), "pdi_safety_yellow", rot)


def _lab_workbench(b, cx, cy, z0, length=2.8, rot=0.0, lod=0):
    """Engineering ESD workbench with overhead instrument shelf, oscilloscope/PC & stools."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    _box(b, pt(0.0, 0.0, 0.82), (length, 0.86, 0.055), "pdi_birch", rot)
    for su in (-0.46, 0.46):
        _box(b, pt(su * length, 0.0, 0.40), (0.06, 0.76, 0.80), "pdi_steel_dark", rot)
        _box(b, pt(su * length, 0.36, 1.38), (0.05, 0.05, 1.12), "pdi_steel_dark", rot)
    # Overhead pegboard / instrument shelf + task LED strip
    _box(b, pt(0.0, 0.28, 1.56), (length - 0.08, 0.32, 0.04), "pdi_cnc_body", rot)
    _box(b, pt(0.0, 0.22, 1.90), (length - 0.16, 0.10, 0.04), "pdi_led_white", rot)
    if lod < 2:
        # Oscilloscope / benchtop power supply & monitors
        for u_off in (-length * 0.26, length * 0.26):
            _box(b, pt(u_off, 0.14, 1.00), (0.42, 0.24, 0.28), "pdi_cnc_body", rot)
            _box(b, pt(u_off, 0.01, 1.02), (0.32, 0.03, 0.20), "pdi_smart_screen", rot)
            # Lab stools
            b.cylinder(pt(u_off, -0.62, 0.56), 0.17, 0.05, "pdi_cnc_blue", n=8 if lod == 0 else 6)
            b.cylinder(pt(u_off, -0.62, 0.28), 0.035, 0.54, "pdi_steel_dark", n=6)


def _travertine_foyer(b, cx, cy, z0, fw, fd, fl_h, rot=0.0, lod=0):
    """Welcoming academic ground-floor travertine entrance foyer visible through -Y glass vestibule:
    travertine tile floor, backlit campus wayfinding directory wall, twin brushed-stainless elevator
    doors w/ glowing floor indicators, reception/bench plinth & warm recessed ceiling coffer lights."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    ceil_z = fl_h - 0.24
    # Polished travertine stone tile floor w/ dark bronze border inlay (raised +0.008 m above slab)
    _box(b, pt(0.0, 0.0, 0.014), (fw, fd, 0.028), "pdi_travertine", rot)
    _box(b, pt(0.0, 0.0, 0.030), (fw - 0.8, fd - 0.8, 0.006), "pdi_bronze", rot)
    _box(b, pt(0.0, 0.0, 0.034), (fw - 1.1, fd - 1.1, 0.006), "pdi_travertine", rot)

    # Rear (+V) travertine feature backdrop wall facing directly toward the -Y glass entrance vestibule
    wall_v = fd * 0.5 - 0.18
    _box(b, pt(0.0, wall_v, (fl_h - 0.24) * 0.5), (fw - 0.2, 0.22, fl_h - 0.24), "pdi_travertine", rot)

    # Backlit Campus Wayfinding Directory Wall (centered on rear feature wall, framed in warm oak & bronze)
    dir_w = min(fw * 0.36, 3.2)
    _box(b, pt(0.0, wall_v - 0.14, 1.72), (dir_w + 0.30, 0.10, 1.78), "pdi_oak_warm", rot)
    _box(b, pt(0.0, wall_v - 0.20, 1.72), (dir_w, 0.05, 1.48), "pdi_menu_glow", rot)
    _box(b, pt(0.0, wall_v - 0.22, 2.34), (dir_w - 0.12, 0.04, 0.24), "pdi_stall_crimson", rot)
    if lod < 2:
        # Subtle directory floor-list strips across backlit board
        for li in range(4):
            _box(b, pt(0.0, wall_v - 0.23, 1.24 + li * 0.26), (dir_w * 0.78, 0.02, 0.06), "pdi_steel_dark", rot)

    # Twin Brushed-Stainless Elevator Doors flanking left & right of directory wall (when wide enough)
    elev_off = max(dir_w * 0.5 + 1.35, fw * 0.30)
    if elev_off + 0.9 < fw * 0.5:
        for sx in (-1.0, 1.0):
            eu = sx * elev_off
            _box(b, pt(eu, wall_v - 0.14, 1.18), (1.42, 0.12, 2.36), "pdi_marble_dark", rot)
            _box(b, pt(eu - 0.30, wall_v - 0.18, 1.14), (0.58, 0.06, 2.24), "pdi_stainless", rot)
            _box(b, pt(eu + 0.30, wall_v - 0.18, 1.14), (0.58, 0.06, 2.24), "pdi_stainless", rot)
            # Glowing floor-indicator hall lantern above elevator portal
            _box(b, pt(eu, wall_v - 0.20, 2.52), (0.48, 0.04, 0.14), "pdi_cove_warm", rot)

    # Travertine welcome bench / information podium in foyer foreground
    if lod < 2:
        _box(b, pt(-fw * 0.28, -fd * 0.12, 0.26), (1.95, 0.56, 0.46), "pdi_stone_plinth", rot)
        _box(b, pt(-fw * 0.28, -fd * 0.12, 0.50), (2.02, 0.62, 0.06), "pdi_oak_warm", rot)

    # Warm Recessed Ceiling Coffer Light Panels (clearly glowing through exterior glass vestibules!)
    n_cof = 3 if lod < 2 else 2
    cof_w = (fw - 1.4) / n_cof - 0.35
    for ci in range(n_cof):
        cu = ((ci + 0.5) / n_cof - 0.5) * (fw - 1.4)
        _box(b, pt(cu, 0.0, ceil_z - 0.04), (cof_w + 0.22, fd * 0.56 + 0.22, 0.12), "pdi_plaster_warm", rot)
        _box(b, pt(cu, 0.0, ceil_z - 0.11), (cof_w, fd * 0.52, 0.03), "pdi_cove_warm", rot)


def _curved_teaching_interior(b, w, d, h, floors, seed, lod):
    """Classroom bays following the exact curved spine of pidu_facades._curved_teaching()
    + welcoming ground-floor travertine entrance foyer centered at t=0.5."""
    rng = Random(seed + 303)
    n = max(2, int(floors))
    fl_h = h / n
    thick = min(14.0, d * 0.48)
    sag = max(3.5, d - thick)
    n_bays = 6 if lod == 0 else (4 if lod == 1 else 3)

    active_floors = n if lod < 2 else min(n, 3)
    for fl in range(active_floors):
        zf = 0.10 + fl * fl_h
        for i in range(n_bays):
            t = (i + 0.5) / n_bays
            cx = (t - 0.5) * (w - thick * 0.55)
            cy = sag * (0.5 - 0.5 * cos((t - 0.5) * pi)) - d * 0.5 + thick * 0.5
            # Local tangent angle along the curved spine
            dx_dt = w - thick * 0.55
            dy_dt = sag * 0.5 * pi * sin((t - 0.5) * pi)
            ang = atan2(dy_dt, dx_dt)
            bay_len = (w - thick * 0.6) / n_bays - 0.8
            bay_dep = max(4.8, thick - 2.4)
            _box(b, (cx, cy, zf - 0.04), (bay_len, bay_dep, 0.08), "pdi_floor_class", ang)
            # Ground-floor central bay becomes the welcoming travertine entrance foyer
            if fl == 0 and i == n_bays // 2:
                _travertine_foyer(b, cx, cy, zf, bay_len - 0.3, bay_dep - 0.4, fl_h, rot=ang, lod=lod)
            else:
                _classroom_bay(b, cx, cy, zf, bay_len - 0.4, bay_dep - 0.4, fl_h, rot=ang, lod=lod, rng=rng)


def _dewu_lecture_amphitheater(b, cx, cy, z0, amp_w, amp_d, amp_h, rot=0.0, lod=0):
    """Cycle 8 Showcase: Dewu Hall double-height stepped university lecture amphitheater:
    6 stepped concrete/timber tiers of continuous gently-curved honey-oak lecture desks & royal-blue
    flip-up auditorium seats w/ twin inner & side aisles, wide dual greenboard + motorized white
    projection screen, ceiling-mounted laser projector, tiered acoustic timber-slat side walls,
    and warm linear recessed ceiling lights."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    ceil_z = amp_h - 0.14
    # Rear (+V glazing wall stays open above top tier for daylight) & Front (-V) teaching wall + Side (±U) walls
    wall_front_v = -amp_d * 0.5 + 0.14
    _box(b, pt(0.0, wall_front_v, amp_h * 0.5), (amp_w, 0.22, amp_h), "pdi_plaster_warm", rot)
    for su in (-1.0, 1.0):
        _box(b, pt(su * (amp_w * 0.5 - 0.10), 0.0, amp_h * 0.5), (0.18, amp_d, amp_h), "pdi_plaster_warm", rot)
        # Tiered vertical warm-oak acoustic timber-slat side walls over dark acoustic felt!
        wall_u = su * (amp_w * 0.5 - 0.22)
        _box(b, pt(wall_u, 0.2, amp_h * 0.52), (0.04, amp_d - 1.2, amp_h * 0.72), "pdi_acoustic_back", rot)
        if lod < 2:
            n_slats = 26 if lod == 0 else 14
            for si in range(n_slats):
                sv = ((si + 0.5) / n_slats - 0.5) * (amp_d - 1.6) + 0.2
                # Stepped acoustic slat lower edge rises gracefully alongside the 6 seating tiers!
                tier_z = max(0.95, 0.95 + max(0.0, (sv + amp_d * 0.18) / (amp_d * 0.68)) * 2.25)
                slat_h = max(1.6, ceil_z - 0.55 - tier_z)
                _box(b, pt(wall_u - su * 0.045, sv, tier_z + slat_h * 0.5), (0.05, 0.095, slat_h), "pdi_honey_oak", rot)
            # Warm linear acoustic wall sconces on ±U side walls
            for sv_l in (-amp_d * 0.24, 0.0, amp_d * 0.24):
                _box(b, pt(wall_u - su * 0.09, sv_l, ceil_z - 1.35), (0.06, 0.16, 0.56), "pdi_cove_warm", rot)

    # Stepped white acoustic coffer ceiling w/ warm recessed linear LED light slots
    _box(b, pt(0.0, 0.0, ceil_z + 0.08), (amp_w, amp_d, 0.14), "pdi_acoustic_offwhite", rot)
    n_c_strips = 5 if lod == 0 else (4 if lod == 1 else 3)
    for ci in range(n_c_strips):
        cv = ((ci + 0.5) / n_c_strips - 0.5) * (amp_d - 2.0)
        _box(b, pt(0.0, cv, ceil_z - 0.04), (amp_w - 2.0, 0.30, 0.08), "pdi_stone_light", rot)
        _box(b, pt(0.0, cv, ceil_z - 0.08), (amp_w - 2.4, 0.16, 0.03), "pdi_cove_warm", rot)
    # Longitudinal recessed ceiling light slots flanking central projector axis
    for su in (-amp_w * 0.26, amp_w * 0.26):
        _box(b, pt(su, 0.0, ceil_z - 0.07), (0.14, amp_d - 2.2, 0.03), "pdi_led_white", rot)

    # Front (-V) Raised Lecturer's Stage Platform, Multimedia Podium, Wide Dual Greenboard & Motorized White Screen
    stage_d = 2.6
    stage_v = wall_front_v + 0.12 + stage_d * 0.5
    stage_h = 0.32
    _box(b, pt(0.0, stage_v, stage_h * 0.5), (amp_w - 1.6, stage_d, stage_h), "pdi_oak_light", rot)
    _box(b, pt(0.0, stage_v + stage_d * 0.5, stage_h - 0.03), (amp_w - 1.6, 0.05, 0.05), "pdi_brass", rot)
    # Twin stepped access treads onto stage platform
    for su in (-amp_w * 0.36, amp_w * 0.36):
        _box(b, pt(su, stage_v + stage_d * 0.5 + 0.22, stage_h * 0.25), (1.35, 0.44, stage_h * 0.5), "pdi_oak_light", rot)

    # Wide dual matte Greenboards framing a large central Motorized White Projection Screen
    board_v = wall_front_v + 0.16
    scr_w = min(5.4, amp_w * 0.30)
    gb_each = min(4.2, (amp_w - scr_w - 3.0) * 0.5)
    for su in (-1.0, 1.0):
        gbu = su * (scr_w * 0.5 + gb_each * 0.5 + 0.28)
        _box(b, pt(gbu, board_v, stage_h + 1.85), (gb_each + 0.12, 0.06, 1.72), "pdi_steel_dark", rot)
        _box(b, pt(gbu, board_v + 0.03, stage_h + 1.85), (gb_each, 0.04, 1.60), "pdi_greenboard", rot)
        _box(b, pt(gbu, board_v + 0.06, stage_h + 1.03), (gb_each + 0.10, 0.10, 0.05), "pdi_stainless", rot)
    # Motorized white projection screen w/ overhead steel roller housing, black border & subtle lecture diagram graphic
    scr_h = min(3.35, amp_h * 0.44)
    scr_z = stage_h + 1.05 + scr_h * 0.5
    _box(b, pt(0.0, board_v + 0.12, scr_z + scr_h * 0.5 + 0.12), (scr_w + 0.38, 0.18, 0.18), "pdi_steel_dark", rot)
    _box(b, pt(0.0, board_v + 0.09, scr_z), (scr_w + 0.18, 0.04, scr_h + 0.14), "pdi_truss_black", rot)
    _box(b, pt(0.0, board_v + 0.115, scr_z), (scr_w, 0.02, scr_h), "pdi_plaster_white", rot)
    if lod < 2:
        # Refined engineering lecture slide layout projected cleanly onto the matte screen
        _box(b, pt(0.0, board_v + 0.130, scr_z + scr_h * 0.36), (scr_w * 0.88, 0.008, 0.28), "pdi_stage_led", rot)
        _box(b, pt(-scr_w * 0.22, scr_z * 0.0 + board_v + 0.130, scr_z - 0.18), (scr_w * 0.38, 0.008, scr_h * 0.48), "pdi_laptop_screen", rot)
        for li_s in range(4):
            _box(b, pt(scr_w * 0.22, board_v + 0.130, scr_z + 0.35 - li_s * 0.30), (scr_w * 0.36, 0.008, 0.075), "pdi_ink_muted", rot)

    # Lecturer's oak multimedia console podium on stage (left of center)
    pod_u = -scr_w * 0.46
    _box(b, pt(pod_u, stage_v + 0.40, stage_h + 0.50), (1.45, 0.72, 1.00), "pdi_honey_oak", rot)
    _box(b, pt(pod_u, stage_v + 0.40, stage_h + 1.02), (1.55, 0.78, 0.05), "pdi_marble_cream", rot)
    if lod < 2:
        _box(b, pt(pod_u + 0.25, stage_v + 0.35, stage_h + 1.24), (0.52, 0.05, 0.32), "pdi_steel_dark", rot)
        _box(b, pt(pod_u + 0.25, stage_v + 0.38, stage_h + 1.24), (0.46, 0.02, 0.26), "pdi_laptop_screen", rot)
        b.rod(pt(pod_u - 0.30, stage_v + 0.52, stage_h + 1.05), pt(pod_u - 0.25, stage_v + 0.38, stage_h + 1.34), 0.012, "pdi_steel_dark", n=6)

    # Ceiling-mounted Laser Projector suspended on steel drop-pole aimed squarely at motorized projection screen!
    proj_v = wall_front_v + min(6.2, amp_d * 0.48)
    proj_z = ceil_z - 1.15
    b.cylinder(pt(0.0, proj_v, (ceil_z + proj_z) * 0.5), 0.038, ceil_z - proj_z, "pdi_steel_dark", n=8 if lod == 0 else 5)
    _box(b, pt(0.0, proj_v, proj_z), (0.58, 0.50, 0.20), "pdi_plaster_white", rot)
    _box(b, pt(0.0, proj_v - 0.26, proj_z - 0.01), (0.18, 0.06, 0.14), "pdi_truss_black", rot)
    b.rod(pt(0.0, proj_v - 0.28, proj_z - 0.01), pt(0.0, proj_v - 0.32, proj_z - 0.02), 0.055, "pdi_led_cyan", n=8 if lod == 0 else 5)

    # --- 6 Stepped Concrete/Timber Tiers of Continuous Gently-Curved Honey-Oak Desks & Blue Flip-Up Seats ---
    v_tier0 = stage_v + stage_d * 0.5 + 1.05
    v_tier_end = amp_d * 0.5 - 0.55
    bowl_d = max(5.4, v_tier_end - v_tier0)
    n_tiers = 6 if lod < 2 else 4
    tier_pitch = bowl_d / n_tiers
    tier_rise = 0.40 if lod < 2 else 0.58

    # 3 seating banks separated by twin inner aisles + narrow side aisles
    inner_aisle = 1.25
    side_margin = 0.95
    center_w = min(7.2, (amp_w - 2.0 * side_margin - 2.0 * inner_aisle) * 0.44)
    wing_w = max(2.8, (amp_w - 2.0 * side_margin - 2.0 * inner_aisle - center_w) * 0.5)
    arc_sag = 0.30

    # Sleek acoustic honey-oak header frieze band above projection screen & greenboards on front (-V) wall
    _box(b, pt(0.0, wall_front_v + 0.13, ceil_z - 0.62), (amp_w - 1.2, 0.06, 0.42), "pdi_acoustic_back", rot)
    if lod < 2:
        _box(b, pt(0.0, wall_front_v + 0.16, ceil_z - 0.62), (amp_w - 1.6, 0.04, 0.10), "pdi_honey_oak", rot)
        _box(b, pt(0.0, wall_front_v + 0.16, ceil_z - 0.80), (amp_w - 1.6, 0.03, 0.04), "pdi_cove_warm", rot)

    for r in range(n_tiers):
        vr = v_tier0 + (r + 0.5) * tier_pitch
        zr = (r + 1) * tier_rise
        # Solid stepped concrete/timber riser platform across full amphitheater width
        _box(b, pt(0.0, vr, zr * 0.5), (amp_w - 0.4, tier_pitch + 0.02, zr), "pdi_floor_class", rot)
        _box(b, pt(0.0, vr - tier_pitch * 0.49, zr - 0.02), (amp_w - 0.4, 0.06, 0.04), "pdi_oak_warm", rot)
        # Warm step-nosing LEDs + dark carpet aisle runners along twin inner aisles
        for su in (-1.0, 1.0):
            au = su * (center_w * 0.5 + inner_aisle * 0.5)
            _box(b, pt(au, vr, zr + 0.008), (inner_aisle, tier_pitch + 0.02, 0.016), "pdi_carpet_aisle", rot)
            if lod < 2:
                _box(b, pt(au, vr - tier_pitch * 0.47, zr + 0.018), (inner_aisle - 0.14, 0.032, 0.014), "pdi_cove_warm", rot)

        # Curved continuous honey-oak lecture desks & royal-blue flip-up seats across 3 amphitheater banks
        banks = [
            (-center_w * 0.5, center_w * 0.5),
            (-(center_w * 0.5 + inner_aisle + wing_w), -(center_w * 0.5 + inner_aisle)),
            (center_w * 0.5 + inner_aisle, center_w * 0.5 + inner_aisle + wing_w),
        ]
        n_seg_bank = 4 if lod == 0 else (3 if lod == 1 else 2)
        for u_lo, u_hi in banks:
            bw_b = u_hi - u_lo
            seg_du = bw_b / n_seg_bank
            for ks in range(n_seg_bank):
                ua = u_lo + ks * seg_du
                ub = ua + seg_du
                um = (ua + ub) * 0.5
                # Parabolic gentle amphitheater arc bending wings slightly toward the lecturer's stage (-V)
                def _arc_dv(u_val):
                    frac = u_val / (amp_w * 0.48)
                    return -arc_sag * (frac * frac)

                dva, dvb = _arc_dv(ua), _arc_dv(ub)
                dvm = (dva + dvb) * 0.5
                seg_ang = atan2(dvb - dva, ub - ua)
                seg_len = hypot(ub - ua, dvb - dva) + 0.03
                # Continuous honey-oak desktop + modesty panel + recessed dark steel legs (cleanly below desktop!)
                v_desk = vr - tier_pitch * 0.24 + dvm
                _box(b, pt(um, v_desk, zr + 0.74), (seg_len, 0.44, 0.042), "pdi_honey_oak", rot + seg_ang)
                _box(b, pt(um, v_desk - 0.19, zr + 0.46), (seg_len, 0.03, 0.50), "pdi_oak_warm", rot + seg_ang)
                _box(b, pt(um, v_desk + 0.04, zr + 0.34), (0.055, 0.30, 0.68), "pdi_steel_dark", rot + seg_ang)

                # Royal-blue flip-up auditorium seats behind each curved desk segment!
                n_seats = max(1, int(round(seg_len / (0.62 if lod == 0 else (0.95 if lod == 1 else 1.8)))))
                s_step = seg_len / n_seats
                cs, ss = cos(seg_ang), sin(seg_ang)
                for si_k in range(n_seats):
                    s_off = ((si_k + 0.5) / n_seats - 0.5) * seg_len
                    su_p = um + s_off * cs
                    sv_p = (vr + tier_pitch * 0.18 + dvm) + s_off * ss
                    sw_s = min(0.48, s_step * 0.84)
                    # Pedestal, flip-up blue seat cushion, contoured royal-blue backrest
                    _box(b, pt(su_p, sv_p, zr + 0.22), (0.06, 0.10, 0.42), "pdi_steel_dark", rot + seg_ang)
                    _box(b, pt(su_p, sv_p - 0.08, zr + 0.44), (sw_s, 0.38, 0.07), "pdi_seat_blue", rot + seg_ang)
                    _box(b, pt(su_p, sv_p + 0.12, zr + 0.72), (sw_s, 0.08, 0.44), "pdi_seat_blue", rot + seg_ang)
                    if lod == 0:
                        _box(b, pt(su_p, sv_p + 0.12, zr + 0.96), (sw_s * 0.86, 0.065, 0.045), "pdi_seat_blue", rot + seg_ang)


def _cnc_green_center(b, cx, cy, z0, rot=0.0, lod=0):
    """Cycle 8 Smart-Manufacturing emerald-green & white enclosed CNC machining center
    w/ dark safety-glass sliding doors, visible interior spindle, swivel control pendant & stack light."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    # Heavy emerald-green base casting & crisp white upper machine enclosure
    _box(b, pt(0.0, 0.0, 0.42), (3.10, 2.25, 0.84), "pdi_cnc_green", rot)
    _box(b, pt(0.0, 0.12, 1.56), (3.04, 2.02, 1.48), "pdi_cnc_body", rot)
    _box(b, pt(0.0, 0.0, 2.34), (3.14, 2.28, 0.12), "pdi_cnc_green", rot)
    # Recessed dark machining chamber + visible stainless spindle & rotary table behind dark safety-glass doors
    _box(b, pt(-0.18, -0.82, 1.46), (1.72, 0.46, 1.18), "pdi_truss_black", rot)
    if lod < 2:
        b.cylinder(pt(-0.18, -0.70, 1.72), 0.11, 0.46, "pdi_stainless", n=8 if lod == 0 else 6)
        b.cylinder(pt(-0.18, -0.70, 1.06), 0.34, 0.16, "pdi_steel_dark", n=10 if lod == 0 else 6)
    _box(b, pt(-0.18, -1.04, 1.46), (1.68, 0.04, 1.14), "pdi_glass_clear", rot)
    for du_dr in (-0.86, 0.0, 0.50):
        _box(b, pt(-0.18 + du_dr, -1.06, 1.46), (0.06, 0.05, 1.18), "pdi_steel_dark", rot)
    # Swiveling CNC operator control pendant w/ glowing dark-navy HMI display & E-stop button
    b.rod(pt(1.22, -0.95, 1.65), pt(1.52, -1.18, 1.52), 0.032, "pdi_steel_dark", n=6)
    _box(b, pt(1.48, -1.22, 1.48), (0.58, 0.16, 0.68), "pdi_steel_dark", rot - 0.25)
    _box(b, pt(1.46, -1.30, 1.56), (0.44, 0.03, 0.34), "pdi_laptop_screen", rot - 0.25)
    if lod < 2:
        _box(b, pt(1.46, -1.32, 1.64), (0.34, 0.015, 0.045), "pdi_led_cyan", rot - 0.25)
        _box(b, pt(1.46, -1.32, 1.55), (0.28, 0.015, 0.04), "pdi_led_gold_accent", rot - 0.25)
        _box(b, pt(1.58, -1.30, 1.28), (0.07, 0.05, 0.07), "pdi_hydrant_red", rot - 0.25)
        # Side chip conveyor chute & roof status stack beacon
        _box(b, pt(-1.85, 0.20, 0.52), (0.72, 0.68, 0.82), "pdi_steel_dark", rot)
        b.cylinder(pt(1.18, -0.78, 2.58), 0.03, 0.36, "pdi_steel_dark", n=6)
        b.cylinder(pt(1.18, -0.78, 2.84), 0.055, 0.18, "pdi_exit_green", n=8)


def _welding_robot_cell(b, cx, cy, z0, rot=0.0, lod=0):
    """Cycle 8 Smart-Manufacturing orange 6-axis robotic assembly/welding cell inside
    full yellow safety perimeter fencing w/ rotary fixture jig, controller cabinet & status beacon."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    # Robot riser pedestal + articulated bright-orange 6-axis industrial robotic arm
    _box(b, pt(-0.35, 0.15, 0.34), (0.76, 0.76, 0.68), "pdi_steel_dark", rot)
    b.cylinder(pt(-0.35, 0.15, 0.84), 0.24, 0.34, "pdi_robot_orange", n=10 if lod == 0 else 6)
    p1 = pt(-0.35, 0.15, 0.96)
    p2 = pt(-0.08, -0.25, 1.88)
    p3 = pt(0.58, -0.45, 1.62)
    p4 = pt(0.76, -0.45, 1.26)
    b.rod(p1, p2, 0.125, "pdi_robot_orange", n=8 if lod == 0 else 5)
    _uv_sphere(b, p2, 0.16, "pdi_steel_dark", n=8 if lod == 0 else 5, rings=5)
    b.rod(p2, p3, 0.095, "pdi_robot_orange", n=8 if lod == 0 else 5)
    _uv_sphere(b, p3, 0.12, "pdi_steel_dark", n=8 if lod == 0 else 5, rings=5)
    b.rod(p3, p4, 0.055, "pdi_stainless", n=6)
    # Rotary welding/assembly fixture table & dark steel workpiece jig under robot wrist
    _box(b, pt(0.78, -0.42, 0.44), (1.06, 0.92, 0.88), "pdi_steel_dark", rot)
    b.cylinder(pt(0.78, -0.42, 0.92), 0.38, 0.08, "pdi_stainless", n=10 if lod == 0 else 6)
    _box(b, pt(0.78, -0.42, 1.06), (0.48, 0.36, 0.22), "pdi_cnc_body", rot + 0.35)
    # Industrial robot controller cabinet outside safety perimeter
    _box(b, pt(-1.62, -1.48, 0.72), (0.72, 0.62, 1.44), "pdi_cnc_body", rot)
    _box(b, pt(-1.62, -1.80, 1.04), (0.46, 0.03, 0.32), "pdi_laptop_screen", rot)
    # Full 4-sided industrial-yellow safety perimeter fencing w/ translucent dark safety mesh & gate light
    hw, hd = 2.05, 1.75
    fh = 1.65
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _box(b, pt(sx * hw, sy * hd, fh * 0.5), (0.08, 0.08, fh), "pdi_safety_yellow", rot)
        _box(b, pt(sx * hw, 0.0, fh - 0.06), (0.06, hd * 2.0, 0.06), "pdi_safety_yellow", rot)
        _box(b, pt(sx * hw, 0.0, 0.20), (0.06, hd * 2.0, 0.06), "pdi_safety_yellow", rot)
        if lod < 2:
            _box(b, pt(sx * hw, 0.0, fh * 0.5), (0.02, hd * 1.92, fh - 0.34), "pdi_net_mesh", rot)
    # Rear (+V) & Front (-V, with 1.1 m interlocked access doorway gap on right) yellow fence rails
    _box(b, pt(0.0, hd, fh - 0.06), (hw * 2.0, 0.06, 0.06), "pdi_safety_yellow", rot)
    _box(b, pt(0.0, hd, 0.20), (hw * 2.0, 0.06, 0.06), "pdi_safety_yellow", rot)
    _box(b, pt(-0.55, -hd, fh - 0.06), (hw * 1.45, 0.06, 0.06), "pdi_safety_yellow", rot)
    _box(b, pt(-0.55, -hd, 0.20), (hw * 1.45, 0.06, 0.06), "pdi_safety_yellow", rot)
    if lod < 2:
        _box(b, pt(0.0, hd, fh * 0.5), (hw * 1.92, 0.02, fh - 0.34), "pdi_net_mesh", rot)
        _box(b, pt(-0.55, -hd, fh * 0.5), (hw * 1.38, 0.02, fh - 0.34), "pdi_net_mesh", rot)
        # Gate post w/ status tower beacon
        _box(b, pt(0.92, -hd, fh * 0.5), (0.08, 0.08, fh), "pdi_safety_yellow", rot)
        b.cylinder(pt(0.92, -hd, fh + 0.18), 0.05, 0.26, "pdi_exit_green", n=8)


def _tool_station(b, cx, cy, z0, rot=0.0, lod=0):
    """Cycle 8 Smart-Manufacturing steel storage drawer cabinets & perforated upright tool shadow-board."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    # Heavy steel drawer cabinet (cobalt-blue & red mechanic chest) w/ warm maple butcher-block top
    _box(b, pt(-0.62, 0.0, 0.45), (1.18, 0.68, 0.90), "pdi_cobalt_cab", rot)
    _box(b, pt(0.62, 0.0, 0.45), (1.18, 0.68, 0.90), "pdi_tool_red", rot)
    _box(b, pt(0.0, 0.0, 0.925), (2.46, 0.74, 0.05), "pdi_maple_panel", rot)
    if lod < 2:
        for cu in (-0.62, 0.62):
            for dz_dr in (0.20, 0.42, 0.62, 0.80):
                _box(b, pt(cu, -0.35, dz_dr), (0.94, 0.025, 0.032), "pdi_stainless", rot)
    # Yellow-framed upright perforated steel tool shadow-board directly behind worktop
    _box(b, pt(0.0, 0.30, 1.56), (2.42, 0.06, 1.18), "pdi_safety_yellow", rot)
    _box(b, pt(0.0, 0.27, 1.56), (2.28, 0.04, 1.04), "pdi_stack_grey", rot)
    if lod == 0:
        # Neatly hung silhouetted wrenches, calipers, screwdrivers & torque bars across shadow-board
        for ti in range(9):
            tu = -0.96 + ti * 0.24
            th = 0.26 + (ti % 3) * 0.14
            _box(b, pt(tu, 0.235, 1.72 - th * 0.25), (0.042, 0.025, th), "pdi_steel_dark" if ti % 2 == 0 else "pdi_tool_red", rot)
        for ti in range(7):
            tu = -0.84 + ti * 0.28
            _box(b, pt(tu, 0.235, 1.24), (0.09, 0.025, 0.24), "pdi_truss_black", rot)


def _smart_manufacturing_hall(b, long_len, short_len, z0, fl_h, n_fl, base_rot, lod):
    """Cycle 8 Showcase: Authentic Chengdu industrial-university Smart-Manufacturing Engineering Training Hall
    (770621244): double-height bridge-crane nave w/ structural steel H-columns, twin industrial-yellow
    double-girder overhead bridge cranes w/ trolleys & hooks, green/white enclosed CNC machining centers,
    orange 6-axis robotic assembly/welding cells inside yellow perimeter safety fencing, tool shadow-boards &
    steel storage cabinets, green epoxy work bays framed by yellow pedestrian aisle striping, high-bay LED
    pendant fixtures, and 2F steel-railed observation mezzanines."""
    c0, s0 = cos(base_rot), sin(base_rot)

    def lpt(u, v, z):
        return (u * c0 - v * s0, u * s0 + v * c0, z)

    nave_h = min(fl_h * 2.0 - 0.22, fl_h * n_fl - 0.22)
    z_ceil = z0 + nave_h
    nave_w = min(30.0, short_len * 0.66)
    half_nave = nave_w * 0.5
    aisle_w = 4.6

    # Industrial subfloor slab + high-bay ceiling roof deck
    _box(b, lpt(0.0, 0.0, z0 - 0.04), (long_len, short_len, 0.08), "pdi_epoxy_lab", base_rot)
    _box(b, lpt(0.0, 0.0, z_ceil + 0.06), (long_len, short_len, 0.12), "pdi_plaster_white", base_rot)

    # Perimeter low industrial dado walls along ±V (leaving tall factory glazing open)
    for sv in (-1.0, 1.0):
        _box(b, lpt(0.0, sv * (short_len * 0.5 - 0.08), z0 + 0.62), (long_len - 0.4, 0.16, 1.24), "pdi_plaster_warm", base_rot)
        _box(b, lpt(0.0, sv * (short_len * 0.5 - 0.17), z0 + 0.08), (long_len - 0.4, 0.04, 0.16), "pdi_steel_dark", base_rot)

    # 2F Steel-Railed Observation Mezzanine Balconies flanking ±V outside the double-height crane nave!
    mezz_w = max(0.0, (short_len - nave_w) * 0.5 - 0.25)
    z_mezz = z0 + fl_h
    if mezz_w >= 2.6:
        for sv in (-1.0, 1.0):
            mv = sv * (half_nave + mezz_w * 0.5 + 0.15)
            _box(b, lpt(0.0, mv, z_mezz - 0.10), (long_len - 0.6, mezz_w, 0.20), "pdi_floor_class", base_rot)
            # Industrial safety yellow/steel mezzanine guardrail overlooking the manufacturing floor
            rv = sv * (half_nave + 0.22)
            _box(b, lpt(0.0, rv, z_mezz + 1.04), (long_len - 1.0, 0.06, 0.06), "pdi_safety_yellow", base_rot)
            _box(b, lpt(0.0, rv, z_mezz + 0.54), (long_len - 1.0, 0.04, 0.04), "pdi_steel_dark", base_rot)
            _box(b, lpt(0.0, rv, z_mezz + 0.08), (long_len - 1.0, 0.04, 0.14), "pdi_safety_yellow", base_rot)

    # Structural Steel H-Columns along ±half_nave supporting crane runway & open-web roof trusses!
    crane_z = z0 + min(nave_h - 2.65, 7.65)
    n_col_bays = max(6, int(round((long_len - 4.0) / (10.5 if lod < 2 else 18.0))))
    for ci in range(n_col_bays + 1):
        cu = (ci / n_col_bays - 0.5) * (long_len - 4.0)
        for sv in (-1.0, 1.0):
            cv = sv * half_nave
            # True steel H-column section (two flanges + central web + baseplate + crane runway corbel bracket)
            _box(b, lpt(cu, cv, z0 + nave_h * 0.5), (0.36, 0.10, nave_h), "pdi_steel_dark", base_rot)
            _box(b, lpt(cu, cv - 0.18, z0 + nave_h * 0.5), (0.38, 0.05, nave_h), "pdi_steel_dark", base_rot)
            _box(b, lpt(cu, cv + 0.18, z0 + nave_h * 0.5), (0.38, 0.05, nave_h), "pdi_steel_dark", base_rot)
            _box(b, lpt(cu, cv - sv * 0.42, crane_z - 0.36), (0.30, 0.68, 0.48), "pdi_steel_dark", base_rot)
        # Overhead open-web steel roof truss spanning across the crane nave
        _box(b, lpt(cu, 0.0, z_ceil - 0.22), (0.24, nave_w + 0.4, 0.20), "pdi_steel_dark", base_rot)
        _box(b, lpt(cu, 0.0, z_ceil - 0.96), (0.20, nave_w, 0.16), "pdi_steel_dark", base_rot)
        if lod < 2:
            n_web = 8 if lod == 0 else 4
            for wi in range(n_web):
                va = ((wi / n_web) - 0.5) * nave_w
                vb = (((wi + 1) / n_web) - 0.5) * nave_w
                z_a = z_ceil - 0.26 if wi % 2 == 0 else z_ceil - 0.92
                z_b = z_ceil - 0.92 if wi % 2 == 0 else z_ceil - 0.26
                b.rod(lpt(cu, va, z_a), lpt(cu, vb, z_b), 0.042, "pdi_steel_dark", n=4)

    # Twin continuous Industrial-Yellow Crane Runway Beams along ±(half_nave - 0.52)
    rail_v = half_nave - 0.52
    for sv in (-1.0, 1.0):
        _box(b, lpt(0.0, sv * rail_v, crane_z), (long_len - 3.6, 0.32, 0.54), "pdi_safety_yellow", base_rot)
        _box(b, lpt(0.0, sv * rail_v, crane_z + 0.30), (long_len - 3.6, 0.12, 0.08), "pdi_stainless", base_rot)

    # Bright Industrial-Yellow DOUBLE-GIRDER Overhead Bridge Cranes w/ Trolley, Cables & Hook!
    crane_us = (-4.5, 24.5) if lod < 2 else (4.0,)
    for cr_i, bu in enumerate(crane_us):
        # Twin parallel massive industrial-yellow box girders spanning full nave_w
        for du_g in (-0.78, 0.78):
            _box(b, lpt(bu + du_g, 0.0, crane_z + 0.72), (0.48, rail_v * 2.0 + 0.3, 0.82), "pdi_safety_yellow", base_rot)
            _box(b, lpt(bu + du_g, 0.0, crane_z + 1.15), (0.10, rail_v * 2.0, 0.06), "pdi_stainless", base_rot)
        # Dark-steel end trucks riding on runway beams + operator catwalk rail
        for sv in (-1.0, 1.0):
            _box(b, lpt(bu, sv * rail_v, crane_z + 0.52), (2.40, 0.48, 0.48), "pdi_steel_dark", base_rot)
        if lod < 2:
            _box(b, lpt(bu - 1.26, 0.0, crane_z + 1.65), (0.04, rail_v * 1.9, 0.05), "pdi_safety_yellow", base_rot)
        # Motorized Hoist Trolley riding on top of the twin girders + twin wire cables + hook block & steel J-hook!
        tv = -3.8 if cr_i == 0 else 4.2
        _box(b, lpt(bu, tv, crane_z + 1.38), (1.92, 1.65, 0.48), "pdi_steel_dark", base_rot)
        b.cylinder(lpt(bu, tv, crane_z + 1.66), 0.34, 1.20, "pdi_cnc_blue", n=10 if lod == 0 else 6)
        hook_z = crane_z - 1.55
        for du_c in (-0.20, 0.20):
            b.rod(lpt(bu + du_c, tv, crane_z + 1.16), lpt(bu + du_c, tv, hook_z + 0.24), 0.022, "pdi_stainless", n=5)
        _box(b, lpt(bu, tv, hook_z), (0.48, 0.24, 0.46), "pdi_safety_yellow", base_rot)
        _box(b, lpt(bu, tv, hook_z), (0.50, 0.10, 0.16), "pdi_truss_black", base_rot)
        if lod == 0:
            # Forged steel J-hook under pulley block
            b.rod(lpt(bu, tv, hook_z - 0.22), lpt(bu, tv, hook_z - 0.48), 0.045, "pdi_steel_dark", n=6)
            b.rod(lpt(bu, tv, hook_z - 0.48), lpt(bu + 0.18, tv, hook_z - 0.62), 0.042, "pdi_steel_dark", n=6)
            b.rod(lpt(bu + 0.18, tv, hook_z - 0.62), lpt(bu + 0.26, tv, hook_z - 0.44), 0.036, "pdi_steel_dark", n=6)

    # Central Pedestrian / Heavy Logistics Aisle with Bright Industrial-Yellow Striping & Crosswalk Bars!
    for sv in (-1.0, 1.0):
        _box(b, lpt(0.0, sv * aisle_w * 0.5, z0 + 0.008), (long_len - 4.0, 0.14, 0.012), "pdi_safety_yellow", base_rot)
        _box(b, lpt(0.0, sv * (aisle_w * 0.5 + 0.30), z0 + 0.008), (long_len - 4.0, 0.08, 0.012), "pdi_safety_yellow", base_rot)
    if lod < 2:
        for cw_u in (-18.0, 4.0, 26.0):
            for bar_v in (-1.4, -0.7, 0.0, 0.7, 1.4):
                _box(b, lpt(cw_u, bar_v, z0 + 0.009), (1.35, 0.34, 0.010), "pdi_safety_yellow", base_rot)

    # Green Epoxy Work Bays framed by Yellow Safety Perimeter Borders populated w/ CNCs, Robotics Cells & Tool Stations!
    bay_u_min = -long_len * 0.5 + 7.5
    bay_u_max = long_len * 0.5 - 7.5
    bay_span = max(18.0, bay_u_max - bay_u_min)
    bay_step = 8.4 if lod == 0 else (11.5 if lod == 1 else 18.0)
    n_bays = max(3, int(bay_span / bay_step))
    bay_w_pad = min(7.2, (bay_span / n_bays) - 1.1)
    bay_d_pad = max(5.2, half_nave - aisle_w * 0.5 - 1.6)

    for bi in range(n_bays):
        u = bay_u_min + ((bi + 0.5) / n_bays) * bay_span
        for sv in (-1.0, 1.0):
            vc = sv * (aisle_w * 0.5 + 0.85 + bay_d_pad * 0.5)
            face_rot = base_rot if sv > 0 else (base_rot + pi)
            # Vivid Green Epoxy Work Bay Pad framed on all 4 sides by 10 cm yellow safety border stripes!
            _box(b, lpt(u, vc, z0 + 0.007), (bay_w_pad, bay_d_pad, 0.012), "pdi_epoxy_bay", base_rot)
            _box(b, lpt(u, vc - sv * bay_d_pad * 0.5, z0 + 0.010), (bay_w_pad + 0.16, 0.10, 0.012), "pdi_safety_yellow", base_rot)
            _box(b, lpt(u, vc + sv * bay_d_pad * 0.5, z0 + 0.010), (bay_w_pad + 0.16, 0.10, 0.012), "pdi_safety_yellow", base_rot)
            for su_e in (-1.0, 1.0):
                _box(b, lpt(u + su_e * bay_w_pad * 0.5, vc, z0 + 0.010), (0.10, bay_d_pad, 0.012), "pdi_safety_yellow", base_rot)

            # Populate each work bay cleanly: alternating Green/White CNC Centers, Orange 6-Axis Robot Welding Cells & Tool Shadow-Board Stations!
            slot_type = (bi + (0 if sv > 0 else 1)) % 3
            if slot_type == 0:
                _cnc_green_center(b, *lpt(u - 1.45, vc + sv * 0.35, z0 + 0.013), rot=face_rot, lod=lod)
                if lod < 2 and bay_w_pad >= 5.6:
                    _tool_station(b, *lpt(u + 1.85, vc - sv * 0.45, z0 + 0.013), rot=face_rot, lod=lod)
            elif slot_type == 1:
                _welding_robot_cell(b, *lpt(u, vc + sv * 0.20, z0 + 0.013), rot=face_rot, lod=lod)
            else:
                _cnc_green_center(b, *lpt(u + 1.45, vc + sv * 0.35, z0 + 0.013), rot=face_rot, lod=lod)
                _tool_station(b, *lpt(u - 1.85, vc - sv * 0.45, z0 + 0.013), rot=face_rot, lod=lod)

    # High-Bay UFO/Bell LED Pendant Fixtures suspended on conduit rods beneath roof trusses!
    n_lux = max(5, int(long_len / (10.5 if lod < 2 else 18.0)))
    pend_z = z_ceil - 1.35
    for li in range(n_lux):
        lu = ((li + 0.5) / n_lux - 0.5) * (long_len - 8.0)
        for sv_p in (-half_nave * 0.58, 0.0, half_nave * 0.58):
            b.cylinder(lpt(lu, sv_p, (z_ceil + pend_z) * 0.5), 0.024, z_ceil - pend_z, "pdi_steel_dark", n=5)
            b.cylinder(lpt(lu, sv_p, pend_z + 0.08), 0.34, 0.16, "pdi_steel_dark", n=10 if lod == 0 else 6)
            b.cylinder(lpt(lu, sv_p, pend_z - 0.02), 0.30, 0.05, "pdi_led_white", n=10 if lod == 0 else 6)


def build_classroom_lab_interior(b, kind, w, d, h, floors, seed=0):
    """Realistic behind-glass & walk-in classroom / engineering lab bays for
    `dewu`/`teaching`/`curved_teaching`/`jiagong`/`jiagong_tower`/`training`/`lab`.
    Strictly inset >= 0.65 m from exterior walls for zero z-fighting."""
    _palette(b)
    lod = min(2, max(0, int(b.lod)))
    rng = Random(int(seed) + 77)

    if kind == "curved_teaching":
        _curved_teaching_interior(b, w, d, h, floors, seed, lod)
        return

    n_fl = max(1, int(floors))
    fl_h = h / n_fl
    is_lab = kind in ("jiagong", "jiagong_tower", "training", "lab")
    has_gantry = kind in ("jiagong", "training")

    # Strict interior inset (>= 0.72 m inside exterior walls) -> ZERO z-fighting
    iw = max(8.0, w - 1.50)
    id_ = max(8.0, d - 1.50)

    # Orient corridor along the longer horizontal axis
    swap = id_ > iw * 1.15
    long_len = id_ if swap else iw
    short_len = iw if swap else id_
    base_rot = pi * 0.5 if swap else 0.0
    c0, s0 = cos(base_rot), sin(base_rot)

    def lpt(u, v, z):
        return (u * c0 - v * s0, u * s0 + v * c0, z)

    # Cap floors populated in LOD 2 to keep web triangle budget lean while keeping every building populated
    floor_list = list(range(n_fl)) if lod == 0 else (list(range(min(n_fl, 4))) if lod == 1 else [0, n_fl - 1] if n_fl > 1 else [0])

    # A layout study only. Neither the seating nor the machine coordinates are surveyed.
    has_amphitheater = (kind == "dewu") and (n_fl >= 2) and (long_len >= 28.0) and (short_len >= 22.0)
    amp_w = min(20.0, long_len * 0.38)
    has_smart_hall = (kind == "training") and (n_fl >= 2) and (long_len >= 32.0) and (short_len >= 22.0)

    if has_smart_hall:
        _smart_manufacturing_hall(b, long_len, short_len, 0.10, fl_h, n_fl, base_rot, lod)

    for fl in floor_list:
        if has_smart_hall and fl in (0, 1):
            # 1F & 2F of Smart-Manufacturing Training Hall are built as the double-height bridge-crane nave + 2F mezzanines above!
            continue
        zf = 0.10 + fl * fl_h
        z_ceil = zf + fl_h - 0.22
        floor_mat = "pdi_epoxy_lab" if (is_lab and fl == 0) else "pdi_floor_class"

        # Floor slab & ceiling soffit strictly inside exterior envelope (cut out cleanly around Dewu double-height amphitheater!)
        if has_amphitheater and fl == 1:
            # Split 2F slab into 3 clean non-overlapping rectangles leaving the +V central amphitheater shaft open!
            corr_w_a = 2.8
            room_d_a = (short_len - corr_w_a - 0.8) * 0.5
            south_d = short_len * 0.5 + corr_w_a * 0.5 + 0.10
            _box(b, lpt(0.0, -short_len * 0.5 + south_d * 0.5, zf - 0.04), (long_len, south_d, 0.08), floor_mat, base_rot)
            wing_u_w = max(1.0, (long_len - amp_w) * 0.5)
            north_d = short_len - south_d
            for su in (-1.0, 1.0):
                _box(b, lpt(su * (amp_w * 0.5 + wing_u_w * 0.5), short_len * 0.5 - north_d * 0.5, zf - 0.04), (wing_u_w, north_d, 0.08), floor_mat, base_rot)
            _box(b, (0.0, 0.0, z_ceil + 0.06), (iw, id_, 0.12), "pdi_plaster_white")
        elif has_amphitheater and fl == 0:
            _box(b, (0.0, 0.0, zf - 0.04), (iw, id_, 0.08), floor_mat)
            # Split 1F ceiling soffit around the open +V central amphitheater void so 1F-2F reads full double-height!
            corr_w_a = 2.8
            south_d = short_len * 0.5 + corr_w_a * 0.5 + 0.10
            _box(b, lpt(0.0, -short_len * 0.5 + south_d * 0.5, z_ceil + 0.06), (long_len, south_d, 0.12), "pdi_plaster_white", base_rot)
            wing_u_w = max(1.0, (long_len - amp_w) * 0.5)
            north_d = short_len - south_d
            for su in (-1.0, 1.0):
                _box(b, lpt(su * (amp_w * 0.5 + wing_u_w * 0.5), short_len * 0.5 - north_d * 0.5, z_ceil + 0.06), (wing_u_w, north_d, 0.12), "pdi_plaster_white", base_rot)
        else:
            _box(b, (0.0, 0.0, zf - 0.04), (iw, id_, 0.08), floor_mat)
            _box(b, (0.0, 0.0, z_ceil + 0.06), (iw, id_, 0.12), "pdi_plaster_white")

        if is_lab and fl == 0:
            # --- Ground-Floor High-Bay Engineering Lab / Training Hall (CNC + Robotics + Workbenches + Gantry) ---
            # Perimeter low industrial dado walls & structural pilasters (leaves upper window band open!)
            for sv in (-1.0, 1.0):
                _box(b, lpt(0.0, sv * (short_len * 0.5 - 0.08), zf + 0.58), (long_len - 0.4, 0.16, 1.16), "pdi_plaster_warm", base_rot)
                _box(b, lpt(0.0, sv * (short_len * 0.5 - 0.17), zf + 0.08), (long_len - 0.4, 0.04, 0.16), "pdi_steel_dark", base_rot)
            n_pil = max(4, int(long_len / 9.5))
            for pi_i in range(n_pil + 1):
                pu = (pi_i / n_pil - 0.5) * (long_len - 1.2)
                for sv in (-1.0, 1.0):
                    _box(b, lpt(pu, sv * (short_len * 0.5 - 0.22), zf + (fl_h - 0.22) * 0.5), (0.42, 0.42, fl_h - 0.22), "pdi_stone_light", base_rot)
            # Yellow industrial safety walkway stripes along central aisle
            aisle_w = min(3.4, short_len * 0.22)
            for sv in (-1.0, 1.0):
                _box(b, lpt(0.0, sv * aisle_w * 0.5, zf + 0.008), (long_len - 2.0, 0.12, 0.012), "pdi_safety_yellow", base_rot)

            # Overhead Yellow Steel Gantry Crane Rails & Bridge Beam in jiagong / training bays!
            if has_gantry:
                g_z = z_ceil - 0.55
                rail_v = short_len * 0.5 - 1.1
                for sv in (-1.0, 1.0):
                    _box(b, lpt(0.0, sv * rail_v, g_z), (long_len - 2.4, 0.22, 0.34), "pdi_safety_yellow", base_rot)
                # Twin overhead travelling gantry bridge beams + hoist trolley
                n_bridges = 2 if long_len > 36.0 and lod < 2 else 1
                for bi in range(n_bridges):
                    bu = (-long_len * 0.18 + bi * long_len * 0.36) if n_bridges == 2 else 0.0
                    _box(b, lpt(bu, 0.0, g_z + 0.18), (0.55, rail_v * 2.0 + 0.2, 0.42), "pdi_safety_yellow", base_rot)
                    _box(b, lpt(bu, -short_len * 0.12, g_z - 0.12), (0.85, 0.78, 0.36), "pdi_steel_dark", base_rot)
                    if lod == 0:
                        b.rod(lpt(bu, -short_len * 0.12, g_z - 0.30), lpt(bu, -short_len * 0.12, g_z - 1.25), 0.025, "pdi_steel_dark", n=6)
                        _box(b, lpt(bu, -short_len * 0.12, g_z - 1.32), (0.18, 0.12, 0.22), "pdi_safety_yellow", base_rot)

            # Populate equipment bays along -V and +V sides of central aisle:
            # Mix CNC machining centers, 6-axis robotics cells, ESD workbenches, PLUS 1 glass-walled briefing classroom at +U end!
            class_end_u = long_len * 0.5 - 5.2
            lab_u_max = class_end_u - 4.8 if long_len > 26.0 else long_len * 0.5 - 2.0
            lab_u_min = -long_len * 0.5 + 2.4
            lab_span = max(6.0, lab_u_max - lab_u_min)
            bay_step = 6.2 if lod == 0 else (8.4 if lod == 1 else 13.0)
            n_bays = max(2, int(lab_span / bay_step))

            for bi in range(n_bays):
                u = lab_u_min + ((bi + 0.5) / n_bays) * lab_span
                v_north = aisle_w * 0.5 + (short_len * 0.5 - aisle_w * 0.5) * 0.52
                v_south = -v_north
                # +V side: alternating CNC machining centers & 6-axis robotics cells
                if bi % 2 == 0:
                    _cnc_machine(b, *lpt(u, v_north, zf), rot=base_rot, lod=lod)
                else:
                    _robotics_cell(b, *lpt(u, v_north, zf), rot=base_rot, lod=lod)
                # -V side: leave central bay clear for jiagong ground-floor travertine entrance foyer!
                if kind in ("jiagong", "jiagong_tower") and abs(u) < 5.2:
                    continue
                _lab_workbench(b, *lpt(u, v_south, zf), length=min(3.2, bay_step * 0.65), rot=base_rot + pi, lod=lod)

            # Cycle 5: Welcoming ground-floor travertine foyer right behind -Y entrance vestibule for jiagong
            if kind in ("jiagong", "jiagong_tower") and short_len >= 16.0:
                foyer_d = min(5.6, (short_len - aisle_w) * 0.44)
                foyer_v = -short_len * 0.5 + foyer_d * 0.5 + 0.25
                _travertine_foyer(b, *lpt(0.0, foyer_v, zf), min(9.4, long_len * 0.26), foyer_d, fl_h, rot=base_rot, lod=lod)

            # Glass-partitioned smart briefing classroom bay at +U end of lab floor
            if long_len > 26.0:
                _box(b, lpt(class_end_u - 4.2, 0.0, zf + (fl_h - 0.24) * 0.5), (0.08, short_len - 0.8, fl_h - 0.24), "pdi_glass_clear", base_rot)
                _classroom_bay(b, *lpt(class_end_u, 0.0, zf), 7.6, min(short_len - 1.2, 10.5), fl_h, rot=base_rot, lod=lod, rng=rng)

            # High-bay industrial LED fixtures & P02-09 exposed beige overhead exhaust ducts
            for sv in (-0.34, 0.34):
                _box(b, lpt(0.0, sv * short_len, z_ceil - 0.26), (long_len - 5.0, 0.48, 0.32), "pdi_duct_beige", base_rot)
            n_lx = max(3, int(long_len / (8.5 if lod < 2 else 14.0)))
            for li in range(n_lx):
                lu = ((li + 0.5) / n_lx - 0.5) * (long_len - 5.0)
                for sv in (-0.20, 0.20):
                    _box(b, lpt(lu, sv * short_len, z_ceil - 0.14), (2.4, 0.34, 0.08), "pdi_steel_dark", base_rot)
                    _box(b, lpt(lu, sv * short_len, z_ceil - 0.19), (2.2, 0.24, 0.03), "pdi_led_white", base_rot)
        else:
            # --- Standard Multi-Story Classroom / Lab Wing (Double-loaded or Single-loaded Corridor) ---
            double_loaded = short_len >= 16.5
            corr_w = 2.8 if double_loaded else 2.2
            room_d = (short_len - corr_w - 0.8) * (0.5 if double_loaded else 1.0)
            bay_pitch = 8.4 if lod == 0 else (10.5 if lod == 1 else 16.0)
            n_rooms = max(2, int((long_len - 2.0) / bay_pitch))
            room_w = (long_len - 2.0) / n_rooms

            # Corridor partition walls & ceiling LED strip
            _box(b, lpt(0.0, 0.0 if double_loaded else -short_len * 0.5 + corr_w * 0.5, z_ceil - 0.05), (long_len - 3.0, 0.18, 0.04), "pdi_led_white", base_rot)
            has_foyer = (fl == 0) and (kind in ("dewu", "teaching"))
            sides = (-1.0, 1.0) if double_loaded else (1.0,)
            for side in sides:
                v_center = side * (corr_w * 0.5 + room_d * 0.5 + 0.12) if double_loaded else (corr_w * 0.5)
                # Corridor glazed transom wall
                v_corr_wall = side * (corr_w * 0.5 + 0.08) if double_loaded else (-short_len * 0.5 + corr_w)
                _box(b, lpt(0.0, v_corr_wall, zf + 0.55), (long_len - 1.6, 0.14, 1.10), "pdi_plaster_warm", base_rot)
                for ri in range(n_rooms):
                    ru = ((ri + 0.5) / n_rooms - 0.5) * (long_len - 2.0)
                    # Skip standard bays & partition walls inside Dewu's double-height Stepped Lecture Amphitheater core!
                    if has_amphitheater and fl in (0, 1) and side > 0 and abs(ru) < amp_w * 0.52:
                        continue
                    # Inter-room partition wall
                    if ri > 0:
                        px = ((ri) / n_rooms - 0.5) * (long_len - 2.0)
                        if not (has_amphitheater and fl in (0, 1) and side > 0 and abs(px) < amp_w * 0.50):
                            _box(b, lpt(px, v_center, zf + (fl_h - 0.24) * 0.5), (0.14, room_d, fl_h - 0.24), "pdi_plaster_warm", base_rot)
                    # Cycle 5: Welcoming ground-floor travertine foyer on -Y front center bay of dewu/teaching wings!
                    if has_foyer and ri == n_rooms // 2 and (side < 0 or not double_loaded):
                        _travertine_foyer(b, *lpt(ru, v_center, zf), room_w - 0.35, room_d - 0.35, fl_h, rot=base_rot, lod=lod)
                    elif is_lab and (ri + fl) % 2 == 0:
                        # Upper-floor electronics / robotics lab bay with ESD workbenches
                        for wb_v in (-room_d * 0.22, room_d * 0.22):
                            _lab_workbench(b, *lpt(ru, v_center + wb_v, zf), length=min(3.8, room_w * 0.58), rot=base_rot, lod=lod)
                        _box(b, lpt(ru, v_center, z_ceil - 0.05), (min(3.6, room_w * 0.5), 0.16, 0.04), "pdi_led_white", base_rot)
                    else:
                        # Orient teaching wall along the inter-room partition (rot + pi/2)
                        _classroom_bay(b, *lpt(ru, v_center, zf), room_d - 0.4, room_w - 0.5, fl_h, rot=base_rot + pi * 0.5, lod=lod, rng=rng)
            # Cycle 8 Showcase: Place Dewu double-height Stepped Lecture Amphitheater in +V central core on 1F-2F!
            if has_amphitheater and fl == 0:
                v_amp = corr_w * 0.5 + room_d * 0.5 + 0.12
                _dewu_lecture_amphitheater(b, *lpt(0.0, v_amp, zf), amp_w - 0.30, room_d - 0.24, fl_h * 2.0 - 0.22, rot=base_rot, lod=lod)


# ---------------------------------------------------------------------------
# 6. Broadwell Gen-5 White Air-Dome Badminton & Ping-Pong Interior (1304965480)
# ---------------------------------------------------------------------------

def _badminton_court(b, cx, cy, z0, rot=0.0, lod=0):
    """Regulation 13.40 x 6.10 m badminton court on green-PVC mat w/ crisp white lines, posts & net."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    def quad_rot(u0, v0, uw, vd, dz, mat):
        hu, hv = uw * 0.5, vd * 0.5
        b.face(
            [pt(u0 - hu, v0 - hv, dz), pt(u0 + hu, v0 - hv, dz), pt(u0 + hu, v0 + hv, dz), pt(u0 - hu, v0 + hv, dz)],
            mat,
        )

    # Green PVC rolled sports mat (7.10 x 14.30 m)
    quad_rot(0.0, 0.0, 7.10, 14.30, 0.004, "pdi_pvc_green")

    # Crisp 40 mm white regulation badminton lines (doubles 6.10 x 13.40 m, singles 5.18 m)
    lw = 0.045
    z_ln = 0.009
    for su in (-3.03, -2.57, 2.57, 3.03):
        quad_rot(su, 0.0, lw, 13.40, z_ln, "pdi_court_line")
    for sv in (-6.68, -5.92, -1.98, 1.98, 5.92, 6.68):
        quad_rot(0.0, sv, 6.10, lw, z_ln + 0.001, "pdi_court_line")
    for sv in (-4.33, 4.33):
        quad_rot(0.0, sv, lw, 4.70, z_ln + 0.001, "pdi_court_line")

    # Weighted yellow/steel badminton net posts + top white tape + mesh net (1.55 m height)
    for su in (-3.15, 3.15):
        _box(b, pt(su + (0.14 if su > 0 else -0.14), 0.0, 0.08), (0.36, 0.24, 0.16), "pdi_safety_yellow", rot)
        b.cylinder(pt(su, 0.0, 0.78), 0.025, 1.56, "pdi_steel_dark", n=8 if lod == 0 else 5)
    # White top tape & translucent dark mesh net
    _box(b, pt(0.0, 0.0, 1.53), (6.28, 0.025, 0.065), "pdi_court_line", rot)
    _box(b, pt(0.0, 0.0, 1.14), (6.22, 0.014, 0.74), "pdi_net_mesh", rot)
    if lod == 0:
        # Side & bottom net edging tapes
        _box(b, pt(0.0, 0.0, 0.76), (6.22, 0.018, 0.03), "pdi_steel_dark", rot)


def _pingpong_table(b, cx, cy, z0, rot=0.0, lod=0):
    """Regulation 2.74 x 1.525 m navy-blue ping-pong table w/ white border, net & surround barriers."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    tw, td, th = 1.525, 2.74, 0.76
    _box(b, pt(0.0, 0.0, th), (tw, td, 0.045), "pdi_pingpong_blue", rot)
    # White border & center lines
    for su in (-tw * 0.5 + 0.02, tw * 0.5 - 0.02):
        _box(b, pt(su, 0.0, th + 0.026), (0.025, td, 0.004), "pdi_court_line", rot)
    for sv in (-td * 0.5 + 0.02, td * 0.5 - 0.02):
        _box(b, pt(0.0, sv, th + 0.026), (tw, 0.025, 0.004), "pdi_court_line", rot)
    _box(b, pt(0.0, 0.0, th + 0.027), (0.014, td, 0.004), "pdi_court_line", rot)
    # Folding steel undercarriage legs
    for su in (-0.56, 0.56):
        for sv in (-0.98, 0.98):
            _box(b, pt(su, sv, th * 0.5), (0.045, 0.045, th - 0.03), "pdi_steel_dark", rot)
    # Center net & posts (15.25 cm high)
    for su in (-tw * 0.5 - 0.10, tw * 0.5 + 0.10):
        _box(b, pt(su, 0.0, th + 0.09), (0.025, 0.025, 0.18), "pdi_steel_dark", rot)
    _box(b, pt(0.0, 0.0, th + 0.165), (tw + 0.22, 0.014, 0.022), "pdi_court_line", rot)
    if lod < 2:
        _box(b, pt(0.0, 0.0, th + 0.09), (tw + 0.20, 0.010, 0.14), "pdi_net_mesh", rot)


def build_airdome_interior(b, w=72.0, d=38.0, apex=11.6):
    """Broadwell Gen-5 White Air-Dome (1304965480, photo-verified P20) interior:
    emerald green-PVC badminton courts (#2B8E58) w/ crisp white lines, posts & nets, warm beige/sand
    central walkway (#D2C19E), ping-pong tables zone, ~2.0 m smooth grey concrete lower wainscoting
    (#8A8C8E) topped by ~2.6 m royal-blue pleated interior liner skirt (#1B3278), pure-white pleated
    inner membrane shell & acoustic ribs w/ ClearStrong® ridge skylight strip, and angled indirect
    conical LED floodlight brackets mounted along the royal-blue skirt."""
    _palette(b)
    lod = min(2, max(0, int(b.lod)))
    z0 = 0.072  # just above GROUND=0.055 in pidu_sports.py

    # --- Cushioned sports subfloor & warm beige/sand central walkway strip (P20) ---
    iw, id_ = max(24.0, w - 2.2), max(18.0, d - 2.2)
    _quad(b, 0.0, 0.0, iw, id_, z0, "pdi_pvc_surround")
    _quad(b, 0.0, 0.0, iw - 1.6, 3.2, z0 + 0.002, "pdi_dome_sand")

    # --- Emerald Green-PVC Badminton Courts (2 rows x 6 courts across west & central zone) ---
    pp_split_x = iw * 0.5 - 16.5
    badm_x0 = -iw * 0.5 + 3.0
    badm_span = max(16.0, pp_split_x - badm_x0 - 1.5)
    n_cols = max(4, min(6, int(badm_span / 8.0)))
    pitch_x = badm_span / n_cols
    court_y_off = min(9.2, id_ * 0.265)

    # Keep the south airlock axis clear of both posts and their weighted
    # feet. Spread the small offset across the west bank so mats do not lap.
    first_x = badm_x0 + pitch_x / 2
    west_last = min(n_cols - 1, int(-first_x / pitch_x))
    west_pitch = min(pitch_x, (-4.50 - first_x) / max(1, west_last))
    for ci in range(n_cols):
        cx = first_x + ci * (west_pitch if ci <= west_last else pitch_x)
        for sy in (-1.0, 1.0):
            _badminton_court(b, cx, sy * court_y_off, z0, rot=0.0, lod=lod)
        if lod < 2 and ci % 2 == 0:
            # Keep the centre of the cross-aisle free for the full length
            # of the hall. Benches and light stands occupy opposite margins.
            _box(b, (cx, -1.30, z0 + 0.44), (2.2, 0.46, 0.06), "pdi_oak_warm")
            for lx in (-0.85, 0.85):
                _box(b, (cx + lx, -1.30, z0 + 0.22), (0.06, 0.40, 0.44), "pdi_steel_dark")

    # --- Ping-Pong (Table Tennis) Zone at East (+X) End ---
    pp_x0 = pp_split_x + 2.6
    pp_x1 = iw * 0.5 - 2.8
    pp_cols = 3 if lod < 2 else 2
    pp_rows = 3 if lod == 0 else 2
    for ix in range(pp_cols):
        px = pp_x0 + ((ix + 0.5) / pp_cols) * max(4.0, pp_x1 - pp_x0)
        for iy in range(pp_rows):
            py = ((iy + 0.5) / pp_rows - 0.5) * (id_ - 7.5)
            if pp_rows == 3 and iy == 1:
                py = -3.60
            _pingpong_table(b, px, py, z0, rot=0.0, lod=lod)
    if lod < 2:
        for side in (-1, 1):
            for py, length in ((id_ * .34, 7.2), (2.45, 2.30)):
                _box(b, (pp_split_x + .6, side * py, z0 + .40), (.08, length, .78), "pdi_pingpong_blue")

    # --- P20 Smooth Medium-Grey Concrete Lower Wainscoting (~2.0 m) + Zone Divider Curtain ---
    wainscot_h = 2.00
    # South (-Y) wainscoting (leaving central airlock doorway clear at x in [-3.4, +3.4])
    for sx in (-1.0, 1.0):
        seg_w = iw * 0.5 - 3.8
        _box(b, (sx * (3.6 + seg_w * 0.5), -id_ * 0.5 + 0.30, z0 + wainscot_h * 0.5), (seg_w, 0.16, wainscot_h), "pdi_dome_concrete")
    # North (+Y) and East/West (±X) concrete wainscoting walls
    _box(b, (0.0, id_ * 0.5 - 0.30, z0 + wainscot_h * 0.5), (iw - 0.6, 0.16, wainscot_h), "pdi_dome_concrete")
    for sx in (-1.0, 1.0):
        _box(b, (sx * (iw * 0.5 - 0.30), 0.0, z0 + wainscot_h * 0.5), (0.16, id_ - 0.6, wainscot_h), "pdi_dome_concrete")
    # Crisp dark-green shuttlecock-contrast divider curtain ONLY between badminton & ping-pong zones
    for sy in (-1.0, 1.0):
        _box(b, (pp_split_x, sy * (id_ * 0.27 + 1.1), z0 + 1.28), (0.08, id_ * 0.42, 2.55), "pdi_curtain_green")

    # --- P20 Royal-Blue Pleated Lower Liner Skirt + White Pleated Inner Membrane & Acoustic Ribs ---
    def inner_dome_pt(u, v):
        px = (u - 0.5) * (w - 0.9)
        py = (v - 0.5) * (d - 0.9)
        ang_y = (v - 0.5) * pi
        cy_f = max(0.0, cos(ang_y))
        ex = abs(u - 0.5) * 2.0
        cx_f = max(0.0, cos(((ex - 0.68) / 0.32) * pi * 0.5)) if ex > 0.68 else 1.0
        arch = (cy_f ** 0.58) * (cx_f ** 0.52)
        pz = 1.0 + (apex - 1.32) * arch
        if v == 0 and abs(px) <= 2.83:
            pz = 3.39  # liner (+.06) meets the soffit, ribs rise with it
        return (px, py, pz)

    n_ribs = 15 if lod == 0 else (10 if lod == 1 else 6)
    n_arc = 20 if lod == 0 else (14 if lod == 1 else 8)
    for ri in range(1, n_ribs):
        u = ri / n_ribs
        pts = [inner_dome_pt(u, j / n_arc) for j in range(n_arc + 1)]
        for j, (p0, p1) in enumerate(zip(pts, pts[1:])):
            zm = (p0[2] + p1[2]) * 0.5
            rib_mat = "pdi_dome_blue_skirt" if zm < 4.7 else "pdi_dome_liner"
            b.rod(p0, p1, 0.11 if lod < 2 else 0.09, rib_mat, n=6 if lod == 0 else 4)
    # Longitudinal purlin ribs
    for v_purlin in (0.14, 0.28, 0.42, 0.58, 0.72, 0.86):
        pts = [inner_dome_pt(i / n_ribs, v_purlin) for i in range(1, n_ribs)]
        for p0, p1 in zip(pts, pts[1:]):
            zm = (p0[2] + p1[2]) * 0.5
            b.rod(p0, p1, 0.075, "pdi_dome_blue_skirt" if zm < 4.7 else "pdi_dome_liner", n=5 if lod == 0 else 4)
    # Inward-facing pleated liner membrane: Royal-Blue skirt (z < 4.7 m) -> Pure-White shell -> ClearStrong® skylight strip
    from pidu_sports import _airlock_stations
    us = _airlock_stations(n_ribs, w - .9)
    for u0, u1 in zip(us, us[1:]):
        for j in range(n_arc):
            v0, v1 = j / n_arc, (j + 1) / n_arc
            vm = (v0 + v1) * 0.5
            p00 = inner_dome_pt(u0, v0)
            p10 = inner_dome_pt(u1, v0)
            p11 = inner_dome_pt(u1, v1)
            p01 = inner_dome_pt(u0, v1)
            q00, q10, q11, q01 = ((p[0], p[1], p[2] + 0.06) for p in (p00, p10, p11, p01))
            z_avg = (q00[2] + q10[2] + q11[2] + q01[2]) * 0.25
            is_crown = (0.43 < vm < 0.57) and (u0 >= 1 / n_ribs and u1 <= 1 - 1 / n_ribs)
            if is_crown:
                mat_p = "pdi_led_white"
            elif z_avg < 4.75:
                mat_p = "pdi_dome_blue_skirt"
            else:
                mat_p = "pdi_dome_liner"
            b.face([q00, q01, q11, q10], mat_p)

    # --- P20 Angled Indirect Conical LED Floodlight Brackets along Royal-Blue Skirt + Pedestals ---
    n_ped = 8 if lod == 0 else (5 if lod == 1 else 3)
    for pi_i in range(n_ped):
        ux = ((pi_i + 0.5) / n_ped - 0.5) * (iw - 8.0)
        for sy in (-1.0, 1.0):
            py_wall = sy * (id_ * 0.5 - 0.55)
            if sy < 0 and abs(ux) < 4.5:
                continue
            # Wall-mounted steel bracket arm & angled upward conical LED indirect floodlight at top of concrete wall
            b.rod((ux, py_wall, z0 + 2.35), (ux, py_wall - sy * 0.72, z0 + 2.75), 0.05, "pdi_stainless", n=6)
            b.rod((ux, py_wall - sy * 0.70, z0 + 2.70), (ux, py_wall - sy * 0.96, z0 + 3.08), 0.14, "pdi_plaster_white", n=10 if lod == 0 else 6, r2=0.28)
            b.rod((ux, py_wall - sy * 0.93, z0 + 3.04), (ux, py_wall - sy * 0.98, z0 + 3.11), 0.24, "pdi_dome_uplight", n=10 if lod == 0 else 6)
            # Sleek base stanchion along wall apron
            _box(b, (ux, py_wall - sy * 0.12, z0 + 1.18), (0.12, 0.12, 2.35), "pdi_steel_dark")
        if lod < 2 and pi_i % 2 == 1:
            _box(b, (ux, 1.30, z0 + 0.16), (0.44, 0.44, 0.32), "pdi_steel_dark")
            b.cylinder((ux, 1.30, z0 + 1.38), 0.07, 2.25, "pdi_stainless", n=8)
            _box(b, (ux, 1.30, z0 + 2.54), (0.72, 0.48, 0.14), "pdi_plaster_white")
            _box(b, (ux, 1.30, z0 + 2.63), (0.64, 0.40, 0.04), "pdi_dome_uplight")


# ---------------------------------------------------------------------------
# 7. Zhiyuan Student Dormitory Interiors (致远居, dorm)
# ---------------------------------------------------------------------------

def _loft_bed_desk_unit(b, cx, cy, z0, unit_len=4.00, rot=0.0, lod=0, quilt_mat="pdi_quilt_blue", showcase=False, rng=None):
    """Procured CDTU Pidu modular `上床下桌` combo unit (N5100012026001012: 4000 x 900 x 2160 mm):
    two steel-and-oak loft beds w/ upper guardrails, plump pillows & folded quilts flanking a central
    stepped cabinet-staircase, integrated lower wardrobes, bookshelves, open laptops, brass study lamps
    & ergonomic chairs."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z0 + z)

    L = max(2.20, min(4.00, float(unit_len)))
    hl = L * 0.5
    bed_z = 1.78
    # Vertical steel corner & mid-span posts (exact 2.16 m height x 0.90 m depth)
    if lod < 2:
        post_us = (-hl + 0.04, -0.26, 0.26, hl - 0.04) if L >= 3.4 else (-hl + 0.04, hl - 0.04)
        for su in post_us:
            for sv in (-0.43, 0.43):
                _box(b, pt(su, sv, 1.08), (0.045, 0.045, 2.16), "pdi_steel_dark", rot)
    else:
        for su in (-hl + 0.06, hl - 0.06):
            _box(b, pt(su, 0.0, 1.08), (0.06, 0.86, 2.16), "pdi_steel_dark", rot)

    # Upper loft bed deck(s), mattresses, pillows, folded quilts & safety guardrails (0.90 m depth)
    _box(b, pt(0.0, 0.0, bed_z), (L - 0.04, 0.90, 0.08), "pdi_birch", rot)
    if L >= 3.4:
        berth_l = (L - 0.58) * 0.5
        for side in (-1.0, 1.0):
            bu = side * (0.28 + berth_l * 0.5)
            # Mattress, plump white pillow at outer head end & folded quilt
            _box(b, pt(bu, 0.0, bed_z + 0.10), (berth_l - 0.06, 0.84, 0.12), "pdi_bed_sheet", rot)
            _box(b, pt(bu - side * 0.24, 0.0, bed_z + 0.19), (berth_l * 0.52, 0.80, 0.09), quilt_mat, rot)
            if lod < 2:
                _box(b, pt(bu + side * (berth_l * 0.34), 0.0, bed_z + 0.21), (0.36, 0.58, 0.11), "pdi_pillow_white", rot)
            # Upper safety guardrail (top + lower horizontal rails + vertical balusters in showcase/lod0)
            _box(b, pt(bu, -0.43, bed_z + 0.36), (berth_l * 0.82, 0.032, 0.035), "pdi_steel_dark", rot)
            _box(b, pt(bu, -0.43, bed_z + 0.20), (berth_l * 0.82, 0.026, 0.026), "pdi_steel_dark", rot)
            if showcase and lod == 0:
                for b_off in (-0.32, 0.0, 0.32):
                    _box(b, pt(bu + b_off * berth_l, -0.43, bed_z + 0.22), (0.024, 0.024, 0.32), "pdi_steel_dark", rot)

        # Central Stepped Cabinet Stairs (踏步储物柜楼梯: steps climb cleanly from aisle (-v) up to loft (+v)!)
        if lod < 2:
            # 4 non-overlapping ascending stair-cabinet treads: st=0 nearest aisle (low), st=3 nearest wall (tall)
            step_d = 0.84 / 4.0
            for st in range(4):
                st_h = (st + 1) * 0.435
                st_v = -0.42 + (st + 0.5) * step_d
                _box(b, pt(0.0, st_v, st_h * 0.5), (0.48, step_d - 0.008, st_h), "pdi_birch", rot)
                # Drawer pull handle on front riser face of each stair cabinet
                _box(b, pt(0.0, st_v - step_d * 0.5 - 0.008, st_h - 0.20), (0.20, 0.018, 0.024), "pdi_steel_dark", rot)
        else:
            _box(b, pt(0.0, 0.0, 0.88), (0.48, 0.86, 1.76), "pdi_birch", rot)

        # Twin lower study desks + bookshelves + wardrobes + open laptops + study lamps + ergonomic chairs
        for side in (-1.0, 1.0):
            du = side * (0.28 + berth_l * 0.36)
            wu = side * (hl - 0.32)
            desk_l = berth_l - 0.56
            _box(b, pt(wu, 0.0, 0.88), (0.52, 0.86, 1.76), "pdi_birch", rot)
            if lod < 2:
                _box(b, pt(wu, -0.44, 0.92), (0.03, 0.03, 0.26), "pdi_stainless", rot)
            _box(b, pt(du, 0.0, 0.75), (desk_l, 0.76, 0.045), "pdi_oak_light", rot)
            # Overhead bookshelf hutch populated with small book blocks
            _box(b, pt(du, 0.26, 1.18), (desk_l - 0.04, 0.24, 0.44), "pdi_birch", rot)
            if (showcase or (lod == 0 and side > 0)) and lod < 2:
                n_bk = 4 if showcase else 2
                for bk in range(n_bk):
                    bu_k = du + ((bk + 0.5) / n_bk - 0.5) * (desk_l - 0.16)
                    bm = _BOOK_MATS[(bk + (rng.randrange(6) if rng else 0)) % len(_BOOK_MATS)]
                    _box(b, pt(bu_k, 0.22, 1.24), (0.14, 0.18, 0.24), bm, rot)
            # Warm glowing study desk lamp
            _box(b, pt(du + side * 0.30, 0.08, 0.96), (0.035, 0.035, 0.36), "pdi_brass", rot)
            _box(b, pt(du + side * 0.24, 0.06, 1.15), (0.22, 0.11, 0.055), "pdi_lamp_warm", rot)
            # Open sleek laptop on study desk w/ dark-blue IDE/wallpaper graphics (showcase + lod 0)
            if showcase or (lod == 0 and side < 0):
                lx_lp = du - side * 0.10
                _box(b, pt(lx_lp, -0.04, 0.785), (0.34, 0.23, 0.018), "pdi_steel_dark", rot)
                _box(b, pt(lx_lp, -0.03, 0.795), (0.29, 0.11, 0.004), "pdi_truss_black", rot)
                # Slightly reclined screen lid w/ deep navy IDE UI (sidebar + cyan/amber code lines + taskbar!)
                _box(b, pt(lx_lp, 0.095, 0.895), (0.34, 0.016, 0.22), "pdi_steel_dark", rot)
                _box(b, pt(lx_lp, 0.084, 0.895), (0.31, 0.008, 0.19), "pdi_laptop_screen", rot)
                if showcase:
                    _box(b, pt(lx_lp - 0.115, 0.078, 0.895), (0.065, 0.004, 0.175), "pdi_truss_black", rot)
                    _box(b, pt(lx_lp + 0.03, 0.078, 0.955), (0.19, 0.004, 0.014), "pdi_led_cyan", rot)
                    _box(b, pt(lx_lp + 0.01, 0.078, 0.925), (0.15, 0.004, 0.010), "pdi_led_gold_accent", rot)
                    _box(b, pt(lx_lp + 0.025, 0.078, 0.898), (0.17, 0.004, 0.010), "pdi_smart_screen", rot)
                    _box(b, pt(lx_lp - 0.005, 0.078, 0.872), (0.12, 0.004, 0.010), "pdi_led_cyan", rot)
                    _box(b, pt(lx_lp + 0.02, 0.078, 0.846), (0.16, 0.004, 0.010), "pdi_led_gold_accent", rot)
            # Softly curved ergonomic study chair (contoured reclined backrest + 5-star caster wheelbase in showcase/lod0)
            if lod == 0:
                # Waterfall-front cushioned seat pan + dark under-shell
                _box(b, pt(du, -0.48, 0.445), (0.43, 0.41, 0.052), "pdi_chair_sky", rot)
                _box(b, pt(du, -0.48, 0.415), (0.39, 0.37, 0.022), "pdi_truss_black", rot)
                b.rod(pt(du - 0.19, -0.28, 0.445), pt(du + 0.19, -0.28, 0.445), 0.026, "pdi_chair_sky", n=6)
                # Curved dark-steel lumbar spine bracket connecting seat to gently reclined contoured backrest
                b.rod(pt(du, -0.58, 0.42), pt(du, -0.68, 0.56), 0.022, "pdi_truss_black", n=6)
                # 3-segment softly curved & reclined ergonomic shell backrest w/ side bolsters + rounded top crest
                _box(b, pt(du, -0.68, 0.62), (0.38, 0.042, 0.16), "pdi_chair_sky", rot)
                _box(b, pt(du, -0.70, 0.77), (0.41, 0.040, 0.16), "pdi_chair_sky", rot)
                _box(b, pt(du, -0.72, 0.90), (0.37, 0.036, 0.11), "pdi_chair_sky", rot)
                b.rod(pt(du - 0.17, -0.72, 0.955), pt(du + 0.17, -0.72, 0.955), 0.024, "pdi_chair_sky", n=6)
                for su_ch in (-1.0, 1.0):
                    # Contoured wrap-around lumbar side bolsters curving gently forward
                    _box(b, pt(du + su_ch * 0.195, -0.675, 0.76), (0.045, 0.068, 0.34), "pdi_chair_sky", rot + su_ch * 0.28)
                if showcase:
                    # True 5-star caster wheelbase + pneumatic gas lift cylinder + sleek curved armrests
                    b.cylinder(pt(du, -0.48, 0.24), 0.028, 0.36, "pdi_steel_dark", n=8)
                    for ai_c in range(5):
                        aa = tau * ai_c / 5.0
                        tip = pt(du + 0.26 * cos(aa), -0.48 + 0.26 * sin(aa), 0.045)
                        b.rod(pt(du, -0.48, 0.085), tip, 0.018, "pdi_truss_black", n=5)
                        b.cylinder((tip[0], tip[1], z0 + 0.025), 0.024, 0.042, "pdi_steel_dark", n=6)
                    for su_ch in (-1.0, 1.0):
                        b.rod(pt(du + su_ch * 0.21, -0.48, 0.44), pt(du + su_ch * 0.23, -0.48, 0.62), 0.014, "pdi_truss_black", n=5)
                        b.rod(pt(du + su_ch * 0.23, -0.35, 0.62), pt(du + su_ch * 0.23, -0.62, 0.62), 0.016, "pdi_truss_black", n=5)
                else:
                    _box(b, pt(du, -0.48, 0.22), (0.06, 0.06, 0.42), "pdi_steel_dark", rot)
    else:
        _box(b, pt(0.0, 0.0, bed_z + 0.10), (L - 0.12, 0.84, 0.12), "pdi_bed_sheet", rot)
        _box(b, pt(-0.30, 0.0, bed_z + 0.19), (L * 0.48, 0.80, 0.08), quilt_mat, rot)
        _box(b, pt(0.0, -0.43, bed_z + 0.28), (L * 0.72, 0.035, 0.28), "pdi_steel_dark", rot)
        _box(b, pt(-hl + 0.34, 0.0, 0.88), (0.56, 0.86, 1.76), "pdi_birch", rot)
        _box(b, pt(0.28, 0.0, 0.75), (L - 0.72, 0.76, 0.045), "pdi_oak_light", rot)
        _box(b, pt(0.45, 0.06, 1.15), (0.24, 0.12, 0.06), "pdi_lamp_warm", rot)


def _dorm_balcony_fitout(b, cx, cy_door, z0, bay_w, fl_h, side_sgn, rot=0.0, lod=0, showcase=False):
    """Balcony sliding glass doors w/ translucent sheer curtains, compact balcony washing machine
    & stainless overhead clothes-drying rod (visible from both room interior & outside balcony)."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy_door + u * s + v * c, z0 + z)

    door_h = min(2.38, fl_h - 0.65)
    # Sliding balcony glass door track & transom frame
    _box(b, pt(0.0, 0.0, door_h + 0.03), (bay_w - 0.24, 0.08, 0.06), "pdi_steel_dark", rot)
    for su in (-0.48, 0.0, 0.48):
        _box(b, pt(su * (bay_w - 0.28), 0.0, door_h * 0.5), (0.055, 0.07, door_h), "pdi_steel_dark", rot)
    _box(b, pt(0.0, 0.0, door_h * 0.5), (bay_w - 0.36, 0.022, door_h - 0.06), "pdi_glass_clear", rot)

    # Overhead stainless curtain rod & gathered translucent sheer curtains flanking balcony doors
    in_v = -side_sgn * 0.14
    b.rod(pt(-(bay_w * 0.46), in_v, door_h + 0.18), pt(bay_w * 0.46, in_v, door_h + 0.18), 0.016, "pdi_stainless", n=6)
    n_pleats = 4 if (showcase and lod == 0) else 2
    for su in (-1.0, 1.0):
        for pk in range(n_pleats):
            pu = su * (bay_w * 0.44 - pk * 0.16)
            pv = in_v + (0.03 if pk % 2 == 0 else -0.03)
            b.cylinder(pt(pu, pv, (door_h + 0.14) * 0.5), 0.085, door_h + 0.10, "pdi_curtain_sheer", n=8 if lod == 0 else 5)

    # Compact balcony washing machine (outside glass door on tiled balcony nook, visible from room!)
    out_v = side_sgn * 0.58
    wm_u = bay_w * 0.26
    _box(b, pt(wm_u, out_v, 0.425), (0.58, 0.58, 0.85), "pdi_cnc_body", rot)
    _box(b, pt(wm_u, out_v - side_sgn * 0.295, 0.74), (0.54, 0.025, 0.16), "pdi_cnc_blue", rot)
    b.rod(pt(wm_u, out_v - side_sgn * 0.28, 0.41), pt(wm_u, out_v - side_sgn * 0.315, 0.41), 0.19, "pdi_truss_black", n=12 if lod == 0 else 6)
    b.rod(pt(wm_u, out_v - side_sgn * 0.305, 0.41), pt(wm_u, out_v - side_sgn * 0.325, 0.41), 0.13, "pdi_steel_dark", n=10 if lod == 0 else 6)

    # Stainless overhead clothes-drying rod (晾衣杆) suspended on twin balcony brackets + hanging shirts
    rod_z = min(fl_h - 0.56, 2.74)
    b.rod(pt(-(bay_w * 0.38), out_v, rod_z), pt(bay_w * 0.38, out_v, rod_z), 0.018, "pdi_stainless", n=6)
    for su in (-0.34, 0.34):
        b.rod(pt(su * bay_w, out_v, rod_z), pt(su * bay_w, out_v, fl_h - 0.22), 0.012, "pdi_stainless", n=4)
    if lod == 0 and showcase:
        # Tapered T-shirt / collared shirt silhouettes hanging on thin triangular wire coat hangers (zero rigid rectangles!)
        garment_specs = (
            (-0.88, 0.56, "pdi_bed_sheet"),
            (-0.34, 0.62, "pdi_chair_sky"),
            (0.20, 0.52, "pdi_quilt_warm"),
        )
        for gu, g_len, g_mat in garment_specs:
            # Thin stainless wire coat hanger (hook + sloped shoulder bars + lower tie bar)
            b.rod(pt(gu, out_v, rod_z - 0.01), pt(gu, out_v, rod_z - 0.09), 0.005, "pdi_stainless", n=4)
            b.rod(pt(gu, out_v, rod_z - 0.09), pt(gu - 0.19, out_v, rod_z - 0.17), 0.005, "pdi_stainless", n=4)
            b.rod(pt(gu, out_v, rod_z - 0.09), pt(gu + 0.19, out_v, rod_z - 0.17), 0.005, "pdi_stainless", n=4)
            b.rod(pt(gu - 0.18, out_v, rod_z - 0.17), pt(gu + 0.18, out_v, rod_z - 0.17), 0.004, "pdi_stainless", n=4)
            # Softly draped tapered shirt body (upper sloped shoulders -> gently narrowed waist -> relaxed hem)
            z_sh = rod_z - 0.17
            z_mid = z_sh - g_len * 0.45
            z_hem = z_sh - g_len
            for dv_f in (-0.022, 0.022):
                # Front & rear draped cloth panels forming tapered shirt silhouette w/ collar notch
                b.face([
                    pt(gu - 0.18, out_v + dv_f, z_sh - 0.02),
                    pt(gu - 0.06, out_v + dv_f, z_sh + 0.03),
                    pt(gu + 0.06, out_v + dv_f, z_sh + 0.03),
                    pt(gu + 0.18, out_v + dv_f, z_sh - 0.02),
                ], g_mat)
                b.face([
                    pt(gu - 0.18, out_v + dv_f, z_sh - 0.02),
                    pt(gu + 0.18, out_v + dv_f, z_sh - 0.02),
                    pt(gu + 0.155, out_v + dv_f, z_mid),
                    pt(gu - 0.155, out_v + dv_f, z_mid),
                ], g_mat)
                b.face([
                    pt(gu - 0.155, out_v + dv_f, z_mid),
                    pt(gu + 0.155, out_v + dv_f, z_mid),
                    pt(gu + 0.165, out_v + dv_f, z_hem),
                    pt(gu - 0.165, out_v + dv_f, z_hem),
                ], g_mat)
            # Side seam gussets & angled drooping short sleeves on left & right shoulders
            _box(b, pt(gu, out_v, (z_sh + z_hem) * 0.5 - 0.01), (0.31, 0.038, g_len - 0.03), g_mat, rot)
            for su_sl in (-1.0, 1.0):
                b.rod(
                    pt(gu + su_sl * 0.16, out_v, z_sh - 0.04),
                    pt(gu + su_sl * 0.25, out_v, z_sh - 0.19),
                    0.048,
                    g_mat,
                    n=6,
                )


def build_dorm_room_interior(b, w, d, h, floors, seed=0):
    """Zhiyuan Student Dormitory (致远居) interiors:
      - 1F ground-floor turnstile foyer, houseparent duty desk & mailbox/parcel locker alcove
      - Upper floors (2F..floors) `上床下桌` loft-bed/desk modules + warm study lamps behind balcony glass.
    Strictly inset >= 0.70 m inside exterior walls for zero z-fighting."""
    _palette(b)
    lod = min(2, max(0, int(b.lod)))
    n_fl = max(2, int(floors))
    fl_h = h / n_fl
    rng = Random(int(seed) + 515)

    iw = max(10.0, w - 1.50)
    id_ = max(9.0, d - 1.50)

    # Orient rooms along the longer horizontal axis
    swap = id_ > iw * 1.15
    long_len = id_ if swap else iw
    short_len = iw if swap else id_
    base_rot = pi * 0.5 if swap else 0.0
    c0, s0 = cos(base_rot), sin(base_rot)

    def lpt(u, v, z):
        return (u * c0 - v * s0, u * s0 + v * c0, z)

    # --- 1F Ground-Floor Entrance Foyer (Turnstiles + Duty Desk + Mailbox/Parcel Alcove) ---
    z1 = 0.10
    z1_ceil = fl_h - 0.22
    foyer_w = min(14.0, long_len - 2.0)
    foyer_d = short_len - 0.6
    _box(b, lpt(0.0, 0.0, z1 - 0.04), (long_len, short_len, 0.08), "pdi_terrazzo", base_rot)
    _box(b, lpt(0.0, 0.0, z1_ceil + 0.06), (foyer_w, foyer_d, 0.12), "pdi_plaster_white", base_rot)

    # Security face-recognition turnstile gates near -V entrance lobby
    n_gates = 4 if lod < 2 else 3
    gate_y = -foyer_d * 0.24
    for gi in range(n_gates + 1):
        gx = (gi / n_gates - 0.5) * 4.4
        _box(b, lpt(gx, gate_y, z1 + 0.50), (0.20, 1.24, 1.00), "pdi_stainless", base_rot)
        _box(b, lpt(gx, gate_y - 0.63, z1 + 0.86), (0.14, 0.03, 0.10), "pdi_exit_green", base_rot)
        if gi < n_gates and lod < 2:
            _box(b, lpt(gx + 0.55, gate_y, z1 + 0.54), (0.82, 0.025, 0.56), "pdi_glass_clear", base_rot)

    # P02-33/34 `成工之家` Honey-Oak Reception Counter & Houseparent Duty Desk on left (-U) of foyer
    _box(b, lpt(-foyer_w * 0.34, -foyer_d * 0.12, z1 + 0.52), (2.4, 3.2, 1.04), "pdi_honey_oak", base_rot)
    _box(b, lpt(-foyer_w * 0.22, -foyer_d * 0.12, z1 + 1.65), (0.06, 2.8, 1.18), "pdi_glass_clear", base_rot)
    _box(b, lpt(-foyer_w * 0.34, -foyer_d * 0.12, z1 + 2.30), (2.4, 3.2, 0.16), "pdi_plaster_warm", base_rot)
    # Royal-blue `成工之家` signage fascia above honey-oak counter (P02-33)
    _box(b, lpt(-foyer_w * 0.21, -foyer_d * 0.12, z1 + 2.30), (0.06, 2.6, 0.36), "pdi_seat_blue", base_rot)

    # P02-33/34 Oak Cube Bookcase, Grey-Fabric Loveseats, 4-Tier Newspaper Rack, Vending + Power-Bank Kiosk & Fire Hydrant
    if lod < 2:
        # 3x3 honey-oak cube bookcase & 4-tier oak newspaper rack along rear (+V) lobby lounge wall
        bk_v = foyer_d * 0.30
        _box(b, lpt(-2.8, bk_v, z1 + 0.90), (2.2, 0.40, 1.80), "pdi_honey_oak", base_rot)
        for ci_b in (-0.65, 0.0, 0.65):
            for cz_b in (0.45, 0.95, 1.45):
                _box(b, lpt(-2.8 + ci_b, bk_v - 0.12, z1 + cz_b), (0.46, 0.24, 0.32), _BOOK_MATS[(int(cz_b * 5) + int(abs(ci_b * 3))) % len(_BOOK_MATS)], base_rot)
        # 4-tier honey-oak newspaper/magazine display rack
        _box(b, lpt(0.2, bk_v, z1 + 0.72), (1.15, 0.38, 1.44), "pdi_honey_oak", base_rot)
        for nr in range(4):
            _box(b, lpt(0.2, bk_v - 0.18, z1 + 0.32 + nr * 0.30), (0.98, 0.04, 0.22), "pdi_parchment", base_rot)
        # Paired grey-fabric oak-framed lounge loveseats & coffee table
        for lx_s in (-2.2, 2.2):
            _box(b, lpt(lx_s, foyer_d * 0.08, z1 + 0.22), (1.55, 0.72, 0.38), "pdi_honey_oak", base_rot)
            _box(b, lpt(lx_s, foyer_d * 0.08, z1 + 0.44), (1.46, 0.66, 0.14), "pdi_sofa_grey", base_rot)
            _box(b, lpt(lx_s, foyer_d * 0.08 + 0.28, z1 + 0.72), (1.46, 0.16, 0.48), "pdi_sofa_grey", base_rot)
        # White vending machine + blue/white shared power-bank kiosk beside parcel lockers (P02-34!)
        _box(b, lpt(foyer_w * 0.34, foyer_d * 0.24, z1 + 0.96), (0.82, 1.12, 1.92), "pdi_plaster_white", base_rot)
        _box(b, lpt(foyer_w * 0.34 - 0.42, foyer_d * 0.24, z1 + 1.12), (0.04, 0.86, 1.18), "pdi_glass_clear", base_rot)
        _box(b, lpt(foyer_w * 0.34 - 0.36, foyer_d * 0.24, z1 + 1.12), (0.04, 0.78, 1.10), "pdi_led_white", base_rot)
        # Blue/white shared power-bank rental kiosk
        _box(b, lpt(foyer_w * 0.34, foyer_d * 0.38, z1 + 0.68), (0.42, 0.46, 1.36), "pdi_plaster_white", base_rot)
        _box(b, lpt(foyer_w * 0.34 - 0.22, foyer_d * 0.38, z1 + 1.04), (0.03, 0.36, 0.42), "pdi_seat_blue", base_rot)
        # Bright-red recessed wall fire-hydrant box (#C81E24, P02-34!)
        _box(b, lpt(-foyer_w * 0.45, foyer_d * 0.28, z1 + 1.08), (0.26, 0.74, 1.12), "pdi_hydrant_red", base_rot)
        _box(b, lpt(-foyer_w * 0.45 + 0.14, foyer_d * 0.28, z1 + 1.24), (0.02, 0.52, 0.44), "pdi_glass_clear", base_rot)

    # Mailbox & Express-Parcel Locker Alcove on right (+U) of foyer
    locker_u = foyer_w * 0.34
    _box(b, lpt(locker_u, -foyer_d * 0.08, z1 + 1.08), (0.62, 4.6, 2.16), "pdi_cnc_blue", base_rot)
    if lod < 2:
        # Modular locker doors & parcel pickup touchscreen
        _box(b, lpt(locker_u - 0.32, -foyer_d * 0.08, z1 + 1.38), (0.03, 0.56, 0.42), "pdi_smart_screen", base_rot)
        for lk in range(-2, 3):
            if lk == 0:
                continue
            _box(b, lpt(locker_u - 0.32, -foyer_d * 0.08 + lk * 0.88, z1 + 1.08), (0.03, 0.78, 1.92), "pdi_cnc_body", base_rot)

    # Foyer ceiling linear LED lights
    for ly in (-foyer_d * 0.26, 0.0, foyer_d * 0.26):
        _box(b, lpt(0.0, ly, z1_ceil - 0.05), (foyer_w - 2.4, 0.16, 0.04), "pdi_led_white", base_rot)

    # --- Upper Floors (2F..floors): Student Dorm Rooms (`上床下桌` Loft-Bed + Study Desk) ---
    bay_w = 3.8
    n_bays = max(3, int(round((long_len - 1.4) / bay_w)))
    step_u = (long_len - 1.4) / n_bays
    corr_w = 2.0
    room_d = max(3.6, (short_len - corr_w - 0.6) * 0.5)

    upper_floors = list(range(1, n_fl)) if lod == 0 else (list(range(1, n_fl, 1)) if lod == 1 else [1, n_fl - 1])
    for fl in upper_floors:
        zf = 0.08 + fl * fl_h
        z_ceil = zf + fl_h - 0.20
        _box(b, lpt(0.0, 0.0, zf - 0.06), (long_len, short_len, 0.12), "pdi_floor_class", base_rot)
        for bi in range(n_bays):
            # Skip central stair bay on long wings (matches pidu_facades._dorm)
            if bi == n_bays // 2 and n_bays >= 7:
                continue
            # On LOD 2, sample alternating bays to keep web triangle counts lean
            if lod == 2 and (bi + fl) % 2 == 1:
                continue
            u = ((bi + 0.5) / n_bays - 0.5) * (long_len - 1.4)
            is_showcase_bay = (fl == 1) and (bi == max(0, n_bays // 2 - 1))
            for side in (-1.0, 1.0):
                vc = side * (corr_w * 0.5 + room_d * 0.5 + 0.15)
                is_detail_room = is_showcase_bay and (side < 0)
                # Room partition walls
                if bi > 0:
                    pu = (bi / n_bays - 0.5) * (long_len - 1.4)
                    _box(b, lpt(pu, vc, zf + (fl_h - 0.20) * 0.5), (0.12, room_d, fl_h - 0.20), "pdi_plaster_warm", base_rot)
                if is_detail_room:
                    # Enclose ceiling soffit & corridor entry wall on showcase room for photorealistic interior audit
                    _box(b, lpt(u, vc, z_ceil + 0.06), (step_u, room_d, 0.12), "pdi_plaster_white", base_rot)
                    pu_r = ((bi + 1) / n_bays - 0.5) * (long_len - 1.4)
                    _box(b, lpt(pu_r, vc, zf + (fl_h - 0.20) * 0.5), (0.12, room_d, fl_h - 0.20), "pdi_plaster_warm", base_rot)
                    # Wall-mounted split AC indoor unit near balcony
                    _box(b, lpt(u - step_u * 0.42, vc + side * (room_d * 0.22), zf + 2.55), (0.22, 0.88, 0.28), "pdi_plaster_white", base_rot)

                # Shift twin 4000 x 900 x 2160 mm `上床下桌` units cleanly inward so outer 1.5 m stays a sunlit balcony nook!
                has_balcony = (lod < 2) and (room_d >= 5.6)
                v_bed = vc - side * (0.68 if has_balcony else 0.0)
                unit_l = min(4.00, room_d - (1.85 if has_balcony else 0.60))
                u_off = min(step_u * 0.34, step_u * 0.5 - 0.55)
                q_mat = "pdi_quilt_blue" if rng.random() < 0.6 else "pdi_quilt_warm"
                _loft_bed_desk_unit(b, *lpt(u - u_off, v_bed, zf), unit_len=unit_l, rot=base_rot + pi * 0.5, lod=lod, quilt_mat=q_mat, showcase=is_detail_room, rng=rng)
                if lod < 2:
                    q_mat2 = "pdi_quilt_warm" if q_mat == "pdi_quilt_blue" else "pdi_quilt_blue"
                    _loft_bed_desk_unit(b, *lpt(u + u_off, v_bed, zf), unit_len=unit_l, rot=base_rot - pi * 0.5, lod=lod, quilt_mat=q_mat2, showcase=is_detail_room, rng=rng)
                # Balcony sliding doors, sheer curtains, compact washing machine & clothes-drying rod
                if has_balcony and (is_detail_room or (fl <= 2 and bi % 2 == 0)):
                    v_door = side * (corr_w * 0.5 + room_d - 1.15)
                    bx_d, by_d, _ = lpt(u, v_door, zf)
                    _dorm_balcony_fitout(b, bx_d, by_d, zf, step_u - 0.16, fl_h, side, rot=base_rot, lod=lod, showcase=is_detail_room)
                # Room ceiling LED bar
                _box(b, lpt(u, v_bed, z_ceil - 0.04), (1.35, 0.12, 0.04), "pdi_led_white", base_rot)
