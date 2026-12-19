"""Pidu Campus terrain, water, surrounding Pidu district context, and main axis features.

Matches tools/build.py contract for --campus pidu:
  - surfaces(plan, col, lod)  triangulated campus layers, markings, Jiuzhou Lake bridges, pavilion & riprap
  - city(plan, col, lod)      georeferenced surrounding district, land cover and woodland
  - axis(plan, col, lod)      Zhongxin Ave ceremonial reflecting canal, fountain, waving 3D flags & plinths
"""

from math import atan2, cos, hypot, pi, radians, sin, tau
from pathlib import Path
from random import Random
import json

from campuskit import Kit, material

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / "data" / "pidu" / "context.json"


def _local_to_world(origin, yaw_deg, u, v, z=0.0):
    c, s = cos(radians(yaw_deg)), sin(radians(yaw_deg))
    return (origin[0] + c * u - s * v, origin[1] + s * u + c * v, z)


# =============================================================================
# Pure-Python CCW Ear-Clipping Polygon Triangulation (zero external dependencies)
# =============================================================================

def _signed_area2(ring):
    n = len(ring)
    return sum(ring[i][0] * ring[(i + 1) % n][1] - ring[(i + 1) % n][0] * ring[i][1] for i in range(n))


def _clean_ring(ring):
    """Deduplicate consecutive/collinear points and guarantee CCW winding."""
    pts = []
    for p in ring:
        x, y = float(p[0]), float(p[1])
        if not pts or hypot(x - pts[-1][0], y - pts[-1][1]) > 1e-4:
            pts.append((x, y))
    if len(pts) >= 2 and hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-4:
        pts.pop()
    if len(pts) < 3:
        return []
    if _signed_area2(pts) < 0.0:
        pts.reverse()
    # Strip collinear/spike vertices iteratively
    changed = True
    while changed and len(pts) >= 3:
        changed = False
        out = []
        n = len(pts)
        for i in range(n):
            ax, ay = pts[(i - 1) % n]
            bx, by = pts[i]
            cx, cy = pts[(i + 1) % n]
            cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
            if abs(cross) < 1e-6:
                changed = True
                continue
            out.append((bx, by))
        pts = out
    return pts if len(pts) >= 3 and _signed_area2(pts) > 1e-4 else []


def _point_in_tri(px, py, ax, ay, bx, by, cx, cy):
    """True if (px, py) lies inside or on boundary of CCW triangle (a, b, c)."""
    c1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    if c1 < -1e-9:
        return False
    c2 = (cx - bx) * (py - by) - (cy - by) * (px - bx)
    if c2 < -1e-9:
        return False
    c3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx)
    return c3 >= -1e-9


def _triangulate_ring(ring):
    """Triangulate an arbitrary simple (convex or concave) 2D polygon into CCW triangles.

    Returns (clean_pts, tris) where every triangle (i, j, k) has strictly positive CCW area.
    """
    pts = _clean_ring(ring)
    n = len(pts)
    if n < 3:
        return [], []
    if n == 3:
        return pts, [(0, 1, 2)]

    idx = list(range(n))
    tris = []
    guard = n * n + 8

    while len(idx) > 3 and guard > 0:
        guard -= 1
        m = len(idx)
        clipped = False
        best_ear = None
        best_score = -1.0

        for k in range(m):
            i_prev = idx[(k - 1) % m]
            i_curr = idx[k]
            i_next = idx[(k + 1) % m]
            ax, ay = pts[i_prev]
            bx, by = pts[i_curr]
            cx, cy = pts[i_next]
            cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if cross <= 1e-7:
                continue  # reflex or degenerate vertex

            # Reject if any other remaining vertex lies inside or on triangle
            empty = True
            for j in idx:
                if j == i_prev or j == i_curr or j == i_next:
                    continue
                px, py = pts[j]
                if _point_in_tri(px, py, ax, ay, bx, by, cx, cy):
                    empty = False
                    break
            if not empty:
                continue

            # Prefer well-shaped triangles (area / perimeter^2) to avoid slivers
            ab = hypot(bx - ax, by - ay)
            bc = hypot(cx - bx, cy - by)
            ca = hypot(ax - cx, ay - cy)
            perim = ab + bc + ca
            score = cross / max(1e-9, perim * perim)
            if score > best_score:
                best_score = score
                best_ear = (k, i_prev, i_curr, i_next)

        if best_ear is not None:
            k, i_prev, i_curr, i_next = best_ear
            tris.append((i_prev, i_curr, i_next))
            idx.pop(k)
            clipped = True
            continue

        # Fallback for nearly-degenerate OSM self-touching vertex: clip smallest positive ear ignoring boundary touch
        for k in range(m):
            i_prev = idx[(k - 1) % m]
            i_curr = idx[k]
            i_next = idx[(k + 1) % m]
            ax, ay = pts[i_prev]
            bx, by = pts[i_curr]
            cx, cy = pts[i_next]
            cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if cross > 1e-7:
                tris.append((i_prev, i_curr, i_next))
                idx.pop(k)
                clipped = True
                break
        if not clipped:
            break

    if len(idx) == 3:
        i0, i1, i2 = idx
        ax, ay = pts[i0]
        bx, by = pts[i1]
        cx, cy = pts[i2]
        if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 1e-7:
            tris.append((i0, i1, i2))

    return pts, tris


def _point_in_ring(px, py, pts):
    """Ray-casting point-in-polygon test."""
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _min_dist_to_edges(px, py, pts):
    best = 1e9
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        d = hypot(px - (ax + t * dx), py - (ay + t * dy))
        if d < best:
            best = d
    return best


def _best_roof_anchor(pts, tris):
    """Return (cx, cy, clearance) of a guaranteed-interior point with maximum edge clearance."""
    best = None
    # Check polygon centroid plus centroids of top largest triangles
    n = len(pts)
    cands = [(sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)]
    sized = []
    for i0, i1, i2 in tris:
        ax, ay = pts[i0]
        bx, by = pts[i1]
        cx, cy = pts[i2]
        area = 0.5 * ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax))
        sized.append((area, (ax + bx + cx) / 3.0, (ay + by + cy) / 3.0))
    sized.sort(reverse=True)
    for _, tx, ty in sized[:6]:
        cands.append((tx, ty))
    for px, py in cands:
        if not _point_in_ring(px, py, pts):
            continue
        clr = _min_dist_to_edges(px, py, pts)
        if best is None or clr > best[2]:
            best = (px, py, clr)
    return best


# =============================================================================
# Campus Ground Layers, Bridges, Pavilion & Shoreline Riprap
# =============================================================================

def _paving_uv(b, origin, yaw, first=0):
    """Run the joints in the paving scan parallel to the ceremonial walk."""
    c, s = cos(radians(yaw)), sin(radians(yaw))
    for fi in range(first, len(b.f)):
        if len({b.v[i][2] for i in b.f[fi]}) != 1:
            continue
        coords = []
        for i in b.f[fi]:
            x, y, _ = b.v[i]
            dx, dy = x-origin[0], y-origin[1]
            coords.append((c*dx+s*dy, c*dy-s*dx))
        b.print_uv[fi] = coords


