"""Extract a CDTU campus and its street context from a local OSM API XML map.

Python 3.10+, pyproj and shapely. See docs/yibin/survey.md for the exact
map query. Does not contact the OSM API. Run again only for a new snapshot.
"""

import argparse
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
CAMPUSES = {
    "yibin": ("849081801", 104.6910081, 28.8321458, "data/yibin/survey"),
    "pidu": ("430133627", 103.8842376, 30.7902409, "data/survey"),
}
ATTRIBUTION = "© OpenStreetMap contributors, https://www.openstreetmap.org/copyright"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"


def tags(node):
    return {n.attrib["k"]: n.attrib["v"] for n in node.findall("tag")}


def classify(t):
    if "building" in t:
        return "building"
    if "leisure" in t:
        return "sport"
    if t.get("amenity") == "university":
        return "boundary"
    if t.get("amenity") == "parking":
        return "parking"
    if t.get("historic") == "monument":
        return "monument"
    if t.get("natural") in ("tree", "water"):
        return t["natural"]
    if t.get("landuse") == "grass":
        return "grass"
    if t.get("man_made") == "tower":
        return "tower"
    if t.get("bridge") == "yes":
        return "bridge"
    if "highway" in t:
        return "road"
    return "other"


def metrics(g):
    props = {
        "centroid_x_m": round(g.centroid.x, 2),
        "centroid_y_m": round(g.centroid.y, 2),
    }
    if g.area:
        props["area_m2"] = round(g.area, 2)
        v = g.minimum_rotated_rectangle.exterior.coords
        edges = [(v[j + 1][0] - v[j][0], v[j + 1][1] - v[j][1]) for j in [0, 1]]
        a, b = sorted(edges, key=lambda xy: -math.hypot(*xy))
        props.update(
            obb_long_m=round(math.hypot(*a), 2),
            obb_short_m=round(math.hypot(*b), 2),
            axis_deg_east_ccw=round(math.degrees(math.atan2(a[1], a[0])) % 180, 3),
        )
    if g.geom_type == "LineString":
        props["length_m"] = round(g.length, 2)
    return props


def write(folder, name, features, frame):
    data = {
        "type": "FeatureCollection",
        "name": name,
        "attribution": ATTRIBUTION,
        "license": LICENSE,
        "coordinate_frame": frame,
        "features": features,
    }
    (folder / (name + ".geojson")).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )


def extract(osm, campus, destination):
    boundary_id, lon, lat, _ = CAMPUSES[campus]
    frame = f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs"
    project = Transformer.from_crs("EPSG:4326", frame, always_xy=True).transform
    root = ET.parse(osm)
    nodes = {
        n.attrib["id"]: (float(n.attrib["lon"]), float(n.attrib["lat"]))
        for n in root.findall("node")
    }
    ways = {}
    for element in root.findall("way"):
        coords = [nodes[n.attrib["ref"]] for n in element.findall("nd")]
        t = tags(element)
        closed = len(coords) > 3 and coords[0] == coords[-1]
        if closed and ("highway" not in t or t.get("area") == "yes"):
            g = Polygon(coords)
        else:
            g = LineString(coords)
        ways[element.attrib["id"]] = g, element
    boundary = ways[boundary_id][0]
    b = transform(project, boundary)
    extent = box(*b.envelope.buffer(150).bounds)
    raw, local, context = [], [], []

    def emit(element, geometry, metric, external=False):
        meta = element.attrib
        props = dict(
            osm_id=int(meta["id"]),
            osm_type=element.tag,
            kind=classify(tags(element)),
            version=int(meta["version"]),
            timestamp=meta["timestamp"],
            **tags(element),
        )
        props.update(metrics(metric))
        props["osm_nodes"] = (
            [int(n.attrib["ref"]) for n in element.findall("nd")]
            if element.tag == "way"
            else [int(meta["id"])]
        )
        feature = {
            "type": "Feature",
            "id": element.tag + "/" + meta["id"],
            "properties": props,
        }
        if external:
            # The external centreline is clipped. Its vertices are no longer
            # in one-to-one correspondence with nodes of the full OSM way.
            props["source_nodes"] = props.pop("osm_nodes")
            context.append(dict(**feature, geometry=mapping(metric)))
        else:
            raw.append(dict(**feature, geometry=mapping(geometry)))
            local.append(dict(**feature, geometry=mapping(metric)))

    for g, element in ways.values():
        if g.centroid.within(boundary) and g.intersects(boundary):
            emit(element, g, transform(project, g))
        elif tags(element).get("highway") in {
            "secondary",
            "secondary_link",
            "primary",
            "primary_link",
            "tertiary",
            "motorway",
        }:
            road = transform(project, g)
            if road.distance(b) < 100:
                clip = road.intersection(extent)
                if clip.geom_type != "LineString":
                    raise ValueError(
                        f"Unexpected clipped street geometry for way {element.attrib['id']}"
                    )
                emit(element, g, clip, external=True)
    for element in root.findall("node"):
        point = Point(nodes[element.attrib["id"]])
        if tags(element) and point.within(boundary):
            emit(element, point, transform(project, point))

    destination.mkdir(parents=True, exist_ok=True)
    write(destination, "campus", raw, "OGC:CRS84 (longitude, latitude)")
    write(destination, "campus_m", local, frame)
    write(destination, "context_m", context, frame)
    print(
        campus,
        Counter(f["properties"]["kind"] for f in local),
        "external roads",
        len(context),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("osm", type=Path)
    parser.add_argument("--campus", choices=CAMPUSES, default="yibin")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    extract(args.osm, args.campus, args.output or ROOT / CAMPUSES[args.campus][-1])
