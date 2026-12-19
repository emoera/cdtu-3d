"""Extended 3D building interiors and architectural exterior trim for Yibin campus.

All coordinates are local to the host building's Kit frame (metres, +Z up,
-Y street front). New materials use the `ybi_` prefix and never mutate shared
materials. All three LODs (0=final, 1=movie, 2=web) are supported, keeping
Web (lod=2) lightweight and preserving every existing verify_yibin_*.py probe.
"""
from math import atan2, cos, pi, sin, tau
from random import Random

_COLOURS = {
    'floor_tile': ('#d4d0c5', .34, .04),
    'marble': ('#ddd8cd', .22, .04),
    'marble_grey': ('#c8c9c6', .24, .04),
    'charcoal_granite': ('#26292e', .11, .06),
    'champagne_bronze': ('#b99a6b', .26, .74),
    'diagrid_steel': ('#25292e', .34, .68),
    'honey_oak': ('#d9944a', .48, .02),
    'whiteboard': ('#eaedea', .26, .04),
    'royal_blue': ('#1d4b8c', .36, .16),
    'travertine': ('#cfc8b8', .48, .02),
    'terrazzo_light': ('#dcd8ce', .28, .03),
    'terrazzo_dark': ('#9d998f', .32, .03),
    'col_tile': ('#e2ded5', .38, .03),
    'wall_warm': ('#e5e0d4', .76, .0),
    'wall_accent': ('#526270', .68, .06),
    'walnut': ('#6e4930', .48, .02),
    'table_oak': ('#c99c68', .52, .02),
    'baffle_wood': ('#b5804d', .56, .02),
    'steel': ('#bcc1c6', .24, .84),
    'downspout': ('#8d9296', .38, .66),
    'bronze': ('#9e7346', .30, .78),
    'plaque_bronze': ('#6c4c34', .34, .68),
    'plaque_face': ('#28323c', .36, .28),
    'menu_board': ('#232c35', .34, .18),
    'seat_teal': ('#3b7a78', .52, .04),
    'seat_amber': ('#cf7c38', .52, .04),
    'seat_cream': ('#dfd9cb', .54, .02),
    'sofa_slate': ('#4e5863', .82, .0),
    'greenboard': ('#284b3c', .64, .02),
    'smartscreen': ('#1c2630', .18, .22),
    'lab_top': ('#393e44', .42, .18),
    'lab_equip': ('#cfd5da', .34, .42),
    'gantry_yellow': ('#d49b2a', .38, .36),
    'book0': ('#9e3c34', .68, .0),
    'book1': ('#34597c', .68, .0),
    'book2': ('#4c7252', .68, .0),
    'book3': ('#c99346', .68, .0),
    'ficus_leaf': ('#2d582c', .58, .0),
    'ficus_bright': ('#3e6f35', .54, .0),
}


