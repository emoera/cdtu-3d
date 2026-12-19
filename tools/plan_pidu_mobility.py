"""Build and audit closed right-hand lanes for the Pidu static scene (metres, Z up).

    python tools/plan_pidu_mobility.py
    python tools/plan_pidu_mobility.py --check --glb outputs/pidu/CDTU-Pidu.glb

Source: campus_m.geojson, © OpenStreetMap contributors, ODbL 1.0.
The traffic, speeds and stopping times are illustrative. See docs/pidu/mobility.md.
"""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations, product
import json
from math import atan2, ceil, copysign, cos, radians, sin, tan
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box, shape


DATA = Path(__file__).resolve().parents[1] / "data" / "pidu"
DEST = DATA / "mobility.json"
BODY = {"car": (4.8, 2.2), "bike": (2.1, 0.95)}
# Coarse ground footprints for source-only checks. GLB checks below include
# the actual silhouettes and overhangs, down to branches and leaf cards.
PROP_RADIUS = {
    "car": 2.7, "bike": 1.16, "scooter": 1.16, "rack": 1.86, "shelter": 3.4,
    "bench": 1.05, "notice": 1.65, "bin": .6, "lamp": .25, "bollard": .15,
    "treepit": 1.2, "hedge": 1.2, "purplehedge": 1.2, "shrub": 1.15,
    "bamboo": 1.2, "flowerbed": 1.4, "goldbed": 1.4,
}
# Each tuple uses the original way ID and the first and last vertex, inclusive.
# A decreasing index follows the way backwards. Never join disconnected roads.
DORM = [(770603799, 27, 28), (770603803, 0, 4), (770603814, 2, 1), (770603815, 5, 1)]
COURSES = [
    # id, name, kind, speed, count, right offset, left radius, right radius, ways
    ("dewu", "行政楼与德五楼", "car", 4.8, 4, 1.44, 8.65, 8,
     [(770603809, 0, 3), (770603825, 3, 4), (770604056, 0, 2),
      (770604057, 0, 1), (770603808, 3, 4)]),
    ("zhiyuan", "致远居一至四舍", "car", 5.0, 4, 1.45, 8.1, 8, DORM),
    ("hospital", "校医院与教工住宅", "car", 4.6, 2, 1.44, 10.5, 8,
     [(770603806, 2, 8), (770603804, 2, 4), (770603799, 11, 3)]),
    ("changhong", "长虹会堂与允明楼", "bike", 3.6, 4, 1.60, 11.5, 7,
     [(770603799, 1, 2), (770603800, 0, 2), (770603825, 0, 1), (770603812, 4, 0)]),
    ("library", "图书馆与陈毅纪念园", "bike", 3.2, 3, 1.02, 8, 5,
     [(770603825, 1, 3), (770603809, 3, 4), (770622238, 0, 9), (770603812, 5, 4)]),
    ("canteen", "东肆餐厅与致远居", "bike", 3.4, 4, 1.1, 8, 5,
     [(way, end, start) for way, start, end in reversed(DORM)]),
]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def area(surface):
    return sh.union_all(sh.polygons(np.asarray(surface["v"])[surface["f"]]))


def rect(x, y, w, h, angle):
    return translate(rotate(box(-w/2, -h/2, w/2, h/2), angle), x, y)


def centreline(key, legs, ways, site):
    nodes = []
    for way, start, end in legs:
        points = ways[way]
        step = 1 if end > start else -1
        require(not nodes or nodes[-1] == points[start], f"{key}: gap at {way}")
        nodes = nodes[:-1] + [points[i] for i in range(start, end + step, step)]
    require(nodes[0] == nodes[-1], f"{key}: open course")
    p = np.array(nodes[:-1])
    # plan_pidu adds 7.5 m service avenues to the original OSM centre lines.
    # Follow the two dashed dividers from dress_pidu in that section.
    yaw = radians(site["yaw"])
    axis = np.array([cos(yaw), sin(yaw)])

    def align(points, u):
        return points + np.expand_dims(u - (points - site["origin"]) @ axis, -1) * axis

    if key == "dewu":
        p[1:3] = align(p[1:3], -54.25)
        # Taper back to the surveyed junction beyond the end of the wider road.
        p = np.insert(p, 3, align(.55 * p[3] + .45 * p[2], -54.25), axis=0)
    if key == "changhong":
        p[4:] = align(p[4:], 54.25)
        p[0] = align(p[0], 54.25)
    return np.asarray(Polygon(p).simplify(.04).exterior.coords)[:-1]


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def left(a):
    return a @ np.array([[0, 1], [-1, 0]])


