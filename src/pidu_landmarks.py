"""Pidu Campus real-world architectural landmarks in local metric coordinates (+Z up, -Y front).

Photo-verified against P08–P19 (docs/pidu/research.md & references/pidu.csv):
  - gate(b, w, d, h)          中信大道主校门：深色花岗岩校名墙、常绿篱、双侧门亭和石球分道
  - library(b, w, d, h, n)    图书馆：五道白柱六开间、双窄窗石塔、10F阁楼、蓝色折坡顶、前后塔钟与单旗杆、双斜肩浅拱门廊
  - memorial(b, w, d, h, n)   陈毅纪念园：三翼青砖灰瓦川西民国合院（底层拱窗、二层白石栏红柱外廊、白山花红木桁架、巴洛克弧形山花门楼）
  - emblem(b, w)              主轴阶梯式景墙与花岗岩广场，人物位置留空
"""

from math import atan2, cos, pi, sin, tau
from random import Random

_PALETTE = {
    "pd_charcoal_granite": ("#25292d", 0.24, 0.12),
    "pd_granite": ("#3a3c40", 0.36, 0.08),
    "pd_granite_rough": ("#6b6e70", 0.82, 0.0),
    "pd_granite_beige": ("#cbc7bc", 0.64, 0.0),
    "pd_terracotta_granite": ("#b55640", 0.34, 0.04),
    "pd_porphyry": ("#7a4645", 0.72, 0.0),
    "pd_champagne_gold": ("#d6bc7e", 0.28, 0.78),
    "pd_amber_wood": ("#b87c3a", 0.44, 0.04),
    "pd_lib_topiary": ("#324938", 0.86, 0.0),
    "pd_lib_carving": ("#d8c6a4", 0.74, 0.0),
    "pd_lib_sandstone": ("#beaa8a", 0.68, 0.0),
    "pd_portico_roof": ("#697286", 0.44, 0.32),
    "pd_portico_seam": ("#434959", 0.45, 0.26),
    "pd_portico_frame": ("#312f2c", 0.32, 0.35),
    "pd_ochre_stone": ("#c8a870", 0.68, 0.0),
    "pd_stone": ("#d2cdc2", 0.62, 0.0),
    "pd_ivory": ("#ece8de", 0.58, 0.0),
    "pd_plinth": ("#8a8780", 0.74, 0.0),
    "pd_greybrick": ("#6e7175", 0.80, 0.0),
    "pd_redbrick": ("#a64638", 0.78, 0.0),
    "pd_pillar_red": ("#8b2520", 0.56, 0.06),
    "pd_mansard_blue": ("#3c6094", 0.42, 0.30),
    "pd_gate_blue": ("#455f82", 0.46, 0.26),
    "pd_roof": ("#8e8e8a", 0.82, 0.0),
    "pd_roof_tile": ("#3d4147", 0.72, 0.0),
    "pd_bronze": ("#5e442f", 0.30, 0.72),
    "pd_relief_bronze": ("#7d674d", 0.44, 0.42),
    "pd_crimson": ("#842520", 0.54, 0.06),
    "pd_flag": ("#c8231e", 0.74, 0.0),
    "pd_wood": ("#7a482b", 0.60, 0.0),
    "pd_wood_dark": ("#4a2b1c", 0.62, 0.0),
    "pd_glass": ("#3b5d6c", 0.12, 0.38),
    "pd_glass_dark": ("#213542", 0.11, 0.44),
    "pd_lib_glass": ("#345666", 0.10, 0.34),
    "pd_clear_glass": ("#6b8f9c", 0.08, 0.26),
    "pd_lib_warm": ("#9c8462", 0.78, 0.0),
    "pd_lib_deep": ("#1d2c36", 0.82, 0.0),
    "pd_lib_blind": ("#b8beb8", 0.82, 0.0),
    "pd_hedge_green": ("#3a5b2b", 0.82, 0.0),
    "pd_gate_foliage": ("#687d38", 0.84, 0.0),
    "pd_gate_tips": ("#809344", 0.84, 0.0),
}


def _palette(b):
    for name, (hexcol, rough, metal) in _PALETTE.items():
        b.define(name, hexcol, rough, metal)


def _mansard_roof(b, cx, cy, z0, w, d, h, inset=1.55, mat="pd_mansard_blue", ribs=True):
    """Neoclassical French/Collegiate Mansard sloped metal-tile roof with standing seams & cornice."""
    hw0, hd0 = w * 0.5 + 0.35, d * 0.5 + 0.35
    hw1, hd1 = max(0.6, hw0 - inset), max(0.6, hd0 - inset)
    v = [
        (cx - hw0, cy - hd0, z0), (cx + hw0, cy - hd0, z0),
        (cx + hw0, cy + hd0, z0), (cx - hw0, cy + hd0, z0),
        (cx - hw1, cy - hd1, z0 + h), (cx + hw1, cy - hd1, z0 + h),
        (cx + hw1, cy + hd1, z0 + h), (cx - hw1, cy + hd1, z0 + h),
    ]
    faces = [
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        (4, 5, 6, 7), (0, 3, 2, 1),
    ]
    b.mesh(v, faces, mat)
    # Crisp white classical lower cornice & upper ridge trim
    b.box((cx, cy, z0 - 0.14), (w + 1.05, d + 1.05, 0.32), "pd_ivory")
    b.box((cx, cy, z0 + h + 0.09), (hw1 * 2.0 + 0.24, hd1 * 2.0 + 0.24, 0.18), "pd_ivory")
    if ribs and b.lod < 2:
        # Standing-seam metal ribs along front/back and side Mansard slopes
        nx = max(4, int(round(w / 2.2)))
        for i in range(1, nx):
            t = i / nx - 0.5
            for sy in (-1, 1):
                p0 = (cx + t * hw0 * 1.92, cy + sy * (hd0 + 0.02), z0 + 0.06)
                p1 = (cx + t * hw1 * 1.92, cy + sy * (hd1 + 0.02), z0 + h - 0.04)
                b.rod(p0, p1, 0.042, mat, n=4)
        ny = max(3, int(round(d / 2.4)))
        for j in range(1, ny):
            t = j / ny - 0.5
            for sx in (-1, 1):
                p0 = (cx + sx * (hw0 + 0.02), cy + t * hd0 * 1.92, z0 + 0.06)
                p1 = (cx + sx * (hw1 + 0.02), cy + t * hd1 * 1.92, z0 + h - 0.04)
                b.rod(p0, p1, 0.042, mat, n=4)


def _pitched_roof(b, cx, cy, z0, length, width, ridge_h, rot=0.0, mat="pd_roof_tile", overhang=0.85, rafters=False):
    """Traditional Sichuan pitched dark-grey small-tile roof oriented along local X (rotated by rot)."""
    c, s = cos(rot), sin(rot)

    def pt(u, v, z):
        return (cx + u * c - v * s, cy + u * s + v * c, z)

    hl, hw = length * 0.5 + overhang, width * 0.5 + overhang * 1.15
    v = [
        pt(-hl, -hw, z0), pt(hl, -hw, z0),
        pt(hl, hw, z0), pt(-hl, hw, z0),
        pt(-hl * 0.96, 0.0, z0 + ridge_h), pt(hl * 0.96, 0.0, z0 + ridge_h),
    ]
    faces = [
        (0, 1, 5, 4), (2, 3, 4, 5),
        (3, 0, 4), (1, 2, 5),
        (0, 3, 2, 1),
    ]
    b.mesh(v, faces, mat)
    b.box((cx, cy, z0 + ridge_h + 0.14), (length + overhang * 1.75, 0.30, 0.28), "pd_stone", rot=rot)
    if b.lod < 2:
        for sgn in (-1, 1):
            fx, fy, fz = pt(sgn * (hl * 0.94), 0.0, z0 + ridge_h + 0.42)
            b.box((fx, fy, fz), (0.34, 0.28, 0.56), "pd_stone", rot=rot)
        if rafters:
            n_raf = max(6, int(length / 1.35))
            for i in range(n_raf + 1):
                u = (i / n_raf - 0.5) * (length + overhang * 1.4)
                for sv in (-1, 1):
                    rx, ry, rz = pt(u, sv * (width * 0.5 + overhang * 0.52), z0 - 0.06)
                    b.box((rx, ry, rz), (0.10, overhang * 0.95, 0.11), "pd_wood_dark", rot=rot)