def _surface_layer(item, col, lod, frame=None):
    b = Kit(item["label"], col, lod=lod)
    z = item["z"]
    vertices = [(x, y, z) for x, y in item["v"]]
    b.mesh(vertices, item["f"], item["mat"])
    if frame and lod < 2 and item['mat'] == 'paving':
        _paving_uv(b, *frame)
    bottom = item.get("bottom")
    if bottom is not None:
        for ring in item.get("rings", ()):
            for i, j in zip(ring, ring[1:]):
                if i != j:
                    b.face(
                        [
                            (*item["v"][i], bottom),
                            (*item["v"][j], bottom),
                            vertices[j],
                            vertices[i],
                        ],
                        item["mat"],
                    )
    return b.flush()


def _jade_belt_bridge(b, pts, width=4.6, deck_z=0.35, arch_rise=1.25, road_bridge=False):
    """玉带桥 (P12, P14): curved multi-arch stone bridge with white carved balustrades.

    When road_bridge=True (br 0 Yudai Bridge), builds the real 2-lane asphalt carriageway with
    white dashed centerline, raised stone sidewalks, multi-span semicircular arches & wooded island!
    """
    if len(pts) < 2:
        return
    segs = max(18, len(pts) * 4) if b.lod < 2 else max(10, len(pts) * 2)
    cum = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cum.append(cum[-1] + hypot(x1 - x0, y1 - y0))
    total = cum[-1]
    if total < 2.0:
        return

    def sample(s):
        for i in range(len(cum) - 1):
            if cum[i + 1] >= s or i == len(cum) - 2:
                t = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
                ln = max(1e-6, hypot(dx, dy))
                return x, y, -dy / ln, dx / ln
        return pts[-1][0], pts[-1][1], 0.0, 1.0

    half = width * 0.5
    samples = []
    for k in range(segs + 1):
        u = k / segs
        x, y, nx, ny = sample(u * total)
        z = deck_z + arch_rise * sin(pi * u)
        samples.append((x, y, z, nx, ny))

    for k in range(segs):
        x0, y0, z0, nx0, ny0 = samples[k]
        x1, y1, z1, nx1, ny1 = samples[k + 1]
        tl0, tr0 = (x0 - nx0 * half, y0 - ny0 * half, z0), (x0 + nx0 * half, y0 + ny0 * half, z0)
        tl1, tr1 = (x1 - nx1 * half, y1 - ny1 * half, z1), (x1 + nx1 * half, y1 + ny1 * half, z1)
        slab_t = 0.52 if road_bridge else 0.36
        bl0, br0 = (tl0[0], tl0[1], z0 - slab_t), (tr0[0], tr0[1], z0 - slab_t)
        bl1, br1 = (tl1[0], tl1[1], z1 - slab_t), (tr1[0], tr1[1], z1 - slab_t)
        b.mesh(
            [tl0, tr0, tr1, tl1, bl0, br0, br1, bl1],
            [(0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5)],
            "stone",
        )
        if road_bridge:
            # 2-lane dark asphalt carriageway inset between raised stone sidewalks (strict CCW +Z upward!)
            rw = half - 1.35
            al0, ar0 = (x0 - nx0 * rw, y0 - ny0 * rw, z0 + 0.015), (x0 + nx0 * rw, y0 + ny0 * rw, z0 + 0.015)
            al1, ar1 = (x1 - nx1 * rw, y1 - ny1 * rw, z1 + 0.015), (x1 + nx1 * rw, y1 + ny1 * rw, z1 + 0.015)
            b.face([al0, al1, ar1, ar0], "asphalt")
            if k % 2 == 0:
                cl0, cr0 = (x0 - nx0 * 0.07, y0 - ny0 * 0.07, z0 + 0.025), (x0 + nx0 * 0.07, y0 + ny0 * 0.07, z0 + 0.025)
                cl1, cr1 = (x1 - nx1 * 0.07, y1 - ny1 * 0.07, z1 + 0.025), (x1 + nx1 * 0.07, y1 + ny1 * 0.07, z1 + 0.025)
                b.face([cl0, cl1, cr1, cr0], "roadpaint")
            # Raised stone pedestrian sidewalks on both flanks (strict CCW +Z upward!)
            for sgn in (-1, 1):
                sw0 = sgn * (rw + 0.06)
                sw1 = sgn * (half - 0.08)
                p_a0, p_b0 = (x0 + nx0 * sw0, y0 + ny0 * sw0, z0 + 0.14), (x0 + nx0 * sw1, y0 + ny0 * sw1, z0 + 0.14)
                p_a1, p_b1 = (x1 + nx1 * sw0, y1 + ny1 * sw0, z1 + 0.14), (x1 + nx1 * sw1, y1 + ny1 * sw1, z1 + 0.14)
                quad = [p_a0, p_a1, p_b1, p_b0] if sgn > 0 else [p_b0, p_b1, p_a1, p_a0]
                b.face(quad, "paving")
        # Chinese carved white stone balustrades & lotus-cap posts on both edges (P14)
        z_off = 0.14 if road_bridge else 0.0
        for sign in (-1, 1):
            p0 = (x0 + sign * nx0 * (half - 0.16), y0 + sign * ny0 * (half - 0.16), z0 + z_off)
            p1 = (x1 + sign * nx1 * (half - 0.16), y1 + sign * ny1 * (half - 0.16), z1 + z_off)
            b.rod((p0[0], p0[1], p0[2] + 0.96), (p1[0], p1[1], p1[2] + 0.96), 0.072, "white", n=6)
            b.rod((p0[0], p0[1], p0[2] + 0.50), (p1[0], p1[1], p1[2] + 0.50), 0.045, "pd_stone", n=5)
            b.rod((p0[0], p0[1], p0[2] + 0.16), (p1[0], p1[1], p1[2] + 0.16), 0.060, "white", n=6)
            b.cylinder((p0[0], p0[1], p0[2] + 0.54), 0.092, 1.08, "white", n=6)
            if b.lod < 2:
                b.sphere((p0[0], p0[1], p0[2] + 1.14), (0.10, 0.10, 0.13), "white", n=6, rings=3)
    # Multi-span stone bridge piers & arched masonry spandrels descending into lake bed
    pier_fracs = (0.16, 0.33, 0.50, 0.67, 0.84) if road_bridge else (0.22, 0.50, 0.78)
    for frac in pier_fracs:
        x, y, nx, ny = sample(frac * total)
        z = deck_z + arch_rise * sin(pi * frac) - (0.48 if road_bridge else 0.32)
        b.box((x, y, (z - 2.6) * 0.5), (1.35 if road_bridge else 0.9, width - 0.35, z + 2.6), "pd_plinth", rot=atan2(ny, nx) - pi * 0.5)
    # Wooded central lake island spanned directly by Yudai Bridge (br 0, P12!)
    if road_bridge:
        ix, iy, nx, ny = sample(0.50 * total)
        # Lush elliptical stone-banked green islet rising cleanly out of Jiuzhou Lake under Yudai Bridge
        b.cylinder((ix, iy, -1.60), 11.2, 2.55, "sandstone", n=18, r2=10.2)
        b.cylinder((ix, iy, -0.25), 9.6, 0.42, "grass", n=18, r2=7.2)


