"""Compile real OSM geometry and architectural survey into data/pidu/site.json and inventory.csv.

Run outside Blender with the geospatial Python environment:
    python tools/plan_pidu.py

Source data: data/pidu/survey/pidu_osm.json (© OpenStreetMap contributors, ODbL 1.0).
CRS: +proj=aeqd +lat_0=30.7902409 +lon_0=103.8842376 +ellps=WGS84 +units=m
"""

from collections import Counter
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
import csv
import json
import math

from pyproj import Transformer
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "pidu"
SURVEY = DATA / "survey"
OSM_JSON = SURVEY / "pidu_osm.json"

CRS = "+proj=aeqd +lat_0=30.7902409 +lon_0=103.8842376 +ellps=WGS84 +units=m"
XY = Transformer.from_crs("EPSG:4326", CRS, always_xy=True).transform

# Local campus frame: origin at Library (515578724) centroid, +Y from Main Gate into Library.
ORIGIN = (131.07, -84.55)
YAW = 148.737  # degrees CCW from +X east; local -Y points NE toward Zhongxin Ave Gate


def loc(g):
    return rotate(translate(g, -ORIGIN[0], -ORIGIN[1]), -YAW, (0, 0))


def geo(g):
    return translate(rotate(g, YAW, (0, 0)), *ORIGIN)


def obj_pose(x, y, a=0.0):
    p = geo(Point(x, y))
    ang = (YAW + a + 180.0) % 360.0 - 180.0
    return [round(p.x, 3), round(p.y, 3), round(ang, 3)]


def rect(x, y, w, d, a=0.0):
    return rotate(box(x - w * 0.5, y - d * 0.5, x + w * 0.5, y + d * 0.5), a, (x, y))


def clean(g):
    if g.is_empty:
        return g
    return sh.set_precision(sh.make_valid(g), 0.002)


def polys(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon":
        if g.area > 0.02:
            yield g
    elif hasattr(g, "geoms"):
        for sub in g.geoms:
            yield from polys(sub)


def xyseq(coords):
    return [[round(x, 3), round(y, 3)] for x, y in coords]


def oriented_mrr(g):
    """Return (cx, cy, w, d, angle_deg) of minimum rotated rectangle with w >= d."""
    mrr = g.minimum_rotated_rectangle
    c = list(mrr.exterior.coords)
    w = Point(c[0]).distance(Point(c[1]))
    d = Point(c[1]).distance(Point(c[2]))
    a = degrees(atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))
    if w < d:
        w, d = d, w
        a += 90.0
    a = (a + 90.0) % 180.0 - 90.0
    return mrr.centroid.x, mrr.centroid.y, w, d, a


def sports_mrr(g):
    """Return (cx, cy, short_w, long_d, ang_longY) matching pidu_sports.py convention."""
    mrr = g.minimum_rotated_rectangle
    c = list(mrr.exterior.coords)
    e0 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    e1 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    l0, l1 = hypot(*e0), hypot(*e1)
    if l0 >= l1:
        long_v, w, d = e0, l1, l0
    else:
        long_v, w, d = e1, l0, l1
    ang = degrees(atan2(-long_v[0], long_v[1]))
    return mrr.centroid.x, mrr.centroid.y, w, d, ang


def triangulate_layer(label, mat, g_local, z, bottom=None):
    """Project local polygon(s) to world AEQD and triangulate via constrained Delaunay."""
    g = clean(g_local).simplify(0.06, preserve_topology=True)
    if g.is_empty:
        return None
    g_w = geo(g)
    coords, inds, sides, lookup = [], [], [], {}

    def v_idx(pt):
        p = (round(pt[0], 3), round(pt[1], 3))
        if p not in lookup:
            lookup[p] = len(coords)
            coords.append(list(p))
        return lookup[p]

    for q in polys(g_w):
        q_clean = sh.make_valid(q)
        for sub in polys(q_clean):
            try:
                tris = sh.constrained_delaunay_triangles(sub)
            except Exception:
                tris = sh.delaunay_triangles(sub)
            for tri in getattr(tris, "geoms", (tris,)):
                if tri.geom_type != "Polygon" or tri.area < 1e-5:
                    continue
                if not sub.contains(tri.representative_point()):
                    continue
                vv = [v_idx(x) for x in list(tri.exterior.coords)[:3]]
                if len(set(vv)) == 3:
                    inds.append(vv if tri.exterior.is_ccw else vv[::-1])
            if bottom is not None:
                for ring in (sub.exterior, *sub.interiors):
                    sides.append([v_idx(x) for x in ring.coords])
    if not inds:
        return None
    return dict(label=label, mat=mat, z=z, bottom=bottom, v=coords, f=inds, rings=sides)