def lane(p, offset, r_left, r_right, z):
    """Offset two connected tangents to the right, then fit their circular fillet."""
    directions = unit(np.roll(p, -1, axis=0) - p)
    arcs = []
    for i, pt in enumerate(p):
        a, b = directions[i - 1], directions[i]
        angle = atan2(left(a) @ b, a @ b)
        require(1e-6 < abs(angle) < 3, f"Collinear or reversing segments at {pt}")
        corner = pt - (left(a) + left(b)) * offset / (1 + a @ b)
        radius = r_left if angle >= 0 else r_right
        # Give small changes in bearing longer tangents. Limit the sagitta
        # to 11 cm and leave room for both fillets on short survey segments.
        if abs(angle) < .45:
            span = min(np.linalg.norm(pt - p[i - 1]), np.linalg.norm(pt - p[(i+1) % len(p)]))
            radius = max(radius, min(250., .11 / (1 - cos(angle / 2)),
                                     .40 * span / tan(abs(angle) / 2)))
        trim = radius * tan(abs(angle) / 2)
        start = corner - a * trim
        origin = start + left(a) * copysign(radius, angle)
        arcs.append((start, corner + b * trim, origin, angle, radius))

    out = []
    for i, (start, end, origin, angle, radius) in enumerate(arcs):
        n = max(1, ceil(radius * abs(angle) / .5))
        for t in np.linspace(0., angle, n, endpoint=False):
            out.append(origin + cos(t) * (start - origin) + sin(t) * left(start - origin))
        gap = (arcs[(i+1) % len(arcs)][0] - end) @ directions[i]
        require(gap > 0, f"Overlapping turns at {p[i]}")
        # Keep the tangent samples short next to a bend, also across the seam.
        steps = [t for t in (.5, 1.5, 3.5) if 2*t + .45 < gap]
        margin = steps[-1] if steps else 0.
        n = ceil((gap - 2 * margin) / (6. if steps else .5))
        along = [0., *steps, *np.linspace(margin, gap-margin, n+1)[1:-1],
                 *(gap-t for t in reversed(steps))]
        out.extend(end + t * directions[i] for t in along)
    return [[round(float(x), 6), round(float(y), 6), z] for x, y in out]


def closed(points):
    return LineString([p[:2] for p in points + points[:1]])


def crossings(marks):
    # Two sets of zebra stripes in dressing.json. Merge neighbouring stripes
    # before computing the stop position, including partially painted crossings.
    stripes = [rect(x, y, w, h, a).buffer(.32, join_style="mitre")
               for x, y, w, h, a, mat, z in marks
               if mat == "roadpaint" and (w, h) in ((.42, 3.2), (2.8, .38))]
    return [part.convex_hull.buffer(-.32, join_style="mitre")
            for part in sh.get_parts(sh.union_all(stripes))]


def stops(line, kind, zebras):
    half_len, half_w = np.array(BODY[kind]) / 2
    stops = []
    for cross in zebras:
        if line.distance(cross) > half_w:
            continue
        # Project all corners relative to a nearby station so a crosswalk
        # straddling the last / first segment is still a single stop.
        s = line.project(cross.centroid)
        stations = [line.project(Point(p)) for p in cross.exterior.coords]
        entry = min((k-s+line.length/2) % line.length-line.length/2 for k in stations)
        station = (s + entry - half_len - 1.25) % line.length
        stops.append(dict(s=round(float(station), 3), dwell=1.6 if kind == "car" else 1., type="crossing"))
    return sorted(stops, key=lambda stop: stop["s"])


def generate(site, dress, features, road_z):
    ways = {f["properties"]["osm_id"]: f["geometry"]["coordinates"] for f in features
            if f["properties"].get("highway") == "residential" and
            f["properties"].get("bridge") != "yes" and f["geometry"]["type"] == "LineString"}
    zebras = crossings(dress["marks"])
    routes = []
    for key, name, kind, speed, count, offset, r_left, r_right, legs in COURSES:
        centres = centreline(key, legs, ways, site)
        points = lane(centres, offset, r_left, r_right, road_z)
        routes.append(dict(id="pidu-" + key, name=name, kind=kind, points=points,
                           speed=speed, count=count, stops=stops(closed(points), kind, zebras)))
    return dict(campus="pidu", routes=routes)


