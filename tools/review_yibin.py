"""Independent, pre-render geometry checks against the Yibin site manifest.

Run from the repo root. Prints JSON for each build. A hit is a review item,
not necessarily a collision in the 3-D mesh. Rectangles and crown spheres
intentionally avoid depending on the scene builder's placement code.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate
from shapely.geometry import Polygon, box, shape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/yibin"
sys.path.insert(0, str(ROOT / "src"))
# This module only imports bpy in its Blender installation function.
import yibin_camera as camera

# Width by length in metres. Small attachments are excluded.
SIZES = {
    "car": (1.826, 4.62),
    "bike": (0.38, 1.78),
    "scooter": (0.51, 1.65),
    "lamp": (0.26, 0.26),
    "notice": (1.8, 0.26),
    "bin": (0.44, 0.44),
    "bollard": (0.2, 0.2),
    "bench": (1.7, 0.53),
}
# Estimated crown centre above ground and radius, both before scaling.
CROWNS = {
    "camphor": (7, 4.2),
    "plum": (4.7, 3.4),
    "willow": (6.0, 4.0),
    "sapling": (4, 1.7),
    "ginkgo": (6, 3.0),
    "bamboo": (4.0, 1.1),
}


def rect(x, y, angle, width, depth):
    return rotate(
        box(x - width / 2, y - depth / 2, x + width / 2, y + depth / 2), angle
    )


def envelope(item):
    if "outline" in item:
        return Polygon(item["outline"])
    pose = item["pose"]
    outer = rect(*pose, *item["size"][:2])
    return outer.difference(rect(*pose, *item["court"])) if item["court"] else outer


def flight(props, buildings):
    trees = [p for p in props if p[0] in CROWNS]
    centres = np.array([[p[1], p[2], p[3] + CROWNS[p[0]][0] * p[5]] for p in trees])
    radii = np.array([CROWNS[p[0]][1] * p[5] for p in trees])
    frame_hits = {}
    for i, shot in enumerate(camera.SHOTS):
        first = 1 + i * camera.STRIDE
        path = np.array(
            [camera.pose(f)[0] for f in range(first, first + camera.STRIDE)]
        )
        in_building = np.zeros(len(path), dtype=bool)
        for b, g in buildings:
            if path[:, 2].min() <= b["size"][2]:
                in_building |= sh.contains_xy(g, path[:, 0], path[:, 1]) & (
                    path[:, 2] <= b["size"][2]
                )
        result = {"building_frames": int(in_building.sum())}
        if trees:
            gaps = np.linalg.norm(path[:, None, :] - centres, axis=2) - radii
            result["crown_frames"] = int(np.any(gaps < 0, axis=1).sum())
            result["crown_gap_m"] = round(float(gaps.min()), 1)
        frame_hits[shot.name] = result
    return frame_hits


def audit(path):
    raw = path.read_bytes()
    site = json.loads(raw)
    sources = {}
    for name in ("campus_m", "supplement_m"):
        data = json.loads((DATA / "survey" / f"{name}.geojson").read_text())
        for feature in data["features"]:
            p = feature["properties"]
            sources[str(p.get("survey_id") or p.get("osm_id"))] = shape(
                feature["geometry"]
            )
    border = Polygon(site["outline"])
    shore = sh.union_all([Polygon(s) for s in site["shore"]])
    sport = sh.union_all([sources[str(i)] for i, _, _ in site["sports"]])
    envelopes = [(b, envelope(b)) for b in site["buildings"]]
    # A freestanding emblem and a gate spanning an open plaza do not
    # occupy their entire bounding rectangles.
    occupied = [(b, g) for b, g in envelopes if b["id"] not in ("G", "E")]
    solid = sh.union_all([g for b, g in occupied])
    refs = {}
    for key in dict.fromkeys(b["id"] for b, g in occupied):
        if key not in sources:
            continue
        proxy = sh.union_all([g for b, g in occupied if b["id"] == key])
        source = sources[key]
        refs[key] = {
            "centroid_delta_m": round(proxy.centroid.distance(source.centroid), 2),
            "iou": round(proxy.intersection(source).area / proxy.union(source).area, 3),
        }
    props = site["props"]
    points = sh.points([(p[1], p[2]) for p in props])
    inside = sh.contains(solid, points)
    small = [p for p in props if p[0] in SIZES]
    bounds = [rect(p[1], p[2], p[4], *(d * p[5] for d in SIZES[p[0]])) for p in small]
    pairs = sh.STRtree(bounds).query(bounds, predicate="intersects")
    overlaps = []
    for i, j in pairs.T:
        if i < j and bounds[i].intersection(bounds[j]).area > 0.04:
            overlaps.append((small[i][:3], small[j][:3]))
    surfaces = {}
    for t in site["surfaces"]:
        polygons = [Polygon([t["v"][i] for i in f]) for f in t["f"]]
        valid = [g for g in polygons if g.is_valid and g.area > 1e-8]
        report = {"faces": len(polygons), "degenerate": len(polygons) - len(valid)}
        if t["mat"] in ("asphalt", "paving"):
            pavement = sh.union_all(valid)
            report.update(
                footprint_overlap_m2=round(pavement.intersection(solid).area, 2),
                interior_overlap_m2=round(
                    pavement.intersection(solid.buffer(-0.6)).area, 2
                ),
                pond_overlap_m2=round(pavement.intersection(shore).area, 2),
            )
        surfaces[t["label"]] = report
    return {
        "site_sha256": hashlib.sha256(raw).hexdigest(),
        "envelopes": len(envelopes),
        "outside": [b["name"] for b, g in envelopes if not border.contains(g)],
        "over_water": [b["name"] for b, g in envelopes if g.intersects(shore)],
        "over_sports": [b["name"] for b, g in envelopes if g.intersects(sport)],
        "footprints": refs,
        "prop_count": len(props),
        "interior_prop_centres": Counter(
            p[0] for p, h in zip(props, inside, strict=True) if h
        ),
        "object_overlaps": overlaps,
        "surfaces": surfaces,
        "camera": flight(props, envelopes),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=DATA / "site.json")
    options = parser.parse_args()
    print(json.dumps(audit(options.site), indent=2, ensure_ascii=False))