def compile_pidu():
    raw = json.loads(OSM_JSON.read_text(encoding="utf-8"))
    ways = {}
    for el in raw["elements"]:
        if el["type"] == "way" and "geometry" in el:
            ps = [XY(p["lon"], p["lat"]) for p in el["geometry"]]
            ways[el["id"]] = (ps, el.get("tags", {}))

    site_w = Polygon(ways[430133627][0]).buffer(0)
    site = loc(site_w)
    water_w = Polygon(ways[770603797][0]).buffer(0)
    water = loc(water_w)

    # Save clean projected survey GeoJSON for audit and review_pidu.py
    survey_features = []
    for wid, (ps, tags) in sorted(ways.items()):
        if len(ps) < 2:
            continue
        is_poly = len(ps) >= 4 and ps[0] == ps[-1]
        g = Polygon(ps).buffer(0) if is_poly else LineString(ps)
        if not site_w.buffer(45).intersects(g):
            continue
        kind = "boundary" if wid == 430133627 else (
            "water" if tags.get("natural") == "water" else (
                "sport" if (tags.get("leisure") in ("stadium", "pitch", "swimming_pool")) else (
                    "building" if tags.get("building") else (
                        "road" if tags.get("highway") else (
                            "grass" if tags.get("landuse") == "grass" else (
                                "parking" if tags.get("amenity") == "parking" else "other"
                            )
                        )
                    )
                )
            )
        )
        survey_features.append({
            "type": "Feature",
            "properties": {"osm_id": wid, "kind": kind, **tags},
            "geometry": mapping(g),
        })
    (SURVEY / "campus_m.geojson").write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "crs": CRS,
                "attribution": "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright",
                "features": survey_features,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf-8",
    )

    plan = {
        "origin": list(ORIGIN),
        "yaw": YAW,
        "outline": xyseq(site_w.exterior.coords),
        "axis": {
            "gate_y": -230.0,
            "turnaround_y": -202.0,
            "canal_start": -174.0,
            "canal_end": -70.0,
            "emblem_y": -56.0,
        },
        "buildings": [],
        "surfaces": [],
        "props": [],
        "sports": [],
        "bridges": [],
        "markings": [],
        "shore": [xyseq(g.exterior.coords) for g in polys(water_w)],
        "lake_features": {"pavilion": [-111.5, -32.0]},
    }

    B = plan["buildings"]
    rows = []
    built_local = []
    doors_local = []
    forecourts = []
    rear_landings = []

    def add_wing(osm_id, name, kind, x, y, w, d, h, floors, a=0.0, court=False, entry=True,
                 plan_src="OSM 实测分翼", face_src="公开资料与实景估测", note="", hall_apron=()):
        pose = obj_pose(x, y, a)
        court_val = list(court) if isinstance(court, (tuple, list)) else False
        B.append(
            dict(
                id=str(osm_id),
                name=name,
                kind=kind,
                pose=pose,
                size=[round(w, 3), round(d, 3), round(h, 3)],
                floors=int(floors),
                court=court_val,
                entry=bool(entry),
            )
        )
        rows.append([
            str(osm_id), name, kind,
            pose[0], pose[1], pose[2],
            round(w, 2), round(d, 2), round(h, 2), int(floors),
            plan_src, face_src, note,
        ])
        built_local.append(rect(x, y, w, d, a))
        if hall_apron:
            # Half-width and distance from the front wall, in metres. The
            # apron meets the building walk and is trimmed to the road below.
            edge = [(u, -d*.5-v) for u, v in hall_apron]
            path = Polygon(edge + [(-u, v) for u, v in reversed(edge)])
            forecourts.append(translate(rotate(path, a, (0, 0)), x, y))
            # Side walks extend past the steps to the 2.2 m building apron.
            # Leave a narrow planting/drainage margin beside the rail.
            for side in (-1, 1):
                walk = box(side*8.35-.70, -d*.5-13.25, side*8.35+.70, -d*.5-1.80)
                forecourts.append(translate(rotate(walk, a, (0, 0)), x, y))
            # The short rear stair is 20.9 m wide. Carry its landing to
            # the asphalt parking apron, clear of the two planting strips.
            landing = box(-10.95, d*.5+1.85, 10.95, d*.5+12.0)
            rear_landings.append(translate(rotate(landing, a, (0, 0)), x, y))
        if entry and kind not in ("library", "gate", "emblem", "bridge", "rotunda"):
            doors_local.append((x + sin(radians(a)) * (d * 0.5 + 1.5), y - cos(radians(a)) * (d * 0.5 + 1.5), a))

    # =========================================================================
    # 1. LANDMARKS & CEREMONIAL AXIS (docs/research.md: P03, P08, P09, P13, P17)
    # =========================================================================
    # 4 · 图书馆 (OSM 515578724): main 11F clock-tower body + two front flanking reading wings
    add_wing(
        515578724, "图书馆", "library",
        0.0, -4.0, 62.0, 44.0, 46.0, 11, 0.0,
        plan_src="OSM 515578724 + 导视牌 4",
        face_src="P03 导视 1–11F + P08/P15/P18 钟楼与背面弧形外凸",
        note="阅览区 1–7F，上部 8–11F 为钟楼，背面中央弧形外凸临九洲湖",
    )
    for side, tag in ((-1, "东前翼"), (1, "西前翼")):
        add_wing(
            515578724, f"图书馆 · {tag}", "library_wing",
            side * 35.0, -26.5, 22.0, 22.0, 22.0, 5, 0.0, entry=False,
            plan_src="OSM 515578724 前翼分翼",
            face_src="P08/P18 新古典米灰石材柱廊 + 宝蓝色折坡屋顶",
            note="图书馆主楼前庭对称侧翼",
        )

    # G · 中信大道主校门 (P08, P17)
    add_wing(
        "G", "中信大道主校门", "gate",
        0.0, -230.0, 62.0, 11.0, 6.4, 1, 0.0,
        plan_src="据中信大道边界与主轴配准",
        face_src="P08/P17 实景（炭黑斜坡校名墙与四座蓝灰坡顶新古典门亭）",
        note="成都市郫都区中信大道二段1号主入口",
    )

    # E · 主轴校训景墙 (P03, P18)
    add_wing(
        "E", "校训景墙", "emblem",
        0.0, -56.0, 12.0, 7.0, 3.6, 0, 0.0,
        plan_src="据主轴航拍 P08 与步道 P18 配准",
        face_src="P03 第 11–12 张实景",
        note="石墙正面朝向校门，背面铭文朝向图书馆",
    )

    # M · 陈毅纪念园 (导视号 3, P09, P11, P13) — situated on the open Jiuzhou Lake bank between 德五楼 & 图书馆!
    add_wing(
        "M", "陈毅纪念园", "memorial",
        -86.0, -20.0, 36.0, 28.0, 8.8, 2, 0.0,
        plan_src="据导视号 3 与 P09/P11/P13 临湖位置配准",
        face_src="P13 灰砖起伏山墙 + P09/P11 灰瓦长屋面与白栏步道",
        note="复建1913年四川省立第一甲种工业学校风貌院落，占地约4000平方米",
    )

    # =========================================================================
    # 2. CORE ACADEMIC & ADMINISTRATIVE WINGS (explicitly decomposed from OSM)
    # =========================================================================
    handled = {515578724}

    # 1 · 行政楼 (OSM 770603784, 工字形, 1–3F, 石板蓝灰双坡屋顶+砖红山墙线脚 P08)
    handled.add(770603784)
    add_wing(770603784, "行政楼 · 主翼", "admin", -113.0, -155.5, 90.0, 16.0, 14.2, 3, -3.0,
             face_src="P03 导视 1–3F + P08 石板蓝灰坡顶配砖红山墙")
    add_wing(770603784, "行政楼 · 中庭连廊", "bridge", -112.0, -176.0, 17.5, 24.5, 13.8, 3, -3.0, entry=False,
             face_src="P03 导视 1–3F")
    add_wing(770603784, "行政楼 · 门厅翼", "admin", -111.0, -193.0, 46.0, 9.2, 13.8, 3, -3.0,
             face_src="P03 导视 1–3F + P08 蓝灰坡顶")

    # 2 · 德五楼 (OSM 770603783, H形两翼加中部连接, 1–5F, 砖红上檐柱廊+银蓝幕墙中庭+屋顶构架梁 P08/P11/P19)
    handled.add(770603783)
    add_wing(770603783, "德五楼 · 东翼", "dewu", -161.0, -98.5, 19.0, 68.0, 21.0, 5, -3.0,
             face_src="P08/P11/P19 砖红檐带端壁+屋顶混凝土构架梁")
    add_wing(770603783, "德五楼 · 西翼", "dewu", -80.5, -95.0, 21.0, 69.0, 21.0, 5, -3.0,
             face_src="P08/P11/P19 砖红檐带+中央突出银蓝幕墙中庭")
    add_wing(770603783, "德五楼 · 中部连接体", "dewu", -121.0, -98.0, 60.0, 29.0, 20.6, 5, -3.0,
             face_src="P08/P11/P19 砖红上檐+屋顶构架梁")

    # 7 · 长虹会堂 (OSM 770603785, 立面金字和深色玻璃)
    handled.add(770603785)
    # The southeast steps are 14.9 m wide including the handrails. The
    # forecourt widens beyond them, with green space for both tree rows.
    add_wing(770603785, "长虹会堂", "activity", 137.0, -183.0, 38.0, 96.0, 17.5, 3, -89.0,
             hall_apron=((9.05, 12.25), (9.05, 13.15), (10.0, 14.10), (10.0, 21.4),
                         (11.5, 22.9), (11.5, 32.0)),
             face_src="P02/P24 金字、玻璃与东南侧台阶，BV1osaXeEEz3 00:42 短边入口")

    # 6 · 允明楼 (OSM 770603787, U形教学楼) + 西侧弧形翼楼 (OSM 770603788, 770603789)
    handled.update({770603787, 770603788, 770603789})
    add_wing(770603787, "允明楼 · 北翼", "teaching", 130.0, -132.0, 76.0, 21.0, 21.0, 5, 1.0,
             face_src="P03 导视号 6")
    add_wing(770603787, "允明楼 · 南翼", "teaching", 130.0, -74.0, 76.0, 21.0, 21.0, 5, 1.0,
             face_src="P03 导视号 6")
    add_wing(770603787, "允明楼 · 东端连廊", "bridge", 85.0, -103.0, 14.0, 72.0, 20.6, 5, 1.0, entry=False,
             face_src="P03 导视号 6")
    add_wing(770603788, "允明楼 · 西侧弧形翼楼", "curved_teaching", 206.0, -110.0, 62.0, 34.0, 20.6, 5, -42.0,
             face_src="OSM 770603788 弧形轮廓 + 导视号 6", note="西侧弧形翼楼")
    add_wing(770603789, "允明楼 · 临湖教学翼", "curved_teaching", 204.0, -13.0, 60.0, 26.0, 18.0, 4, 26.0,
             face_src="OSM 770603789 + 公开鸟瞰估测")

    # 5 · 文澄楼 (OSM 770603790, U形实验教学楼)
    handled.add(770603790)
    add_wing(770603790, "文澄楼 · 北翼", "teaching", 116.5, -18.8, 70.0, 22.5, 21.0, 5, 0.0,
             face_src="P03 导视号 5")
    add_wing(770603790, "文澄楼 · 南翼", "teaching", 116.0, 34.5, 70.0, 22.5, 21.0, 5, 0.0,
             face_src="P03 导视号 5")
    add_wing(770603790, "文澄楼 · 西连接廊", "bridge", 145.0, 8.0, 13.0, 30.0, 20.5, 5, 0.0, entry=False,
             face_src="P03 导视号 5")

    # 14 · 甲工楼 (OSM 1304965479, 5F纯白竖向宽肋+底层砖红柱廊 + 后侧8F高密度白格栅高层翼 P10)
    handled.add(1304965479)
    add_wing(1304965479, "甲工楼 · 东实验翼", "jiagong", -288.0, -80.5, 86.0, 30.0, 22.0, 5, -2.5,
             face_src="P10 纯白竖向遮阳宽肋 + 底层暖砖红方形柱廊")
    add_wing(1304965479, "甲工楼 · 西综合翼", "jiagong_tower", -377.0, -95.5, 44.0, 56.0, 31.0, 8, -2.5,
             face_src="P10 后侧高密度白色竖格栅科研高层翼配圆润米白端墙")
    add_wing(1304965479, "甲工楼 · 中部连廊", "bridge", -343.0, -81.0, 22.0, 12.0, 18.0, 4, -2.5, entry=False,
             face_src="OSM 1304965479")

    # 15 · 产教融合园区 / 实训中心 (OSM 770621244)
    handled.add(770621244)
    add_wing(770621244, "产教融合园区 · 实训中心", "training", -334.9, -182.5, 135.0, 49.0, 16.5, 3, -1.5,
             face_src="OSM 770621244 + 导视号 15 实训工业厂房估测")

    # 16 · 天工楼 (OSM 1305851465, 沿街 4F)
    handled.add(1305851465)
    add_wing(1305851465, "天工楼", "lab", -321.7, -230.3, 154.0, 22.0, 17.6, 4, -2.5,
             face_src="OSM 1305851465 (building:levels=4) + 导视号 16")

    # 10 · 学生食堂 / 东肆餐厅 (OSM 770603817)
    handled.add(770603817)
    add_wing(770603817, "学生食堂（东肆餐厅）", "canteen", 288.7, 356.9, 80.0, 46.0, 14.2, 3, 0.0,
             face_src="OSM 770603817 + P02/P03 导视号 10")

    # 9 · 学生一至五舍 (OSM 770603791..770603795 — identical U-shape paired dorms)
    dorm_names = {
        770603791: "致远居 · 学生一舍",
        770603794: "致远居 · 学生二舍",
        770603792: "致远居 · 学生三舍",
        770603795: "致远居 · 学生四舍",
        770603793: "致远居 · 学生五舍",
    }
    for wid, dname in dorm_names.items():
        handled.add(wid)
        g_loc = loc(Polygon(ways[wid][0]).buffer(0))
        x0, y0, x1, y1 = g_loc.bounds
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        w_span = max(36.0, (x1 - x0) - 8.0)
        # North & south dorm bars + eastern connecting wing
        add_wing(wid, f"{dname} · 北翼", "dorm", cx - 3.0, y0 + 9.0, w_span, 17.5, 20.4, 6, 0.0,
                 face_src="P04–P06 致远居六层宿舍估测")
        add_wing(wid, f"{dname} · 南翼", "dorm", cx - 3.0, y1 - 9.0, w_span, 17.5, 20.4, 6, 180.0,
                 face_src="P04–P06 致远居六层宿舍估测")
        add_wing(wid, f"{dname} · 连廊", "bridge", x1 - 4.0, cy, 7.5, max(16.0, (y1 - y0) - 35.0), 20.0, 6, 0.0, entry=False,
                 face_src="OSM 平面分翼")

    # 学生六舍 (OSM 770603796 — E-shape three-wing dorm)
    handled.add(770603796)
    g6 = loc(Polygon(ways[770603796][0]).buffer(0))
    x0, y0, x1, y1 = g6.bounds
    for k, (tag, yy) in enumerate((("北翼", y0 + 9.0), ("中翼", (y0 + y1) * 0.5), ("南翼", y1 - 9.0))):
        add_wing(770603796, f"致远居 · 学生六舍 {tag}", "dorm", (x0 + x1) * 0.5 + 3.0, yy, 52.0, 17.5, 20.4, 6, 0.0 if k != 2 else 180.0,
                 face_src="P04–P06 致远居六层宿舍估测")
    add_wing(770603796, "致远居 · 学生六舍 连廊", "bridge", x0 + 4.5, (y0 + y1) * 0.5, 8.0, (y1 - y0) - 22.0, 20.0, 6, 0.0, entry=False,
             face_src="OSM 770603796")

    # 1317098446 · 南区综合宿舍/致远居新楼 (U-shape courtyard complex)
    handled.add(1317098446)
    add_wing(1317098446, "致远居南区 · 北翼", "dorm", 8.0, 253.0, 82.0, 19.0, 21.0, 6, 0.0,
             face_src="OSM 1317098446")
    add_wing(1317098446, "致远居南区 · 西翼", "dorm", -42.0, 278.0, 19.0, 56.0, 21.0, 6, 30.0,
             face_src="OSM 1317098446")
    add_wing(1317098446, "致远居南区 · 东翼", "dorm", 44.0, 286.0, 14.0, 44.0, 21.0, 6, 0.0,
             face_src="OSM 1317098446")

    # =========================================================================
    # 3. REMAINING CAMPUS OSM BUILDINGS (auto-fitted to real OSM MRR)
    # =========================================================================
    extra_meta = {
        770603818: ("国际学生公寓（七舍）东", "dorm", 6, 20.4),
        770603819: ("国际学生公寓（七舍）西", "dorm", 6, 20.4),
        770603820: ("致远居 · 东区宿舍 A", "dorm", 6, 20.4),
        770603821: ("致远居 · 东区宿舍 B", "dorm", 6, 20.4),
        770621236: ("西区教学综合楼 A", "office", 4, 16.4),
        770621237: ("西区教学综合楼 B", "office", 4, 16.4),
        770621238: ("西区实训楼 A", "lab", 4, 16.8),
        770621239: ("西区实训楼 B", "lab", 4, 16.8),
        1306356769: ("校医院与综合楼 A", "office", 8, 28.0),
        1306356770: ("校医院与综合楼 B", "office", 6, 21.6),
        1310860808: ("教工活动与后勤楼", "service", 2, 8.6),
        1310860809: ("校园配电与门卫房", "service", 1, 4.6),
        1310860810: ("教工住宅 · 4幢", "apartment", 11, 34.0),
    }

    for wid, (ps, tags) in sorted(ways.items()):
        if wid in handled or not tags.get("building") or len(ps) < 4 or ps[0] != ps[-1]:
            continue
        g_w = Polygon(ps).buffer(0)
        if not site_w.buffer(4).intersects(g_w) or g_w.intersection(site_w.buffer(2)).area <= 0.5 * g_w.area:
            continue
        g_loc = loc(g_w)
        cx, cy, w, d, ang = oriented_mrr(g_loc)
        # Keep slightly inset so every rectangle sits strictly inside campus boundary
        w = max(6.0, w - 0.6)
        d = max(6.0, d - 0.6)
        if wid in extra_meta:
            label, kind, fl, h = extra_meta[wid]
        else:
            bname = tags.get("name", f"楼栋 {wid}")
            lvl_str = tags.get("building:levels", "")
            fl = int(lvl_str) if lvl_str.isdecimal() and int(lvl_str) > 0 else 6
            if bname.endswith("幢"):
                label = f"教工住宅 · {bname}"
                kind = "apartment"
                h = round(fl * 3.1 + 1.2, 1)
            else:
                label = bname
                kind = "office" if tags.get("building") in ("college", "university") else "service"
                h = round(fl * 3.8 + 1.0, 1)
        # Ensure strictly inside boundary
        cand = rect(cx, cy, w, d, ang)
        if not site.contains(cand):
            w *= 0.94
            d *= 0.94
            cand = rect(cx, cy, w, d, ang)
            if not site.contains(cand):
                # Pull slightly inward toward campus centroid
                c_site = site.centroid
                dx, dy = c_site.x - cx, c_site.y - cy
                dist = max(1e-3, hypot(dx, dy))
                cx += dx / dist * 2.5
                cy += dy / dist * 2.5
        add_wing(
            wid, label, kind, cx, cy, w, d, h, fl, ang,
            plan_src=f"OSM {wid} 最小外接矩配准",
            face_src=f"OSM levels={tags.get('building:levels', '推定')}",
        )

    # =========================================================================
    # 4. SPORTS FACILITIES (6 real OSM polygons matching src/pidu_sports.py)
    # =========================================================================
    sport_ids = (515578723, 515578725, 515578726, 515578727, 515578728, 1304965480)
    sport_polys_local = []
    for wid in sport_ids:
        g_w = Polygon(ways[wid][0]).buffer(0)
        cx, cy, _, _, _ = sports_mrr(g_w)
        plan["sports"].append([wid, round(cx, 3), round(cy, 3)])
        sport_polys_local.append(loc(g_w))
    sports_union = unary_union(sport_polys_local)

    # =========================================================================
    # 5. BRIDGES OVER JIUZHOU LAKE (5 real OSM bridges, 770603801 玉带桥 first)
    # =========================================================================
    bridge_ids = (770603801, 770603805, 770603810, 770603813, 770621240)
    bridge_lines_local = []
    for wid in bridge_ids:
        if wid in ways:
            ps_w = ways[wid][0]
            plan["bridges"].append(xyseq(ps_w))
            bridge_lines_local.append(loc(LineString(ps_w)))

    # =========================================================================
    # 6. ROADS, FOOTWAYS, PLAZAS & TRIANGULATED SURFACES
    # =========================================================================
    footprint = unary_union(built_local)
    road_buffers = []
    foot_buffers = []
    hw_widths = {
        "primary": 11.0,
        "secondary": 9.0,
        "tertiary": 7.5,
        "primary_link": 6.5,
        "residential": 6.4,
        "service": 4.8,
        "unclassified": 6.0,
    }
    for wid, (ps, tags) in ways.items():
        hw = tags.get("highway")
        if not hw or len(ps) < 2 or tags.get("bridge") == "yes":
            continue
        ls = loc(LineString(ps))
        if not site.buffer(45).intersects(ls):
            continue
        if hw in hw_widths:
            road_buffers.append(ls.buffer(hw_widths[hw] * 0.5, quad_segs=4))
        elif hw in ("footway", "path", "cycleway", "pedestrian"):
            foot_buffers.append(ls.buffer(1.8, quad_segs=3))

    # Add parking lots as asphalt
    for wid in (770603786, 770603807):
        if wid in ways:
            road_buffers.append(loc(Polygon(ways[wid][0]).buffer(0)))

    # Main Zhongxin Ave entry road apron connecting Zhongxin Ave to Gate
    road_buffers.append(box(-22.0, -278.0, 22.0, -226.0))
    # Axis flanking service avenues around the 6 grass panels
    road_buffers.append(box(-58.0, -228.0, -50.5, -52.0))
    road_buffers.append(box(50.5, -228.0, 58.0, -52.0))

    raw_roads = clean(unary_union(road_buffers).intersection(site.buffer(36.0)))
    # Keep roads strictly clear of buildings, water, and sports
    roads_clean = clean(raw_roads.difference(footprint.buffer(0.8)).difference(water.buffer(0.6)).difference(sports_union.buffer(0.4)))

    # 6 real OSM central axis grass lawn panels (1305851466..1305851471)
    axis_grass_ids = (1305851466, 1305851467, 1305851468, 1305851469, 1305851470, 1305851471)
    axis_grass = clean(unary_union([loc(Polygon(ways[i][0]).buffer(0)) for i in axis_grass_ids if i in ways]))

    # Plazas & pedestrian paving: gate forecourt, main axis promenade, library plaza, memorial court, door pads
    plazas = [
        box(-38.0, -242.0, 38.0, -214.0),       # Main gate plaza
        box(-14.0, -216.0, 14.0, -40.0),        # Central ceremonial promenade (fountain, canal, terrace)
        box(-52.0, -68.0, 52.0, -18.0),         # Library grand front plaza
        box(-48.0, 16.0, 48.0, 50.0),           # Library rear lakeside terrace
        box(-109.0, -38.0, -63.0, -1.0),        # Chen Yi Memorial Park paved surround
        *forecourts, *foot_buffers,
    ]
    for dx, dy, da in doors_local:
        plazas.append(rect(dx, dy, 8.0, 5.5, da))
    # Subtle perimeter apron around major campus buildings
    plazas.append(footprint.buffer(2.2, quad_segs=2).difference(footprint.buffer(0.08)))

    raw_paving = clean(unary_union(plazas).intersection(site.buffer(12.0)))
    paving_clean = clean(
        raw_paving
        .difference(footprint.buffer(0.06))
        .difference(roads_clean.buffer(0.18))
        .difference(water.buffer(0.55))
        .difference(sports_union.buffer(0.35))
        .difference(axis_grass)
    )

    # The simplified kerb beside the parking apron is 14 cm across.
    # Extend the paving underneath its inner edge to close the grass seam.
    for landing in rear_landings:
        paving_clean = clean(paving_clean.union(landing.difference(roads_clean.buffer(.085))))
    kerbs = clean(roads_clean.buffer(0.20, quad_segs=2).difference(roads_clean).difference(footprint).difference(water.buffer(0.4)))
    shore_ring = clean(water.buffer(0.75, quad_segs=3).difference(water.buffer(-0.25, quad_segs=3)))

    # Continuous green campus ground apron extending smoothly to meet city background
    flat = site.buffer(65.0, quad_segs=5)
    lawn = clean(flat.difference(water))

    for spec in (
        ("草地与校园绿地", "grass", lawn, 0.0, None),
        ("九洲湖 · 湖床", "soil", water.buffer(0.4), -2.85, None),
        ("九洲湖", "water", water.buffer(0.12), -1.35, None),
        ("九洲湖 · 滨岸石驳", "sandstone", shore_ring, 0.045, -2.55),
        ("车行道路", "asphalt", roads_clean, 0.074, -0.025),
        ("路缘石", "kerb", kerbs, 0.145, 0.045),
        ("石材广场与步道", "paving", paving_clean, 0.134, 0.008),
        ("主轴草坪花坛", "grass", axis_grass.difference(paving_clean), 0.195, 0.05),
    ):
        layer = triangulate_layer(*spec)
        if layer:
            plan["surfaces"].append(layer)

    # Save site.json and inventory.csv
    DATA.mkdir(parents=True, exist_ok=True)
    site_path = DATA / "site.json"
    site_path.write_bytes((json.dumps(plan, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))

    inv_path = DATA / "inventory.csv"
    with inv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["来源 ID", "建筑或分翼", "生成模板", "东 m", "北 m", "绕 Z 度", "面宽 m", "进深 m", "檐高估计 m", "层数", "平面依据", "立面依据", "备注"])
        w.writerows(rows)

    tris = sum(len(s["f"]) for s in plan["surfaces"])
    print(f"Pidu site.json compiled: {len(B)} building wings, {len(plan['sports'])} sports, {len(plan['bridges'])} bridges, {len(plan['surfaces'])} surface layers ({tris} triangles)")
    print("Building kinds:", dict(Counter(b["kind"] for b in B)))


if __name__ == "__main__":
    compile_pidu()
