"""Continuous, right-hand traffic on the actual Yibin road centre lines.

The positions of parked cars are part of the site plan. Moving traffic and its
timetable are illustrative. Every trip covers the entire film in world space.
"""

import json
from math import pi
from pathlib import Path

import numpy as np

from yibin_outskirts import _model


def _dist(points):
    return np.linalg.norm(points, axis=-1)


def _stations(points):
    return np.r_[0.0, _dist(np.diff(points, axis=0)).cumsum()]


def _sample(t, stations, path):
    return np.column_stack([np.interp(t, stations, axis) for axis in path.T])


class Lane:
    """Positive offset is right of travel. Smooth bends before computing length."""

    def __init__(self, path, offset, turn=None, crossings=()):
        axis = np.array(path, float)
        tangent = np.diff(axis, axis=0)
        tangent /= _dist(tangent)[:, None]
        normal = np.column_stack((tangent[:, 1], -tangent[:, 0]))
        off = np.broadcast_to(offset, len(normal))
        shifted = normal * off[:, None]
        corners = [axis[0] + shifted[0]]
        for i in range(1, len(axis) - 1):
            # Offset intersecting lane segments independently at changes of width.
            a, b = normal[i - 1 : i + 1]
            if abs(a @ b) > 0.99999:
                p = axis[i] + shifted[i]
            else:
                p = axis[i] + np.linalg.solve(normal[i - 1 : i + 1], off[i - 1 : i + 1])
            corners.append(p)
        corners.append(axis[-1] + shifted[-1])
        pts = [corners[0]]
        for i in range(1, len(axis) - 1):
            p = corners[i]
            a, b = normal[i - 1 : i + 1]
            span = min(
                0.44 * _dist(p - corners[i - 1]),
                0.44 * _dist(corners[i + 1] - p),
                (7.4 if _dist(a - b) > 0.78 else 1.8) / max(0.05, _dist(a - b)),
                28.0,
            )
            if _dist(a - b) > 0.78 and a[0] * b[1] - b[0] * a[1] < 0:
                span = min(span, 4.4)
            if turn == i:
                span = 6.2
            elif turn is not None and abs(turn - i) == 1:
                span = min(1.6, span)
            u = p - span * tangent[i - 1]
            v = p + span * tangent[i]
            t = np.linspace(0, 1, 81)[:, None]
            pts.extend((1 - t) ** 2 * u + 2 * t * (1 - t) * p + t * t * v)
        pts.append(axis[-1] + shifted[-1])
        self.points = np.asarray(pts)
        self.stations = _stations(self.points)
        self.length = self.stations[-1]
        self.turn = self.stations[1 + (turn - 1) * 81 + 40] if turn is not None else None

        # Look ahead to tight corners on the ring road as well as the two
        # feeder turns. Derive a lateral-acceleration limit from local curvature.
        self.arc = np.linspace(0, self.length, int(self.length * 4) + 1)
        ds = self.arc[1]
        xy = _sample(self.arc, self.stations, self.points)
        tangent = np.gradient(xy, ds, axis=0)
        k = _dist(np.gradient(tangent, ds, axis=0))
        self.limit = np.sqrt(1.65 / np.maximum(k, 1.0e-6))
        self.crossings = crossings

    def trip(self, seconds, start, speed):
        s = self.arc
        if self.turn is None:
            v = np.full_like(s, speed)
        else:
            start += self.turn
            approach, departure = speed
            v = np.interp(s - self.turn, [-42, -6, 6, 41], [approach, 3.05, 3.05, departure])
        # Ease off through the gate crossing and the junction to the west.
        # Negative stations measure back from the end of the opposite lane.
        for crossing in self.crossings:
            station = crossing if crossing > 0 else self.length + crossing
            distance = np.clip((s - station) / 78, -1, 1)
            v *= 1 - 0.23 * np.cos(distance * pi / 2) ** 2
        # Bound acceleration in both directions using v² = u² + 2 a ds.
        # Integrate the travel time along this lane once for each driver.
        v2 = np.minimum(v, self.limit) ** 2
        v2 = np.minimum.accumulate((v2 + 2 * 1.35 * s)[::-1])[::-1] - 2 * 1.35 * s
        v = np.sqrt(np.minimum.accumulate(v2 - 2 * 1.08 * s) + 2 * 1.08 * s)
        elapsed = np.r_[0.0, (2 * np.diff(s) / (v[:-1] + v[1:])).cumsum()]
        times = seconds + np.interp(start, s, elapsed)
        t = np.interp(times, elapsed, s)
        assert t[0] > 3 and t[-1] < self.length - 3, (t[0], t[-1], self.length)
        xy = _sample(t, self.stations, self.points)
        direct = _sample(t + 1.15, self.stations, self.points) - _sample(
            t - 1.15, self.stations, self.points
        )
        # props._car has its headlights facing local -Y and the axle along X.
        yaw = np.unwrap(np.arctan2(direct[:, 1], direct[:, 0])) + pi / 2
        return np.column_stack((xy, yaw))