def _waving_roof_flag(b, fx, fy, z_top, fw, fh, mat="pd_flag"):
    """Waving 3D red flag mounted cleanly on the single Library roof ridge flagpole."""
    nx = 10 if b.lod < 2 else 5
    ny = 5 if b.lod < 2 else 3
    thick = 0.014
    front_v, back_v = [], []
    for j in range(ny + 1):
        vf = j / ny
        for i in range(nx + 1):
            uf = i / nx
            amp = (uf ** 1.25) * 0.22
            wave = amp * sin(uf * 5.2 - vf * 1.1 + 1.4) + amp * 0.32 * sin(uf * 10.2 + vf * 2.2)
            drape = -0.15 * (uf ** 1.5) * (0.45 + 0.55 * vf)
            px = fx + 0.06 + uf * fw
            py = fy + wave
            pz = z_top - vf * fh + drape
            front_v.append((px, py - thick * 0.5, pz))
            back_v.append((px, py + thick * 0.5, pz))
    stride = nx + 1
    off = len(front_v)
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * stride + i
            faces.append((a, a + 1, a + stride + 1, a + stride))
            faces.append((off + a, off + a + stride, off + a + stride + 1, off + a + 1))
    b.mesh(front_v + back_v, faces, mat)


def _clock_ring(b, cx, cy, cz, r_in, r_out, depth, mat, n=28):
    """Hollow circular ring mesh facing -Y so outer bezels never occlude recessed clock dial/hands."""
    y0, y1 = cy - depth * 0.5, cy + depth * 0.5
    v = []
    for k in range(n):
        a = tau * k / n
        ca, sa = cos(a), sin(a)
        v.append((cx + r_in * ca, y0, cz + r_in * sa))
        v.append((cx + r_out * ca, y0, cz + r_out * sa))
        v.append((cx + r_out * ca, y1, cz + r_out * sa))
        v.append((cx + r_in * ca, y1, cz + r_in * sa))
    faces = []
    for k in range(n):
        i0 = k * 4
        j0 = ((k + 1) % n) * 4
        faces.append((i0, i0 + 1, j0 + 1, j0))          # front -Y face
        faces.append((i0 + 3, j0 + 3, j0 + 2, i0 + 2))  # rear +Y face
        faces.append((i0 + 1, i0 + 2, j0 + 2, j0 + 1))  # outer rim
        faces.append((i0 + 3, i0, j0, j0 + 3))          # inner rim
    b.mesh(v, faces, mat)


def _tower_clock(b, cx, cy, cz, r):
    """Classic champagne-gold circular tower clock w/ dark-iron radial spoke-ring numerals & black hands (P02-19!)."""
    # White arched classical pediment surround framing the tower clock on the royal-blue Mansard roof
    b.box((cx, cy + 0.35, cz - r * 0.20), (r * 2.75, 0.90, r * 2.35), "pd_ivory")
    segs = 32 if b.lod < 2 else 16
    arch_r = r * 1.38
    verts_f, verts_b = [(cx, cy - 0.14, cz + r * 0.22)], [(cx, cy + 0.80, cz + r * 0.22)]
    for k in range(segs + 1):
        a = pi * k / segs
        ax = cx + arch_r * cos(a)
        az = cz + r * 0.22 + arch_r * 0.92 * sin(a)
        verts_f.append((ax, cy - 0.14, az))
        verts_b.append((ax, cy + 0.80, az))
    off = len(verts_f)
    faces = []
    for k in range(1, segs + 1):
        faces.append((0, k, k + 1))
        faces.append((off, off + k + 1, off + k))
        faces.append((k, off + k, off + k + 1, k + 1))
        if b.lod < 2:
            b.rod(verts_f[k], verts_f[k+1], .065, "pd_lib_flashing", n=5)
    b.mesh(verts_f + verts_b, faces, "pd_ivory")

    # A pale satin dial within a separate polished bezel.
    b.rod((cx, cy - .02, cz), (cx, cy - .18, cz), r*.96, "pd_lib_dial", n=2*segs)
    _clock_ring(b, cx, cy-.24, cz, r*.92, r*1.07, .20, "pd_champagne_gold", n=2*segs)
    # Dark-iron outer chapter ring + inner hub ring + 12 radial spoke-ring numeral ticks (P02-19!)
    _clock_ring(b, cx, cy - 0.22, cz, r * 0.80, r * 0.87, 0.08, "pd_charcoal_granite", n=28)
    _clock_ring(b, cx, cy - 0.22, cz, r * 0.56, r * 0.61, 0.08, "pd_charcoal_granite", n=24)
    # Keep hands and the twelve hour marks visible in the web export.
    for k in range(12):
        ang = tau * k / 12.0
        rad_w = 0.085 if k % 3 == 0 else 0.055
        p0 = (cx + r * 0.58 * cos(ang), cy - 0.24, cz + r * 0.58 * sin(ang))
        p1 = (cx + r * 0.84 * cos(ang), cy - 0.24, cz + r * 0.84 * sin(ang))
        b.rod(p0, p1, rad_w, "pd_charcoal_granite", n=6)
    # Bold dark-iron hour hand (~10:00) & minute hand (~10 min) + central champagne-gold boss
    b.rod((cx, cy - 0.28, cz), (cx - r * 0.44, cy - 0.28, cz + r * 0.28), 0.11, "pd_charcoal_granite", n=6)
    b.rod((cx, cy - 0.31, cz), (cx + r * 0.62, cy - 0.31, cz + r * 0.36), 0.08, "pd_charcoal_granite", n=6)
    b.rod((cx, cy - 0.24, cz), (cx, cy - 0.38, cz), r * 0.12, "pd_champagne_gold", n=14)


def _magnolia_lamp(b, cx, cy, z0=0.0):
    """Golden 5-head magnolia streetlamp (玉兰灯, P02-10/15) flanking Zhongxin Ave outside Main Gate."""
    h = 7.4
    b.cylinder((cx, cy, z0 + 0.42), 0.24, 0.84, "pd_charcoal_granite", n=8, r2=0.18)
    b.cylinder((cx, cy, z0 + h * 0.5), 0.11, h, "pd_champagne_gold", n=8, r2=0.07)
    b.cylinder((cx, cy, z0 + h - 0.55), 0.18, 0.16, "gold", n=10)
    # Central top magnolia lotus globe + 4 radial scrolled arms with glowing warm globes
    b.sphere((cx, cy, z0 + h + 0.30), (0.24, 0.24, 0.30), "light", n=10, rings=5)
    for k in range(4):
        ang = tau * k / 4.0 + pi * 0.25
        ca, sa = cos(ang), sin(ang)
        ax, ay = cx + 0.72 * ca, cy + 0.72 * sa
        b.rod((cx, cy, z0 + h - 0.55), (ax, ay, z0 + h - 0.10), 0.035, "gold", n=5)
        b.sphere((ax, ay, z0 + h + 0.08), (0.20, 0.20, 0.24), "light", n=8, rings=4)


def _gate_pavilion(b, cx, cy, w, d, wall_h, roof_h, tall=True):
    """Inner two-storey guardhouse or the smaller facing outer pavilion."""
    if tall:
        from pidu_gate import pavilion
        pavilion(b, 1 if cx > 0 else -1, _mansard_roof)
        return
    # Granite base plinth
    b.box((cx, cy, 0.32), (w + 0.55, d + 0.55, 0.64), "pd_plinth")
    # Main classical light grey-white stone body
    b.box((cx, cy, 0.64 + (wall_h - 0.64) * 0.5), (w, d, wall_h - 0.64), "pd_stone")
    # Classical rusticated corner pilasters & horizontal belt molding
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((cx + sx * (w * 0.5 - 0.26), cy + sy * (d * 0.5 - 0.26), wall_h * 0.5), (0.68, 0.68, wall_h + 0.08), "pd_ivory")
    # Classical recessed dark-glass guard windows with white mullions on front (-Y) and inner/side faces
    win_h = min(2.45, (wall_h - 1.4) * 0.58)
    win_z = 0.95 + win_h * 0.5
    b.box((cx, cy - d * 0.5 - 0.02, win_z), (w * 0.58, 0.14, win_h), "pd_glass_dark")
    b.box((cx, cy - d * 0.5 - 0.06, win_z + win_h * 0.5 + 0.10), (w * 0.66, 0.22, 0.20), "pd_ivory")
    b.box((cx, cy - d * 0.5 - 0.06, win_z - win_h * 0.5 - 0.08), (w * 0.66, 0.24, 0.14), "pd_ivory")
    for sx in (-1, 1):
        b.box((cx + sx * (w * 0.5 + 0.02), cy, win_z), (0.14, d * 0.54, win_h), "pd_glass_dark")
    if b.lod < 2:
        for mu in (-w * 0.16, 0.0, w * 0.16):
            b.box((cx + mu, cy - d * 0.5 - 0.05, win_z), (0.06, 0.08, win_h), "pd_ivory")
    # Blue-grey Mansard sloped roof (#455F82) with classical white cornice
    _mansard_roof(b, cx, cy, wall_h + 0.16, w + 0.35, d + 0.35, roof_h, inset=min(1.4, w * 0.20), mat="pd_gate_blue", ribs=True)


def _gate_hedge(b):
    """P17 and the 2024 drive-in view show one low continuous green island."""
    from campuskit import Kit
    import pidu_gate

    court = Kit("车行道路 · 校门分道", b.collection, b.lod, b.parent, uv=b.uv)
    pidu_gate.forecourt(court)
    court.flush()
    pidu_gate.island(b)
    pidu_gate.furniture(b)


