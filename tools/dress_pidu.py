"""Generate data/pidu/dressing.json synced to data/pidu/site.json via SHA-256.

Populates Chengdu Plain campus flora (pidu_botany), expanded city-edge green belts,
foundation shrub beds (勒脚), dense Jiuzhou Lake shoreline reeds/lotus/willows,
street furniture, bicycle/e-bike parking rows, vehicles, and crisp road lane markings
with strict geometric clearance against buildings, water, roads, and sports facilities.
"""

from collections import Counter
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
import hashlib
import json
import random

import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "pidu"
SITE_PATH = DATA / "site.json"
DRESS_PATH = DATA / "dressing.json"
SURVEY_PATH = DATA / "survey" / "campus_m.geojson"
CTX_PATH = DATA / "context.json"


def rect(x, y, w, d, a=0.0):
    return rotate(box(x - w * 0.5, y - d * 0.5, x + w * 0.5, y + d * 0.5), a, (x, y))


def surface_poly(site, mat_name):
    tris = []
    for s in site["surfaces"]:
        if s["mat"] == mat_name:
            v = s["v"]
            for f in s["f"]:
                p = Polygon([v[i] for i in f])
                if p.is_valid and p.area > 1e-4:
                    tris.append(p)
    return unary_union(tris) if tris else Polygon()


def lane_details(marks, road_lines, asphalt, border, parking, forecourt):
    """Use the surveyed road edge and reserve the actual crossing locations.

    The drive-in film 7398071018763472140 shows a white broken centre
    line, a continuous shoulder stripe and occasional round access covers.
    Covers are representative. Keep them away from moving wheel paths.
    """
    lanes = [line for hw, line in road_lines
             if hw in ('residential', 'service') and line.length > 90]
    paths = unary_union([line.buffer(2.96) for line in lanes])
    zebra = unary_union([rect(x, y, w, d, ang).buffer(.55)
                         for x, y, w, d, ang, mat, _ in marks
                         if mat == 'roadpaint' and (w, d) in ((.42, 3.2), (2.8, .38))])
    omit = unary_union([zebra, forecourt, *parking, asphalt.buffer(-3.86).buffer(3.9)])
    permitted = border.buffer(-1.8).intersection(paths).difference(omit)
    paintable = prep(permitted.intersection(asphalt.buffer(-.10)))
    # Reserve shoulders beside the narrower residential roads. Stop before
    # junctions, parking bays and pedestrian crossings, with no invented lanes.
    edge = asphalt.buffer(-.58).boundary.intersection(permitted)
    for line in sh.get_parts(edge):
        if line.geom_type != 'LineString' or line.length < 14.:
            continue
        pts = list(line.simplify(.03).coords)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            length = hypot(x1-x0, y1-y0)
            if length < .14:
                continue
            x, y = (x0+x1)*.5, (y0+y1)*.5
            ang = degrees(atan2(y1-y0, x1-x0))
            if asphalt.contains(rect(x, y, length+.01, .115, ang)):
                marks.append([round(x, 3), round(y, 3), round(length, 3), .095,
                              round(ang, 3), 'roadpaint', .080])
    clear = prep(unary_union([zebra, *[rect(x, y, w+.15, .22, ang)
                                    for x, y, w, h, ang, _, _ in marks if h == .095]]))
    marks[:] = [m for m in marks if m[3] != .13 or not clear.intersects(rect(*m[:5]))]

    traffic = json.loads((DATA / 'mobility.json').read_text(encoding='utf-8'))
    routes = [LineString([p[:2] for p in r['points'] + r['points'][:1]])
              for r in traffic['routes']]
    parked = unary_union([g.buffer(.6) for g in parking])
    reserved = prep(unary_union([parked, *[l.buffer(2.28) for l in routes], zebra, forecourt]))
    centres = []
    # Real cover positions are unknown. Vary the station within short runs,
    # and alternate sides of the crown where there is room for maintenance.
    rnd = random.Random(1703)
    for line in lanes:
        station = rnd.uniform(12., 26.)
        while station < line.length-6.:
            p0, p1 = line.interpolate(station), line.interpolate(station+1.)
            station += rnd.uniform(32., 59.)
            heading = atan2(p1.y-p0.y, p1.x-p0.x)
            offset = rnd.choice((-1., 1.))*rnd.uniform(1.32, 1.97)
            point = Point(round(p0.x-sin(heading)*offset, 3), round(p0.y+cos(heading)*offset, 3))
            if not paintable.contains(point.buffer(.40)) or reserved.intersects(point):
                continue
            if any(point.distance(q) < 16. for q in centres):
                continue
            centres.append(point)
            marks.append([point.x, point.y, .656, .656, round(degrees(heading), 2),
                          'pd_access_cover', .074])


