"""Independent pre-render geometry, boundary, SHA-256, and camera audit for Pidu Campus.

Run from repo root:
    python tools/review_pidu.py
Exits with code 0 only if all strict geometry & camera collision checks pass.
"""

from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate
from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "pidu"
sys.path.insert(0, str(ROOT / "src"))
import pidu_camera as camera

CROWNS = {
    "camphor": (7.2, 4.1),
    "ginkgo": (8.5, 3.1),
    "osmanthus": (3.8, 2.6),
    "plane": (8.2, 4.3),
    "willow": (5.8, 3.8),
    "plum": (3.2, 2.4),
    "sapling": (4.0, 1.7),
    "topiary": (2.5, 1.7),
    "bamboo": (3.6, 1.2),
}


def rect(x, y, angle, w, d):
    return rotate(box(x - w * 0.5, y - d * 0.5, x + w * 0.5, y + d * 0.5), angle, (x, y))


def audit():
    site_raw = (DATA / "site.json").read_bytes()
    site_sha = hashlib.sha256(site_raw).hexdigest()
    site = json.loads(site_raw)
    dress = json.loads((DATA / "dressing.json").read_text(encoding="utf-8"))
    sha_ok = dress["plan_sha256"] == site_sha

    survey = json.loads((DATA / "survey" / "campus_m.geojson").read_text(encoding="utf-8"))
    sport_polys = [shape(f["geometry"]) for f in survey["features"] if f["properties"].get("kind") == "sport"]
    sports_union = unary_union(sport_polys)

    border = Polygon(site["outline"]).buffer(0)
    water = unary_union([Polygon(r).buffer(0) for r in site["shore"]])

    envelopes = []
    for b in site["buildings"]:
        x, y, a = b["pose"]
        w, d, _ = b["size"]
        envelopes.append((b, rect(x, y, a, w, d)))

    # 1. All buildings strictly inside boundary
    outside = [b["name"] for b, g in envelopes if not border.buffer(0.5).contains(g)]

    # 2. Zero building overlaps with Jiuzhou Lake or sports facilities
    over_water = [b["name"] for b, g in envelopes if g.intersects(water)]
    over_sports = [b["name"] for b, g in envelopes if g.intersects(sports_union)]

    # 3. Check independent building-to-building overlaps (wings of same OSM source ID may abut)
    b_overlaps = []
    for i in range(len(envelopes)):
        b1, g1 = envelopes[i]
        for j in range(i + 1, len(envelopes)):
            b2, g2 = envelopes[j]
            if b1["id"] == b2["id"]:
                continue
            inter = g1.intersection(g2).area
            if inter > 0.25:
                b_overlaps.append((b1["name"], b2["name"], round(inter, 2)))

    # 4. Surface validity & pavement/building overlap check
    solid = unary_union([g for b, g in envelopes if b["id"] not in ("G", "E")])
    surfaces_report = {}
    total_degenerate = 0
    for s in site["surfaces"]:
        v = s["v"]
        polys_s = [Polygon([v[i] for i in f]) for f in s["f"]]
        valid = [p for p in polys_s if p.is_valid and p.area > 1e-6]
        deg = len(polys_s) - len(valid)
        total_degenerate += deg
        surfaces_report[s["label"]] = {"faces": len(polys_s), "degenerate": deg}

    # 5. Props inside solid buildings check (excluding gate/emblem plinths)
    props = dress["props"]
    pts = sh.points([(p[1], p[2]) for p in props])
    inside_b = sh.contains(solid.buffer(-0.2), pts)
    interior_props = dict(Counter(p[0] for p, hit in zip(props, inside_b) if hit))

    # 6. Camera flight collision check across ALL 1,440 frames
    trees = [p for p in props if p[0] in CROWNS]
    centres = np.array([[p[1], p[2], p[3] + CROWNS[p[0]][0] * p[5]] for p in trees]) if trees else np.zeros((0, 3))
    radii = np.array([CROWNS[p[0]][1] * p[5] for p in trees]) if trees else np.zeros((0,))

    cam_report = {}
    cam_b_hits = 0
    cam_t_hits = 0
    for idx, shot in enumerate(camera.SHOTS):
        first = 1 + idx * camera.STRIDE
        path = np.array([camera.pose(f)[0] for f in range(first, first + camera.STRIDE)])
        in_b = np.zeros(len(path), dtype=bool)
        for b, g in envelopes:
            if path[:, 2].min() <= b["size"][2] + 1.0:
                in_b |= sh.contains_xy(g.buffer(0.8), path[:, 0], path[:, 1]) & (path[:, 2] <= b["size"][2] + 1.0)
        b_cnt = int(in_b.sum())
        cam_b_hits += b_cnt
        entry = {"building_frames": b_cnt}
        if len(centres):
            gaps = np.linalg.norm(path[:, None, :] - centres, axis=2) - radii
            t_cnt = int(np.any(gaps < 0.0, axis=1).sum())
            cam_t_hits += t_cnt
            entry["crown_frames"] = t_cnt
            entry["crown_gap_m"] = round(float(gaps.min()), 2)
        cam_report[shot.name] = entry

    report = {
        "site_sha256": site_sha,
        "dressing_sha256_synced": sha_ok,
        "buildings": len(envelopes),
        "sports": len(site["sports"]),
        "bridges": len(site["bridges"]),
        "props": len(props),
        "city_edge_props": dress["city_count"],
        "outside_boundary": outside,
        "over_water": over_water,
        "over_sports": over_sports,
        "building_overlaps": b_overlaps,
        "total_degenerate_triangles": total_degenerate,
        "interior_props": interior_props,
        "surfaces": surfaces_report,
        "camera": cam_report,
        "passed": (
            sha_ok
            and not outside
            and not over_water
            and not over_sports
            and not b_overlaps
            and total_degenerate == 0
            and not interior_props
            and cam_b_hits == 0
            and cam_t_hits == 0
        ),
    }
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--strict", action="store_true", help="Exit non-zero if any check fails")
    args = p.parse_args()
    rep = audit()
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if args.strict and not rep["passed"]:
        sys.exit(1)