def gate(b, w=62.0, d=11.0, h=6.4):
    """Zhongxin Avenue gate, flanking guardhouses and the low planted island."""
    _palette(b)
    # 1. Central Battered Charcoal-Black Polished Granite Name Wall (#25292D, wider at bottom, tapers up!)
    # Low stone planter bed & clipped green hedge directly in front of the wall
    b.box((0.0, -1.70, .106), (11.98, 1.60, .112), "pd_charcoal_granite")
    _gate_hedge(b)
    # Sculpted trapezoidal battered charcoal granite monolith (base depth 1.55 m -> top depth 0.88 m)
    bw, tw = 5.95, 5.75
    bd, td = 0.78, 0.44
    # In P03 photo 2 the granite visible above the hedge is roughly 9:1.
    z0, z1 = .16, 2.30
    yc = -1.70
    v_wall = [
        (-bw, yc - bd, z0), (bw, yc - bd, z0), (bw, yc + bd, z0), (-bw, yc + bd, z0),
        (-tw, yc - td, z1), (tw, yc - td, z1), (tw, yc + td, z1), (-tw, yc + td, z1),
    ]
    b.mesh(
        v_wall,
        [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (0, 3, 2, 1)],
        "pd_charcoal_granite",
    )
    from pidu_gate_name import install as fit_letters
    fit_letters(b, yc, (bw, tw), (bd, td), (z0, z1))
    # One small round uplight below each character, behind the hedge (P17).
    b.box((0, -2.51, .263), (11.85, .36, .28), "pd_charcoal_granite")
    for i in range(6):
        x = (i - 2.5) * 1.45
        b.rod((x, -2.58, .395), (x, -2.52, .651), .082, "frame", n=10, r2=.106)
        b.rod((x, -2.52, .651), (x, -2.514, .667), .078, "light", n=10)

    # 2. Four Symmetrical Neoclassical Stone Gate Pavilions (2 taller inner + 2 lower outer, P08/P17)
    inner_x = 15.2
    outer_x = 26.0
    for s in (-1, 1):
        # Two-storey guardhouse with a lower porch facing the traffic lane.
        _gate_pavilion(b, s * inner_x, 0.9, 6.8, 5.4, 5.8, 2.35, tall=True)
        # Lower outer companion Neoclassical gate pavilion
        _gate_pavilion(b, s * outer_x, 1.3, 6.2, 4.8, 4.3, 1.85, tall=False)
        # Connecting classical stone gate pier & wrought-metal portal between inner & outer pavilions
        mid_x = s * ((inner_x + outer_x) * 0.5)
        b.box((mid_x, 1.3, 1.55), (4.4, 0.42, 3.10), "pd_stone")
        b.box((mid_x, 1.3, 3.18), (4.6, 0.56, 0.18), "pd_ivory")
        # Low Neoclassical boundary fence wall extending beyond outer pavilions to +/- w/2
        wall_end = s * (w * 0.5)
        wall_start = s * (outer_x + 3.2)
        if abs(wall_end - wall_start) > 1.2:
            wm = (wall_start + wall_end) * 0.5
            wl = abs(wall_end - wall_start)
            b.box((wm, 1.8, 1.25), (wl, 0.42, 2.50), "pd_stone")
            b.box((wm, 1.8, 2.58), (wl + 0.1, 0.52, 0.16), "pd_ivory")
            b.box((wall_end, 1.8, 1.65), (0.76, 0.76, 3.30), "pd_ivory")
    # 3. Golden 5-head magnolia streetlamps (玉兰灯, P02-10/15) along Zhongxin Ave curb outside Main Gate
    if b.lod < 2:
        for mx in (-32.0, -19.5, 19.5, 32.0):
            _magnolia_lamp(b, mx, -6.2, z0=.08 if abs(mx) < 31 else .06)


def _library_topiary(b, x, y, side, outer):
    """One of four dark planters. The inner pair has narrower, taller crowns."""
    near = b.lod < 2
    n = 10 if near else 6
    b.cylinder((x, y, 1.44), 0.34, 0.68, "pd_charcoal_granite", n=n, r2=0.46)
    if near:
        b.cylinder((x, y, 1.78), 0.49, 0.075, "pd_granite", n=n)
        b.cylinder((x, y, 1.14), 0.38, 0.08, "pd_bronze", n=n)
    start = (x, y, 1.78)
    for level, offset in enumerate((0.16, -0.15, 0.06)):
        z = 2.41 + level * (0.61 if outer else 0.74)
        tip = (x + side * offset, y, z)
        b.rod(start, tip, 0.072 - 0.016 * level, "pd_wood_dark", n=5, r2=0.058 - 0.016 * level)
        span = (1.14 if outer else 0.81) - level * 0.22
        if near:
            for k in (-1, 0, 1):
                pt = (tip[0] + k * span * 0.56, y - 0.14 * cos(level + k), z + 0.12 * k * side)
                b.rod(start, pt, 0.03, "pd_wood_dark", n=4)
                b.sphere(pt, (span * 0.56, 0.44, 0.23), "pd_lib_topiary", n=8, rings=4)
        else:
            b.sphere(tip, (span, 0.54, 0.28), "pd_lib_topiary", n=6, rings=3)
        start = tip


