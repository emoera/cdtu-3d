"""Extract and prepare the full 6 km x 6 km Yibin University Town & Science Innovation City.

Input: a local OSM API / Overpass XML covering the 6 km x 6 km GLO-30 extent
(approx. 104.659..104.723 E, 28.804..28.860 N). Writes data/yibin/survey/university_town.json.

Only this preparation script requires Shapely and pyproj; runtime Blender building
in src/yibin_university_town.py needs only standard Python + NumPy + bpy.
"""
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from pyproj import Transformer
from shapely import LineString, Point, Polygon, box
from shapely.affinity import rotate, translate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import yibin_east_bank as east
import yibin_outskirts as out_mod
import yibin_southwest as sw_mod

SURVEY = ROOT / 'data/yibin/survey'
OUT_PATH = SURVEY / 'university_town.json'
DOMAIN = box(-2994.0, -2994.0, 2994.0, 2994.0)
ROAD_WIDTH = {
    'motorway': 14.0,
    'trunk': 13.0,
    'primary': 12.2,
    'secondary': 11.4,
    'tertiary': 8.2,
    'motorway_link': 7.5,
    'trunk_link': 7.2,
    'primary_link': 7.0,
    'secondary_link': 6.6,
    'residential': 5.8,
    'unclassified': 6.4,
    'service': 4.8,
    'footway': 2.6,
    'path': 2.2,
}