def _memorial_boardwalk(b, origin, yaw):
    """Z-shaped white-balustrade boardwalk on round concrete pilings standing in Jiuzhou Lake (P09/P11)."""
    # Local coordinates right in front of Chen Yi Memorial (-86, -20) jutting cleanly out over Jiuzhou Lake cove!
    # Z-shaped multi-segment path connecting lakeside shore (-104, 2) -> (-94, 15) -> (-78, 17) -> (-66, 28) -> (-56, 20)
    z_deck = -0.35
    width = 2.6
    half = width * 0.5
    loc_pts = [
        (-97.0, 12.5),
        (-91.5, 22.0),
        (-77.5, 23.0),
        (-71.5, 34.0),
        (-59.0, 32.5),
    ]
    w_pts = [_local_to_world(origin, yaw, u, v, z_deck) for u, v in loc_pts]
    for (x0, y0, z0), (x1, y1, z1) in zip(w_pts, w_pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        ln = max(1e-4, hypot(dx, dy))
        nx, ny = -dy / ln, dx / ln
        # Stone deck slab (strict CCW +Z upward top face for WalkSurface!)
        tl0, tr0 = (x0 - nx * half, y0 - ny * half, z0), (x0 + nx * half, y0 + ny * half, z0)
        tl1, tr1 = (x1 - nx * half, y1 - ny * half, z1), (x1 + nx * half, y1 + ny * half, z1)
        bl0, br0 = (tl0[0], tl0[1], z0 - 0.28), (tr0[0], tr0[1], z0 - 0.28)
        bl1, br1 = (tl1[0], tl1[1], z1 - 0.28), (tr1[0], tr1[1], z1 - 0.28)
        b.mesh(
            [tl0, tr0, tr1, tl1, bl0, br0, br1, bl1],
            [(0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5)],
            "paving",
        )
        # Round grey concrete pilings descending from deck through Jiuzhou Lake water (-1.35) to lake bed (-2.85)!
        n_piles = max(2, int(round(ln / 3.4)))
        for k in range(n_piles + 1):
            t = k / n_piles
            px, py = x0 + dx * t, y0 + dy * t
            for sgn in (-1, 1):
                ox, oy = px + sgn * nx * (half - 0.26), py + sgn * ny * (half - 0.26)
                b.cylinder((ox, oy, (z0 - 0.25 - 2.85) * 0.5), 0.16, (z0 - 0.25) + 2.85, "concrete", n=10)
            # Transverse concrete cross-beam tying each pair of round pilings
            b.rod((px - nx * half, py - ny * half, z0 - 0.34), (px + nx * half, py + ny * half, z0 - 0.34), 0.11, "concrete", n=6)
        # Chinese carved white stone balustrades & lotus-cap posts on BOTH sides of Z-boardwalk
        n_posts = max(3, int(round(ln / 2.2)))
        for sgn in (-1, 1):
            p_a = (x0 + sgn * nx * (half - 0.12), y0 + sgn * ny * (half - 0.12), z0)
            p_b = (x1 + sgn * nx * (half - 0.12), y1 + sgn * ny * (half - 0.12), z1)
            b.rod((p_a[0], p_a[1], p_a[2] + 0.96), (p_b[0], p_b[1], p_b[2] + 0.96), 0.062, "white", n=6)
            b.rod((p_a[0], p_a[1], p_a[2] + 0.52), (p_b[0], p_b[1], p_b[2] + 0.52), 0.036, "pd_stone", n=5)
            b.rod((p_a[0], p_a[1], p_a[2] + 0.16), (p_b[0], p_b[1], p_b[2] + 0.16), 0.052, "white", n=6)
            for k in range(n_posts + 1):
                t = k / n_posts
                qx, qy = p_a[0] + (p_b[0] - p_a[0]) * t, p_a[1] + (p_b[1] - p_a[1]) * t
                b.box((qx, qy, z0 + 0.54), (0.16, 0.16, 1.06), "white")
                if b.lod < 2:
                    b.sphere((qx, qy, z0 + 1.14), (0.095, 0.095, 0.12), "white", n=6, rings=3)
    # Small scenic viewing node platform at the central Z-bend corner (-77.5, 16.5)
    vx, vy, vz = w_pts[2]
    b.cylinder((vx, vy, vz - 0.16), 2.35, 0.32, "paving", n=8)
    for k in range(4):
        ang = tau * k / 4.0 + pi * 0.25
        b.cylinder((vx + 1.75 * cos(ang), vy + 1.75 * sin(ang), (vz - 0.25 - 2.85) * 0.5), 0.17, (vz - 0.25) + 2.85, "concrete", n=8)


def _lake_pavilion(b, cx, cy, z0=0.22):
    """湖心亭 (P02, P12): dark-tiled traditional octagonal Sichuan pointed pavilion on round stone islet + footbridge."""
    r = 3.8
    # Round stone-masonry mini-island rising from lake bed (P12!)
    b.cylinder((cx, cy, -1.35), r + 3.4, 3.05, "sandstone", n=16, r2=r + 2.8)
    b.cylinder((cx, cy, z0 - 0.10), r + 2.5, 0.24, "grass", n=16)
    b.cylinder((cx, cy, z0 + 0.18), r + 0.65, 0.36, "paving", n=8)
    # Short wooden/stone linking footbridge extending north-east to bank
    b.box((cx - 1.5, cy + r + 3.8, z0 - 0.12), (2.2, 6.8, 0.24), "paving", rot=-0.25)
    for sgn in (-1, 1):
        b.box((cx - 1.5 + sgn * 0.95, cy + r + 3.8, z0 + 0.38), (0.10, 6.6, 0.86), "white", rot=-0.25)
    # 8 vermilion-red Sichuan columns & carved white stone balustrade
    b.define("pd_pillar_red", "#8b2520", 0.56, 0.06)
    for i in range(8):
        a = tau * i / 8
        px, py = cx + r * 0.84 * cos(a), cy + r * 0.84 * sin(a)
        b.cylinder((px, py, z0 + 2.05), 0.135, 3.6, "pd_pillar_red", n=8)
        if i % 2 == 0 or b.lod < 2:
            a2 = tau * ((i + 1) % 8) / 8
            qx, qy = cx + r * 0.84 * cos(a2), cy + r * 0.84 * sin(a2)
            if i != 2:
                b.rod((px, py, z0 + 0.92), (qx, qy, z0 + 0.92), 0.06, "white", n=5)
                b.rod((px, py, z0 + 0.52), (qx, qy, z0 + 0.52), 0.045, "pd_pillar_red", n=5)
    # Steep dark grey-tile double-tier octagonal pointed Sichuan roof (攒尖顶) & gold finial
    b.cylinder((cx, cy, z0 + 4.35), r * 1.28, 1.40, "pd_roof_tile", n=8, r2=r * 0.58)
    b.cylinder((cx, cy, z0 + 5.55), r * 0.62, 1.15, "pd_roof_tile", n=8, r2=0.05)
    b.sphere((cx, cy, z0 + 6.22), (0.20, 0.20, 0.30), "gold", n=8, rings=4)


def _shore_riprap(plan, col, lod):
    """Waterline riprap stone boulders & embankment coping caps along Jiuzhou Lake (P09/P11/P14)."""
    shores = plan.get("shore", ())
    if not shores:
        return
    b = Kit("九洲湖 · 护岸置石与水际驳岸", col, lod=lod)
    rock_mats = (
        b.define("pd_riprap_0", "#6e6c66", 0.86, 0.0),
        b.define("pd_riprap_1", "#858075", 0.84, 0.0),
        b.define("pd_riprap_2", "#595b58", 0.88, 0.0),
    )
    rng = Random(770603)
    step = 4.5 if lod < 2 else 9.0
    n_sides = 7 if lod == 0 else 5
    n_rings = 4 if lod == 0 else 3

    for ring in shores:
        pts = _clean_ring(ring)
        if len(pts) < 4:
            continue
        m = len(pts)
        for i in range(m):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % m]
            dx, dy = x1 - x0, y1 - y0
            ln = hypot(dx, dy)
            if ln < 1.2:
                continue
            # Inward normal for CCW polygon is (-dy/ln, dx/ln)
            nx, ny = -dy / ln, dx / ln
            # Verify inward direction via midpoint test
            mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
            if not _point_in_ring(mx + nx * 0.8, my + ny * 0.8, pts):
                nx, ny = -nx, -ny
            segs = max(1, int(ln / step))
            for k in range(segs):
                if rng.random() > (0.68 if lod < 2 else 0.42):
                    continue
                t = (k + rng.uniform(0.15, 0.85)) / segs
                px = x0 + dx * t + nx * rng.uniform(0.35, 1.35)
                py = y0 + dy * t + ny * rng.uniform(0.35, 1.35)
                # Cluster of 1-3 partially submerged natural boulders at waterline z=-1.35
                cluster = rng.randint(1, 3) if lod < 2 else 1
                for _ in range(cluster):
                    ox = px + rng.uniform(-0.65, 0.65)
                    oy = py + rng.uniform(-0.65, 0.65)
                    rx = rng.uniform(0.36, 0.92)
                    ry = rng.uniform(0.32, 0.80)
                    rz = rng.uniform(0.24, 0.54)
                    b.sphere((ox, oy, -1.38 + rz * 0.42), (rx, ry, rz), rng.choice(rock_mats), n=n_sides, rings=n_rings)
    b.flush()


