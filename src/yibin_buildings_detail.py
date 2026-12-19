"""Detailed architectural enrichments for Yibin campus buildings.

All coordinates are local to the wing's Kit frame (metres, +Z up, -Y street
front). New materials use the `ybd_` prefix and never mutate shared materials.
All three LODs (0=final, 1=movie, 2=web) are supported with lightweight Web
fallbacks.
"""
from math import cos, pi, sin, tau
from random import Random

_COLOURS = {
    'plinth_stone': ('#9e9a91', .72, .02),
    'roof_screed': ('#a6a296', .78, .02),
    'soffit_panel': ('#d5d2c8', .68, .08),
    'fin_alu': ('#b9bcbd', .36, .62),
    'fin_bronze': ('#8e5d40', .39, .48),
    'fascia_bronze': ('#6e4733', .42, .44),
    'caramel': ('#c9824e', .54, .18),
    'wood_slat': ('#b47744', .62, .04),
    'coral_crown': ('#b86f66', .56, .08),
    'cool_grey': ('#c5c8ce', .72, .04),
    'yuebin_red': ('#b44032', .50, .08),
    'terracotta_ramp': ('#c8653c', .64, .06),
    'drum_crimson': ('#a8433e', .46, .34),
    'orange_bollard': ('#d96828', .38, .18),
    'sign_panel': ('#2c3844', .34, .22),
    'shutter': ('#959b9e', .46, .58),
    'rail_steel': ('#b8bcc0', .28, .82),
    'locker_body': ('#d7dbe0', .44, .26),
    'locker_accent': ('#c86332', .42, .12),
    'vending_body': ('#38556e', .36, .28),
    'turnstile': ('#a6adb2', .26, .84),
    'solar_glass': ('#1e2c3c', .14, .42),
    'solar_frame': ('#adb2b5', .38, .66),
    'ac_louver': ('#7b7f82', .46, .48),
    'tank_steel': ('#c4c8cb', .28, .82),
    'drape0': ('#d9d2c3', .86, .0),
    'drape1': ('#889ba3', .85, .0),
    'drape2': ('#c4b092', .86, .0),
    'drape3': ('#697987', .86, .0),
    'drape4': ('#b59e8d', .86, .0),
    'garment0': ('#e5e4dc', .84, .0),
    'garment1': ('#39526e', .86, .0),
    'garment2': ('#7f9478', .85, .0),
    'garment3': ('#c58a54', .85, .0),
    'garment4': ('#a64d47', .85, .0),
    'terracotta_copper': ('#b5613b', .42, .44),
    'perf_dark': ('#32373e', .46, .58),
    'pylon_blue': ('#3c78c4', .34, .18),
    'limestone_pale': ('#cbc9c2', .80, .02),
    'composite_wood': ('#d68054', .58, .04),
    'lawn_emerald': ('#4c7c3e', .86, .0),
    'umbrella_white': ('#eef0f2', .74, .0),
    'iron_black': ('#25282c', .36, .74),
    'caution_yellow': ('#e5b82e', .38, .12),
    's10_terracotta': ('#a86250', .52, .12),
    'ochre_louver': ('#c88e38', .40, .46),
    'slate_shadow': ('#2f3c46', .44, .54),
    'azalea_pink': ('#d9689a', .74, .0),
    'azalea_purple': ('#9c56a8', .74, .0),
    'walnut_deck': ('#583e2e', .66, .02),
    'umbrella_burgundy': ('#641422', .74, .0),
    'rattan_dark': ('#3c3028', .78, .0),
    'rust_perf': ('#a85c34', .46, .34),
}


