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

    def __init__(self, path, offset, turn=None):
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
                span = min(span, 3.27)
            if turn == i:
                span = 5.3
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

    def trip(self, seconds, start, speed):
        t = start + seconds * speed if self.turn is None else None
        if self.turn is not None:
            # Signed start is relative to the junction. Travel time, integrated
            # along the lane, preserves following distances through the bend.
            s = np.linspace(0, self.length, int(self.length * 3))
            approach, departure = speed
            corner = 3.8
            v = np.interp(s - self.turn, [-39, -7, 7, 39], [approach, corner, corner, departure])
            elapsed = np.r_[0.0, (2 * np.diff(s) / (v[:-1] + v[1:])).cumsum()]
            times = seconds + np.interp(self.turn + start, s, elapsed)
            assert times[-1] < elapsed[-1], (start, speed, self.length - self.turn)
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
    data = Path(__file__).resolve().parents[1] / "data/yibin/survey"
    roads = {k: p for k, _, _, p in _model()["axes"]}
    for fn in ("campus_m.geojson", "context_m.geojson"):
        for f in json.loads((data / fn).read_text(encoding="utf8"))["features"]:
            if f["properties"].get("kind") == "road":
                roads.setdefault(f["properties"]["osm_id"], f["geometry"]["coordinates"])
    trips = []

    def flow(label, path, offset, speed, starts, turn=None):
        lane = Lane(path, offset, turn)
        for s in starts:
            start = lane.length + s if turn is None and s < 0 else s
            trips.append((label, lane.trip(seconds, start, speed)))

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
        flow(key, roads[key], offset, speed, forward)
        flow(key, roads[key][::-1], offset, speed * 0.95, backward)

    # University Road. Long through runs and both feeder roads are continuous.
    south, north = roads[723631024], roads[860266822]
    east, west = roads[1237724621], roads[1237724622]
    flow(723631024, south, -4.05, 12.2, [76, 264, 421, 584, 843, 1102, 1408])
    flow(723631024, south, 0.0, 10.75, [29, 132, 185, 346, 467, 521, 669, 912, 1036, 1239, 1438])
    flow(723631024, south, 4.05, 9.2, [83, 231, 313, 479, 660, 901, 1176])
    flow(860266822, north, 0.0, 7.25, [-678, -754, -894, -986, -1181, -1375, -1616])
    flow(860266822, north, -4.05, 12.3, [-793, -906, -1109, -1435])
    flow(860266822, north, 4.05, 8.4, [-815, -953, -1227, -1518])
    # Right from the sports-field road to University Road. At the opposite
    # corner traffic turns right to the east. The two streams do not cross.
    flow(
        1237724621,
        east[:7] + south,
        [1.72] * 7 + [3.78] * (len(south) - 1),
        (6.9, 9.2),
        [-83, -149, -277, -395, -461, -564],
        7,
    )
    flow(
        860266822,
        north[:-1] + east[-1:],
        [3.78] * (len(north) - 2) + [1.72],
        (8.4, 3.35),
        [-141, -213, -294, -412, -527, -611, -703],
        len(north) - 2,
    )
    # Keep through traffic out of the construction cul-de-sac. The median
    # break is currently paved over in the model, so there is no left turn.
    flow(860266822, north, 0.0, 7.25, [-452, -508, -592])
    flow(1237724622, west, 1.9, 6.62, [19, 84, 151, 210])
    for k, j in ((1367611957, 1237724597), (1237724612, 1367611955)):
        highway = roads[k][:-1] + roads[j]
        flow(k, highway, 0.0, 13.8, [91, 336, 504, 707, 870, 1056, 1204])
        flow(k, highway, 3.94, 11.7, [213, 417, 655, 833, 1133, 1287])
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
    for path, i, v in zip(("location",) * 3 + ("rotation_euler",) * 2, (0, 1, 2, 0, 2), values.T):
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

    parked = sum(1 for k, _, _, z, *_ in plan["props"] if k == "car" and z >= 0.13)
    cars = [o for o in scene.objects if o.name.startswith("car · ")]
    moving = [o for o in cars if o.location.z < 0.13 or o.get("traffic_way")]
    assert moving and len(cars) - len(moving) == parked
    still = scene.objects.get("校外公路 · 静帧车流")
    if still is not None:
        bpy.data.objects.remove(still, do_unlink=True)

    frames = np.arange(scene.frame_start, scene.frame_end + 1)
    seconds = (frames - frames[0]) * scene.render.fps_base / scene.render.fps
    routes = _routes(seconds)
    pool = list(moving)
    while len(moving) < len(routes):
        template = pool[(len(moving) * 17) % len(pool)]
        o = bpy.data.objects.new(f"car · 流动 {len(moving):03d}", template.data)
        template.users_collection[0].objects.link(o)
        moving.append(o)
    assert len(moving) == len(routes)
    sample = _roadbed()
    for obj, (way, trip) in zip(moving, routes):
        x, y, yaw = trip.T
        pitch = np.zeros_like(x)
        z = np.full_like(x, 0.075)
        # All campus roads are level. Outside, align to the front and rear
        # tyre contacts instead of jumping the whole chassis at a ramp.
        if way not in (1240078037, 1240078039, 1280204335, 1240078036):
            dx, dy = np.sin(yaw), -np.cos(yaw)
            front, rear = [
                np.fromiter((sample(u, v) for u, v in zip(x + r * dx, y + r * dy)), float)
                for r in (1.395, -1.375)
            ]
            pitch = np.arctan2(rear - front, 2.77)
            z = (front + rear) * 0.5 + 0.001
        obj["traffic_way"] = way
        _keyframes(obj, frames, np.column_stack((x, y, z, pitch, yaw)))
    scene["Yibin moving cars"] = len(moving)
    scene["Yibin parked cars"] = parked
    scene.frame_set(scene.frame_current)