def _access_cover(b, x, y, diameter, angle, z):
    """Flush cast-iron ring, inset lid and diagonal grip ribs."""
    n = (32, 24, 12)[b.lod]
    radius = diameter/2

    def point(u, v, dz):
        return x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle), z+dz

    def ring(r, dz):
        return [point(r*cos(tau*i/n), r*sin(tau*i/n), dz) for i in range(n)]

    outer, inner = ring(radius, .001), ring(radius-.039, .003)
    faces = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
    b.mesh(outer+inner, faces, 'pd_access_rim')
    if b.lod == 2:
        b.face(inner, 'pd_access_cover')
        return
    cap = ring(radius-.057, .004)
    b.mesh(inner+cap, faces, 'frame')
    b.face(cap, 'pd_access_rim')
    for k in range(-6, 7):
        v = k*.038
        r = ((radius-.08)**2-v*v)**.5
        strip = ((-r, v-.004), (r, v-.004), (r, v+.004), (-r, v+.004))
        b.face([point(u, w, .0055) for u, w in strip], 'pd_access_cover')
        b.face([point(w, -u, .0058) for u, w in strip], 'pd_access_cover')
    for side in (-1, 1):
        x0, y0, z0 = point(0., side*.253, .006)
        b.box((x0, y0, z0), (.058, .016, .002), 'frame', angle)


def road_details(plan, col, lod):
    b = Kit("交通标线与斑马线", col, lod=lod)
    b.define("pd_access_rim", "#666461", .72, .24)
    b.define("pd_access_cover", "#42403d", .77, .19)
    for x, y, w, h, a, mat, z in plan.get("markings", ()):
        if mat == "pd_access_cover":
            _access_cover(b, x, y, w, radians(a), z)
        else:
            b.box((x, y, z), (w, h, .006), mat, radians(a))
    b.flush()


def surfaces(plan, col, lod):
    """Build all triangulated Pidu campus ground layers, markings, Jiuzhou Lake bridges & riprap."""
    for name, hexcol, rough, metal in (
        ("kerb", "#bbb6ac", 0.84, 0.0),
        ("sandstone", "#a69b80", 0.82, 0.0),
        ("slate", "#787d7e", 0.78, 0.0),
        ("roadpaint", "#e4e1d8", 0.82, 0.0),
        ("yellowline", "#ebbb57", 0.80, 0.0),
        ("pd_plinth", "#8f8b84", 0.76, 0.0),
        ("pd_roof_tile", "#45494e", 0.72, 0.0),
        ("pd_canal", "#3a696c", 0.12, 0.04),
    ):
        material(name, hexcol, rough, metal)

    for item in plan.get("surfaces", ()):
        _surface_layer(item, col, lod, (plan['origin'], plan['yaw']))

    # Road lane dashes, zebra crossings, parking bay lines
    road_details(plan, col, lod)

    # Jiuzhou Lake bridges (玉带桥 2-lane road bridge + island), Huxin Pavilion islet, & Memorial Z-boardwalk
    bridges = plan.get("bridges", ())
    lake_feat = plan.get("lake_features", {})
    if bridges or lake_feat:
        b = Kit("九洲湖 · 玉带桥、湖心亭与九曲栈道", col, lod=lod)
        b.define("pd_stone", "#cdc8bd", 0.64, 0.0)
        for idx, br in enumerate(bridges):
            is_yudai = idx == 0
            w_br = 8.8 if is_yudai else (3.8 if idx == 2 else 3.4)
            rise = 1.45 if is_yudai else (0.88 if idx == 2 else 0.58)
            _jade_belt_bridge(b, br, width=w_br, deck_z=0.18, arch_rise=rise, road_bridge=is_yudai)
        pav = lake_feat.get("pavilion")
        if pav:
            _lake_pavilion(b, pav[0], pav[1], z0=0.22)
        if plan.get("origin") and plan.get("yaw") is not None:
            _memorial_boardwalk(b, plan["origin"], plan["yaw"])
        b.flush()

    # Natural riprap rocks along Jiuzhou Lake waterline
    _shore_riprap(plan, col, lod)


# =============================================================================
# Surrounding Pidu District Context (Ear-Clipped Buildings, Facades, Urban Ground)
# =============================================================================

