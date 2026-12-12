"""Inferred infill for CDTU Yibin. All coordinates are AEQD metres.

The generator deliberately keeps this interpretation separate from the OSM
snapshot. See docs/yibin/survey.md for assumptions, controls and uncertainty.
"""

import json

from extract_survey import LICENSE, ROOT, metrics
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import substring

data = ROOT / "data/yibin/survey"
campus = json.loads((data / "campus_m.geojson").read_text())
geom = {
    str(f["properties"]["osm_id"]): shape(f["geometry"]) for f in campus["features"]
}


def rec(x, y, a, b, d):
    return translate(rotate(box(-a / 2, -b / 2, a / 2, b / 2), d), x, y)


def wing(x, y, a, b, d, t=18, c=11, inv=False):
    g = box(-a / 2, -b / 2, a / 2, b / 2).difference(
        box(-a / 2 + c, -b / 2 + t, a, b / 2 - t)
    )
    if inv:
        g = rotate(g, 180)
    return translate(rotate(g, d), x, y)


def lab(u, v, w, h):
    return translate(
        rotate(box(u - w / 2, v - h / 2, u + w / 2, v + h / 2), 45, origin=(0, 0)),
        -322,
        -187,
    )


def north(top):
    g = Polygon([(-35, 33), (35, 33), (35, 14), (-22, 14), (-22, 4), (-35, 4)])
    return translate(rotate(g, -13 + (0 if top else 180), origin=(0, 0)), -39, 260)


gs = {
    "S01": rec(-234, 146, 67, 51, -43.5),
    "S02": rec(-303, 184, 40, 35, 46.5),
    "S03": wing(-317, 111, 64, 68, -43.5, 19, 10),
    "S04": wing(-370, 22, 61, 62, -30, 19, 12, True),
    "S05": rec(-251, 14, 88, 48, 46.5),
    "S06": lab(0, 35, 88, 30),
    "S07": lab(31, -14, 26, 62),
    "S08": lab(-15, -15, 58, 64),
    "S09": north(True),
    "S10": rec(37, -119, 49, 18, 0),
    "S11": rec(94, -181, 55, 17, 3),
    "S12": rec(147, -232, 55, 17, 4),
    "S13": rec(290, 47, 23, 15, -20),
    "S14": rec(318, 36, 21, 15, -20),
    "S15": Point(342, 31).buffer(9, quad_segs=6),
    "S16": north(False),
}

# Approximate paths, guided by the sides of the OSM blocks and campus photography.
# fmt: off
roads=[
    [(-380.6, 90.8), (-359, 121), (-342, 143), (-323, 165), (-307, 157), (-277, 125), (-252, 91)],
    [(-306.7, 20.2), (-289, 50), (-254, 89), (-245, 95), (-234, 99)],
    [(-395.5, -189.6), (-389, -165), (-366, -143), (-334, -116), (-319.6, -112.5)],
    [(-288, -131), (-263, -108), (-243, -99), (-226, -96), (-206, -98), (-181, -96), (-160, -92), (-142, -78), (-126, -70), (-107, -74)],
    [(-319, -112), (-306, -113), (-286, -102), (-274, -92), (-267, -62), (-252, -41), (-225, -28), (-210, -12), (-193, 23), (-177, 21)],
    [(-153, -99), (-139, -75), (-117, -52), (-105, -22), (-119, -3), (-132, 9), (-142, 21)],
    [(-199.2, 42.7), (-176, 57), (-164, 65), (-144, 77), (-130, 86), (-116, 90)],
    [(-143, 14), (-128, 31), (-109, 56), (-85, 72), (-66, 76), (-44, 60), (-23, 58), (-12, 51), (15, 44), (27, 46), (47, 59), (69, 71), (87, 78), (108, 75), (135, 83), (155.6, 114.2)],
    [(-88.1, 206.5), (-100, 173), (-102, 161), (-96, 150), (-97, 128), (-98, 103), (-103, 84), (-120, 79), (-144, 62), (-166, 47), (-179, 32)],
    [(-100, 173), (-62, 174), (-48, 176), (-19, 170), (-14, 154), (-2, 135), (16, 129), (28, 132), (43, 142), (54, 141), (86, 127), (109, 125), (132, 117), (155.6, 114.2)],
    [(-83, 254), (-49, 261), (-22, 257), (8, 247)],
    [(7, 244), (45, 235), (84, 218), (124, 199), (159, 185), (182, 177)],
    [(1, -92), (7, -135), (37, -150), (65, -160), (96, -162), (120, -161), (139, -191), (172, -207), (215, -268), (242, -274), (271, -249.8)],
    [(4, -90), (9, -101), (35, -103), (45, -96), (51, -85)],
    [(65, -106), (74, -139), (93, -152), (111, -159), (122, -158)],
    [(118, -155), (126, -179), (140, -193), (167, -201), (192, -214)],
    [(267, 58), (279, 66), (312, 59), (335, 51), (358, 44), (365, 26)],
    [(375, -5), (365, 26), (363, 52), (377, 74), (397, 75), (412, 57), (433, 68), (447, 93), (431, 122), (416, 121), (405, 103), (400, 78)],
    [(-96, 204), (-136, 192), (-166, 160), (-166, 151), (-175, 128), (-202, 104), (-213, 99)],
    [(-336.7, -67.6), (-355, -78), (-373, -83), (-385, -80), (-394, -70), (-391, -57), (-377, -53), (-363, -57), (-355, -78)],
]
# fmt: on