def _routes(seconds):
    """World-space motion independent of Blender and vehicle meshes."""
    return [(way, trip) for way, trip, _ in _journeys(seconds)]


def _journeys(seconds):
    data = Path(__file__).resolve().parents[1] / "data/yibin/survey"
    roads = {k: p for k, _, _, p in _model()["axes"]}
    for fn in ("campus_m.geojson", "context_m.geojson"):
        for f in json.loads((data / fn).read_text(encoding="utf8"))["features"]:
            if f["properties"].get("kind") == "road":
                roads.setdefault(f["properties"]["osm_id"], f["geometry"]["coordinates"])
    import yibin_training_site as training
    roads[1240078039]=training.road(roads[1240078039])
    trips = []

    def flow(label, path, offset, drivers, turn=None, crossings=()):
        lane = Lane(path, offset, turn, crossings)
        for s, speed, model in drivers:
            start = lane.length + s if turn is None and s < 0 else s
            trips.append((label, lane.trip(seconds, start, speed), model))

    # Both sides of the entrance previously drew the same white saloon.
    # Select by road and signed start station, keeping the original timetable.
    finishes = {(1240078037, 678): "浅蓝两厢"}

    def existing(label, path, offset, speed, starts):
        flow(label, path, offset, [(s, speed, finishes.get((label, s))) for s in starts])

    # The ring road is interrupted by the gate plaza. Split it on the two
    # sides of that plaza, and keep the footbridge free of motor traffic.
    for key, offset, speed, forward, backward in (
        (
            1240078037,
            1.86,
            3.54,
            [143, 239, 314, 678, 741, 845, 919, 1040, 1176, 1312, 1443, 1550, 1728, 1884],
            [-528, -399, -922, -1239, -1512, -1695, -1902, -2111],
        ),
        (1240078039, 1.375, 3.14, [134, 263, 387], [-505, -602]),
        (1280204335, 1.37, 2.64, [29, 91], [-261]),
        (1240078036, 1.88, 4.78, [42, 98], [-342, -388]),
    ):
        existing(key, roads[key], offset, speed, forward)
        existing(key, roads[key][::-1], offset, speed * 0.95, backward)

    # University Road. Each entry is a start station in metres, free
    # speed in m/s and vehicle finish. Assign them by lane instead of cycling
    # the original three sedan prototypes in scene insertion order.
    south, north = roads[723631024], roads[860266822]
    east, west = roads[1237724621], roads[1237724622]

    def through(key, offset, drivers):
        crossings = {723631024: (245, 594), 860266822: (-255, -616)}
        flow(key, roads[key], offset, drivers, crossings=crossings[key])

    through(
        723631024,
        -4.05,
        [
            (74, 12.9, "藏蓝轿车"),
            (267, 11.7, "石墨轿车"),
            (421, 12.1, "银灰轿车"),
            (584, 13.3, "墨绿越野"),
            (843, 11.8, "酒红轿车"),
            (1102, 12.4, "白越野"),
            (1408, 12.6, "石墨轿车"),
        ],
    )
    through(
        723631024,
        0,
        [
            (25, 9.5, "珍珠轿车"),
            (142, 11.1, "红两厢"),
            (189, 10.9, "钛灰越野"),
            (339, 9.7, "白两厢"),
            (472, 10.2, "深蓝越野"),
            (521, 10.6, "石墨轿车"),
            (669, 11.2, "银灰轿车"),
            (912, 9.9, "黑商务"),
            (1036, 10.5, "珍珠轿车"),
            (1239, 11.1, "深蓝越野"),
            (1438, 10.8, "银灰轿车"),
        ],
    )
    through(
        723631024,
        4.05,
        [
            (99, 8.3, "香槟商务"),
            (224, 9.1, "墨绿越野"),
            (311, 8.6, "薄荷微型"),
            (479, 9.6, "黑商务"),
            (660, 8.4, "雾银微面"),
            (901, 9.3, "浅蓝两厢"),
            (1176, 8.5, "白越野"),
        ],
    )
    through(
        860266822,
        0,
        [
            (-683, 7.7, "石墨轿车"),
            (-754, 7.1, "雾银微面"),
            (-894, 8.3, "深蓝越野"),
            (-986, 7.6, "珍珠轿车"),
            (-1181, 7.9, "银灰轿车"),
            (-1375, 8.6, "墨绿越野"),
            (-1616, 7.3, "石墨轿车"),
        ],
    )
    through(
        860266822,
        -4.05,
        [
            (-793, 12.3, "藏蓝轿车"),
            (-906, 11.8, "白越野"),
            (-1109, 12.9, "银灰轿车"),
            (-1435, 11.4, "酒红轿车"),
        ],
    )
    through(
        860266822,
        4.05,
        [
            (-815, 8.8, "钛灰越野"),
            (-953, 8.2, "杏色微型"),
            (-1227, 8.9, "黑商务"),
            (-1518, 8.5, "银灰轿车"),
        ],
    )
    # Right from the sports-field road to University Road. At the opposite
    # corner traffic turns right to the east. The two streams do not cross.
    flow(
        1237724621,
        east[:7] + south,
        [1.72] * 7 + [3.78] * (len(south) - 1),
        [
            (-83, (7.3, 9.2), "浅蓝两厢"),
            (-149, (6.4, 8.7), "黑商务"),
            (-277, (7.1, 9.6), "白越野"),
            (-395, (6.9, 8.8), "钛灰越野"),
            (-461, (6.1, 8.5), "雾银微面"),
            (-564, (7.3, 9.1), "石墨轿车"),
        ],
        turn=7,
        crossings=(873,),
    )
    flow(
        860266822,
        north[:-1] + east[-1:],
        [3.78] * (len(north) - 2) + [1.72],
        [
            (-130, (8.9, 3.75), "墨绿越野"),
            (-209, (8.1, 3.45), "珍珠轿车"),
            (-313, (8.7, 3.90), "酒红轿车"),
            (-416, (8.2, 3.55), "白越野"),
            (-540, (9.2, 3.65), "深蓝越野"),
            (-612, (8.5, 3.85), "香槟商务"),
            (-705, (8.7, 3.45), "石墨轿车"),
        ],
        turn=len(north) - 2,
        crossings=(2066, 1704),
    )
    # Keep through traffic out of the construction cul-de-sac. The median
    # break is currently paved over in the model, so there is no left turn.
    through(
        860266822,
        0,
        [
            (-452, 7.25, "藏蓝轿车"),
            (-508, 7.65, "浅蓝两厢"),
            (-592, 7.35, "石墨轿车"),
        ],
    )
    flow(
        1237724622,
        west,
        1.9,
        [
            (19, 6.7, "雾银微面"),
            (93, 6.0, "石墨轿车"),
            (151, 7.0, "薄荷微型"),
            (210, 6.4, "珍珠轿车"),
        ],
    )
    for k, j in ((1367611957, 1237724597), (1237724612, 1367611955)):
        highway = roads[k][:-1] + roads[j]
        existing(k, highway, 0.0, 13.8, [91, 336, 504, 707, 870, 1056, 1204])
        existing(k, highway, 3.94, 11.7, [213, 417, 655, 833, 1133, 1287])
    return trips