def _extrude_city_building(b, ring, z0, height, dist, wall_mat, roof_mat, parapet_mat, base_mat, win_mat, lod, rng):
    """Extrude concave-safe OSM building with ear-clipped roof, parapet cap, window bands & penthouse."""
    pts, tris = _triangulate_ring(ring)
    n = len(pts)
    if n < 3 or not tris:
        return

    z1 = float(height)
    parapet_h = 0.72 if z1 >= 8.0 else 0.45
    z_roof = z1 - 0.18

    # 1. Ear-clipped CCW top roof slab (ZERO inverted/overlapping holes!)
    top_verts = [(x, y, z_roof) for x, y in pts]
    b.mesh(top_verts, tris, roof_mat)

    # 2. Outer walls (z0 -> z1 + parapet_h) with guaranteed outward CCW normals
    wall_verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    wall_faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    b.mesh(wall_verts, wall_faces, wall_mat)

    # 3. Roof parapet collar & coping lip around perimeter
    p_verts = [(x, y, z1) for x, y in pts] + [(x, y, z1 + parapet_h) for x, y in pts]
    p_faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    b.mesh(p_verts, p_faces, parapet_mat)

    # 4. Ground podium plinth band & horizontal floor-band window strips
    want_detail = (lod < 2 and dist < 1150.0) or (lod == 2 and dist < 440.0 and z1 >= 10.0)
    if want_detail:
        base_h = min(3.1, z1 * 0.24)
        floors = max(1, min(30, int(round(z1 / 3.15))))
        fl_h = (z1 - 0.5) / max(1, floors)
        # Skip every other floor on very far buildings to keep triangle count lean
        fl_step = 2 if (lod == 2 or dist > 680.0) else 1
        win_h = fl_h * (0.52 if fl_step == 1 else 0.62)

        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            dx, dy = x1 - x0, y1 - y0
            edge_len = hypot(dx, dy)
            if edge_len < 3.6:
                continue
            # Outward unit normal for CCW edge (dx, dy) is (dy/L, -dx/L)
            nx, ny = dy / edge_len, -dx / edge_len
            tx, ty = dx / edge_len, dy / edge_len

            # Darker ground podium plinth strip
            if lod < 2 and dist < 760.0 and z1 >= 7.0:
                po = 0.035
                b.face(
                    [
                        (x0 + nx * po, y0 + ny * po, z0),
                        (x1 + nx * po, y1 + ny * po, z0),
                        (x1 + nx * po, y1 + ny * po, base_h),
                        (x0 + nx * po, y0 + ny * po, base_h),
                    ],
                    base_mat,
                )

            # Floor-band architectural window strips (segmented into bays on long walls)
            margin = min(0.85, edge_len * 0.12)
            usable = edge_len - 2.0 * margin
            if usable < 1.8:
                continue
            if lod < 2 and dist < 620.0 and usable > 13.0:
                segs = min(5, max(2, int(round(usable / 7.5))))
            else:
                segs = 1
            gap = 0.72 if segs > 1 else 0.0
            seg_len = (usable - gap * (segs - 1)) / segs
            wo = 0.045
            start_fl = 1 if floors >= 3 else 0

            for fl in range(start_fl, floors, fl_step):
                zb = fl * fl_h + fl_h * 0.24
                zt = min(z1 - 0.35, zb + win_h)
                if zt - zb < 0.55:
                    continue
                for s_i in range(segs):
                    s0 = margin + s_i * (seg_len + gap)
                    s1 = s0 + seg_len
                    ax, ay = x0 + tx * s0 + nx * wo, y0 + ty * s0 + ny * wo
                    bx, by = x0 + tx * s1 + nx * wo, y0 + ty * s1 + ny * wo
                    b.face([(ax, ay, zb), (bx, by, zb), (bx, by, zt), (ax, ay, zt)], win_mat)

    # 5. Rooftop mechanical penthouse / stair headhouse strictly inside polygon
    if z1 >= 9.0 and dist < (950.0 if lod < 2 else 450.0):
        anchor = _best_roof_anchor(pts, tris)
        if anchor and anchor[2] >= 2.8:
            px, py, clr = anchor
            pw = min(clr * 1.15, rng.uniform(4.2, 8.4))
            pd = min(clr * 1.05, rng.uniform(3.4, 6.2))
            ph = rng.uniform(2.4, 3.8) if z1 >= 18.0 else rng.uniform(1.8, 2.8)
            ang = rng.uniform(0.0, pi)
            b.box((px, py, z_roof + ph * 0.5), (pw, pd, ph), parapet_mat, rot=ang)
            b.box((px, py, z_roof + ph + 0.08), (pw + 0.24, pd + 0.24, 0.16), roof_mat, rot=ang)
            if lod == 0 and clr >= 6.0 and z1 >= 16.0:
                # Secondary HVAC unit on large tower roof
                dx2 = cos(ang) * (pw * 0.65 + 1.5)
                dy2 = sin(ang) * (pw * 0.65 + 1.5)
                if _point_in_ring(px + dx2, py + dy2, pts) and _min_dist_to_edges(px + dx2, py + dy2, pts) >= 1.6:
                    b.box((px + dx2, py + dy2, z_roof + 0.75), (2.4, 1.6, 1.5), "steel", rot=ang)


def _road_ribbon(b, pts, width, z, mat):
    if len(pts) < 2:
        return
    half = width * 0.5
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        ln = hypot(dx, dy)
        if ln < 0.2:
            continue
        nx, ny = -dy * half / ln, dx * half / ln
        b.face(
            [
                (x0 - nx, y0 - ny, z),
                (x1 - nx, y1 - ny, z),
                (x1 + nx, y1 + ny, z),
                (x0 + nx, y0 + ny, z),
            ],
            mat,
        )


def _urban_ground_frame(plan, ctx, col, lod):
    """Build seamless textured urban ground at z=-0.16 (excluding only Jiuzhou Lake basin) + greenway belts."""
    apron = Kit("成都平原 · 郫都城区底板与绿带", col, lod=lod)
    apron.define("pd_plain", "#8d9084", 0.90, 0.0)
    apron.define("pd_urban_green", "#6b7d53", 0.88, 0.0)
    apron.define("pd_urban_pave", "#9c9a92", 0.84, 0.0)
    # Deep sub-lake base slab (z=-3.35) beneath Jiuzhou Lake bed
    apron.box((0.0, 0.0, -3.35), (3400.0, 3200.0, 0.36), "pd_plain")

    # Cut out ONLY Jiuzhou Lake's world bounding box so the z=-0.16 urban ground passes cleanly
    # underneath the entire campus lawn apron (z=0.0) with ZERO dark boundary seam!
    shores = plan.get("shore", ())
    if shores:
        wxs = [p[0] for ring in shores for p in ring]
        wys = [p[1] for ring in shores for p in ring]
        lx0, lx1 = min(wxs) - 8.0, max(wxs) + 8.0
        ly0, ly1 = min(wys) - 8.0, max(wys) + 8.0
        ox0, ox1 = -1700.0, 1700.0
        oy0, oy1 = -1600.0, 1600.0
        z_g = -0.16
        for bx0, by0, bx1, by1 in (
            (ox0, oy0, ox1, ly0),
            (ox0, ly1, ox1, oy1),
            (ox0, ly0, lx0, ly1),
            (lx1, ly0, ox1, ly1),
        ):
            apron.box(((bx0 + bx1) * 0.5, (by0 + by1) * 0.5, z_g - 0.12), (bx1 - bx0, by1 - by0, 0.24), "pd_plain")

    outline = plan.get("outline", ())
    if outline:
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        cx0, cx1 = min(xs) - 42.0, max(xs) + 42.0
        cy0, cy1 = min(ys) - 42.0, max(ys) + 42.0
        # Soft continuous perimeter greenway belt framing the campus exterior (no harsh checkerboard gaps!)
        for bx0, by0, bx1, by1 in (
            (cx0 - 95.0, cy0 - 95.0, cx1 + 95.0, cy0 + 8.0),
            (cx0 - 95.0, cy1 - 8.0, cx1 + 95.0, cy1 + 95.0),
            (cx0 - 95.0, cy0, cx0 + 8.0, cy1),
            (cx1 - 8.0, cy0, cx1 + 95.0, cy1),
        ):
            apron.box(((bx0 + bx1) * 0.5, (by0 + by1) * 0.5, -0.125), (bx1 - bx0, by1 - by0, 0.05), "pd_urban_green")

        # Roadside greenway park strips flanking surrounding arterial streets (primary/secondary/tertiary)
        for osm_id, width, highway, pts in ctx.get("roads", ()):
            if highway not in ("primary", "secondary", "tertiary") or len(pts) < 2:
                continue
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
                if cx0 < mx < cx1 and cy0 < my < cy1:
                    continue
                dx, dy = x1 - x0, y1 - y0
                ln = hypot(dx, dy)
                if ln < 6.0:
                    continue
                nx, ny = -dy / ln, dx / ln
                for side in (-1, 1):
                    off = float(width) * 0.5 + 3.6
                    w_strip = 5.4
                    ax0, ay0 = x0 + side * nx * (off - w_strip * 0.5), y0 + side * ny * (off - w_strip * 0.5)
                    ax1, ay1 = x1 + side * nx * (off - w_strip * 0.5), y1 + side * ny * (off - w_strip * 0.5)
                    bx1s, by1s = x1 + side * nx * (off + w_strip * 0.5), y1 + side * ny * (off + w_strip * 0.5)
                    bx0s, by0s = x0 + side * nx * (off + w_strip * 0.5), y0 + side * ny * (off + w_strip * 0.5)
                    apron.face([(ax0, ay0, -0.095), (ax1, ay1, -0.095), (bx1s, by1s, -0.095), (bx0s, by0s, -0.095)], "pd_urban_green")
    apron.flush()


