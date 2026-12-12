"""Y21 pinhole diagnostic, with independent checks on the two teaching wings.

Run with NumPy and SciPy. Pixel observations refer to the unmodified 1700 x 944
source. No photograph is required. Nothing is fitted back into the geometry.
"""

import json
from math import cos, radians, sin
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/yibin"
SITE = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
WIDTH, HEIGHT = 1700, 944
CENTRE = (WIDTH / 2, HEIGHT / 2)
SENSOR = 36.0
BASE = 0.134  # building placement in tools/build.py
YAW = radians(SITE["yaw"])
TO_WORLD = np.array(((cos(YAW), -sin(YAW), 0.),
                     (sin(YAW), cos(YAW), 0.), (0., 0., 1.)))
OFFSET = np.array((*SITE["origin"], 0.))

# Copy of the independent solve for Blender, which usually ships without SciPy.
# The command-line diagnostic always recomputes its solution from START.
CAMERA = (18.85071389, -482.80073462, 75.41055331, -0.89898149, 4.81009568,
          -0.35472975, 33.59839576)
START = (22, -496, 69, .5, 3.6, 0, 35)
BOUNDS = ((-90, -850, 25, -12, -5, -2, 15), (120, -348, 200, 12, 25, 2, 85))


def placement(name):
    """Building centre in the local right / into campus frame, and its dimensions."""
    b = next(b for b in SITE["buildings"] if b["name"] == name)
    east, north, rot = b["pose"]
    if abs(rot - SITE["yaw"]) >= .01:
        raise ValueError(f"{name} is no longer parallel to the entrance")
    x, y, _ = TO_WORLD.T @ (np.array([east, north, 0.]) - OFFSET)
    return x, y, b["size"]


def extent(name):
    """Left and right front corners, front plane, and parapet height."""
    x, y, (w, d, h) = placement(name)
    return x - w / 2, x + w / 2, y - d / 2, h + BASE


def corners(name, pixels):
    left, right, y, h = extent(name)
    return [(name + label, (x, y, z), p)
            for label, x, z, p in zip(("左上", "右上", "左下", "右下"),
                                      (left, right, left, right), (h, h, BASE, BASE), pixels)]


# Only the central axis determines the camera. The lower left of the tower
# is hidden by the podium. Do not mistake the podium corner for the tower.
fit = corners("图书馆", [(716, 461), (904, 461)])
fit += corners("大学路校门", [(522, 853), (982, 850), (522, 907), (982, 903)])
# The emblem centre is 1.47 m above its own plinth at +0.193 m.
# Recover the nominal local (1.8, -221) m after the millimetre site export.
emblem_xy = np.round(placement("校徽")[:2], 3)
fit += [("图书馆右下", (*extent("图书馆")[1:3], BASE), (902, 600)),
        ("校徽圆心", (*emblem_xy, .193 + 1.47), (775, 779))]
left_wing = corners("藻青楼 A", [(309, 659), (571, 656), (309, 792), (571, 789)])
right_wing = corners("彭炳楼 A", [(978, 656), (1221, 654), (978, 788), (1221, 787)])
holdout = left_wing + right_wing


def axes(camera):
    """Camera right, up and backwards as columns in the local campus frame."""
    yaw, depression, roll = map(radians, camera[3:6])
    across = np.array((cos(yaw), -sin(yaw), 0.))
    along = np.array((sin(yaw), cos(yaw), 0.))
    z = np.array((0., 0., 1.))
    up = along * sin(depression) + z * cos(depression)
    front = along * cos(depression) - z * sin(depression)
    return np.column_stack((across * cos(roll) + up * sin(roll),
                            up * cos(roll) - across * sin(roll), -front))


def pixel_xy(camera, points):
    xyz = (np.asarray(points) - camera[:3]) @ axes(camera)
    depth = -xyz[:, 2:3]
    if np.any(depth <= 0):
        raise ValueError("Control point behind camera")
    return CENTRE + xyz[:, :2] * (1., -1.) * (camera[6] * WIDTH / SENSOR) / depth


def project(camera, observations):
    return pixel_xy(camera, [p[1] for p in observations])


def residual(camera, observations):
    return (project(camera, observations) - [p[2] for p in observations]).ravel()


def solve(observations):
    # Keep SciPy optional for the standalone Blender rendering script.
    from scipy.optimize import least_squares

    result = least_squares(residual, START, args=(observations,), bounds=BOUNDS,
                           loss="soft_l1", f_scale=4)
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def rms(camera, observations):
    return np.sqrt(np.sum(residual(camera, observations)**2) / len(observations))


def osm_check(camera, way_id, edge, wing):
    """Transform the complete OSM way, pairing its gate-facing edge to A."""
    features = json.loads((DATA / "survey/campus_m.geojson").read_text())["features"]
    way = next(f for f in features if f["id"] == f"way/{way_id}")
    p = way["properties"]
    ring, = way["geometry"]["coordinates"]
    xy = (np.array(ring) - OFFSET[:2]) @ TO_WORLD[:2, :2]
    ids = p["osm_nodes"]
    if ids[0] != ids[-1] or not any({i, j} == set(edge) for i, j in zip(ids, ids[1:])):
        raise ValueError(f"Check the updated OSM outline of {wing}")
    nodes = dict(zip(ids, xy, strict=True))
    print(f"OSM way {p['osm_id']} v{p['version']}  local right, into campus (m)")
    for node, point in nodes.items():
        print(node, *np.round(point, 2))
    ends = [nodes[i] for i in edge]
    print("Gate-facing edge length (m)", round(float(np.linalg.norm(ends[0] - ends[1])), 2))
    for z in (extent(wing)[3], BASE):
        px = pixel_xy(camera, [(*point, z) for point in ends])
        print(f"OSM ends at model z={z:.3f} m (px)", np.round(px, 1).tolist())


def main():
    camera = solve(fit)
    print("Local right, into campus, up (m), yaw, depression, roll (deg), focal length (mm)")
    print(*np.round(camera, 8))
    print("AEQD east, north, up (m)", *np.round(OFFSET + TO_WORLD @ camera[:3], 3))
    print("Point | observation | projection | projected minus observed (px)")
    for label, group in (("fit", fit), ("check L", left_wing), ("check R", right_wing)):
        for item, px in zip(group, project(camera, group)):
            print(item[0], item[2], tuple(np.round(px, 1).tolist()),
                  tuple(np.round(px - item[2], 1).tolist()))
        print(label, "point RMS px", f"{rms(camera, group):.2f}")
    print("Both checks RMS px", f"{rms(camera, holdout):.2f}")
    # Only remove an axis control, never move a holdout into the solve.
    trial = [solve(fit[:i] + fit[i + 1:]) for i in range(len(fit))]
    diffs = np.array([residual(c, right_wing).reshape(-1, 2) for c in trial])
    print("Leave-one-axis-point-out right wing dx range at top-right (px)",
          *np.round([diffs[:, 1, 0].min(), diffs[:, 1, 0].max()], 1))
    osm_check(camera, 1280204337, (11883830544, 11883830543), "彭炳楼 A")
    osm_check(camera, 1280204338, (11883830557, 11883830558), "藻青楼 A")
    discrepancy = np.abs(project(CAMERA, fit + holdout) - project(camera, fit + holdout)).max()
    if discrepancy > .02:
        raise ValueError("Blender camera constant does not reproduce this solve")


if __name__ == "__main__":
    main()