def _roadbed():
    """Match the rendered triangles, including the short ramps over old kerbs."""
    from mathutils.bvhtree import BVHTree

    from yibin_outskirts import _grade

    verts, faces = [], []
    for tri in _model()["roads"]:
        start = len(verts)
        faces.append((start, start + 1, start + 2))
        verts.extend((x, y, 0.074 + _grade(y)) for x, y in tri)
    for x, y, a, b, width in _model()["transitions"]:
        for i, (s, h) in enumerate(
            ((-0.75, 0.075), (2.0, 0.175), (width * 0.5 + 3, 0.175), (width * 0.5 + 8, 0.075))
        ):
            k = len(verts)
            verts.extend(
                (x + s * a - r * b, y + s * b + r * a, h) for r in (-width * 0.49, width * 0.49)
            )
            if i:
                faces.append((k - 2, k, k + 1, k - 1))
    mesh = BVHTree.FromPolygons(verts, faces)

    def sample(x, y):
        hit = mesh.ray_cast((x, y, 2.0), (0.0, 0.0, -1.0), 24.0)[0]
        return hit.z if hit is not None else 0.074

    return sample


def _keyframes(obj, frames, values):
    """Linear keys, stripping redundant points on constant-speed straights."""
    import bpy

    obj.animation_data_clear()
    action = bpy.data.actions.new("宜宾车流 · " + obj.name)
    obj.animation_data_create().action = action
    linear = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    paths = ("location",) * 3 + ("rotation_euler",) * 3
    for path, i, v in zip(paths, (0, 1, 2, 0, 1, 2), values.T):
        keep = np.r_[True, abs(np.diff(v, 2)) > 1.0e-8, True]
        keys = np.column_stack((frames[keep], v[keep])).astype("f")
        if hasattr(action, "fcurve_ensure_for_datablock"):
            curve = action.fcurve_ensure_for_datablock(obj, path, index=i)
        else:
            curve = action.fcurves.new(path, index=i)
        curve.keyframe_points.add(len(keys))
        curve.keyframe_points.foreach_set("co", keys.ravel())
        curve.keyframe_points.foreach_set("interpolation", np.full(len(keys), linear, "i"))
        curve.update()