def dress():
    raw_site = SITE_PATH.read_bytes()
    plan_sha256 = hashlib.sha256(raw_site).hexdigest()
    site = json.loads(raw_site)

    origin = site["origin"]
    yaw = site["yaw"]

    def to_world_pt(u, v, a=0.0):
        c, s = cos(radians(yaw)), sin(radians(yaw))
        x = origin[0] + c * u - s * v
        y = origin[1] + s * u + c * v
        ang = (yaw + a + 180.0) % 360.0 - 180.0
        return round(x, 3), round(y, 3), round(ang, 2)

    border = Polygon(site["outline"]).buffer(0)
    water = unary_union([Polygon(r).buffer(0) for r in site["shore"]]) if site["shore"] else Polygon()
    bridges = unary_union([LineString(br).buffer(4.8) for br in site["bridges"]]) if site["bridges"] else Polygon()

    # Reconstruct building envelopes
    envelopes = []
    bldg_records = []
    for b in site["buildings"]:
        x, y, a = b["pose"]
        w, d, _ = b["size"]
        g = rect(x, y, w, d, a)
        envelopes.append(g)
        bldg_records.append((b, g))
    solid = unary_union(envelopes)

    # Load sports, roads, and parking lots from projected OSM survey
    survey = json.loads(SURVEY_PATH.read_text(encoding="utf-8"))
    sport_polys, road_lines, parking_polys = [], [], []
    for feat in survey["features"]:
        p = feat["properties"]
        g = shape(feat["geometry"])
        if p.get("kind") == "sport":
            sport_polys.append(g)
        elif p.get("kind") == "road" and p.get("highway") in ("residential", "service", "primary", "secondary", "tertiary"):
            if p.get("bridge") != "yes":
                road_lines.append((p.get("highway"), g))
        elif p.get("kind") == "parking":
            parking_polys.append(g)
    # Also reserve the full Broadwell Gen-5 Air-Dome (72x38 m) + adjoining 2 NW tennis courts footprint at 1304965480
    dome_sp = next((s for s in site.get("sports", ()) if int(s[0]) == 1304965480), None)
    if dome_sp:
        dx_d, dy_d = float(dome_sp[1]), float(dome_sp[2])
        dome_box = translate(rotate(box(-90.0, -22.5, 30.0, 22.5), 58.564, (0.0, 0.0)), dx_d, dy_d)
        sport_polys.append(dome_box)
    sports = unary_union(sport_polys) if sport_polys else Polygon()

    asphalt = surface_poly(site, "asphalt")
    paving = surface_poly(site, "paving")
    raised = unary_union([Polygon([s["v"][i] for i in ring])
                          for s in site['surfaces'] if s['mat'] == 'grass' and s['z'] == .195
                          for ring in s['rings']])

    def pit_height(point):
        return .195 if raised.covers(point) else .134 if paving.covers(point) else 0.

    # Surrounding city buildings & roads from context.json (so city-edge trees line avenues cleanly)
    city_solid = Polygon()
    city_roads = Polygon()
    city_water = Polygon()
    ctx = None
    if CTX_PATH.is_file():
        ctx = json.loads(CTX_PATH.read_text(encoding="utf-8"))
        cpolys = [Polygon(m[5]).buffer(0) for m in ctx.get("buildings", ()) if m[4] < 240 and len(m[5]) >= 3]
        if cpolys:
            city_solid = unary_union(cpolys)
        cr_bufs = [LineString(m[3]).buffer(float(m[1]) * 0.5 + 2.4) for m in ctx.get("roads", ()) if len(m[3]) >= 2]
        if cr_bufs:
            city_roads = unary_union(cr_bufs)
        cw_polys = [Polygon(r).buffer(0) for r in ctx.get("water", ()) if len(r) >= 3]
        if cw_polys:
            city_water = unary_union(cw_polys)

    # Prepared spatial masks for fast collision-free placement (keep the Jiagong court clear until the site is verified)
    jiagong_mon = Point(448.0, -133.0).buffer(6.2)
    no_tree = prep(unary_union([solid.buffer(3.2), water.buffer(1.4), sports.buffer(2.2), asphalt.buffer(1.9), paving.buffer(0.9), bridges, jiagong_mon]))
    no_shrub = prep(unary_union([solid.buffer(1.0), water.buffer(0.6), sports.buffer(1.2), asphalt.buffer(1.1), paving.buffer(0.35), bridges, jiagong_mon]))
    no_furn = prep(unary_union([solid.buffer(1.2), water.buffer(1.0), sports.buffer(1.2), bridges, jiagong_mon]))
    in_border = prep(border.buffer(-1.8))
    in_water = prep(water.buffer(-1.4))
    in_asphalt = prep(asphalt.buffer(-0.55))
    in_paving = prep(paving.buffer(-0.45))
    city_block_union = unary_union([g for g in (city_solid.buffer(3.2), city_roads, city_water.buffer(1.8), asphalt.buffer(2.8)) if not g.is_empty])
    in_city_block = prep(city_block_union) if not city_block_union.is_empty else None

    rng = random.Random(191305)
    props = []
    marks = []
    extra = []
    tree_pts = []
    furn_pts = []

    def add_prop(kind, x, y, z, a, s=1.0, level=1, seed=0):
        props.append([kind, round(x, 3), round(y, 3), round(z, 3), round(a, 2), round(s, 3), int(level), int(seed)])

    def spaced(pt_list, x, y, min_d):
        return not any(hypot(x - ux, y - uy) < min_d for ux, uy in pt_list)

    # =========================================================================
    # 1. EXPANDED CITY-EDGE PERIMETER TREE BELTS & ROADSIDE STRIPS (collection 9)
    # =========================================================================
    # 1a. Formal street trees lining surrounding arterial boulevards
    if ctx:
        outer_clip = prep(border.buffer(185.0).difference(border.buffer(5.0)))
        for osm_id, width, highway, pts in ctx.get("roads", ()):
            if highway not in ("primary", "secondary", "tertiary") or len(pts) < 2:
                continue
            ls = LineString(pts)
            step = 18.0
            n_st = int(ls.length / step)
            for k in range(n_st):
                p0 = ls.interpolate(k * step)
                p1 = ls.interpolate(min(ls.length, k * step + 1.0))
                dx, dy = p1.x - p0.x, p1.y - p0.y
                ln = max(1e-4, hypot(dx, dy))
                nx, ny = -dy / ln, dx / ln
                for side in (-1, 1):
                    tx = p0.x + side * nx * (float(width) * 0.5 + 3.8)
                    ty = p0.y + side * ny * (float(width) * 0.5 + 3.8)
                    pt = Point(tx, ty)
                    if not outer_clip.contains(pt):
                        continue
                    if in_city_block and in_city_block.contains(pt):
                        continue
                    if not spaced(tree_pts, tx, ty, 11.5):
                        continue
                    kind = "plane" if k % 2 == 0 else "camphor"
                    add_prop(kind, tx, ty, -0.14, rng.uniform(0, 360), rng.uniform(0.90, 1.25), 2, k % 3)
                    tree_pts.append((tx, ty))

    # 1b. Broad perimeter park-belt trees framing all 4 campus horizons (5m .. 140m outside fence)
    outer_ring = border.buffer(138.0).difference(border.buffer(4.5))
    bx0, by0, bx1, by1 = outer_ring.bounds
    for _ in range(3600):
        x, y = rng.uniform(bx0, bx1), rng.uniform(by0, by1)
        pt = Point(x, y)
        if not outer_ring.contains(pt):
            continue
        if in_city_block and in_city_block.contains(pt):
            continue
        if not spaced(tree_pts, x, y, 12.0):
            continue
        kind = rng.choice(("plane", "camphor", "ginkgo", "camphor", "osmanthus"))
        add_prop(kind, x, y, -0.15, rng.uniform(0, 360), rng.uniform(0.88, 1.32), 2, rng.randrange(3))
        tree_pts.append((x, y))
    city_count = len(props)

    # =========================================================================
    # 2. MAIN ENTRY AXIS FORMAL PLANTING + GATE RIGHT-EDGE FRAMING GROVE
    # =========================================================================
    for i in range(14):
        vy = -212.0 + i * 11.2
        for side in (-1, 1):
            u = side * 14.8
            # Keep both end pairs clear of the roundabout and forecourt.
            tree_v = {1: -196.7, 13: -70.2}.get(i, vy)
            x, y, a = to_world_pt(u, tree_v)
            pt = Point(x, y)
            if in_border.contains(pt) and not solid.buffer(2.2).contains(pt) and not water.buffer(1.0).contains(pt):
                kind = "ginkgo" if i % 2 == 0 else "osmanthus"
                base = pit_height(pt)
                add_prop("treepit", x, y, base, a, 1.0, 1, 0)
                add_prop(kind, x, y, base+.066, rng.uniform(0, 360), rng.uniform(0.82, 1.05), 1, i % 3)
                tree_pts.append((x, y))
            if -170.0 <= vy <= -72.0:
                # Contrasting outer shrub accents flanking the twin turquoise fountain canals (P18/P19)
                hx, hy, ha = to_world_pt(side * 8.9, vy, 90.0)
                if not solid.buffer(1.0).contains(Point(hx, hy)):
                    add_prop("purplehedge" if i % 2 else "hedge", hx, hy, 0.14, ha, 1.0, 1, i % 2)

    # Lush framing grove along the east/right lawn flanking Main Gate vista (softens right edge in Pidu-0271!)
    for u, v, kind, sc in (
        (33.0, -210.0, "camphor", 1.12), (41.0, -203.0, "ginkgo", 1.15), (46.0, -190.0, "camphor", 1.18),
        (36.0, -182.0, "osmanthus", 1.08), (44.0, -170.0, "camphor", 1.22), (38.0, -158.0, "ginkgo", 1.16),
        (46.0, -146.0, "plane", 1.15), (64.0, -162.0, "camphor", 1.20), (66.0, -142.0, "ginkgo", 1.18),
        (65.0, -122.0, "camphor", 1.20), (66.0, -100.0, "plane", 1.15),
    ):
        x, y, _ = to_world_pt(u, v)
        pt = Point(x, y)
        if in_border.contains(pt) and not no_tree.contains(pt) and spaced(tree_pts, x, y, 6.8):
            add_prop(kind, x, y, 0.0, rng.uniform(0, 360), sc, 1, rng.randrange(3))
            tree_pts.append((x, y))

    # The continuous green bed in front of the name wall is built in pidu_gate.
    for u, v, a, gold in (
        (-3.6, -202.0, 0.0, False), (0.0, -202.0, 0.0, True), (3.6, -202.0, 0.0, False),
        (-6.8, -59.5, 0.0, False), (6.8, -59.5, 0.0, False),
        (-10.0, -56.0, 90.0, True), (10.0, -56.0, 90.0, True),
    ):
        x, y, ang = to_world_pt(u, v, a)
        add_prop("goldbed" if gold else "flowerbed", x, y, 0.14, ang, 1.0, 1, 0)

    # =========================================================================
    # 3. JIUZHOU LAKE WATERFRONT PLANTING (rich reeds, lotus, weeping willows & bamboo)
    # =========================================================================
    for poly in (water.geoms if hasattr(water, "geoms") else (water,)):
        ring = poly.exterior
        length = ring.length
        n_shore = int(length / 2.6)
        for k in range(n_shore):
            d_along = k * 2.6
            p0 = ring.interpolate(d_along)
            p1 = ring.interpolate((d_along + 1.0) % length)
            dx, dy = p1.x - p0.x, p1.y - p0.y
            ln = max(1e-4, hypot(dx, dy))
            nx, ny = -dy / ln, dx / ln
            for sign in (-1, 1):
                tx, ty = p0.x + sign * nx * 2.2, p0.y + sign * ny * 2.2
                tpt = Point(tx, ty)
                if water.contains(tpt):
                    # Dense multi-tiered aquatic reeds just inside lake shore
                    rx, ry = p0.x + sign * nx * rng.uniform(0.85, 1.85), p0.y + sign * ny * rng.uniform(0.85, 1.85)
                    if water.contains(Point(rx, ry)) and not bridges.contains(Point(rx, ry)) and rng.random() < 0.78:
                        add_prop("reed", rx, ry, -1.35, rng.uniform(0, 360), rng.uniform(1.05, 1.70), 1, k % 3)
                else:
                    if not in_border.contains(tpt):
                        continue
                    # Overhanging weeping willows & lakeside flowering plums
                    if k % 3 == 0 and not no_tree.contains(tpt) and spaced(tree_pts, tx, ty, 7.6):
                        kind = rng.choice(("willow", "willow", "willow", "camphor", "plum"))
                        add_prop(kind, tx, ty, 0.0, rng.uniform(0, 360), rng.uniform(0.88, 1.24), 1, k % 3)
                        tree_pts.append((tx, ty))
                    elif not no_shrub.contains(tpt) and rng.random() < 0.56 and spaced(furn_pts, tx, ty, 2.2):
                        kind = rng.choice(("shrub", "grass", "grass", "bamboo"))
                        add_prop(kind, tx, ty, 0.0, rng.uniform(0, 360), rng.uniform(0.75, 1.20), 1, k % 3)
                        furn_pts.append((tx, ty))

    # Hero weeping willows & Sichuan bamboo groves framing Chen Yi Memorial Park waterfront (Pidu-0811!)
    for du, dv, kind, sc in (
        (-24.0, 12.0, "willow", 1.18), (-16.0, 22.0, "willow", 1.15), (18.0, 20.0, "willow", 1.22),
        (25.0, 16.0, "willow", 1.10), (31.0, 26.0, "willow", 1.16), (-30.0, 6.0, "willow", 1.12),
        (-22, -12, "bamboo", 1.15), (-23, -4, "bamboo", 1.10), (-22, 5, "bamboo", 1.20), (-21, 13, "bamboo", 1.05),
        (21, -11, "bamboo", 1.15), (22, -3, "bamboo", 1.12), (21, 6, "bamboo", 1.18), (20, 14, "bamboo", 1.10),
        (-14, 18, "shrub", 1.05), (14, 18, "shrub", 1.05),
    ):
        x, y, _ = to_world_pt(-86.0 + du, -20.0 + dv)
        pt = Point(x, y)
        if in_border.contains(pt) and not solid.buffer(1.4).contains(pt) and not water.contains(pt) and not asphalt.contains(pt):
            if kind == "willow":
                if spaced(tree_pts, x, y, 5.5):
                    add_prop(kind, x, y, 0.0, rng.uniform(0, 360), sc, 1, rng.randrange(3))
                    tree_pts.append((x, y))
            else:
                add_prop(kind, x, y, 0.02, rng.uniform(0, 360), sc, 1, rng.randrange(3))

    # Jiuzhou Lake Summer Blooming Pink Lotus Pond clusters (荷花与荷叶, P14/P02U-37 — framing Yudai Bridge, Library & Chen Yi Cove!)
    wx0, wy0, wx1, wy1 = water.bounds
    lotus_pts = []
    # Explicit lush blooming pink lotus beds in Chen Yi Memorial cove & flanking Yudai Bridge (visible in Pidu-0811 & Pidu-0091!)
    for lu, lv in (
        (-102, 18), (-96, 22), (-90, 28), (-84, 24), (-78, 32), (-72, 36),
        (-66, 40), (-88, 36), (-80, 42), (-74, 46), (-62, 48), (-106, 12),
        (-54, 44), (-48, 38), (-42, 46), (-98, 28), (-92, 20), (-86, 30),
        (-70, 26), (-64, 34), (-58, 36), (-112, 16), (-108, 22), (-100, 12),
    ):
        x, y, _ = to_world_pt(lu, lv)
        pt = Point(x, y)
        if water.buffer(-0.9).contains(pt) and not bridges.contains(pt) and spaced(lotus_pts, x, y, 2.8):
            add_prop("lotus", x, y, -1.35, rng.uniform(0, 360), rng.uniform(1.15, 1.65), 1, rng.randrange(3))
            lotus_pts.append((x, y))
    for _ in range(2800):
        x, y = rng.uniform(wx0, wx1), rng.uniform(wy0, wy1)
        pt = Point(x, y)
        if in_water.contains(pt) and not bridges.contains(pt) and spaced(lotus_pts, x, y, 2.9):
            if rng.random() < 0.68:
                add_prop("lotus", x, y, -1.35, rng.uniform(0, 360), rng.uniform(0.98, 1.60), 1, rng.randrange(3))
                lotus_pts.append((x, y))

    # Wooded central lake island trees spanned by Yudai Bridge (br 0 midpoint, P12!)
    if site.get("bridges"):
        br0 = LineString(site["bridges"][0])
        mid_br = br0.interpolate(0.5, normalized=True)
        for ox_i, oy_i, kind_i, sc_i in (
            (-6.5, -1.8, "willow", 1.10), (6.8, 1.6, "camphor", 1.05), (-5.8, 4.2, "plum", 0.95), (6.2, -4.0, "willow", 1.05),
        ):
            add_prop(kind_i, mid_br.x + ox_i, mid_br.y + oy_i, -0.10, rng.uniform(0, 360), sc_i, 1, rng.randrange(3))

    # =========================================================================
    # 4. FOUNDATION SHRUB BEDS (勒脚绿化) ALONG BUILDING PLINTHS (Pidu-0991/1171/0451)
    # =========================================================================
    for b, g in bldg_records:
        if b["kind"] not in ("teaching", "lab", "office", "canteen", "dorm", "training", "activity", "apartment", "dewu", "admin", "jiagong", "jiagong_tower", "library_wing"):
            continue
        x0, y0, a_deg = b["pose"]
        w_b, d_b, _ = b["size"]
        rad = radians(a_deg)
        ca, sa = cos(rad), sin(rad)
        # Sample along the 4 exterior perimeter walls right outside the 2.2 m plinth apron (2.85 m from face)
        edges = (
            (-w_b * 0.5 + 3.0, w_b * 0.5 - 3.0, -d_b * 0.5 - 2.85, True, a_deg),
            (-w_b * 0.5 + 3.0, w_b * 0.5 - 3.0, d_b * 0.5 + 2.85, True, a_deg),
            (-d_b * 0.5 + 3.0, d_b * 0.5 - 3.0, -w_b * 0.5 - 2.85, False, a_deg + 90.0),
            (-d_b * 0.5 + 3.0, d_b * 0.5 - 3.0, w_b * 0.5 + 2.85, False, a_deg + 90.0),
        )
        for s0, s1, off, along_x, h_ang in edges:
            span = s1 - s0
            if span < 6.0:
                continue
            n_seg = max(2, int(span / 4.8))
            for k in range(n_seg):
                # Leave center entrance bay clear on primary front
                frac = (k + 0.5) / n_seg
                if along_x and off < 0 and 0.36 < frac < 0.64:
                    continue
                t = s0 + frac * span
                lu, lv = (t, off) if along_x else (off, t)
                if b["id"] == "770603785" and along_x and off > 0 and abs(t) < 10.45:
                    # The northwest lobby has an entrance, too. Continue the
                    # beds along the two flanks, outside the stair and walk.
                    lu = (-1 if t < 0 else 1)*(13.4 if abs(t) < 5. else 16.9)
                    lv = d_b*.5+6.15
                wx = x0 + ca * lu - sa * lv
                wy = y0 + sa * lu + ca * lv
                pt = Point(wx, wy)
                if not in_border.contains(pt):
                    continue
                if no_shrub.contains(pt) or not spaced(furn_pts, wx, wy, 2.5):
                    continue
                kind = "hedge" if k % 3 != 0 else ("purplehedge" if k % 2 == 0 else "shrub")
                add_prop(kind, wx, wy, 0.02, h_ang, rng.uniform(0.88, 1.15), 1, k % 3)
                furn_pts.append((wx, wy))

    # =========================================================================
    # 5. CAMPUS-WIDE CHENGDU PLAIN TREE GROVES & SHRUBS
    # =========================================================================
    vista_corridor = translate(rotate(box(-28.0, -238.0, 28.0, -34.0), yaw, (0, 0)), *origin)
    no_vista = prep(vista_corridor)
    cx0, cy0, cx1, cy1 = border.bounds
    for _ in range(6500):
        x, y = rng.uniform(cx0, cx1), rng.uniform(cy0, cy1)
        pt = Point(x, y)
        if not in_border.contains(pt) or no_vista.contains(pt):
            continue
        if not no_tree.contains(pt) and spaced(tree_pts, x, y, 9.0):
            kind = rng.choice(("camphor", "camphor", "ginkgo", "ginkgo", "osmanthus", "plane", "plum", "sapling", "topiary"))
            add_prop(kind, x, y, 0.0, rng.uniform(0, 360), rng.uniform(0.78, 1.22), 1, rng.randrange(3))
            tree_pts.append((x, y))
        elif not no_shrub.contains(pt) and rng.random() < 0.14 and spaced(furn_pts, x, y, 3.2):
            kind = rng.choice(("shrub", "shrub", "grass", "bamboo"))
            add_prop(kind, x, y, 0.0, rng.uniform(0, 360), rng.uniform(0.70, 1.15), 1, rng.randrange(3))
            furn_pts.append((x, y))

    # =========================================================================
    # 6. CAMPUS STREETLIGHTS, BENCHES, BINS, WAYFINDING SIGNS, BIKES & VEHICLES
    # =========================================================================
    lamp_pts = []
    # Main axis ceremonial lamps, benches, bins, and bollards
    for i in range(9):
        vy = -215.0 + i * 20.5
        for side in (-1, 1):
            lx, ly, la = to_world_pt(side * 12.2, vy, -90.0 * side)
            pt = Point(lx, ly)
            if in_border.contains(pt) and not no_furn.contains(pt) and spaced(lamp_pts, lx, ly, 16.0):
                add_prop("lamp", lx, ly, 0.134, la, 1.0, 1, 0)
                lamp_pts.append((lx, ly))
            if i % 2 == 1:
                bx, by, ba = to_world_pt(side * 10.6, vy + 5.0, 90.0 * side)
                if in_paving.contains(Point(bx, by)) and spaced(furn_pts, bx, by, 3.5):
                    add_prop("bench", bx, by, 0.134, ba, 1.0, 1, i % 3)
                    furn_pts.append((bx, by))
                    if side == 1:
                        tx, ty, ta = to_world_pt(side * 10.6, vy + 7.2, 90.0 * side)
                        if in_paving.contains(Point(tx, ty)):
                            add_prop("bin", tx, ty, 0.134, ta, 1.0, 1, 0)
                            furn_pts.append((tx, ty))

    # Extra campus benches & bins in Training/Jiagong courtyard (Pidu-0991), Canteen/Dorms (Pidu-1171) & Lakeside (Pidu-0811)
    for idx, (u, v, a) in enumerate((
        # Jiagong / Training courtyard (Pidu-0991)
        (-285.0, -118.0, 0.0), (-305.0, -124.0, 0.0), (-325.0, -130.0, 180.0), (-345.0, -120.0, 90.0),
        (-270.0, -108.0, -90.0), (-315.0, -142.0, 0.0),
        # Canteen (东肆餐厅) & Zhiyuanju dorm plaza (Pidu-1171)
        (265.0, 326.0, 0.0), (282.0, 326.0, 0.0), (305.0, 326.0, 0.0), (240.0, 345.0, 90.0),
        (255.0, 304.0, 180.0), (295.0, 304.0, 180.0),
        # Chen Yi Memorial lakeside promenade (Pidu-0811)
        (-102.0, 2.0, 0.0), (-68.0, 2.0, 0.0), (-56.0, 18.0, -90.0), (-118.0, -14.0, 90.0),
    )):
        x, y, ang = to_world_pt(u, v, a)
        pt = Point(x, y)
        if in_border.contains(pt) and not no_furn.contains(pt) and not in_asphalt.contains(pt) and spaced(furn_pts, x, y, 3.0):
            z_b = 0.134 if in_paving.contains(pt) else 0.02
            add_prop("bench", x, y, z_b, ang, 1.0, 1, idx % 3)
            furn_pts.append((x, y))
            if idx % 2 == 0:
                bx2, by2, _ = to_world_pt(u + 1.9, v, a)
                if in_border.contains(Point(bx2, by2)) and not no_furn.contains(Point(bx2, by2)) and not in_asphalt.contains(Point(bx2, by2)):
                    add_prop("bin", bx2, by2, z_b, ang, 1.0, 1, 0)

    # Academic courtyard seating & tree planters inside 德五楼 / 允明楼 / 文澄楼 courtyards (Cycle 5)
    for c_idx, (cx_c, cy_c, a_c, kind_t) in enumerate((
        # 允明楼 central courtyard
        (73.4, 71.0, 149.7, "osmanthus"), (63.0, 77.0, 149.7, "ginkgo"), (83.8, 65.0, 149.7, "osmanthus"),
        # 文澄楼 central courtyard
        (27.6, -30.9, 148.7, "ginkgo"), (37.5, -24.8, 148.7, "osmanthus"), (17.8, -36.9, 148.7, "osmanthus"),
        # 德五楼 north & south open courtyards
        (285.0, -92.0, 145.7, "osmanthus"), (285.0, -35.0, 145.7, "ginkgo"),
    )):
        pt_c = Point(cx_c, cy_c)
        if in_border.contains(pt_c) and not solid.buffer(3.2).contains(pt_c) and not water.buffer(1.2).contains(pt_c) and not asphalt.buffer(1.5).contains(pt_c):
            z_c = 0.134 if in_paving.contains(pt_c) else 0.02
            if spaced(tree_pts, cx_c, cy_c, 6.0):
                base = pit_height(pt_c)
                add_prop("treepit", cx_c, cy_c, base, a_c, 1.0, 1, 0)
                add_prop(kind_t, cx_c, cy_c, base+.066, rng.uniform(0, 360), 0.92, 1, c_idx % 3)
                tree_pts.append((cx_c, cy_c))
            # Paired stone courtyard benches flanking each planter
            rc = radians(a_c)
            for sb in (-1, 1):
                bx_c = cx_c + sb * 3.2 * cos(rc)
                by_c = cy_c + sb * 3.2 * sin(rc)
                bpt = Point(bx_c, by_c)
                if in_border.contains(bpt) and not no_furn.contains(bpt) and not in_asphalt.contains(bpt) and spaced(furn_pts, bx_c, by_c, 2.8):
                    add_prop("bench", bx_c, by_c, z_c, (a_c + (90.0 if sb > 0 else -90.0)) % 360.0, 1.0, 1, c_idx % 3)
                    furn_pts.append((bx_c, by_c))
                    furn_pts.append((bx2, by2))

    # Bollards framing Main Gate pedestrian entry & Library front terrace
    for side in (-1, 1):
        for k in range(5):
            x, y, a = to_world_pt(side * (9.0 + k * 2.2), -221.0)
            if in_paving.contains(Point(x, y)):
                add_prop("bollard", x, y, 0.134, a, 1.0, 1, 0)
        for k in range(6):
            x, y, a = to_world_pt(-20.0 + k * 8.0, -45.5)
            if in_paving.contains(Point(x, y)):
                add_prop("bollard", x, y, 0.134, a, 1.0, 1, 0)

    # Streetlights along internal campus roads
    for hw, ls in road_lines:
        if hw not in ("residential", "service"):
            continue
        length = ls.length
        if length < 24.0:
            continue
        steps = int(length / 28.0)
        for k in range(1, steps):
            s_d = k * 28.0
            p0 = ls.interpolate(s_d)
            p1 = ls.interpolate(min(length, s_d + 1.0))
            dx, dy = p1.x - p0.x, p1.y - p0.y
            ln = max(1e-4, hypot(dx, dy))
            nx, ny = -dy / ln, dx / ln
            lx, ly = p0.x + nx * 4.2, p0.y + ny * 4.2
            pt = Point(lx, ly)
            if in_border.contains(pt) and not no_furn.contains(pt) and not in_asphalt.contains(pt) and spaced(lamp_pts, lx, ly, 20.0):
                ang = degrees(atan2(ny, nx)) + 90.0
                add_prop("lamp", lx, ly, 0.08, ang, 1.0, 1, 0)
                lamp_pts.append((lx, ly))

    # Wayfinding signs & noticeboards (校园导视牌与公告栏) at key academic, training & canteen plazas
    for idx, (u, v, a) in enumerate((
        (-13.5, -218.0, 90.0), (13.5, -218.0, -90.0),
        (-28.0, -52.0, 0.0), (28.0, -52.0, 0.0),
        (-65.0, -140.0, -90.0), (68.0, -130.0, 90.0),
        (-64.0, -24.0, 90.0),
        # Training / Jiagong & Canteen / Dorms wayfinding signs
        (-278.0, -114.0, 0.0), (-336.0, -146.0, 180.0),
        (256.0, 326.0, 0.0), (318.0, 326.0, 0.0), (242.0, 304.0, 90.0),
    )):
        x, y, ang = to_world_pt(u, v, a)
        pt = Point(x, y)
        if in_border.contains(pt) and not no_furn.contains(pt) and not in_asphalt.contains(pt):
            z_s = 0.134 if in_paving.contains(pt) else 0.02
            add_prop("notice", x, y, z_s, ang, 1.0, 1, idx % 6)
            furn_pts.append((x, y))

    # Dense Bicycle & E-Bike (Scooter) Parking Rows + Shelters near Canteen, Dorms, Training & Library
    for idx, (u, v, a) in enumerate((
        (-42.0, -48.0, 0.0), (42.0, -48.0, 0.0),
        (-64.0, -100.0, 90.0), (64.0, -100.0, -90.0),
        (68.0, 10.0, -90.0),
        # Canteen (东肆餐厅) & Zhiyuanju dorm e-bike/bike rows (clearly visible in Pidu-1171!)
        (252.0, 330.0, 0.0), (260.0, 330.0, 0.0), (314.0, 330.0, 0.0), (322.0, 330.0, 0.0),
        (238.0, 358.0, 90.0), (238.0, 368.0, 90.0), (235.0, 345.0, 0.0),
        (165.0, 220.0, 0.0), (245.0, 296.0, 0.0), (255.0, 296.0, 0.0), (288.0, 296.0, 0.0),
        # Jiagong / Training (甲工楼与实训中心) bike/e-bike rows (clearly visible in Pidu-0991!)
        (-255.0, -145.0, 0.0), (-296.0, -108.0, 0.0), (-306.0, -108.0, 0.0),
        (-336.0, -138.0, 0.0), (-346.0, -138.0, 0.0), (-268.0, -125.0, 90.0),
    )):
        x, y, ang = to_world_pt(u, v, a)
        pt = Point(x, y)
        if not (in_border.contains(pt) and not no_furn.contains(pt) and not in_asphalt.contains(pt)):
            continue
        z_r = 0.134 if in_paving.contains(pt) else 0.02
        add_prop("rack", x, y, z_r, ang, 1.0, 1, 0)
        if idx % 2 == 0:
            add_prop("shelter", x, y, z_r, ang, 1.0, 1, 0)
        rad = radians(ang)
        for slot in range(-3, 4):
            if rng.random() < 0.18:
                continue
            bx = x + slot * 0.68 * cos(rad)
            by = y + slot * 0.68 * sin(rad)
            if not no_furn.contains(Point(bx, by)):
                add_prop("bike" if slot % 2 == 0 else "scooter", bx, by, z_r, ang + rng.uniform(-6, 6), 1.0, 1, rng.randrange(6))

    # Parked cars cleanly inside real OSM campus parking lots (770603786 & 770603807)
    car_pts = []
    for pg in parking_polys:
        mrr = pg.minimum_rotated_rectangle
        c = list(mrr.exterior.coords)
        w = Point(c[0]).distance(Point(c[1]))
        d = Point(c[1]).distance(Point(c[2]))
        ang = degrees(atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))
        if w < d:
            w, d = d, w
            ang += 90.0
        cx, cy = mrr.centroid.x, mrr.centroid.y
        rad = radians(ang)
        cols = max(2, int((w - 8.0) / 3.2))
        rows_n = max(1, int((d - 10.0) / 10.5))
        for ri in range(rows_n):
            off_y = (ri - (rows_n - 1) * 0.5) * 10.5
            for ci in range(cols):
                off_x = (ci - (cols - 1) * 0.5) * 3.1
                px = cx + off_x * cos(rad) - off_y * sin(rad)
                py = cy + off_x * sin(rad) + off_y * cos(rad)
                pt = Point(px, py)
                if pg.buffer(-2.6).contains(pt) and not solid.buffer(2.0).contains(pt):
                    marks.append([round(px, 3), round(py, 3), 0.12, 4.8, round(ang, 2), "roadpaint", 0.080])
                    if rng.random() < 0.62 and spaced(car_pts, px, py, 2.8):
                        add_prop("car", px, py, 0.075, ang + (0.0 if ri % 2 == 0 else 180.0), 1.0, 1, rng.randrange(8))
                        car_pts.append((px, py))

    # =========================================================================
    # 7. CRISP ROAD LANE MARKINGS, ZEBRA CROSSWALKS & STOP BARS
    # =========================================================================
    # 7a. The filmed gate apron is clear between the two rows of stone
    # spheres. Only the flanking lanes carry arrows, installed in pidu_gate.
    for side in (-1, 1):
        x, y, ang = to_world_pt(side * 19.6, -247.0, 0.0)
        if in_asphalt.contains(Point(x, y)):
            marks.append([x, y, 0.16, 18.0, ang, "roadpaint", 0.080])
    # Double-yellow centerline + white dashed traffic lanes + edge lines along Zhongxin Avenue (east-west!)
    for ku in range(-18, 19):
        u_seg = ku * 9.0
        for dy_c in (-0.22, 0.22):
            x, y, ang = to_world_pt(u_seg, -266.2 + dy_c, 0.0)
            if in_asphalt.contains(Point(x, y)):
                marks.append([x, y, 8.8, 0.15, ang, "yellowline", 0.080])
        for v_lane in (-261.2, -271.2):
            x, y, ang = to_world_pt(u_seg, v_lane, 0.0)
            if in_asphalt.contains(Point(x, y)):
                marks.append([x, y, 4.2, 0.15, ang, "roadpaint", 0.080])
        for v_edge in (-257.6, -274.8):
            if abs(u_seg) > 19.0 or v_edge < -265.0:
                x, y, ang = to_world_pt(u_seg, v_edge, 0.0)
                if in_asphalt.contains(Point(x, y)):
                    marks.append([x, y, 8.8, 0.16, ang, "roadpaint", 0.080])

    # 7b. Campus crosswalks and white dashes follow the surveyed centreline.
    def add_crosswalk(u, v, ang_local, width=6.0):
        n_bars = max(4, int(width / 0.95))
        r_loc = radians(ang_local)
        ca, sa = cos(r_loc), sin(r_loc)
        for bi in range(n_bars):
            off = (bi - (n_bars - 1) * 0.5) * 0.92
            wx, wy, wa = to_world_pt(u + off * ca, v + off * sa, ang_local)
            if in_asphalt.contains(Point(wx, wy)):
                marks.append([wx, wy, 0.42, 3.2, wa, "roadpaint", 0.080])

    # Key campus pedestrian crosswalks (axis crossings, Library, Canteen 东肆餐厅, Dorms)
    for u_cw, v_cw, a_cw, w_cw in (
        (-54.25, -170.0, 0.0, 6.2), (54.25, -170.0, 0.0, 6.2),
        (-54.25, -62.0, 0.0, 6.2), (54.25, -62.0, 0.0, 6.2),
        (288.0, 315.0, 90.0, 6.4), (242.0, 315.0, 90.0, 6.4), (235.0, 342.0, 0.0, 5.8),
    ):
        add_crosswalk(u_cw, v_cw, a_cw, w_cw)

    gate_x, gate_y, gate_yaw = to_world_pt(0., -229.)
    forecourt = rect(gate_x, gate_y, 48., 54., gate_yaw)
    for hw, ls in road_lines:
        if hw not in ("residential", "service"):
            continue
        length = ls.length
        if length < 28.0:
            continue
        n_dash = int(length / 9.5)
        for k in range(1, n_dash):
            sd = k * 9.5
            p0 = ls.interpolate(sd)
            p1 = ls.interpolate(min(length, sd + 1.5))
            if not in_border.contains(p0) or not in_asphalt.contains(p0):
                continue
            dx, dy = p1.x - p0.x, p1.y - p0.y
            if hypot(dx, dy) < 0.2:
                continue
            ang = degrees(atan2(dy, dx))
            outline = rect(p0.x, p0.y, 3.63, .15, ang)
            if asphalt.contains(outline) and not forecourt.intersects(outline):
                marks.append([round(p0.x, 3), round(p0.y, 3), 3.6, .13, round(ang, 2), "roadpaint", .080])
            # Periodic pedestrian zebra crossing near midpoints of long campus avenues
            if length > 70.0 and k == n_dash // 2:
                nx, ny = -dy / hypot(dx, dy), dx / hypot(dx, dy)
                for bi in range(-2, 3):
                    cx_b = p0.x + nx * (bi * 0.90)
                    cy_b = p0.y + ny * (bi * 0.90)
                    if in_asphalt.contains(Point(cx_b, cy_b)):
                        marks.append([round(cx_b, 3), round(cy_b, 3), 2.8, 0.38, round(ang, 2), "roadpaint", 0.080])

    lane_details(marks, road_lines, asphalt, border, parking_polys, forecourt)
    out = {
        "plan_sha256": plan_sha256,
        "city_count": city_count,
        "props": props,
        "extra": extra,
        "marks": marks,
    }
    DRESS_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    counts = Counter(p[0] for p in props)
    print(f"Pidu dressing.json compiled: {len(props)} props ({city_count} city-edge), {len(marks)} markings, sha256={plan_sha256[:12]}...")
    print("Prop counts:", dict(counts))


if __name__ == "__main__":
    dress()