def _library_portico(b, width, half, wall_y):
    """P03, photo 23. Keep the hall floor at 1.12 m and the centre route open."""
    stone, trim = "pd_lib_sandstone", "pd_lib_carving"
    front, glass = wall_y - 4.6, wall_y - 3.86
    floor = 1.10
    outer = width * 0.5
    near = b.lod < 2

    def solid(profile, y, depth, mat):
        # Counterclockwise XZ profile seen from the plaza.
        n = len(profile)
        verts = [(x, yy, z) for yy in (y, y + depth) for x, z in profile]
        faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, i + n, j + n, j))
        b.mesh(verts, faces, mat)

    # Six low risers lead up to the broad seventh landing.
    b.box((0, wall_y - 3.3, floor / 2), (width + 0.5, 4.6, floor), "pd_granite")
    for step in range(6):
        rise = floor * (6 - step) / 7
        y = wall_y - 5.6 - (step + 0.5) * 0.34
        sw = width + .7 + step * .10
        b.box((0, y, rise / 2), (sw, .34, rise), "pd_granite")
        if near:
            b.box((0, y - .17, rise - .018), (sw, .028, .036), "pd_greybrick")

    # P03: vertical jambs, with a bevel only above the two tall framed panels.
    # Leave both panels plain. The photograph cannot resolve their subject matter.
    bevel, crest, inset = 10.55, 14.14, 1.60
    for side in (-1, 1):
        profile = [(half, floor), (outer, floor), (outer, bevel),
                   (outer - inset, crest), (half, crest)]
        solid([(side * x, z) for x, z in profile[::side]], front, wall_y - front, stone)
        cx = side * (outer + half) / 2
        panel = (outer - half) * 0.63
        b.box((cx, front - 0.045, 6.16), (panel, 0.10, 8.25), trim)
        for k in (-1, 1):
            b.box((cx + k * panel / 2, front - 0.10, 6.16), (0.12, 0.15, 8.48), trim)
            b.box((cx, front - 0.10, 6.16 + k * 4.18), (panel, 0.15, 0.12), trim)
        _library_topiary(b, cx, front - 0.59, side, True)
        _library_topiary(b, side * half * 0.57, front - 0.45, side, False)
        # Run the stone joints up to the sloped edges and around the returns.
        courses = 23
        for k in range(1, courses):
            z = floor + k * (crest - floor) / courses
            edge = outer - max(0, z - bevel) * inset / (crest - bevel)
            b.box((side * (edge + half) / 2, front - 0.005, z),
                  (edge - half, .02, .022), "pd_lib_warm")
            if near and z < bevel:
                b.box((side * outer, (front + wall_y) / 2, z),
                      (.025, wall_y - front, .022), "pd_lib_warm")
        for k in (1, 2, 3):
            x = half + k * (outer - half) / 4
            top = min(crest, bevel + (outer - x) * (crest - bevel) / inset)
            b.box((side * x, front, (floor + top) / 2), (.018, .022, top - floor), "pd_lib_warm")

    # One low arch spans both side lights. Its projecting rim follows the same curve.
    apex, rise = 7.76, 1.30

    def spring(x):
        return apex - rise * (x / half) ** 2

    segs = (28, 18, 10)[min(2, b.lod)]
    for i in range(segs):
        x0, x1 = (half * (2 * k / segs - 1) for k in (i, i + 1))
        z0, z1 = spring(x0), spring(x1)
        solid([(x0, z0), (x1, z1), (x1, 10.1), (x0, 10.1)], front + 0.14, 4.46, stone)
        solid([(x0, z0), (x1, z1), (x1, z1 + 0.44), (x0, z0 + 0.44)], front - 0.04, 0.20, trim)

    # Three horizontally tooled panels and individually spaced raised gold letters.
    for side in (-1, 0, 1):
        x = half * 0.72 * side
        span = half * (0.42 if side else 0.76)
        left, right = x - span / 2, x + span / 2
        # The side panels end at the top of the arch, lower at the outer ends.
        solid([(left, spring(left) + .40), (right, spring(right) + .40),
               (right, 9.76), (left, 9.76)], front + .055, .10, trim)
        if near:
            for i in range(27):
                z = 9.69 - i * .09
                if not side and z < apex + .44:
                    break
                limit = half * (max(0, apex + .44 - z) / rise) ** .5
                run = min(span, abs(x) + span / 2 - limit) if side else span
                if run > .03:
                    b.box((x + side * (span - run) / 2, front + .047, z),
                          (run, .021, .022), stone)
    for i, glyph in enumerate("圖書館"):
        b.text(glyph, ((i - 1) * 1.98, front + .022, 8.98), 1.30, "gold", depth=.11)

    # A single standing-seam blue slope between the stone shoulders and a round seal.
    b.box((0, front + 2.18, 10.38), (half * 2, 4.84, 0.56), stone)
    b.box((0, front + 0.02, 10.34), (half * 2, 0.59, 0.095), "pd_lib_warm")
    y0, y1 = front - 0.18, front + 0.66
    b.mesh([(x, y, z) for y, z in ((y0, 10.66), (y1, 12.65), (wall_y, 12.65), (wall_y, 10.66))
            for x in (-half, half)],
           [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0),
            (0, 2, 4, 6), (1, 7, 5, 3)], "pd_portico_roof")
    ribs = 80 if near else 32
    for i in range(1, ribs):
        x = half * (2 * i / ribs - 1)
        radius = .043 if i % (ribs // 8) == 0 else .018
        b.rod((x, y0, 10.66), (x, y1, 12.65), radius, "pd_portico_seam", n=4)
    b.rod((0, y0 + 0.35, 11.01), (0, y0 - 0.16, 11.01), 0.56, "pd_champagne_gold", n=20)
    _clock_ring(b, 0, y0 - 0.17, 11.01, 0.43, 0.48, 0.045, "pd_bronze", n=20)

    _clock_ring(b, 0, y0 - 0.17, 11.01, 0.32, 0.34, 0.042, "pd_bronze", n=20)
    b.box((0, y0 - 0.18, 10.94), (0.035, 0.05, 0.35), "pd_bronze")
    for z in (10.88, 10.96, 11.04):
        b.box((0, y0 - 0.19, z), (0.19, 0.05, 0.025), "pd_bronze")
    for side in (-1, 1):
        solid([(0, 11.03), (0.30 * side, 11.15), (0, 11.13)][::side],
              y0 - 0.21, 0.056, "pd_relief_bronze")

    # The two side wings each have four glazed lights and a dark kick plate.
    # Recess them from the bronze door surround. No glass crosses the clear route.
    door, jamb, post = 1.12, 2.32, half * .42
    frame = "pd_portico_frame"
    for side in (-1, 1):
        center = side * (half + jamb) / 2
        b.box((center, glass, 4.49), (half - jamb, .055, 6.78), "pd_lib_glass")
        b.box((center, glass - .06, 1.30), (half - jamb, .18, .40), frame)
        for i in range(5):
            x = side * (post + .39 + (half - post - .39) * i / 4)
            top = spring(x)
            b.box((x, glass - .05, (top + floor) / 2), (.055, .11, top - floor), frame)
        for z in (1.50, 3.65, 5.36):
            b.box((center, glass - .046, z), (half - jamb, .10, .055), frame)
        x = side * post
        top = spring(x)
        b.box((x, glass - 0.18, (top + floor) / 2), (0.78, 0.46, top - floor), trim)
        b.box((x, glass - .42, (top + floor) / 2), (.095, .036, top - floor), "pd_bronze")
        b.box((side * 2.50, front + .25, 2.75), (.36, 1.12, 3.30), trim)
        # The narrow glazed leaves sit beside the opening in their own frame.
        b.box((side * 1.72, front, 2.75), (.86, .055, 2.72), "pd_lib_glass")
        for x in (door + 0.09, 2.23):
            b.box((side * x, front, 2.75), (0.18, 0.22, 3.30), "pd_bronze")
        for z in (1.275, 4.225):
            b.box((side * 1.72, front - .01, z), (jamb - door, .24, .35), "pd_bronze")
        if near:
            for k in (-1, 1):
                b.box((side * 1.72 + k * .41, front - .06, 2.75), (.05, .08, 2.66), frame)
                b.box((side * 1.72, front - .06, 2.75 + k * 1.28), (.83, .08, .05), frame)
    b.box((0, glass, 6.14), (2 * jamb, .055, 3.48), "pd_lib_glass")
    for i in range(-2, 3):
        x = i * post / 3
        top = spring(x)
        b.box((x, glass - .05, (top + 6.04) / 2), (.055, .11, top - 6.04), frame)
    b.box((0, front + 0.25, 5.22), (5.36, 1.12, 1.64), trim)
    # Mirrored scrolls in the stone transom, simplified to narrow metal ribbons.
    steps = 20 if near else 10
    for side in (-1, 1):
        b.box((0, front - 0.325, 5.22 + side * 0.57), (4.8, 0.05, 0.035), "pd_bronze")
        b.box((side * 2.4, front - 0.325, 5.22), (0.035, 0.05, 1.16), "pd_bronze")
        for i in range(8):
            verts = []
            for j in range(steps + 1):
                angle = j * tau * 1.45 / steps
                radius = 0.52 - j * 0.46 / steps
                for r in (radius, radius - 0.039):
                    verts.append(((i - 3.5) * 0.58 + r * sin(angle) * 0.74,
                                  front - 0.335, 5.22 + side * (0.26 - r * cos(angle) * 0.62)))
            b.mesh(verts, [(k, k + 2, k + 3, k + 1)[::side] for k in range(0, 2 * steps, 2)], "pd_bronze")


def _half_drum(b, cy, z, radius, height, material, segments, top=None):
    """Closed +Y half-disk extrusion. The flat chord stays outside the stair hall."""
    n = segments + 1
    arc = [(cos(pi*k/segments), sin(pi*k/segments)) for k in range(n)]
    verts = [(r*x, cy + r*y, z0) for r, z0 in
             ((radius, z - height / 2), (radius if top is None else top, z + height / 2))
             for x, y in arc]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces.extend((i, (i+1) % n, n + (i+1) % n, n+i) for i in range(n))
    b.mesh(verts, faces, material)


def _library_elevation(f, span, inner, z, attic_h, rng, portico_half=0.):
    """Six central bays, twin slotted shafts, then three windows and a corner light.

    The five white mullions finish partway into the top row. See the head-on
    approach in BV1WQ4y1a745 (34–36 s) and BV1ZD4y1i71g (100 s).
    """
    from pidu_library import row, wall, strip

    outside = f.length / 2
    stair = min(5.5, (outside-span) * .40)
    shoulder = outside - span - stair
    pier = "pd_lib_pier"
    white = "pd_lib_arris"
    pitch = 2*inner / 6
    for i, (base, top) in enumerate(zip(z, z[1:])):
        # The portico supplies all wall and glazing below the centre roof.
        if portico_half and i < 2:
            for sign in (-1, 1):
                wall(f, sign*(inner+portico_half)/2, inner-portico_half, base, top, .04, pier)
        else:
            kind = "lobby" if i < 3 else ("reading" if portico_half else "gallery")
            row(f, 0, 2*inner, 6, pitch-.66, base, top, .04, rng, kind)
        for sign in (-1, 1):
            mid = sign*(inner+span)/2
            row(f, mid, 2.92, 2, .71, base, top, .94, rng, "slot", pier)
            x = sign*(span + shoulder/2)
            row(f, x, shoulder, 3, shoulder/3-.56, base, top, -.035,
                rng, "lobby" if i < 3 else "reading")
            row(f, sign*(outside-stair/2), stair, 1, 2.08, base, top, .34,
                rng, "stair", pier)

    # The two broad shafts are solid stone either side of each narrow pair.
    # Their raised end panels mask the lower corners of the blue crown.
    eave = z[-1]+attic_h
    row(f, 0, 2*inner, 6, pitch-.68, z[-1], eave, .04, rng, "attic")
    for sign in (-1, 1):
        mid = sign*(inner+span)/2
        row(f, mid, 2.92, 2, .71, z[-1], eave, .94, rng, "attic", pier)
        cheek = (span-inner-2.92)/2
        for j in (-1, 1):
            x = mid+j*(1.46+cheek/2)
            wall(f, x, cheek, z[0], eave, .94, pier)
            strip(f, mid+j*1.24, .958, (eave+z[0])/2, .031, eave-z[0], "pd_lib_riser")
            if f.lod < 2:
                for zz in z[1:]:
                    strip(f, x, .954, zz, cheek, .024, "pd_lib_riser")
        wall(f, mid, span-inner, eave, eave+2.16, 1., white, -3.25)
        f.box(mid, -.995, eave+2.18, span-inner+.25, 4.58, .14, "pd_lib_flashing")
        f.box(mid, .98, eave, span-inner+.21, .43, .19, white)
        for zz in (z[3], z[-1]):
            f.box(mid, .98, zz, span-inner+.18, .49, .29, white)
            f.box(mid, .95, zz+.23, span-inner+.11, .35, .092, "pd_lib_riser")
        for j in (1, 2):
            x = sign*(span + j*shoulder/3)
            f.box(x, .045, (z[0]+z[-1])/2, .48, .33, z[-1]-z[0], pier)
        f.box(sign*(outside+span)/2, .04, z[-2], outside-span+.29, .97, .33, white)
        f.box(sign*(outside-stair/2), .10, z[-1]-.08, stair+.10, .94, .79, white)
    f.box(0, .095, z[-1], inner*2, .71, .34, white)
    f.box(0, .075, eave-.12, inner*2, .82, .59, white)
    foot, head = (12.59, z[-1]-1.64) if portico_half else (5.95, z[-1]-.36)
    for i in range(-2, 3):
        f.box(i*pitch, .255, (foot+head)/2, .73, .58, head-foot, white)
        f.box(i*pitch, .265, head, .85, .63, .16, white)


def _library_side(f, z, rng):
    """Central side glazing and the arched header visible from the stadium."""
    from pidu_library import row

    half, centre, edge = f.length/2, 6.6, 5.25
    other = half - centre - edge
    for i, (base, top) in enumerate(zip(z, z[1:])):
        row(f, 0, centre*2, 4, centre/2-.18, base, top, -.09, rng,
            "gallery" if i < 8 else "attic")
        for sign in (-1, 1):
            row(f, sign*(centre+other/2), other, 3, other/3-.86,
                base, top, -.015, rng, "lobby" if i < 3 else "reading")
            row(f, sign*(half-edge/2), edge, 1, 2.08, base, top, .34,
                rng, "stair", "pd_lib_pier")
    for sign in (-1, 1):
        f.box(sign*centre, .115, (z[0]+z[-2])/2, .43, .52, z[-2]-z[0], "pd_lib_arris")
        f.box(sign*(half-edge/2), .1, z[-1]-.08, edge+.1, .94, .79, "pd_lib_arris")
    f.box(0, .1, z[-2], f.length+.32, .88, .32, "pd_lib_arris")
    n = 14 if f.lod == 2 else 24
    prev = None
    for k in range(n+1):
        t = 2*k/n-1
        pt = (centre*t, .29, z[-2]-1.11+.57*(1-t*t))
        if prev:
            f.line(prev, pt, .115, "pd_lib_arris")
        prev = pt


def _library_apse(b, wall_y, radius):
    """One low semicircular hall on the lake side, BV1ZD4y1i71g at 22 s."""
    n = (32, 24, 16)[b.lod]
    for z, r, h, m in ((.58, radius+.23, 1.16, "pd_plinth"),
                        (5.56, radius+.27, .83, "pd_lib_arris"),
                        (6., radius+.34, .09, "pd_lib_flashing"),
                        (6.07, radius-.14, .12, "pd_lib_drain")):
        _half_drum(b, wall_y, z, r, h, m, n)
    for i in range(n+1):
        a = pi*i/n
        ca, sa = cos(a), sin(a)
        b.box(((radius-.89)*ca, wall_y+(radius-.89)*sa, 3.15), (.12, .11, 4.12), "pd_lib_rail", a)
        if i % 2 == 0:
            b.box(((radius-.16)*ca, wall_y+(radius-.16)*sa, 3.15), (.38, .41, 4.2), "pd_lib_pier", a)
        if i == 0:
            continue
        for z, h, r, material in (
                (3.15, 4.14, radius-.89, "pd_lib_glass_cool"),
                (4.22, .085, radius-.84, "pd_lib_rail"),
                (6.27, .46, radius-.11, "pd_lib_pier")):
            b.face([(r*cos(t), wall_y+r*sin(t), z+dz)
                    for t,dz in ((a-pi/n,-h/2), (a,-h/2), (a,h/2), (a-pi/n,h/2))], material)
        b.rod(((radius-.11)*cos(a-pi/n), wall_y+(radius-.11)*sin(a-pi/n), 6.50),
              ((radius-.11)*ca, wall_y+(radius-.11)*sa, 6.50), .094, "pd_lib_flashing", n=6)


def library(b, w=62.0, d=44.0, h=46.0, floors=11):
    """Pidu library. The public floors use the same datum as interior_links."""
    from pidu_facades import _sides, _ring
    from pidu_library import palette, roof, tower_widths
    from pidu_sports import _Frame

    _palette(b)
    palette(b)
    rng = Random(515578724)
    high, attic = 34.2, 4.65
    levels = [1.10 + (high-1.10)*i/9 for i in range(10)]
    span, inner = tower_widths(w)
    port_w = min(2*span*.84, 26.5)
    b.box((0, 0, .55), (w+2.4, d+2., 1.10), "pd_plinth")
    front, right, back, left = _sides(b, w, d)
    _library_elevation(front, span, inner, levels, attic, rng, port_w*.33)
    _library_elevation(back, span, inner, levels, attic, rng)
    for f in (left, right):
        _library_side(f, levels, rng)
    _library_portico(b, port_w, port_w*.33, -d/2)
    _library_apse(b, d/2, min(w*.21, 12.))

    # Cornice and attic floor are rings so the high reading shaft receives
    # daylight. Front and rear stair housings project above the shoulder eaves.
    eave = high+attic
    shaft = (9., 10.)
    _ring(b, w+.94, d+.94, shaft, high-.19, high+.22, "pd_lib_arris")
    _ring(b, 2*span, d+.16, shaft, eave-.14, eave+.12, "pd_lib_deck")
    for sign in (-1, 1):
        half_width = w/2-span
        roof(b, sign*(span+half_width/2), 0., high+.24,
             half_width+.18, d+.23, 2.77, 1.67)
        b.box((sign*(span-.24), 0, high+attic/2), (.48, d, attic), "pd_lib_pier")
        for y in (-d/2+3.75, d/2-3.75):
            b.box((sign*(span+inner)/2, y, eave+.37),
                  (span-inner+.08, .28, .56), "pd_lib_arris")
    roof(b, 0, 0, eave+.13, inner*2+.44, d+.28, 5.46, 2.35, crown=True)
    # In the north-facing drone pass the lake side has a second clock over
    # the low apse. Rotate the same hands and numerals together as a unit.
    for a in (0., pi):
        clock = _Frame(b, angle=a)
        clock.box((0, -d*.5+.66, 40.92), (5.51, 2.20, 4.02), "pd_lib_arris")
        _tower_clock(clock, 0, -d*.5-.53, 41.38, 2.08)
    ridge = eave+.13+5.46
    pole_y = -6.28
    b.box((0, pole_y, ridge+.27), (.72, .72, .54), "pd_lib_pier")
    b.cylinder((0, pole_y, ridge+4.7), .095, 9.4, "silver", n=10, r2=.045)
    b.sphere((0, pole_y, ridge+9.45), (.13, .13, .13), "gold", n=8, rings=4)
    _waving_roof_flag(b, 0, pole_y, ridge+9.26, 3.2, 2.1, "pd_flag")

    import pidu_interiors
    pidu_interiors.build_library_interior(b, w=w, d=d, h=h, floors=floors)


def _arched_brick_window(b, cx, cy, cz, bw, bh, axis="+Y", clear_glass=False):
    """Sichuan-Western true upper-half semicircular arched brick window with warm-brown wooden lattice (P09)."""
    gmat = "pd_clear_glass" if clear_glass else "pd_glass_dark"
    segs = 10 if b.lod < 2 else 6
    arch_r = bw * 0.50
    z_spring = cz + bh * 0.5 - arch_r * 0.72
    rect_h = max(0.8, (z_spring - (cz - bh * 0.5)))
    z_rect_mid = (cz - bh * 0.5) + rect_h * 0.5
    if axis in ("+Y", "-Y"):
        sy = 1.0 if axis == "+Y" else -1.0
        b.box((cx, cy - sy * 0.04, z_rect_mid), (bw, 0.08, rect_h), gmat)
        # True upper semicircle (0..pi) for arched glass + proud stone voussoir arch surround!
        gv = [(cx, cy + sy * 0.04, z_spring)]
        sv = []
        for k in range(segs + 1):
            a = pi * k / segs
            ca, sa = cos(a), sin(a)
            gv.append((cx + arch_r * ca, cy + sy * 0.04, z_spring + arch_r * sa))
            sv.append((cx + (arch_r - 0.02) * ca, cy + sy * 0.09, z_spring + (arch_r - 0.02) * sa))
            sv.append((cx + (arch_r + 0.18) * ca, cy + sy * 0.09, z_spring + (arch_r + 0.18) * sa))
        gfaces = [(0, k, k + 1) if sy < 0 else (0, k + 1, k) for k in range(1, segs + 1)]
        b.mesh(gv, gfaces, gmat)
        sfaces = []
        for k in range(segs):
            i0, i1, i2, i3 = k * 2, k * 2 + 1, (k + 1) * 2 + 1, (k + 1) * 2
            sfaces.append((i0, i1, i2, i3) if sy < 0 else (i0, i3, i2, i1))
        b.mesh(sv, sfaces, "pd_stone")
        b.box((cx, cy + sy * 0.08, cz - bh * 0.5 - 0.04), (bw + 0.32, 0.28, 0.18), "pd_stone")
        if b.lod < 2:
            for mu in (-bw * 0.30, 0.0, bw * 0.30):
                b.box((cx + mu, cy + sy * 0.05, z_rect_mid), (0.06, 0.08, rect_h), "pd_wood")
            b.box((cx, cy + sy * 0.05, z_spring), (bw, 0.08, 0.07), "pd_wood")
    else:
        sx = 1.0 if axis == "+X" else -1.0
        b.box((cx - sx * 0.04, cy, z_rect_mid), (0.14, bw, rect_h), "pd_glass_dark")
        gv = [(cx + sx * 0.04, cy, z_spring)]
        sv = []
        for k in range(segs + 1):
            a = pi * k / segs
            ca, sa = cos(a), sin(a)
            gv.append((cx + sx * 0.04, cy + arch_r * ca, z_spring + arch_r * sa))
            sv.append((cx + sx * 0.09, cy + (arch_r - 0.02) * ca, z_spring + (arch_r - 0.02) * sa))
            sv.append((cx + sx * 0.09, cy + (arch_r + 0.18) * ca, z_spring + (arch_r + 0.18) * sa))
        gfaces = [(0, k, k + 1) if sx > 0 else (0, k + 1, k) for k in range(1, segs + 1)]
        b.mesh(gv, gfaces, "pd_glass_dark")
        sfaces = []
        for k in range(segs):
            i0, i1, i2, i3 = k * 2, k * 2 + 1, (k + 1) * 2 + 1, (k + 1) * 2
            sfaces.append((i0, i1, i2, i3) if sx > 0 else (i0, i3, i2, i1))
        b.mesh(sv, sfaces, "pd_stone")
        b.box((cx + sx * 0.08, cy, cz - bh * 0.5 - 0.04), (0.28, bw + 0.32, 0.18), "pd_stone")
        if b.lod < 2:
            for mu in (-bw * 0.30, 0.0, bw * 0.30):
                b.box((cx + sx * 0.05, cy + mu, z_rect_mid), (0.08, 0.06, rect_h), "pd_wood")
            b.box((cx + sx * 0.05, cy, z_spring), (0.08, bw, 0.07), "pd_wood")


def memorial(b, w=36.0, d=28.0, h=8.8, floors=2):
    """Chen Yi Memorial Park (陈毅纪念园, P09/P11/P13): 3-wing grey-brick & grey-tile Sichuan-Western courtyard.

    Matches real aerials P09 & P11:
      - Main 2F Hall: grey-brick ground floor w/ semicircular arched wood-framed windows,
        2F full-length white carved stone balustrade veranda + vermilion-red columns, dark-grey pitched tile roof
      - West L-shaped Cloister Wing: grey-brick gallery, dark-grey pitched roof, white gable inlaid w/ red timber truss
      - North Ceremonial Gatehouse: Baroque/Sichuan curved undulating grey-brick gable portal with gold plaque
    (Z-shaped white-balustrade piling boardwalk in Jiuzhou Lake is built in pidu_environment.surfaces())
    """
    _palette(b)
    # Courtyard stepped stone base & inner stone-paved court
    b.box((0.0, 0.0, 0.18), (w + 1.8, d + 1.8, 0.36), "pd_plinth")
    b.box((0.0, 0.0, 0.42), (w + 0.8, d + 0.8, 0.18), "pd_stone")
    # Stop the court pavement at the facade. It must not mask the oak gallery floor.
    paving_end = d * .5 - 4.25
    paving_start = -d * .5 + 10.0
    b.box((0.0, (paving_start + paving_end) * .5, 0.53),
          (w - 8.5, paving_end - paving_start, 0.05), "paving")

    # =========================================================================
    # 1. MAIN 2-STOREY HALL (Lakeside Wing, +X/+Y hero view in Pidu-0811 — P09!)
    # =========================================================================
    # Oriented along X on the rear/south-west side so the 3-wing courtyard opens heroically toward Jiuzhou Lake (+Y)!
    main_w = w * 0.78
    main_d = 9.2
    main_cx = w * 0.5 - main_w * 0.5 - 0.6
    main_cy = -d * 0.5 + main_d * 0.5 + 0.8
    eave_h = 7.4
    fl1_h = 3.75

    # Ground floor HOLLOW perimeter grey-brick walls (so build_memorial_interior exhibition hall is 100% open inside!)
    wt = 0.44
    # Front (+Y) & Rear (-Y) lower spandrel + upper lintel perimeter walls + corner piers leaving arched windows open
    for sy in (-1, 1):
        wy_w = main_cy + sy * (main_d * 0.5 - wt * 0.5)
        if sy < 0:
            b.box((main_cx, wy_w, 1.05), (main_w, wt, 1.10), "pd_greybrick")
        else:
            wing = (main_w - 1.85) / 2
            for side in (-1, 1):
                b.box((main_cx + side * (wing + 1.85) / 2, wy_w, 1.05),
                      (wing, wt, 1.10), "pd_greybrick")
        b.box((main_cx, wy_w, 0.50 + fl1_h - 0.26), (main_w, wt, 0.52), "pd_greybrick")
        for sgn in (-1, 1):
            b.box((main_cx + sgn * (main_w * 0.5 - 0.8), wy_w, 0.50 + fl1_h * 0.5), (1.6, wt, fl1_h), "pd_greybrick")
    for sx in (-1, 1):
        b.box((main_cx + sx * (main_w * 0.5 - wt * 0.5), main_cy, 0.50 + eave_h * 0.5), (wt, main_d, eave_h), "pd_greybrick")
    # 2F slightly recessed hollow gallery perimeter wall behind open 2F veranda
    for sy in (-1, 1):
        y_2f = main_cy - 0.85 + sy * ((main_d - 1.7) * 0.5 - wt * 0.5)
        b.box((main_cx, y_2f, 0.50 + fl1_h + (eave_h - fl1_h) * 0.5), (main_w - 0.4, wt, eave_h - fl1_h), "pd_greybrick")
    # 2F stone veranda deck overhang along +Y courtyard edge ONLY (leaves center exhibition hall open to Sichuan rafters!)
    b.box((main_cx, main_cy + main_d * 0.5 - 0.65, 0.50 + fl1_h + 0.10), (main_w + 0.5, 2.35, 0.24), "pd_stone")

    # Ground-floor semicircular arched wood-framed windows with clear glazing on BOTH +Y & -Y faces (P09!)
    bays = max(6, round(main_w / 4.0))
    bay_gap = (main_w - 2.6) / bays
    for i in range(bays):
        ux = main_cx + ((i + 0.5) / bays - 0.5) * (main_w - 2.6)
        # Solid brick pier between arched windows
        if i > 0:
            px_p = ux - bay_gap * 0.5
            for sy in (-1, 1):
                b.box((px_p, main_cy + sy * (main_d * 0.5 - wt * 0.5), 0.50 + fl1_h * 0.5), (max(0.45, bay_gap - 1.85), wt, fl1_h), "pd_greybrick")
        fy = main_cy + main_d * 0.5
        if i == bays // 2:
            # The entrance is an interpretation of the central bay. Fold back the two
            # leaves on the court side, preserving a 1.63 m clear line to the gallery.
            b.box((ux, fy - .30, .525), (1.86, .60, .049), "pd_stone")
            b.box((ux, fy - .22, 3.125), (1.85, .21, .13), "pd_wood_dark")
            b.box((ux, fy - .22, 3.46), (1.82, .06, .54), "pd_clear_glass")
            for side in (-1, 1):
                x = ux + side * .87
                b.box((x, fy - .22, 2.14), (.11, .28, 3.18), "pd_wood_dark")
                b.box((x, fy + .395, 1.80), (.06, .79, 2.43), "pd_wood")
                if b.lod < 2:
                    b.box((x - side * .055, fy + .70, 1.55), (.042, .038, .35), "pd_bronze")
            for t in (-.5, 0, .5):
                b.box((ux + t, fy - .21, 3.46), (.055, .11, .54), "pd_wood")
        else:
            _arched_brick_window(b, ux, fy, 2.38, 1.78, 2.35, axis="+Y", clear_glass=True)
        _arched_brick_window(b, ux, main_cy - main_d * 0.5, 2.38, 1.78, 2.35, axis="-Y", clear_glass=True)
        # 2F recessed wooden gallery doors/windows behind the 2F white-balustrade veranda
        b.box((ux, main_cy + main_d * 0.5 - 1.70, 0.50 + fl1_h + 1.85), (1.72, 0.08, 2.45), "pd_clear_glass")
        b.box((ux, main_cy + main_d * 0.5 - 1.66, 0.50 + fl1_h + 1.85), (0.07, 0.10, 2.45), "pd_wood")

    # 2F Full-Length White Carved Stone Balustrade Veranda + Vermilion-Red Timber Columns (P09 signature!)
    vy2 = main_cy + main_d * 0.5 + 0.22
    z_ver2 = 0.50 + fl1_h + 0.22
    ver2_h = eave_h - fl1_h - 0.12
    for i in range(bays + 1):
        cx_c = main_cx + (i / bays - 0.5) * (main_w - 1.4)
        b.cylinder((cx_c, vy2, z_ver2 + 0.16), 0.20, 0.30, "pd_stone", n=8)
        b.cylinder((cx_c, vy2, z_ver2 + ver2_h * 0.5), 0.135, ver2_h, "pd_pillar_red", n=10)
        # Carved white balustrade post
        b.box((cx_c, vy2 + 0.14, z_ver2 + 0.52), (0.18, 0.18, 1.04), "white")
    # Continuous 2F white carved stone balustrade panels & red top veranda fascia beam
    b.box((main_cx, vy2 + 0.14, z_ver2 + 0.98), (main_w - 0.8, 0.14, 0.12), "white")
    b.box((main_cx, vy2 + 0.14, z_ver2 + 0.48), (main_w - 1.0, 0.10, 0.72), "pd_ivory")
    b.box((main_cx, vy2, 0.50 + eave_h - 0.12), (main_w + 0.2, 0.28, 0.32), "pd_pillar_red")
    if b.lod < 2:
        # Hanging red heritage lanterns along 2F colonnade
        for i in range(bays):
            ux_l = main_cx + ((i + 0.5) / bays - 0.5) * (main_w - 1.4)
            b.sphere((ux_l, vy2 - 0.10, 0.50 + eave_h - 0.65), (0.18, 0.18, 0.23), "pd_crimson", n=8, rings=4)
            b.sphere((ux_l, vy2 - 0.10, 0.50 + eave_h - 0.65), (0.10, 0.10, 0.12), "light", n=6, rings=3)

    # Dark-grey small-tile pitched Sichuan roof with overhanging rafters & stone ridge finials
    _pitched_roof(b, main_cx, main_cy, 0.50 + eave_h, main_w, main_d + 0.6, 3.15, rot=0.0, mat="pd_roof_tile", overhang=1.05, rafters=True)

    # =========================================================================
    # 2. WEST L-SHAPED CLOISTER WING (-X side) WITH WHITE GABLE & RED TIMBER TRUSS (P09/P11!)
    # =========================================================================
    west_w = 8.0
    west_d = d - 2.6
    west_cx = -w * 0.5 + west_w * 0.5 + 0.8
    west_cy = 0.0
    west_h = 5.4
    b.box((west_cx, west_cy, 0.50 + west_h * 0.5), (west_w - 0.6, west_d, west_h), "pd_greybrick")
    b.box((west_cx, west_cy, 0.82), (west_w, west_d + 0.2, 0.64), "pd_plinth")
    # Outer grey-brick square-column colonnade facing courtyard (+X) and lakeside (-X)
    wbays = max(5, round(west_d / 4.2))
    for j in range(wbays + 1):
        py = west_cy + (j / wbays - 0.5) * (west_d - 1.6)
        b.box((west_cx + west_w * 0.5 - 0.1, py, 0.50 + west_h * 0.5), (0.38, 0.38, west_h), "pd_greybrick")
        if j < wbays:
            my = west_cy + ((j + 0.5) / wbays - 0.5) * (west_d - 1.6)
            _arched_brick_window(b, west_cx - west_w * 0.5 + 0.30, my, 2.35, 1.65, 2.25, axis="-X")
            b.box((west_cx + west_w * 0.5 - 0.34, my, 2.45), (0.14, 1.75, 2.35), "pd_glass_dark")
    # Dark-grey pitched Sichuan roof over West Wing (trim end overhang so white gable & red timber truss read cleanly!)
    _pitched_roof(b, west_cx, west_cy, 0.50 + west_h, west_d - 0.4, west_w, 2.75, rot=pi * 0.5, mat="pd_roof_tile", overhang=0.55, rafters=(b.lod == 0))

    # Signature White Plaster Gable Face (+Y lakeside end!) inlaid with BOLD RED TIMBER TRIANGULAR TRUSS (P09/P11!)
    gy_end = west_cy + west_d * 0.5 + 0.40
    z_g0 = 0.50 + west_h - 0.05
    z_g1 = z_g0 + 2.72
    ghw = west_w * 0.50
    # Solid white triangular plaster gable proud of roof gable end
    b.mesh(
        [
            (west_cx - ghw, gy_end - 0.25, z_g0), (west_cx + ghw, gy_end - 0.25, z_g0), (west_cx, gy_end - 0.25, z_g1),
            (west_cx - ghw, gy_end, z_g0), (west_cx + ghw, gy_end, z_g0), (west_cx, gy_end, z_g1),
        ],
        [(3, 5, 4), (0, 1, 2), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)],
        "white",
    )
    # Bold red Sichuan timber triangular truss beams proud of white gable face (红色木构三角形桁架纹样!)
    b.rod((west_cx - ghw, gy_end + 0.08, z_g0 + 0.10), (west_cx + ghw, gy_end + 0.08, z_g0 + 0.10), 0.13, "pd_pillar_red", n=6)
    b.rod((west_cx - ghw, gy_end + 0.08, z_g0 + 0.10), (west_cx, gy_end + 0.08, z_g1 - 0.06), 0.13, "pd_pillar_red", n=6)
    b.rod((west_cx + ghw, gy_end + 0.08, z_g0 + 0.10), (west_cx, gy_end + 0.08, z_g1 - 0.06), 0.13, "pd_pillar_red", n=6)
    b.rod((west_cx, gy_end + 0.08, z_g0 + 0.10), (west_cx, gy_end + 0.08, z_g1 - 0.06), 0.11, "pd_pillar_red", n=6)
    for sgn in (-1, 1):
        b.rod((west_cx, gy_end + 0.08, z_g0 + 0.18), (west_cx + sgn * ghw * 0.50, gy_end + 0.08, z_g0 + 1.38), 0.10, "pd_pillar_red", n=6)

    # =========================================================================
    # 3. EAST / LAKESIDE PAVILION WING & NORTH BAROQUE-SICHUAN CURVED GABLE GATEHOUSE (+Y, P11/P13!)
    # =========================================================================
    # North/Lakeside Ceremonial Baroque-Sichuan Curved Gable Gatehouse on +Y courtyard rim (visible directly in Pidu-0811!)
    gate_cx = main_cx + 1.5
    for j in range(2):
        rise = .12 * (2 - j)
        b.box((gate_cx, d / 2 + .9 + .35 * (j + .5), rise / 2),
              (5.2 + j * .30, .35, rise), "pd_stone")
    gate_cy = d * 0.5 - 1.4
    # Flanking grey-brick perimeter screen walls with dark-grey tile coping
    for sgn, x_s, x_e in ((-1, west_cx + west_w * 0.5, gate_cx - 5.2), (1, gate_cx + 5.2, w * 0.5 - 0.4)):
        if x_e - x_s > 1.0:
            xm, xl = (x_s + x_e) * 0.5, x_e - x_s
            b.box((xm, gate_cy, 2.15), (xl, 0.55, 3.30), "pd_greybrick")
            b.box((xm, gate_cy, 3.92), (xl + 0.25, 0.85, 0.24), "pd_roof_tile")
    # Historic Baroque-Sichuan curved undulating gable portal (弧形起伏山墙门楼, P11/P13)
    for sgn in (-1, 1):
        b.box((gate_cx + sgn * 3.6, gate_cy, 3.25), (2.9, 1.35, 5.5), "pd_greybrick")
        b.box((gate_cx + sgn * 3.6, gate_cy + 0.70, 3.25), (0.42, 0.20, 5.5), "pd_stone")
    b.box((gate_cx, gate_cy, 5.15), (10.2, 1.45, 2.05), "pd_greybrick")
    b.box((gate_cx, gate_cy, 6.65), (7.0, 1.25, 1.25), "pd_greybrick")
    # Curved Baroque pediment arch crest at top of undulating gable
    b.rod((gate_cx, gate_cy - 0.60, 7.10), (gate_cx, gate_cy + 0.60, 7.10), 2.35, "pd_greybrick", n=16)
    b.rod((gate_cx, gate_cy - 0.68, 7.12), (gate_cx, gate_cy + 0.68, 7.12), 2.48, "pd_stone", n=16)
    b.rod((gate_cx, gate_cy - 0.72, 7.10), (gate_cx, gate_cy + 0.72, 7.10), 2.24, "pd_greybrick", n=16)
    b.box((gate_cx, gate_cy, 6.22), (10.8, 1.68, 0.22), "pd_stone")
    if b.lod < 2:
        # 1913 historic gatehouse relief (P22 & P02-29): stepped arch voussoirs, twin square herringbone
        # brick-lattice panels, diamond crest lattice, warm honey-amber carved wood 「陳毅紀念園」 plaque,
        # heavy walnut studded double doors (swung ajar), & flanking white-with-black vertical plaques!
        for sy_g in (-1, 1):
            fy_g = gate_cy + sy_g * 0.74
            # Stepped semicircular brick arch surround over central portal (x = gate_cx - 2.15..+2.15)
            arch_n = 10
            for ak in range(arch_n):
                a0 = pi * ak / arch_n
                a1 = pi * (ak + 1) / arch_n
                am = 0.5 * (a0 + a1)
                ax = gate_cx + 2.28 * cos(am)
                az = 2.65 + 1.55 * sin(am)
                b.box((ax, fy_g + sy_g * 0.02, az), (0.58, 0.24, 0.34), "pd_stone")
            # Twin flanking square herringbone brick-lattice relief panels + white vertical institution plaques
            for dx_m in (-3.6, 3.6):
                b.box((gate_cx + dx_m, fy_g + sy_g * 0.02, 4.95), (1.42, 0.14, 1.42), "pd_stone")
                b.box((gate_cx + dx_m, fy_g + sy_g * 0.05, 4.95), (1.16, 0.10, 1.16), "pd_greybrick")
                for hk in (-0.32, 0.0, 0.32):
                    b.rod((gate_cx + dx_m - 0.45, fy_g + sy_g * 0.09, 4.95 + hk - 0.18), (gate_cx + dx_m, fy_g + sy_g * 0.09, 4.95 + hk + 0.18), 0.032, "pd_stone", n=4)
                    b.rod((gate_cx + dx_m, fy_g + sy_g * 0.09, 4.95 + hk + 0.18), (gate_cx + dx_m + 0.45, fy_g + sy_g * 0.09, 4.95 + hk - 0.18), 0.032, "pd_stone", n=4)
                # Flanking white-with-black vertical institute plaques on lower gate jambs
                b.box((gate_cx + dx_m * 0.72, fy_g + sy_g * 0.04, 2.05), (0.34, 0.08, 1.72), "white")
                b.box((gate_cx + dx_m * 0.72, fy_g + sy_g * 0.08, 2.05), (0.14, 0.04, 1.42), "pd_charcoal_granite")
            # Upper diamond grey-brick lattice grid on undulating Baroque pediment
            for k_d in (-2, -1, 0, 1, 2):
                x_d = gate_cx + k_d * 0.85
                b.rod((x_d - 0.35, fy_g + sy_g * 0.03, 6.32), (x_d + 0.35, fy_g + sy_g * 0.03, 7.02), 0.035, "pd_stone", n=4)
                b.rod((x_d + 0.35, fy_g + sy_g * 0.03, 6.32), (x_d - 0.35, fy_g + sy_g * 0.03, 7.02), 0.035, "pd_stone", n=4)
            # Centered warm honey-amber carved wood plaque w/ black seal-script 「陳毅紀念園」 (P02-29!)
            b.box((gate_cx, fy_g + sy_g * 0.06, 5.18), (4.6, 0.14, 1.18), "pd_wood_dark")
            b.box((gate_cx, fy_g + sy_g * 0.10, 5.18), (4.3, 0.12, 0.96), "pd_amber_wood")
        b.text("陳毅紀念園", (gate_cx, gate_cy + 0.92, 5.18), 0.70, "pd_charcoal_granite", rot=pi, depth=0.05)
        b.text("陳毅紀念園", (gate_cx, gate_cy - 0.92, 5.18), 0.70, "pd_charcoal_granite", rot=0.0, depth=0.05)
        # Heavy walnut studded double doors swung open inside the portal (leaving view clear into exhibition hall!)
        for sgn in (-1, 1):
            dx_door = gate_cx + sgn * 1.98
            b.box((dx_door, gate_cy - 0.48, 2.02), (0.14, 1.55, 3.05), "pd_wood_dark")
            for sz in (1.05, 1.65, 2.25, 2.85):
                for sy_s in (-0.85, -0.45, -0.05):
                    b.sphere((dx_door - sgn * 0.08, gate_cy + sy_s, sz), (0.045, 0.045, 0.045), "pd_bronze", n=6, rings=3)

    # Keep the central courtyard open too. No placeholder for unverified statuary.

    # Hook Chen Yi Memorial Park exhibition hall interior (pidu_interiors.py)
    try:
        import pidu_interiors
        pidu_interiors.build_memorial_interior(b, w=w, d=d, h=h)
    except ImportError:
        pass