def city(plan, col, lod):
    """Load current survey layers, retaining a fallback for source-only legacy checkouts."""
    if (ROOT / "data/pidu/survey/urban-context.json.gz").is_file():
        from pidu_context_detail import build_context
        return build_context(plan, col, lod)
    if not CONTEXT.is_file():
        return
    ctx = json.loads(CONTEXT.read_text(encoding="utf-8"))

    # Textured urban ground plane at grade outside campus + perimeter green park belts
    _urban_ground_frame(plan, ctx, col, lod)

    # Surrounding OSM urban buildings (558 blocks in context.json)
    b = Kit("郫都城区 · 周边建筑背景", col, lod=lod)
    wall_mats = [
        b.define("pd_city_0", "#cec3b2", 0.80, 0.0),  # warm sandstone
        b.define("pd_city_1", "#b9bdc0", 0.82, 0.0),  # cool concrete grey
        b.define("pd_city_2", "#d3cbbd", 0.78, 0.0),  # soft beige
        b.define("pd_city_3", "#c2b1a5", 0.80, 0.0),  # muted terracotta-grey
        b.define("pd_city_4", "#c2c5c2", 0.82, 0.0),  # pale slate-sand
        b.define("pd_city_5", "#d0c7b4", 0.79, 0.0),  # light buff stucco
    ]
    roof_mat = b.define("pd_city_roof", "#7e8082", 0.86, 0.0)
    parapet_mat = b.define("pd_city_parapet", "#9a9892", 0.82, 0.0)
    base_mat = b.define("pd_city_base", "#888680", 0.84, 0.0)
    win_mat = b.define("pd_city_win", "#3b4b56", 0.22, 0.28)

    for idx, item in enumerate(ctx.get("buildings", ())):
        osm_id, use, floors, height, dist, ring = item
        if lod == 2 and dist > 580 and height < 12.0:
            continue
        if len(ring) < 3:
            continue
        rng = Random(int(osm_id) & 0xFFFFFFFF)
        # Pick tone harmonised by building use & hash
        if use in ("residential", "apartments"):
            wmat = wall_mats[(idx * 3 + 0) % 4]
        elif use in ("industrial", "commercial"):
            wmat = wall_mats[1 if idx % 2 == 0 else 4]
        else:
            wmat = wall_mats[idx % len(wall_mats)]
        _extrude_city_building(
            b, ring, -0.24, float(height), float(dist),
            wmat, roof_mat, parapet_mat, base_mat, win_mat, lod, rng,
        )
    b.flush()

    # Surrounding OSM roads (133 streets including Zhongxin Ave 中信大道)
    r = Kit("郫都城区 · 市政路网", col, lod=lod)
    road_mat = r.define("pd_city_road", "#555859", 0.84, 0.0)
    for osm_id, width, highway, pts in ctx.get("roads", ()):
        if lod == 2 and highway == "service":
            continue
        _road_ribbon(r, pts, float(width), -0.05, road_mat)
    r.flush()

    # Surrounding OSM water bodies (12 ponds/canals — concave-safe ear-clipped!)
    w = Kit("郫都城区 · 周边水系", col, lod=lod)
    for ring in ctx.get("water", ()):
        pts, tris = _triangulate_ring(ring)
        if not tris:
            continue
        verts = [(x, y, -0.08) for x, y in pts]
        w.mesh(verts, tris, "water")
    w.flush()


# =============================================================================
# Main Ceremonial Entry Axis (Fountain, Canal & Waving 3D Flags)
# =============================================================================

def _waving_flag(b, origin, yaw, fx, flag_y, z_top, fw, fh, mat, phase, lod, crest=False, stars=False):
    """Sculpted waving 3D cloth flag attached cleanly to flagpole at (fx, flag_y)."""
    nx = 12 if lod < 2 else 6
    ny = 6 if lod < 2 else 3
    thick = 0.012
    # Build two closely spaced surfaces (front & back) joined along edges for solid two-sided shading
    front_v = []
    back_v = []
    for j in range(ny + 1):
        v_frac = j / ny  # 0 at top, 1 at bottom
        for i in range(nx + 1):
            u_frac = i / nx  # 0 at hoist (mast), 1 at fly
            # Smooth cloth ripple increasing from 0 at mast to gentle waves at fly edge
            amp = (u_frac ** 1.25) * 0.19
            wave = (
                amp * sin(u_frac * 5.2 - v_frac * 1.1 + phase)
                + amp * 0.34 * sin(u_frac * 10.5 + v_frac * 2.4 + phase * 1.7)
            )
            # Gentle gravity drape toward fly bottom corner
            drape = -0.14 * (u_frac ** 1.5) * (0.45 + 0.55 * v_frac)
            u_pos = fx + 0.06 + u_frac * fw
            v_pos = flag_y + wave
            z_pos = z_top - v_frac * fh + drape
            front_v.append(_local_to_world(origin, yaw, u_pos, v_pos - thick * 0.5, z_pos))
            back_v.append(_local_to_world(origin, yaw, u_pos, v_pos + thick * 0.5, z_pos))

    stride = nx + 1
    verts = front_v + back_v
    off = len(front_v)
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * stride + i
            c = a + 1
            d = a + stride + 1
            e = a + stride
            # Front (-Y facing gate)
            faces.append((a, c, d, e))
            # Back (+Y facing library)
            faces.append((off + a, off + e, off + d, off + c))
    b.mesh(verts, faces, mat)

    if lod < 2 and stars:
        # Subtle gold canton star accents on center national flag (both sides)
        for su, sv, sr in ((0.18, 0.26, 0.14), (0.31, 0.15, 0.055), (0.36, 0.24, 0.055), (0.36, 0.35, 0.055), (0.31, 0.43, 0.055)):
            amp = (su ** 1.25) * 0.19
            wave = amp * sin(su * 5.2 - sv * 1.1 + phase) + amp * 0.34 * sin(su * 10.5 + sv * 2.4 + phase * 1.7)
            drape = -0.14 * (su ** 1.5) * (0.45 + 0.55 * sv)
            u_p = fx + 0.06 + su * fw
            z_p = z_top - sv * fh + drape
            for sgn in (-1, 1):
                p_c = _local_to_world(origin, yaw, u_p, flag_y + wave + sgn * 0.014, z_p)
                b.sphere(p_c, (sr, 0.012, sr), "gold", n=6, rings=3)

    if lod < 2 and crest:
        # Distinctive CDTU gold emblem medallion + crisp gold trim bands on flanking school flags
        su, sv = 0.50, 0.48
        amp = (su ** 1.25) * 0.19
        wave = amp * sin(su * 5.2 - sv * 1.1 + phase) + amp * 0.34 * sin(su * 10.5 + sv * 2.4 + phase * 1.7)
        drape = -0.14 * (su ** 1.5) * (0.45 + 0.55 * sv)
        u_p = fx + 0.06 + su * fw
        z_p = z_top - sv * fh + drape
        for sgn in (-1, 1):
            p_c = _local_to_world(origin, yaw, u_p, flag_y + wave + sgn * 0.014, z_p)
            b.sphere(p_c, (0.28, 0.014, 0.28), "gold", n=12, rings=4)
            p_in = _local_to_world(origin, yaw, u_p, flag_y + wave + sgn * 0.020, z_p)
            b.sphere(p_in, (0.19, 0.010, 0.19), "pd_flag_cdtu", n=10, rings=4)
            p_mid = _local_to_world(origin, yaw, u_p, flag_y + wave + sgn * 0.025, z_p)
            b.sphere(p_mid, (0.09, 0.008, 0.09), "gold", n=8, rings=3)