def palette(b):
    """Register all ybi_* interior & trim materials cleanly."""
    for name, (colour, rough, metal) in _COLOURS.items():
        b.define('ybi_' + name, colour, rough, metal)
    m = b.define('ybi_warm_led', '#fff1d4', .18, .02)
    if getattr(m, 'node_tree', None):
        p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Emission Color'].default_value = (1.0, .91, .74, 1.0)
            p.inputs['Emission Strength'].default_value = 3.2
    m2 = b.define('ybi_menu_glow', '#fff5df', .22, .02)
    if getattr(m2, 'node_tree', None):
        p = next((n for n in m2.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Emission Color'].default_value = (1.0, .93, .78, 1.0)
            p.inputs['Emission Strength'].default_value = 1.6
    m3 = b.define('ybi_clock_red', '#e8342a', .20, .05)
    if getattr(m3, 'node_tree', None):
        p = next((n for n in m3.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Emission Color'].default_value = (1.0, .18, .12, 1.0)
            p.inputs['Emission Strength'].default_value = 2.4
    m4 = b.define('ybi_vitrine_glass', '#e8f4f8', .04, .0)
    if getattr(m4, 'node_tree', None):
        p = next((n for n in m4.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Alpha'].default_value = .18
            if 'Transmission Weight' in p.inputs:
                p.inputs['Transmission Weight'].default_value = .82
            p.inputs['IOR'].default_value = 1.48


def _centers(length, n):
    for i in range(n):
        yield length * ((i + .5) / n - .5)


def build_s05_canteen_interior(b, w, d, h, floors):
    """Full 1F-2F dining hall interior for Phase-2 Canteen (S05, 88x48x13.8 m).

    The floor meets the 1.58 m recessed arcade and the rear service block
    with polished tiled floors, 8 stainless food-serving bays with glass sneeze
    guards & backlit stall headers, rows of 4-seat & 6-seat dining tables, a
    central grand open stair + flanking glass-balustrade escalators, and pale grey
    linear ceiling baffles with linear LED light bars.
    """
    # The layout is a reconstruction. No Phase-2 seating plan has been verified.
    import yibin_s05_service as service
    web = b.lod == 2
    palette(b)
    service.finishes(b)
    pitch = h / floors
    hx = min(w * .5 - 2.6, 36.0)
    y_front = -d * .5 + 2.4
    y_back = min(d * .5 - 5.0, 14.0)
    depth = y_back - y_front
    steel = 'ybi_diagrid_steel'
    oak = 'ybi_table_oak'
    glass = 'ybi_vitrine_glass'
    aw, ay0, ay1 = 5.2, -5.2, 5.2
    # Keep the occupied zone separate from the slab extents so that the
    # window aisles have a floor even in the lightweight web model.
    edge, south, north = w * .5 - 1.58, -d * .5 + 1.58, y_back + .44
    centre = (south + north) / 2
    span = north - south

    # Build 1F (lv=0) and 2F (lv=1) sunlit dining floors.
    for lv in range(min(2, floors)):
        z0 = lv * pitch + .10
        ceil_z = (lv + 1) * pitch - .24
        # Floor slab (leave central 10.4 m x 10.4 m open atrium stair well on 2F).
        if lv == 0:
            b.box((0., centre, z0 - .05), (edge * 2., span, .10), 'ybi_floor_tile_s05')
        else:
            # Left, right, front & rear floor rings around the central open stair atrium.
            b.box((-(edge + aw) * .5, centre, z0 - .08), (edge - aw, span, .16), 'ybi_floor_tile_s05')
            b.box(((edge + aw) * .5, centre, z0 - .08), (edge - aw, span, .16), 'ybi_floor_tile_s05')
            b.box((0., (south + ay0) * .5, z0 - .08), (aw * 2., ay0 - south, .16), 'ybi_floor_tile_s05')
            b.box((0., (ay1 + north) * .5, z0 - .08), (aw * 2., north - ay1, .16), 'ybi_floor_tile_s05')
            # Glass atrium guardrails wrapping 2F opening.
            for sx in (-aw, aw):
                b.box((sx, 0., z0 + .525), (.03, ay1 - ay0, 1.05), glass)
                b.box((sx, 0., z0 + 1.06), (.07, ay1 - ay0 + .08, .05), 'ybi_steel')
            # The flight rises toward +Y, so the rear edge is the landing.
            b.box((0., ay0, z0 + .525), (2 * aw, .03, 1.05), glass)
            b.box((0., ay0, z0 + 1.06), (2 * aw + .08, .07, .05), 'ybi_steel')

        # Eight illustrative service bays. Keep a clear slot below each screen.
        # Dark cavity behind continuous bright strips, as in the Phase II walk.
        b.box((0., y_back - 1.58, ceil_z + .04), (edge * 2., 4.04, .10), steel)
        b.box((0., y_back + .265, z0 + (pitch - .35) * .5), (edge * 2., .35, pitch - .35), 'ybi_wall_warm')
        bays = 8
        bay_w = (hx * 1.84) / bays
        for bi in range(bays):
            bx = -hx * .92 + (bi + .5) * bay_w
            # Grey-veined marble lower serving counter + stainless top & tray slide rail.
            b.box((bx, y_back - 1.35, z0 + .45), (bay_w - .24, .92, .90), 'ybi_marble_grey')
            b.box((bx, y_back - 1.35, z0 + .925), (bay_w - .20, .98, .05), 'ybi_steel')
            b.box((bx, y_back - 1.91, z0 + .82), (bay_w - .32, .20, .035), 'ybi_steel')
            # Continuous glowing food-photo lightbox header above stainless hatch.
            b.box((bx, y_back - 1.25, z0 + 2.68), (bay_w - .23, .22, .72), 'ybi_menu_board')
            service.decorate(b,bx,y_back,z0,bay_w,bi,lv,ceil_z)
            # Partition pier between serving hatches.
            b.box((bx - bay_w * .5, y_back - .60, z0 + (pitch - .35) * .5), (.20, 1.38, pitch - .35), 'ybi_marble_grey')

        b.box((hx * .92, y_back - .60, z0 + (pitch - .35) * .5),
              (.20, 1.38, pitch - .35), 'ybi_marble_grey')

        # Divide each column at the collar instead of burying a second box.
        shaft_h = ceil_z + .05 - z0 - .32
        for cx in (-28., -18., -8., 8., 18., 28.):
            for cy in (y_front + 4.8, y_front + 13.8, y_back - 4.2):
                b.box((cx, cy, z0 + .32 + shaft_h * .5), (.68, .68, shaft_h), 'ybi_s05_column')
                b.box((cx, cy, z0 + .16), (.72, .72, .32), 'ybi_steel')

        # The 2024 tour shows individual orange perforated backrests.
        # Leave gaps around the columns and preserve the navigation lanes.
        nx, ny = ((8, 9), (6, 7), (4, 5))[b.lod]
        for side in (-1, 1):
            for ix in range(nx):
                tx = side * (7.2 + (ix + .5) * (hx - 9.8) / nx)
                for iy in range(ny):
                    ty = y_front + 2.4 + (iy + .5) * (depth - 7.6) / ny
                    if (min(abs(abs(tx) - cx) for cx in (8., 18., 28.)) < 1.44 and
                            min(abs(ty - cy) for cy in (y_front + 4.8, y_front + 13.8, y_back - 4.2)) < 1.5):
                        continue
                    n = 3 if (ix + iy + lv) % 3 == 0 else 2
                    service.table(b,tx,ty,z0,n,7721+10000*lv+1000*side+100*ix+iy)

        # The dark acoustic backing must have the same void as the slab.
        front, back = south, y_back - 3.6
        if lv == 0:
            for side in (-1, 1):
                b.box((side * (edge + aw) / 2, (front + back) / 2, ceil_z + .10),
                      (edge - aw, back - front, .10), steel)
            for lo, hi in ((front, ay0), (ay1, back)):
                b.box((0, (lo + hi) / 2, ceil_z + .10), (2 * aw, hi - lo, .10), steel)
        else:
            b.box((0., (front + back) / 2, ceil_z + .10), (edge * 2., back - front, .10), steel)
        service.ceiling(b,lv,front,y_back+.09,ceil_z,edge,aw)

    # Open stepped flights with a common landing flush with the second floor.
    run0, run1 = -4.6, 3.8
    z_bot, z_top = .10, pitch + .10
    b.box((0., (run1 + ay1) / 2, z_top - .08), (aw * 2, ay1 - run1, .16), 'ybi_floor_tile_s05')
    for x, span in ((-4.61, 1.18), (-2.34, 1.20), (2.34, 1.20), (4.61, 1.18)):
        b.box((x, run1, z_top + .525), (span, .03, 1.05), glass)
        b.box((x, run1, z_top + 1.06), (span, .06, .05), 'ybi_steel')
    steps = 26
    rise, going = pitch / steps, (run1 - run0) / steps
    for x, width in ((0., 3.40), (-3.45, 1.), (3.45, 1.)):
        for k in range(steps):
            y = run0 + (k + .5) * going
            z = z_bot + (k + 1) * rise
            thick = min(z - z_bot, rise + .20)
            b.box((x, y, z - thick * .5), (width, going, thick), oak if not x else 'ybi_steel')
            if not web:
                b.box((x, y - going * .5 + .025, z + .002),
                      (width - .06, .035, .004), steel if not x else 'ybi_gantry_yellow')
        for sign in (-1, 1):
            px = x + sign * (width * .5 + .018)
            b.rod((px, run0, z_bot + 1.08), (px, run1, z_top + 1.08),
                  .042, steel if x else 'ybi_steel', n=6)
            b.face([(px, run0, z_bot), (px, run1, z_top),
                    (px, run1, z_top + 1.08), (px, run0, z_bot + 1.08)], glass)
            b.rod((px, run0, z_bot + .06), (px, run1, z_top + .06), .055, steel, n=6)


def build_yuebin_lobby_and_offices(b, w, d, h, floors, hole):
    """Double-height stone entry lobby & upper perimeter offices for Yuebin Hall (1280199191)."""
    palette(b)
    pitch = h / floors
    # 1. Double-height stone-clad entry lobby behind sides[0] (-Y front).
    ly0 = -d * .5 + 1.85
    ly1 = -hole[1] * .5 - 1.9 if hole else -d * .18
    lw = min(18.0, w * .44)
    lh = pitch * 2.0 - .22
    ly_mid = (ly0 + ly1) * .5
    ldepth = max(6.5, ly1 - ly0)

    # Polished veined marble lobby floor & dark-bronze perimeter inlay frame.
    b.box((0., ly_mid, .06), (lw, ldepth, .12), 'ybi_marble')
    b.box((0., ly_mid, .125), (lw - 1.2, ldepth - 1.2, .012), 'ybi_bronze')
    b.box((0., ly_mid, .130), (lw - 1.5, ldepth - 1.5, .012), 'ybi_marble')
    # Side travertine walls & architectural columns framing the lobby hall.
    for s in (-1, 1):
        b.box((s * (lw * .5 - .14), ly_mid, lh * .5), (.28, ldepth, lh), 'ybi_travertine')
        b.box((s * 5.2, ly0 + 2.6, lh * .5), (.76, .76, lh), 'ybi_travertine')
        b.box((s * 5.2, ly0 + 2.6, .18), (.82, .82, .26), 'ybi_bronze')

    # Rear full-height vertical wood-slat architectural feature wall & crest disc.
    b.box((0., ly1 - .14, lh * .5), (lw - .6, .28, lh), 'ybi_wall_accent')
    slats = (32, 16, 10)[min(b.lod, 2)]
    for k in range(slats):
        sx = -lw * .34 + (k + .5) * (lw * .68) / slats
        b.box((sx, ly1 - .32, lh * .52), (.085, .14, lh - .55), 'ybi_baffle_wood')
    # Subtle circular brushed-bronze crest medallion mounted flush against the feature wall (-Y).
    b.rod((0., ly1 - .36, 4.35), (0., ly1 - .44, 4.35), .92, 'ybi_bronze', n=28 if b.lod == 0 else 14)
    b.rod((0., ly1 - .43, 4.35), (0., ly1 - .47, 4.35), .76, 'ybi_plaque_face', n=28 if b.lod == 0 else 14)

    # Sculpted curved stone-and-walnut reception desk centered in front of feature wall.
    ry = ly1 - 2.35
    b.box((0., ry, .54), (4.6, .95, 1.04), 'ybi_marble')
    b.box((0., ry - .48, .54), (4.4, .08, .88), 'ybi_walnut')
    b.box((0., ry, 1.08), (4.72, 1.05, .06), 'ybi_bronze')
    # Pair of architectural brass desk lamps on reception counter.
    for ls in (-1.55, 1.55):
        b.cylinder((ls, ry - .10, 1.28), .022, .34, 'ybi_bronze', n=8)
        b.box((ls, ry - .10, 1.46), (.34, .14, .05), 'ybi_bronze')
        b.box((ls, ry - .10, 1.43), (.28, .10, .02), 'ybi_warm_led')
    # Twin brushed-steel elevator doors flanking the rear lobby core.
    for s in (-1, 1):
        ex = s * (lw * .41)
        b.box((ex, ly1 - .26, 1.28), (1.84, .22, 2.52), 'ybi_plaque_bronze')
        b.box((ex - .39, ly1 - .32, 1.24), (.74, .06, 2.34), 'ybi_steel')
        b.box((ex + .39, ly1 - .32, 1.24), (.74, .06, 2.34), 'ybi_steel')
        b.box((ex, ly1 - .36, 1.24), (.025, .04, 2.34), 'ybi_plaque_face')
        b.box((ex, ly1 - .36, 2.66), (.42, .05, .14), 'ybi_warm_led')

    # Contemporary lounge seating groups & potted indoor ficus planters.
    for s in (-1, 1):
        gx = s * 6.2
        gy = ly_mid - .4
        # Articulated tufted slate sofa (legs, cushions, armrests & backrest) + marble table.
        b.box((gx, gy + .85, .28), (2.25, .86, .18), 'ybi_sofa_slate')
        for cs in (-1, 0, 1):
            b.box((gx + cs * .68, gy + .80, .43), (.64, .74, .12), 'ybi_sofa_slate')
            b.box((gx + cs * .68, gy + 1.16, .68), (.64, .18, .44), 'ybi_sofa_slate')
        for arm in (-1, 1):
            b.box((gx + arm * 1.06, gy + .85, .48), (.16, .86, .42), 'ybi_sofa_slate')
            for fy in (.52, 1.18):
                b.cylinder((gx + arm * 1.0, gy + fy, .10), .024, .20, 'ybi_bronze', n=6)
        b.box((gx, gy - .25, .36), (1.35, .74, .055), 'ybi_marble')
        for lx in (-.55, .55):
            for ly_t in (-.28, .28):
                b.cylinder((gx + lx, gy - .25 + ly_t, .17), .022, .34, 'ybi_bronze', n=6)
        # Indoor stoneware planter + branched ficus crown.
        px = s * (lw * .5 - 1.15)
        b.cylinder((px, ly0 + 1.4, .34), .34, .68, 'ybi_travertine', n=10)
        b.cylinder((px, ly0 + 1.4, 1.08), .045, .96, 'ybi_walnut', n=6)
        for ox, oy, oz, rr, fm in ((0., 0., 1.88, .42, 'ybi_ficus_leaf'),
                                   (-.24, .16, 1.72, .34, 'ybi_ficus_bright'),
                                   (.24, -.14, 1.76, .36, 'ybi_ficus_leaf'),
                                   (.08, .24, 1.66, .30, 'ybi_ficus_bright')):
            b.sphere((px + ox, ly0 + 1.4 + oy, oz), (rr, rr, rr * .85), fm,
                     n=10 if b.lod < 2 else 6, rings=5 if b.lod < 2 else 3)

    # Acoustic coffered lobby ceiling + 3 suspended golden-bronze pendant light rings.
    b.box((0., ly_mid, lh + .06), (lw, ldepth, .14), 'ybi_wall_warm')
    for rx in (-4.8, 0., 4.8):
        rc_r = 1.35 if rx == 0. else .95
        rz = lh - 1.15
        segs = (18, 10, 8)[min(b.lod, 2)]
        for k in range(segs):
            a0, a1 = tau * k / segs, tau * (k + 1) / segs
            p0 = (rx + rc_r * cos(a0), ly_mid + rc_r * sin(a0), rz)
            p1 = (rx + rc_r * cos(a1), ly_mid + rc_r * sin(a1), rz)
            b.rod(p0, p1, .048, 'ybi_bronze', n=6)
            b.rod((p0[0], p0[1], rz - .038), (p1[0], p1[1], rz - .038), .024, 'ybi_warm_led', n=5)
        for k in range(3):
            a = tau * k / 3
            p = (rx + rc_r * cos(a), ly_mid + rc_r * sin(a))
            b.rod((*p, rz + .04), (*p, lh), .010, 'ybi_steel', n=4)

    # 2. Visible upper office & meeting room depth behind 2F-6F glazing (|y| near perimeter).
    if b.lod >= 2:
        return
    for lv in range(2, floors):
        z0 = lv * pitch + .08
        for side_y in (-1, 1):
            ry_o = side_y * (d * .5 - 2.4)
            for cx in (-14., -5.5, 5.5, 14.):
                # Conference / office table + chairs + ceiling linear light.
                b.box((cx, ry_o, z0 + .74), (2.8, 1.15, .05), 'ybi_walnut')
                b.box((cx, ry_o, z0 + .36), (2.4, .10, .72), 'ybi_steel')
                b.box((cx, ry_o, z0 + pitch - .32), (2.6, .16, .06), 'ybi_warm_led')
                if not b.lod:
                    for cs in (-1, 1):
                        for j in (-1, 0, 1):
                            b.box((cx + j * .85, ry_o + cs * .82, z0 + .46), (.42, .42, .06), 'ybi_sofa_slate')


def build_rotunda_interior(b, w, d, h):
    """Circular sunlit exhibition & reading atrium under Pengbing Rotunda (S15) oculus."""
    palette(b)
    rx, ry = w * .5, d * .5
    r_inner = min(rx, ry) - 1.32
    mid_z = h * .52
    oc_r = min(rx, ry) * .34
    n_ring = (36, 20, 16)[min(b.lod, 2)]

    # 1. Concentric terrazzo floor rings with inlaid brass divider rings.
    # Match the angle origin as well as the chord count of the exterior
    # steps. A generic cylinder starts on an arbitrary orthogonal vector.
    def disc(radius, bottom, top, mat, count):
        points = [(radius * cos(tau * i / count), radius * sin(tau * i / count), z)
                  for z in (bottom, top) for i in range(count)]
        sides = [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
        b.mesh(points, sides + [tuple(reversed(range(count))), tuple(range(count, 2 * count))], mat)

    disc(min(rx, ry), 0., .12, 'ybi_terrazzo_light', (64, 44, 32)[min(b.lod, 2)])
    disc(r_inner * .56, .12, .132, 'ybi_terrazzo_dark', n_ring)
    disc(r_inner * .28, .132, .139, 'ybi_terrazzo_light', n_ring)
    for r_brass in (r_inner * .56, r_inner * .28):
        for k in range(n_ring):
            a0, a1 = tau * k / n_ring, tau * (k + 1) / n_ring
            b.rod((r_brass * cos(a0), r_brass * sin(a0), .136),
                  (r_brass * cos(a1), r_brass * sin(a1), .136), .016, 'ybi_bronze', n=4)

    # 2. Central circular timber-slat reading bench around a sculptural planter plinth.
    r_bench = 2.05
    b_segs = 18 if b.lod == 0 else 12
    for k in range(b_segs):
        a0, a1 = tau * k / b_segs, tau * (k + 1) / b_segs
        am = (a0 + a1) * .5
        sl = r_bench * (a1 - a0) * 1.04
        b.box((r_bench * cos(am), r_bench * sin(am), .45), (sl, .58, .065), 'ybi_table_oak', am - pi * .5)
        if k % 3 == 0:
            b.box((r_bench * cos(am), r_bench * sin(am), .22), (.12, .48, .42), 'ybi_bronze', am - pi * .5)
    b.cylinder((0., 0., .38), 1.15, .76, 'ybi_travertine', n=24)
    b.cylinder((0., 0., .78), 1.02, .08, 'soil', n=24)
    # Multi-branch organic indoor ficus centerpiece (forked limbs + 9 overlapping foliage clusters).
    b.cylinder((0., 0., 1.24), .085, .92, 'ybi_walnut', n=8, r2=.065)
    limbs = ((.48, .32, 2.28), (-.52, .26, 2.18), (.08, -.54, 2.34))
    for lx, ly, lz in limbs:
        b.rod((0., 0., 1.62), (lx, ly, lz), .046, 'ybi_walnut', n=6, r2=.024)
    clusters = (
        (0., 0., 2.74, .68, .68, .52, 'ybi_ficus_leaf'),
        (.56, .34, 2.46, .56, .52, .44, 'ybi_ficus_bright'),
        (-.58, .30, 2.38, .58, .50, .44, 'ybi_ficus_leaf'),
        (.10, -.62, 2.48, .54, .56, .45, 'ybi_ficus_bright'),
        (-.34, -.44, 2.24, .46, .48, .38, 'ybi_ficus_leaf'),
        (.48, -.32, 2.22, .48, .44, .38, 'ybi_ficus_leaf'),
        (-.18, .56, 2.52, .50, .48, .40, 'ybi_ficus_bright'),
        (.26, .42, 2.78, .44, .42, .34, 'ybi_ficus_bright'),
        (-.28, -.10, 2.76, .46, .44, .36, 'ybi_ficus_leaf'),
    )
    for cx, cy, cz, rx_c, ry_c, rz_c, fm in (clusters if b.lod < 2 else clusters[:4]):
        b.sphere((cx, cy, cz), (rx_c, ry_c, rz_c), fm, n=(18, 10, 7)[min(b.lod, 2)],
                 rings=(10, 6, 4)[min(b.lod, 2)])

    # 3. Eight radial perimeter book/exhibition alcoves with inward-facing colorful books & vitrines.
    book_mats = ('ybi_book0', 'ybi_book1', 'ybi_book2', 'ybi_book3')
    alcoves = 8
    for k in range(alcoves):
        a = tau * k / alcoves + pi / alcoves
        # Leave main -Y entrance arc open.
        if -pi * .68 < a - tau < -pi * .32 or -pi * .68 < a < -pi * .32:
            continue
        r_back = r_inner - .78
        r_shelf = r_inner - .98
        rot = a - pi * .5
        # Rear walnut backing panel + vertical side cheeks + 5 inward-facing shelves with books.
        b.box((r_back * cos(a), r_back * sin(a), 1.32), (2.25, .08, 2.40), 'ybi_walnut', rot)
        for s_side in (-1, 1):
            du = s_side * 1.10
            sx = r_shelf * cos(a) + du * cos(rot)
            sy = r_shelf * sin(a) + du * sin(rot)
            b.box((sx, sy, 1.32), (.06, .42, 2.40), 'ybi_walnut', rot)
        for sh in range(6):
            sz = .18 + sh * .42
            b.box((r_shelf * cos(a), r_shelf * sin(a), sz), (2.18, .40, .04), 'ybi_table_oak', rot)
            if not b.lod and sh < 5:
                for bi in range(5):
                    du = (bi - 2.0) * .40
                    bx = (r_shelf - .04) * cos(a) + du * cos(rot)
                    by = (r_shelf - .04) * sin(a) + du * sin(rot)
                    b.box((bx, by, sz + .15), (.32, .26, .26), book_mats[(k + sh + bi) % 4], rot)
        # Angled museum exhibition vitrine pedestal with crystal-clear glass hood & bronze frame.
        if k % 2 == 0:
            vx, vy = (r_inner - 2.35) * cos(a), (r_inner - 2.35) * sin(a)
            b.box((vx, vy, .52), (1.15, .64, .96), 'ybi_travertine', rot)
            b.box((vx, vy, 1.04), (.62, .32, .14), 'ybi_bronze', rot)
            b.box((vx, vy, 1.47), (1.12, .62, .016), 'ybi_vitrine_glass', rot)
            cr, sr = cos(rot), sin(rot)
            for dx_v in (-.54, .54):
                for dy_v in (-.29, .29):
                    px = vx + dx_v * cr - dy_v * sr
                    py = vy + dx_v * sr + dy_v * cr
                    b.cylinder((px, py, 1.24), .012, .48, 'ybi_bronze', n=6)
            for dy_v in (-.29, .29):
                px = vx - dy_v * sr
                py = vy + dy_v * cr
                b.box((px, py, 1.24), (1.08, .012, .46), 'ybi_vitrine_glass', rot)
            for dx_v in (-.54, .54):
                px = vx + dx_v * cr
                py = vy + dx_v * sr
                b.box((px, py, 1.24), (.012, .58, .46), 'ybi_vitrine_glass', rot)

    # 4. Second-floor circular mezzanine reading ring gallery & curved glass balustrade.
    r_mez_in = oc_r + 1.15
    # The annular slab in rotunda_detail already supports the gallery.
    m_segs = (24, 16, 12)[min(b.lod, 2)]
    for k in range(m_segs):
        a0, a1 = tau * k / m_segs, tau * (k + 1) / m_segs
        # Curved frameless glass balustrade & stainless handrail around oculus ring.
        p0 = (r_mez_in * cos(a0), r_mez_in * sin(a0))
        p1 = (r_mez_in * cos(a1), r_mez_in * sin(a1))
        b.rod((*p0, mid_z + 1.22), (*p1, mid_z + 1.22), .026, 'ybi_steel', n=6)
        b.face([(*p0, mid_z + .24), (*p1, mid_z + .24),
                (*p1, mid_z + 1.16), (*p0, mid_z + 1.16)], 'glass_light')
        if k % 3 == 0:
            b.cylinder((*p0, mid_z + .72), .022, .98, 'ybi_steel', n=6)

    # 5. Radial curved timber ceiling ribs converging onto the central oculus skylight.
    ribs = (16, 10, 8)[min(b.lod, 2)]
    for k in range(ribs):
        a = tau * k / ribs
        p0 = ((oc_r + .18) * cos(a), (oc_r + .18) * sin(a), h - .26)
        p1 = ((r_inner + .75) * cos(a), (r_inner + .75) * sin(a), h - .42)
        b.rod(p0, p1, .085, 'ybi_baffle_wood', n=6)
    # Warm circular cove light ring framing the underside of the oculus drum.
    for k in range(ribs):
        a0, a1 = tau * k / ribs, tau * (k + 1) / ribs
        b.rod(((oc_r + .08) * cos(a0), (oc_r + .08) * sin(a0), h - .22),
              ((oc_r + .08) * cos(a1), (oc_r + .08) * sin(a1), h - .22), .035, 'ybi_warm_led', n=5)


def build_teaching_lab_ext(b, sides, kind, w, d, h, floors, pitch, hole, seed):
    """Deepened classroom/lab behind-glass interiors & crisp exterior architectural trim.

    Strictly preserves verify_yibin_facades.check_rooms (>3 m probes on tongbo/
    pengbo/waterside) by adding interior rooms ONLY to non-roomed teaching/lab
    wings while adding exterior architectural trim (downspouts, air-curtains,
    bronze-bezel building name plaques, cornice drip caps) across wings.
    """
    if b.lod >= 2:
        return
    palette(b)
    rng = Random(seed + 7301)

    # 1. Crisp exterior architectural trim across academic, lab, office & canteen wings.
    # - Corner vertical aluminium rainwater downspouts with wall brackets & splash shoes.
    for idx, f in enumerate(sides):
        if f.length < 12.:
            continue
        for s in (-1, 1):
            u = s * (f.length * .5 - .68)
            f.line((u, .08, .22), (u, .08, h - .15), .055, 'ybi_downspout', 8)
            f.line((u, .08, .24), (u, .26, .08), .055, 'ybi_downspout', 6)  # splash shoe
            if not b.lod:
                for lv in range(1, floors + 1):
                    bz = min(h - .35, lv * pitch - .45)
                    f.box(u, .04, bz, .14, .12, .05, 'ybi_steel')
        # Subtle extruded cornice drip-flashing cap along the top wall rim.
        f.box(0., .06, h + .03, f.length + .08, .12, .055, 'ybi_steel')

    # - Primary front entrance air-curtain box & bronze-framed building name plaque.
    f0 = sides[0]
    if f0.length >= 16.:
        # Overhead brushed-steel air-curtain unit recessed at entry transom.
        f0.box(0., -.24, min(3.05, pitch * .76), 2.15, .26, .22, 'ybi_steel')
        # Architectural building name plaque mounted cleanly beside main portal.
        px = min(f0.length * .32, 6.8)
        f0.box(px, .09, 1.65, 1.48, .08, .54, 'ybi_plaque_bronze')
        f0.box(px, .135, 1.65, 1.32, .02, .40, 'ybi_plaque_face')
        if not b.lod:
            for s in (-1, 1):
                f0.box(px, .15, 1.65 + s * .14, 1.12, .012, .024, 'ybi_bronze')

    # 2. Behind-glass classroom & engineering lab interiors on non-roomed teaching/lab wings.
    if kind not in ('teaching', 'lab') or min(w, d) < 12.:
        return
    is_lab = kind == 'lab'
    for si in (0, 2):
        f = sides[si]
        n_rooms = max(2, min(6, int((f.length - 4.0) / 9.0)))
        for lv in range(1, floors):
            z0 = lv * pitch + .08
            for j, u in enumerate(_centers(f.length - 4.0, n_rooms)):
                # Rear partition & 4-panel sliding whiteboard + red-LED digital clock (Y23 675).
                f.box(u, -3.4, z0 + pitch * .48, 7.6, .16, pitch - .32, 'ybi_wall_warm')
                f.box(u - .4, -3.28, z0 + 1.55, 4.4, .05, 1.25, 'ybi_whiteboard')
                f.box(u - .4, -3.25, z0 + 1.55, 1.4, .06, 1.15, 'ybi_smartscreen')
                # Red-LED digital classroom clock (500 x 187 mm) mounted left of board.
                f.box(u - 3.05, -3.27, z0 + 2.15, .50, .06, .187, 'ybi_diagrid_steel')
                f.box(u - 3.05, -3.23, z0 + 2.15, .42, .02, .12, 'ybi_clock_red')
                # Suspended white linear LEDs + ceiling fan / projector.
                f.box(u, -1.75, z0 + pitch - .36, 6.2, .16, .06, 'ybi_warm_led')
                if not b.lod:
                    f.box(u, -1.9, z0 + pitch - .58, .38, .32, .14, 'ybi_lab_equip')
                if is_lab and j % 2 == 0:
                    # Heavy engineering lab workbenches, steel frames, test consoles, stools & gantry.
                    for rx in (-2.2, 0., 2.2):
                        f.box(u + rx, -1.55, z0 + .86, 1.72, .86, .065, 'ybi_lab_top')
                        f.box(u + rx - .42, -1.55, z0 + .42, .68, .72, .78, 'ybi_lab_equip')
                        for ls_x in (-.78, .78):
                            for ls_y in (-.36, .36):
                                f.box(u + rx + ls_x, -1.55 + ls_y, z0 + .42, .055, .055, .82, 'ybi_steel')
                        if not b.lod:
                            # Instrument shelf riser + oscilloscope/CNC display console + lab stool.
                            f.box(u + rx, -1.86, z0 + 1.24, 1.62, .26, .04, 'ybi_steel')
                            for ps in (-.74, .74):
                                f.box(u + rx + ps, -1.86, z0 + 1.08, .04, .06, .42, 'ybi_steel')
                            f.box(u + rx + .18, -1.78, z0 + 1.12, .56, .28, .38, 'ybi_smartscreen')
                            f.box(u + rx + .18, -1.63, z0 + 1.14, .44, .02, .26, 'ybi_seat_teal')
                            f.box(u + rx - .42, -1.78, z0 + 1.08, .38, .30, .28, 'ybi_lab_equip')
                            # Round steel lab stool in front of workbench.
                            f.b.cylinder(f.pt(u + rx + .35, -.88, z0 + .56), .17, .055, 'ybi_seat_amber', n=10)
                            f.b.cylinder(f.pt(u + rx + .35, -.88, z0 + .28), .028, .54, 'ybi_steel', n=8)
                    f.box(u, -1.55, z0 + pitch - .64, 7.2, .22, .24, 'ybi_gantry_yellow')
                elif is_lab:
                    # Y23 fig 674 Computer Lab: honey-oak desks w/ white-framed horizontal-striped
                    # frosted glass partitions & flat monitors.
                    for row_i in range(2):
                        ry = -1.15 - row_i * 1.05
                        f.box(u, ry, z0 + .75, 6.4, .64, .045, 'ybi_honey_oak')
                        f.box(u, ry - .30, z0 + 1.04, 6.4, .035, .54, 'glass_light')
                        f.box(u, ry - .30, z0 + 1.32, 6.44, .05, .04, 'ybi_whiteboard')
                        for div_x in (-2.1, 0., 2.1):
                            f.box(u + div_x, ry, z0 + .38, .05, .60, .74, 'ybi_diagrid_steel')
                            if not b.lod:
                                f.box(u + div_x, ry - .16, z0 + 1.02, .48, .04, .32, 'ybi_smartscreen')
                else:
                    # Y23 fig 675 Standard Classroom: grey/orange multimedia podium & 3-column x 2-aisle
                    # warm honey-oak desks (#D9944A) on matte-black steel frames + ceiling fans.
                    f.box(u + 2.45, -2.55, z0 + .52, 1.15, .64, 1.02, 'ybi_lab_equip')
                    f.box(u + 2.45, -2.22, z0 + .68, 1.08, .05, .36, 'ybi_seat_amber')
                    for col_x in (-2.25, 0., 2.25):
                        for row_i in range(2):
                            ry = -1.12 - row_i * .94
                            f.box(u + col_x, ry, z0 + .74, 1.65, .50, .045, 'ybi_honey_oak')
                            for lx in (-.72, .72):
                                f.box(u + col_x + lx, ry, z0 + .37, .04, .44, .74, 'ybi_diagrid_steel')
                            if not b.lod:
                                for cs in (-.42, .42):
                                    f.box(u + col_x + cs, ry + .36, z0 + .44, .38, .34, .045, 'ybi_honey_oak')


def build_residential_foyer_and_rooms(b, sides, kind, w, d, h, floors, pitch, seed, has_infills):
    """Ground-floor glazed lobby foyers & upper-floor loft-bed/living room silhouettes.

    Strictly stays recessed behind glazing (out <= -0.55 m), never uses
    cdtuf_cloth/cdtuf_denim, and never adds +Y glazing on 189/190 so
    verify_yibin_facades.check_residence remains 100% exact.
    """
    if b.lod >= 2 or w < 30.:
        return
    palette(b)
    rng = Random(seed + 9901)
    f0 = sides[0]

    # 1. Ground-floor glazed entry foyer interior behind sides[0] vestibule (Y08 fig 18).
    # Pale-beige marble backdrop wall behind oak reception counter w/ royal-blue「成工之家」band
    # & flanking blue/white building registration plaques.
    f0.box(0., -2.2, .06, 7.6, 4.2, .12, 'ybi_terrazzo_light')
    f0.box(0., -4.1, pitch * .48, 7.6, .20, pitch - .24, 'ybi_marble')
    f0.box(0., -3.98, 2.05, 3.2, .04, .46, 'ybi_royal_blue')  # royal-blue「成工之家」backdrop crest
    for s in (-1, 1):
        f0.box(s * 2.65, -3.98, 1.65, .72, .035, .96, 'ybi_whiteboard')
        f0.box(s * 2.65, -3.96, 1.98, .72, .02, .22, 'ybi_royal_blue')
    # Warm-oak reception counter + timber lounge bench.
    f0.box(-1.6, -2.55, .56, 2.6, .74, 1.08, 'ybi_table_oak')
    f0.box(-1.6, -2.17, .62, 1.85, .03, .28, 'ybi_royal_blue')
    f0.box(-1.6, -2.55, 1.12, 2.7, .80, .05, 'ybi_marble')
    f0.box(2.3, -2.5, .44, 2.0, .52, .06, 'ybi_table_oak')
    f0.box(0., -2.0, pitch - .32, 5.4, .18, .06, 'ybi_warm_led')

    # 1b. Zhixing Dormitory ground-floor public study lounge, silent study carrels & public laundry
    # behind sides[0] clear ground-floor glazing (w >= 55; Y08-19/20, Y23-689).
    if kind == 'dorm' and w >= 55.:
        book_mats = ('ybi_book0', 'ybi_book1', 'ybi_book2', 'ybi_book3')
        # Zone A (left flank, u in [-24.0, -7.2]): Public Study Lounge (Y08-19).
        # Twin honey-oak open grid bookcases flanking round wood-top wire-base cafe tables & cream bucket chairs.
        lx_c = -15.6
        f0.box(lx_c, -2.35, .05, 16.4, 4.1, .10, 'ybi_terrazzo_light')
        f0.box(lx_c, -4.25, pitch * .48, 16.4, .16, pitch - .24, 'ybi_wall_warm')
        f0.box(lx_c, -2.2, pitch - .28, 14.0, .18, .06, 'ybi_warm_led')
        for bkx in (-22.6, -8.6):
            # Honey-oak open grid bookcase loaded with colorful books.
            f0.box(bkx, -3.75, 1.24, 2.4, .38, 2.38, 'ybi_honey_oak')
            for sh in range(5):
                sz = .24 + sh * .46
                f0.box(bkx, -3.55, sz, 2.36, .34, .035, 'ybi_table_oak')
                if not b.lod and sh < 4:
                    for bi in range(5):
                        f0.box(bkx - .88 + bi * .44, -3.58, sz + .15, .34, .24, .26,
                               book_mats[(sh + bi) % 4])
        # Three round wood-top wire-base cafe tables & cream bucket chairs.
        for tx in (-19.2, -15.6, -12.0):
            ty = -2.25
            f0.b.cylinder(f0.pt(tx, ty, .74), .48, .045, 'ybi_honey_oak', n=14 if not b.lod else 8)
            f0.b.cylinder(f0.pt(tx, ty, .37), .035, .72, 'ybi_diagrid_steel', n=6)
            f0.b.cylinder(f0.pt(tx, ty, .08), .30, .03, 'ybi_diagrid_steel', n=10)
            for ca in (.5, 2.6, 4.7):
                cx_c, cy_c = tx + .78 * cos(ca), ty + .78 * sin(ca)
                f0.b.cylinder(f0.pt(cx_c, cy_c, .44), .24, .055, 'ybi_seat_cream', n=10)
                f0.b.cylinder(f0.pt(cx_c, cy_c, .22), .03, .42, 'ybi_diagrid_steel', n=6)
                f0.box(cx_c + .20 * cos(ca), cy_c + .20 * sin(ca), .66, .34, .055, .38, 'ybi_seat_cream')

        # Zone B (central-right flank, u in [+7.2, +17.6]): Silent Study Carrels (Y08-20).
        # Dual rows of curved-wing honey-oak individual carrel desks w/ overhead cabinets & black cantilever chairs.
        sx_c = 12.4
        f0.box(sx_c, -2.35, .05, 10.2, 4.1, .10, 'ybi_terrazzo_light')
        f0.box(sx_c, -4.25, pitch * .48, 10.2, .16, pitch - .24, 'ybi_wall_warm')
        f0.box(sx_c, -2.2, pitch - .28, 8.8, .18, .06, 'ybi_warm_led')
        for row_y in (-1.55, -3.15):
            for k in range(5):
                ux = 8.4 + k * 2.0
                # Carrel desktop, side curved-wing privacy dividers, back panel & lockable overhead cabinet.
                f0.box(ux, row_y, .75, 1.88, .68, .045, 'ybi_honey_oak')
                f0.box(ux, row_y - .34, 1.18, 1.88, .045, .86, 'ybi_honey_oak')
                f0.box(ux, row_y - .18, 1.48, 1.84, .34, .34, 'ybi_table_oak')
                for ds in (-.92, .92):
                    f0.box(ux + ds, row_y, .84, .045, .70, 1.38, 'ybi_honey_oak')
                # Matte-black mesh cantilever chair.
                f0.box(ux, row_y + .42, .45, .44, .42, .05, 'ybi_sofa_slate')
                f0.box(ux, row_y + .62, .74, .44, .05, .44, 'ybi_sofa_slate')
                if not b.lod:
                    for ls in (-.18, .18):
                        f0.box(ux + ls, row_y + .42, .22, .03, .40, .44, 'ybi_diagrid_steel')

        # Zone C (far-right flank, u in [+18.4, +26.4]): Public Laundry (Y23-689).
        # Dual rows of crisp white top-loading washing machines flanking a half-height beige ceramic tile divider.
        wx_c = 22.4
        f0.box(wx_c, -2.35, .05, 7.8, 4.1, .10, 'ybi_floor_tile')
        f0.box(wx_c, -4.25, pitch * .48, 7.8, .16, pitch - .24, 'ybi_wall_warm')
        f0.box(wx_c, -2.2, pitch - .28, 6.6, .18, .06, 'ybi_warm_led')
        # Half-height warm-beige ceramic tile plumbing divider wall down the center.
        f0.box(wx_c, -2.35, .64, 7.2, .22, 1.24, 'ybi_marble')
        for side_y in (-1, 1):
            wy = -2.35 + side_y * .68
            for k in range(7):
                ux = 19.3 + k * 1.02
                f0.box(ux, wy, .48, .64, .66, .92, 'ybi_whiteboard')
                f0.box(ux, wy, .95, .52, .48, .03, 'ybi_smartscreen')
                f0.box(ux, wy - side_y * .26, .98, .62, .12, .07, 'ybi_steel')

    # 2. Recessed upper-floor dorm loft-bed/desk (上床下桌) or apartment living room silhouettes.
    target_sides = (0,) if (kind == 'dorm' and has_infills) else (0, 2)
    for si in target_sides:
        f = sides[si]
        bays = max(4, min(10, round(f.length / 5.2)))
        for lv in range(1, min(floors, 7)):
            z0 = lv * pitch + .08
            for j, u in enumerate(_centers(f.length - 3.0, bays)):
                if rng.random() > .45:
                    continue
                if kind == 'dorm':
                    # Student loft-bed/desk unit (上床下桌) recessed at out = -0.85..-1.45 m.
                    f.box(u, -1.15, z0 + .75, 1.85, .62, .045, 'ybi_table_oak')
                    f.box(u, -1.15, z0 + 1.68, 1.92, .86, .06, 'ybi_table_oak')
                    f.box(u, -.72, z0 + 1.88, 1.92, .04, .34, 'ybi_steel')  # upper bunk safety rail
                    for ps in (-1, 1):
                        f.box(u + ps * .92, -1.15, z0 + 1.02, .06, .82, 2.04, 'ybi_steel')
                    if not b.lod and rng.random() < .45:
                        f.box(u + .45, -1.02, z0 + 1.02, .16, .16, .12, 'ybi_warm_led')
                else:
                    # Faculty apartment living room sofa, bookshelf & warm floor lamp glow.
                    f.box(u, -1.25, z0 + .42, 2.15, .82, .68, 'ybi_sofa_slate')
                    f.box(u, -2.05, z0 + 1.15, 2.4, .34, 2.15, 'ybi_walnut')
                    if not b.lod and rng.random() < .40:
                        f.b.cylinder(f.pt(u + 1.35, -1.15, z0 + 1.48), .18, .28, 'ybi_warm_led', n=8)


def build_library_upper_stacks(b, w, d, floors, roof_soffit=None):
    """Enriched 2F-7F reading stacks & warm brass desk lamps inside Yibin Library (|x|,|y| < 19.6).

    Mounts warm brass study lamps directly onto the existing y = +/-16.2 reading tables,
    lines the north/south interior walls (y = +/-19.1) with tall oak bookcases filled with
    colorful books, and populates the east reading wing (x = +16.2, y = -13/-9.8/+8.2/+11.4)
    strictly clear of the return stair SHAFT = (14.6, 18.2, -3.9, 3.4) and y = -4.9 entry.
    """
    if b.lod >= 2:
        return
    palette(b)
    book_mats = ('ybi_book0', 'ybi_book1', 'ybi_book2', 'ybi_book3', 'ybi_walnut', 'ybi_seat_cream')
    bk_rng = Random(7741)
    for i, z in enumerate(floors[1:], 2):
        # Match yibin_atrium.levels and the underside of its structural slab.
        roof = roof_soffit if roof_soffit is not None else floors[-1]*60.5/50. - 1.09
        z_ceil = (floors[i] - .89 if i < len(floors) else roof) - .0125
        # 1. Warm brass dual-arm library reading lamps & sculpted wooden study chairs at y = +/-16.2 tables.
        for sy in (-16.2, 16.2):
            for sx in (-11., -4., 4., 11.):
                for lx in (-1.15, 1.15):
                    b.cylinder((sx + lx, sy, z + .80), .085, .035, 'ybi_bronze', n=10)
                    b.cylinder((sx + lx, sy, z + .99), .018, .36, 'ybi_bronze', n=8)
                    b.box((sx + lx, sy, z + 1.18), (.44, .15, .055), 'ybi_bronze')
                    b.box((sx + lx, sy, z + 1.145), (.38, .11, .02), 'ybi_warm_led')
                # Sculpted oak study chairs neatly seated along both sides of every reading table
                # (|y| >= 15.52 >> r=11.6 m gallery walk ring, 100% clear of verify_yibin_atrium).
                if not b.lod:
                    for side_y in (-1, 1):
                        cy_ch = sy + side_y * .66
                        for cx_off in (-1.08, -.36, .36, 1.08):
                            cx_ch = sx + cx_off
                            b.box((cx_ch, cy_ch, z + .45), (.42, .40, .042), 'ybi_table_oak')
                            b.box((cx_ch, cy_ch + side_y * .19, z + .72), (.42, .038, .26), 'ybi_table_oak')
                            for lx_c in (-.17, .17):
                                for ly_c in (-.16, .16):
                                    b.box((cx_ch + lx_c, cy_ch + ly_c, z + .22), (.032, .032, .44), 'ybi_walnut')
                                b.box((cx_ch + lx_c, cy_ch + side_y * .19, z + .62), (.032, .032, .36), 'ybi_walnut')
        # 1b. Cozy low lounge sofa & coffee-table reading corners near the curved atrium glass
        # at diagonal corners (+/-11.4, +/-11.4) (r = 16.12 m >> 11.6 m, clear of SHAFT & y=-4.9).
        for sx_l in (-1, 1):
            for sy_l in (-1, 1):
                lx_c, ly_c = sx_l * 11.4, sy_l * 11.4
                ang_l = atan2(-sx_l, sy_l)
                # Recessed timber plinth. Local -Y faces the atrium centre.
                b.box((lx_c, ly_c, z + .07), (1.78, .65, .14), 'ybi_walnut', ang_l)
                b.box((lx_c, ly_c, z + .26), (1.95, .78, .24), 'ybi_sofa_slate', ang_l)
                b.box((lx_c - .24 * sin(ang_l), ly_c + .24 * cos(ang_l), z + .56),
                      (1.95, .20, .48), 'ybi_sofa_slate', ang_l)
                # Low round oak & marble coffee table in front of lounge sofa.
                tx_l = lx_c + 1.05 * sin(ang_l)
                ty_l = ly_c - 1.05 * cos(ang_l)
                b.cylinder((tx_l, ty_l, z + .38), .48, .045, 'ybi_marble', n=14 if not b.lod else 8)
                b.cylinder((tx_l, ty_l, z + .012), .27, .024, 'ybi_bronze', n=14)
                b.cylinder((tx_l, ty_l, z + .19), .04, .36, 'ybi_bronze', n=6)
                # Warm brass floor reading lamp beside each lounge corner.
                if not b.lod:
                    fx_l = lx_c - 1.25 * cos(ang_l)
                    fy_l = ly_c - 1.25 * sin(ang_l)
                    b.cylinder((fx_l, fy_l, z + .02), .16, .04, 'ybi_bronze', n=10)
                    b.cylinder((fx_l, fy_l, z + .80), .018, 1.54, 'ybi_bronze', n=6)
                    b.cylinder((fx_l, fy_l, z + 1.58), .19, .24, 'ybi_warm_led', n=10)
        # 1c. Warm recessed ceiling downlights ringing the 2F-7F reading galleries (above headroom).
        for sy_d in (-14.2, 14.2):
            for sx_d in (-12., -6., 0., 6., 12.):
                b.cylinder((sx_d, sy_d, z_ceil), .11, .025, 'ybi_steel', n=10)
                b.cylinder((sx_d, sy_d, z_ceil - .014), .085, .012, 'ybi_warm_led', n=10)
        # 2. Tall oak-and-steel wall bookcases along north & south interior perimeter walls (y = +/-19.15).
        # Varied individual book spine widths (3-7 cm), heights (18-27 cm) & depths for natural library stacks.
        for sy_sign in (-1, 1):
            wy = sy_sign * 19.15
            for sx in (-13.5, -9.0, -4.5, 0., 4.5, 9.0, 13.5):
                b.box((sx, wy + sy_sign * .16, z + 1.18), (3.4, .08, 2.34), 'ybi_walnut')
                for s_end in (-1, 1):
                    b.box((sx + s_end * 1.66, wy, z + 1.18), (.07, .38, 2.34), 'ybi_walnut')
                for sh in range(6):
                    sz = z + .16 + sh * .38
                    b.box((sx, wy, sz), (3.32, .36, .035), 'ybi_table_oak')
                    if not b.lod and sh < 5:
                        cur_x = sx - 1.54
                        while cur_x < sx + 1.46:
                            if bk_rng.random() < .12:
                                cur_x += bk_rng.uniform(.08, .22)
                                continue
                            bw_v = bk_rng.uniform(.038, .085)
                            bh_v = bk_rng.uniform(.18, .27)
                            bd_v = bk_rng.uniform(.17, .24)
                            b.box((cur_x + bw_v * .5, wy - sy_sign * .02, sz + .02 + bh_v * .5),
                                  (bw_v - .004, bd_v, bh_v), bk_rng.choice(book_mats))
                            cur_x += bw_v
        # 3. East reading wing double-sided book stacks (clear of return stair shaft y in [-5.5, +4.0]).
        for sy in (-13.2, -9.6, 8.2, 11.8):
            ex = 16.0
            # Separate shelves on each side of the central spine. The
            # books would be occluded by a solid bookcase of the same size.
            b.box((ex, sy, z + 1.14), (4.5, .04, 2.28), 'ybi_walnut')
            for side in (-1,1):
                b.box((ex+side*2.27, sy,z+1.14), (.06,.59,2.28),'ybi_walnut')
            b.box((ex,sy,z+2.265), (4.56,.62,.035),'ybi_table_oak')
            for sh in range(5):
                sz = z + .30 + sh * .38
                b.box((ex, sy, sz), (4.50, .62, .035), 'ybi_steel')
                for side in (-1,1):
                    cur_x = ex - 2.16
                    while cur_x < ex + 2.08:
                        if bk_rng.random() < .14:
                            cur_x += bk_rng.uniform(.10, .24)
                            continue
                        limit = ex+2.20-cur_x
                        bw_v = min(limit, bk_rng.uniform(.045,.095) if not b.lod else bk_rng.uniform(.29,.78))
                        bh_v = bk_rng.uniform(.18, .26)
                        depth = bk_rng.uniform(.176,.262)
                        b.box((cur_x+bw_v*.5, sy+side*(.025+.5*depth), sz+.0175+.5*bh_v),
                              (bw_v-.004,depth,bh_v),bk_rng.choice(book_mats))
                        cur_x += bw_v


def build_activity_foyer_ext(b, w, d, h):
    """Y03 figs 014/018 Student Activity Centre lakefront foyer & gallery showcase.

    Sits strictly inside y in [-d/2 + 4.4, -d/2 + 9.2], z in [SILL, SILL + 3.85]
    (> 4.4 m behind front glazing and clear of ENTRIES / check_terrace / check_rooms):
      - Mirror-dark charcoal granite floor (#26292E)
      - Black-steel diagrid ceiling framing warm oak slats
      - Sculptural champagne-bronze switchback staircase on the east lobby wing
      - Alternating grey-granite & warm-walnut wide social sitting steps facing Bocui Lake
    """
    if b.lod >= 2:
        return
    from yibin_lake_section import SILL
    palette(b)
    y0 = -d * .5 + 4.4
    y1 = -d * .5 + 9.2
    ym = (y0 + y1) * .5
    span_x = 38.0
    ceil_z = SILL + 3.72

    # 1. Polished mirror-dark charcoal granite foyer floor.
    b.box((0., ym, SILL + .04), (span_x, y1 - y0, .08), 'ybi_charcoal_granite')

    # 2. Black-steel diagrid ceiling framing warm oak wood slats (Y03 fig 018).
    b.box((0., ym, ceil_z + .12), (span_x, y1 - y0, .10), 'ybi_diagrid_steel')
    diag_n = 16 if b.lod == 0 else 10
    for k in range(-diag_n // 2, diag_n // 2 + 1):
        cx = k * 2.35
        for sign in (-1, 1):
            p0 = (max(-span_x * .5, cx - 2.3), y0, ceil_z)
            p1 = (min(span_x * .5, cx + 2.3), y1 if sign > 0 else y0, ceil_z)
            if sign < 0:
                p0 = (max(-span_x * .5, cx - 2.3), y1, ceil_z)
            b.rod(p0, p1, .055, 'ybi_diagrid_steel', n=6)
    # Warm oak acoustic ceiling slats recessed inside the diagrid coffers.
    slats = 26 if b.lod == 0 else 14
    for k in range(slats):
        sx = -span_x * .48 + (k + .5) * (span_x * .96) / slats
        b.box((sx, ym, ceil_z + .05), (.08, y1 - y0 - .3, .06), 'ybi_baffle_wood')
        if k % 5 == 2:
            b.box((sx, ym, ceil_z - .02), (.12, y1 - y0 - 1.2, .03), 'ybi_warm_led')

    # 3. Alternating grey-granite & warm-walnut wide social sitting steps facing Bocui Lake (Y03 014).
    sx_c = -8.5
    sw = 11.5
    for step_i in range(6):
        sy = y0 + .75 + step_i * .62
        sz = SILL + .16 + step_i * .36
        mat = 'ybi_walnut' if step_i % 2 == 1 else 'ybi_marble_grey'
        b.box((sx_c, sy, sz - .16), (sw, .64, .32), mat)
        if not b.lod and step_i % 2 == 0:
            b.box((sx_c, sy - .31, sz - .04), (sw - .4, .02, .03), 'ybi_warm_led')

    # 4. Sculptural champagne-bronze switchback staircase on the east foyer bay (Y03 fig 018).
    bx = 13.5
    # Lower flight rising +X, mid-landing, upper return flight rising -X.
    for k in range(9):
        t = (k + .5) / 9
        tx = bx - 3.6 + 4.8 * t
        tz = SILL + .18 + 1.85 * t
        b.box((tx, y0 + 1.45, tz), (.56, 1.55, .10), 'ybi_table_oak')
    # Sculpted champagne-bronze solid stringer balustrade cheek walls.
    b.rod((bx - 3.8, y0 + .62, SILL + .72), (bx + 1.4, y0 + .62, SILL + 2.55), .14, 'ybi_champagne_bronze', n=6)
    b.rod((bx - 3.8, y0 + 2.26, SILL + .72), (bx + 1.4, y0 + 2.26, SILL + 2.55), .14, 'ybi_champagne_bronze', n=6)
    # Mid-landing platform & champagne-bronze parapet return.
    b.box((bx + 2.2, ym, SILL + 2.02), (1.9, 3.3, .22), 'ybi_champagne_bronze')
    b.box((bx + 3.08, ym, SILL + 2.62), (.14, 3.3, 1.05), 'ybi_champagne_bronze')
    # Upper return flight rising back toward 2F gallery.
    for k in range(9):
        t = (k + .5) / 9
        tx = bx + 1.2 - 4.8 * t
        tz = SILL + 2.15 + 1.65 * t
        b.box((tx, y1 - 1.45, tz), (.56, 1.55, .10), 'ybi_table_oak')
    b.rod((bx + 1.4, y1 - .62, SILL + 2.75), (bx - 3.8, y1 - .62, SILL + 4.35), .14, 'ybi_champagne_bronze', n=6)
    b.rod((bx + 1.4, y1 - 2.26, SILL + 2.75), (bx - 3.8, y1 - 2.26, SILL + 4.35), .14, 'ybi_champagne_bronze', n=6)


def build_academic_coffered_lobby(b, sides, kind, w, d, h, pitch, hole):
    """Warm cream-beige marble entrance lobby & backlit coffered ceiling for Pengbing A
    ('pengbo') & Zaoqing A ('tongbo') (Y23 figs 672-673).

    Occupies strictly the open central entrance passage (|x| <= gap/2, y in
    [-d/2 + ground, -hole[1]/2]) so verify_yibin_facades.check_rooms and courtyard
    elevation probes remain 100% unobstructed.
    """
    if b.lod >= 2 or not hole or kind not in ('pengbo', 'tongbo'):
        return
    palette(b)
    gap = min(hole[0] * .26, 4.1)
    ground = min(3.18, w * .162, d * .162)
    y0 = -d * .5 + ground + .15
    y1 = -hole[1] * .5 - .35
    if y1 - y0 < 3.0:
        return
    ym = (y0 + y1) * .5
    ld = y1 - y0
    lw = gap - .18
    ceil_z = pitch - .24

    # 1. Warm cream-beige polished marble floor & wall wainscot panels lining the lobby passage.
    b.box((0., ym, .05), (lw, ld, .10), 'ybi_marble')
    for sx in (-1, 1):
        wx = sx * (gap * .5 - .12)
        b.box((wx, ym, pitch * .48), (.10, ld, pitch - .24), 'ybi_marble')
        b.box((wx - sx * .055, ym, .10), (.02, ld, .18), 'ybi_bronze')

    # 2. Glowing warm backlit coffered ceiling framed by crisp black recessed light-track grid.
    b.box((0., ym, ceil_z + .05), (lw, ld, .06), 'ybi_warm_led')
    for mx in (-lw * .46, -lw * .15, lw * .15, lw * .46):
        b.box((mx, ym, ceil_z), (.06, ld, .08), 'ybi_diagrid_steel')
    n_cross = max(4, round(ld / 2.2))
    for k in range(n_cross + 1):
        cy = y0 + ld * (k / n_cross)
        b.box((0., cy, ceil_z), (lw, .06, .08), 'ybi_diagrid_steel')

    # 3. Dark-framed double glass entrance doors with long vertical brushed-steel pull bars.
    dy = y0 + .12
    dh = min(2.75, pitch - .85)
    for sx in (-1, 1):
        b.box((sx * (lw * .5 - .06), dy, dh * .5), (.10, .12, dh), 'ybi_diagrid_steel')
        b.box((sx * .52, dy, dh * .5), (.96, .035, dh - .12), 'glass_light')
        for side_y in (-.06, .06):
            b.cylinder((sx * .14, dy + side_y, 1.18), .018, 1.18, 'ybi_steel', n=8)
    b.box((0., dy, dh + .06), (lw, .14, .12), 'ybi_diagrid_steel')
    if ceil_z - dh > .25:
        th = ceil_z - dh - .12
        b.box((0., dy, dh + .12 + th * .5), (lw - .16, .03, th), 'glass_light')


# Generic teaching fit-out only. The furniture and equipment do not locate actual rooms.
def build_zhonghong_lakeside_lab(b, sides, w, d, h, floors, pitch, hole, seed):
    """Zhonghong Hall (1280204331, 'waterside') Lakeside Engineering Studio & Lab Interior.

    Populates glazed lakeside & north-courtyard studio bays with:
      - Lakeside warm timber window bar counters & ergonomic drafting stools facing Bocui Lake
      - Long CAD/engineering drafting tables with dual monitors & ergonomic stools
      - Electrical/materials lab equipment racks & pin-up architectural design boards
      - Suspended matte-black acoustic ceiling light tracks & warm LED diffusers

    Strictly preserves verify_yibin_facades.check_rooms (>3 m clear depth on sides[0] -Y)
    by placing sides[0] studio desks at out <= -3.45 m and full lab bays inside sides[2].
    """
    if b.lod >= 2 or min(w, d) < 12.:
        return
    palette(b)
    pin_mats = ('ybi_whiteboard', 'ybi_book1', 'ybi_seat_amber', 'ybi_book2')

    # 1. Glazed courtyard / rear studio wing (sides[2], out in [-4.8, -0.75]):
    # Full engineering CAD studio & electrical/materials lab visible through glazing.
    f2 = sides[2]
    bays = max(2, min(5, int((f2.length - 4.0) / 7.2)))
    for lv in range(1, floors):
        z0 = lv * pitch + .09
        ceil_z = (lv + 1) * pitch - .32
        for bi, u in enumerate(_centers(f2.length - 4.6, bays)):
            # Suspended matte-black acoustic ceiling light track & glowing warm LED bars.
            f2.box(u, -2.55, ceil_z, 5.8, .12, .06, 'ybi_diagrid_steel')
            f2.box(u, -2.55, ceil_z - .035, 5.2, .09, .025, 'ybi_warm_led')
            for tx_h in (-2.2, 2.2):
                f2.line((u + tx_h, -2.55, ceil_z + .03), (u + tx_h, -2.55, ceil_z + .24), .010, 'ybi_steel', 4)

            # Lakeside/window-facing warm honey-oak bar counter (out = -0.90 m) + ergonomic bar stools.
            f2.box(u, -.92, z0 + .96, 5.6, .52, .048, 'ybi_honey_oak')
            for ls in (-2.5, 0., 2.5):
                f2.box(u + ls, -.92, z0 + .48, .05, .44, .94, 'ybi_diagrid_steel')
            if not b.lod:
                for st_i in range(4):
                    sx_s = u - 1.95 + st_i * 1.30
                    f2.b.cylinder(f2.pt(sx_s, -1.42, z0 + .68), .19, .045, 'ybi_sofa_slate', n=12)
                    f2.b.cylinder(f2.pt(sx_s, -1.42, z0 + .34), .026, .66, 'ybi_diagrid_steel', n=6)
                    f2.b.cylinder(f2.pt(sx_s, -1.42, z0 + .015), .21, .030, 'ybi_steel', n=12)

            # Long CAD / engineering drafting table (out = -2.85 m) with dual monitors & ergonomic stools.
            f2.box(u, -2.85, z0 + .76, 4.8, 1.12, .052, 'ybi_table_oak')
            for ls in (-2.15, 0., 2.15):
                f2.box(u + ls, -2.85, z0 + .38, .06, .96, .74, 'ybi_diagrid_steel')
            # Dual-screen CAD monitor workstations along the center spine of the drafting table.
            for mw in (-1.45, 0., 1.45):
                f2.box(u + mw, -2.85, z0 + .82, .05, .08, .22, 'ybi_steel')
                for dm in (-.26, .26):
                    f2.box(u + mw + dm, -2.82, z0 + 1.02, .48, .035, .30, 'ybi_smartscreen')
                if not b.lod:
                    for side_st in (-1, 1):
                        sy_st = -2.85 + side_st * .82
                        f2.b.cylinder(f2.pt(u + mw, sy_st, z0 + .48), .21, .045, 'ybi_sofa_slate', n=12)
                        f2.b.cylinder(f2.pt(u + mw, sy_st, z0 + .26), .028, .42, 'ybi_diagrid_steel', n=6)
                        f2.b.cylinder(f2.pt(u + mw, sy_st, z0 + .065), .052, .048, 'ybi_steel', n=10)
                        for sp_i in range(5):
                            ang_sp = sp_i * (2. * pi / 5.) + .3
                            cx_sp = u + mw + .24 * cos(ang_sp)
                            cy_sp = sy_st + .24 * sin(ang_sp)
                            f2.line((u + mw, sy_st, z0 + .068), (cx_sp, cy_sp, z0 + .042), .016, 'ybi_steel', 6)
                            f2.b.cylinder(f2.pt(cx_sp, cy_sp, z0 + .020), .022, .038, 'ybi_diagrid_steel', n=6)

            # Rear wall open steel electrical/materials lab equipment rack (4 uprights + open shelves
            # showing lab instruments clearly) & pin-up architectural design board (out = -4.55 m).
            rx_r = u - 1.65
            f2.box(rx_r, -4.82, z0 + 1.08, 1.85, .04, 2.12, 'ybi_diagrid_steel')
            for dx_p in (-.88, .88):
                for dy_p in (-4.80, -4.28):
                    f2.box(rx_r + dx_p, dy_p, z0 + 1.08, .055, .055, 2.12, 'ybi_diagrid_steel')
            f2.box(rx_r, -4.54, z0 + 2.12, 1.85, .56, .04, 'ybi_diagrid_steel')
            for sh_r in range(4):
                sz_r = z0 + .35 + sh_r * .46
                f2.box(rx_r, -4.54, sz_r, 1.78, .54, .035, 'ybi_steel')
                for ins_x, ins_w, ins_h, ins_m in (
                    (-.42, .62, .28, 'ybi_lab_equip'),
                    (.36, .54, .22, 'ybi_smartscreen' if sh_r % 2 else 'ybi_lab_equip'),
                ):
                    f2.box(rx_r + ins_x, -4.52, sz_r + .02 + ins_h * .5, ins_w, .38, ins_h, ins_m)
            # Pin-up architectural design board with crisp drawing sheets on right rear wall.
            f2.box(u + 1.25, -4.65, z0 + 1.48, 2.65, .06, 1.32, 'ybi_table_oak')
            f2.box(u + 1.25, -4.61, z0 + 1.48, 2.48, .02, 1.18, 'ybi_wall_warm')
            if not b.lod:
                for pi_k in range(4):
                    px_p = u + .35 + pi_k * .60
                    f2.box(px_p, -4.59, z0 + 1.56, .48, .016, .64, pin_mats[(bi + pi_k) % 4])

    # 2. Lakeside front wing (sides[0]): place suspended ceiling light tracks & deep CAD tables
    # strictly beyond out = -3.45 m so verify_yibin_facades.check_rooms >3 m probes stay 100% clear.
    f0 = sides[0]
    bays0 = max(2, min(4, int((f0.length - 6.0) / 8.5)))
    for lv in range(1, floors):
        z0 = lv * pitch + .09
        ceil_z = (lv + 1) * pitch - .32
        for u in _centers(f0.length - 6.0, bays0):
            f0.box(u, -3.85, ceil_z, 5.2, .12, .06, 'ybi_diagrid_steel')
            f0.box(u, -3.85, ceil_z - .035, 4.6, .09, .025, 'ybi_warm_led')
            f0.box(u, -3.95, z0 + .76, 4.4, .98, .048, 'ybi_table_oak')
            for ls in (-1.9, 1.9):
                f0.box(u + ls, -3.95, z0 + .38, .06, .86, .74, 'ybi_diagrid_steel')
            for mw in (-1.15, 1.15):
                f0.box(u + mw, -3.95, z0 + 1.00, .52, .035, .32, 'ybi_smartscreen')