def ease(value):
    t = np.clip(value, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def parts(geom):
    if geom is None or geom.is_empty:
        return
    if hasattr(geom, 'geoms'):
        for g in geom.geoms:
            yield from parts(g)
    else:
        yield geom


def poly_parts(geom, min_area=1.0):
    for g in parts(geom):
        if isinstance(g, Polygon) and g.is_valid and g.area >= min_area:
            yield g


def triangulate_poly(shape):
    """Return CCW exterior ring, CW interior rings, and triangle index list."""
    p = sh.orient_polygons(sh.set_precision(shape.buffer(0), 0.01))
    if isinstance(p, sh.MultiPolygon):
        p = max(p.geoms, key=lambda g: g.area)
    rings = [list(r.coords[:-1]) for r in (p.exterior, *p.interiors)]
    flat = [pt for ring in rings for pt in ring]
    ids = {pt: i for i, pt in enumerate(flat)}
    faces = []
    for tri in sh.constrained_delaunay_triangles(p).geoms:
        if tri.area > 1e-4:
            coords = list(sh.orient_polygons(tri).exterior.coords[:-1])
            if all(c in ids for c in coords):
                faces.append([ids[c] for c in coords])
    r0 = [[round(x, 2), round(y, 2)] for x, y in rings[0]]
    holes = [[[round(x, 2), round(y, 2)] for x, y in r] for r in rings[1:]]
    return r0, faces, holes


def cut_on_grid(polygon):
    """Cut a 2D surface along the 30 m GLO-30 SW-NE triangulation grid."""
    if polygon is None or polygon.is_empty:
        return [[], []]
    clean = sh.union_all([p for p in poly_parts(polygon.buffer(0), 0.2)])
    if clean is None or clean.is_empty:
        return [[], []]
    minx, miny, maxx, maxy = clean.bounds
    x0 = max(-3000.0, math.floor(minx / 30.0) * 30.0)
    y0 = max(-3000.0, math.floor(miny / 30.0) * 30.0)
    x1 = min(3000.0, math.ceil(maxx / 30.0) * 30.0)
    y1 = min(3000.0, math.ceil(maxy / 30.0) * 30.0)
    xs = np.arange(x0, x1, 30.0)
    ys = np.arange(y0, y1, 30.0)
    if len(xs) == 0 or len(ys) == 0:
        return [[], []]
    gx, gy = np.meshgrid(xs, ys)
    p = np.stack((gx, gy), axis=-1).reshape(-1, 1, 2)
    grid = sh.polygons(
        np.vstack((p + [[0, 0], [30, 0], [30, 30]], p + [[0, 0], [30, 30], [0, 30]]))
    )
    sh.prepare(clean)
    cells = grid[sh.intersects(clean, grid)]
    if len(cells) == 0:
        return [[], []]
    clipped = sh.intersection(cells, sh.set_precision(clean, 0.02), grid_size=0.02)
    tris = sh.get_parts(sh.constrained_delaunay_triangles(clipped))
    tris = sh.orient_polygons(tris[sh.area(tris) > 0.01])
    if len(tris) == 0:
        return [[], []]
    coords = sh.get_coordinates(tris).reshape(-1, 4, 2)[:, :3]
    v, f = np.unique(np.round(coords.reshape(-1, 2), 2), axis=0, return_inverse=True)
    return [v.tolist(), f.reshape(-1, 3).tolist()]


def load_osm(xml_path, crs):
    raw = ET.parse(xml_path)
    root = raw.getroot()
    conv = Transformer.from_crs(4326, crs, always_xy=True)
    nodes = {}
    node_tags = {}
    for n in root.findall('node'):
        nid = int(n.get('id'))
        x, y = conv.transform(float(n.get('lon')), float(n.get('lat')))
        nodes[nid] = (x, y)
        tags = {kv.get('k'): kv.get('v') for kv in n.findall('tag')}
        if tags:
            node_tags[nid] = tags
    ways = {}
    for w in root.findall('way'):
        wid = int(w.get('id'))
        refs = [int(nd.get('ref')) for nd in w.findall('nd')]
        pts = [nodes[r] for r in refs if r in nodes]
        if len(pts) < 2:
            continue
        tags = {kv.get('k'): kv.get('v') for kv in w.findall('tag')}
        ways[wid] = (tags, pts, refs)
    return nodes, node_tags, ways


def parcel_blocks(parcel, occupied, next_id, district, kind, count_range, size_xy, spacing, angle_deg, floors_fn):
    """Place neat courtyard/tower blocks inside an OSM landuse parcel without overlaps."""
    created = []
    if parcel is None or parcel.is_empty:
        return created, next_id
    cx, cy = parcel.centroid.x, parcel.centroid.y
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # Project parcel vertices to local frame to get grid bounds
    pts = list(parcel.exterior.coords)
    us = [(x - cx) * ca + (y - cy) * sa for x, y in pts]
    vs = [-(x - cx) * sa + (y - cy) * ca for x, y in pts]
    w, d = size_xy
    su, sv = spacing
    u_vals = np.arange(min(us) + w * 0.6, max(us) - w * 0.6, su)
    v_vals = np.arange(min(vs) + d * 0.6, max(vs) - d * 0.6, sv)
    max_count = count_range[1]
    for iv, v in enumerate(v_vals):
        for iu, u in enumerate(u_vals):
            if len(created) >= max_count:
                break
            x = cx + u * ca - v * sa
            y = cy + u * sa + v * ca
            rect = rotate(box(x - w / 2, y - d / 2, x + w / 2, y + d / 2), angle_deg, origin=(x, y))
            if not parcel.buffer(-4.0).contains(rect):
                continue
            if not DOMAIN.buffer(-12.0).contains(rect):
                continue
            if occupied.intersects(rect.buffer(5.5)):
                continue
            fl = floors_fn(iu, iv, len(created))
            created.append((next_id, district, kind, fl, rect))
            occupied = occupied.union(rect)
            next_id -= 1
    return created, next_id, occupied


def build_avoid(shapes):
    """Build 1 m row-binned horizontal exclusion intervals for yibin_outskirts.exclude()."""
    union = sh.union_all([g for g in shapes if g is not None and not g.is_empty])
    if union is None or union.is_empty:
        return {}
    buffered = union.buffer(2.5, quad_segs=2).intersection(box(-3000.0, -3000.0, 3000.0, 3000.0))
    minx, miny, maxx, maxy = buffered.bounds
    y0 = max(-3000, int(math.floor(miny)))
    y1 = min(3000, int(math.ceil(maxy)))
    sh.prepare(buffered)
    avoid = {}
    # Vectorize scanlines in batches of 500
    ys = np.arange(y0, y1 + 1, dtype=float)
    lines = sh.linestrings(
        np.stack(
            [
                np.column_stack((np.full_like(ys, minx - 2.0), ys)),
                np.column_stack((np.full_like(ys, maxx + 2.0), ys)),
            ],
            axis=1,
        )
    )
    hits = sh.intersection(buffered, lines)
    for y_int, seg in zip(ys.astype(int), hits):
        if seg.is_empty:
            continue
        spans = []
        for part in parts(seg):
            if isinstance(part, LineString) and part.length > 0.05:
                xs = [c[0] for c in part.coords]
                spans.append([round(math.floor(min(xs) * 10.0) / 10.0, 1), round(math.ceil(max(xs) * 10.0) / 10.0, 1)])
        if spans:
            spans.sort()
            merged = [spans[0]]
            for a, b in spans[1:]:
                if a <= merged[-1][1] + 0.5:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            avoid[str(int(y_int))] = merged
    return avoid


def generate(xml_path: Path):
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    out_data = json.loads((SURVEY / 'outskirts.json').read_text(encoding='utf8'))
    sw_data = json.loads((SURVEY / 'southwest.json').read_text(encoding='utf8'))
    dsm_data = json.loads((SURVEY / 'dsm.json').read_text(encoding='utf8'))

    crs = out_data['crs']
    campus = Polygon(plan['outline']).buffer(0)

    # Existing geometry sets (never overlap any of these!)
    existing_out_ids = {b[0] for b in out_data['blocks']}
    existing_sw_ids = {b[0] for b in sw_data['blocks']}
    existing_block_polys = [Polygon(b[2]).buffer(0) for b in out_data['blocks']] + [
        Polygon(b[2], b[4:]).buffer(0) for b in sw_data['blocks']
    ]
    existing_blocks = sh.union_all(existing_block_polys)

    existing_field_ids = {f[0] for f in out_data['fields']} | {f[0] for f in sw_data['fields']}
    existing_field_polys = [Polygon(f[2]).buffer(0) for f in out_data['fields']] + [
        Polygon(f[2], f[4:]).buffer(0) for f in sw_data['fields']
    ]
    existing_fields = sh.union_all(existing_field_polys)

    existing_water_ids = {w[0] for w in sw_data['water']}
    existing_water_polys = [Polygon(t) for t in out_data['streams']] + [
        Polygon(w[2], w[4:]).buffer(0) for w in sw_data['water']
    ]
    existing_water = sh.union_all(existing_water_polys)

    out_paved_polys = [
        Polygon(t) for key in ('roads', 'walks', 'yards') for t in out_data[key]
    ] + [LineString(ext).buffer(9.5, quad_segs=2) for ext in east.EXTENSIONS]
    sw_road_polys = [Polygon([sw_data['road'][0][i] for i in f]) for f in sw_data['road'][1]]
    sw_path_polys = [Polygon([sw_data['path'][0][i] for i in f]) for f in sw_data['path'][1]]
    existing_paved = sh.union_all(out_paved_polys + sw_road_polys + sw_path_polys)

    nodes, node_tags, ways = load_osm(xml_path, crs)

    def way_poly(wid):
        if wid not in ways:
            return None
        pts = ways[wid][1]
        if len(pts) < 4 or pts[0] != pts[-1]:
            return None
        p = Polygon(pts).buffer(0).intersection(DOMAIN)
        return p if not p.is_empty else None

    # Named campus / district polygons
    zones = {
        'cisu': way_poly(849081799),       # 成都外国语学院宜宾校区
        'ybu': way_poly(849081798),        # 宜宾学院临港校区
        'cdut': way_poly(849081800),       # 成都理工大学宜宾校区
        'suse': way_poly(698026920),       # 四川轻化工大学宜宾校区
        'xihua': way_poly(870022899),      # 西华大学宜宾校区
        'swu': way_poly(1237724624),       # 西南大学宜宾研究院
        'bantai': way_poly(1231620457),    # 邦泰·大学路一号
        'k12': way_poly(1237724619),       # 三江新区K12国际精品学校
        'hongtong1': way_poly(1238784889), # 鸿通·大学府（西）
        'hongtong2': way_poly(1238784891), # 鸿通·大学府（东）
        'medical': way_poly(1238784892),   # 三江新区医疗服务中心
        'kcc1': way_poly(615696279),       # 领歌智谷产业园一期
        'kcc2': way_poly(1075696360),      # 智轨产业园地块
        'comm1': way_poly(1280194220),     # 大学城商业街
        'research1': way_poly(615193788),  # 西部绿色食品商贸城 / 科创城西区
        'research2': way_poly(615696280),  # 机械装备贸易城 / 科创城东区
        'bamboo_park': way_poly(1367618092), # 竹文化生态公园
        'park_k12': way_poly(1238784890),
        'park_ybu': way_poly(1238784898),
        'park_suse': way_poly(1239556461),
    }

    # --- 1. Extract ALL new real OSM buildings ---
    raw_blocks = []
    block_union = sh.GeometryCollection()
    for wid, (t, pts, _) in sorted(ways.items()):
        is_bldg = 'building' in t or t.get('amenity') == 'college' or wid in (1204664873, 1204664874)
        if not is_bldg or len(pts) < 4 or pts[0] != pts[-1]:
            continue
        if wid in existing_out_ids or wid in existing_sw_ids:
            continue
        p = Polygon(pts).buffer(0).intersection(DOMAIN)
        if p.is_empty or not isinstance(p, (Polygon, sh.MultiPolygon)):
            continue
        if isinstance(p, sh.MultiPolygon):
            p = max(p.geoms, key=lambda g: g.area)
        if p.area < 45.0:
            continue
        if p.intersection(campus).area > 0.05:
            continue
        if p.intersection(existing_blocks).area > 0.5:
            continue
        if p.intersection(block_union).area > 0.05:
            p = p.difference(block_union.buffer(0.05))
            if p.is_empty or p.area < 45.0:
                continue
            if isinstance(p, sh.MultiPolygon):
                p = max(p.geoms, key=lambda g: g.area)
        # Classify district & kind
        c = p.centroid
        district = 'other'
        for dname in ('cisu', 'ybu', 'cdut', 'suse', 'xihua', 'bantai', 'kcc1', 'kcc2'):
            zp = zones.get(dname)
            if zp is not None and zp.contains(c):
                district = 'kcc' if dname.startswith('kcc') else dname
                break
        btag = t.get('building', '')
        if wid in (1204664873, 1204664874):
            kind = 'sports'
        elif wid == 1204448861:
            kind = 'library'
        elif wid == 1204448858:
            kind = 'gym'
        elif wid == 1204448860:
            kind = 'auditorium'
        elif wid == 1204448870:
            kind = 'corridor'
        elif wid in (1230333623, 1230333624, 1230333625):
            kind = 'tower'
        elif btag == 'dormitory' or '宿舍' in t.get('name', '') or '公寓' in t.get('name', ''):
            kind = 'dormitory'
        elif district == 'bantai':
            kind = 'residential'
        elif district == 'kcc' or btag == 'industrial':
            kind = 'industrial'
        elif district in ('cisu', 'ybu', 'cdut', 'suse', 'xihua'):
            kind = 'university'
        else:
            kind = btag if btag and btag != 'yes' else 'commercial'

        # Parse or estimate storeys
        lvl_str = t.get('building:levels', '')
        try:
            floors = max(1, int(float(lvl_str)))
        except ValueError:
            if kind == 'library':
                floors = 6
            elif kind == 'tower' and district == 'cisu':
                floors = 18  # TJAD 3 slender 18F pure-white towers
            elif kind == 'gym' and district == 'cisu':
                floors = 3   # 1.65万㎡ pure-white folded-plate Comprehensive Gym
            elif kind == 'auditorium' and district == 'cisu':
                floors = 4   # warm bronze-topped curved Auditorium right of library
            elif kind == 'corridor' and district == 'cisu':
                floors = 4   # curved white U-shaped shared ring corridor
            elif kind == 'sports':
                floors = 2
            elif kind == 'dormitory':
                floors = 6
            elif kind == 'residential':
                floors = 16 if p.area > 1000 else 14
            elif kind == 'industrial':
                floors = 3 if p.area > 2200 else 4
            elif district == 'cisu':
                floors = 5 if p.area > 3200 else 4 if p.area > 1500 else 3
            elif district == 'suse':
                floors = 6
            else:
                floors = 5 if p.area > 2500 else 4
        raw_blocks.append((wid, district, kind, floors, p))
        block_union = block_union.union(p)

    # --- 2. Extract ALL new real OSM sports fields ---
    fields = []
    field_polys = []
    for wid, (t, pts, _) in sorted(ways.items()):
        le = t.get('leisure')
        if le not in ('pitch', 'track') or len(pts) < 4 or pts[0] != pts[-1]:
            continue
        if wid in existing_field_ids:
            continue
        p = Polygon(pts).buffer(0).intersection(DOMAIN)
        if p.is_empty or p.area < 80.0:
            continue
        if isinstance(p, sh.MultiPolygon):
            p = max(p.geoms, key=lambda g: g.area)
        if p.intersection(campus).area > 0.1 or p.intersection(existing_fields).area > 5.0:
            continue
        if p.intersection(existing_blocks).area > 1.0 or p.intersection(block_union).area > 1.0:
            continue
        sport = t.get('sport', 'running' if le == 'track' else 'pitch')
        # Avoid overlapping soccer pitch inside running track: keep both with distinct z offset at build time,
        # OR check cleanly! Here tracks & nested soccer pitches are allowed (like southwest.json).
        c = p.centroid
        district = 'other'
        for dname in ('cisu', 'ybu', 'cdut', 'suse', 'k12'):
            zp = zones.get(dname)
            if zp is not None and zp.contains(c):
                district = dname
                break
        fields.append((wid, sport, district, p))
        field_polys.append(p)
    new_fields_union = sh.union_all(field_polys) if field_polys else sh.GeometryCollection()

    # --- 3. Extract ALL new real OSM water bodies & rivers ---
    water_polys_raw = []
    water_targets = []  # (polygon, flat_z_or_None)
    # Lakes & reservoirs
    lake_ids = (1157152275, 1280162906, 685190062, 685186241, 1578873559, 685190063, 798770372, 1414190407)
    for wid in lake_ids:
        if wid in existing_water_ids or wid not in ways:
            continue
        p = way_poly(wid)
        if p is None or p.is_empty:
            continue
        rem = p.difference(existing_water.buffer(0.4)).difference(campus.buffer(1.0))
        rem = rem.difference(existing_blocks.buffer(0.5)).difference(block_union.buffer(0.5))
        rem = rem.difference(existing_paved.buffer(0.4))
        for sub in poly_parts(rem, 60.0):
            water_polys_raw.append((wid, 'lake', sub))
            water_targets.append((wid, sub))
    # Rivers & streams outside existing water
    for wid, (t, pts, _) in sorted(ways.items()):
        ww = t.get('waterway')
        if ww not in ('river', 'stream'):
            continue
        line = LineString(pts).intersection(DOMAIN)
        if line.is_empty or line.length < 10.0:
            continue
        width = 14.0 if ww == 'river' else 6.0
        buf = line.buffer(width / 2.0, quad_segs=2)
        buf = buf.difference(existing_water.buffer(0.5)).difference(campus.buffer(2.0))
        buf = buf.difference(existing_paved.buffer(0.5)).difference(existing_blocks.buffer(1.0))
        buf = buf.difference(block_union.buffer(1.0)).difference(existing_fields.buffer(1.0))
        buf = buf.difference(new_fields_union.buffer(1.0))
        already_lakes = sh.union_all([g for _, _, g in water_polys_raw]) if water_polys_raw else sh.GeometryCollection()
        buf = buf.difference(already_lakes.buffer(0.3))
        for sub in poly_parts(buf, 30.0):
            water_polys_raw.append((wid, ww, sub))

    new_water_union = sh.union_all([g for _, _, g in water_polys_raw]) if water_polys_raw else sh.GeometryCollection()

    # --- 4. Smooth Terrain Grading (`grade`) ---
    # Compute exact protected mask so ZERO 30 m cell corners touching CDTU, outskirts,
    # or southwest geometry are modified (keeps check_yibin_outskirts & yibin_southwest --check < 1 mm!).
    import yibin_junctions as junctions_mod

    plan_tmp = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    z_tmp = plan_tmp['relief']['z']
    for r_i, c_i, h_i in out_mod._model()['grade']:
        z_tmp[r_i][c_i] = h_i
    east.form_roadbed(z_tmp)
    junctions_mod.apply(plan_tmp)
    z_base = np.asarray(plan_tmp['relief']['z'], dtype=float).copy()
    z_with_sw = z_base.copy()
    sw_mod.terrace(z_with_sw, *(np.zeros_like(z_with_sw) for _ in range(3)))

    j_idx, i_idx = np.indices((201, 201))
    gx = (i_idx - 100) * 30.0
    gy = (j_idx - 100) * 30.0
    grid_pts = sh.points(gx, gy)

    # Exact minimal protected geometry: campus + all outskirts/southwest actual surfaces, blocks, fields, water
    # (does NOT lock the outer southwest feather halo, which previously froze the hill inside CISU's running track).
    out_axes_buf = [LineString(g).buffer(w / 2.0 + 3.0) for _, _, w, g in out_data['axes']]
    protected = sh.union_all([
        campus.buffer(2.0),
        existing_paved,
        existing_water,
        existing_fields,
        existing_blocks,
        *out_axes_buf,
    ])
    sh.prepare(protected)
    d_prot = sh.distance(protected, grid_pts)
    # Zero edits within 43 m of any protected geometry (covers 30*sqrt(2) = 42.43 m cell diagonal!)
    allow_mask = ease((d_prot - 43.0) / 38.0)

    z_new = z_base.copy()

    def sample_z_stats(poly, z_grid, pct=50.0):
        coords = list(poly.exterior.coords)
        zs = []
        for x, y in coords:
            u = np.clip((x + 3000.0) / 30.0, 0, 199.999)
            v = np.clip((y + 3000.0) / 30.0, 0, 199.999)
            i, j = int(u), int(v)
            zs.append(z_grid[j, i])
        return float(np.percentile(zs, pct))

    # 4a. Major University Town campus & industrial parcels
    terrace_specs = []
    if zones['cisu'] is not None:
        cisu_z = np.clip(-5.5 + (gy + 1400.0) * 0.004, -8.0, -5.0)
        terrace_specs.append((zones['cisu'], cisu_z, 85.0))
    if zones['k12'] is not None:
        terrace_specs.append((zones['k12'], np.full_like(z_base, -7.2), 75.0))
    for k in ('bantai', 'hongtong1'):
        if zones[k] is not None:
            terrace_specs.append((zones[k], np.full_like(z_base, 4.8), 80.0))
    for k in ('hongtong2', 'medical'):
        if zones[k] is not None:
            terrace_specs.append((zones[k], np.full_like(z_base, -4.5), 75.0))
    for k in ('kcc1', 'kcc2', 'research1', 'research2'):
        if zones[k] is not None:
            terrace_specs.append((zones[k], np.full_like(z_base, -6.2), 85.0))

    for poly, target_grid, feather in terrace_specs:
        d = sh.distance(poly, grid_pts)
        w = ease((feather - d) / feather) * allow_mask
        z_new = z_new * (1.0 - w) + target_grid * w

    # 4b. Flatten DEM pads under EVERY UT sports field (34 m flat pad + 55 m feather)
    # so zero green terrain pokes through tracks, soccer pitches, or basketball courts!
    field_target_z = {}
    # Resolve parent running tracks first so nested soccer pitches share the exact track datum
    for wid, sport, dist, poly in sorted(fields, key=lambda r: 0 if r[1] == 'running' else 1):
        if wid == 1204448055:
            fz = -7.8  # CISU 400m running track — blends smoothly into Daxue Rd & CISU terrace
        elif wid in (1280201955, 1280201956):
            fz = -7.2  # K12 400m running track & nested soccer infield
        else:
            parent_z = None
            for p_wid, p_z in field_target_z.items():
                p_poly = next(g for i0, _, _, g in fields if i0 == p_wid)
                if p_poly.contains(poly.centroid):
                    parent_z = p_z
                    break
            fz = parent_z if parent_z is not None else sample_z_stats(poly, z_new, 50.0)
        field_target_z[wid] = fz
        pad = poly.buffer(34.0, quad_segs=3)
        d = sh.distance(pad, grid_pts)
        w = ease((55.0 - d) / 55.0) * allow_mask
        z_new = z_new * (1.0 - w) + fz * w

    # 4c. Flatten DEM basin pads under EVERY UT lake/pond (38 m flat pad + 75 m feather)
    # so hillside ponds sit dead-level in natural basins without angular cliff cuts!
    for wid, poly in water_targets:
        if wid == 1157152275:
            lz = -7.6   # CISU lake
        elif wid == 1578873559:
            lz = -3.2   # KCC lower-left basin pond
        elif wid in (1280162906, 685190062):
            lz = 0.0    # matches outskirts water datum
        else:
            lz = sample_z_stats(poly, z_with_sw, 25.0)
        pad = poly.buffer(38.0, quad_segs=3)
        d = sh.distance(pad, grid_pts)
        w = ease((75.0 - d) / 75.0) * allow_mask
        z_new = z_new * (1.0 - w) + lz * w

    # Enforce strictly ZERO change wherever d_prot < 43 m
    z_new = np.where(d_prot < 43.0, z_base, z_new)
    grade_edits = [
        [int(r), int(c), round(float(z_new[r, c]), 3)]
        for r, c in zip(*np.nonzero(np.abs(z_new - z_base) > 0.001))
    ]

    # Compute final combined DEM (outskirts + UT + southwest) & local terrain slope in degrees
    z_final = z_new.copy()
    sw_mod.terrace(z_final, *(np.zeros_like(z_final) for _ in range(3)))
    gy_grad, gx_grad = np.gradient(z_final, 30.0)
    slope_deg = np.degrees(np.arctan(np.hypot(gx_grad, gy_grad)))

    urban_zones = sh.union_all([
        campus.buffer(120.0),
        *[z.buffer(65.0) for z in zones.values() if z is not None],
    ]).intersection(DOMAIN)
    sh.prepare(urban_zones)

    def sample_slope_elev(x, y):
        u = np.clip((x + 3000.0) / 30.0, 0.0, 199.999)
        v = np.clip((y + 3000.0) / 30.0, 0.0, 199.999)
        i, j = int(u), int(v)
        s, t = u - i, v - j
        sl = (
            slope_deg[j, i] * (1 - s) * (1 - t)
            + slope_deg[j, i + 1] * s * (1 - t)
            + slope_deg[j + 1, i] * (1 - s) * t
            + slope_deg[j + 1, i + 1] * s * t
        )
        ez = (
            z_final[j, i] * (1 - s) * (1 - t)
            + z_final[j, i + 1] * s * (1 - t)
            + z_final[j + 1, i] * (1 - s) * t
            + z_final[j + 1, i + 1] * s * t
        )
        return float(sl), float(ez)

    def filter_road_by_slope(line, hw):
        """Split a road/path into <=15 m sub-segments and drop steep hillside ribbon segments."""
        kept_lines = []
        is_minor = hw in ('footway', 'path', 'service', 'unclassified', 'residential')
        for part in parts(line):
            if not isinstance(part, LineString) or part.length < 2.0:
                continue
            n_seg = max(1, int(math.ceil(part.length / 15.0)))
            pts_s = [part.interpolate(k / n_seg, normalized=True) for k in range(n_seg + 1)]
            run = []
            for p0, p1 in zip(pts_s, pts_s[1:]):
                mx, my = (p0.x + p1.x) * 0.5, (p0.y + p1.y) * 0.5
                sl, ez = sample_slope_elev(mx, my)
                in_urb = bool(sh.contains_xy(urban_zones, mx, my))
                if in_urb:
                    ok = sl <= (16.0 if is_minor else 17.5)
                else:
                    if is_minor:
                        ok = sl <= 13.5 and ez <= 25.0
                    elif hw == 'tertiary':
                        ok = sl <= 15.0 and ez <= 32.0
                    else:
                        ok = sl <= 15.5 and not (ez > 60.0 and sl > 10.5)
                if ok:
                    if not run:
                        run = [(p0.x, p0.y), (p1.x, p1.y)]
                    else:
                        run.append((p1.x, p1.y))
                else:
                    if len(run) >= 2:
                        ls = LineString(run)
                        if ls.length >= 12.0 or sh.intersects(urban_zones, ls):
                            kept_lines.append(ls)
                    run = []
            if len(run) >= 2:
                ls = LineString(run)
                if ls.length >= 12.0 or sh.intersects(urban_zones, ls):
                    kept_lines.append(ls)
        return kept_lines

    # --- 5. Extract slope-filtered real OSM roads & paths ---
    road_geoms = []
    path_geoms = []
    arterial_lines = []
    all_road_lines = []  # (wid, hw, name, line)
    for wid, (t, pts, _) in sorted(ways.items()):
        hw = t.get('highway')
        if hw not in ROAD_WIDTH:
            continue
        # Skip underground tunnels (e.g. G93 mountain tunnels) so they never drape across hill crests!
        if t.get('tunnel') in ('yes', 'building_passage', 'avalanche_protector') or t.get('layer') in ('-1', '-2', '-3'):
            continue
        line = LineString(pts).intersection(DOMAIN)
        if line.is_empty or line.length < 2.0:
            continue
        kept_parts = filter_road_by_slope(line, hw)
        if not kept_parts:
            continue
        w = ROAD_WIDTH[hw]
        for seg in kept_parts:
            all_road_lines.append((wid, hw, t.get('name', ''), seg))
            buf = seg.buffer(w / 2.0, quad_segs=2)
            if hw in ('footway', 'path'):
                path_geoms.append(buf)
            else:
                road_geoms.append(buf)
                if hw in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary') and seg.length > 20.0:
                    arterial_lines.append((wid, hw, w, seg))

    all_new_roads_raw = sh.union_all(road_geoms) if road_geoms else sh.GeometryCollection()
    all_new_paths_raw = sh.union_all(path_geoms) if path_geoms else sh.GeometryCollection()

    # --- 6. Infer missing buildings inside OSM-mapped urban/campus parcels ---
    # Strictly avoid campus, existing buildings/paved/water/fields, new OSM buildings/fields/water/roads!
    occupied = sh.union_all([
        campus.buffer(25.0),
        existing_blocks.buffer(4.0),
        existing_fields.buffer(4.0),
        existing_water.buffer(4.0),
        existing_paved.buffer(4.0),
        block_union.buffer(4.0),
        new_fields_union.buffer(4.0),
        new_water_union.buffer(4.0),
        all_new_roads_raw.buffer(3.5),
    ])
    next_id = -101
    inferred_specs = [
        # (zone_key, district, kind, count_range, (w, d), (su, sv), angle_deg, floors_fn)
        ('k12', 'k12', 'university', (4, 8), (44, 18), (58, 34), -43.0, lambda u, v, i: 4 + (i % 2)),
        ('hongtong1', 'residential', 'residential', (8, 14), (42, 18), (58, 42), -38.0, lambda u, v, i: 15 + (i % 4)),
        ('hongtong2', 'residential', 'residential', (3, 6), (38, 17), (52, 36), -40.0, lambda u, v, i: 14 + (i % 3)),
        ('medical', 'medical', 'medical', (2, 5), (48, 22), (64, 40), -42.0, lambda u, v, i: 6 + (i % 3)),
        ('comm1', 'commercial', 'commercial', (2, 4), (28, 16), (38, 28), -44.0, lambda u, v, i: 3),
        ('research1', 'research', 'research', (6, 10), (54, 24), (70, 44), -24.0, lambda u, v, i: 8 + (i % 7)),
        ('research2', 'research', 'research', (6, 10), (58, 26), (76, 46), -24.0, lambda u, v, i: 8 + ((i * 2) % 7)),
    ]
    inferred_blocks = []
    for zkey, dist, kind, cr, sz, sp, ang, ffn in inferred_specs:
        zp = zones.get(zkey)
        if zp is None:
            continue
        created, next_id, occupied = parcel_blocks(zp, occupied, next_id, dist, kind, cr, sz, sp, ang, ffn)
        inferred_blocks.extend(created)

    # Also add 3 compact university-town commercial street blocks near Mixue (-1386, -2217) if clear
    comm_candidates = [
        (-1368.0, -2200.0, 26.0, 14.0, -40.0, 2),
        (-1335.0, -2172.0, 26.0, 14.0, -40.0, 3),
        (-1302.0, -2144.0, 26.0, 14.0, -40.0, 2),
    ]
    for cx, cy, w, d, ang, fl in comm_candidates:
        rect = rotate(box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2), ang, origin=(cx, cy))
        if DOMAIN.buffer(-12.0).contains(rect) and not occupied.intersects(rect.buffer(4.0)):
            inferred_blocks.append((next_id, 'commercial', 'commercial', fl, rect))
            occupied = occupied.union(rect)
            next_id -= 1

    all_blocks_list = raw_blocks + inferred_blocks
    all_new_blocks_union = sh.union_all([p for *_, p in all_blocks_list])

    # Finalize clipped road & path polygons (strictly disjoint from campus, existing paved/water/fields/blocks, new blocks/fields/water)
    hard_keepout = sh.union_all([
        campus.buffer(0.8),
        existing_paved.buffer(0.15),
        existing_blocks.buffer(0.2),
        existing_fields.buffer(0.15),
        existing_water.buffer(0.15),
        all_new_blocks_union.buffer(0.2),
        new_fields_union.buffer(0.15),
        new_water_union.buffer(0.15),
    ])
    traffic = all_new_roads_raw.difference(hard_keepout).intersection(DOMAIN)
    # Add sidewalks ONLY along flat urban/campus roads + mapped footpaths (never pale ribbons on rural hills!)
    urban_traffic = traffic.intersection(urban_zones)
    walk_raw = all_new_paths_raw.union(urban_traffic.buffer(1.35, quad_segs=2))
    walk = walk_raw.difference(hard_keepout.union(traffic)).intersection(DOMAIN)

    # --- 7. Transit Stations (real OSM bus / ART stops) ---
    def nearest_road_angle(x, y):
        pt = Point(x, y)
        best_d, best_ang = 1e9, 0.0
        for _, _, _, ln in all_road_lines:
            d = ln.distance(pt)
            if d < best_d:
                best_d = d
                s = ln.project(pt)
                p0 = ln.interpolate(max(0.0, s - 2.0))
                p1 = ln.interpolate(min(ln.length, s + 2.0))
                best_ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        return round(best_ang, 4)

    stations = []
    for nid, tags in sorted(node_tags.items()):
        if nid == 12407592405:
            continue  # Already modeled in yibin_outskirts._stop
        if tags.get('highway') == 'bus_stop' or tags.get('public_transport') == 'platform':
            x, y = nodes[nid]
            if not DOMAIN.buffer(-20.0).contains(Point(x, y)):
                continue
            if campus.buffer(5.0).contains(Point(x, y)):
                continue
            ang = nearest_road_angle(x, y)
            stations.append([nid, tags.get('name', '大学城站'), round(x, 2), round(y, 2), ang])

    # --- 8. Campus Gates & Highway Toll Canopy ---
    # Every campus gate sits cleanly straddling a real campus entrance road/driveway
    # (aligned along that entry road so the gate spans perpendicularly across the driveway,
    # set back clear of arterial traffic lanes and clear of all buildings!).
    import yibin_precinct as precinct_mod

    all_bldg_union = existing_blocks.union(all_new_blocks_union)
    arterial_union = sh.union_all([
        LineString(pts).intersection(DOMAIN)
        for wid, (t, pts, _) in ways.items()
        if t.get('highway') in ('motorway', 'trunk', 'primary', 'secondary')
        and t.get('tunnel') != 'yes'
    ])
    way_lines = {
        wid: LineString(pts).intersection(DOMAIN)
        for wid, (t, pts, _) in ways.items()
        if t.get('highway') in ROAD_WIDTH
    }

    def snap_gate_on_driveway(driveway_line, anchor_pt, zone_poly, min_art_dist=16.0):
        """Place gate along a real campus driveway, pulled into zone_poly clear of arterials & buildings."""
        s0 = driveway_line.project(anchor_pt)
        # Decide which direction along driveway_line moves inward into zone_poly (away from arterial)
        p_fwd = driveway_line.interpolate(min(driveway_line.length, s0 + 18.0))
        p_bwd = driveway_line.interpolate(max(0.0, s0 - 18.0))
        score_fwd = (100.0 if (zone_poly is not None and zone_poly.contains(p_fwd)) else 0.0) + arterial_union.distance(p_fwd)
        score_bwd = (100.0 if (zone_poly is not None and zone_poly.contains(p_bwd)) else 0.0) + arterial_union.distance(p_bwd)
        step_dir = 1.0 if score_fwd >= score_bwd else -1.0

        best = None
        for offset in np.arange(0.0, 48.0, 2.0):
            s = float(np.clip(s0 + step_dir * offset, 1.5, max(1.5, driveway_line.length - 1.5)))
            pt = driveway_line.interpolate(s)
            if arterial_union.distance(pt) < min_art_dist:
                continue
            if all_bldg_union.distance(pt) < 8.5 or campus.buffer(15.0).contains(pt):
                continue
            q0 = driveway_line.interpolate(max(0.0, s - 2.5))
            q1 = driveway_line.interpolate(min(driveway_line.length, s + 2.5))
            ang = math.atan2(q1.y - q0.y, q1.x - q0.x)
            best = (pt.x, pt.y, ang)
            break
        return best

    gates = []
    # Real OSM CDUT gates — each snapped onto its actual campus entrance road/path into zones['cdut']
    cdut_gate_specs = [
        (11417087725, '成都理工大学北1门', 'cdut', 1238221723, zones['cdut']),
        (11417087723, '成都理工大学北2门', 'cdut', 1231076679, zones['cdut']),
        (11417087737, '成都理工大学西门', 'cdut', 1230333634, zones['cdut']),
        (11417087717, '成都理工大学南1门', 'cdut', 1231076676, zones['cdut']),
        (11163169604, '成都理工大学南2门', 'cdut', 1204453395, zones['cdut']),
    ]
    for nid, label, style, drive_wid, zpoly in cdut_gate_specs:
        if nid in nodes and drive_wid in way_lines:
            res = snap_gate_on_driveway(way_lines[drive_wid], Point(nodes[nid]), zpoly, min_art_dist=16.5)
            if res is not None:
                gx0, gy0, ang = res
                gates.append([nid, label, style, round(gx0, 2), round(gy0, 2), round(ang, 4)])

    # Highway Toll Canopy (spans expressway toll plaza links between carriageways)
    if 12415433607 in nodes and 1342072202 in way_lines and 1342072201 in way_lines:
        p_t = Point(nodes[12415433607])
        l_a, l_b = way_lines[1342072202], way_lines[1342072201]
        pa = l_a.interpolate(l_a.project(p_t))
        pb = l_b.interpolate(l_b.project(p_t))
        mx, my = (pa.x + pb.x) * 0.5, (pa.y + pb.y) * 0.5
        s_a = l_a.project(pa)
        q0, q1 = l_a.interpolate(max(0.0, s_a - 3.0)), l_a.interpolate(min(l_a.length, s_a + 3.0))
        ang = math.atan2(q1.y - q0.y, q1.x - q0.x)
        gates.append([12415433607, '宜宾大学城收费站', 'toll', round(mx, 2), round(my, 2), round(ang, 4)])

    # University Town main gates snapped onto real OSM / precinct campus entrance driveways
    # (YBU's iconic 3-arch classical triumphal Main Gate is built directly on its axial forecourt in yibin_lingang._forecourt)
    campus_gate_specs = [
        (-1001, '成都外国语学院主校门', 'cisu', way_lines.get(1231867742), Point(-828.7, -1559.4), zones['cisu']),
        (-1002, '西南大学宜宾研究院大门', 'swu', LineString(precinct_mod.LINKS[7][:5]), Point(509.0, -22.0), zones['swu']),
        (-1003, '西华大学宜宾校区南门', 'xihua', way_lines.get(927715298), Point(-1429.3, -2123.7), zones['xihua']),
        (-1004, '四川轻化工大学宜宾校区大门', 'suse', way_lines.get(698433649), Point(-1635.4, -2739.3), zones['suse']),
    ]
    for gid, label, style, dline, anchor, zpoly in campus_gate_specs:
        if dline is None or dline.is_empty:
            continue
        res = snap_gate_on_driveway(dline, anchor, zpoly, min_art_dist=18.0)
        if res is not None:
            gx0, gy0, ang = res
            gates.append([gid, label, style, round(gx0, 2), round(gy0, 2), round(ang, 4)])

    # --- 9. Major Road Intersections (crosswalks, signal & sign gantries) ---
    intersections = []
    seen_j = []
    # Find nodes shared by >= 2 arterial ways
    node_ways = {}
    for wid, (t, pts, refs) in ways.items():
        hw = t.get('highway')
        if hw in ('primary', 'secondary', 'tertiary', 'trunk'):
            for r in refs:
                node_ways.setdefault(r, []).append((wid, t.get('name', ''), hw))
    for nid, wlist in node_ways.items():
        names = {w[1] for w in wlist if w[1]}
        if len(wlist) >= 3 or len(names) >= 2:
            x, y = nodes[nid]
            pt = Point(x, y)
            if not DOMAIN.buffer(-60.0).contains(pt) or campus.buffer(35.0).contains(pt):
                continue
            if any((x - sx) ** 2 + (y - sy) ** 2 < 90.0 ** 2 for sx, sy in seen_j):
                continue
            seen_j.append((x, y))
            ang = nearest_road_angle(x, y)
            intersections.append([nid, round(x, 2), round(y, 2), ang])

    # Also add key 大学路 corridor junctions for gantries/crosswalks
    corridor_j = [
        (-2001, -430.0, -1120.0),
        (-2002, -895.0, -1610.0),
        (-2003, -1425.0, -2195.0),
        (-2004, 2100.0, -2620.0),
    ]
    for jid, jx, jy in corridor_j:
        if all((jx - sx) ** 2 + (jy - sy) ** 2 > 80.0 ** 2 for sx, sy in seen_j):
            seen_j.append((jx, jy))
            intersections.append([jid, jx, jy, nearest_road_angle(jx, jy)])

    # --- 10. Lakefront Pavilions & Bank-to-Bank Footbridges ---
    # Every bridge is computed as a true narrowest bank-to-bank shoreline chord with BOTH abutments
    # anchored solidly on dry bank beyond the water rim (and omitted if narrowest span > 42 m!).
    all_water_union = existing_water.union(new_water_union)
    bridge_blockers = sh.union_all([
        campus.buffer(20.0),
        all_bldg_union.buffer(5.0),
        existing_paved.buffer(2.0),
        traffic.buffer(2.0),
    ])

    def find_lake_bridge(water_poly, min_span=10.0, max_span=42.0, min_arc=55.0):
        ext = water_poly.exterior
        L = ext.length
        n = 200
        pts = [ext.interpolate(i / n, normalized=True) for i in range(n)]
        best = None
        for i in range(n):
            for j in range(i + 10, n):
                arc = min((j - i) / n, 1.0 - (j - i) / n) * L
                if arc < min_arc:
                    continue
                p1, p2 = pts[i], pts[j]
                d = p1.distance(p2)
                if not (min_span <= d <= max_span):
                    continue
                seg = LineString([p1, p2])
                if not water_poly.contains(seg.interpolate(0.5, normalized=True)):
                    continue
                if seg.intersection(water_poly).length < 0.94 * d:
                    continue
                dx, dy = (p2.x - p1.x) / d, (p2.y - p1.y) / d
                # Both abutments (3.5 m & 6.0 m past shoreline) MUST sit on dry land clear of water & buildings
                a1 = Point(p1.x - dx * 3.5, p1.y - dy * 3.5)
                a2 = Point(p2.x + dx * 3.5, p2.y + dy * 3.5)
                b1 = Point(p1.x - dx * 6.0, p1.y - dy * 6.0)
                b2 = Point(p2.x + dx * 6.0, p2.y + dy * 6.0)
                if any(all_water_union.contains(q) or bridge_blockers.contains(q) for q in (a1, a2, b1, b2)):
                    continue
                if best is None or d < best[0]:
                    mx, my = (p1.x + p2.x) * 0.5, (p1.y + p2.y) * 0.5
                    ang = math.atan2(dy, dx)
                    best = (d, mx, my, ang)
        return best

    def seat_pavilion_on_bank(water_poly, px, py):
        """Ensure a waterside pavilion sits solidly on dry bank 6 m outside water (never floating)."""
        pt = Point(px, py)
        if water_poly is not None and water_poly.buffer(4.5).contains(pt):
            ring = water_poly.buffer(6.5, quad_segs=4).exterior
            pt = ring.interpolate(ring.project(pt))
        if all_bldg_union.buffer(5.0).contains(pt) or campus.buffer(20.0).contains(pt) or all_water_union.buffer(2.5).contains(pt):
            return None
        return (round(pt.x, 2), round(pt.y, 2))

    sw_water_lookup = {w[0]: Polygon(w[2], w[4:]).buffer(0) for w in sw_data['water']}
    cisu_lake_poly = way_poly(1157152275)
    yuxiu_lake_poly = sw_water_lookup.get(723639044)
    zuiquan_lake_poly = sw_water_lookup.get(11901838)

    pavilions = []
    # Bank-to-bank pedestrian footbridges
    for label, lpoly, min_arc in (
        ('育秀湖亲水桥', yuxiu_lake_poly, 80.0),
        ('外院湖拱桥', cisu_lake_poly, 65.0),
    ):
        if lpoly is None:
            continue
        chord = find_lake_bridge(lpoly, min_span=10.0, max_span=42.0, min_arc=min_arc)
        if chord is not None:
            span, mx, my, ang = chord
            pavilions.append([label, 'bridge', round(mx, 2), round(my, 2), round(ang, 4), round(span, 2)])

    # Dry-bank waterside viewing pavilions
    pav_specs = [
        ('育秀湖观景亭', yuxiu_lake_poly, -1605.0, -1832.0, 0.78),
        ('醉泉湖湖心亭', zuiquan_lake_poly, -2165.0, -2385.0, 0.35),
        ('外院湖畔亭', cisu_lake_poly, -615.0, -1622.0, -0.68),
        ('竹文化公园亭', None, -880.0, -2620.0, 0.25),
    ]
    for label, lpoly, px, py, ang in pav_specs:
        pos = seat_pavilion_on_bank(lpoly, px, py)
        if pos is not None:
            pavilions.append([label, 'pavilion', pos[0], pos[1], ang])

    # TJAD CISU slender pure-white minimalist blade clocktower on the west shore of CISU Lake (1157152275)
    if cisu_lake_poly is not None:
        clk_pos = seat_pavilion_on_bank(cisu_lake_poly, -692.0, -1668.0)
        if clk_pos is not None:
            pavilions.append(['外院湖纯白刀片钟楼', 'clocktower', clk_pos[0], clk_pos[1], -0.74])

    # CDUT Y73 low wooden zigzag pedestrian bridge anchored bank-to-bank across the campus canal
    cdut_streams = sh.union_all([Polygon(t) for t in out_data['streams']]).buffer(0)
    for g_st in poly_parts(cdut_streams, 2500.0):
        if -200.0 < g_st.centroid.x < 50.0 and -1050.0 < g_st.centroid.y < -850.0:
            z_chord = find_lake_bridge(g_st, min_span=8.0, max_span=26.0, min_arc=30.0)
            if z_chord is not None:
                z_span, zmx, zmy, zang = z_chord
                pavilions.append(['成理木质折桥', 'zigzag_bridge', round(zmx, 2), round(zmy, 2), round(zang, 4), round(z_span, 2)])
                break

    # KCC & Baisha Lake Y74 white-walled, dark-grey-tiled lakeside villas + natural boulders & weeping willows
    kcc_lake_poly = way_poly(1578873559)
    baisha_lake_poly = way_poly(685190062)
    villa_specs = [
        ('科创城滨湖白墙院落西', kcc_lake_poly, 1953.8, -2039.2, 0.45),
        ('科创城滨湖白墙院落东', kcc_lake_poly, 2145.4, -1962.8, -1.25),
        ('科创城滨湖白墙院落南', kcc_lake_poly, 1911.5, -2137.6, 0.92),
        ('白沙湖滨水接待亭东', baisha_lake_poly, 1678.6, 364.4, -0.55),
        ('白沙湖滨水接待亭中', baisha_lake_poly, 1103.2, 106.3, 0.65),
    ]
    for v_label, v_lpoly, vpx, vpy, vang in villa_specs:
        if v_lpoly is None:
            continue
        pt = Point(vpx, vpy)
        if v_lpoly.buffer(9.0).contains(pt):
            ring = v_lpoly.buffer(13.0, quad_segs=4).exterior
            pt = ring.interpolate(ring.project(pt))
        if (
            DOMAIN.buffer(-35.0).contains(pt)
            and not all_bldg_union.buffer(10.0).contains(pt)
            and not campus.buffer(40.0).contains(pt)
            and not all_water_union.buffer(5.0).contains(pt)
            and not traffic.buffer(8.0).contains(pt)
        ):
            pavilions.append([v_label, 'lakeside_villa', round(pt.x, 2), round(pt.y, 2), vang])

    # --- 11. Stadium Grandstands (fitted cleanly next to CISU, K12, Xihua, SUSE tracks!) ---
    grandstands = []
    track_lookup = {wid: p for wid, sport, _, p in fields if sport == 'running'}
    for wid, kind, ring, _, *holes in sw_data['fields']:
        if kind == 'running':
            track_lookup[wid] = Polygon(ring, holes)
    for wid in (1204448055, 1280201955, 1280162885, 946212469, 946212489):
        tp = track_lookup.get(wid)
        if tp is None:
            continue
        mrr = tp.minimum_rotated_rectangle
        coords = list(mrr.exterior.coords)[:4]
        edges = [(coords[i], coords[(i + 1) % 4]) for i in range(4)]
        # Pick longest edge for the grandstand axis
        (x0, y0), (x1, y1) = max(edges, key=lambda e: math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))
        ang = math.atan2(y1 - y0, x1 - x0)
        cx, cy = tp.centroid.x, tp.centroid.y
        nx, ny = -math.sin(ang), math.cos(ang)
        half_w = min(math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]) for e in edges) * 0.5
        # Try both sides of the track and pick the clear side
        for side in (1.0, -1.0):
            gx = cx + side * nx * (half_w + 9.5)
            gy = cy + side * ny * (half_w + 9.5)
            stand_box = rotate(box(gx - 34.0, gy - 6.0, gx + 34.0, gy + 6.0), math.degrees(ang), origin=(gx, gy))
            if not all_bldg_union.buffer(2.5).contains(stand_box) and not all_bldg_union.intersects(stand_box.buffer(2.0)):
                if not existing_paved.intersects(stand_box) and not traffic.intersects(stand_box):
                    # Orient grandstand to face inward toward the track
                    face_ang = ang if side < 0 else ang + math.pi
                    grandstands.append([wid, round(gx, 2), round(gy, 2), round(face_ang, 4)])
                    break

    # --- 12. Campus, Park & Streetscape Trees ---
    rng = np.random.default_rng(288321458)
    tree_zone = sh.union_all([
        z for k, z in zones.items()
        if k in ('cisu', 'bantai', 'k12', 'hongtong1', 'hongtong2', 'medical', 'kcc1', 'kcc2',
                 'comm1', 'research1', 'research2', 'bamboo_park', 'park_k12', 'park_ybu', 'park_suse')
        and z is not None
    ]).intersection(DOMAIN)
    # Add roadside avenue verges ONLY along new UT arterials (strictly exclude CDTU/Daxue Rd hero corridor already treed by outskirts botany!)
    out_art_keepout = sh.union_all([
        campus.buffer(110.0),
        existing_paved.buffer(24.0),
        *[LineString(g).buffer(w * 0.5 + 28.0) for _, _, w, g in out_data['axes']],
    ])
    sh.prepare(out_art_keepout)
    verge_pts = []
    for wid, hw, w, seg in arterial_lines:
        for side in (-1.0, 1.0):
            off = seg.offset_curve(side * (w * 0.5 + 4.5))
            if off.is_empty:
                continue
            for part in parts(off):
                if isinstance(part, LineString) and part.length > 20.0:
                    for s in np.arange(12.0, part.length - 6.0, 22.0):
                        if rng.random() > 0.2:
                            pt = part.interpolate(float(s))
                            if not sh.contains(out_art_keepout, pt):
                                verge_pts.append((pt.x, pt.y))
    # Courtyard & park grid trees
    minx, miny, maxx, maxy = tree_zone.bounds
    tx, ty = np.meshgrid(np.arange(minx, maxx, 18.0), np.arange(miny, maxy, 18.0))
    cand = np.stack((tx, ty), axis=-1).reshape(-1, 2) + rng.uniform(-6.5, 6.5, (tx.size, 2))
    wave = np.sin(0.043 * cand[:, 0] + 0.031 * cand[:, 1])
    cand = cand[rng.random(len(cand)) < 0.34 + 0.14 * wave]
    if verge_pts:
        cand = np.vstack((np.asarray(verge_pts), cand))

    blocked_trees = sh.union_all([
        campus.buffer(5.0),
        existing_blocks.buffer(3.2),
        existing_fields.buffer(3.2),
        existing_water.buffer(3.2),
        existing_paved.buffer(3.2),
        all_new_blocks_union.buffer(3.2),
        new_fields_union.buffer(3.2),
        new_water_union.buffer(3.2),
        traffic.buffer(3.2),
        walk.buffer(2.2),
    ])
    pts_arr = sh.points(cand)
    sh.prepare(blocked_trees)
    sh.prepare(tree_zone)
    in_domain = (np.abs(cand[:, 0]) < 2960.0) & (np.abs(cand[:, 1]) < 2960.0)
    # Keep roadside verge trees OR trees inside mapped University Town zones
    in_zone = np.zeros(len(cand), dtype=bool)
    in_zone[:len(verge_pts)] = True
    in_zone[len(verge_pts):] = sh.contains(tree_zone, pts_arr[len(verge_pts):])
    clear = in_domain & in_zone & ~sh.intersects(blocked_trees, pts_arr)

    trees = []
    occupied_cell = set()
    for x, y in cand[clear]:
        key = (round(x / 7.5), round(y / 7.5))
        if key in occupied_cell:
            continue
        occupied_cell.add(key)
        trees.append([round(float(x), 1), round(float(y), 1)])

    # --- 13. Pack all geometry cleanly ---
    packed_blocks = []
    for wid, dist, kind, fl, poly in all_blocks_list:
        r0, faces, holes = triangulate_poly(poly)
        if faces:
            packed_blocks.append([wid, dist, kind, fl, r0, faces, holes])

    packed_fields = []
    field_meshes = {}
    for wid, sport, dist, poly in fields:
        r0, faces, _ = triangulate_poly(poly)
        if faces:
            packed_fields.append([wid, sport, dist, r0, faces])
            gm = cut_on_grid(poly)
            if gm[1]:
                field_meshes[str(wid)] = gm

    water_mesh = cut_on_grid(new_water_union)
    road_mesh = cut_on_grid(traffic)
    path_mesh = cut_on_grid(walk)

    # Simplified arterial centerlines for streetlights (only outside existing paved)
    lamp_lines = []
    for wid, hw, w, seg in arterial_lines:
        if hw == 'motorway':
            continue
        clipped = seg.difference(existing_paved.buffer(15.0)).difference(campus.buffer(30.0))
        for part in parts(clipped):
            if isinstance(part, LineString) and part.length > 40.0:
                simp = part.simplify(1.5)
                lamp_lines.append([wid, round(w, 1), [[round(x, 1), round(y, 1)] for x, y in simp.coords]])

    # Build exclusion spans for mountain vegetation
    avoid = build_avoid([all_new_blocks_union, new_fields_union, new_water_union, traffic, walk])

    # Park greenway polygons (bounds for subtle vertex-color grass softening)
    campus_soften = []
    for k in ('cisu', 'k12', 'bantai', 'hongtong1', 'hongtong2', 'medical', 'kcc1', 'kcc2', 'research1', 'research2', 'comm1'):
        zp = zones.get(k)
        if zp is not None:
            campus_soften.append([round(v, 1) for v in zp.bounds])

    # Atelier FCJZ Xihua Phase II sky-blue running track overlay mesh (1280162885 in southwest.json)
    xihua_blue_track = None
    for wid, kind, ring, _, *holes in sw_data['fields']:
        if wid == 1280162885 and kind == 'running':
            tp = Polygon(ring, holes).buffer(0)
            gm = cut_on_grid(tp)
            if gm[1]:
                xihua_blue_track = {'ring': [[round(x, 2), round(y, 2)] for x, y in tp.exterior.coords[:-1]], 'mesh': gm}
            break

    result = {
        'osm': out_data['osm'],
        'dem': dsm_data['attribution'],
        'crs': crs,
        'sha256': hashlib.sha256(xml_path.read_bytes()).hexdigest(),
        'blocks': packed_blocks,
        'fields': packed_fields,
        'field_meshes': field_meshes,
        'xihua_blue_track': xihua_blue_track,
        'water': water_mesh,
        'road': road_mesh,
        'path': path_mesh,
        'lamp_lines': lamp_lines,
        'stations': stations,
        'gates': gates,
        'intersections': intersections,
        'pavilions': pavilions,
        'grandstands': grandstands,
        'trees': trees,
        'grade': grade_edits,
        'avoid': avoid,
        'soften_boxes': campus_soften,
    }

    OUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf8')
    by_dist = Counter(b[1] for b in packed_blocks)
    by_src = Counter('osm' if b[0] > 0 else 'inferred' for b in packed_blocks)
    print(f'Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)')
    print('  Blocks:', len(packed_blocks), dict(by_src), dict(by_dist))
    print('  Fields:', len(packed_fields), dict(Counter(f[1] for f in packed_fields)))
    print('  Water tris:', len(water_mesh[1]), '| Road tris:', len(road_mesh[1]), '| Path tris:', len(path_mesh[1]))
    print('  Stations:', len(stations), '| Gates:', len(gates), '| Intersections:', len(intersections))
    print('  Pavilions:', len(pavilions), '| Grandstands:', len(grandstands), '| Trees:', len(trees))
    print('  Grade cells edited:', len(grade_edits), '| Avoid rows:', len(avoid))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python tools/yibin_university_town.py MAP.osm')
    generate(Path(sys.argv[1]))