def emblem(b, w=12.0):
    """Main-axis platform and asymmetric porphyry wall (P02-25)."""
    _palette(b)
    # 1. Wide Polished Terracotta-Red Granite Platform (#B55640, ~12.8 m wide, P02-25!)
    plat_w = max(12.8, w + 1.2)
    b.box((0.0, 0.0, 0.14), (plat_w + 1.4, 8.6, 0.28), "pd_stone")
    b.box((0.0, 0.0, 0.40), (plat_w, 7.4, 0.26), "pd_terracotta_granite")
    # Front ceremonial granite steps onto terracotta platform
    b.box((0.0, -4.05, 0.20), (plat_w * 0.65, 0.85, 0.24), "pd_terracotta_granite")

    # 2. Sculpted Asymmetric Stepped Purplish-Red Porphyry Relief Wall (#7A4645, P02-25!):
    # Tapers dramatically from ~3.6 m high on the LEFT (-X) down to ~1.0 m high on the RIGHT (+X)
    wall_y = 1.65
    tiers = (
        (-3.90, 3.10, 3.55, 1.05),
        (-1.05, 2.75, 3.05, 0.98),
        (1.50, 2.50, 2.38, 0.92),
        (3.80, 2.30, 1.68, 0.86),
        (5.55, 1.50, 1.08, 0.80),
    )
    for tx, tw, th, td in tiers:
        b.box((tx, wall_y, 0.53 + th * 0.5), (tw, td, th), "pd_porphyry")
        b.box((tx, wall_y, 0.53 + th + 0.05), (tw + 0.14, td + 0.14, 0.10), "pd_terracotta_granite")
    b.box((0.65, wall_y, 0.65), (11.6, 1.38, 0.28), "pd_terracotta_granite")

    # Carved pine-tree bas-relief & poem calligraphy scroll along front (-Y) porphyry face (P02-25!)
    if b.lod < 2:
        b.box((-0.6, wall_y - 0.52, 2.15), (6.4, 0.10, 1.48), "pd_relief_bronze")
        # Stylized Sichuan pine-tree relief branches on high left porphyry tier
        b.rod((-4.3, wall_y - 0.58, 1.25), (-4.1, wall_y - 0.58, 3.35), 0.11, "pd_bronze", n=6)
        for bx_p, bz_p, bw_p in ((-3.5, 3.05, 1.3), (-3.8, 2.55, 1.1), (-4.4, 2.75, 0.9)):
            b.box((bx_p, wall_y - 0.59, bz_p), (bw_p, 0.08, 0.28), "pd_bronze")
        b.text("大雪压青松 · 青松挺且直", (0.2, wall_y - 0.60, 2.15), 0.40, "gold", rot=0.0, depth=0.04)
        # Rear (+Y facing Library) gold school motto inscription
        b.text("手脑并用 · 学做合一", (-0.8, wall_y + 0.56, 2.15), 0.52, "gold", rot=pi, depth=0.04)
        b.text("成都工业学院 · 1913", (-0.8, wall_y + 0.56, 1.35), 0.40, "gold", rot=pi, depth=0.04)

    # The figure and its seat are deliberately omitted at every LOD. Keep
    # the granite plaza open until a verified, true-scale asset exists.
    # Foreground stones outside the reserved area, P02-25.
    for rx, ry, rxs, rys, rzs in (
        (2.45, -1.55, 0.88, 0.66, 0.48),
        (4.35, -0.85, 1.05, 0.78, 0.58),
        (-4.95, -2.05, 0.76, 0.58, 0.42),
    ):
        b.sphere((rx, ry, 0.53 + rzs * 0.62), (rxs, rys, rzs), "pd_granite_rough", n=9, rings=4)