def sweep(route, road_z, zebras):
    pts = np.asarray(route["points"])
    name, kind = route["id"], route["kind"]
    line = closed(route["points"])
    d = np.roll(pts[:, :2], -1, axis=0) - pts[:, :2]
    lengths = np.linalg.norm(d, axis=1)
    require(np.all(pts[:, 2] == road_z) and line.is_ring, f"{name}: height or closure")
    require(lengths.min() > 0 and lengths.max() <= 10, f"{name}: bad spacing")
    prev = np.roll(d, 1, axis=0)
    sine = np.abs((unit(prev) * left(unit(d))).sum(axis=1))
    radius = (np.linalg.norm(prev + d, axis=1) / (2 * np.maximum(sine, 1e-12))).min()
    require(radius >= 4.6, f"{name}: tight turn R={radius:g}")
    bends = sine > .002
    require(max(lengths[bends].max(), lengths[np.roll(bends, -1)].max()) <= .7,
            f"{name}: sparse curve")
    stations = [stop["s"] for stop in route["stops"]]
    require(stations and all(0 <= s < line.length for s in stations) and
            min(np.diff(stations + [stations[0] + line.length])) > 15,
            f"{name}: crossing spacing {stations}")
    # Include all four corners and bridge successive poses with convex hulls.
    # The symmetric tangent and the last sweep use the same modulo as the rest.
    def xy(s):
        return sh.get_coordinates(sh.line_interpolate_point(line, s % line.length))

    def corners(s):
        p = xy(s)
        h = unit(xy(s + .85) - xy(s - .85))
        a, b = BODY[kind]
        return np.stack([p + u*a/2*h + v*b/2*left(h)
                         for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))], axis=1)

    stopped = sh.polygons(corners(np.array(stations)))
    gaps = sh.distance(stopped, zebras)
    require(gaps.min() >= 1 and gaps.max() <= 2, f"{name}: stop clearances {gaps}")
    s = np.linspace(0., line.length, ceil(line.length/.25), endpoint=False)
    poses = corners(s)
    pairs = np.concatenate((poses, np.roll(poses, -1, axis=0)), axis=1)
    envelope = sh.union_all(sh.convex_hull(sh.multipoints(pairs)))
    require(isinstance(envelope, Polygon) and len(envelope.interiors) == 1,
            f"{name}: folded sweep")
    print(f"{name:16} {line.length:7.2f} m, {len(s):4} poses, R≥{radius:5.2f} m, "
          f"{len(stations)} stops", end="")
    return envelope


def audit(plan, site, dress, features, asphalt):
    roads = area(asphalt).intersection(Polygon(site["outline"]))
    raised = [area(s) for s in site["surfaces"] if s["z"] > asphalt["z"]]
    bridges = [LineString(line).buffer(w/2, cap_style="flat") for line, w in
               zip(site["bridges"], (8.8, 3.4, 3.8, 3.4, 3.4), strict=True)]
    buildings = [rect(x, y, b["size"][0], b["size"][1], a) for b in site["buildings"]
                 for x, y, a in [b["pose"]]]
    lots = [shape(f["geometry"]) for f in features if f["properties"].get("kind") in ("parking", "sport")]
    water = [Polygon(r) for r in site["shore"]]
    # The gate's flower island occupies part of the mapped road centreline.
    island = box(-6.8, -3.6, 6.8, 3.6)
    island = translate(island, 0, site["axis"]["turnaround_y"])
    island = translate(rotate(island, site["yaw"], (0, 0)), *site["origin"])
    pavement = roads.difference(sh.union_all(raised + bridges + buildings + lots + water + [island]))
    sh.prepare(pavement)
    props = dress["props"]
    centres = sh.points([p[1:3] for p in props])
    radius = np.array([PROP_RADIUS.get(p[0], .55) * p[5] for p in props])
    index = sh.STRtree(centres)
    zebras = sh.union_all(crossings(dress["marks"]))
    envelopes = {}
    for route in plan["routes"]:
        name = route["id"]
        env = sweep(route, asphalt["z"], zebras)
        if not sh.contains(pavement, env):
            raise ValueError(f"{name} leaves asphalt near {env.difference(pavement).bounds}")
        gap = env.distance(pavement.boundary)
        print(f", road clearance {gap:.3f} m")
        require(gap >= .20, f"{name} insufficient road clearance")
        nearby = index.query(env, predicate="dwithin", distance=radius.max() + .2)
        clearances = sh.distance(env, centres[nearby]) - radius[nearby]
        for i in nearby[clearances < .2]:
            raise ValueError(f"{name} too close to prop {i}: {props[i]}")
        envelopes[name] = env
    separation, a, b = min((ea.distance(eb), a, b) for (a, ea), (b, eb) in combinations(envelopes.items(), 2))
    require(separation > .40, f"Sweeps approach too closely: {a}, {b}")
    print(f"Closest independent sweeps: {a} / {b}, {separation:.3f} m")
    return envelopes