def _fountain_plume(b, x, y, key):
    """Vertical aerated streams with parabolic return paths and surface ripples."""
    rng = Random(191307+key)
    u = rng.uniform
    peak = u(.48, .65)
    b.cylinder((x, y, .29), .05, .076, "silver", n=10, r2=.035)
    for jet in range(9 if b.lod == 0 else 6):
        angle = jet*2.39996+u(-.3, .3)
        arc = u(.07, .185) if jet else .036
        h = u(.72, 1.)*peak if jet else peak
        width = u(.008, .015) if jet else .025

        def position(t):
            d = arc*t+.007*sin(t*pi*4+angle)
            return (x+d*cos(angle), y+d*sin(angle),
                    .32+4*h*t*(1.-t)-.038*t)

        # Thicker turbulent core at the nozzle, breaking into droplets
        # at the apex. Thin returning filaments lose their coherence first.
        n = 7 if b.lod == 0 else 5
        tip = u(.42, .61)
        for k in range(n):
            t = tip*k/n
            radius = width*(1.+.47*sin(t*pi*2))
            b.rod(position(t), position(t+tip/n), radius, "Pidu.spray",
                  n=5, r2=radius*u(.62, 1.34))
        for k in range(9 if b.lod == 0 else 5):
            t = u(tip-.04, .997)
            px, py, pz = position(t)
            r = u(.004, .012)
            b.sphere((px+u(-.022,.022), py+u(-.023,.023), pz),
                     (r,r,r*(1.+1.65*abs(.5-t))), "pd_jet_water", n=5, rings=3)
    for radius in (.062, .142, .211):
        # Incomplete annuli avoid a mechanically perfect stack of circles.
        a = u(0, tau)
        pts = []
        for k in range(21):
            t = a+tau*k/24
            for r in (radius, radius+u(.004,.011)):
                pts.append((x+r*cos(t), y+r*sin(t), .283))
        b.mesh(pts, [(i,i+1,i+3,i+2) for i in range(0,40,2)], "Pidu.spray")


