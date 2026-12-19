"""Draw an annotated footprint and road index in local metres."""

import argparse
import json
import math
from html import escape
from pathlib import Path

from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--campus", choices=("yibin", "pidu"), default="yibin")
yibin = parser.parse_args().campus == "yibin"
DATA = ROOT / ("data/yibin/survey" if yibin else "data/survey")
FEATURES = [
    (f["properties"], shape(f["geometry"]))
    for f in json.loads((DATA / "campus_m.geojson").read_text())["features"]
]

if yibin:
    supplement = json.loads((DATA / "supplement_m.geojson").read_text())["features"]
    FEATURES.extend((f["properties"], shape(f["geometry"])) for f in supplement)
    # Keep the library tower visible on the larger overlapping podium.
    FEATURES.sort(key=lambda p: p[0].get("osm_id") == 1280204336)

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="3960" height="2970" viewBox="-645 -515 1320 990">',
    '<rect x="-645" y="-515" width="1320" height="990" fill="#f5f5ef"/>',
    '<g font-family="Noto Sans CJK SC, sans-serif">',
]
add = svg.append


def label(x, y, txt, size=6, color="#153c48", angle=0, anchor="middle"):
    add(
        f'<text transform="translate({x:.2f},{-y:.2f}) rotate({angle:.2f})" text-anchor="{anchor}" '
        f'font-size="{size:.2f}" fill="{color}">{escape(str(txt))}</text>'
    )


def points(coords):
    return " ".join(f"{x:.2f},{-y:.2f}" for x, y in coords)


label(
    -615,
    476,
    "成都工业学院   宜宾校区     /     平面索引"
    if yibin
    else "成都工业学院   郫都校区     /     平面索引",
    19,
    anchor="start",
)
label(
    645,
    476,
    "CDTU    /    "
    + ("YIBIN" if yibin else "PIDU")
    + "         •         WGS 84   /   AEQD       +X EAST     +Y NORTH",
    8,
    anchor="end",
)
label(
    -615,
    455,
    "数字编号为 OpenStreetMap 要素 ID     ·     原点  "
    + ("104.6910081° E   28.8321458° N" if yibin else "103.8842376° E   30.7902409° N")
    + "     ·     格网  100 m",
    8,
    anchor="start",
)
for kind, color, edge in [
    ("boundary", "#eaf1e4", "#4b7963"),
    ("grass", "#9ecc96", "#78ae73"),
    ("water", "#85c9da", "#468f9e"),
    ("sport", "#e5d6ba", "#b1a17f"),
    ("monument", "#dcd4ee", "#926db5"),
    ("parking", "#cbced0", "#939798"),
    ("road", "none", "#ffffff"),
    ("bridge", "none", "#b18d5b"),
    ("building", "#316b81", "#1a5369"),
    ("tree", "#58884b", "#58884b"),
    ("tower", "#db8e26", "#a06f15"),
]:
    for p, g in FEATURES:
        if p["kind"] != kind:
            continue
        ref = p.get("survey_id") or f"{p['osm_type']}/{p['osm_id']}"
        add(
            f"<g><title>{ref} {escape(p.get('description', p.get('name', kind)))}</title>"
        )
        if g.geom_type == "Polygon":
            fill = "#657b8f" if p.get("building") == "dormitory" else color
            if p.get("inferred"):
                fill = "#b9673d" if kind == "building" else "#83b3c0"
            if p.get("osm_id") == 1280204339:
                fill = "#53859a"
            if p.get("leisure") == "swimming_pool":
                fill = "#afd4d7"
            add(
                f'<polygon points="{points(g.exterior.coords)}" fill="{fill}" stroke="{edge}" stroke-width="{1 if kind == "boundary" else 0.45}"/>'
            )
        elif g.geom_type == "LineString":
            dash = (
                'stroke-dasharray="4,2"'
                if p.get("construction") or (p.get("inferred") and kind == "road")
                else ""
            )
            width = 2 if p.get("highway") == "footway" else 5
            for stroke, w in [("#afbcb5", width + 1), (edge, width)]:
                add(
                    f'<polyline points="{points(g.coords)}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" {dash}/>'
                )
        else:
            add(
                f'<circle cx="{g.x:.2f}" cy="{-g.y:.2f}" r="2.5" fill="{color}" stroke="{edge}" stroke-width=".5"/>'
            )
        add("</g>")

for x in range(-600, 601, 100):
    add(
        f'<path d="M {x} -435 V 414" stroke="#54766d" stroke-opacity=".20" stroke-width=".4" />'
    )
    label(x, -424, x)