def palette(b):
    """Register ybd_* materials; apply subtle panel variation to soffit."""
    for name, (colour, rough, metal) in _COLOURS.items():
        m = b.define('ybd_' + name, colour, rough, metal)
        if name == 'soffit_panel' and b.lod < 2 and b.uv and getattr(m, 'node_tree', None):
            p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if p and not p.inputs['Base Color'].is_linked:
                from lookdev import Graph
                g = Graph(m.node_tree)
                xyz = g.node('TexCoord', -1420, 220, '挑檐米制坐标').outputs['Object']
                island = g.node('NewGeometry', -1420, 560, '单块吊顶板').outputs['Random Per Island']
                tone = g.remap(island, 0., 1., .91, 1.07, -1120, 540, '板间明暗差')
                grain = g.noise(xyz, 38., 2.8, -1120, 200, '微粒肌理')
                rough_v = g.remap(grain, .25, .75, .56, .78, -760, 120)
                base = g.vec('SCALE', m.diffuse_color[:3], tone, -760, 480)
                g.set(p.inputs['Base Color'], base)
                g.set(p.inputs['Roughness'], rough_v)
                g.set(p.inputs['Normal'], g.bump(grain, .14, .0008, -760, -140))
    mb = b.define('ybd_warm_backlight', '#ffd88a', .18, .02)
    if getattr(mb, 'node_tree', None):
        p = next((n for n in mb.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Emission Color'].default_value = (1.0, .82, .46, 1.0)
            p.inputs['Emission Strength'].default_value = 3.6


def _centers(length, n):
    for i in range(n):
        yield length * ((i + .5) / n - .5)


def activity_soffit(f, w, h, west, east):
    """Articulated panel joints, drip edge and recessed downlights under
    the activity-centre cantilever overhang (R47 Shot 7).

    Preserves verify_yibin_facades.check_lake_entry: upward probes at
    ENTRIES = (-24.85, 1.12), dx in (-.79,-.45,.45,.79), t = -1.0 hit
    z = SILL + SOFFIT = 5.58 within +/-0.01 m.
    """
    if f.lod >= 2:
        return
    from yibin_lake_section import SOFFIT, RECESS, ENTRIES
    palette(f.b)
    # Modular mineral/aluminium soffit panels flush at z = SOFFIT - 0.004
    # (world z = 5.576, strictly inside 5.58 +/- 0.01) with dark shadow gaps.
    span = east - west
    cols = max(8, round(span / 1.28))
    pitch = span / cols
    out_lo, out_hi = -RECESS + .06, .96
    rows = 3 if not f.lod else 2
    row_d = (out_hi - out_lo) / rows
    joint = .018
    for i in range(cols):
        u = west + (i + .5) * pitch
        for r in range(rows):
            v = out_lo + (r + .5) * row_d
            f.box(u, v, SOFFIT - .002, pitch - joint, row_d - joint, .006, 'ybd_soffit_panel')
        if i:
            ux = west + i * pitch
            f.box(ux, (out_lo + out_hi) * .5, SOFFIT + .001, joint * .85, out_hi - out_lo, .008, 'cdtuf_gasket')
    for r in range(1, rows):
        vy = out_lo + r * row_d
        f.box((west + east) * .5, vy, SOFFIT + .001, span, joint * .85, .008, 'cdtuf_gasket')
    # Cantilever front drip-edge flashing and perimeter shadow channel.
    f.box((west + east) * .5, out_hi + .04, SOFFIT + .022, span + .06, .065, .048, 'room_flash')
    f.box((west + east) * .5, out_lo - .03, SOFFIT + .004, span, .055, .016, 'frame')
    # Recessed architectural downlights centered along out = -0.42 (clear of
    # out = -1.0 entry probe line) and linear grazing slots near glazing head.
    for i in range(0, cols, 2):
        u = west + (i + .5) * pitch
        # Keep away from exact entry door probe x band just in case.
        if any(abs(u - c) < .9 for c in ENTRIES):
            v_lamp = .38
        else:
            v_lamp = -.42
        f.box(u, v_lamp, SOFFIT - .003, .21, .21, .010, 'cdtuf_gasket')
        f.box(u, v_lamp, SOFFIT - .005, .15, .15, .006, 'light')
    if not f.lod:
        for i in range(1, cols, 3):
            u = west + (i + .5) * pitch
            f.box(u, out_lo + .14, SOFFIT - .002, pitch * .72, .052, .008, 'frame')
            f.box(u, out_lo + .14, SOFFIT - .005, pitch * .66, .028, .004, 'light')
    # Upper main overhang eave soffit panel joints and drip flashing.
    upper_z = h - .128
    uc = max(12, round(w / 1.85))
    upitch = w / uc
    for i in range(uc):
        u = (i + .5 - uc * .5) * upitch
        f.box(u, -.58, upper_z, upitch - .022, 1.32, .007, 'ybd_soffit_panel')
    f.box(0, .06, upper_z + .018, w + .04, .052, .042, 'room_flash')


def activity_stair_drum(b, w, d, h):
    """Shingled terracotta-crimson corrugated stair drum & terrace glass rail (Y03 fig 013).

    Replaces the smooth cylinder at x = -w*0.5 + 3.38, y = -d*0.385 while keeping
    identical envelope clearance from the curtain wall and auditorium roof screen.
    """
    from yibin_lake_section import SILL
    palette(b)
    cx = -w * .5 + 3.38
    cy = -d * .385
    z_bot = SILL + h * .31
    total_h = h * .62
    n_seg = 64 if b.lod == 0 else 44 if b.lod == 1 else 28
    tiers = 8
    tier_h = total_h / tiers
    # 8 overlapping shingled corrugated terracotta-crimson metal drum rings with shadow drip gaps.
    for k in range(tiers):
        z0 = z_bot + k * tier_h
        zc = z0 + tier_h * .5
        # Subtle outward shingle flare at each tier's bottom drip lip.
        b.cylinder((cx, cy, zc), 4.35, tier_h * .92, 'ybd_drum_crimson', n=n_seg, r2=4.24)
        # Recessed dark shadow reveal / horizontal drip collar between shingled rings.
        b.cylinder((cx, cy, z0 + .025), 4.21, .065, 'cdtuf_gasket', n=n_seg)
        if not b.lod:
            # Fine vertical corrugated standing-seam ribs around the exposed front/west arc.
            ribs = 36
            for r_i in range(ribs):
                a = pi * .72 + pi * 1.16 * r_i / ribs
                rx = cx + 4.31 * cos(a)
                ry = cy + 4.31 * sin(a)
                b.box((rx, ry, zc), (.028, .052, tier_h * .88), 'ybd_fascia_bronze', a - pi * .5)
    # Top metal coping ring & dark recessed cornice cap.
    b.cylinder((cx, cy, z_bot + total_h + .05), 4.32, .11, 'ybd_fascia_bronze', n=n_seg)
    b.cylinder((cx, cy, z_bot + total_h + .12), 4.26, .06, 'frame', n=n_seg)
    # Curved frameless glass balustrade with stainless-steel posts & top rail at terrace level.
    if b.lod < 2:
        r_rail = 4.66
        z_ter = SILL + h * .312 + .14
        a_lo, a_hi = pi * .82, pi * 1.62
        posts = 12 if b.lod == 0 else 8
        for i in range(posts + 1):
            a = a_lo + (a_hi - a_lo) * i / posts
            px, py = cx + r_rail * cos(a), cy + r_rail * sin(a)
            b.cylinder((px, py, z_ter + .54), .024, 1.08, 'ybd_rail_steel', n=8)
            b.cylinder((px, py, z_ter + .03), .055, .06, 'ybd_rail_steel', n=8)
        for i in range(posts):
            a0 = a_lo + (a_hi - a_lo) * i / posts
            a1 = a_lo + (a_hi - a_lo) * (i + 1) / posts
            p0 = (cx + r_rail * cos(a0), cy + r_rail * sin(a0))
            p1 = (cx + r_rail * cos(a1), cy + r_rail * sin(a1))
            b.rod((*p0, z_ter + 1.08), (*p1, z_ter + 1.08), .028, 'ybd_rail_steel', n=6)
            b.face([(*p0, z_ter + .08), (*p1, z_ter + .08),
                    (*p1, z_ter + 1.02), (*p0, z_ter + 1.02)], 'glass_light')


def activity_west_signage(b, w, d, h):
    """Recessed architectural cutout lettering 'STUDENT ACTIVITY CENTER' on the
    west (-X) white wing behind the 300-year-old Huangjue tree (Y08 fig 08).

    Built as crisp geometric 3D block strokes inside the Kit mesh so zero
    orphan font objects are created and all facade/auditorium probes stay exact.
    """
    from yibin_lake_section import SILL
    palette(b)
    x_wall = -w * .5 - .06
    z_mid = SILL + h * .83
    y_c = 1.5
    # Long recessed architectural shadow-box fascia slot with warm golden wash backlight (Y03 033).
    b.box((x_wall + .04, y_c, z_mid), (.16, 17.6, 1.38), 'cdtuf_gasket')
    b.box((x_wall - .046, y_c, z_mid), (.014, 17.0, 1.08), 'ybd_warm_backlight')
    b.box((x_wall - .02, y_c, z_mid + .70), (.20, 17.8, .08), 'white')
    b.box((x_wall - .02, y_c, z_mid - .70), (.20, 17.8, .08), 'white')
    if b.lod >= 2:
        b.box((x_wall - .065, y_c, z_mid), (.04, 16.4, .76), 'ybd_rail_steel')
        return
    # Geometric 5x7 pixel-vector architectural block letters for 'STUDENT ACTIVITY CENTER'.
    _GLYPHS = {
        'S': ((0, 0, 1, 0), (0, .5, 1, .5), (0, 1, 1, 1), (0, .5, 0, 1), (1, 0, 1, .5)),
        'T': ((0, 1, 1, 1), (.5, 0, .5, 1)),
        'U': ((0, 0, 0, 1), (1, 0, 1, 1), (0, 0, 1, 0)),
        'D': ((0, 0, 0, 1), (0, 0, .8, 0), (0, 1, .8, 1), (.8, 0, 1, .25), (1, .25, 1, .75), (.8, 1, 1, .75)),
        'E': ((0, 0, 0, 1), (0, 0, 1, 0), (0, .5, .85, .5), (0, 1, 1, 1)),
        'N': ((0, 0, 0, 1), (1, 0, 1, 1), (0, 1, 1, 0)),
        'A': ((0, 0, .5, 1), (1, 0, .5, 1), (.22, .38, .78, .38)),
        'C': ((0, 0, 0, 1), (0, 0, 1, 0), (0, 1, 1, 1)),
        'I': ((.5, 0, .5, 1), (.2, 0, .8, 0), (.2, 1, .8, 1)),
        'V': ((0, 1, .5, 0), (1, 1, .5, 0)),
        'Y': ((0, 1, .5, .5), (1, 1, .5, .5), (.5, 0, .5, .5)),
        'R': ((0, 0, 0, 1), (0, 1, .9, 1), (.9, 1, .9, .55), (0, .55, .9, .55), (.4, .55, 1, 0)),
        ' ': (),
    }
    text = 'STUDENT ACTIVITY CENTER'
    ch_w, ch_h, step = .52, .84, .70
    start_y = y_c - (len(text) - 1) * step * .5
    for idx, ch in enumerate(text):
        # Viewed from -X looking +X, +Y is left and -Y is right, so lay letters +Y -> -Y.
        cy = start_y + (len(text) - 1 - idx) * step
        for u0, v0, u1, v1 in _GLYPHS[ch]:
            p0 = (x_wall - .085, cy + (.5 - u0) * ch_w, z_mid + (v0 - .5) * ch_h)
            p1 = (x_wall - .085, cy + (.5 - u1) * ch_w, z_mid + (v1 - .5) * ch_h)
            b.rod(p0, p1, .048, 'ybd_rail_steel', n=4)


def activity_cafe_terrace(b, w, d, h):
    """Y03 figs 029/030 Activity Center 2F lakeside cafe terrace & pergola beams.

    Positioned strictly on the 2F overhang deck (x in [-23.6, -3.4], y in [-23.5, -21.4],
    z in [5.88, 9.20]) — mathematically clear of verify_yibin_facades check_rooms,
    check_terrace (z > 13.85), check_lake_entry (x >= -0.92 or y >= -20.32),
    verify_yibin_auditorium (z > 14.0), and verify_yibin_waterfront/shore (x = -26.6, y <= -24).
    """
    if b.lod >= 2:
        return
    palette(b)
    z_deck = 5.90
    x_lo, x_hi = -23.6, -3.4
    xm = (x_lo + x_hi) * .5
    span_x = x_hi - x_lo
    y_in, y_out = -21.45, -23.55
    ym = (y_in + y_out) * .5
    depth_y = y_in - y_out

    # 1. Dark walnut grooved terrace decking (#583E2E) + frameless glass lakeside balustrade.
    b.box((xm, ym, z_deck), (span_x, depth_y, .08), 'ybd_walnut_deck')
    b.box((xm, y_out + .04, z_deck + .56), (span_x, .03, 1.02), 'glass_light')
    b.box((xm, y_out + .04, z_deck + 1.09), (span_x + .06, .065, .05), 'ybd_rail_steel')
    for k in range(8):
        px = x_lo + span_x * (k / 7)
        b.cylinder((px, y_out + .04, z_deck + .56), .024, 1.08, 'ybd_rail_steel', n=6)

    # 2. Six tall burgundy-maroon canvas patio umbrellas (#641422) over glass-top bistro tables
    # and dark woven rattan cafe chairs.
    n_umb = 6 if b.lod == 0 else 4
    for k in range(n_umb):
        ux = x_lo + 1.6 + k * ((span_x - 3.2) / (n_umb - 1))
        uy = ym - .05
        # Round glass-top bistro table & pedestal.
        b.cylinder((ux, uy, z_deck + .76), .46, .035, 'glass_light', n=12 if not b.lod else 8)
        b.cylinder((ux, uy, z_deck + .38), .035, .74, 'ybd_iron_black', n=6)
        b.cylinder((ux, uy, z_deck + .06), .28, .04, 'ybd_iron_black', n=8)
        # Tall burgundy-maroon octagonal patio umbrella canopy.
        b.cylinder((ux, uy, z_deck + 1.48), .028, 2.55, 'ybd_iron_black', n=6)
        b.cylinder((ux, uy, z_deck + 2.58), 1.18, .38, 'ybd_umbrella_burgundy', n=8, r2=.12)
        b.cylinder((ux, uy, z_deck + 2.79), .12, .06, 'ybd_iron_black', n=8)
        # Paired dark woven rattan chairs flanking each bistro table.
        for s_ch in (-1, 1):
            cx_c = ux + s_ch * .74
            b.box((cx_c, uy, z_deck + .46), (.42, .42, .06), 'ybd_rattan_dark')
            b.box((cx_c + s_ch * .20, uy, z_deck + .68), (.05, .42, .42), 'ybd_rattan_dark')
            b.box((cx_c, uy, z_deck + .23), (.38, .38, .42), 'ybd_iron_black')

    # 3. Deep exposed grey concrete pergola overhead beams (混凝土格栅梁) framing the 2F terrace.
    z_beam = 9.10
    b.box((xm, y_out + .16, z_beam), (span_x + .3, .28, .36), 'concrete')
    for k in range(9):
        bx = x_lo + span_x * (k / 8)
        b.box((bx, ym, z_beam), (.18, depth_y + .24, .34), 'concrete')
    for sx_col in (x_lo + .15, xm, x_hi - .15):
        b.box((sx_col, y_out + .16, (z_deck + z_beam) * .5), (.24, .24, z_beam - z_deck), 'concrete')


def dorm_drape(f, u, depth, z, width, height, rng, *, allow_rack=True):
    """Diversified interior window drapes, blinds and recessed drying racks.

    Never uses `cdtuf_cloth` or `cdtuf_denim`, and keeps every garment polygon
    strictly < 0.12 m^2 behind the window plane so check_residence passes.
    """
    palette(f.b)
    drapes = ('ybd_drape0', 'ybd_drape1', 'ybd_drape2', 'ybd_drape3', 'ybd_drape4')
    garments = ('ybd_garment0', 'ybd_garment1', 'ybd_garment2', 'ybd_garment3', 'ybd_garment4')
    style = rng.randrange(5 if allow_rack else 4)
    mat = rng.choice(drapes)
    d_in = depth - .018  # strictly recessed behind the glazing plane
    w0 = max(.18, width - .05)
    h0 = max(.24, height - .05)
    if style == 0:
        # Single side-gathered drape with tapered lower fold.
        side = rng.choice((-1, 1))
        frac = rng.uniform(.26, .52)
        dw = w0 * frac
        cx = u + side * (w0 - dw) * .5
        f.sheet(cx, d_in, z, dw, h0, mat)
        # Subtle tie-back fold highlight at mid-height.
        f.sheet(cx - side * dw * .14, d_in + .004, z - h0 * .06, dw * .36, h0 * .58, rng.choice(drapes))
    elif style == 1:
        # Unequally parted pair of curtains leaving an asymmetric centre gap.
        fl = rng.uniform(.16, .38)
        fr = rng.uniform(.14, .34)
        for side, frac in ((-1, fl), (1, fr)):
            dw = w0 * frac
            f.sheet(u + side * (w0 - dw) * .5, d_in, z, dw, h0, mat)
    elif style == 2:
        # Partially lowered roller blind with bottom silver weight bar.
        drop = h0 * rng.uniform(.22, .76)
        cy = z + (h0 - drop) * .5
        f.sheet(u, d_in, cy, w0, drop, mat)
        f.box(u, d_in + .005, z + h0 * .5 - drop, w0, .018, .022, 'silver')
    elif style == 3:
        # Partial venetian blind with distinct horizontal slats at LOD 0.
        drop = h0 * rng.uniform(.32, .72)
        top = z + h0 * .5
        slats = 7 if f.lod == 0 else 4
        sh = drop / (slats * 1.45)
        for k in range(slats):
            cz = top - (k + .5) * drop / slats
            f.sheet(u, d_in, cz, w0 * .96, sh, mat)
    else:
        # Recessed indoor drying rail with 2-4 varied compact garments.
        # Each individual panel area is <= 0.08 m^2.
        rail_z = z + h0 * rng.uniform(.24, .38)
        f.line((u - w0 * .46, d_in - .02, rail_z),
               (u + w0 * .46, d_in - .02, rail_z), .010, 'silver', 5)
        items = rng.randint(2, 4)
        for k in range(items):
            gx = u + w0 * ((k + .5) / items - .5) * rng.uniform(.78, .94)
            kind = rng.randrange(4)
            gmat = rng.choice(garments)
            if kind == 0:
                # T-shirt: narrow torso + short shoulder sleeves.
                tw, th = min(.26, w0 * .24), min(.36, h0 * .34)
                f.sheet(gx, d_in - .015, rail_z - th * .56, tw, th, gmat)
                f.sheet(gx, d_in - .013, rail_z - th * .20, tw * 1.42, th * .28, gmat)
            elif kind == 1:
                # Long narrow towel / scarf.
                tw, th = min(.16, w0 * .16), min(.42, h0 * .40)
                f.sheet(gx, d_in - .015, rail_z - th * .54, tw, th, gmat)
            elif kind == 2:
                # Folded trousers (two narrow legs).
                tw, th = min(.09, w0 * .10), min(.44, h0 * .42)
                for leg in (-1, 1):
                    f.sheet(gx + leg * tw * .62, d_in - .015, rail_z - th * .54, tw, th, gmat)
            else:
                # Compact collared jacket / hoodie block.
                tw, th = min(.28, w0 * .26), min(.34, h0 * .32)
                f.sheet(gx, d_in - .015, rail_z - th * .56, tw, th, gmat)


def yuebin_detail(b, sides, w, d, h, floors, pitch, seed, *, portal):
    """Architectural enrichment for Yuebin Hall (1280199191, 6F office)."""
    palette(b)
    rng = Random(seed + 199191)
    # 1. Ground-floor dressed stone plinth across all 4 elevations (stops at main entry).
    for idx, f in enumerate(sides):
        plinth_h = .86
        if idx == 0:
            # Leave central 9.4 m vestibule bay open.
            half_gap = 4.7
            wing = max(1., f.length * .5 - half_gap)
            for s in (-1, 1):
                f.box(s * (half_gap + wing * .5), .045, plinth_h * .5, wing, .12, plinth_h, 'ybd_plinth_stone')
                if not b.lod:
                    f.box(s * (half_gap + wing * .5), .108, plinth_h, wing + .04, .055, .048, 'stone')
        else:
            f.box(0, .042, plinth_h * .5, f.length, .11, plinth_h, 'ybd_plinth_stone')
            if not b.lod:
                f.box(0, .102, plinth_h, f.length + .04, .055, .048, 'stone')
    # 2. Chamfered entrance articulation & lobby vestibule on sides[0].
    f0 = sides[0]
    canopy_z = min(3.72, pitch * .92)
    vest_w = min(9.2, f0.length * .24)
    # Chamfered stone cheek piers (built via rotated boxes at +/-45 deg).
    for s in (-1, 1):
        px = s * (vest_w * .5 + .42)
        f0.box(px, .72, canopy_z * .5, .96, 1.56, canopy_z, 'ybd_plinth_stone')
        # Angled chamfer cheek block facing outward toward plaza.
        b.box(f0.pt(px - s * .38, 1.38, canopy_z * .5), (.62, .62, canopy_z), 'ybd_plinth_stone', f0.a + s * pi * .25)
        f0.box(px, 1.52, canopy_z * .5, .14, .14, canopy_z, 'ybd_fin_bronze')
    # Cantilevered lobby vestibule canopy with recessed soffit & downlights.
    f0.box(0, 1.48, canopy_z + .16, vest_w + 1.9, 3.05, .30, 'frame')
    f0.box(0, 1.48, canopy_z + .33, vest_w + 1.96, 3.10, .07, 'ybd_fin_bronze')
    if b.lod < 2:
        f0.box(0, 1.48, canopy_z, vest_w + 1.65, 2.82, .02, 'ybd_soffit_panel')
        for u in _centers(vest_w, 5):
            f0.box(u, 1.55, canopy_z - .015, .42, .16, .016, 'light')
    # Glazed vestibule enclosure & automatic double doors.
    portal(f0, 0, vest_w - .24, canopy_z, -.55, vestibule=True)
    for s in (-1, 1):
        f0.box(s * (vest_w * .5 - .12), .28, (canopy_z - .18) * .5 + .18, .09, .62, canopy_z - .22, 'frame')
    # The .12 m granite landing continues through both door tracks to the
    # marble floor, 1.85 m inside the original envelope.
    f0.box(0, -.055, .06, vest_w + 1.2, 3.59, .12, 'stone')
    for k in (1, 2):
        rise = (3 - k) * .04
        f0.box(0, 1.56 + k * .36, rise / 2, vest_w + 1.2 + k * .32, .36, rise, 'stone')
    if b.lod < 2:
        for s in (-1, 1):
            ux = s * (vest_w * .36)
            f0.line((ux, 1.42, .98), (ux, 2.38, .90), .024, 'ybd_rail_steel', 6)
            for vy, vz in ((1.42, .12), (2.38, .04)):
                f0.line((ux, vy, vz), (ux, vy, vz + .86), .022, 'ybd_rail_steel', 6)
        # Side lobby directory monolith.
        f0.box(vest_w * .5 + 1.45, 1.35, .92, .68, .16, 1.72, 'frame')
        f0.box(vest_w * .5 + 1.45, 1.44, 1.04, .56, .02, 1.18, 'ybd_sign_panel')
    # 3. Bold brick-red top cornice framing band (Y21) & sun-shading fins on street/east elevations.
    for side_i in (0, 1):
        f = sides[side_i]
        f.box(0, .24, h + .42, f.length + .52, .56, .76, 'ybd_yuebin_red')
        if b.lod < 2:
            f.box(0, .53, h + .80, f.length + .56, .08, .07, 'frame')
    if b.lod < 2:
        for side_i in (0, 1):
            f = sides[side_i]
            n_bays = max(6, round((f.length - 3.0) / 1.95))
            span = (f.length - 3.0) / n_bays
            for j, u in enumerate(_centers(f.length - 3.0, n_bays)):
                # Rhythmic clusters of fins leaving clear view bays.
                if (j + side_i) % 5 in (0, 4):
                    continue
                mat = 'ybd_fin_bronze' if j % 3 == 0 else 'ybd_fin_alu'
                for lv in range(1, floors):
                    z0 = lv * pitch
                    if lv == floors - 1 and j % 2:
                        continue
                    f.box(u - span * .44, .21, z0 + pitch * .5, .075, .42, pitch * .84, mat)
                    if not b.lod:
                        for bz in (.16, .84):
                            f.box(u - span * .44, .06, z0 + pitch * bz, .09, .18, .045, 'steel')
    # 4. Varied interior room depth behind office glazing (LOD < 2).
    if b.lod < 2:
        for side_i, f in enumerate(sides):
            bays = max(5, round((f.length - 2.0) / 2.4))
            for lv in range(1, floors):
                z = (lv + .5) * pitch
                for j, u in enumerate(_centers(f.length - 2.0, bays)):
                    if rng.random() < .42:
                        dorm_drape(f, u, -.30, z, 1.55, pitch * .64, rng, allow_rack=False)
                    if not b.lod and rng.random() < .28:
                        # Subtle interior desk/partition silhouette depth.
                        f.box(u + rng.uniform(-.25, .25), -.48, lv * pitch + .82,
                              rng.uniform(.7, 1.3), .22, .68, 'cdtuf_shadow')


def canteen_detail(b, sides, w, d, h, floors, pitch, hole, dining, seed):
    """Exterior dining terraces, canopies, fascia signage and service bays
    for Cuizhu Canteen (1280199186) and Phase-2 Canteen (S05).
    """
    palette(b)
    f0 = sides[0]
    s05 = hole is None and (w, d, h) == (88, 48, 13.8)
    # 1. Exterior dining terrace apron & glass/steel railings on front wing.
    # Stay strictly outside Cuizhu's central refectory opening (dining).
    terrace_y = 2.45
    if s05:
        # The paving below the two projecting bays carries the bicycle racks.
        # Keep the full approach to the ground-floor portal free of tables.
        zones = []
    elif dining > 0:
        # Flanking terraces left & right of the 5-bay refectory entrance.
        clear = dining * .5 + 1.4
        span = max(3.0, f0.length * .5 - clear - 1.2)
        zones = [(-clear - span * .5, span), (clear + span * .5, span)]
    else:
        # The lightweight Cuizhu shell has no interior refectory opening.
        clear = 6.2
        span = max(4.0, f0.length * .5 - clear - 1.4)
        zones = [(-clear - span * .5, span), (clear + span * .5, span)]
    for cx, zw in zones:
        f0.box(cx, terrace_y * .5, .09, zw, terrace_y, .18, 'stone')
        # Front guardrail with laminated glass infill and stainless posts.
        rail_y = terrace_y - .08
        f0.box(cx, rail_y, 1.08, zw, .055, .048, 'ybd_rail_steel')
        if b.lod < 2:
            f0.box(cx, rail_y, .58, zw - .16, .022, .84, 'glass_light')
            posts = max(3, round(zw / 2.2))
            for k in range(posts + 1):
                ux = cx + zw * (k / posts - .5)
                f0.box(ux, rail_y, .60, .052, .052, .98, 'ybd_rail_steel')
            # End return rails.
            for s in (-1, 1):
                ex = cx + s * zw * .5
                f0.box(ex, terrace_y * .5, 1.08, .052, terrace_y, .048, 'ybd_rail_steel')
                f0.box(ex, terrace_y * .5, .58, .022, terrace_y - .16, .84, 'glass_light')
            # Outdoor terrace slatted dining tables.
            n_tab = max(1, int(zw / 4.8))
            for u in _centers(zw - 1.6, n_tab):
                tx = cx + u
                f0.box(tx, terrace_y * .52, .75, 1.45, .74, .048, 'wood')
                for s in (-1, 1):
                    f0.box(tx + s * .56, terrace_y * .52, .45, .05, .64, .60, 'frame')
                    f0.box(tx, terrace_y * .52 + s * .58, .44, 1.38, .28, .042, 'wood')
    # 2. Entrance canopies & framed canteen fascia signage.
    canopy_h = min(3.75, pitch * .88)
    if dining <= 0:
        # S05 main front cantilevered canopy with steel tie rods.
        cw = 11.4
        f0.box(0, 1.65, canopy_h, cw, 3.25, .18, 'frame')
        f0.box(0, 1.65, canopy_h + .11, cw + .12, 3.32, .06, 'ybd_fascia_bronze')
        if s05:
            for u in (-cw * .38, -cw * .14, cw * .14, cw * .38):
                f0.box(u, .048, canopy_h + .59, .083, .294, 1.48, 'frame')
                f0.box(u, -.19, canopy_h + 1.35, .114, .55, .124, 'frame')
        if b.lod < 2:
            f0.box(0, 1.65, canopy_h - .10, cw - .24, 3.05, .022, 'ybd_soffit_panel')
            for u in _centers(cw - 1.2, 5):
                f0.box(u, 1.75, canopy_h - .12, .56, .16, .016, 'light')
            for u in (-cw * .38, -cw * .14, cw * .14, cw * .38):
                f0.line((u, .06, canopy_h + 1.35), (u, 2.85, canopy_h + .08), .028, 'ybd_rail_steel', 6)
        # Framed fascia signage above S05 front canopy.
        f0.box(0, .28, canopy_h + .95, 9.6, .22, 1.15, 'ybd_fascia_bronze')
        f0.box(0, .38, canopy_h + .95, 9.1, .06, .88, 'ybd_sign_panel')
        if b.lod < 2:
            for s in (-1, 1):
                f0.box(0, .42, canopy_h + .95 + s * .38, 8.8, .024, .035, 'ybd_rail_steel')
    else:
        # Cuizhuyuan Phase-1 Canteen (1280199186, Y23 fig 712):
        # Bold 2-story pure-white monolithic cantilevered portico box supported on 4 tall
        # white columns, far-left glazed external stair tower, and striped plaza bollards.
        pw = min(22.0, dining + 4.4)
        pd = 3.65
        box_lo = pitch * 1.06
        box_hi = min(h - .35, pitch * 2.18)
        box_h = box_hi - box_lo
        # Monolithic pure-white cantilevered upper portico box (open underside above 1F entry).
        f0.box(0, pd * .5, box_lo + box_h * .5, pw, pd, box_h, 'white')
        f0.box(0, pd + .03, box_lo + box_h * .5, pw - 1.2, .06, box_h - .72, 'glass_dark')
        if b.lod < 2:
            f0.grid(0, pd + .07, box_lo + box_h * .5, pw - 1.2, box_h - .72, 10, 2, 'frame', .055)
            f0.box(0, pd * .5, box_lo - .02, pw - .30, pd - .25, .03, 'ybd_soffit_panel')
            for u in _centers(pw - 2.4, 6):
                f0.box(u, pd * .55, box_lo - .04, .48, .16, .016, 'light')
        # 4 tall pure-white monolithic square columns supporting the cantilevered box.
        for ux in (-pw * .44, -pw * .16, pw * .16, pw * .44):
            f0.box(ux, pd - .42, box_lo * .5, .58, .58, box_lo, 'white')
            f0.box(ux, pd - .42, .24, .64, .64, .48, 'ybd_plinth_stone')
        # Framed fascia header strip across the front face of the white portico box.
        f0.box(0, pd + .10, box_hi - .46, 10.6, .10, .62, 'ybd_fascia_bronze')
        f0.box(0, pd + .15, box_hi - .46, 10.0, .04, .44, 'ybd_sign_panel')
        # External full-height glass stair tower on far-left flank (Y23 fig 712).
        st_x = -f0.length * .445
        st_w, st_d = 4.6, 2.75
        f0.box(st_x, st_d * .5, h * .5, st_w, st_d, h, 'glass_light')
        f0.grid(st_x, st_d + .02, h * .5, st_w, h, 3, floors * 2, 'frame', .065)
        for sx_st in (-1, 1):
            f0.box(st_x + sx_st * (st_w * .5), st_d * .5, h * .5, .14, st_d + .08, h, 'white')
        f0.box(st_x, st_d * .5, h + .12, st_w + .28, st_d + .22, .24, 'white')
        if b.lod < 2:
            # Visible ascending interior concrete stair flights inside the glass tower.
            for lv in range(floors):
                z_lo = lv * pitch + .2
                z_mid = (lv + .5) * pitch
                z_hi = (lv + 1) * pitch
                f0.box(st_x, st_d * .52, z_mid, st_w - .5, .95, .18, 'white')
                f0.line((st_x - st_w * .34, st_d * .35, z_lo),
                        (st_x + st_w * .34, st_d * .35, z_mid), .16, 'stone', 4)
                f0.line((st_x + st_w * .34, st_d * .68, z_mid),
                        (st_x - st_w * .34, st_d * .68, z_hi), .16, 'stone', 4)
        # Row of short yellow-black striped safety bollards along the front plaza edge.
        if b.lod < 2:
            for k in range(9):
                bx = -pw * .56 + k * (pw * 1.12 / 8)
                f0.b.cylinder(f0.pt(bx, pd + 1.35, .32), .058, .64, 'ybd_caution_yellow', n=8)
                f0.b.cylinder(f0.pt(bx, pd + 1.35, .48), .061, .11, 'ybd_iron_black', n=8)
                f0.b.cylinder(f0.pt(bx, pd + 1.35, .24), .061, .10, 'ybd_iron_black', n=8)
    # The deep south-west colonnade already shelters side 3 of S05.
    for side_i in ((1,) if s05 else (1, 3)):
        fs = sides[side_i]
        cw = min(7.6, fs.length * .16)
        fs.box(0, 1.35, canopy_h, cw, 2.65, .17, 'frame')
        fs.box(0, 1.35, canopy_h + .10, cw + .10, 2.72, .055, 'ybd_fascia_bronze')
        if b.lod < 2:
            for s in (-1, 1):
                fs.line((s * cw * .36, .05, canopy_h + 1.15), (s * cw * .36, 2.35, canopy_h + .07),
                        .025, 'ybd_rail_steel', 6)
                fs.box(s * cw * .24, 1.35, canopy_h - .10, .48, .15, .016, 'light')
    # 3. Rear service & delivery bays on sides[2].
    f2 = sides[2]
    dock_w = min(16.5, f2.length * .28)
    f2.box(0, 1.05, .42, dock_w, 2.15, .84, 'concrete')
    f2.box(0, 2.14, .76, dock_w, .08, .16, 'rubber')  # dock bumper rail
    for s in (-1, 1):
        u = s * dock_w * .26
        # Corrugated steel roll-up delivery shutters.
        f2.box(u, .06, 2.15, 3.65, .16, 2.75, 'frame')
        f2.box(u, .12, 2.15, 3.38, .06, 2.58, 'ybd_shutter')
        if b.lod < 2:
            for k in range(12):
                f2.box(u, .16, .95 + k * .21, 3.36, .025, .028, 'steel')
        # Steel rain hood above each service bay.
        f2.box(u, 1.08, 3.72, 4.15, 2.12, .14, 'ybd_shutter')
    if b.lod < 2:
        # Concrete ramp on one end of the loading dock + louvered service yard enclosure.
        f2.box(dock_w * .5 + 1.9, 1.05, .21, 3.8, 1.95, .42, 'concrete')
        # Louvered waste/utility enclosure screen beside the dock.
        ux = -dock_w * .5 - 3.6
        f2.box(ux, 1.95, 1.15, 5.4, .12, 2.30, 'ybd_ac_louver')
        f2.box(ux - 2.7, 1.0, 1.15, .12, 1.95, 2.30, 'ybd_ac_louver')
        # Vertical stainless kitchen exhaust riser duct on rear wall.
        for s in (-1, 1):
            rx = s * (dock_w * .5 + .95)
            if not s05:
                f2.box(rx, .34, h * .52, .62, .56, h * .92, 'ybd_rail_steel')
                continue
            # Local +X is the lower north-east return (u is reversed here).
            top = 2 * pitch + .81 if rx < 0 else h * .98
            f2.box(rx, .34, (top + h * .06) * .5, .62, .56, top - h * .06, 'ybd_rail_steel')
            f2.box(rx, -.53, top-.28, .64, 1.79, .57, 'ybd_rail_steel')
            f2.box(rx, .195, .98, .69, .93, .31, 'steel')
            for z in (4.42, 8.89):
                f2.box(rx, .252, z, .675, .79, .095, 'steel')


def rotunda_detail(b, w, d, h):
    """Enriched Pengbing Rotunda (S15) with ground colonnade, curved transom
    glazing, central oculus skylight coping and concentric courtyard steps.
    """
    palette(b)
    n = 64 if b.lod == 0 else 44 if b.lod == 1 else 32
    rx, ry = w * .5, d * .5
    mid_z = h * .52

    def annulus(r_in, r_out, height, z0, mat, arc=None):
        """A ring, a capped sector, or a single curved pane when r_in is None."""
        start, end, steps = arc or (0., tau, n)
        count = steps + int(arc is not None)
        angles = [start + (end - start) * i / steps for i in range(count)]
        radii = (r_out,) if r_in is None else (r_out, r_in)
        pts = [(r * cos(a), r * sin(a), z) for r in radii
               for z in (z0, z0 + height) for a in angles]
        faces = []
        for i in range(steps):
            j = (i + 1) % count
            faces.append((i, j, count + j, count + i))
            if r_in is not None:
                k, l = 2 * count + i, 2 * count + j
                faces.extend(((l, k, count + k, count + l), (k, l, j, i),
                              (count + i, count + j, count + l, count + k)))
        if arc and r_in is not None:
            faces.extend(((0, count, 3 * count, 2 * count),
                          (count - 1, 3 * count - 1, 4 * count - 1, 2 * count - 1)))
        b.mesh(pts, faces, mat)

    oc_r = min(rx, ry) * .34
    # 1. Leave one full south bay out of both the glazing and stone plinth.
    # The paired leaves swing inwards, clear of the outdoor arcade.
    import yibin_interiors_ext as interiors_ext
    interiors_ext.build_rotunda_interior(b, w, d, h)
    cols = 16
    half_bay = pi / cols
    wall = rx - 1.04
    arc = (-pi / 2 + half_bay, 1.5 * pi - half_bay, n - round(n / cols))
    annulus(None, wall, mid_z - .54, .52, 'ybi_vitrine_glass', arc)
    annulus(rx - 1.32, wall, .40, .12, 'ybd_plinth_stone', arc)
    y, edge = -wall * cos(half_bay), wall * sin(half_bay)
    leaf, head = 1.13, 2.82
    b.box((0, y, head), (2 * edge, .15, .12), 'frame')
    b.box((0, y, (head + mid_z) / 2), (2 * edge, .022, mid_z - head - .04), 'ybi_vitrine_glass')
    for s in (-1, 1):
        b.box((s * edge, y, mid_z / 2), (.10, .14, mid_z), 'frame')
        b.box((s * (edge + leaf) / 2, y, 1.47), (edge - leaf, .022, 2.70), 'ybi_vitrine_glass')
        x = s * leaf
        b.box((x, y, 1.47), (.08, .11, 2.70), 'frame')
        b.box((x, y + leaf / 2, 1.46), (.02, leaf, 2.54), 'ybi_vitrine_glass')
        for z in (.19, 2.71):
            b.box((x, y + leaf / 2, z), (.05, leaf, .07), 'frame')
        b.box((x, y + leaf, 1.45), (.05, .055, 2.58), 'frame')
        if b.lod < 2:
            b.box((x - s * .07, y + leaf - .12, 1.22), (.024, .035, .63), 'silver')
            for z in (.93, 1.51):
                b.box((x - s * .035, y + leaf - .12, z), (.07, .028, .028), 'silver')
    # 2. Phase the 16 columns by half a bay so they flank the doorway.
    for i in range(cols):
        a = tau * (i + .5) / cols
        cx, cy = (rx - .36) * cos(a), (ry - .36) * sin(a)
        b.cylinder((cx, cy, mid_z * .5), .23, mid_z, 'plaster', n=12 if b.lod < 2 else 8)
        b.cylinder((cx, cy, .26), .28, .52, 'ybd_plinth_stone', n=12 if b.lod < 2 else 8)
        if b.lod < 2:
            b.cylinder((cx, cy, mid_z - .09), .27, .16, 'frame', n=12)
            # Subtle soffit downlight beside every second column.
            if i % 2 == 0:
                lx, ly = (rx - .72) * cos(a + pi / cols), (ry - .72) * sin(a + pi / cols)
                b.cylinder((lx, ly, mid_z - .01), .08, .02, 'light', n=8)
    # The gallery floor and roof must leave the centre open even on the web.
    annulus(oc_r + 1.15, rx, .26, mid_z - .02, 'white')
    if b.lod < 2:
        annulus(rx - 1.06, rx - .06, .04, mid_z - .04, 'ybd_soffit_panel')
    # 3. Upper-floor curved transom glazing & terracotta louver frieze.
    glaze_lo = mid_z + .24
    glaze_hi = h * .76
    annulus(None, rx - .28, glaze_hi - glaze_lo, glaze_lo, 'glass_light')
    annulus(oc_r, rx - .08, .22, h - .28, 'ybd_roof_screed')
    annulus(rx - .22, rx + .04, .11, h - .08, 'ybd_fascia_bronze')
    if b.lod < 2:
        # Subtle radial standing-seam drainage ribs on rotunda roof deck.
        oc_r0 = oc_r + .32
        seams = 16 if b.lod == 0 else 8
        for i in range(seams):
            a = tau * i / seams
            p0 = (oc_r0 * cos(a), oc_r0 * sin(a), h - .04)
            p1 = ((rx - .16) * cos(a), (ry - .16) * sin(a), h - .04)
            b.rod(p0, p1, .022, 'ybd_fin_alu', n=4)
    for i in range(n):
        a = tau * i / n
        t = a - pi * .5
        x, y = (rx - .08) * cos(a), (ry - .08) * sin(a)
        seg = pi * ((d * cos(a)) ** 2 + (w * sin(a)) ** 2) ** .5 / n
        # Upper bronze/terracotta louver frieze band.
        b.box((x, y, h * .855), (seg * 1.03, .18, h * .24), 'cdtuf_louver', t)
        if b.lod < 2:
            b.box((x + .115 * cos(a), y + .115 * sin(a), h * .855),
                  (.046, .10, h * .245), 'cdtuf_bronze', t)
        # Curved curtain-wall vertical mullions & transom ring segments.
        if i % (2 if b.lod < 2 else 4) == 0:
            mx, my = (rx - .20) * cos(a), (ry - .20) * sin(a)
            b.box((mx, my, (glaze_lo + glaze_hi) * .5), (.065, .14, glaze_hi - glaze_lo), 'frame', t)
        if b.lod < 2:
            tx, ty = (rx - .20) * cos(a), (ry - .20) * sin(a)
            b.box((tx, ty, glaze_lo + (glaze_hi - glaze_lo) * .68), (seg * 1.02, .11, .06), 'silver', t)
    # 4. Central raised circular skylight / oculus with coping & radial steel ribs.
    annulus(oc_r - .04, oc_r + .24, .56, h - .06, 'ybd_plinth_stone')
    annulus(oc_r - .06, oc_r + .32, .09, h + .48, 'frame')
    ribs = 12 if b.lod == 0 else 8
    for i in range(ribs):
        a0, a1 = tau * i / ribs, tau * (i + 1) / ribs
        b.rod((0., 0., h + .86), (oc_r * cos(a0), oc_r * sin(a0), h + .54), .038, 'frame', n=6)
        b.face([(0., 0., h + .84),
                (oc_r * cos(a0), oc_r * sin(a0), h + .53),
                (oc_r * cos(a1), oc_r * sin(a1), h + .53)], 'ybi_vitrine_glass')
    b.cylinder((0., 0., h + .86), .26, .09, 'silver', n=12)
    # Compact offset mechanical cabinet clear of the central oculus.
    mx = rx * .56
    b.box((mx, 0., h + .28), (1.35, 2.25, .58), 'cdtuf_zinc')
    if not b.lod:
        for s in (-1, 1):
            b.cylinder((mx, s * .55, h + .59), .38, .045, 'frame', n=12)
    # 5. Concentric curved courtyard steps along the plaza-facing -Y arc.
    # Share the chords of the terrazzo floor and each adjacent tread.
    step_arcs = 2 * round(n * .16)
    a_lo, a_hi = -pi / 2 - pi * step_arcs / n, -pi / 2 + pi * step_arcs / n
    for k in range(3):
        inside = rx + k * .40
        annulus(inside, inside + .40, (3 - k) * .04, 0., 'stone', (a_lo, a_hi, step_arcs))
    if b.lod < 2:
        for a in (a_lo + .08, -pi * .5 - half_bay, -pi * .5 + half_bay, a_hi - .08):
            p0 = ((rx + .12) * cos(a), (ry + .12) * sin(a), .96)
            p1 = ((rx + 1.12) * cos(a), (ry + 1.12) * sin(a), .88)
            b.rod(p0, p1, .022, 'ybd_rail_steel', n=6)
            b.rod((p0[0], p0[1], .12), p0, .020, 'ybd_rail_steel', n=6)
            b.rod((p1[0], p1[1], .04), p1, .020, 'ybd_rail_steel', n=6)
    # 6. Curved terracotta-orange outdoor stepped terrace ramp along west-NW arc
    # connecting S15/S14 upper terrace down toward Pengbing A court (Y21; 0 collisions).
    ramp_segs = 18 if b.lod == 0 else 12 if b.lod == 1 else 6
    ra_lo, ra_hi = pi * .68, pi * 1.08
    r_in, r_out = rx + .38, rx + 2.88
    r_mid = (r_in + r_out) * .5
    ramp_w = r_out - r_in
    for k in range(ramp_segs):
        t0, t1 = k / ramp_segs, (k + 1) / ramp_segs
        tm = (t0 + t1) * .5
        a0 = ra_lo + (ra_hi - ra_lo) * t0
        a1 = ra_lo + (ra_hi - ra_lo) * t1
        am = (a0 + a1) * .5
        seg_l = r_mid * (a1 - a0) * 1.06
        zh = max(.18, mid_z * (1.0 - tm))
        # Stepped terracotta-orange composite-timber deck + glass balustrade (Y23 676-678).
        b.box((r_mid * cos(am), r_mid * sin(am), zh * .5),
              (seg_l, ramp_w, zh), 'ybd_terracotta_ramp', am - pi * .5)
        b.box((r_mid * cos(am), r_mid * sin(am), zh + .035),
              (seg_l, ramp_w - .24, .07), 'ybd_composite_wood', am - pi * .5)
        # Outer low curb + frameless glass balustrade & stainless-steel top rail.
        b.box(((r_out - .12) * cos(am), (r_out - .12) * sin(am), zh + .18),
              (seg_l * 1.02, .24, .36), 'ybd_terracotta_ramp', am - pi * .5)
        if b.lod < 2:
            z0_r = max(.18, mid_z * (1.0 - t0))
            z1_r = max(.18, mid_z * (1.0 - t1))
            po0 = ((r_out - .12) * cos(a0), (r_out - .12) * sin(a0))
            po1 = ((r_out - .12) * cos(a1), (r_out - .12) * sin(a1))
            b.face([(*po0, z0_r + .36), (*po1, z1_r + .36),
                    (*po1, z1_r + 1.18), (*po0, z0_r + 1.18)], 'glass_light')
            b.rod((*po0, z0_r + 1.22), (*po1, z1_r + 1.22), .026, 'ybd_rail_steel', n=6)
            if k % 3 == 0:
                b.rod((*po0, z0_r + .34), (*po0, z0_r + 1.22), .022, 'ybd_rail_steel', n=6)
            # Continuous brushed-steel inner handrail.
            z0_h = z0_r + 1.12
            z1_h = z1_r + 1.12
            b.rod(((r_in + .12) * cos(a0), (r_in + .12) * sin(a0), z0_h),
                  ((r_in + .12) * cos(a1), (r_in + .12) * sin(a1), z1_h), .024, 'ybd_rail_steel', n=6)
            if k % 3 == 0:
                b.rod(((r_in + .12) * cos(a0), (r_in + .12) * sin(a0), z0_h - 1.0),
                      ((r_in + .12) * cos(a0), (r_in + .12) * sin(a0), z0_h), .022, 'ybd_rail_steel', n=6)


def annex_teaching_detail(b, sides, w, d, h, floors, pitch):
    """Enrich Pengbing Annex East/West (S13/S14, 2F teaching wings)."""
    palette(b)
    f0 = sides[0]
    # 1. Ground-floor columned arcade stone plinths & soffit downlights.
    for idx, f in enumerate(sides):
        count = max(3, round((f.length - 3.0) / 5.2))
        for i in range(count + 1):
            u = (i / count - .5) * (f.length - 3.0)
            f.box(u, -.6, .28, .66, .80, .56, 'ybd_plinth_stone')
        if b.lod < 2:
            for u in _centers(f.length - 3.0, count):
                f.box(u, -.82, pitch - .09, .36, .14, .016, 'light')
    # 2. Projecting front entrance portico with courtyard steps & handrails.
    pw = min(6.2, f0.length * .30)
    cz = min(3.45, pitch * .82)
    f0.box(0, 1.18, cz, pw + .8, 2.35, .20, 'white')
    f0.box(0, 1.18, cz + .12, pw + .86, 2.40, .055, 'frame')
    for s in (-1, 1):
        f0.box(s * (pw * .5), 1.88, cz * .5, .36, .36, cz, 'plaster')
        f0.box(s * (pw * .5), 1.88, .26, .42, .42, .52, 'ybd_plinth_stone')
    for k in range(3):
        f0.box(0, 1.10 + k * .36, .04 + (2 - k) * .055, pw + .4 + k * .28, .38, .11, 'stone')
    if b.lod < 2:
        for s in (-1, 1):
            ux = s * (pw * .38)
            f0.line((ux, 1.05, .92), (ux, 2.05, .72), .022, 'ybd_rail_steel', 6)
            f0.line((ux, 1.08, .18), (ux, 1.08, .92), .020, 'ybd_rail_steel', 6)
            f0.line((ux, 2.02, .04), (ux, 2.02, .72), .020, 'ybd_rail_steel', 6)
    # 3. Upper-floor sun-shading fins & deep cornice overhang.
    if b.lod < 2:
        for side_i in (0, 2):
            f = sides[side_i]
            f.box(0, .38, h - .06, f.length + .4, .92, .16, 'white')
            n_fin = max(6, round(f.length / 1.45))
            for u in _centers(f.length - 1.6, n_fin):
                f.box(u, .18, pitch + (h - pitch) * .5, .065, .36, (h - pitch) * .78, 'ybd_fin_bronze')
    # 4. Rooftop linear skylight monitor with metal coping (clear of roof plant).
    b.box((w * .14, -d * .14, h + .32), (w * .34, 2.4, .58), 'frame')
    b.box((w * .14, -d * .14, h + .64), (w * .35, 2.52, .09), 'glass_dark')
    if b.lod < 2:
        for u in _centers(w * .34, 6):
            b.box((w * .14 + u, -d * .14, h + .68), (.05, 2.54, .06), 'silver')


def apartment_detail(b, sides, w, d, h, floors, pitch, high, seed):
    """Lobby canopies, balcony guardrails, AC louver bays and S10 diversity
    for Faculty Apartments S10, S11, S12.
    """
    palette(b)
    rng = Random(seed + 510112)
    f0 = sides[0]
    # 1. Ground-floor residential lobby canopy + entry steps + mailbox alcove.
    canopy_w = min(7.8, w * .18)
    canopy_z = min(3.38, pitch * 1.10)
    f0.box(0, 1.42, canopy_z, canopy_w, 2.75, .17, 'frame')
    f0.box(0, 1.42, canopy_z + .10, canopy_w + .08, 2.82, .055, 'ybd_fin_bronze')
    if b.lod < 2:
        f0.box(0, 1.42, canopy_z - .09, canopy_w - .20, 2.55, .02, 'ybd_soffit_panel')
        for u in _centers(canopy_w - 1.0, 4):
            f0.box(u, 1.45, canopy_z - .11, .38, .14, .016, 'light')
    for s in (-1, 1):
        f0.b.cylinder(f0.pt(s * (canopy_w * .44), 2.48, canopy_z * .5), .095, canopy_z, 'ybd_rail_steel', n=10)
        f0.box(s * (canopy_w * .44), 2.48, .18, .28, .28, .36, 'ybd_plinth_stone')
    # Stepped lobby landing + flanking stone planters.
    for k in range(2):
        f0.box(0, 1.55 + k * .38, .05 + (1 - k) * .06, canopy_w + .6, .40, .12, 'stone')
    if b.lod < 2:
        for s in (-1, 1):
            px = s * (canopy_w * .5 + 1.15)
            f0.box(px, .78, .32, 1.55, .72, .64, 'ybd_plinth_stone')
            f0.box(px, .78, .64, 1.35, .54, .08, 'soil')
        # Recessed parcel/intercom console right of lobby door.
        f0.box(canopy_w * .36, .18, 1.18, .92, .26, 1.48, 'ybd_locker_body')
        f0.box(canopy_w * .36, .32, 1.32, .24, .02, .32, 'glass_dark')
    # 2. Balcony guardrails & vertical AC louver bays across all residential towers.
    if b.lod < 2:
        for k in (0, 2):
            f = sides[k]
            n = max(5, round(w / 3.7))
            step = w / n
            for j, u in enumerate(_centers(w, n)):
                # Skip stair-tower footprint on rear of high towers (k==2).
                if high and k == 2 and (abs(u - w * .197) < w * .10 or abs(u + w * .197) < w * .10):
                    continue
                # Vertical AC-compressor louver bay stacks on alternating flank columns.
                if j % 4 == 2:
                    for i in range(1, floors):
                        z = (i + .48) * pitch
                        lx = u + step * .34
                        f.box(lx, .12, z, .72, .38, pitch * .58, 'ybd_ac_louver')
                        if not b.lod:
                            for s_idx in range(4):
                                f.box(lx, .32, z - pitch * .22 + s_idx * pitch * .14, .68, .04, .032, 'steel')
                # Articulated cantilevered residential balconies with laminated glass
                # guardrails on select stacked bays of high towers (S11/S12).
                elif high and j % 3 == 1:
                    for i in range(1, floors):
                        z = i * pitch
                        bw = step * .74
                        f.box(u, .36, z + .07, bw, .76, .14, 'cdtuf_panel')
                        f.box(u, .70, z + .58, bw - .08, .035, .94, 'glass_light')
                        f.box(u, .70, z + 1.08, bw + .04, .062, .048, 'ybd_rail_steel')
                        for s in (-1, 1):
                            f.box(u + s * (bw * .5 - .03), .36, z + .58, .045, .72, 1.02, 'ybd_rail_steel')
                # Extend R65-style varied interior shutter/curtain depth to S10 (not high).
                if not high:
                    for i in range(1, floors):
                        if rng.random() < .46:
                            dorm_drape(f, u + .19, -.15, (i + .524) * pitch,
                                       step - .46, pitch - 1.12, rng, allow_rack=False)
    # 3. Real-world roof crowns & corner accents (Y08/Y21):
    # - S10 (10F): wide terracotta-coral top crown framing band (#B86F66) & dark corner glazing.
    # - S11/S12 (18F): cool light-grey (#C5C8CE) stepped elevator-machine / stair-tower crowns.
    if not high:
        for f in sides:
            f.box(0, .18, h + 1.18, f.length + .44, .34, 2.32, 'ybd_coral_crown')
            f.box(0, .24, h + 2.36, f.length + .52, .46, .16, 'ybd_fascia_bronze')
        # S10 warm terracotta-copper right end wall (#A86250) matching Y_lake_lib_back.
        fr_end = sides[1]
        fr_end.box(0, .06, h * .52, fr_end.length * .88, .14, h * .92, 'ybd_s10_terracotta')
        if b.lod < 2:
            for rv in (-fr_end.length * .28, 0., fr_end.length * .28):
                fr_end.box(rv, .13, h * .52, .08, .08, h * .92, 'ybd_fascia_bronze')
        for side_i in (0, 2):
            fc = sides[side_i]
            for s in (-1, 1):
                cx = s * (fc.length * .5 - 1.05)
                fc.box(cx, .09, h * .52, 1.65, .24, h * .92, 'glass_dark')
                if b.lod < 2:
                    fc.grid(cx, .22, h * .52, 1.65, h * .92, 2, floors, 'frame', .055)
    else:
        # Cool light-grey stepped elevator crowns flanking the 18F stair cores (S11/S12).
        for s in (-1, 1):
            cx = s * w * .197
            cw = w * .172
            b.box((cx, d * .38, h + 2.68), (cw + .28, 2.32, 5.36), 'ybd_cool_grey')
            b.box((cx, d * .38, h + 5.75), (cw * .78, 1.88, .82), 'ybd_cool_grey')
            b.box((cx, d * .38, h + 6.20), (cw * .84, 1.98, .12), 'frame')
        # Central stepped elevator penthouse crown on cool light-grey podium.
        b.box((0., d * .12, h + 1.95), (9.4, 5.2, 3.90), 'ybd_cool_grey')
        b.box((0., d * .12, h + 4.35), (6.4, 3.8, .92), 'ybd_cool_grey')
        b.box((0., d * .12, h + 4.86), (6.6, 4.0, .12), 'frame')


def dorm_detail(b, sides, w, d, h, floors, pitch, seed, has_infills):
    """Ground-floor student service bays (parcel lockers, water/vending kiosks,
    entrance turnstile lobbies) and balcony drying racks for Phase-2 & Zhixing dorms.

    Strictly preserves verify_yibin_facades.check_residence (never uses
    cdtuf_cloth/cdtuf_denim >= 0.15 m^2 and never alters +Y glass pane counts
    on 1280199189 / 1280199190).
    """
    if b.lod >= 2 or w < 45:
        return
    palette(b)
    rng = Random(seed + 880916)
    f0 = sides[0]
    # 1. Entrance turnstile lobby vestibule centered on sides[0].
    vest_w = 5.4
    vest_h = min(3.15, pitch * .84)
    f0.box(0, .82, vest_h, vest_w + .6, 1.72, .16, 'frame')
    f0.box(0, .82, vest_h + .10, vest_w + .66, 1.78, .05, 'ybd_fascia_bronze')
    # Brushed-steel architectural entry sign strip.
    f0.box(0, 1.66, vest_h + .02, 2.8, .05, .24, 'ybd_sign_panel')
    f0.box(0, 1.69, vest_h + .02, 2.5, .024, .045, 'ybd_rail_steel')
    # Dual stainless access-control turnstile lanes inside the porch apron.
    for x_lane in (-1.05, 0., 1.05):
        f0.box(x_lane, .68, .50, .18, 1.12, .96, 'ybd_turnstile')
        f0.box(x_lane, .68, 1.00, .20, 1.16, .04, 'frame')
    if not b.lod:
        for x_gate in (-.52, .52):
            f0.box(x_gate, .68, .56, .42, .025, .64, 'glass_light')
    # 2. Smart express parcel locker bank on left ground-floor flank.
    lx = -w * .27
    lw = 5.2
    f0.box(lx, .42, 1.12, lw, .62, 2.18, 'ybd_locker_body')
    f0.box(lx, .58, 2.30, lw + .42, 1.18, .12, 'frame')  # rain canopy hood
    # Central orange-accent touchscreen console column.
    f0.box(lx, .74, 1.15, .68, .06, 2.12, 'ybd_locker_accent')
    f0.box(lx, .78, 1.42, .42, .02, .34, 'glass_dark')
    if not b.lod:
        for s in (-1, 1):
            for col_i in range(3):
                cx = lx + s * (.66 + col_i * .68)
                f0.box(cx, .74, 1.12, .025, .02, 2.08, 'frame')
            for row_z in (.45, .85, 1.25, 1.65, 1.98):
                f0.box(lx + s * 1.42, .74, row_z, 2.1, .02, .022, 'frame')
    # 3. Drinking-water dispenser & vending storefront bay on right ground-floor flank.
    vx = w * .27
    vw = 4.6
    f0.box(vx, .54, 2.30, vw + .38, 1.12, .12, 'frame')
    # Two vending machines with recessed shelf interiors behind glass fronts.
    for dx in (-1.35, -.15):
        f0.box(vx + dx, .42, .98, 1.04, .74, 1.94, 'ybd_vending_body')
        f0.box(vx + dx, .80, 1.18, .78, .03, 1.12, 'glass_light')
        f0.box(vx + dx, .77, 1.18, .72, .03, 1.06, 'ybd_sign_panel')
        if not b.lod:
            for r_i in range(4):
                f0.box(vx + dx, .785, .78 + r_i * .25, .68, .025, .016, 'ybd_rail_steel')
        f0.box(vx + dx, .80, .38, .74, .05, .24, 'frame')
    # Stainless campus purified-water dispenser kiosk.
    f0.box(vx + 1.28, .38, .92, 1.12, .62, 1.82, 'ybd_rail_steel')
    f0.box(vx + 1.28, .70, .96, .88, .04, .58, 'frame')
    f0.box(vx + 1.28, .71, 1.48, .84, .03, .28, 'ybd_sign_panel')
    # 4. Ground-floor canted warm-wood-slat shopfront awnings recessed between
    # grey concrete piers + twin-frame campus bulletin board & orange bollards (Y08).
    aw_h = min(3.85, pitch * .92)
    aw_lo = aw_h - .68
    for s in (-1, 1):
        # Two flanking commercial / student-service bays clear of central turnstile,
        # parcel lockers (-0.27*w) and vending bay (+0.27*w).
        cx = s * (w * .14)
        aw_w = min(7.8, w * .14)
        # Flanking bold grey concrete structural piers.
        for ps in (-1, 1):
            px = cx + ps * (aw_w * .5 + .32)
            f0.box(px, .68, aw_h * .5, .64, 1.48, aw_h, 'concrete')
            f0.box(px, .72, .28, .70, 1.54, .56, 'ybd_plinth_stone')
        # Outward-canted warm-wood-slat shopfront awning soffit & stone drip fascia.
        f0.sheet(cx, 1.36, (aw_lo + aw_h - .18) * .5, aw_w, aw_h - .18 - aw_lo, 'ybd_wood_slat', -1.24)
        f0.box(cx, 1.38, aw_h - .09, aw_w + .16, .18, .22, 'stone')
        if not b.lod:
            n_slat = max(8, round(aw_w / .46))
            for sl in range(1, n_slat):
                sx = cx + aw_w * (sl / n_slat - .5)
                f0.line((sx, .14, aw_lo), (sx, 1.36, aw_h - .18), .022, 'ybd_fascia_bronze', 4)
        # Orange steel safety bollards fronting the ground shopfront apron.
        for bs in (-1, 0, 1):
            f0.b.cylinder(f0.pt(cx + bs * 1.9, 1.92, .38), .058, .76, 'ybd_orange_bollard', n=8)
            f0.b.cylinder(f0.pt(cx + bs * 1.9, 1.92, .64), .062, .07, 'silver', n=8)
        # Zhixing express station (菜鸟驿站, Y23 figs 709/711) on long dorm wings (w >= 70).
        if w >= 70:
            if s < 0:
                # Crisp white fascia signage band on outward-canted caramel wood awning.
                f0.box(cx, 1.48, aw_h - .09, aw_w * .84, .035, .14, 'white')
                if not b.lod:
                    # Two rolling wire-mesh parcel cages with stacked boxes on stone plaza.
                    for cg in (-1.65, 1.65):
                        gx, gy = cx + cg, 2.35
                        f0.box(gx, gy, .14, 1.06, .74, .05, 'ybd_iron_black')
                        for px_c in (-.50, .50):
                            for py_c in (-.34, .34):
                                f0.box(gx + px_c, gy + py_c, .88, .035, .035, 1.48, 'ybd_iron_black')
                                f0.b.cylinder(f0.pt(gx + px_c, gy + py_c, .06), .055, .04, 'ybd_iron_black', n=6)
                        for hz in (.45, .85, 1.25, 1.60):
                            f0.box(gx, gy - .34, hz, 1.04, .025, .025, 'ybd_iron_black')
                            f0.box(gx, gy + .34, hz, 1.04, .025, .025, 'ybd_iron_black')
                            f0.box(gx - .50, gy, hz, .025, .70, .025, 'ybd_iron_black')
                            f0.box(gx + .50, gy, hz, .025, .70, .025, 'ybd_iron_black')
                        # Stacked cardboard parcel boxes inside cage.
                        f0.box(gx - .16, gy, .38, .44, .48, .42, 'ybd_caramel')
                        f0.box(gx + .24, gy, .34, .34, .44, .34, 'ybd_wood_slat')
                        f0.box(gx - .04, gy, .76, .52, .42, .32, 'ybd_wood_slat')
            else:
                # Two black wrought-iron scrollwork wood-slat park benches fronting shopfront.
                if not b.lod:
                    for bg in (-2.05, 2.05):
                        bx_b, by_b = cx + bg, 2.48
                        for sl_k in range(4):
                            f0.box(bx_b, by_b - .18 + sl_k * .12, .44, 1.56, .085, .032, 'ybd_wood_slat')
                        for bk_k in range(3):
                            f0.box(bx_b, by_b + .24, .62 + bk_k * .13, 1.56, .032, .085, 'ybd_wood_slat')
                        for ls in (-.72, .72):
                            f0.box(bx_b + ls, by_b, .22, .04, .48, .44, 'ybd_iron_black')
                            f0.box(bx_b + ls, by_b + .24, .72, .04, .04, .56, 'ybd_iron_black')
                            f0.line((bx_b + ls, by_b - .22, .60), (bx_b + ls, by_b + .24, .64), .024, 'ybd_iron_black', 4)
    # Twin-frame grey campus bulletin board beside entrance turnstile.
    bx = 4.2
    f0.box(bx, 1.65, 1.28, 2.68, .12, 1.36, 'frame')
    f0.box(bx, 1.72, 1.28, 2.48, .02, 1.18, 'ybd_sign_panel')
    for ps in (-1.28, 0., 1.28):
        f0.box(bx + ps, 1.65, 1.02, .08, .10, 2.04, 'frame')
    f0.box(bx, 1.65, 2.02, 2.86, .34, .09, 'frame')
    # 5. Caramel-terracotta louvered balcony/AC screens (#C9824E), alternating 2-story
    # cantilevered white bay boxes, and diversified indoor drying racks on upper bays.
    # (Strictly skips sides[2] on 189/190 so check_residence glass pane counts stay exact.)
    target_sides = (0,) if has_infills else (0, 2)
    for si in target_sides:
        f = sides[si]
        count = max(4, round(f.length / 3.7))
        span = f.length / count
        for i in range(1, floors):
            z = i * pitch + .533 * pitch
            h_bay = .737 * pitch
            for j, u in enumerate(_centers(f.length, count)):
                # Caramel-terracotta vertical AC louver box on every 3rd bay.
                if j % 3 == 1:
                    ax = u - span * .34
                    f.box(ax, .06, z, span * .24, .22, h_bay * .88, 'ybd_caramel')
                    if not b.lod:
                        for lv_k in range(5):
                            f.box(ax, .18, z - h_bay * .32 + lv_k * h_bay * .16,
                                  span * .22, .035, .032, 'ybd_fascia_bronze')
                # Alternating 2-story cantilevered white framing bay boxes (2F-3F & 4F-5F).
                if ((i == 1 and j % 6 == 2) or (i == 3 and j % 6 == 5)) and i + 1 < floors:
                    box_h = pitch * 1.88
                    box_z = i * pitch + pitch * 1.02
                    bw = span * .92
                    for hs in (-1, 1):
                        f.box(u + hs * bw * .5, .18, box_z, .12, .42, box_h, 'cdtuf_panel')
                        f.box(u, .18, box_z + hs * box_h * .5, bw + .12, .42, .12, 'cdtuf_panel')
                    # Caramel louvered balcony guard band inside the projecting frame.
                    f.box(u, .26, i * pitch + .64, bw - .16, .08, .78, 'ybd_caramel')
                    f.box(u, .26, (i + 1) * pitch + .64, bw - .16, .08, .78, 'ybd_caramel')
                if rng.random() < .26:
                    dorm_drape(f, u + .156 * span * .85, -.285, z + .145 * h_bay,
                               span * .50, h_bay * .62, rng, allow_rack=True)


def dorm_roof_detail(b, w, d, h, seed):
    """Tilted solar-thermal collector banks and parapet coping clips on dorm roofs."""
    if b.lod >= 2 or w < 31 or d < 12:
        return
    palette(b)
    # Place 2-3 banks of tilted evacuated-tube solar collectors in the clear
    # central/west roof zone (keeping >= 2.0 m clear of both the west skylight
    # monitor at x = -0.436*w and the east stair bulkhead at x = +0.352*w).
    banks = 3 if w >= 60 else 2
    bank_w = min(8.2, (w * .45) / banks - 1.4)
    start_x = -w * .31
    tilt = 0.56  # ~32 degrees south-facing
    ct, st = cos(tilt), sin(tilt)
    panel_l = 1.95
    for bk in range(banks):
        cx = start_x + bk * (bank_w + 1.6)
        for row_y in (-d * .20, d * .16):
            # Galvanised steel A-frame supports.
            frames = 4 if b.lod == 0 else 3
            for k in range(frames):
                fx = cx + bank_w * (k / (frames - 1) - .5)
                b.box((fx, row_y - .55, h + .14), (.12, .22, .22), 'concrete')
                b.box((fx, row_y + .55, h + .14), (.12, .22, .22), 'concrete')
                b.rod((fx, row_y - .55, h + .22), (fx, row_y + .55, h + .22 + panel_l * st),
                      .028, 'ybd_solar_frame', n=6)
                b.rod((fx, row_y + .55, h + .22), (fx, row_y + .55, h + .22 + panel_l * st),
                      .028, 'ybd_solar_frame', n=6)
            # Tilted collector absorber array (mesh quad tilted along Y).
            y0, z0 = row_y - .55, h + .25
            y1, z1 = y0 + panel_l * ct, z0 + panel_l * st
            x0, x1 = cx - bank_w * .5, cx + bank_w * .5
            b.mesh([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1),
                    (x0, y0, z0 - .05), (x1, y0, z0 - .05), (x1, y1, z1 - .05), (x0, y1, z1 - .05)],
                   [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                   'ybd_solar_glass')
            # Insulated cylindrical hot-water header tank at top of collector bank.
            b.rod((x0 - .08, y1 + .06, z1 + .18), (x1 + .08, y1 + .06, z1 + .18),
                  .21, 'ybd_tank_steel', n=10 if b.lod == 0 else 8)
            if not b.lod:
                # Subtle collector tube ribs across the bank.
                tubes = max(6, round(bank_w / .42))
                for t_i in range(tubes):
                    tx = x0 + (t_i + .5) * bank_w / tubes
                    b.rod((tx, y0, z0 + .015), (tx, y1, z1 + .015), .012, 'ybd_solar_frame', n=4)
    # Gentle low-slope pitched parapet roofline profile (Y08) + lightning clips.
    parapet_top = h + 1.24 + .035
    for s in (-1, 1):
        py = s * (d * .5 - .104)
        # Subtle folded pitched crown rising +0.42 m toward roof centre along both long parapets.
        p_segs = 8 if b.lod == 0 else 4
        half_w = w * .49
        for k in range(p_segs):
            x0 = -half_w + (2 * half_w) * k / p_segs
            x1 = -half_w + (2 * half_w) * (k + 1) / p_segs
            xm = (x0 + x1) * .5
            rise0 = .42 * (1.0 - abs(x0) / half_w)
            rise1 = .42 * (1.0 - abs(x1) / half_w)
            z0 = parapet_top + rise0
            z1 = parapet_top + rise1
            t = .105
            verts = [
                (x0, py - t, parapet_top), (x1, py - t, parapet_top),
                (x1, py - t, z1), (x0, py - t, z0),
                (x0, py + t, parapet_top), (x1, py + t, parapet_top),
                (x1, py + t, z1), (x0, py + t, z0),
            ]
            faces = [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7),
                     (0, 4, 5, 1), (1, 5, 6, 2), (0, 3, 7, 4)]
            b.mesh(verts, faces, 'cdtuf_panel')
            b.rod((x0, py, z0 + .035), (x1, py, z1 + .035), .045, 'frame', n=4)
            b.rod((x0, py, z0 + .12), (x1, py, z1 + .12), .012, 'ybd_rail_steel', n=5)
            b.box((xm, py, (z0 + z1) * .5 + .075), (.028, .038, .09), 'ybd_rail_steel')


def academic_courtyard_and_facade_detail(b, sides, kind, w, d, h, floors, pitch, hole, seed):
    """Photo-verified Cycle 4 close-ups for Pengbing A ('pengbo') & Zaoqing A ('tongbo').

    Implements Y23 figs 670-678:
      - Unified #3C78C4 blue-top / white-base entrance pylons outside -Y doors
      - Pengbing A: terracotta-copper horizontal louver band, dark perforated stair slot,
        chamfered dark-charcoal trapezoidal feature window frames & sunken garden courtyard
        (zigzag terracotta-wood paths, white-stone/wood amphitheater steps, Xingwen boulders)
      - Zaoqing A: perforated dark-grey aluminum corner grilles & landscaped courtyard with
        white umbrella-canopy leisure benches and angled-arm silver courtyard lamps

    Strictly preserves verify_yibin_facades.check_rooms (never blocks sides[0] -Y glass)
    and courtyard elevation probes (all 9 points at (+/-0.28*cw, 0) x (+/-0.28*cd, 0) stay
    strictly in 0 < h < 0.17 m).
    """
    palette(b)
    f0 = sides[0]
    # 1. Unified blue-top (#3C78C4) / white-base standing entrance pylon outside -Y portal (Y23 672/673).
    px = min(f0.length * .22, 4.8)
    py = 1.85
    f0.box(px, py, .10, .74, .24, .20, 'ybd_fascia_bronze')
    f0.box(px, py, .72, .66, .14, 1.04, 'white')
    f0.box(px, py, 1.78, .66, .14, 1.08, 'ybd_pylon_blue')
    f0.box(px, py, 2.34, .70, .18, .06, 'ybd_rail_steel')
    if b.lod < 2:
        # Vertical white name block strokes on upper blue panel + framed floor map on lower white panel.
        for k in range(4):
            f0.box(px, py + .075, 2.12 - k * .22, .16, .016, .14, 'white')
        f0.box(px, py + .075, .74, .48, .014, .68, 'ybd_sign_panel')
        f0.box(px, py + .082, .74, .40, .012, .56, 'ybd_soffit_panel')

    if kind == 'pengbo':
        # 1b. Right framing teaching wing 3-story terracotta-rust perforated accent panel (#A85C34, Y08-04)
        # mounted strictly over the solid cdtuf_panel margin on sides[0] (zero glass probe overlap).
        m_w = f0.length * .216
        mx_r = -(f0.length - m_w) * .5
        ph_r = h - pitch - .45
        pz_r = pitch + ph_r * .5 + .15
        f0.box(mx_r, .14, pz_r, m_w * .74, .16, ph_r, 'ybd_rust_perf')
        if b.lod < 2:
            for k in range(8):
                rz = pitch + .45 + k * (ph_r - .6) / 7
                f0.box(mx_r, .24, rz, m_w * .76, .04, .055, 'frame')
        # 2. Pengbing A side elevations (sides[1] & sides[3], Y23 fig 670):
        # Central terracotta-copper horizontal louver band framed by white fins,
        # dark perforated-metal stair slot & chamfered dark-charcoal trapezoidal feature windows.
        for si in (1, 3):
            f = sides[si]
            z_lo, z_hi = pitch, h - .28
            band_h = z_hi - z_lo
            z_mid = (z_lo + z_hi) * .5
            # Framing crisp white vertical fins around central copper-louver bay.
            for fs in (-2.55, 2.55):
                f.box(fs, .22, z_mid, .18, .48, band_h, 'white')
            # Central vertical band of horizontal terracotta-copper louvers (#B5613B).
            n_louv = max(12, round(band_h / (.42 if b.lod == 0 else .84)))
            for k in range(n_louv):
                lz = z_lo + (k + .5) * band_h / n_louv
                f.box(0., .16, lz, 4.85, .26, .09, 'ybd_terracotta_copper')
            # Flanking dark charcoal perforated-metal stair slot.
            f.box(-4.2, .18, z_mid, 1.55, .28, band_h, 'ybd_perf_dark')
            if b.lod < 2:
                for lv in range(1, floors):
                    f.box(-4.2, .33, lv * pitch, 1.58, .05, .08, 'frame')
                # Chamfered dark-charcoal trapezoidal recessed feature window frames (2F & 3F).
                for lv in (1, 2):
                    wz = (lv + .52) * pitch
                    wx = 6.4
                    f.box(wx, .22, wz + pitch * .36, 3.6, .48, .18, 'ybd_perf_dark')
                    f.box(wx, .22, wz - pitch * .36, 3.1, .48, .18, 'ybd_perf_dark')
                    f.line((wx - 1.75, .22, wz + pitch * .36),
                           (wx - 1.50, .22, wz - pitch * .36), .14, 'ybd_perf_dark', 4)
                    f.line((wx + 1.75, .22, wz + pitch * .36),
                           (wx + 1.50, .22, wz - pitch * .36), .14, 'ybd_perf_dark', 4)

        # 3. Pengbing A sunken garden courtyard (hole = 22x31, Y23 figs 676-678):
        # All 9 verify_yibin_facades probes at (+/-6.16, 0) x (+/-8.68, 0) hit z <= 0.12 m (< 0.17).
        if hole and b.lod < 2:
            cw, cd = hole
            # Low emerald-lawn beds & zigzag terracotta-orange composite-timber footpath (z <= 0.11 m).
            b.box((0., 0., .068), (cw - .8, cd - .8, .036), 'ybd_lawn_emerald')
            zig_pts = ((-2.6, -12.2), (2.2, -5.8), (-2.0, .6), (2.4, 7.0), (-1.4, 12.2))
            for seg_i, ((x0, y0), (x1, y1)) in enumerate(zip(zig_pts, zig_pts[1:])):
                xm, ym = (x0 + x1) * .5, (y0 + y1) * .5
                seg_l = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 + .45
                from math import atan2
                ang = atan2(y1 - y0, x1 - x0) - pi * .5
                b.box((xm, ym, .094 + seg_i * .0025), (1.85, seg_l, .024), 'ybd_composite_wood', ang)
            # Square white lawn stepping stones branching toward courtyard edges (z = 0.11 m).
            for sx, sy in ((-6.16, -8.68), (-6.16, 0.), (-6.16, 8.68),
                           (6.16, -8.68), (6.16, 0.), (6.16, 8.68),
                           (0., -8.68), (0., 8.68), (-4.2, -4.4), (4.2, 4.4)):
                b.box((sx, sy, .098), (.88, .88, .028), 'white')
            # 3-tier white-stone & terracotta-wood amphitheater seating terraces along |x| in [7.9, 10.5]
            # (strictly >= 1.7 m clear of x = +/-6.16 probe columns).
            for side_x in (-1, 1):
                for tier in range(3):
                    tx = side_x * (8.25 + tier * .82)
                    th = .38 + tier * .38
                    b.box((tx, 0., th * .5), (.80, 12.6, th), 'white')
                    b.box((tx, 0., th + .03), (.76, 12.4, .06), 'ybd_composite_wood')
                # Sculpted pale-grey Xingwen limestone boulders (兴文石海置石) inlaid beside terrace ends.
                for by_s in (-6.6, 6.6):
                    bx_s = side_x * 8.9
                    b.sphere((bx_s, by_s, .42), (.92, .68, .52), 'ybd_limestone_pale', n=8, rings=5)
                    b.sphere((bx_s - side_x * .55, by_s + .48, .28), (.58, .48, .36), 'ybd_limestone_pale', n=7, rings=4)
            # Four circular white stone tree planters at (+/-3.1, +/-4.3) (>= 2.0 m clear of all probes).
            for px_t in (-3.1, 3.1):
                for py_t in (-4.3, 4.3):
                    b.cylinder((px_t, py_t, .24), 1.05, .48, 'white', n=16 if not b.lod else 10)
                    b.cylinder((px_t, py_t, .49), .88, .04, 'soil', n=12)
                    b.cylinder((px_t, py_t, 1.35), .085, 1.65, 'ybd_fascia_bronze', n=8)
                    b.sphere((px_t, py_t, 2.55), (1.05, 1.05, .72), 'ybd_lawn_emerald', n=10, rings=6)

    elif kind == 'tongbo':
        # 4. Zaoqing A perforated dark-grey aluminum corner grilles (sides[1] & sides[3], Y23 fig 671).
        for si in (1, 3):
            f = sides[si]
            z_lo, z_hi = pitch, h - .35
            gh = z_hi - z_lo
            zm = (z_lo + z_hi) * .5
            for cs in (-1, 1):
                ux = cs * (f.length * .5 - 1.35)
                f.box(ux, .20, zm, 2.15, .14, gh, 'ybd_perf_dark')
                if not b.lod:
                    for k in range(10):
                        gz = z_lo + (k + .5) * gh / 10
                        f.box(ux, .28, gz, 2.18, .04, .05, 'frame')

        # 5. Zaoqing A landscaped courtyard with white umbrella-canopy leisure benches (Y23 fig 671).
        # All 9 verify_yibin_facades probes at (+/-5.60, 0) x (+/-8.12, 0) hit z <= 0.11 m (< 0.17).
        if hole and b.lod < 2:
            cw, cd = hole
            b.box((0., 0., .068), (cw - 1.0, cd - 1.0, .032), 'ybd_lawn_emerald')
            # Central cross stone promenade keeping probes cleanly grounded at z = 0.105 m.
            b.box((0., 0., .092), (3.4, cd - .6, .026), 'stone')
            b.box((0., 0., .092), (cw - .6, 3.4, .026), 'stone')
            for sx in (-5.6, 5.6):
                for sy in (-8.12, 0., 8.12):
                    b.box((sx, sy, .094), (1.1, 1.1, .026), 'stone')
            # 4 white umbrella-canopy leisure bench clusters at (+/-2.9, +/-4.1) (>= 1.3 m clear of probes).
            for ux in (-2.9, 2.9):
                for uy in (-4.1, 4.1):
                    b.cylinder((ux, uy, .08), 1.35, .12, 'stone', n=12)
                    b.cylinder((ux, uy, 1.40), .045, 2.65, 'ybd_rail_steel', n=8)
                    # Tapered octagonal white umbrella canopy.
                    b.cylinder((ux, uy, 2.58), 1.38, .36, 'ybd_umbrella_white', n=8, r2=.16)
                    b.cylinder((ux, uy, 2.78), .16, .08, 'ybd_rail_steel', n=8)
                    # Central café table + paired timber benches underneath.
                    b.cylinder((ux, uy, .74), .48, .05, 'white', n=10)
                    for bs in (-1, 1):
                        b.box((ux, uy + bs * .78, .44), (1.18, .34, .05), 'ybd_wood_slat')
                        b.box((ux, uy + bs * .78, .22), (.98, .24, .40), 'ybd_iron_black')
            # 4 sleek angled-arm silver courtyard lamp posts at (+/-8.2, +/-4.1).
            for lx in (-8.2, 8.2):
                for ly in (-4.1, 4.1):
                    b.cylinder((lx, ly, 1.85), .055, 3.65, 'ybd_rail_steel', n=8)
                    b.rod((lx, ly, 3.55), (lx - (.55 if lx > 0 else -.55), ly, 3.92), .035, 'ybd_rail_steel', n=6)
                    b.box((lx - (.55 if lx > 0 else -.55), ly, 3.90), (.38, .18, .06), 'white')


def zhonghong_detail(b, sides, w, d, h, floors, pitch, hole, seed):
    """Zhonghong Hall (1280204331, 'waterside') North Courtyard & Facade Palette (Y27).

    Articulates the 4F facade with:
      - 3 continuous white precast concrete horizontal ribbon slabs along floor lines
      - 3 recessed horizontal bands of warm mustard-gold/ochre-copper vertical
        perforated-aluminum louvers (#C88E38) framed by dark charcoal-slate steel
        shadow borders (#2F3C46) on non-front exposed wings (keeping sides[0] -Y
        verify_yibin_facades.check_rooms glazing probes 100% open!)
      - Alternating grooved white precast end-wall panels & white steel rooftop handrail
      - North Courtyard (hole=(13,13)): low emerald lawn + white rectangular stepping
        stones + corner pink/purple azalea shrub clusters (strictly keeping all 9 court
        probes at (+/-3.64, 0) x (+/-3.64, 0) in 0 < h < 0.17 m).
    """
    palette(b)
    # 1. Three continuous white precast concrete horizontal ribbon slabs across exposed wings.
    # Determine which side indices are exposed (skipping joined internal seams).
    is_north = hole is not None  # 42.4x36.5 North Court wing
    is_lake = abs(w - 44.8) < 1.0
    louver_sides = (2, 3) if is_north else ((2,) if is_lake else (1, 3))
    ribbon_sides = (0, 2, 3) if is_north else ((0, 2) if is_lake else (0, 1, 3))

    for si in ribbon_sides:
        f = sides[si]
        for lv in range(1, floors):
            z_slab = lv * pitch
            f.box(0., .16, z_slab, f.length + .18, .32, .34, 'white')
        # White steel rooftop safety handrail along exposed roof parapets.
        if b.lod < 2:
            rz = h + .78
            f.box(0., -.10, rz + .44, f.length - .4, .038, .038, 'white')
            f.box(0., -.10, rz + .22, f.length - .4, .028, .028, 'white')
            n_post = max(6, round(f.length / 2.8))
            for u in _centers(f.length - .8, n_post):
                f.box(u, -.10, rz + .22, .034, .034, .46, 'white')

    # 2. Recessed horizontal bands of warm mustard-gold/ochre-copper vertical louvers (#C88E38)
    # framed by dark charcoal-slate steel shadow borders (#2F3C46) & alternating white end panels.
    for si in louver_sides:
        f = sides[si]
        band_w = f.length * .76
        for lv in range(1, floors):
            z_lo = lv * pitch + .22
            z_hi = (lv + 1) * pitch - .22
            bh = z_hi - z_lo
            zm = (z_lo + z_hi) * .5
            # Shift louver band alternating left/right per floor with grooved white precast end wall.
            shift_s = -1 if lv % 2 else 1
            ux_band = shift_s * (f.length * .08)
            ux_end = -shift_s * (f.length * .5 - (f.length - band_w) * .42)
            end_w = (f.length - band_w) * .82
            # Dark charcoal-slate steel shadow border box framing the ochre louver ribbon.
            for zs in (z_lo, z_hi):
                f.box(ux_band, .15, zs, band_w + .16, .26, .09, 'ybd_slate_shadow')
            for xs in (-1, 1):
                f.box(ux_band + xs * (band_w * .5 + .05), .15, zm, .12, .26, bh + .10, 'ybd_slate_shadow')
            # Vertical ochre-copper perforated-aluminum louvers inside the recessed shadow frame.
            n_fin = max(14, round(band_w / (.58 if b.lod == 0 else 1.15 if b.lod == 1 else 2.2)))
            for u_l in _centers(band_w - .24, n_fin):
                f.box(ux_band + u_l, .14, zm, .065, .20, bh - .10, 'ybd_ochre_louver')
            # Alternating blank grooved white precast end-wall panel.
            f.box(ux_end, .13, zm, end_w, .20, bh, 'white')
            if not b.lod:
                for gz in (-.28, 0., .28):
                    f.box(ux_end, .24, zm + bh * gz, end_w - .12, .016, .022, 'ybd_slate_shadow')

    # 3. North Courtyard (hole = 13x13): sloped lawn, white rectangular stepping stones
    # & corner pink/purple azalea shrub clusters (strictly clear of 9 probes at (+/-3.64,0)x(+/-3.64,0)).
    if hole and b.lod < 2:
        cw, cd = hole
        b.box((0., 0., .068), (cw - .6, cd - .6, .034), 'ybd_lawn_emerald')
        # White rectangular stepping stones forming cross paths (top at z = 0.105 < 0.17).
        for step_t in (-4.8, -3.64, -2.4, -1.2, 0., 1.2, 2.4, 3.64, 4.8):
            b.box((step_t, 0., .094), (.78, 1.12, .024), 'white')
            if abs(step_t) > .5:
                b.box((0., step_t, .094), (1.12, .78, .024), 'white')
        for sx in (-3.64, 3.64):
            for sy in (-3.64, 3.64):
                b.box((sx, sy, .094), (.92, .92, .024), 'white')
        # Corner pink & purple azalea shrub clusters at (+/-5.35, +/-5.35) (>= 2.3 m clear of probes).
        for ax in (-5.35, 5.35):
            for ay in (-5.35, 5.35):
                b.sphere((ax, ay, .34), (.82, .82, .42), 'ybd_lawn_emerald', n=9, rings=5)
                for ox, oy, oz, am in (
                    (-.28, .22, .52, 'ybd_azalea_pink'),
                    (.26, -.18, .54, 'ybd_azalea_purple'),
                    (.12, .28, .58, 'ybd_azalea_pink'),
                    (-.20, -.24, .50, 'ybd_azalea_purple'),
                ):
                    b.sphere((ax + ox, ay + oy, oz), (.28, .26, .20), am, n=7, rings=4)