def animate(scene, plan):
    """Bake trips after scene assembly. No handlers, visibility keys or cuts."""
    import bpy

    from yibin_vehicles import FLEET, vehicle_mesh

    parked = sum(1 for k, _, _, z, *_ in plan["props"] if k == "car" and z >= 0.13)
    cars = [o for o in scene.objects if o.name.startswith("car · ")]
    moving = [o for o in cars if o.location.z < 0.13 or o.get("traffic_way")]
    assert moving and len(cars) - len(moving) == parked
    still = scene.objects.get("校外公路 · 静帧车流")
    if still is not None:
        bpy.data.objects.remove(still, do_unlink=True)

    frames = np.arange(scene.frame_start, scene.frame_end + 1)
    seconds = (frames - frames[0]) * scene.render.fps_base / scene.render.fps
    routes = _journeys(seconds)
    pool = list(moving)
    while len(moving) < len(routes):
        template = pool[(len(moving) * 17) % len(pool)]
        o = bpy.data.objects.new(f"car · 流动 {len(moving):03d}", template.data)
        template.users_collection[0].objects.link(o)
        moving.append(o)
    assert len(moving) == len(routes)
    sample = _roadbed()

    meshes, soles = {}, {}
    for obj, (way, trip, model) in zip(moving, routes):
        axles, track = (1.395, -1.375), 1.58
        if model:
            if model not in meshes:
                meshes[model] = vehicle_mesh(model, obj.users_collection[0])
            obj.data = meshes[model]
            obj["traffic_model"] = model
            car = FLEET[model].body
            track = car.width - 0.218
            base = car.wheelbase
            axles = (base / 2, -base / 2)
        # Some legacy 18-segment tyres have no vertex exactly at six
        # o'clock. Use the true tread height of each mesh, including those.
        if obj.data not in soles:
            soles[obj.data] = min(v.co.z for v in obj.data.vertices)
        x, y, yaw = trip.T
        pitch, roll = np.zeros_like(x), np.zeros_like(x)
        z = np.full_like(x, 0.074)
        if way not in (1240078037, 1240078039, 1280204335, 1240078036):
            # Fit a rigid plane to all four contacts. On a diagonal ramp
            # one side may rise before the other one.
            dx, dy = np.sin(yaw), -np.cos(yaw)
            heights = np.array(
                [
                    np.fromiter(map(sample, x + a * dx - r * dy, y + a * dy + r * dx), float)
                    for a in axles
                    for r in (-track / 2, track / 2)
                ]
            ).reshape(2, 2, -1)
            front, rear = heights.mean(axis=1)
            left, right = heights.mean(axis=0)
            wheelbase = axles[0] - axles[1]
            pitch = np.arctan2(rear - front, wheelbase)
            roll = np.arctan2(left - right, track)
            z = (axles[0] * rear - axles[1] * front) / wheelbase
        z -= soles[obj.data]
        obj["traffic_way"] = way
        _keyframes(obj, frames, np.column_stack((x, y, z, pitch, roll, yaw)))
    scene["Yibin moving cars"] = len(moving)
    scene["Yibin parked cars"] = parked
    scene.frame_set(scene.frame_current)