def scene_meshes(path):
    """Read the tightly packed static CDTU GLB profile in Blender world axes."""
    from check_glb import parse, transform

    data = path.read_bytes()
    doc, views = parse(data)

    def access(index):
        a = doc["accessors"][index]
        start, _ = views[a["bufferView"]]
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        count = a["count"] * (3 if a["type"] == "VEC3" else 1)
        return np.frombuffer(data, dtype, count, start + a.get("byteOffset", 0)).reshape(-1, 3)

    meshes = []
    for mesh in doc["meshes"]:
        parts = [(access(p["attributes"]["POSITION"]), access(p["indices"]),
                  doc["materials"][p["material"]]["name"]) for p in mesh["primitives"]]
        xyz = np.vstack([v for v, _, _ in parts])
        bounds = np.array(list(product(*zip(xyz.min(axis=0), xyz.max(axis=0)))))
        meshes.append((bounds, parts))
    # Ignore only the moving subtrees named in this exact GLB. Check parked
    # vehicles, world meshes and all other road furniture normally.
    config = doc['scenes'][doc.get('scene', 0)].get('extras', {}).get('cdtuTraffic', {})
    moving = {a['name'] for lane in config.get('lanes', []) for a in lane['actors']}
    stack = [(i, np.eye(4)) for i in doc["scenes"][doc["scene"]]["nodes"]]
    while stack:
        i, parent = stack.pop()
        node = doc["nodes"][i]
        if node.get('name') in moving and 'mesh' not in node:
            continue
        world = parent @ transform(node)
        stack.extend((j, world) for j in node.get("children", ()))
        if "mesh" in node:
            matrix = world[[0, 2, 1], :]
            matrix[1] *= -1
            yield node["name"], matrix, *meshes[node["mesh"]]


def projected_face(tri, top):
    # Clip tall triangles at headroom. Leaves above the vehicle do not block
    # the lane. Retaining any below-ground part errs on the conservative side.
    points = []
    for i, b in enumerate(tri):
        a = tri[i - 1]
        if (a[2] <= top) != (b[2] <= top):
            points.append(a + (b-a) * (top-a[2]) / (b[2]-a[2]))
        if b[2] <= top:
            points.append(b)
    return sh.multipoints(np.asarray(points)[:, :2]).convex_hull


def audit_glb(path, envelopes, z):
    """Test the complete web scene, including leaf cards, railings and parked cars."""
    top = z + 2.4
    corridor = sh.union_all(list(envelopes.values()))
    search = corridor.buffer(.8)
    sh.prepare(search)
    road = None
    nearest = (.75, "outside search band")
    checked = 0
    for name, matrix, bounds, parts in scene_meshes(path):
        def world(p):
            return p @ matrix[:, :3].T + matrix[:, 3]

        xyz = world(bounds)
        x0, y0, z0 = xyz.min(axis=0)
        x1, y1, z1 = xyz.max(axis=0)
        if z0 > top or z1 < z - 1e-5 or not sh.intersects(search, box(x0, y0, x1, y1)):
            continue
        checked += 1
        for verts, indices, material in parts:
            xyz = world(verts)
            heights = xyz[indices, 2]
            if name == "车行道路" and material == "asphalt":
                faces = indices[np.all(np.abs(heights - z) < 1e-5, axis=1)]
                road = sh.union_all(sh.polygons(xyz[faces, :2]))
            # Painted strips are 9 mm above the base deck, flush for traffic.
            floor = z + (.01 if material in ("roadpaint", "yellowline") else 1e-5)
            mask = (heights.max(axis=1) > floor) & (heights.min(axis=1) <= top)
            if not mask.any():
                continue
            tris = xyz[indices[mask]]
            # Include vertical faces whose XY footprint collapses to a line.
            hull = sh.convex_hull(sh.polygons(tris[:, :, :2]))
            near = tris[sh.intersects(search, hull)]
            if len(near):
                candidates = [projected_face(t, top) for t in near]
                face = candidates[sh.STRtree(candidates).nearest(corridor)]
                gap = corridor.distance(face)
                require(gap >= .20, f"{name} / {material}: {gap:.3f} m near {face.centroid}")
                nearest = min(nearest, (gap, name))
    require(road is not None and road.contains(corridor), "GLB asphalt support missing")
    print(f"GLB: {checked} nearby meshes, {top-z:.2f} m headroom, "
          f"closest geometry {nearest[1]} at {nearest[0]:.3f} m")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with committed data, without writing")
    parser.add_argument("--glb", type=Path, help="also check against this exported web scene")
    args = parser.parse_args()
    raw = (DATA / "site.json").read_bytes()
    site = json.loads(raw)
    dress = json.loads((DATA / "dressing.json").read_bytes())
    require(sha256(raw).hexdigest() == dress["plan_sha256"], "Stale dressing.json")
    features = json.loads((DATA / "survey" / "campus_m.geojson").read_bytes())["features"]
    asphalt = next(s for s in site["surfaces"] if s["mat"] == "asphalt")
    plan = generate(site, dress, features, asphalt["z"])
    if args.check:
        require(plan == json.loads(DEST.read_bytes()), "mobility.json does not match the current plan")
    envelopes = audit(plan, site, dress, features, asphalt)
    if args.glb:
        audit_glb(args.glb, envelopes, asphalt["z"])
    if not args.check:
        DEST.write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"Wrote {DEST}")


if __name__ == "__main__":
    main()
