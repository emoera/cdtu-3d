"""Build the Pidu city background, separate from the campus survey and Blender.

See docs/pidu/urban-context.md for attribution, coordinate and layer conventions.
The source cache is deliberately outside the checkout. No geocoding or API keys.
"""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import shutil
from urllib.request import Request, urlopen

import numpy as np
from pyproj import Transformer
import shapely as sh
from shapely.geometry import LineString, Polygon, box, shape

PIDU = Path(__file__).resolve().parents[1] / "data/pidu"
CRS = "+proj=aeqd +lat_0=30.7902409 +lon_0=103.8842376 +datum=WGS84 +units=m"
EXTENT = 3000
REGION = box(-EXTENT, -EXTENT, EXTENT, EXTENT)
OSM_FILE = "urban-context.json.gz"
CC_FILE = "urban-context.cc.json.gz"
OSM_LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
CC_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
MIRROR = (
    "https://huggingface.co/datasets/DannHiroaki/China-Building-Footprints-CMAB-Mirror"
    "/resolve/54a422e56d7a41fad2b9028710b58d717bead9cd/sichuan/processed_chengdu20230308_all."
)
SOURCES = {
    "sc.osm.pbf": (
        "https://download.geofabrik.de/asia/china/sichuan/sichuan-261218.osm.pbf",
        "ebe770c0bb983f4b3421e0fecaa3c034392642500f413bbe51d36ab706a4b933",
    ),
    "wc.tif": (
        "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
        "ESA_WorldCover_10m_2021_v200_N30E102_Map.tif",
        "03b137637b20922f19409e8a1b2a3db65efd83a0f9b782c887f13ed9fc878ff4",
    ),
    "cnbh.tif": (
        "https://zenodo.org/api/records/7923866/files/CNBH10m_X103Y31.tif/content",
        "6a54536a5ddb68e6da3d46684fd543f524b0c93719ffc4c00c5773aa228a8c67",
    ),
    "cmab.shp": (MIRROR + "shp", "f516a5dd65d4c2109638fa02b0e3e47c17090b91c6862708ce58d32636adda69"),
    "cmab.shx": (MIRROR + "shx", "158a1fb7fea76d5a6ab5c8cc5b53f16efcf78f163c872481f7785168cc54194e"),
    "cmab.dbf": (MIRROR + "dbf", "4adfd5d0b527b614e29e2f7e5f7c5fe9e2c5167aa9e688bf715d3b71b0b6a281"),
    "cmab.prj": (MIRROR + "prj", "f2e7fb14d55bdd8d6a3bc2c272a48729d8f9d0ad72936e20eae6a9a81c2fccd0"),
}
WIDTH = {
    "motorway": 11.35, "trunk": 10.0, "primary": 8.2, "secondary": 7.6, "tertiary": 7.2,
    "residential": 5.6, "unclassified": 5.5, "motorway_link": 5.1, "trunk_link": 4.9,
    "primary_link": 4.8, "secondary_link": 4.5, "tertiary_link": 4.3, "service": 4.1,
    "living_street": 4.1,
}
PATH_WIDTH = {"footway": 2.4, "path": 1.8, "cycleway": 2.6, "pedestrian": 4.2, "track": 3.2}
WATER_WIDTH = {"river": 12.0, "stream": 3.4, "drain": 1.5}
USES = {
    "Residence": "residential", "Office": "office", "Industry": "industrial",
    "Business": "commercial", "Public service": "public", "Other": "yes",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(cache, key):
    url, checksum = SOURCES[key]
    dest = cache / key
    if not dest.exists():
        part = dest.with_suffix(dest.suffix + ".part")
        print("Fetching", key, flush=True)
        req = Request(url, headers={"User-Agent": "CDTU-Walk-Pidu-background/1.0"})
        with urlopen(req, timeout=120) as stream, part.open("wb") as output:
            shutil.copyfileobj(stream, output, length=1024 * 1024)
        if digest(part) != checksum:
            raise ValueError(f"Unexpected SHA-256 for {part}")
        part.replace(dest)
    elif digest(dest) != checksum:
        raise ValueError(f"Unexpected SHA-256 for cached {dest}")
    return dest


def transform(origin, dest):
    return Transformer.from_crs(origin, dest, always_xy=True)


def parts(g, kind):
    if g.is_empty:
        return
    if isinstance(g, kind):
        yield g
    elif hasattr(g, "geoms"):
        for geom in g.geoms:
            yield from parts(geom, kind)


def rings(geom, tolerance, min_area, precision=0.01):
    """Return simple CCW external rings in metres, without the closing point."""
    for poly in parts(geom, Polygon):
        # The Blender background extruder consumes a single exterior. Never encode
        # interior holes by splicing vertex sequences into a self-intersecting ring.
        outline = Polygon(poly.exterior).simplify(tolerance)
        for p in parts(sh.set_precision(outline, precision), Polygon):
            if p.area > min_area:
                pts = sh.orient_polygons(p).exterior.coords[:-1]
                yield [[round(x, 2), round(y, 2)] for x, y in pts]


def sample_grid(srcfile):
    """Pixel-containing-cell lookup on the local SW-origin 10 m grid."""
    import rasterio

    axis = np.arange(-EXTENT + 5, EXTENT, 10)
    x, y = np.meshgrid(axis, axis)
    with rasterio.open(srcfile) as src:
        u, v = transform(CRS, src.crs).transform(x, y)
        col, row = ~src.transform * (u, v)
        col, row = np.floor(col).astype(int), np.floor(row).astype(int)
        x0, y0 = col.min(), row.min()
        if x0 < 0 or y0 < 0 or col.max() >= src.width or row.max() >= src.height:
            raise ValueError(f"{srcfile} does not cover the whole area")
        window = rasterio.windows.Window(x0, y0, col.max() - x0 + 1, row.max() - y0 + 1)
        pixels = src.read(1, window=window)
        return pixels[row - y0, col - x0]


def land_cover(cache):
    classes = sample_grid(cache / "wc.tif")
    if not set(np.unique(classes)) <= {10, 20, 30, 40, 50, 60, 70, 80, 90}:
        raise ValueError("Unexpected WorldCover class or nodata")
    rows = [bytes(row // 10 + 48).decode("ascii") for row in classes]
    return {
        "origin": [-EXTENT, -EXTENT], "step": 10, "size": len(rows), "rows": rows,
        "source": "Zanaga et al., ESA WorldCover 10 m 2021 v200, https://doi.org/10.5281/zenodo.7254221",
        "credit": "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) "
                  "processed by ESA WorldCover consortium",
        "change": "Nearest pixel at local grid cell centres. Multiply each digit by 10 for the ESA code.",
    }


def cmab_outlines(cache):
    """Read the complete local CMAB layer without consulting OSM or the campus."""
    import shapefile

    margin = EXTENT + 300
    bounds = transform(CRS, 3857).transform_bounds(-margin, -margin, margin, margin)
    tx = transform(3857, CRS)
    with shapefile.Reader(str(cache / "cmab.shp"), encoding="utf-8") as source:
        for record in source.iterShapeRecords(bbox=bounds, fields=["merged_id", "Function", "Height"]):
            attrs = record.record.as_dict()
            g = sh.transform(shape(record.shape.__geo_interface__), tx.transform, interleaved=False)
            for p in parts(sh.make_valid(g), Polygon):
                if p.area > 16:
                    yield int(attrs["merged_id"]), USES[attrs["Function"]], round(attrs["Height"], 1), p


def align_roofs(features, cache):
    """One translation for all roof outlines from independent CNBH occupancy."""
    from rasterio import Affine
    from rasterio.features import rasterize

    n = 2 * EXTENT // 5
    roof = rasterize(((g, 1) for _, _, _, g in features), out_shape=(n, n),
                     transform=Affine(5, 0, -EXTENT, 0, 5, -EXTENT), dtype="uint8")
    support = np.repeat(np.repeat(sample_grid(cache / "cnbh.tif") > 0, 2, 0), 2, 1)
    # Compare the same inner cells in every shift, regardless of the edge crop.
    r = 8
    ref = roof[r:-r, r:-r]
    scores = {}
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            other = support[r + j:n - r + j, r + i:n - r + i]
            scores[5 * i, 5 * j] = int(np.count_nonzero(ref & other))
    best = max(scores, key=scores.get)
    return {"shift_m": list(best), "before": scores[0, 0], "after": scores[best], "total": int(ref.sum())}


def cc_layers(cache):
    from shapely.affinity import translate

    features = list(cmab_outlines(cache))
    alignment = align_roofs(features, cache)
    dx, dy = alignment["shift_m"]
    buildings = []
    for ident, use, height, p in features:
        g = translate(p, dx, dy)
        if REGION.intersects(g):
            # The renderer has no level counts here. Do not convert estimates into measured floors.
            tol = 1.4 if g.centroid.distance(sh.Point(0, 0)) < 1500 else 2.2
            for ring in rings(g.intersection(REGION), tol, 36, 0.1):
                buildings.append([-ident, use, 0, height, None, ring])
    return {
        "crs": CRS, "bounds": list(REGION.bounds), "license": f"CC BY 4.0 {CC_LICENSE}",
        "source": "Zhang, Yecheng, Zhao, Huimin & Long, Ying (2025). CMAB. "
                  "https://doi.org/10.6084/m9.figshare.27992417.v2",
        "mirror": MIRROR + "shp",
        "reference": "Wu, Wanben (2023). CNBH-10 m. https://doi.org/10.5281/zenodo.7923866",
        "change": "Chengdu subset. EPSG:3857 to AEQD. CNBH-based translation, exterior simplification, "
                  "clipping, use labels and rounding. Negative IDs are -merged_id. Height is predicted.",
        "sha256": {key: v[1] for key, v in SOURCES.items() if key != "sc.osm.pbf"},
        "alignment": alignment, "cover": land_cover(cache), "buildings": buildings,
    }


def osm_ways(pbf):
    import osmium

    fp = osmium.FileProcessor(str(pbf)).with_locations("flex_mem")
    fp = fp.with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
    fp = fp.with_filter(osmium.filter.KeyFilter("highway", "building", "natural", "waterway", "railway"))
    tx = transform(4326, CRS)
    margin = EXTENT + 300
    w, south, e, north = transform(CRS, 4326).transform_bounds(-margin, -margin, margin, margin)
    for way in fp:
        points = [(n.lon, n.lat) for n in way.nodes if n.location.valid()]
        if len(points) < 2 or max(points)[0] < w or min(points)[0] > e:
            continue
        xs, ys = zip(*points)
        if max(ys) < south or min(ys) > north:
            continue
        yield way.id, dict(way.tags), list(zip(*tx.transform(xs, ys)))


def height_for(tags, area):
    use = tags["building"]
    floors = tags.get("building:levels", "")
    count = int(floors) if floors.isdecimal() else 0
    explicit = tags.get("height", "").removesuffix("m").strip()
    if explicit.replace(".", "", 1).isdecimal() and float(explicit) > 0:
        return count, float(explicit), "height"
    if count == 0 and area <= 120 and (
        tags.get("office") == "security" or tags.get("amenity") in ("shelter", "toilets")
        or tags.get("name", "").endswith("亭")
    ):
        # Small guardhouses can be tagged building=school by the parent site.
        return 0, 4.2, "small_annex"
    defaults = {"industrial": 2, "retail": 2, "school": 5, "residential": 7, "house": 3}
    floor = 5.4 if use == "industrial" else 3.75 if use in ("school", "retail", "commercial") else 3.08
    return count, round((count or defaults.get(use, 4)) * floor + 1.1, 1), "levels" if count else "typology"


def streets(way_id, kind, width, pts, campus):
    # site.json roadwork extends 36.2 m beyond the boundary. Include the full
    # ribbon width in the exclusion. Simplify before clipping against that guard.
    line = LineString(pts).simplify(0.35).intersection(REGION.buffer(-width / 2))
    if line.is_empty:
        return
    line = line.difference(campus.buffer(37 + width / 2, quad_segs=24))
    for g in parts(line, LineString):
        if g.length > 2:
            yield [way_id, round(width, 2), kind, [[round(x, 2), round(y, 2)] for x, y in g.coords]]


def water_rings(polygons, campus):
    """Keep water triangulation small and avoid filling islands."""
    water = sh.union_all(polygons, grid_size=0.05).intersection(REGION).difference(campus.buffer(38))
    todo = list(parts(water, Polygon))
    while todo:
        p = todo.pop()
        if p.area <= 20:
            continue
        if len(p.exterior.coords) > 80 or p.interiors:
            x0, y0, x1, y1 = p.bounds
            if x1 - x0 > y1 - y0:
                mid = round((x0 + x1) / 2, 2)
                tiles = (box(x0, y0, mid, y1), box(mid, y0, x1, y1))
            else:
                mid = round((y0 + y1) / 2, 2)
                tiles = (box(x0, y0, x1, mid), box(x0, mid, x1, y1))
            for tile in tiles:
                todo.extend(parts(p.intersection(tile), Polygon))
        else:
            yield from rings(p, 0.45, 20)


def osm_layers(ways, campus):
    buildings, roads, paths, rail, water, measured = [], [], [], [], [], []
    min_levels, layers, bridges, annexes = {}, {}, set(), []
    for ident, tags, pts in ways:
        closed = len(pts) > 3 and pts[0] == pts[-1]
        if closed and tags.get("building") not in (None, "no"):
            footprint = Polygon(pts).buffer(0).intersection(REGION)
            count, h, method = height_for(tags, footprint.area)
            for ring in rings(footprint, 0.36, 16):
                dist = campus.distance(Polygon(ring))
                if dist < 37:
                    continue
                buildings.append([ident, tags["building"], count, h, round(dist), ring])
                if method == "height":
                    measured.append(ident)
                elif method == "small_annex":
                    annexes.append(ident)
                if tags.get("building:min_level", "").isdecimal():
                    min_levels[str(ident)] = int(tags["building:min_level"])
                if tags.get("layer", "").lstrip("-").isdecimal():
                    layers[str(ident)] = int(tags["layer"])
        if tags.get("tunnel", "no") != "no":
            continue
        if closed and tags.get("natural") == "water":
            water.append(Polygon(pts).buffer(0))
        if tags.get("area") == "yes":
            continue
        kind = tags.get("highway")
        if tags.get("bridge", "no") != "no":
            bridges.add(ident)
        if kind in WIDTH:
            width = WIDTH[kind]
            lanes = tags.get("lanes", "")
            if lanes.isdecimal():
                width = max(width, min(22.0, int(lanes) * 3.45 + 1))
            roads.extend(streets(ident, kind, width, pts, campus))
        if kind in PATH_WIDTH:
            paths.extend(streets(ident, kind, PATH_WIDTH[kind], pts, campus))
        railway = tags.get("railway")
        if railway in ("tram", "rail"):
            rail.extend(streets(ident, railway, 2.5, pts, campus))
        stream = tags.get("waterway")
        if stream in WATER_WIDTH:
            width = WATER_WIDTH[stream]
            water.append(LineString(pts).intersection(REGION).buffer(width / 2, quad_segs=3))
    drawn_ways = {record[0] for group in (roads, paths, rail) for record in group}
    return {
        "crs": CRS, "bounds": list(REGION.bounds), "license": f"ODbL 1.0 {OSM_LICENSE}",
        "source": "© OpenStreetMap contributors https://www.openstreetmap.org/copyright via Geofabrik",
        "change": "AEQD projection, clipped roads, width proxies, water union, simple exterior massing. "
                  "Floors are tags or zero. Heights inferred except explicit_height_ids.",
        "building_min_levels": min_levels, "building_layers": layers, "bridge_ids": sorted(bridges & drawn_ways),
        "explicit_height_ids": measured, "small_annex_ids": annexes,
        "buildings": buildings, "roads": roads, "paths": paths,
        "rail": rail, "water": list(water_rings(water, campus)),
    }


def display_index(osm, cc, campus):
    """Public ODbL drawing decisions. No CMAB content is copied to the OSM layer."""
    occupied = [Polygon(ring).buffer(3.0) for *_, ring in osm["buildings"]]
    for layer in ("roads", "rail"):
        occupied.extend(LineString(pts).buffer(width / 2 + 0.5) for _, width, _, pts in osm[layer])
    occupied.extend(Polygon(ring) for ring in osm["water"])
    tree = sh.STRtree(occupied)
    chosen = []
    for index, record in enumerate(cc["buildings"]):
        polygon = Polygon(record[-1])
        dist = polygon.distance(campus)
        if dist >= 70 and not len(tree.query(polygon, predicate="intersects")):
            chosen.append([index, round(dist)])
    return chosen


def encode(payload):
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode() + b"\n"
    return gzip.compress(raw, compresslevel=9, mtime=0)


def validate_campus_clearance(site, city):
    """Test the projected gate, building boxes and actual campus pavement triangles."""
    from shapely.affinity import rotate

    protected = [Polygon(site["outline"])]
    for item in site["buildings"]:
        x, y, yaw = item["pose"]
        width, depth, _ = item["size"]
        rect = box(x - width / 2, y - depth / 2, x + width / 2, y + depth / 2)
        protected.append(rotate(rect, yaw, origin=(x, y)))
    for surface in site["surfaces"]:
        if surface["mat"] in ("asphalt", "kerb", "paving"):
            vertices = np.asarray(surface["v"])[:, :2]
            protected.extend(Polygon(vertices[tri]) for tri in surface["f"])
    matches = sh.STRtree(protected).query(city, predicate="intersects")
    if matches.size:
        raise ValueError(f"Found {matches.shape[1]} overlaps with the campus")
    print("Campus clearance OK for", len(protected), "protected shapes and", len(city), "city shapes")


def validate(osm, cc, campus, site):
    if any(layer["crs"] != CRS or layer["bounds"] != list(REGION.bounds) for layer in (osm, cc)):
        raise ValueError("CRS or extent mismatch")
    cover = cc["cover"]
    if cover["origin"] != [-EXTENT, -EXTENT] or cover["step"] != 10 or cover["size"] != 600:
        raise ValueError("Invalid land-cover registration")
    rows = cover["rows"]
    if len(rows) != 600 or any(len(row) != 600 or not set(row) <= set("123456789") for row in rows):
        raise ValueError("Invalid land-cover grid")
    if osm["cmab_draw"] != display_index(osm, cc, campus):
        raise ValueError("Drawing index out of date")
    if any(b[0] <= 0 for b in osm["buildings"]) or any(b[0] >= 0 or b[2] or b[4] is not None for b in cc["buildings"]):
        raise ValueError("Inconsistent building source or height metadata")
    buildings = list(osm["buildings"])
    for index, dist in osm["cmab_draw"]:
        ident, use, n, h, _, pts = cc["buildings"][index]
        buildings.append([ident, use, n, h, dist, pts])
    city = []
    for ident, use, n, h, dist, pts in buildings:
        p = Polygon(pts)
        city.append(p)
        d = p.distance(campus)
        if not (p.is_valid and p.exterior.is_ccw and REGION.covers(p) and h > 0 and round(d) == dist
                and d >= (70 if ident < 0 else 37)):
            raise ValueError(f"Invalid footprint {ident}")
    for ring in osm["water"]:
        p = Polygon(ring)
        city.append(p)
        if not (p.is_valid and p.exterior.is_ccw and p.distance(campus) >= 36.3):
            raise ValueError("Bad water polygon or intrusion on campus")
    for layer in ("roads", "paths", "rail"):
        for ident, width, _, pts in osm[layer]:
            line = LineString(pts)
            city.append(line.buffer(width / 2))
            if line.distance(campus) - width / 2 < 36.3:
                raise ValueError(f"Road or rail intrudes on campus apron {ident}")
    validate_campus_clearance(site, city)
    print("Counts", {k: len(osm[k]) for k in ("buildings", "roads", "paths", "rail", "water", "cmab_draw")})
    print("OSM with floors", sum(b[2] > 0 for b in osm["buildings"]), "CMAB available", len(cc["buildings"]))
    print("Drawn", len(buildings), "vertices", sum(len(b[-1]) for b in buildings))
    print("Height alignment", cc["alignment"], "WorldCover", Counter("".join(rows)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/cdtu-walk/pidu")
    parser.add_argument("--output", type=Path, default=PIDU / "survey")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--verify", action="store_true", help="Validate the two local files offline.")
    source.add_argument("--osm-pbf", type=Path, help="Use a different local Sichuan snapshot and record its hash.")
    source.add_argument("--osm-layer", type=Path, help="Reuse a processed OSM layer if the dated PBF expired.")
    args = parser.parse_args()
    site = json.loads((PIDU / "site.json").read_text(encoding="utf-8"))
    campus = Polygon(site["outline"])
    dest = args.output
    if args.verify:
        with gzip.open(dest / OSM_FILE, "rt", encoding="utf-8") as f:
            osm = json.load(f)
        cc_bytes = (dest / CC_FILE).read_bytes()
        if hashlib.sha256(cc_bytes).hexdigest() != osm["cmab_layer_sha256"]:
            raise ValueError("Mismatched CC file and OSM drawing index")
        validate(osm, json.loads(gzip.decompress(cc_bytes)), campus, site)
        return

    cache = args.cache.expanduser()
    cache.mkdir(exist_ok=True, parents=True)
    if args.osm_layer:
        with gzip.open(args.osm_layer, "rt", encoding="utf-8") as f:
            osm = json.load(f)
    else:
        import osmium

        pbf = args.osm_pbf or download(cache, "sc.osm.pbf")
        fp = osmium.FileProcessor(str(pbf))
        print("Processing OSM", flush=True)
        osm = osm_layers(osm_ways(pbf), campus)
        osm.update(pbf_sha256=digest(pbf), date=fp.header.get("osmosis_replication_timestamp"),
                   url=None if args.osm_pbf else SOURCES["sc.osm.pbf"][0])
    for key in SOURCES:
        if key != "sc.osm.pbf":
            download(cache, key)
    print("Processing CMAB, CNBH and WorldCover", flush=True)
    cc = cc_layers(cache)
    cc_bytes = encode(cc)
    osm["cmab_layer_sha256"] = hashlib.sha256(cc_bytes).hexdigest()
    osm["cmab_draw"] = display_index(osm, cc, campus)
    validate(osm, cc, campus, site)
    dest.mkdir(exist_ok=True, parents=True)
    for name, data in ((OSM_FILE, encode(osm)), (CC_FILE, cc_bytes)):
        (dest / name).write_bytes(data)
        print(name, len(data), "bytes", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
