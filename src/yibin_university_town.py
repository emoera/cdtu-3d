"""Full 6 km x 6 km Yibin Sanjiang New Area University Town & Science Innovation City.

Built from data/yibin/survey/university_town.json (derived from OpenStreetMap, ODbL 1.0).
Runtime requires only standard Python, NumPy, campuskit, and bpy (no Shapely/pyproj).
"""
import json
from functools import lru_cache
from math import atan2, ceil, cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'data/yibin/survey/university_town.json'


@lru_cache(maxsize=1)
def _model():
    if not DATA.is_file():
        return None
    return json.loads(DATA.read_text(encoding='utf8'))


def prepare(plan):
    """Apply smooth off-campus terrain grading for newly developed University Town parcels."""
    d = _model()
    if not d:
        return plan
    z = plan['relief']['z']
    for r, c, h in d['grade']:
        z[r][c] = h
    return plan


def exclude(x, y):
    """Vegetation exclusion spans (nominal 2.2 m setback) for all new University Town features."""
    d = _model()
    if not d:
        return False
    for x0, x1 in d['avoid'].get(str(round(y)), ()):
        if x < x0:
            return False
        if x <= x1:
            return True
    return False


def _local(x, y, angle):
    c, s = cos(angle), sin(angle)
    return lambda u, v, z: (x + c * u - s * v, y + s * u + c * v, z)


def _edges(ring):
    n = len(ring)
    for i in range(n):
        yield ring[i], ring[(i + 1) % n]


def _offset(ring, distance):
    """Mitred inset/outset ring; falls back cleanly on very sharp corners."""
    n = len(ring)
    normals = []
    for i in range(n):
        x, y = ring[i]
        u, v = ring[(i + 1) % n]
        L = hypot(u - x, v - y)
        if L < 1e-6:
            normals.append((0.0, 0.0))
        else:
            # Inward normal for CCW outer ring
            normals.append((-(v - y) / L, (u - x) / L))
    out = []
    for i in range(n):
        x, y = ring[i]
        a, b = normals[i - 1]
        c, d = normals[i]
        denom = 1.0 + a * c + b * d
        if denom < 0.25:
            out.append((x + c * distance, y + d * distance))
        else:
            s = min(3.0, 1.0 / denom) * distance
            out.append((x + (a + c) * s, y + (b + d) * s))
    return out


def _palette(b):
    """Module-prefixed ut_* materials covering all University Town districts."""
    mats = {
        # Ground & sports
        'asphalt': ('#535553', 0.88, 0.0),
        'walk': ('#7c7870', 0.90, 0.0),
        'water': ('#29474c', 0.22, 0.05),
        'bridge_stone': ('#948e82', 0.86, 0.0),
        'tree_bark': ('#5c4e3f', 0.88, 0.0),
        'track': ('#964839', 0.85, 0.0),
        'track_blue': ('#3a7bb8', 0.84, 0.0),
        'turf': ('#45693c', 0.88, 0.0),
        'turf_alt': ('#527844', 0.88, 0.0),
        'court_blue': ('#4c6f7e', 0.84, 0.0),
        'court_sky': ('#2d7fb8', 0.80, 0.0),
        'court_teal': ('#38968c', 0.80, 0.0),
        'court_red': ('#8b4e3e', 0.84, 0.0),
        'stripe': ('#e2dfd5', 0.82, 0.0),
        # CISU (成都外国语学院 — TJAD ultra-modern pure-white flat-roofed campus, copper & bronze accents)
        'cisu_white': ('#f0f1ee', 0.78, 0.0),
        'cisu_perf': ('#e3e6e4', 0.62, 0.25),
        'cisu_copper': ('#b86b43', 0.42, 0.58),
        'cisu_bronze': ('#9a7150', 0.40, 0.62),
        'cisu_wall': ('#eff0ed', 0.78, 0.0),
        'cisu_trim': ('#d6d8d4', 0.74, 0.08),
        'cisu_roof': ('#e2e4e0', 0.80, 0.0),
        'terra_roof': ('#884c3a', 0.80, 0.0),
        # YBU (宜宾学院临港校区 — Classical Beaux-Arts cream-white stone + deep charcoal-slate hipped roofs)
        'ybu_stone': ('#e4dfd2', 0.80, 0.0),
        'ybu_trim': ('#f1eee6', 0.78, 0.0),
        'ybu_slate': ('#2e3540', 0.76, 0.08),
        # Research & Innovation City (科创城 / 宜宾科创中心 Y74 — pure-white horizontal frame boxes + royal-blue glass)
        'curtain': ('#3e5c6b', 0.18, 0.35),
        'curtain_dark': ('#283d48', 0.20, 0.32),
        'kcc_royal': ('#1e4a7a', 0.12, 0.42),
        'kcc_white': ('#f0f2f4', 0.74, 0.08),
        'alu': ('#b3babf', 0.36, 0.68),
        'kcc_wall': ('#e4e7ea', 0.76, 0.04),
        'kcc_accent': ('#4f6673', 0.76, 0.12),
        # CDUT / SUSE / SWU Cycle 2 landmarks (Y72-Y74)
        'cdut_stone': ('#ecebe6', 0.82, 0.0),
        'cdut_vermilion': ('#c83226', 0.64, 0.0),
        'suse_white': ('#eceae2', 0.80, 0.0),
        'suse_slate': ('#343a42', 0.76, 0.12),
        'suse_red': ('#9c4b3b', 0.78, 0.0),
        'shrub_green': ('#3a5e2b', 0.88, 0.0),
        'shrub_purple': ('#5e2c3e', 0.86, 0.0),
        'shrub_gold': ('#8c8e35', 0.86, 0.0),
        'boulder_stone': ('#8a8780', 0.90, 0.0),
        'willow_leaf': ('#4c6e32', 0.82, 0.0),
        # Residential & Commercial (邦泰 / 鸿通 / 商业街)
        'res_wall': ('#cec5b6', 0.82, 0.0),
        'res_band': ('#998b78', 0.82, 0.0),
        'res_podium': ('#7a746c', 0.84, 0.0),
        'comm_awning': ('#a35340', 0.78, 0.0),
        # Academic / Medical / Civic
        'acad_wall': ('#c6bfb0', 0.82, 0.0),
        'med_wall': ('#dce0df', 0.78, 0.0),
        'plinth': ('#757068', 0.86, 0.0),
        'roof_deck': ('#787670', 0.86, 0.0),
        'roof_light': ('#c4c1b7', 0.82, 0.0),
        'glass': ('#405660', 0.20, 0.30),
        'glass_warm': ('#5d6966', 0.24, 0.24),
        'frame': ('#363b3e', 0.45, 0.45),
        # Urban streetscape, ART stations (silver-white capsules), gates & pavilions
        'steel': ('#7d868c', 0.38, 0.65),
        'art_teal': ('#2e7b7e', 0.32, 0.22),
        'art_silver': ('#e2e6ea', 0.30, 0.54),
        'art_edge': ('#f2f5f7', 0.24, 0.62),
        'art_soffit': ('#b9c0c7', 0.42, 0.38),
        'art_glass': ('#8fb0be', 0.16, 0.18),
        'tactile': ('#cf9c44', 0.82, 0.0),
        'sign_blue': ('#265385', 0.55, 0.10),
        'gate_red': ('#8d2f29', 0.72, 0.0),
        'gate_stone': ('#c8c0b1', 0.80, 0.0),
        'pav_red': ('#7e322a', 0.76, 0.0),
        'wood': ('#875e42', 0.82, 0.0),
        'sig_red': ('#c8342b', 0.40, 0.0),
        'sig_amber': ('#d49b2a', 0.40, 0.0),
        'sig_green': ('#2b9a54', 0.40, 0.0),
    }
    for key, (hex_col, rough, metal) in mats.items():
        b.define('ut_' + key, hex_col, rough, metal)


def _apply_air():
    """Apply subtle atmospheric aerial perspective on distant ut_* materials."""
    import bpy
    from lookdev import Graph

    for m in bpy.data.materials:
        if not m.name.startswith('ut_') or not m.node_tree:
            continue
        p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p is None or p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        dist = g.node('CameraData', -1080, 580).outputs['View Distance']
        far = g.remap(dist, 2250.0, 4200.0, 0.0, 0.62, -820, 580, '大学城大气散射')
        far.node.interpolation_type = 'SMOOTHERSTEP'
        g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, (0.0, 0.0, 0.0, 1.0), far, -520, 520))
        g.set(p.inputs['Emission Strength'], far)
        g.set(p.inputs['Emission Color'], (0.145, 0.232, 0.352, 1.0))
        if hasattr(m, 'cycles'):
            m.cycles.emission_sampling = 'NONE'


def _soften_terrain_cover(boxes):
    """Reduce pre-construction bare soil & forest texture under newly built University Town plots."""
    import bpy

    terrain = bpy.data.objects.get('宜宾 · 远山与地形 GLO-30')
    if not terrain:
        return
    mesh = terrain.data
    layer = mesh.color_attributes.get('YB_cover')
    if layer is None or layer.domain != 'POINT':
        return
    pts = np.empty((len(mesh.vertices), 3), 'f')
    mesh.vertices.foreach_get('co', pts.ravel())
    x, y, _ = pts.T
    mask = np.zeros(len(x), dtype='f')
    for x0, y0, x1, y1 in boxes:
        dx = np.maximum(0.0, np.maximum(x0 - x, x - x1))
        dy = np.maximum(0.0, np.maximum(y0 - y, y - y1))
        d = np.hypot(dx, dy)
        t = np.clip((35.0 - d) / 35.0, 0.0, 1.0)
        w = t * t * (3.0 - 2.0 * t)
        mask = np.maximum(mask, w)
    # Strictly exclude CDTU campus core
    campus_clear = np.clip((np.hypot(x, y) - 520.0) / 80.0, 0.0, 1.0)
    mask *= campus_clear
    idx = np.where(mask > 0.005)[0]
    if len(idx) == 0:
        return
    col = np.empty((len(mesh.vertices), 4), 'f')
    layer.data.foreach_get('color', col.ravel())
    w = mask[idx]
    patch = np.sin(0.061 * x[idx] - 0.047 * y[idx]) * np.cos(0.039 * x[idx] + 0.053 * y[idx])
    col[idx, 0] *= 1.0 - 0.85 * w
    target_soil = 0.23 + 0.10 * patch
    col[idx, 1] = col[idx, 1] * (1.0 - w) + target_soil * w
    layer.data.foreach_set('color', col.ravel())
    mesh.update()


def _surface_mesh(b, verts, faces, mat, ground, offset):
    if not verts or not faces:
        return
    v3 = [(x, y, ground(x, y) + offset) for x, y in verts]
    b.mesh(v3, faces, mat)