# Match the new southwest pond to an existing edge of the original lake.
water = geom["1280204342"]
shore = LineString([water.exterior.coords[0], water.exterior.coords[-2]])


def shore_pt(d):
    return tuple(shore.interpolate(d).coords[0])


lake = Polygon(
    [
        (-250, -69),
        (-244, -52),
        (-233, -42),
        (-213, -32),
        (-205, -21),
        (-193, -8),
        (-185, 7),
        shore_pt(6),
        shore_pt(21),
        (-153, 20),
        (-156, 15),
        (-157, 8),
        (-155, -5),
        (-134, -15),
        (-114, -26),
        (-123, -40),
        (-147, -51),
        (-154, -68),
        (-171, -76),
        (-188, -84),
        (-207, -83),
        (-228, -75),
    ]
)
center = geom["1240078038"]
crossing = center.intersection(lake)
bridge = substring(
    center,
    center.project(Point(crossing.coords[0])) - 4,
    center.project(Point(crossing.coords[-1])) + 4,
)
features = []


def add(i, g, kind, **kwargs):
    p = dict(survey_id=i, kind=kind, inferred=True, **metrics(g), **kwargs)
    features.append(
        {"type": "Feature", "id": i, "geometry": mapping(g), "properties": p}
    )


specs = [
    ("sports_hall", "西北体育馆", 1),
    ("canopy", "场边小棚", 1),
    ("dormitory", "西区北侧宿舍组", 6),
    ("dormitory", "西区南侧宿舍组", 6),
    ("restaurant", "西区食堂", 3),
    ("university", "西南实训楼北翼", 5),
    ("university", "西南实训楼东翼", 4),
    ("industrial", "实训大棚", 1),
    ("dormitory", "北区西端北楼", 8),
    ("university", "南侧科研孵化建筑（暂定）", 8),
    ("apartments", "南侧公寓一", 11),
    ("apartments", "南侧公寓二", 17),
    ("university", "彭炳楼北侧小楼一", 2),
    ("university", "彭炳楼北侧小楼二", 2),
    ("university", "彭炳楼东侧圆厅", 2),
    ("dormitory", "北区西端南楼", 8),
]
for i, g in gs.items():
    typ, name, n = specs[int(i[1:]) - 1]
    add(i, g, "building", building=typ, description=name, estimated_levels=n)
add(
    "W01",
    lake,
    "water",
    natural="water",
    water="pond",
    description="博翠湖西南池及桥下水道",
)
add(
    "B01",
    bridge,
    "bridge",
    bridge="yes",
    highway="residential",
    overlays_way=1240078038,
    description="两池间石拱桥",
)
for n, r in enumerate(roads, 1):
    add(f"P{n:02d}", LineString(r), "road", highway="footway")

# Protect the original footprints, routes and fields. B01 overlays the main
# road at the crossing, so check only the supplemental pedestrian links.
boundary = geom["849081801"]
base = [
    geom[str(f["properties"]["osm_id"])]
    for f in campus["features"]
    if f["properties"]["kind"] in ("building", "sport", "water")
]
links = [LineString(r) for r in roads]
for i, g in gs.items():
    occupied = base + [lake] + [h for j, h in gs.items() if j != i]
    if (
        not g.is_valid
        or not boundary.contains(g)
        or any(g.intersects(h) for h in occupied)
    ):
        raise ValueError(f"Infill conflict: {i}")
for n, link in enumerate(links, 1):
    if not boundary.contains(link) or any(
        link.intersects(h) for h in base + list(gs.values()) + [lake]
    ):
        raise ValueError(f"Check walking link P{n:02d}")
if (
    not lake.is_valid
    or lake.intersection(water).area > 1e-6
    or lake.distance(water) > 0.001
):
    raise ValueError("Southwest pond is disconnected or overlapping")

d = {
    "type": "FeatureCollection",
    "name": "supplement_m",
    "attribution": "Inferred geometry constrained by " + campus["attribution"],
    "license": LICENSE,
    "coordinate_frame": campus["coordinate_frame"],
    "features": features,
}
(data / "supplement_m.geojson").write_text(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n"
)
print(
    f"{len(features)} inferred features, pond {lake.area:.1f} m², bridge {bridge.length:.1f} m"
)