for y in range(-400, 401, 100):
    add(
        f'<path d="M -606 {-y} H 645" stroke="#54766d" stroke-opacity=".20" stroke-width=".4" />'
    )
    label(-619, y - 2, y)

for p, g in FEATURES:
    kind = p["kind"]
    uid = p.get("osm_id") or p["survey_id"]
    c = g.centroid
    if kind in ("road", "bridge"):
        a, b = [g.interpolate(f, normalized=True) for f in (0.44, 0.56)]
        ang = (90 - math.degrees(math.atan2(b.y - a.y, b.x - a.x))) % 180 - 90
        m = g.interpolate(0.5, normalized=True)
        label(m.x, m.y - 1, uid, 3.0, "#595855" if kind == "road" else "#683800", ang)
    elif kind in ("building", "sport", "parking", "monument", "grass"):
        ang = (90 - p["axis_deg_east_ccw"]) % 180 - 90
        size = min(5.6, p["obb_long_m"] / (len(str(uid)) * 0.62))
        name = p.get("name") or {
            "badminton": "羽毛球场",
            "soccer": "足球场",
            "basketball": "篮球场",
            "table_tennis": "乒乓球场",
            "swimming_pool": "泳池区",
            "stadium": "运动场",
            "library": "图书馆",
            "parking": "停车场",
            "dormitory": "学生宿舍",
        }.get(
            p.get("sport") or p.get("leisure") or p.get("amenity") or p.get("building")
        )
        if uid == 1280204339:
            c = Point(77, -15)
            ang = 35
        if p.get("inferred"):
            name = None
            ang = 0
            size = 7
        if kind == "grass":
            size = 3.7
        add(f'<g transform="translate({c.x:.2f} {-c.y:.2f}) rotate({ang:.2f})">')
        # Irregular U and H plans may have centroids outside the footprint.
        inside = g.contains(c) and g.exterior.distance(c) > 7
        dark = kind == "building" and inside
        text_color = "#ffffff" if dark else "#103742"
        if not dark and kind == "building":
            w = (len(str(uid)) * 0.59 + 1.2) * size
            h = (2.3 if name else 1.35) * size
            add(
                f'<rect x="{-w / 2:.2f}" y="{-h / 2:.2f}" width="{w:.2f}" height="{h:.2f}" fill="#fffffb" fill-opacity=".94" rx=".9"/>'
            )
        if name:
            label(0, 0.8, name, size, text_color)
        label(0, -size if name else -size * 0.4, uid, size, text_color)
        add("</g>")
    elif kind == "water" and uid == "W01":
        label(-189, -49, "W01", 7)
    elif kind in ("tower", "tree"):
        label(c.x, c.y + 4, uid, 3.8)

label(-566, 350, "N", 11)
add('<path d="M -566 -344 l -7 25 7 -5 7 5 Z" fill="#163d48"/>')
label(-566, 291, "校园边界   849081801" if yibin else "校园边界   430133627", 7)
label(-566, 276, "水体   1280204342" if yibin else "水体   770603797", 7, "#317e99")
if yibin:
    label(-566, 251, "推断要素", 9, "#9d491c")
    label(-566, 235, "S   建筑    /    P   步道", 7)
    label(-566, 221, "W   水面    /    B   桥梁", 7)
    for k, line in enumerate(
        [
            "S01 · 02    体育馆与场棚",
            "S03 · 04    西侧宿舍区",
            "S05           食堂（位置推定）",
            "S06 – 08    西南实训区",
            "S09 · 16    北侧宿舍区",
            "S10 – 12    南侧楼群",
            "S13 – 15    彭炳楼附院",
            "W01          西南池",
            "B01           石拱桥",
        ]
    ):
        label(-603, 195 - k * 15, line, 6, anchor="start")
else:
    label(-566, 261, "虚线   OSM 标注施工", 7)
add(
    '<path d="M 444 386 h 200 M444 382 v 8 M544 382 v 8 M644 382 v 8" stroke="#163d48" stroke-width="1.5"/>'
)
for x, txt in [(444, 0), (544, 100), (644, "200 m")]:
    label(x, -400, txt, 6)
label(
    -615,
    -451,
    "© OpenStreetMap contributors     /     openstreetmap.org/copyright     /     ODbL 1.0",
    7,
    anchor="start",
)
label(645, -451, "仅作建模底图    ·    未核实楼名与用途详见测绘记录", 7, anchor="end")
add("</g></svg>")
(DATA / "index.svg").write_text("\n".join(svg) + "\n")