def _draw_field(b, ident, sport, ring, faces, ground, grid_mesh=None):
    """Build detailed sports facilities conformally grounded onto terrain (zero terrain poke-through)."""
    mat = {
        'running': 'ut_track',
        'soccer': 'ut_turf',
        'basketball': 'ut_court_blue',
        'badminton': 'ut_turf_alt',
    }.get(sport, 'ut_court_blue')
    z_off = 0.165 if sport == 'soccer' else 0.135
    if grid_mesh and grid_mesh[0] and grid_mesh[1]:
        gv, gf = grid_mesh
        v3 = [(x, y, ground(x, y) + z_off) for x, y in gv]
        b.mesh(v3, gf, mat)
    else:
        v3 = [(x, y, ground(x, y) + z_off) for x, y in ring]
        b.mesh(v3, faces, mat)
    if b.lod == 2:
        return
    # Compute oriented bounding frame for markings & goals
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    # Longest chord/edge direction
    best_len, ang = 0.0, 0.0
    for (x0, y0), (x1, y1) in _edges(ring):
        L = hypot(x1 - x0, y1 - y0)
        if L > best_len:
            best_len, ang = L, atan2(y1 - y0, x1 - x0)
    ca, sa = cos(ang), sin(ang)
    us = [(x - cx) * ca + (y - cy) * sa for x, y in ring]
    vs = [-(x - cx) * sa + (y - cy) * ca for x, y in ring]
    span_u = max(us) - min(us)
    span_v = max(vs) - min(vs)
    p = _local(cx, cy, ang)

    def quad(u, v, w, d, h_off, m):
        nu = max(1, ceil(w / 14.0))
        nv = max(1, ceil(d / 14.0))
        if nu == 1 and nv == 1:
            pts = []
            for su, sv in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                px, py, _ = p(u + su * w, v + sv * d, 0.0)
                pts.append((px, py, ground(px, py) + h_off))
            b.face(pts, m)
            return
        verts = []
        for j in range(nv + 1):
            fv = -0.5 + j / nv
            for i in range(nu + 1):
                fu = -0.5 + i / nu
                px, py, _ = p(u + fu * w, v + fv * d, 0.0)
                verts.append((px, py, ground(px, py) + h_off))
        qfaces = []
        stride = nu + 1
        for j in range(nv):
            for i in range(nu):
                k = j * stride + i
                qfaces.append((k, k + 1, k + stride + 1, k + stride))
        b.mesh(verts, qfaces, m)

    if sport == 'running':
        # Concentric white lane markings + conformally gridded infield turf + goalposts
        for frac in (0.76, 0.88, 0.98):
            inner = [(cx + (x - cx) * frac, cy + (y - cy) * frac) for x, y in ring]
            if frac == 0.76:
                if grid_mesh and grid_mesh[0] and grid_mesh[1]:
                    gv, gf = grid_mesh
                    inner_v = [
                        (
                            cx + (x - cx) * frac,
                            cy + (y - cy) * frac,
                            ground(cx + (x - cx) * frac, cy + (y - cy) * frac) + 0.155,
                        )
                        for x, y in gv
                    ]
                    b.mesh(inner_v, gf, 'ut_turf')
                else:
                    b.mesh([(x, y, ground(x, y) + 0.155) for x, y in inner], faces, 'ut_turf')
            for (x0, y0), (x1, y1) in _edges(inner):
                L = hypot(x1 - x0, y1 - y0)
                if L < 0.5:
                    continue
                nx, ny = -(y1 - y0) / L * 0.14, (x1 - x0) / L * 0.14
                nseg = max(1, ceil(L / 14.0))
                for k in range(nseg):
                    t0, t1 = k / nseg, (k + 1) / nseg
                    ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
                    bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
                    b.face(
                        [
                            (ax - nx, ay - ny, ground(ax - nx, ay - ny) + 0.162),
                            (bx - nx, by - ny, ground(bx - nx, by - ny) + 0.162),
                            (bx + nx, by + ny, ground(bx + nx, by + ny) + 0.162),
                            (ax + nx, ay + ny, ground(ax + nx, ay + ny) + 0.162),
                        ],
                        'ut_stripe',
                    )
        # Goalposts inside running track
        L_goal = min(46.0, span_u * 0.31)
        for s in (-1.0, 1.0):
            gx, gy, _ = p(s * L_goal, 0.0, 0.0)
            gz = ground(gx, gy) + 0.16
            b.box((gx, gy, gz + 2.44), (0.14, 7.32, 0.14), 'ut_stripe', ang)
            for k in (-1.0, 1.0):
                px, py, _ = p(s * L_goal, k * 3.66, 0.0)
                b.box((px, py, gz + 1.22), (0.14, 0.14, 2.44), 'ut_stripe', ang)
    elif sport == 'soccer':
        w_f = min(96.0, span_u * 0.88)
        d_f = min(62.0, span_v * 0.88)
        for i in range(10):
            u0 = -w_f * 0.5 + (i + 0.5) * (w_f / 10.0)
            if i % 2:
                quad(u0, 0.0, w_f / 10.0, d_f, 0.175, 'ut_turf_alt')
        quad(0.0, 0.0, 0.22, d_f, 0.185, 'ut_stripe')
        for s in (-1.0, 1.0):
            quad(s * w_f * 0.5, 0.0, 0.22, d_f, 0.185, 'ut_stripe')
            quad(0.0, s * d_f * 0.5, w_f, 0.22, 0.185, 'ut_stripe')
            gx, gy, _ = p(s * (w_f * 0.5 + 0.4), 0.0, 0.0)
            gz = ground(gx, gy) + 0.18
            b.box((gx, gy, gz + 2.44), (0.14, 7.32, 0.14), 'ut_stripe', ang)
    elif sport in ('basketball', 'badminton'):
        # Subdivide into standard courts; SUSE SE courts beside red 400 m track get 6 bright-blue/teal courts (Y74)!
        is_suse = (ident in (738400630, 738400673))
        if is_suse and ident == 738400673:
            nu, nv = 3, 2  # 6 vivid bright-blue & teal outdoor courts directly beside SUSE SE 400 m track
        else:
            nu = max(1, int(span_u // 30.0))
            nv = max(1, int(span_v // 17.5))
        for iu in range(nu):
            for iv in range(nv):
                u0 = (iu - (nu - 1) * 0.5) * (span_u / max(nu, 1))
                v0 = (iv - (nv - 1) * 0.5) * (span_v / max(nv, 1))
                cw = min(26.0, span_u / nu - 1.6)
                cd = min(14.0, span_v / nv - 1.6)
                if is_suse:
                    c_mat = 'ut_court_sky' if (iu + iv) % 2 == 0 else 'ut_court_teal'
                else:
                    c_mat = 'ut_court_red'
                quad(u0, v0, cw, cd, 0.148, c_mat)
                quad(u0, v0, 0.16, cd, 0.155, 'ut_stripe')
                for s in (-1.0, 1.0):
                    hx, hy, _ = p(u0 + s * (cw * 0.48), v0, 0.0)
                    hz = ground(hx, hy) + 0.15
                    b.box((hx, hy, hz + 1.55), (0.18, 0.18, 3.1), 'ut_frame', ang)
                    b.box((hx, hy, hz + 3.2), (0.12, 1.8, 1.1), 'ut_stripe', ang)


def _roof_hipped(b, ring, faces, z, mat_roof, mat_trim, rise_ratio=0.22):
    """Build clean four-sided/polygonal hipped roof with overhanging eaves."""
    if b.lod == 2:
        b.mesh([(x, y, z) for x, y in ring], faces, mat_roof)
        return
    # Compute narrowest bounding span to avoid self-intersecting hip insets
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    eave = _offset(ring, -0.55)
    min_r = min(hypot(x - cx, y - cy) for x, y in ring)
    run = min(5.2, max(2.0, min_r * 0.38))
    inset = _offset(ring, run)
    # Check inset stays well-formed; fallback to flat + parapet if complex non-convex shape
    area_orig = sum(x * v - y * u for (x, y), (u, v) in _edges(ring))
    area_in = sum(x * v - y * u for (x, y), (u, v) in _edges(inset))
    if area_in <= 0.12 * area_orig or any(hypot(a[0] - b0[0], a[1] - b0[1]) > 18.0 for a, b0 in zip(ring, inset)):
        b.mesh([(x, y, z) for x, y in ring], faces, mat_roof)
        for (x0, y0), (x1, y1) in _edges(ring):
            b.box(((x0 + x1) * 0.5, (y0 + y1) * 0.5, z + 0.42), (hypot(x1 - x0, y1 - y0), 0.36, 0.85), mat_trim, atan2(y1 - y0, x1 - x0))
        return
    crown = z + run * rise_ratio + 1.45
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        # Eave soffit + fascia + hipped slope
        b.face([(*ring[i], z), (*ring[j], z), (*eave[j], z), (*eave[i], z)], mat_trim)
        b.face([(*eave[i], z), (*eave[j], z), (*eave[j], z + 0.24), (*eave[i], z + 0.24)], mat_trim)
        b.face([(*eave[i], z + 0.24), (*eave[j], z + 0.24), (*inset[j], crown), (*inset[i], crown)], mat_roof)
    # Cap central ridge deck using fan or tessellation
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    tris = tessellate_polygon([[Vector(pt) for pt in inset]])
    cap_faces = []
    for a, c, d in tris:
        x0, y0 = inset[a]
        x1, y1 = inset[c]
        x2, y2 = inset[d]
        ar = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(ar) > 1e-4:
            cap_faces.append((a, c, d) if ar > 0 else (a, d, c))
    b.mesh([(x, y, crown) for x, y in inset], cap_faces, mat_roof)


def _draw_building(b, ident, district, kind, floors, ring, faces, holes, ground):
    """Build one architecturally articulated University Town building."""
    rng = Random(abs(ident) * 13 + 77)
    all_rings = [ring, *holes]
    # Sample ground along ALL edges every 4 m for rock-solid grounding
    levels = []
    for r in all_rings:
        for (x0, y0), (x1, y1) in _edges(r):
            steps = max(1, ceil(hypot(x1 - x0, y1 - y0) / 4.0))
            for k in range(steps):
                t = k / steps
                levels.append(ground(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    base = max(levels) + 0.16
    bottom = min(levels) - 1.35

    # District-specific architectural parameters
    if district == 'cisu':
        # TJAD ultra-modern pure-white flat-roofed campus (Y67/Y68)
        if kind == 'tower':
            rise = 3.25
        elif kind == 'gym':
            rise = 5.4
        elif kind == 'auditorium':
            rise = 4.6
        elif kind == 'library':
            rise = 4.35
        else:
            rise = 3.85 if kind != 'dormitory' else 3.35
        wall_mat = 'ut_cisu_bronze' if kind == 'auditorium' else 'ut_cisu_white'
        accent_mat = 'ut_cisu_copper' if kind in ('corridor', 'library') else ('ut_cisu_bronze' if kind == 'auditorium' else 'ut_cisu_trim')
        roof_mat = 'ut_cisu_bronze' if kind == 'auditorium' else 'ut_cisu_roof'
        pitched = False
    elif district == 'ybu':
        # Yibin University Lingang: Beaux-Arts cream-white stone + deep charcoal-slate hipped roofs (Y68/Y70)
        rise = 3.85 if kind != 'sports' else 5.0
        wall_mat = 'ut_ybu_stone'
        accent_mat = 'ut_ybu_trim'
        roof_mat = 'ut_ybu_slate'
        pitched = kind != 'sports'
    elif district in ('kcc', 'research'):
        # Sanjiang Sci-Tech Innovation City (Y74): pure-white cantilevered horizontal frame boxes + royal-blue glass
        rise = 4.6 if kind == 'industrial' else 4.15
        wall_mat = 'ut_kcc_white' if district == 'research' else 'ut_kcc_wall'
        accent_mat = 'ut_kcc_white'
        roof_mat = 'ut_roof_light' if kind == 'industrial' else 'ut_roof_deck'
        pitched = False
    elif district == 'suse':
        # SUSE Y74: cream-white stone academic halls + deep charcoal-slate hipped roofs
        rise = 3.80
        wall_mat = 'ut_suse_white'
        accent_mat = 'ut_suse_white'
        roof_mat = 'ut_suse_slate'
        pitched = True
    elif district == 'cdut':
        # CDUT Y73: Art-Deco cream-white stone
        rise = 3.65 if kind != 'dormitory' else 3.30
        wall_mat = 'ut_cdut_stone'
        accent_mat = 'ut_cdut_stone'
        roof_mat = 'ut_roof_deck'
        pitched = False
    elif district in ('bantai', 'residential'):
        rise = 3.15
        wall_mat = 'ut_res_wall'
        accent_mat = 'ut_res_band'
        roof_mat = 'ut_roof_deck'
        pitched = False
    elif district == 'medical':
        rise = 4.0
        wall_mat = 'ut_med_wall'
        accent_mat = 'ut_alu'
        roof_mat = 'ut_roof_light'
        pitched = False
    elif district == 'commercial':
        rise = 4.2
        wall_mat = 'ut_res_wall'
        accent_mat = 'ut_comm_awning'
        roof_mat = 'ut_roof_deck'
        pitched = False
    else:
        rise = 3.75 if kind != 'dormitory' else 3.30
        wall_mat = 'ut_acad_wall'
        accent_mat = 'ut_cisu_trim'
        roof_mat = 'ut_cisu_roof' if district in ('suse', 'ybu', 'k12') else 'ut_roof_deck'
        pitched = district in ('suse', 'ybu', 'k12') and kind != 'sports'

    top = base + floors * rise
    # Main wall extrusions + district facade articulation
    longest_edge = None
    best_len = 0.0
    for r_idx, r in enumerate(all_rings):
        for (x0, y0), (x1, y1) in _edges(r):
            w = hypot(x1 - x0, y1 - y0)
            if w < 0.2:
                continue
            if r_idx == 0 and w > best_len:
                best_len = w
                longest_edge = (x0, y0, x1, y1)
            tx, ty = (x1 - x0) / w, (y1 - y0) / w
            # Outward normal for CCW outer ring (and inward for CW hole)
            nx, ny = ty, -tx
            ang = atan2(y1 - y0, x1 - x0)

            def quad(l, r0, z0, z1, mat, off=0.0):
                b.face(
                    [
                        (x0 + tx * l + nx * off, y0 + ty * l + ny * off, z0),
                        (x0 + tx * r0 + nx * off, y0 + ty * r0 + ny * off, z0),
                        (x0 + tx * r0 + nx * off, y0 + ty * r0 + ny * off, z1),
                        (x0 + tx * l + nx * off, y0 + ty * l + ny * off, z1),
                    ],
                    mat,
                )

            # Base wall + buried plinth
            quad(0.0, w, bottom, top, wall_mat, 0.0)
            if b.lod == 2 or w < 4.5:
                continue

            # Ground-floor plinth / podium
            podium_h = base + (rise * 1.15 if district in ('bantai', 'residential', 'commercial') else 0.75)
            quad(0.0, w, bottom, podium_h, 'ut_res_podium' if district in ('bantai', 'residential') else 'ut_plinth', 0.06)

            # Facade style by district
            if district in ('research', 'kcc', 'medical'):
                # Y74 Sci-Tech Innovation Center: crisp pure-white cantilevered horizontal frame boxes
                # + dense vertical pure-white shading fins over deep royal-blue reflective curtain-wall glass
                is_sci = district in ('research', 'kcc')
                for fl in range(floors):
                    z0 = base + fl * rise
                    if is_sci:
                        glass_m = 'ut_kcc_royal' if (fl + ident) % 3 != 0 else 'ut_curtain'
                    else:
                        glass_m = 'ut_curtain' if (fl + ident) % 2 == 0 else 'ut_curtain_dark'
                    quad(0.4, w - 0.4, z0 + 0.18 * rise, z0 + 0.88 * rise, glass_m, 0.05)
                    # Bold pure-white cantilevered horizontal frame boxes every 2 floors on research/KCC towers
                    if is_sci and (fl % 2 == 1 or fl == floors - 1 or fl == 0):
                        mx, my = (x0 + x1) * 0.5 + nx * 0.52, (y0 + y1) * 0.5 + ny * 0.52
                        b.box((mx, my, z0 + 0.94 * rise), (w + 0.5, 1.05, 0.42 if fl < floors - 1 else 0.72), 'ut_kcc_white', ang)
                    elif b.lod == 0 or fl in (0, floors - 1):
                        mx, my = (x0 + x1) * 0.5 + nx * 0.18, (y0 + y1) * 0.5 + ny * 0.18
                        b.box((mx, my, z0 + 0.92 * rise), (w - 0.3, 0.36, 0.18), 'ut_alu', ang)
                # Dense vertical pure-white shading fins across royal-blue glass
                step = 3.2 if district == 'research' else (4.2 if district == 'kcc' else 4.8)
                nb = max(2, int(w / step))
                fin_mat = 'ut_kcc_white' if is_sci else 'ut_alu'
                for k in range(1, nb):
                    s = w * k / nb
                    px, py = x0 + tx * s + nx * (0.28 if is_sci else 0.10), y0 + ty * s + ny * (0.28 if is_sci else 0.10)
                    b.box((px, py, (base + top) * 0.5), (0.20, 0.46 if is_sci else 0.22, top - base), fin_mat, ang)
                if is_sci:
                    # Corner vertical pure-white frame cheeks closing the cantilevered horizontal boxes
                    for end_s in (0.35, w - 0.35):
                        px, py = x0 + tx * end_s + nx * 0.48, y0 + ty * end_s + ny * 0.48
                        b.box((px, py, (base + top) * 0.5), (0.72, 0.98, top - base + 0.5), 'ut_kcc_white', ang)
            elif district in ('bantai', 'residential'):
                # High-rise residential towers: recessed balconies + vertical accent bands
                nb = max(1, round((w - 1.2) / 5.4))
                dx = (w - 1.2) / nb
                for fl in range(1, floors):
                    z0 = base + fl * rise
                    for k in range(nb):
                        l0 = 0.6 + (k + 0.12) * dx
                        r0 = 0.6 + (k + 0.88) * dx
                        m = 'ut_glass' if (k + fl + ident) % 3 else 'ut_glass_warm'
                        quad(l0, r0, z0 + 0.22 * rise, z0 + 0.82 * rise, m, 0.04)
                    # Continuous balcony slab lip every 2nd floor (or every floor at lod 0)
                    if b.lod == 0 or fl % 2 == 0:
                        mx, my = (x0 + x1) * 0.5 + nx * 0.28, (y0 + y1) * 0.5 + ny * 0.28
                        b.box((mx, my, z0 + 0.12), (w - 0.6, 0.58, 0.20), accent_mat, ang)
                # Vertical tower framing fins
                for end_s in (0.45, w - 0.45):
                    px, py = x0 + tx * end_s + nx * 0.14, y0 + ty * end_s + ny * 0.14
                    b.box((px, py, (base + top) * 0.5), (0.65, 0.34, top - base), accent_mat, ang)
            elif district == 'cisu':
                # TJAD CISU ultra-modern pure-white flat-roofed architecture (Y67/Y68)
                if kind == 'library':
                    # 50%-perforated pure-white aluminum double-skin + recessed glass drum
                    quad(0.2, w - 0.2, base + 0.6, top - 0.8, 'ut_curtain', 0.04)
                    # Horizontal white floor plates & crisp cantilevered white cornice
                    for fl in range(1, floors + 1):
                        z_fl = base + fl * rise
                        mx, my = (x0 + x1) * 0.5 + nx * 0.34, (y0 + y1) * 0.5 + ny * 0.34
                        b.box((mx, my, z_fl), (w + 0.2, 0.72, 0.32 if fl < floors else 0.68), 'ut_cisu_white', ang)
                    # Rhythmic vertical 50%-perforated white aluminum screen fins
                    n_fins = max(2, int(w / 2.2))
                    for k in range(n_fins + 1):
                        s = w * k / n_fins
                        px, py = x0 + tx * s + nx * 0.42, y0 + ty * s + ny * 0.42
                        b.box((px, py, (base + 1.0 + top - 0.5) * 0.5), (0.36, 0.48, top - base - 1.5), 'ut_cisu_perf', ang)
                elif kind == 'gym':
                    # Pure-white folded-plate Comprehensive Gym with diagonal truss glazing
                    quad(0.4, w - 0.4, base + 0.6, top - 1.8, 'ut_curtain_dark', 0.04)
                    # Crisp folded-plate white cantilevered crown band
                    mx, my = (x0 + x1) * 0.5 + nx * 0.55, (y0 + y1) * 0.5 + ny * 0.55
                    b.box((mx, my, top - 0.7), (w + 0.6, 1.25, 2.2), 'ut_cisu_white', ang)
                    # Diagonal white steel diagrid mullions across tall facade glazing
                    nd = max(2, int(w / 8.5))
                    dw = w / nd
                    for k in range(nd):
                        s0, s1 = k * dw, (k + 1) * dw
                        p_bl = (x0 + tx * s0 + nx * 0.26, y0 + ty * s0 + ny * 0.26, base + 0.6)
                        p_tr = (x0 + tx * s1 + nx * 0.26, y0 + ty * s1 + ny * 0.26, top - 1.8)
                        p_tl = (x0 + tx * s0 + nx * 0.26, y0 + ty * s0 + ny * 0.26, top - 1.8)
                        p_br = (x0 + tx * s1 + nx * 0.26, y0 + ty * s1 + ny * 0.26, base + 0.6)
                        b.rod(p_bl, p_tr, 0.16, 'ut_cisu_white', 4)
                        b.rod(p_tl, p_br, 0.16, 'ut_cisu_white', 4)
                elif kind == 'auditorium':
                    # Warm bronze-topped curved Auditorium over recessed pure-white glass colonnade lobby
                    quad(0.3, w - 0.3, base + 0.3, base + rise * 1.35, 'ut_curtain', 0.04)
                    mx, my = (x0 + x1) * 0.5 + nx * 0.45, (y0 + y1) * 0.5 + ny * 0.45
                    b.box((mx, my, base + rise * 1.45), (w + 0.4, 0.95, 0.42), 'ut_cisu_white', ang)
                    b.box((mx, my, top - 0.35), (w + 0.6, 1.15, 1.05), 'ut_cisu_bronze', ang)
                    n_flute = max(2, int(w / 3.4))
                    for k in range(n_flute + 1):
                        s = w * k / n_flute
                        px, py = x0 + tx * s + nx * 0.30, y0 + ty * s + ny * 0.30
                        b.box((px, py, (base + rise * 1.6 + top) * 0.5), (0.34, 0.44, top - base - rise * 1.6), 'ut_cisu_bronze', ang)
                elif kind == 'tower':
                    # Slender 18F pure-white minimalist towers: crisp horizontal white slab fins + dark ribbon bands
                    for fl in range(1, floors):
                        z0 = base + fl * rise
                        quad(0.5, w - 0.5, z0 + 0.22 * rise, z0 + 0.80 * rise, 'ut_curtain_dark' if fl % 3 == 0 else 'ut_glass', 0.04)
                        if b.lod == 0 or fl % 2 == 0:
                            mx, my = (x0 + x1) * 0.5 + nx * 0.28, (y0 + y1) * 0.5 + ny * 0.28
                            b.box((mx, my, z0 + 0.08), (w + 0.1, 0.58, 0.22), 'ut_cisu_white', ang)
                    for end_s in (0.4, w - 0.4):
                        px, py = x0 + tx * end_s + nx * 0.20, y0 + ty * end_s + ny * 0.20
                        b.box((px, py, (base + top) * 0.5), (0.72, 0.42, top - base + 1.8), 'ut_cisu_white', ang)
                else:
                    # Pure-white horizontal slab ribbons + continuous dark glazing + copper accent on shared ring corridor
                    for fl in range(floors):
                        z0 = base + fl * rise
                        quad(0.4, w - 0.4, z0 + 0.22 * rise, z0 + 0.82 * rise, 'ut_curtain' if (fl + ident) % 2 else 'ut_glass', 0.04)
                        if b.lod == 0 or fl in (0, floors - 1):
                            mx, my = (x0 + x1) * 0.5 + nx * 0.30, (y0 + y1) * 0.5 + ny * 0.30
                            slab_m = 'ut_cisu_copper' if (kind == 'corridor' and fl == 0) else 'ut_cisu_white'
                            b.box((mx, my, z0 + 0.94 * rise), (w + 0.15, 0.62, 0.24), slab_m, ang)
                    if kind == 'corridor' and w > 8.0:
                        nb_c = max(2, int(w / 5.5))
                        for k in range(1, nb_c):
                            s = w * k / nb_c
                            px, py = x0 + tx * s + nx * 0.24, y0 + ty * s + ny * 0.24
                            b.box((px, py, (base + top) * 0.5), (0.28, 0.38, top - base), 'ut_cisu_copper', ang)
            elif district == 'ybu':
                # YBU Beaux-Arts classical vertical window bays + cream-white stone pilasters + wide white cornice
                bay_w = 4.2
                nb = max(1, round((w - 1.2) / bay_w))
                dx = (w - 1.2) / nb
                for fl in range(floors):
                    z0 = base + fl * rise
                    for k in range(nb):
                        l0 = 0.6 + (k + 0.20) * dx
                        r0 = 0.6 + (k + 0.80) * dx
                        m = 'ut_glass' if (k + fl + ident) % 4 else 'ut_glass_warm'
                        quad(l0, r0, z0 + 0.20 * rise, z0 + 0.82 * rise, m, 0.04)
                if w > 10.0:
                    for k in range(0, nb + 1, 2):
                        s = 0.6 + k * dx
                        px, py = x0 + tx * s + nx * 0.24, y0 + ty * s + ny * 0.24
                        b.box((px, py, (base + top) * 0.5), (0.48, 0.48, top - base), 'ut_ybu_trim', ang)
                    mx, my = (x0 + x1) * 0.5 + nx * 0.35, (y0 + y1) * 0.5 + ny * 0.35
                    b.box((mx, my, top - 0.28), (w + 0.4, 0.78, 0.52), 'ut_ybu_trim', ang)
            else:
                # Academic / commercial rhythmic bays + cornice
                bay_w = 3.8 if kind == 'dormitory' else 4.6
                nb = max(1, round((w - 1.2) / bay_w))
                dx = (w - 1.2) / nb
                for fl in range(floors):
                    z0 = base + fl * rise
                    for k in range(nb):
                        l0 = 0.6 + (k + 0.16) * dx
                        r0 = 0.6 + (k + 0.84) * dx
                        m = 'ut_glass' if (k + fl + ident) % 4 else 'ut_glass_warm'
                        quad(l0, r0, z0 + 0.24 * rise, z0 + 0.80 * rise, m, 0.04)
                # Commercial street awning
                if district == 'commercial' and w > 10.0:
                    mx, my = (x0 + x1) * 0.5 + nx * 0.95, (y0 + y1) * 0.5 + ny * 0.95
                    b.box((mx, my, base + 3.4), (w - 1.0, 1.9, 0.24), 'ut_comm_awning', ang)

    # Roof treatment
    if pitched and not holes:
        _roof_hipped(b, ring, faces, top, roof_mat, accent_mat)
    else:
        flat_pts = [pt for r in all_rings for pt in r]
        b.mesh([(x, y, top) for x, y in flat_pts], faces, roof_mat)
        if b.lod != 2:
            # Parapet wall around roof edge
            for (x0, y0), (x1, y1) in _edges(ring):
                L = hypot(x1 - x0, y1 - y0)
                if L < 1.0:
                    continue
                b.box(
                    ((x0 + x1) * 0.5, (y0 + y1) * 0.5, top + 0.45),
                    (L, 0.38, 0.90),
                    wall_mat,
                    atan2(y1 - y0, x1 - x0),
                )
            # Rooftop penthouse / mechanical screen / clerestory
            cx = sum(p[0] for p in ring) / len(ring)
            cy = sum(p[1] for p in ring) / len(ring)
            ang = atan2(longest_edge[3] - longest_edge[1], longest_edge[2] - longest_edge[0]) if longest_edge else 0.0
            if district in ('bantai', 'residential'):
                b.box((cx, cy, top + 1.65), (min(12.0, best_len * 0.32), 6.2, 3.3), wall_mat, ang)
                b.box((cx, cy, top + 3.4), (min(12.6, best_len * 0.34), 6.8, 0.28), accent_mat, ang)
            elif district in ('kcc', 'research', 'medical'):
                b.box((cx, cy, top + 1.15), (min(14.0, best_len * 0.28), 7.2, 2.3), 'ut_alu', ang)
                b.box((cx, cy, top + 2.35), (min(12.0, best_len * 0.24), 5.6, 0.45), 'ut_curtain', ang)

    # Landmark rooftop features & entrance canopies
    if b.lod != 2 and longest_edge is not None and best_len > 14.0:
        x0, y0, x1, y1 = longest_edge
        ang = atan2(y1 - y0, x1 - x0)
        nx, ny = (y1 - y0) / best_len, -(x1 - x0) / best_len
        mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        if kind in ('library', 'university', 'research', 'medical'):
            cw = min(10.5, best_len * 0.28)
            can_m = 'ut_cisu_white' if district == 'cisu' else 'ut_alu'
            b.box((mx + nx * 1.9, my + ny * 1.9, base + 4.0), (cw, 3.8, 0.32), can_m, ang)
            for s in (-1.0, 1.0):
                px = mx + nx * 3.3 + s * (cw * 0.42) * cos(ang)
                py = my + ny * 3.3 + s * (cw * 0.42) * sin(ang)
                b.box((px, py, base + 2.0), (0.34, 0.34, 4.0), can_m, ang)
        if ident == 1204448861:
            # CISU TJAD Library: crisp circular glazed central oculus skylight & white ring parapet (NO European dome!)
            cx = sum(p[0] for p in ring) / len(ring)
            cy = sum(p[1] for p in ring) / len(ring)
            b.cylinder((cx, cy, top + 0.55), 11.5, 1.1, 'ut_cisu_white', 18)
            b.cylinder((cx, cy, top + 0.85), 9.6, 0.72, 'ut_curtain', 18)
            b.cylinder((cx, cy, top + 1.25), 10.0, 0.24, 'ut_cisu_white', 18)
        elif ident == 1204448858:
            # CISU Comprehensive Gym: parallel white folded-plate structural roof ribs + glazed skylight strips
            cx = sum(p[0] for p in ring) / len(ring)
            cy = sum(p[1] for p in ring) / len(ring)
            p_g = _local(cx, cy, ang)
            for k in range(-3, 4):
                v_rib = k * 5.2
                b.box(p_g(0.0, v_rib, top + 0.95), (best_len * 0.84, 1.15, 1.35), 'ut_cisu_white', ang)
                if k < 3:
                    b.box(p_g(0.0, v_rib + 2.6, top + 0.55), (best_len * 0.80, 2.8, 0.35), 'ut_curtain', ang)
        elif kind == 'tower' and district == 'cisu':
            # Minimalist pure-white rooftop portal frame crown on the 3 slender 18F CISU towers
            cx = sum(p[0] for p in ring) / len(ring)
            cy = sum(p[1] for p in ring) / len(ring)
            b.box((cx, cy, top + 1.6), (best_len * 0.76, 8.0, 3.2), 'ut_cisu_white', ang)
            b.box((cx, cy, top + 3.3), (best_len * 0.82, 8.8, 0.36), 'ut_cisu_white', ang)


def _draw_station(b, nid, name, x, y, ang, ground):
    """Build Yibin ART (智轨) sleek streamlined silver-white capsule median canopy & glass screen doors (Y67/Y68)."""
    z = ground(x, y)
    p = _local(x, y, ang)

    def box(u, v, h, w, d, t, mat):
        b.box(p(u, v, z + h), (w, d, t), mat, ang)

    # Raised island platform + buried skirt + tactile safety strips
    box(0.0, 0.0, -0.35, 29.0, 4.7, 1.35, 'ut_walk')
    for s in (-1.0, 1.0):
        box(0.0, s * 2.02, 0.34, 28.0, 0.22, 0.04, 'ut_tactile')

    # Streamlined silver-white rounded-pill capsule canopy (26.6 m x 4.8 m, thin aerodynamic rim)
    r_cap = 2.40
    straight = 10.9
    n_arc = 10 if b.lod != 2 else 6
    ring_2d = []
    for k in range(n_arc + 1):
        th = -pi * 0.5 + pi * k / n_arc
        ring_2d.append((straight + r_cap * cos(th), r_cap * sin(th)))
    for k in range(n_arc + 1):
        th = pi * 0.5 + pi * k / n_arc
        ring_2d.append((-straight + r_cap * cos(th), r_cap * sin(th)))
    z_bot, z_mid, z_top = z + 3.82, z + 3.96, z + 4.06
    m_pts = len(ring_2d)
    top_v = [p(u * 0.96, v * 0.92, z_top) for u, v in ring_2d]
    rim_v = [p(u, v, z_mid) for u, v in ring_2d]
    bot_v = [p(u * 0.93, v * 0.86, z_bot) for u, v in ring_2d]
    c_top = p(0.0, 0.0, z_top + 0.09)
    c_bot = p(0.0, 0.0, z_bot - 0.03)
    for i in range(m_pts):
        j = (i + 1) % m_pts
        b.face([rim_v[i], rim_v[j], top_v[j], top_v[i]], 'ut_art_edge')
        b.face([bot_v[i], bot_v[j], rim_v[j], rim_v[i]], 'ut_art_silver')
        b.face([top_v[i], top_v[j], c_top], 'ut_art_silver')
        b.face([bot_v[j], bot_v[i], c_bot], 'ut_art_soffit')

    if b.lod == 2:
        for u in (-8.5, 0.0, 8.5):
            box(u, 0.0, 2.08, 0.24, 0.34, 3.55, 'ut_art_silver')
        return
    # Slim central silver Y-pylons, low translucent glass platform screen doors & passenger benches
    for u in (-9.6, -4.8, 0.0, 4.8, 9.6):
        box(u, 0.0, 2.08, 0.22, 0.32, 3.55, 'ut_art_silver')
        for s in (-1.0, 1.0):
            b.rod(p(u, 0.0, z + 2.95), p(u, s * 2.05, z + 3.82), 0.065, 'ut_art_silver', 5)
    for s in (-1.0, 1.0):
        for u in (-9.0, -4.5, 0.0, 4.5, 9.0):
            box(u, s * 1.92, 0.98, 3.2, 0.06, 1.30, 'ut_art_glass')
            box(u, s * 1.92, 1.66, 3.25, 0.09, 0.07, 'ut_art_silver')
            for ds in (-1.62, 1.62):
                box(u + ds, s * 1.92, 1.00, 0.08, 0.10, 1.35, 'ut_steel')
    for u in (-7.2, -2.4, 2.4, 7.2):
        box(u, 0.0, 0.72, 2.8, 0.90, 0.08, 'ut_art_silver')
    for u in (-12.8, 12.8):
        box(u, 0.0, 1.55, 0.18, 0.68, 2.45, 'ut_art_silver')
        box(u, 0.0, 2.15, 0.22, 0.58, 0.96, 'ut_art_glass')


def _draw_gate(b, gid, label, style, x, y, ang, ground):
    """Build distinct landmark university gates and the expressway toll canopy."""
    z = ground(x, y)
    p = _local(x, y, ang)

    def box(u, v, h, w, d, t, mat):
        b.box(p(u, v, z + h), (w, d, t), mat, ang)

    if style == 'toll':
        # 宜宾大学城收费站 — sweeping 6-lane expressway toll plaza canopy
        box(0.0, 0.0, 6.8, 13.5, 34.0, 1.15, 'ut_alu')
        box(0.0, 0.0, 7.55, 14.0, 34.6, 0.55, 'ut_sign_blue')
        for v in (-14.0, -8.4, -2.8, 2.8, 8.4, 14.0):
            box(0.0, v, 3.1, 1.4, 1.4, 6.6, 'ut_alu')
            box(0.0, v, 0.9, 10.5, 1.6, 2.2, 'ut_walk')
            if b.lod != 2:
                box(0.0, v, 2.4, 3.8, 1.3, 2.5, 'ut_curtain')
        return

    if style == 'cisu':
        # TJAD CISU modern open plaza gateway: twin sleek low pure-white cantilevered blade canopies + central name wall (Y67/Y68)
        for s in (-1.0, 1.0):
            # Flanking slim pure-white blade canopies over pedestrian/vehicle entries
            box(0.0, s * 8.6, 4.55, 5.2, 9.4, 0.32, 'ut_cisu_white')
            box(0.0, s * 8.6, 4.30, 4.6, 8.8, 0.16, 'ut_cisu_copper')
            box(0.0, s * 11.4, 2.15, 3.8, 3.6, 4.6, 'ut_cisu_white')
            if b.lod != 2:
                box(0.0, s * 11.4, 2.15, 3.9, 2.4, 2.8, 'ut_curtain')
                box(0.0, s * 5.2, 2.15, 0.32, 0.32, 4.6, 'ut_steel')
        # Central low horizontal pure-white & warm-copper campus name wall on granite plinth
        box(0.0, 0.0, 0.20, 4.6, 6.4, 0.90, 'ut_walk')
        box(0.0, 0.0, 1.35, 1.1, 5.4, 1.85, 'ut_cisu_white')
        box(0.0, 0.0, 1.48, 1.18, 4.2, 0.48, 'ut_cisu_copper')
    elif style == 'ybu':
        # Yibin University Lingang iconic cream-white 3-arch classical triumphal-arch Main Gate (Y68/Y70)
        # Central tall triumphal arch (h=8.4m) + two lower flanking side arches (h=5.6m) + balustrade parapet & wing walls
        for v, h_p, w_p in ((-11.2, 6.6, 2.0), (-5.2, 9.6, 2.4), (5.2, 9.6, 2.4), (11.2, 6.6, 2.0)):
            box(0.0, v, h_p * 0.5 - 0.3, 3.4, w_p, h_p + 0.6, 'ut_ybu_stone')
            if b.lod != 2:
                box(0.0, v, h_p + 0.15, 3.8, w_p + 0.45, 0.42, 'ut_ybu_trim')
        # Central triumphal entablature, stepped pediment & classical balustrade crown
        box(0.0, 0.0, 8.95, 3.6, 13.0, 1.55, 'ut_ybu_stone')
        box(0.0, 0.0, 9.95, 4.1, 13.8, 0.48, 'ut_ybu_trim')
        box(0.0, 0.0, 10.65, 3.3, 9.2, 0.95, 'ut_ybu_stone')
        box(0.0, 0.0, 11.25, 3.7, 9.8, 0.32, 'ut_ybu_trim')
        # Semicircular central arch spandrels (stepped voussoir blocks forming crisp arch opening)
        for s in (-1.0, 1.0):
            box(0.0, s * 3.5, 7.6, 3.3, 1.5, 1.2, 'ut_ybu_stone')
            box(0.0, s * 2.5, 8.05, 3.3, 1.5, 0.65, 'ut_ybu_stone')
            # Flanking lower side arches
            box(0.0, s * 8.2, 6.05, 3.3, 6.8, 1.15, 'ut_ybu_stone')
            box(0.0, s * 8.2, 6.75, 3.7, 7.2, 0.36, 'ut_ybu_trim')
            # Sweeping low white classical wing walls
            box(0.8, s * 15.2, 1.35, 1.4, 7.2, 3.2, 'ut_ybu_stone')
            box(0.8, s * 15.2, 3.05, 1.8, 7.5, 0.30, 'ut_ybu_trim')
        if b.lod != 2:
            box(0.0, 0.0, 9.0, 3.75, 6.4, 0.68, 'ut_gate_red')
    elif style == 'swu':
        # SWU Y72 opening-day real gate: pale granite horizontal name wall (西南大学宜宾研究院)
        # + purple/yellow double-row shrub beds + single tall silver flagpole flying a red flag
        box(0.0, 0.0, 0.20, 4.2, 16.5, 0.85, 'ut_walk')
        box(0.0, 0.0, 1.55, 1.15, 13.8, 2.35, 'ut_cdut_stone')
        box(0.0, 0.0, 2.78, 1.32, 14.2, 0.22, 'ut_ybu_trim')
        box(0.0, 0.0, 1.65, 1.24, 10.6, 0.58, 'ut_frame')  # dark bronze calligraphy band
        if b.lod != 2:
            # Purple-red & yellow-green double-row shrub beds in front of granite name wall
            box(-1.35, 0.0, 0.55, 0.95, 14.8, 0.65, 'ut_shrub_purple')
            box(-2.15, 0.0, 0.42, 0.78, 15.6, 0.48, 'ut_shrub_gold')
            # Single tall silver flagpole centered behind name wall with red flag
            fx, fy, _ = p(2.4, 0.0, 0.0)
            b.cylinder((fx, fy, z + 6.8), 0.10, 13.6, 'ut_alu', 6, 0.05)
            box(2.4, 1.15, 12.6, 0.08, 2.2, 1.45, 'ut_cdut_vermilion')
    elif style == 'cdut':
        # CDUT Y73 real gate: long rough-hewn pale-white granite monolith stone inscribed in bold vermilion-red
        # calligraphy (成都理工大学) on oval green/purple shrub island + retractable gates + white balustrade fences
        # Central oval shrub island & granite curb
        b.cylinder((x, y, z + 0.12), 4.8, 0.45, 'ut_cdut_stone', 12)
        b.cylinder((x, y, z + 0.36), 4.3, 0.42, 'ut_shrub_green', 12)
        b.cylinder((x, y, z + 0.56), 3.1, 0.36, 'ut_shrub_purple', 12)
        # Long rough-hewn pale-white granite monolith stone (stepped sculpted profile) + vermilion red lettering band
        box(0.0, 0.0, 1.75, 1.55, 11.4, 2.45, 'ut_cdut_stone')
        box(0.0, 0.0, 2.95, 1.35, 9.2, 0.65, 'ut_cdut_stone')
        box(0.0, 0.0, 1.92, 1.66, 8.8, 0.62, 'ut_cdut_vermilion')
        # Flanking retractable stainless gates across twin driveway lanes + classical white stone balustrade fences
        for s in (-1.0, 1.0):
            if b.lod != 2:
                box(0.0, s * 8.4, 0.85, 0.32, 5.6, 1.45, 'ut_alu')
            box(0.0, s * 11.8, 1.75, 1.8, 1.8, 3.8, 'ut_cdut_stone')
            box(0.0, s * 11.8, 3.75, 2.1, 2.1, 0.28, 'ut_ybu_trim')
            box(0.0, s * 16.5, 1.05, 0.58, 8.2, 1.95, 'ut_cdut_stone')
            box(0.0, s * 16.5, 2.08, 0.82, 8.4, 0.24, 'ut_ybu_trim')
    elif style == 'suse':
        # SUSE Y74 real gate: semicircular granite forecourt plaza, circular floral bed & monumental New-Chinese gateway
        b.cylinder(p(-6.5, 0.0, z + 0.04), 14.5, 0.28, 'ut_walk', 16)
        b.cylinder(p(-6.5, 0.0, z + 0.22), 5.8, 0.34, 'ut_shrub_green', 14)
        b.cylinder(p(-6.5, 0.0, z + 0.40), 3.6, 0.30, 'ut_shrub_purple', 12)
        span = 24.0
        box(0.0, 0.0, 7.6, 4.2, span, 1.35, 'ut_suse_red')
        box(0.0, 0.0, 8.55, 5.2, span + 1.8, 0.72, 'ut_suse_slate')
        for v in (-span * 0.44, -span * 0.20, span * 0.20, span * 0.44):
            box(0.0, v, 3.7, 3.4, 1.8, 7.8, 'ut_suse_white')
            box(0.0, v, 1.2, 3.6, 2.0, 2.4, 'ut_suse_red')
    else:
        # Monumental academic gate (Xihua)
        span = 22.0
        box(0.0, 0.0, 7.4, 3.8, span, 1.25, 'ut_gate_stone')
        box(0.0, 0.0, 7.45, 3.96, span * 0.48, 0.72, 'ut_gate_red')
        for v in (-span * 0.44, -span * 0.22, span * 0.22, span * 0.44):
            box(0.0, v, 3.5, 3.2, 1.6, 7.6, 'ut_gate_stone')
        if b.lod != 2:
            for s in (-1.0, 1.0):
                box(0.0, s * (span * 0.56), 1.8, 3.6, 4.2, 3.6, 'ut_acad_wall')


def _draw_intersection(b, jid, x, y, ang, ground):
    """Add crosswalks, traffic light gantries & directional sign gantries at major junctions."""
    z = ground(x, y)
    p = _local(x, y, ang)
    # Zebra crosswalk stripes across 2 opposite approaches
    for s in (-1.0, 1.0):
        for k in range(-3, 4):
            px, py, _ = p(s * 11.5, k * 1.65, 0.0)
            b.box((px, py, ground(px, py) + 0.16), (3.4, 0.58, 0.03), 'ut_stripe', ang)
    if b.lod == 2:
        return
    # Two L-shaped traffic signal gantries
    for s in (-1.0, 1.0):
        bx, by, _ = p(s * 14.0, s * 8.5, 0.0)
        bz = ground(bx, by)
        b.cylinder((bx, by, bz + 3.2), 0.15, 6.8, 'ut_steel', 6, 0.11)
        ax, ay, _ = p(s * 14.0, s * 5.0, 0.0)
        b.box((ax, ay, bz + 6.1), (0.24, 7.2, 0.24), 'ut_steel', ang)
        # Signal head housing with red/amber/green lamps
        hx, hy, _ = p(s * 14.0, s * 3.0, 0.0)
        b.box((hx, hy, bz + 5.75), (0.36, 1.35, 0.48), 'ut_frame', ang)
        for off, smat in ((-0.38, 'ut_sig_red'), (0.0, 'ut_sig_amber'), (0.38, 'ut_sig_green')):
            lx, ly, _ = p(s * 13.8, s * 3.0 + off, 0.0)
            b.box((lx, ly, bz + 5.75), (0.08, 0.24, 0.24), smat, ang)
    # Overhead blue arterial directional gantry
    gx, gy, _ = p(22.0, 0.0, 0.0)
    gz = ground(gx, gy)
    for s in (-1.0, 1.0):
        px, py, _ = p(22.0, s * 7.8, 0.0)
        b.cylinder((px, py, ground(px, py) + 3.6), 0.22, 7.6, 'ut_steel', 6, 0.17)
    b.box((gx, gy, gz + 6.8), (0.32, 16.0, 0.45), 'ut_steel', ang)
    b.box((gx, gy, gz + 6.6), (0.16, 6.8, 2.2), 'ut_sign_blue', ang)


def _draw_grandstand(b, wid, x, y, ang, ground):
    """Build a 7-tier spectator grandstand with cantilevered shade roof and floodlight masts."""
    z = ground(x, y)
    p = _local(x, y, ang)
    for tier in range(7):
        v = -3.8 + tier * 1.25
        h = 0.55 + tier * 0.48
        b.box(p(0.0, v, z + h * 0.5 - 0.5), (62.0, 1.32, h + 1.0), 'ut_acad_wall' if tier % 2 else 'ut_walk', ang)
    b.box(p(0.0, 4.4, z + 2.2), (62.4, 0.65, 5.2), 'ut_plinth', ang)
    if b.lod == 2:
        return
    # Cantilevered grandstand roof canopy
    b.box(p(0.0, 0.8, z + 7.4), (63.2, 10.6, 0.35), 'ut_alu', ang)
    for u in (-26.0, -13.0, 0.0, 13.0, 26.0):
        b.box(p(u, 4.1, z + 5.8), (0.45, 0.55, 3.6), 'ut_steel', ang)
    # Pair of tall stadium floodlight masts
    for u in (-35.0, 35.0):
        fx, fy, _ = p(u, 4.8, 0.0)
        fz = ground(fx, fy)
        b.cylinder((fx, fy, fz + 9.0), 0.24, 18.5, 'ut_steel', 6, 0.13)
        b.box(p(u, 4.6, fz + 18.2), (3.4, 0.45, 1.5), 'ut_frame', ang)


def _draw_pavilion(b, label, kind, x, y, ang, ground, span=None):
    """Build dry-bank octagonal viewing pavilions, bank-to-bank footbridges & CISU minimalist blade clocktower."""
    z = ground(x, y)
    p = _local(x, y, ang)
    if kind == 'clocktower':
        # TJAD CISU slender pure-white minimalist blade clocktower (38 m) with triangular top cutout (Y67/Y68)
        b.box((x, y, z - 0.15), (7.6, 5.2, 1.8), 'ut_walk', ang)
        # Twin parallel pure-white architectural blades flanking a recessed dark glazed stair slot
        for s in (-1.0, 1.0):
            b.box(p(0.0, s * 1.15, z + 16.0), (5.0, 0.72, 32.0), 'ut_cisu_white', ang)
        b.box(p(0.0, 0.0, z + 13.5), (3.4, 1.65, 27.0), 'ut_curtain_dark', ang)
        # Signature upper sculptural triangular cutout frame (two tapering diagonal blades meeting at 38 m apex)
        if b.lod != 2:
            for s in (-1.0, 1.0):
                b.rod(p(-1.9, s * 1.15, z + 31.8), p(0.0, s * 1.15, z + 38.2), 0.48, 'ut_cisu_white', 4)
                b.rod(p(1.9, s * 1.15, z + 31.8), p(0.0, s * 1.15, z + 38.2), 0.48, 'ut_cisu_white', 4)
                # Minimalist circular bronze/dark clock face medallion near upper third
                b.box(p(0.0, s * 1.56, z + 27.0), (2.4, 0.14, 2.4), 'ut_cisu_bronze', ang)
                b.box(p(0.0, s * 1.62, z + 27.0), (2.0, 0.08, 2.0), 'ut_curtain_dark', ang)
            # Slender spire needle
            b.cylinder((x, y, z + 40.2), 0.10, 4.4, 'ut_cisu_white', 6, 0.02)
        else:
            b.box(p(0.0, 0.0, z + 34.5), (3.6, 2.8, 5.2), 'ut_cisu_white', ang)
        return
    if kind == 'zigzag_bridge':
        # CDUT Y73 low wooden zigzag pedestrian bridge (曲桥) anchored solidly bank-to-bank across campus canal
        water_span = float(span) if span is not None else 12.0
        half_w = water_span * 0.5
        total_span = water_span + 6.0
        half_t = total_span * 0.5
        ax, ay, _ = p(-half_w - 3.0, 0.0, 0.0)
        bx, by, _ = p(half_w + 3.0, 0.0, 0.0)
        z0 = max(ground(ax, ay), ground(bx, by), z) + 0.38
        # 3-segment zigzag path vertices in local (u, v): bank -> dogleg +1.8m -> dogleg -1.8m -> bank
        knots = [(-half_t, 0.0), (-half_t * 0.32, 1.85), (half_t * 0.32, -1.85), (half_t, 0.0)]
        for (u0, v0), (u1, v1) in zip(knots, knots[1:]):
            seg_len = hypot(u1 - u0, v1 - v0)
            seg_a = ang + atan2(v1 - v0, u1 - u0)
            um, vm = (u0 + u1) * 0.5, (v0 + v1) * 0.5
            b.box(p(um, vm, z0), (seg_len + 0.65, 2.5, 0.24), 'ut_wood', seg_a)
            if b.lod != 2:
                for side in (-1.12, 1.12):
                    nx_s, ny_s = -sin(seg_a - ang) * side, cos(seg_a - ang) * side
                    b.box(p(um + nx_s, vm + ny_s, z0 + 0.52), (seg_len + 0.2, 0.12, 0.12), 'ut_wood', seg_a)
                    b.box(p(um + nx_s, vm + ny_s, z0 + 0.88), (seg_len + 0.2, 0.14, 0.10), 'ut_wood', seg_a)
        # Buried timber water pilings at zigzag elbows + solid stone bank abutments
        for ku, kv in knots[1:-1]:
            b.box(p(ku, kv, z0), (2.7, 2.7, 0.26), 'ut_wood', ang)
            for ds in (-0.95, 0.95):
                px_p, py_p, _ = p(ku, kv + ds, 0.0)
                b.cylinder((px_p, py_p, z0 - 1.35), 0.16, 2.8, 'ut_tree_bark', 6)
        for s in (-1.0, 1.0):
            b.box(p(s * (half_w + 1.8), 0.0, z0 - 1.2), (3.2, 3.4, 2.7), 'ut_bridge_stone', ang)
        return
    if kind == 'lakeside_villa':
        # KCC / Baisha Lake Y74 white-walled, dark-grey-tiled modern New-Chinese lakeside villa + boulders & weeping willows
        b.box((x, y, z - 0.15), (17.5, 11.5, 1.8), 'ut_bridge_stone', ang)
        b.box((x, y, z + 3.4), (14.5, 8.8, 5.4), 'ut_cisu_white', ang)
        b.box((x, y, z + 3.2), (14.7, 5.6, 3.8), 'ut_curtain', ang)
        # Sweeping dark-grey-tiled overhanging hipped roof
        b.box((x, y, z + 6.35), (16.4, 10.6, 0.42), 'ut_suse_slate', ang)
        b.box((x, y, z + 7.45), (12.2, 7.2, 1.85), 'ut_suse_slate', ang)
        b.box((x, y, z + 8.65), (7.6, 3.2, 0.72), 'ut_suse_slate', ang)
        if b.lod != 2:
            # Natural granite shoreline boulders clustered around terrace edge
            for du, dv, br, bh in ((-9.8, -5.2, 1.45, 1.2), (-7.2, -6.5, 1.15, 0.9), (9.4, -4.8, 1.60, 1.3), (6.8, 6.2, 1.25, 1.0)):
                bx, by, _ = p(du, dv, 0.0)
                bz = ground(bx, by)
                b.cylinder((bx, by, bz + bh * 0.35), br, bh, 'ut_boulder_stone', 7, br * 0.55)
            # Pair of graceful weeping willows overhanging the lakeside terrace
            for du, dv, wh in ((-11.2, 3.2, 7.8), (11.5, -2.5, 8.4)):
                wx, wy, _ = p(du, dv, 0.0)
                wz = ground(wx, wy)
                b.cylinder((wx, wy, wz + wh * 0.28), 0.22, wh * 0.58, 'ut_tree_bark', 6, 0.12)
                # Drooping multi-tier willow foliage canopy
                b.cylinder((wx, wy, wz + wh * 0.72), 3.2, wh * 0.46, 'ut_willow_leaf', 9, 1.4)
                b.cylinder((wx + 1.1, wy - 0.8, wz + wh * 0.58), 2.4, wh * 0.42, 'ut_willow_leaf', 8, 1.1)
                b.cylinder((wx - 0.9, wy + 1.0, wz + wh * 0.62), 2.5, wh * 0.40, 'ut_willow_leaf', 8, 1.2)
        return
    if kind == 'bridge':
        # True bank-to-bank arched pedestrian footbridge with solid stone abutments & approach paths
        water_span = float(span) if span is not None else 20.0
        half_w = water_span * 0.5
        total_span = water_span + 6.4  # extends 3.2 m onto dry bank at BOTH ends
        half_t = total_span * 0.5
        ax, ay, _ = p(-half_w - 3.0, 0.0, 0.0)
        bx, by, _ = p(half_w + 3.0, 0.0, 0.0)
        z_a, z_b = ground(ax, ay), ground(bx, by)
        z0 = max(z_a, z_b, z) + 0.18
        arch_h = min(2.0, max(0.95, water_span * 0.065))
        segs = max(10, int(round(total_span / 2.2)))
        seg_l = total_span / segs
        for i in range(segs):
            um = -half_t + (i + 0.5) * seg_l
            arch = arch_h * max(0.0, 1.0 - (um / half_t) ** 2)
            # Timber deck + stone fascia curb
            b.box(p(um, 0.0, z0 + 0.22 + arch), (seg_l + 0.12, 3.5, 0.34), 'ut_wood', ang)
            b.box(p(um, 0.0, z0 - 0.02 + arch), (seg_l + 0.12, 3.7, 0.22), 'ut_bridge_stone', ang)
            if b.lod != 2:
                for s in (-1.0, 1.0):
                    b.box(p(um, s * 1.66, z0 + 0.88 + arch), (seg_l + 0.06, 0.14, 0.88), 'ut_pav_red', ang)
                    b.box(p(um, s * 1.66, z0 + 1.34 + arch), (seg_l + 0.08, 0.20, 0.10), 'ut_bridge_stone', ang)
                    if i % 2 == 0:
                        b.box(p(um, s * 1.66, z0 + 0.90 + arch), (0.20, 0.22, 1.04), 'ut_bridge_stone', ang)
        # Solid masonry abutments deeply anchored into both banks + stone approach aprons
        for s in (-1.0, 1.0):
            u_abut = s * (half_w + 1.8)
            b.box(p(u_abut, 0.0, z0 - 1.35), (3.4, 4.3, 3.5), 'ut_bridge_stone', ang)
            # Approach path slab tying bridge end cleanly to dry bank terrain
            u_app = s * (half_w + 4.8)
            apx, apy, _ = p(u_app, 0.0, 0.0)
            apz = ground(apx, apy)
            b.box((apx, apy, (apz + z0) * 0.5 - 0.45), (3.8, 3.9, max(1.1, abs(z0 - apz) + 1.1)), 'ut_walk', ang)
        # Intermediate masonry piers on longer spans (> 22 m)
        if water_span > 22.0:
            for s in (-1.0, 1.0):
                up = s * (water_span * 0.24)
                arch_p = arch_h * max(0.0, 1.0 - (up / half_t) ** 2)
                b.box(p(up, 0.0, z0 + arch_p - 1.85), (1.35, 3.9, 3.7), 'ut_bridge_stone', ang)
        return
    # Octagonal Chinese waterside pavilion on deep-seated stone bank terrace
    b.cylinder((x, y, z - 0.35), 5.8, 2.1, 'ut_gate_stone', 8)
    for i in range(8):
        a = ang + i * tau / 8.0
        b.cylinder((x + 4.2 * cos(a), y + 4.2 * sin(a), z + 2.55), 0.18, 3.8, 'ut_pav_red', 6)
    b.cylinder((x, y, z + 4.85), 6.2, 1.15, 'ut_cisu_roof', 8, 3.4)
    if b.lod != 2:
        b.cylinder((x, y, z + 5.95), 3.8, 1.45, 'ut_cisu_roof', 8, 0.25)
        b.cylinder((x, y, z + 6.9), 0.22, 0.65, 'ut_tactile', 6, 0.05)


def _draw_streetlamps(b, lamp_lines, ground):
    """Place staggered metallic avenue streetlights along new University Town arterials."""
    if b.lod == 2:
        return
    for wid, width, coords in lamp_lines:
        dist = 0.0
        for (x0, y0), (x1, y1) in zip(coords, coords[1:]):
            L = hypot(x1 - x0, y1 - y0)
            if L < 1.0:
                continue
            ang = atan2(y1 - y0, x1 - x0)
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            # Every 42 m on alternating sides
            step = 42.0
            k0 = int(dist // step) + 1
            k1 = int((dist + L) // step)
            for k in range(k0, k1 + 1):
                s = k * step - dist
                side = 1.0 if k % 2 == 0 else -1.0
                off = side * (width * 0.5 + 1.35)
                px = x0 + (x1 - x0) * (s / L) + nx * off
                py = y0 + (y1 - y0) * (s / L) + ny * off
                pz = ground(px, py)
                b.cylinder((px, py, pz + 4.2), 0.11, 8.6, 'ut_steel', 5, 0.07)
                ax = px - nx * side * 1.45
                ay = py - ny * side * 1.45
                b.box((ax, ay, pz + 8.55), (0.35, 1.8, 0.16), 'ut_alu', ang)
            dist += L


def _foliage_material():
    """Dedicated Sichuan subtropical broadleaf shader with procedural leaf-grain micro-relief & aerial haze."""
    import bpy
    from lookdev import Graph

    name = 'ut_tree_foliage'
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value = 0.84
    p.inputs['Specular IOR Level'].default_value = 0.14
    g = Graph(nt)
    vc = g.node('VertexColor', -1260, 320)
    vc.layer_name = 'Col'
    # World-space 3D leaf-cluster noise modulates color & micro-bump so crowns read as leafy foliage, never smooth balls
    geom = g.node('NewGeometry', -1540, 80).outputs['Position']
    leaf_n = g.noise(geom, 1.85, 5.0, -1260, 60, '叶片细碎肌理')
    leaf_var = g.remap(leaf_n, 0.25, 0.78, 0.72, 1.24, -1040, 120, '叶簇明暗')
    leaf_col = g.mix(vc.outputs['Color'], leaf_var, 0.65, -840, 260, mode='MULTIPLY', label='叶色调制')
    g.set(p.inputs['Normal'], g.bump(leaf_n, 0.45, 0.35, -780, -120, '叶簇法线'))

    dist = g.node('CameraData', -1120, 580).outputs['View Distance']
    far = g.remap(dist, 2250.0, 4200.0, 0.0, 0.62, -820, 580, '大学城树冠大气散射')
    far.node.interpolation_type = 'SMOOTHERSTEP'
    albedo = g.mix(leaf_col, (0.0, 0.0, 0.0, 1.0), far, -520, 340)
    g.set(p.inputs['Base Color'], albedo)
    # Subtle leaf translucency fill + distance haze emission
    em_col = g.mix(leaf_col, (0.145, 0.232, 0.352, 1.0), far, -520, 120)
    em_str = g.remap(far, 0.0, 1.0, 0.045, 1.0, -360, 80, '树冠透光与雾散')
    g.set(p.inputs['Emission Color'], em_col)
    g.set(p.inputs['Emission Strength'], em_str)
    if hasattr(m, 'cycles'):
        m.cycles.emission_sampling = 'NONE'
    return m


def _ico_template():
    """Unit icosahedron (12 verts, 20 CCW outward tris) for organic irregular crown lobes."""
    t = (1.0 + 5.0 ** 0.5) * 0.5
    raw = np.asarray(
        [
            (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
            (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
            (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
        ],
        dtype='f',
    )
    raw /= np.linalg.norm(raw, axis=1, keepdims=True)
    tris = np.asarray(
        [
            (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
            (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
            (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
            (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
        ],
        dtype='i',
    )
    # Ensure strictly outward CCW winding
    v0, v1, v2 = raw[tris[:, 0]], raw[tris[:, 1]], raw[tris[:, 2]]
    nrm = np.cross(v1 - v0, v2 - v0)
    flip = (nrm * ((v0 + v1 + v2) / 3.0)).sum(axis=1) < 0
    tris[flip] = tris[flip][:, [0, 2, 1]]
    return raw, tris


def _draw_trees(col, trees, ground, lod=0):
    """Vectorized multi-lobe asymmetric branched broadleaf trees (Sichuan subtropical palette)."""
    import bpy

    if not trees:
        return
    rng = np.random.default_rng(288321458)
    xy = np.asarray(trees, dtype='f')
    x, y = xy[:, 0], xy[:, 1]
    z = np.fromiter((ground(float(a), float(c)) for a, c in zip(x, y)), dtype='f', count=len(x))
    n = len(x)
    center = np.column_stack((x, y, z))

    # Species archetype mix: 0=broad camphor (45%), 1=tall ginkgo/laurel (30%), 2=spreading park ficus (25%)
    arch = rng.choice(3, size=n, p=(0.45, 0.30, 0.25))
    h = np.where(
        arch == 1,
        rng.uniform(8.2, 13.4, n),
        np.where(arch == 0, rng.uniform(6.6, 11.4, n), rng.uniform(6.0, 10.2, n)),
    ).astype('f')
    crown_scale = np.where(arch == 1, 0.56, np.where(arch == 0, 0.78, 0.84)).astype('f') * rng.uniform(0.86, 1.16, n).astype('f')
    az0 = rng.uniform(0.0, tau, n).astype('f')
    lean_x = np.cos(az0) * h * rng.uniform(0.01, 0.045, n).astype('f')
    lean_y = np.sin(az0) * h * rng.uniform(0.01, 0.045, n).astype('f')

    # --- A. Bark skeleton: 5-sided tapered trunk + 3 forked scaffold limbs (LOD 0/1) ---
    n_sides = 5
    ang5 = az0[:, None] + np.arange(n_sides, dtype='f')[None, :] * (tau / n_sides)
    r_bot = np.clip(0.026 * h, 0.16, 0.38)[:, None]
    r_top = r_bot * 0.52
    fork_h = (h * rng.uniform(0.34, 0.43, n)).astype('f')
    trunk_bot = np.stack((np.cos(ang5) * r_bot, np.sin(ang5) * r_bot, np.full((n, n_sides), -0.35, 'f')), axis=-1)
    trunk_top = np.stack(
        (
            lean_x[:, None] * 0.5 + np.cos(ang5) * r_top,
            lean_y[:, None] * 0.5 + np.sin(ang5) * r_top,
            np.broadcast_to(fork_h[:, None], (n, n_sides)),
        ),
        axis=-1,
    )
    trunk_tris = []
    for i in range(n_sides):
        j = (i + 1) % n_sides
        trunk_tris.extend(((i, j, n_sides + j), (i, n_sides + j, n_sides + i)))
    trunk_tris = np.asarray(trunk_tris, dtype='i')

    bark_v_list = [trunk_bot, trunk_top]
    bark_f_list = [np.arange(n, dtype='i')[:, None, None] * (2 * n_sides) + trunk_tris[None, :, :]]
    v_per_tree_bark = 2 * n_sides

    # 3 forked scaffold limbs branching from fork_h into the crown lobes
    n_limbs = 3 if lod < 2 else 0
    limb_tips = []
    if n_limbs:
        limb_ang_base = az0 + rng.uniform(0.0, tau, n).astype('f')
        l_sides = 4
        ltri = []
        for i in range(l_sides):
            j = (i + 1) % l_sides
            ltri.extend(((i, j, l_sides + j), (i, l_sides + j, l_sides + i)))
        ltri = np.asarray(ltri, dtype='i')
        for k in range(n_limbs):
            la = limb_ang_base + k * (tau / n_limbs) + rng.uniform(-0.38, 0.38, n).astype('f')
            reach = h * crown_scale * rng.uniform(0.18, 0.28, n).astype('f')
            tip_z = h * rng.uniform(0.60, 0.72, n).astype('f')
            sx = lean_x * 0.5
            sy = lean_y * 0.5
            sz = fork_h - 0.15
            ex = sx + np.cos(la) * reach
            ey = sy + np.sin(la) * reach
            ez = tip_z
            limb_tips.append((ex, ey, ez, la))
            # Build 4-sided tapered limb prism around limb axis
            dx, dy, dz = ex - sx, ey - sy, ez - sz
            L = np.maximum(0.1, np.sqrt(dx * dx + dy * dy + dz * dz))
            ux, uy, uz = dx / L, dy / L, dz / L
            # Side vector perpendicular to (u, Z)
            px, py = -uy, ux
            plen = np.maximum(1e-4, np.hypot(px, py))
            px, py = px / plen, py / plen
            # Second perpendicular q = u x p
            qx, qy, qz = -uz * py, uz * px, ux * py - uy * px
            ang4 = np.arange(l_sides, dtype='f')[None, :] * (tau / l_sides)
            ca4, sa4 = np.cos(ang4), np.sin(ang4)
            rb = (r_top[:, 0] * 0.62)[:, None]
            rt = (r_top[:, 0] * 0.28)[:, None]
            v_start = np.stack(
                (
                    sx[:, None] + (px[:, None] * ca4 + qx[:, None] * sa4) * rb,
                    sy[:, None] + (py[:, None] * ca4 + qy[:, None] * sa4) * rb,
                    sz[:, None] + (qz[:, None] * sa4) * rb,
                ),
                axis=-1,
            )
            v_end = np.stack(
                (
                    ex[:, None] + (px[:, None] * ca4 + qx[:, None] * sa4) * rt,
                    ey[:, None] + (py[:, None] * ca4 + qy[:, None] * sa4) * rt,
                    ez[:, None] + (qz[:, None] * sa4) * rt,
                ),
                axis=-1,
            )
            bark_v_list.extend((v_start, v_end))
            bark_f_list.append(
                np.arange(n, dtype='i')[:, None, None] * (2 * l_sides)
                + ltri[None, :, :]
                + n * v_per_tree_bark
            )
            v_per_tree_bark += 2 * l_sides

    # Pack bark vertices cleanly (each chunk reshaped as (n, chunk_v, 3) -> flattened in chunk order)
    bark_chunks_v = []
    bark_chunks_f = []
    v_cursor = 0
    # Trunk chunk
    tv = np.concatenate((trunk_bot, trunk_top), axis=1) + center[:, None, :]
    bark_chunks_v.append(tv.reshape(-1, 3))
    bark_chunks_f.append((np.arange(n, dtype='i')[:, None, None] * (2 * n_sides) + trunk_tris[None, :, :]).reshape(-1, 3))
    v_cursor += n * 2 * n_sides
    # Limb chunks
    for k in range(n_limbs):
        lv = np.concatenate((bark_v_list[2 + 2 * k], bark_v_list[3 + 2 * k]), axis=1) + center[:, None, :]
        bark_chunks_v.append(lv.reshape(-1, 3))
        bark_chunks_f.append((v_cursor + np.arange(n, dtype='i')[:, None, None] * 8 + ltri[None, :, :]).reshape(-1, 3))
        v_cursor += n * 8

    # --- B. Multi-lobe asymmetric organic foliage crown (5-7 ragged overlapping foliage clusters) ---
    ico_v, ico_f = _ico_template()  # (12, 3), (20, 3)
    n_lobes = 7 if lod == 0 else (5 if lod == 1 else 3)

    # 5 realistic Sichuan subtropical broadleaf tones (rich natural forest greens matching CDTU camphor/ginkgo)
    palette = np.asarray(
        [
            (0.024, 0.062, 0.018),  # deep camphor laurel green
            (0.044, 0.088, 0.024),  # warm Sichuan olive-green
            (0.068, 0.112, 0.028),  # sunlit spring yellow-green
            (0.030, 0.074, 0.022),  # mid-forest evergreen
            (0.055, 0.090, 0.034),  # muted sage-olive
        ],
        dtype='f',
    )
    tree_tint = palette[rng.choice(len(palette), size=n, p=(0.30, 0.24, 0.14, 0.20, 0.12))]
    # Subtle per-tree hue/value variation
    tree_tint = np.clip(tree_tint * rng.uniform(0.84, 1.18, (n, 1)).astype('f'), 0.012, 0.28)

    foliage_chunks_v = []
    foliage_chunks_f = []
    foliage_chunks_c = []

    for l_idx in range(n_lobes):
        if l_idx == 0:
            # Central upper crown peak
            ox = lean_x + rng.uniform(-0.06, 0.06, n).astype('f') * h
            oy = lean_y + rng.uniform(-0.06, 0.06, n).astype('f') * h
            oz = h * rng.uniform(0.77, 0.85, n).astype('f')
            rx = h * crown_scale * rng.uniform(0.20, 0.26, n).astype('f')
            ry = rx * rng.uniform(0.82, 1.18, n).astype('f')
            rz = h * rng.uniform(0.16, 0.21, n).astype('f')
        else:
            # Surrounding asymmetric ragged foliage sub-clusters at varying heights
            la = az0 + (l_idx - 1) * (tau / max(1, n_lobes - 1)) + rng.uniform(-0.55, 0.55, n).astype('f')
            tier = 1.0 if l_idx % 2 else 0.72
            rad_off = h * crown_scale * rng.uniform(0.15, 0.29, n).astype('f') * tier
            ox = lean_x * 0.7 + np.cos(la) * rad_off
            oy = lean_y * 0.7 + np.sin(la) * rad_off
            oz = h * (rng.uniform(0.50, 0.68, n) if l_idx % 2 else rng.uniform(0.66, 0.80, n)).astype('f')
            rx = h * crown_scale * rng.uniform(0.15, 0.23, n).astype('f')
            ry = rx * rng.uniform(0.78, 1.24, n).astype('f')
            rz = h * rng.uniform(0.13, 0.19, n).astype('f')

        # Random lobe rotation around Z + strong crinkly radial irregularity per vertex (breaks up balloon look!)
        rot = rng.uniform(0.0, tau, n).astype('f')
        cr, sr = np.cos(rot)[:, None], np.sin(rot)[:, None]
        jitter = rng.uniform(0.66, 1.34, (n, 12)).astype('f')
        lx = ico_v[None, :, 0] * rx[:, None] * jitter
        ly = ico_v[None, :, 1] * ry[:, None] * jitter
        lz = ico_v[None, :, 2] * rz[:, None] * jitter
        wx = ox[:, None] + lx * cr - ly * sr
        wy = oy[:, None] + lx * sr + ly * cr
        wz = oz[:, None] + lz
        lobe_v = np.stack((wx, wy, wz), axis=-1) + center[:, None, :]

        # Volumetric crown AO + sunlit top shading + per-lobe color shift
        lobe_shift = rng.uniform(0.84, 1.18, (n, 1, 1)).astype('f')
        v_shade = (0.48 + 0.74 * np.clip((ico_v[None, :, 2] + 1.0) * 0.5, 0.0, 1.0))[:, :, None]
        top_boost = 1.10 if l_idx == 0 else (1.02 if l_idx % 2 == 0 else 0.90)
        rgb = np.clip(tree_tint[:, None, :] * lobe_shift * v_shade * top_boost, 0.008, 0.55)
        rgba = np.concatenate((rgb, np.ones((n, 12, 1), dtype='f')), axis=-1)

        foliage_chunks_v.append(lobe_v.reshape(-1, 3))
        foliage_chunks_c.append(rgba.reshape(-1, 4))
        foliage_chunks_f.append((v_cursor + np.arange(n, dtype='i')[:, None, None] * 12 + ico_f[None, :, :]).reshape(-1, 3))
        v_cursor += n * 12

    all_bark_v = np.concatenate(bark_chunks_v, axis=0)
    all_bark_f = np.concatenate(bark_chunks_f, axis=0)
    all_fol_v = np.concatenate(foliage_chunks_v, axis=0)
    all_fol_f = np.concatenate(foliage_chunks_f, axis=0)
    all_fol_c = np.concatenate(foliage_chunks_c, axis=0)

    verts = np.ascontiguousarray(np.concatenate((all_bark_v, all_fol_v), axis=0), dtype='f')
    faces = np.ascontiguousarray(np.concatenate((all_bark_f, all_fol_f), axis=0), dtype='i')
    n_bark_f = len(all_bark_f)
    mat_idx = np.zeros(len(faces), dtype='i')
    mat_idx[n_bark_f:] = 1

    bark_c = np.tile(np.asarray((0.12, 0.09, 0.06, 1.0), dtype='f'), (len(all_bark_v), 1))
    colors = np.ascontiguousarray(np.concatenate((bark_c, all_fol_c), axis=0), dtype='f')

    mesh = bpy.data.meshes.new('大学城 · 校园与公园林木')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co', verts.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(0, faces.size, 3, dtype='i'))
    smooth_flags = np.zeros(len(faces), dtype=bool)
    smooth_flags[:n_bark_f] = True  # smooth trunks/limbs; crisp leafy facets on foliage clusters!
    mesh.polygons.foreach_set('use_smooth', smooth_flags)
    mesh.polygons.foreach_set('material_index', mat_idx)

    bark_mat = bpy.data.materials.get('ut_tree_bark')
    fol_mat = _foliage_material()
    if bark_mat:
        mesh.materials.append(bark_mat)
    mesh.materials.append(fol_mat)
    mesh.update(calc_edges=True)
    col_attr = mesh.color_attributes.new(name='Col', type='BYTE_COLOR', domain='POINT')
    col_attr.data.foreach_set('color', colors.ravel())

    obj = bpy.data.objects.new('大学城 · 校园与公园林木', mesh)
    col.objects.link(obj)
    obj['source'] = 'Yibin University Town multi-lobe broadleaf campus & avenue trees'
    obj['stand_count'] = n


def _draw_horizon_skirt(col, lod):
    """Seamless misty distant foothill skirt beyond ±3000 m so aerial horizons never clip abruptly."""
    import bpy
    from lookdev import Graph

    if lod == 2:
        return
    terrain = bpy.data.objects.get('宜宾 · 远山与地形 GLO-30')
    if terrain is None:
        return
    m_t = terrain.data
    n_side = int(round(len(m_t.vertices) ** 0.5))
    if n_side * n_side != len(m_t.vertices):
        return
    pts = np.empty((len(m_t.vertices), 3), 'f')
    m_t.vertices.foreach_get('co', pts.ravel())
    grid = pts.reshape(n_side, n_side, 3)

    # Extract closed CCW perimeter ring around ±3000 m (sampled every 3rd vertex on 601 grid -> 200/side)
    step = max(1, (n_side - 1) // 200)
    south = grid[0, 0:n_side - 1:step]
    east = grid[0:n_side - 1:step, -1]
    north = grid[-1, n_side - 1:0:-step]
    west = grid[n_side - 1:0:-step, 0]
    edge = np.concatenate((south, east, north, west), axis=0)  # (M, 3)
    m_cnt = len(edge)

    ex, ey, ez = edge[:, 0], edge[:, 1], edge[:, 2]
    rad = np.hypot(ex, ey)
    ux, uy = ex / rad, ey / rad
    ang = np.arctan2(ey, ex)

    # 6 concentric outward rings extending 2600 m past the ±3000 m DEM border with rolling Sichuan hills
    # that dissolve smoothly into the sky via radial alpha fade (no flat ocean edge!)
    dists = np.asarray((0.0, 240.0, 620.0, 1180.0, 1850.0, 2600.0), dtype='f')
    rings = []
    for k, dr in enumerate(dists):
        rx = ex + ux * dr
        ry = ey + uy * dr
        if k == 0:
            rz = ez - 0.12
        else:
            t = dr / dists[-1]
            # Layered Sichuan foothill silhouettes gently undulating before fading into mist
            hills = (
                42.0 * np.sin(5.0 * ang + 0.9) * np.sin(t * pi)
                + 28.0 * np.cos(11.0 * ang - 1.4) * np.sin(t * pi)
                + 16.0 * np.sin(19.0 * ang + 0.3) * (1.0 - 0.4 * t)
            )
            ridge_z = np.maximum(-8.0, 18.0 + hills)
            blend = t * t * (3.0 - 2.0 * t)
            rz = ez * (1.0 - blend) + ridge_z * blend
        rings.append(np.column_stack((rx, ry, rz)))

    verts = np.ascontiguousarray(np.concatenate(rings, axis=0), dtype='f')
    faces = []
    for r_i in range(len(dists) - 1):
        base0 = r_i * m_cnt
        base1 = (r_i + 1) * m_cnt
        for i in range(m_cnt):
            j = (i + 1) % m_cnt
            faces.append((base0 + i, base1 + i, base1 + j))
            faces.append((base0 + i, base1 + j, base0 + j))
    faces = np.ascontiguousarray(faces, dtype='i')
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    if np.cross(v1 - v0, v2 - v0)[:, 2].mean() < 0:
        faces = faces[:, [0, 2, 1]]

    # Per-vertex fade attribute: 0.0 at ±3000 m seam -> 1.0 at outer edge (drives seamless dissolve into sky)
    fade_vals = np.repeat(
        np.asarray((0.0, 0.08, 0.28, 0.58, 0.86, 1.0), dtype='f'),
        m_cnt,
    )
    fade_col = np.column_stack((fade_vals, fade_vals, fade_vals, np.ones_like(fade_vals)))

    mat_name = 'ut_horizon_skirt'
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        p = nt.nodes.get('Principled BSDF')
        out = nt.nodes.get('Material Output')
        p.inputs['Roughness'].default_value = 0.94
        p.inputs['Specular IOR Level'].default_value = 0.04
        g = Graph(nt)
        vc = g.node('VertexColor', -1080, 240)
        vc.layer_name = 'Fade'
        dist_node = g.node('CameraData', -1080, 560).outputs['View Distance']
        far = g.remap(dist_node, 1900.0, 4600.0, 0.15, 0.88, -820, 560, '远景山丘雾散')
        far.node.interpolation_type = 'SMOOTHERSTEP'
        base_col = (0.055, 0.095, 0.052, 1.0)
        g.set(p.inputs['Base Color'], g.mix(base_col, (0.0, 0.0, 0.0, 1.0), far, -520, 520))
        g.set(p.inputs['Emission Strength'], far)
        g.set(p.inputs['Emission Color'], (0.34, 0.42, 0.52, 1.0))
        # Dissolve outer skirt smoothly into real Cycles sky so zero hard line appears!
        transp = nt.nodes.new('ShaderNodeBsdfTransparent')
        transp.location = (0, -140)
        mix_sh = nt.nodes.new('ShaderNodeMixShader')
        mix_sh.location = (320, 120)
        nt.links.new(vc.outputs['Color'], mix_sh.inputs['Fac'])
        nt.links.new(p.outputs['BSDF'], mix_sh.inputs[1])
        nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
        if hasattr(mat, 'cycles'):
            mat.cycles.emission_sampling = 'NONE'

    mesh = bpy.data.meshes.new('大学城 · 远景丘陵地平线裙边')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co', verts.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(0, faces.size, 3, dtype='i'))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    mesh.materials.append(mat)
    mesh.update(calc_edges=True)
    fa = mesh.color_attributes.new(name='Fade', type='BYTE_COLOR', domain='POINT')
    fa.data.foreach_set('color', np.ascontiguousarray(fade_col, dtype='f').ravel())
    obj = bpy.data.objects.new('大学城 · 远景丘陵地平线裙边', mesh)
    col.objects.link(obj)
    obj['source'] = 'Yibin University Town peripheral atmospheric horizon skirt'


def build(plan, col, lod, ground):
    """Build the complete Yibin University Town & Science Innovation City."""
    from campuskit import Kit

    d = _model()
    if not d:
        return

    # 1. Roads, water bodies, footpaths & sports complexes
    b = Kit('大学城 · 外延路网水系与运动场', col, lod=lod, uv=False)
    _palette(b)
    _surface_mesh(b, *d['road'], 'ut_asphalt', ground, 0.145)
    _surface_mesh(b, *d['water'], 'ut_water', ground, 0.055)
    if lod != 2:
        _surface_mesh(b, *d['path'], 'ut_walk', ground, 0.175)
    field_meshes = d.get('field_meshes', {})
    for ident, sport, district, ring, faces in d['fields']:
        _draw_field(b, ident, sport, ring, faces, ground, field_meshes.get(str(ident)))
    # Atelier FCJZ Xihua Phase II sky-blue running track overlay (1280162885, sits cleanly above sw_track at +0.136 m)
    xbt = d.get('xihua_blue_track')
    if xbt and xbt.get('mesh') and xbt['mesh'][1]:
        gv, gf = xbt['mesh']
        ring = xbt['ring']
        b.mesh([(x, y, ground(x, y) + 0.136) for x, y in gv], gf, 'ut_track_blue')
        cx = sum(pt[0] for pt in ring) / len(ring)
        cy = sum(pt[1] for pt in ring) / len(ring)
        inner_v = [
            (cx + (x - cx) * 0.78, cy + (y - cy) * 0.78, ground(cx + (x - cx) * 0.78, cy + (y - cy) * 0.78) + 0.160)
            for x, y in gv
        ]
        b.mesh(inner_v, gf, 'ut_turf')
        if lod != 2:
            for frac in (0.78, 0.89, 0.98):
                inner = [(cx + (x - cx) * frac, cy + (y - cy) * frac) for x, y in ring]
                for (x0, y0), (x1, y1) in _edges(inner):
                    L = hypot(x1 - x0, y1 - y0)
                    if L < 0.5:
                        continue
                    nx, ny = -(y1 - y0) / L * 0.14, (x1 - x0) / L * 0.14
                    b.face(
                        [
                            (x0 - nx, y0 - ny, ground(x0 - nx, y0 - ny) + 0.144),
                            (x1 - nx, y1 - ny, ground(x1 - nx, y1 - ny) + 0.144),
                            (x1 + nx, y1 + ny, ground(x1 + nx, y1 + ny) + 0.144),
                            (x0 + nx, y0 + ny, ground(x0 + nx, y0 + ny) + 0.144),
                        ],
                        'ut_stripe',
                    )
    obj = b.flush()
    if obj:
        obj['source'] = d['osm']

    # 2. All 181 University Town & Science Innovation City buildings
    b = Kit('大学城 · 成都外国语与科创城建筑群', col, lod=lod, uv=False)
    for ident, district, kind, floors, ring, faces, holes in d['blocks']:
        _draw_building(b, ident, district, kind, floors, ring, faces, holes, ground)
    obj = b.flush()
    if obj:
        obj['source'] = d['osm']
        obj['building_count'] = len(d['blocks'])

    # 3. ART/Bus stations, landmark university gates, intersections, grandstands, pavilions & lamps
    b = Kit('大学城 · 智轨站台 校门 看台 与 街景', col, lod=lod, uv=False)
    for st in d['stations']:
        _draw_station(b, *st, ground)
    for gt in d['gates']:
        _draw_gate(b, *gt, ground)
    for jn in d['intersections']:
        _draw_intersection(b, *jn, ground)
    for gs in d['grandstands']:
        _draw_grandstand(b, *gs, ground)
    for pv in d['pavilions']:
        label, kind, px, py, pang, *rest = pv
        _draw_pavilion(b, label, kind, px, py, pang, ground, rest[0] if rest else None)
    _draw_streetlamps(b, d['lamp_lines'], ground)
    obj = b.flush()
    if obj:
        obj['source'] = d['osm']

    # 4. Terrain cover softening, multi-lobe trees & misty horizon skirt (LOD 0/1)
    if lod != 2:
        _soften_terrain_cover(d.get('soften_boxes', ()))
        _apply_air()
        _draw_trees(col, d['trees'], ground, lod)
        _draw_horizon_skirt(col, lod)
