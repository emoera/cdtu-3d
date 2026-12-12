"""Compare TJAD's 1700 x 1604 site plan (Y03, image 005) to Yibin buildings.

Run from any directory. No network access, input image, or generated files
are needed. See docs/yibin/public-works.md for provenance and limits.
"""

import json
from pathlib import Path

from shapely.geometry import Polygon, shape

SURVEY = Path(__file__).resolve().parents[1] / "data/yibin/survey"

# Hand-read pixels (right, down), origin at top left. Use OSM node IDs so
# reversing or rotating the starting point of a polygon does not change the fit.
ACTIVITY = {  # way 1280204340, main outline including the oblique west wing
    11883835272: (740, 579),
    11883835273: (740, 783),
    11883835274: (588, 937),
    11883835275: (678, 1030),
    11883835276: (761, 947),
    11883835277: (1009, 947),
    11883835278: (1009, 579),
}
LAB = {  # way 1280204331, five outer corners across the lake
    11883830511: (1015, 1283),
    11883830512: (1174, 1440),
    11883830515: (1572, 1451),
    11883830516: (1570, 1239),
    11883830520: (1174, 1118),
}
# Independent of the controls. Trace the principal roof, not the thin
# stepped outline below the south edge of dormitory 6.
TARGETS = {
    "学生宿舍6": [
        (1186, 86),
        (1504, 128),
        (1529, 63),
        (1612, 94),
        (1557, 242),
        (1172, 192),
    ],
    "体育训练中心": [(298, 360), (560, 616), (334, 848), (71, 591)],
}


def read_survey():
    nodes, buildings = {}, {}
    for name in ("campus_m", "supplement_m"):
        layer = json.loads((SURVEY / f"{name}.geojson").read_text(encoding="utf-8"))
        for feature in layer["features"]:
            props = feature["properties"]
            if props["kind"] != "building":
                continue
            geom = shape(feature["geometry"])
            buildings[feature["id"]] = geom
            if "osm_nodes" in props:
                for node, xy in zip(
                    props["osm_nodes"], geom.exterior.coords, strict=True
                ):
                    nodes[node] = complex(*xy)
    return nodes, buildings


def fit(controls, nodes):
    """Least-squares similarity, E + iN = scale_rotation * (u - iv) + offset."""
    src = [complex(u, -v) for u, v in controls.values()]
    dst = [nodes[node] for node in controls]
    mean_src, mean_dst = sum(src) / len(src), sum(dst) / len(dst)
    numerator = sum(
        (a - mean_src).conjugate() * (b - mean_dst) for a, b in zip(src, dst)
    )
    scale_rotation = numerator / sum(abs(a - mean_src) ** 2 for a in src)
    offset = mean_dst - scale_rotation * mean_src
    errors = [abs(scale_rotation * a + offset - b) for a, b in zip(src, dst)]
    rms = (sum(error**2 for error in errors) / len(errors)) ** 0.5
    return scale_rotation, offset, rms


def compare(controls, nodes, buildings):
    scale_rotation, offset, rms = fit(controls, nodes)
    print(f"{len(controls)} points   {abs(scale_rotation):.6f} m/px   RMS {rms:.2f} m")
    for label, pixels in TARGETS.items():
        coords = [scale_rotation * complex(u, -v) + offset for u, v in pixels]
        target = Polygon((z.real, z.imag) for z in coords)
        center = target.centroid
        print(f"  {label}  ({center.x:.2f}, {center.y:.2f}) m")
        for key, footprint in buildings.items():
            overlap = target.intersection(footprint).area
            if overlap:
                iou = overlap / (target.area + footprint.area - overlap)
                print(f"    {key}  IoU {iou:.3f}")
        if label == "学生宿舍6":
            print(f"    S09  minimum gap {target.distance(buildings['S09']):.2f} m")


if __name__ == "__main__":
    survey_nodes, footprints = read_survey()
    compare(ACTIVITY, survey_nodes, footprints)
    compare(ACTIVITY | LAB, survey_nodes, footprints)