def axis(plan, col, lod):
    """Build Pidu inverted ceremonial entry axis (P08/P17/P18/P19):
    - Oval turnaround flowerbed island behind Main Gate (no 3 gate flagpoles)
    - Central 9.2 m wide grey granite promenade with bronze ground plaques
    - Twin flanking turquoise-tiled fountain canals with water jets, stone stepping crossings & bollard lamps
    """
    ax = plan.get("axis")
    if not ax:
        return
    origin = plan["origin"]
    yaw = plan["yaw"]
    rad = radians(yaw)
    b = Kit("主轴礼仪 · 步行大道、双侧喷泉渠与椭圆花坛岛", col, lod=lod)
    b.define("pd_stone", "#cdc8bd", 0.64, 0.0)
    # Same pale granite as the coping. The walking surface uses this name
    # to permit a water crossing only on the actual stepping slabs.
    b.define("pd_crossing", "#cdc8bd", 0.64, 0.0)
    b.define("pd_granite", "#3a3c40", 0.36, 0.08)
    b.define("pd_granite_rough", "#8c8f92", 0.80, 0.0)
    b.define("pd_pink_plaque", "#d9b5b2", 0.56, 0.0)
    b.define("pd_redbrick", "#a64638", 0.78, 0.0)
    b.define("pd_crimson", "#9b1f1c", 0.48, 0.04)
    b.define("pd_bronze", "#6b4f34", 0.34, 0.68)
    b.define("pd_canal_tile", "#2d8e8a", 0.14, 0.04)
    b.define("pd_jet_water", "#e8f3f4", 0.25, 0.0)
    b.define("pd_hedge_green", "#3c5f2d", 0.84, 0.0)
    b.define("pd_purple_shrub", "#6b2638", 0.82, 0.0)
    b.define("pd_gold_shrub", "#b7b932", 0.82, 0.0)

    def box_ax(u, v, z, w, d, h, mat):
        b.box(_local_to_world(origin, yaw, u, v, z), (w, d, h), mat, rot=rad)

    # 1. Oval Turnaround Flowerbed Island behind Main Gate (P08/P17 — replaces 3 gate flagpoles!)
    turn_y = ax.get("turnaround_y", -202.0)
    segs = 24 if lod < 2 else 14
    for rx, ry, z_top, h_l, mat in (
        (6.8, 3.6, 0.34, 0.28, "pd_stone"),
        (6.2, 3.1, 0.44, 0.22, "soil"),
        (5.5, 2.5, 0.62, 0.32, "pd_hedge_green"),
        (3.8, 1.6, 0.78, 0.26, "pd_gold_shrub"),
        (2.1, 0.9, 0.92, 0.22, "pd_purple_shrub"),
    ):
        pts_b = [_local_to_world(origin, yaw, rx * cos(tau * i / segs), turn_y + ry * sin(tau * i / segs), z_top - h_l) for i in range(segs)]
        pts_t = [_local_to_world(origin, yaw, rx * cos(tau * i / segs), turn_y + ry * sin(tau * i / segs), z_top) for i in range(segs)]
        cx_t = _local_to_world(origin, yaw, 0.0, turn_y, z_top)
        verts = pts_b + pts_t + [cx_t]
        faces = [(i, (i + 1) % segs, (i + 1) % segs + segs, i + segs) for i in range(segs)]
        faces += [(i + segs, (i + 1) % segs + segs, 2 * segs) for i in range(segs)]
        b.mesh(verts, faces, mat)
    # Rough-cut pale-grey granite culture boulder inscribed in bold red calligraphy 「弘毅」 inside oval island (P02-10/15!)
    b.sphere(_local_to_world(origin, yaw, 0.0, turn_y, 1.48), (1.75, 0.85, 0.96), "pd_granite_rough", n=10 if lod < 2 else 6, rings=5 if lod < 2 else 3)
    b.sphere(_local_to_world(origin, yaw, -0.75, turn_y + 0.10, 1.18), (0.95, 0.68, 0.68), "pd_granite_rough", n=8 if lod < 2 else 5, rings=4 if lod < 2 else 3)
    b.sphere(_local_to_world(origin, yaw, 0.82, turn_y - 0.08, 1.12), (0.88, 0.64, 0.62), "pd_granite_rough", n=8 if lod < 2 else 5, rings=4 if lod < 2 else 3)
    if lod < 2:
        b.text("弘 毅", _local_to_world(origin, yaw, 0.0, turn_y - 0.88, 1.56), 0.72, "pd_crimson", rot=rad, depth=0.05)

    # 2. Central 9.2 m Wide Grey Granite Promenade with Pale-Pink History Milestone Plaques (P02-10/15!)
    canal_y0 = ax.get("canal_start", -174.0)
    canal_y1 = ax.get("canal_end", -70.0)
    canal_mid = (canal_y0 + canal_y1) * 0.5
    canal_len = abs(canal_y1 - canal_y0)
    if canal_len > 10.0:
        # Raised central granite promenade slab (u = -4.6 .. +4.6)
        before = len(b.f)
        box_ax(0.0, canal_mid, 0.165, 9.1, canal_len + 6.0, 0.09, "paving")
        if lod < 2:
            _paving_uv(b, origin, yaw, before)
            spray = b.define("Pidu.spray", "#b6dfdf", .14)
            surface = next(n for n in spray.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            surface.inputs['Transmission Weight'].default_value = .43
            surface.inputs['IOR'].default_value = 1.333
        # Subtle darker granite border strips & pale-pink rectangular history milestone stone plaques down centerline
        for s in (-1, 1):
            box_ax(s * 4.42, canal_mid, 0.214, 0.28, canal_len + 6.0, 0.014, "pd_stone")
        n_plaques = max(5, int(canal_len / 16.0))
        for k in range(n_plaques):
            vy = canal_y0 + (canal_y1 - canal_y0) * (k + 0.5) / n_plaques
            box_ax(0.0, vy, 0.214, 3.3, 2.0, 0.016, "pd_stone")
            box_ax(0.0, vy, 0.224, 2.8, 1.55, 0.012, "pd_pink_plaque")

        # 3. Twin Flanking Turquoise-Tiled Fountain Canals w/ 90-degree Outward L-Turn Wings at Turnaround Plaza (P02-10/15!)
        import pidu_axis_planting
        lamps, jets = pidu_axis_planting.fixtures(canal_y0, canal_y1)
        for s in (-1, 1):
            cu = s * 5.55
            # Main longitudinal stone canal basin & coping walls
            box_ax(cu, canal_mid, 0.16, 1.95, canal_len, 0.20, "pd_stone")
            box_ax(cu, canal_mid, 0.235, 1.42, canal_len - 0.5, 0.09, "pd_canal_tile")
            box_ax(cu - s * 0.84, canal_mid, 0.26, 0.28, canal_len, 0.26, "pd_stone")
            box_ax(cu + s * 0.84, canal_mid, 0.26, 0.28, canal_len, 0.26, "pd_stone")
            # 90-degree outward L-turn fountain wing along turnaround plaza edge (u = s*5.55 .. s*15.5)
            l_len = 10.2
            lu_mid = s * (5.55 + l_len * 0.5)
            ly_w = canal_y0 + 0.95
            box_ax(lu_mid, ly_w, 0.16, l_len, 1.95, 0.20, "pd_stone")
            box_ax(lu_mid, ly_w, 0.235, l_len - 0.5, 1.42, 0.09, "pd_canal_tile")
            box_ax(lu_mid, ly_w - 0.84, 0.26, l_len, 0.28, 0.26, "pd_stone")
            box_ax(lu_mid, ly_w + 0.84, 0.26, l_len, 0.28, 0.26, "pd_stone")
            box_ax(s * (5.55 + l_len), ly_w, 0.26, 0.28, 1.95, 0.26, "pd_stone")
            if lod < 2:
                for lj in range(4):
                    lju = s * (7.2 + lj * 2.4)
                    x, y, _ = _local_to_world(origin, yaw, lju, ly_w)
                    _fountain_plume(b, x, y, 101+11*s+lj)

            # Vertical white fountain water jets along outer edge of BOTH canals (P18)
            if lod < 2:
                for jk, jy in enumerate(jets):
                    ju = cu + s * 0.36
                    x, y, _ = _local_to_world(origin, yaw, ju, jy)
                    _fountain_plume(b, x, y, 301+23*s+jk)

            # Soil and edging for the two clipped shrub rows (P18, P19).
            box_ax(s * 7.52, canal_mid, 0.16, 1.75, canal_len - 1.5, 0.14, "soil")
            box_ax(s * 8.44, canal_mid, 0.18, 0.16, canal_len - 1.2, 0.18, "pd_stone")

            # Dark-grey square-post courtyard bollard lamps & small white poolside safety signs (P19!)
            for bk, by in enumerate(lamps):
                box_ax(s * 6.55, by, 0.62, 0.18, 0.18, 0.92, "pd_granite")
                box_ax(s * 6.55, by, 1.02, 0.16, 0.16, 0.16, "light")
                if lod < 2 and bk % 2 == 0:
                    box_ax(s * 6.55, by + 3.6, 0.46, 0.04, 0.36, 0.24, "white")
                    box_ax(s * 6.55, by + 3.6, 0.24, 0.05, 0.05, 0.38, "pd_granite")

        pidu_axis_planting.build(plan, col, lod, canal_y0, canal_y1)
        if lod == 2:
            # walking.js reads these two material slots as solid hedges.
            # Keep a small core inside each crown and leave the crossings open.
            for lo, hi in pidu_axis_planting.beds(canal_y0, canal_y1):
                for s in (-1, 1):
                    for x, mat in ((7.075, "pd_purple_shrub"), (7.912, "pd_hedge_green")):
                        box_ax(s * x, (lo + hi) * .5, .335, .31, hi - lo - .88, .24, mat)

        # 4. Paired Granite Stepping-Block Crossings spanning across BOTH twin canals (P19!)
        for vy in pidu_axis_planting.crossings(canal_y0, canal_y1):
            for s in (-1, 1):
                # Small landing through the break in the hedge. It bridges
                # the 0.236 m drop from the stones to the transverse path.
                box_ax(s * 7.60, vy, 0.245, 1.85, 2.36, 0.10, "pd_crossing")
                for dy_step in (-0.62, 0.62):
                    box_ax(s * 5.55, vy + dy_step, 0.30, 2.25, 0.78, 0.14, "pd_crossing")

        # Flanking outer planter curbs framing central lawn axis
        for s in (-1, 1):
            box_ax(s * 12.6, canal_mid, 0.18, 0.35, canal_len + 12.0, 0.22, "pd_stone")

        # Red-brick campus cultural wall inlaid with white marble 「铭园记」 plaque along west ginkgo lawn (P02-21!)
        cw_u, cw_v = -16.2, canal_y0 + 24.0
        box_ax(cw_u, cw_v, 0.18, 0.85, 8.8, 0.36, "pd_stone")
        box_ax(cw_u, cw_v, 1.48, 0.52, 8.2, 2.25, "pd_redbrick")
        box_ax(cw_u, cw_v, 2.68, 0.72, 8.6, 0.18, "pd_stone")
        for dy_p in (-4.15, 4.15):
            box_ax(cw_u, cw_v + dy_p, 1.52, 0.68, 0.58, 2.45, "pd_redbrick")
            box_ax(cw_u, cw_v + dy_p, 2.82, 0.78, 0.68, 0.16, "pd_stone")
        box_ax(cw_u + 0.28, cw_v, 1.52, 0.08, 3.8, 1.38, "white")
        if lod < 2:
            b.text("铭 园 记", _local_to_world(origin, yaw, cw_u + 0.35, cw_v, 1.58), 0.52, "pd_granite", rot=rad + pi * 0.5, depth=0.04)
    b.flush()
