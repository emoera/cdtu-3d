"""Conditional camera and stage reconstruction of the candidate Yibin library hall.

Run python tools/fit_yibin_forum.py [--json] with NumPy and SciPy. No images
are required. Pixel centres are measured from the upper left of each original.
Metres use an assumed door height. The origin is directly below the screen's
centre on the stage. +X is right when facing the stage, +Y towards the screen
from the audience and +Z up. Positive screen rotation takes +X towards +Y.

Y64, 4719 x 3047, https://pc.yibinrm.cn/cms/a/141874437/content
SHA256 4320703a396aff4d5ca14fde69ee57793504bda77ef03d11795b57327adbafc3
Y57c, 640 x 427, https://yb.cdtu.edu.cn/info/1240/7273.htm
SHA256 6ef607ba2cfa0f2e23d7e1f3ced1e4cefc3d68e2d85e0ab22913c92686a8fc4e

Only the near-frontal screen aspect comes from Y57c. This assumes the
same outer frame in both views. Cropping, remaining distortion, imperfect
orthogonality and the unmeasured door limit the accuracy of the result.
"""

import argparse
from collections import namedtuple
import json

import numpy as np
from scipy.optimize import least_squares


# Outer black frame corners from measure_yibin_forum_wall.py, clockwise from top left.
# The partially hidden lower right corner is an extrapolation.
SCREEN = np.array([[960.97, 1064.60], [1990.37, 1155.37], [1984.58, 1606.97], [953.38, 1711.44]])
FRONTAL = np.array([[180.21, 157.51], [447.33, 159.61], [445.95, 277.35], [179.57, 274.70]])
TL, TR, BR, BL = FRONTAL
ASPECT = round(np.linalg.norm(TR - TL + BR - BL) / np.linalg.norm(BL - TL + BR - TR), 3)
# Doorway in the right return wall. Use the opening at the front of its
# reveal, not the recessed door leaf. The two feet are relatively indistinct.
DOOR = np.array([[2384, 1377], [2485, 1378], [2380, 1667], [2482, 1678]])
CORNER = [(2381, 1180), (2379, 1368), (2373, 1655)]
FLOOR = [(60, 2017), (250, 1987), (950, 1881), (1180, 1846), (2350, 1669)]
SEAM = [(190, 1175), (525, 1190), (890, 1207), (2120, 1262), (2290, 1270)]
# The front of the long table is assumed parallel to the rear wall.
TABLE = [(1330, 1769), (2338, 1764)]  # upper left, lower right
TABLE_BASE = [(1400, 1943), (1580, 1909), (1800, 1867), (2020, 1827), (2180, 1795)]
# Separate checks. The full upper-right corner, intermediate top edge picks
# and three verticals elsewhere on the right wall are excluded from the fit.
TOP_RIGHT = [2340, 1639]
TOP_EDGE = [(1400, 1761), (1580, 1737), (1800, 1709), (2020, 1681), (2180, 1660), (2320, 1641)]
VERTICALS = [
    [(2580.2, 1385.6), (2576.7, 1716.9)],
    [(3247.3, 1068.1), (3241.0, 1585.6)],
    [(4382.4, 1011.9), (4379.6, 1183.1)],
]
# Visible silver strip along the stage, sampled through gaps between seats.
# This is a separate fit on z = 0. The unseen left end is unconstrained.
LIP = [
    (1215, 2044),
    (1435, 2014),
    (1655, 1980),
    (1715, 1970),
    (1918, 1934),
    (2365, 1826),
    (2380, 1822),
    (2490, 1780),
    (2515, 1768),
    (2550, 1733),
    (2574, 1708),
]
Pose = namedtuple(
    "Pose",
    "f cx cy yaw pitch roll k x y z width height sill turn wall right "
    "door_y door_width seam left_end right_end table_y table_height",
)
START = Pose(
    2800,
    2359.5,
    1345,
    0.935,
    0,
    0.0115,
    0,
    -9.25,
    -11.93,
    2.32,
    6.306,
    2.77,
    0.685,
    0,
    0.12,
    7.17,
    0.05,
    1.15,
    2.92,
    -3.05,
    3.14,
    -2.69,
    0.81,
)


def axes(p):
    """Rows are camera right, down and forward. Angles in radians."""
    cy, sy = np.cos(p.yaw), np.sin(p.yaw)
    cp, sp = np.cos(p.pitch), np.sin(p.pitch)
    cr, sr = np.cos(p.roll), np.sin(p.roll)
    right = np.array([cy, -sy, 0])
    forward = np.array([sy * cp, cy * cp, sp])
    down = np.cross(forward, right)
    return np.array([cr * right - sr * down, sr * right + cr * down, forward])


def normalized(p, xyz):
    camera = (np.asarray(xyz) - p[7:10]) @ axes(p).T
    return camera[..., :2] / camera[..., 2:]


def project(p, xyz):
    """Square pixels. Invert the one-term division model on its near branch."""
    q = normalized(p, xyz)
    radius2 = np.sum(q * q, axis=-1, keepdims=True)
    factor = 2 / (1 + np.sqrt(1 - 4 * p.k * radius2))
    return p[1:3] + p.f * q * factor


def undistort(p, uv):
    q = (np.asarray(uv) - p[1:3]) / p.f
    return q / (1 + p.k * np.sum(q * q, axis=-1, keepdims=True))


def intersect(p, uv, axis, level):
    """Back-project pixel(s) to X, Y or Z = level, axis 0, 1 or 2."""
    q = undistort(p, uv)
    rays = np.concatenate([q, np.ones_like(q[..., :1])], axis=-1) @ axes(p)
    depth = (level - p[7 + axis]) / rays[..., axis : axis + 1]
    if np.any(depth <= 0) or not np.isfinite(depth).all():
        raise ValueError("Plane does not intersect all forward rays")
    return p[7:10] + depth * rays


def line_error(p, a, b, uv):
    """Signed normal distance in rectified pixels, no along-line constraint."""
    a, b = normalized(p, [a, b])
    dx, dy = b - a
    return (undistort(p, uv) - a) @ [-dy, dx] * p.f / np.hypot(dx, dy)


def observations(p, door_height):
    """Return residuals and assumed picking tolerances in px for each group."""
    screen = [
        (side * p.width / 2 * np.cos(p.turn), side * p.width / 2 * np.sin(p.turn), p.sill + top * p.height)
        for side, top in ((-1, 1), (1, 1), (1, 0), (-1, 0))
    ]
    y1, y2 = p.door_y, p.door_y - p.door_width
    door = [(p.right, y, z) for z in (door_height, 0) for y in (y1, y2)]
    door_error = project(p, door) - DOOR
    a = [p.left_end, p.table_y, 0]
    b = [p.right_end, p.table_y, 0]
    corner = [p.right, p.wall]
    return {
        "screen": (project(p, screen) - SCREEN, 0.85),
        "door_head": (door_error[:2], 1.4),
        "door_feet": (door_error[2:], 2.4),
        "wall_corner": (line_error(p, [*corner, 0], [*corner, 4], CORNER), 1.4),
        "wall_floor": (line_error(p, [-8, p.wall, 0], [8, p.wall, 0], FLOOR), 2),
        "wall_seam": (line_error(p, [-8, p.wall, p.seam], [8, p.wall, p.seam], SEAM), 0.9),
        "table_corners": (project(p, [[*a[:2], p.table_height], b]) - TABLE, 2),
        "table_base": (line_error(p, a, b, TABLE_BASE), 1.9),
    }


def fit(door_height=2.10, aspect=ASPECT, *, fixed=None, with_sd=False):
    """Weighted least squares with explicit, soft assumptions on the crop,
    radial distortion, wall setback, frame aspect and door opening width.
    """
    fixed = fixed or {}
    start = np.array(START._replace(**fixed))
    free = np.array([name not in fixed for name in Pose._fields])

    def unpack(values):
        result = start.copy()
        result[free] = values
        return Pose(*result)

    def residual(values):
        p = unpack(values)
        priors = [
            (p.cx - 2359.5) / 95,
            (p.cy - 1523.5) / 190,
            p.k / 0.025,
            (p.wall - 0.15) / 0.10,
            (p.width / p.height - aspect) / 0.030,
            (p.door_width - 1.10) / 0.15,
        ]
        groups = observations(p, door_height)
        return np.concatenate([*(err.ravel() / sd for err, sd in groups.values()), priors])

    result = least_squares(residual, start[free], x_scale="jac", max_nfev=300)
    if not result.success:
        raise RuntimeError(result.message)
    p = unpack(result.x)
    if not with_sd:
        return p

    # First-order propagation of the stated tolerances, including soft priors.
    # Conditional on door height and approximate independence of scalar picks.
    # Adjacent points on the same edge may share bias, so these are local
    # sensitivities, not calibrated confidence intervals.
    _, singular, vt = np.linalg.svd(result.jac, full_matrices=False)
    if singular[-1] < singular[0] * 1e-12:
        raise ArithmeticError("Ill-conditioned fit")
    sd = np.zeros_like(start)
    sd[free] = np.linalg.norm(vt.T / singular, axis=1)
    return p, Pose(*sd)


def rms(values):
    return float(np.sqrt(np.mean(np.square(values))))


def validation(p):
    """Held-out 2D point, edge normals and vertical directions, respectively."""
    left = [p.left_end, p.table_y, p.table_height]
    right = [p.right_end, p.table_y, p.table_height]
    error = project(p, right) - TOP_RIGHT
    # A vertical's rise in the rectified image is independent of its depth.
    # Fix its direction from its first endpoint, then test the second.
    verticals = []
    for start, end in VERTICALS:
        base = intersect(p, start, 0, p.right)
        verticals.append(line_error(p, base, base + [0, 0, 1], end))
    return {
        "table_top_right_delta_px": error.tolist(),
        "table_top_right_distance_px": float(np.linalg.norm(error)),
        "table_edge_normal_rms_px": rms(line_error(p, left, right, TOP_EDGE)),
        "wall_vertical_normal_rms_px": rms(verticals),
    }


def stage(p, check=False):
    """Fit a circle centred on X=0 to the stage trim. No camera feedback."""
    xy = intersect(p, LIP, 2, 0)[:, :2]

    def errors(params):
        radius, centre = params
        return np.hypot(xy[:, 0], xy[:, 1] - centre) - radius

    def solve(mask):
        solution = least_squares(lambda q: errors(q)[mask], [12, 8])
        if not solution.success:
            raise RuntimeError(solution.message)
        return solution.x

    radius, centre = solve(slice(None))
    result = {
        "radius_m": radius,
        "centre_y_m": centre,
        "front_y_m": centre - radius,
        "last_visible_xy_m": xy[-1].tolist(),
        "radial_rms_m": rms(errors([radius, centre])),
    }
    if check:
        rows = np.arange(len(xy))
        result["leave_one_out_rms_m"] = rms([errors(solve(rows != i))[i] for i in rows])
    return result


def training(p, height):
    groups = observations(p, height)
    raw = np.concatenate([err.ravel() for err, _ in groups.values()])
    return {
        "component_count": len(raw),
        "rms_px": rms(raw),
        "max_abs_px": np.max(abs(raw)),
        "by_group_rms_px": {key: rms(err) for key, (err, _) in groups.items()},
    }


def sensitivity(p):
    """One change at a time, keeping other assumptions. No probability model."""
    tests = [
        ("baseline", {}),
        ("2.00m door", {"door_height": 2.00}),
        ("2.20m door", {"door_height": 2.20}),
        ("narrower frame", {"aspect": ASPECT - 0.03}),
        ("wider frame", {"aspect": ASPECT + 0.03}),
        ("no distortion", {"fixed": {"k": 0}}),
        ("parallel frame", {"fixed": {"turn": 0}}),
        ("centred crop", {"fixed": {"cx": 2359.5, "cy": 1523.5}}),
        ("cx -95 px", {"fixed": {"cx": 2264.5}}),
        ("cx +95 px", {"fixed": {"cx": 2454.5}}),
        ("wall 5cm back", {"fixed": {"wall": 0.05}}),
        ("wall 25cm back", {"fixed": {"wall": 0.25}}),
    ]
    rows = {}
    for name, args in tests:
        q = fit(**args) if args else p
        arc = stage(q)
        rows[name] = {
            "f_px": q.f,
            "cam_x": q.x,
            "cam_y": q.y,
            "cam_z": q.z,
            "width": q.width,
            "height": q.height,
            "sill": q.sill,
            "turn_deg": np.degrees(q.turn),
            "right_x": q.right,
            "front_y": arc["front_y_m"],
            "radius": arc["radius_m"],
            "rms_px": training(q, args.get("door_height", 2.10))["rms_px"],
            "check_px": validation(q)["table_top_right_distance_px"],
        }
    return rows


def report():
    p, sd = fit(with_sd=True)
    # The study uses a rectilinear camera and an unturned screen. Quantify
    # this simplification without re-optimizing the camera or checking meshes.
    simplified = p._replace(k=0, turn=0)
    screen_delta, _ = observations(simplified, 2.10)["screen"]
    return {
        "assumed_door_height_m": 2.10,
        "frontal_aspect": ASPECT,
        "parameters": p._asdict(),
        "conditional_sd": sd._asdict(),
        "camera": {
            "xyz_m": list(p[7:10]),
            "look_xyz_m": (p[7:10] + 10 * axes(p)[2]).tolist(),
            "lens_36mm_horizontal": p.f * 36 / 4719,
            "shift_xy": [(2359.5 - p.cx) / 4719, (p.cy - 1523.5) / 4719],
            "right_down_forward": axes(p).tolist(),
        },
        "training": training(p, 2.10),
        "held_out": validation(p),
        "stage": stage(p, check=True),
        "pinhole_parallel_without_refit": {
            "training_rms_px": training(simplified, 2.10)["rms_px"],
            "screen_corner_distances_px": np.linalg.norm(screen_delta, axis=1).tolist(),
            "held_out_corner_distance_px": validation(simplified)["table_top_right_distance_px"],
        },
        "sensitivity": sensitivity(p),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    args = parser.parse_args()
    data = report()
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
        return
    print("Assumed door height 2.10 m, Y57c outer aspect", ASPECT)
    print("Angles in radians, dimensions in m, intrinsics in px, k dimensionless.")
    print("Conditional SD assumes independent picking errors, stated priors and fixed door height.")
    for key in (
        "parameters",
        "conditional_sd",
        "camera",
        "training",
        "held_out",
        "stage",
        "pinhole_parallel_without_refit",
    ):
        print(key, json.dumps(data[key], indent=2))
    print("Sensitivity to one change at a time. check_px is the held-out table corner error.")
    rows = data["sensitivity"]
    print(" " * 16, " ".join(f"{key:>8}" for key in rows["baseline"]))
    for label, values in rows.items():
        print(f"{label:16}", " ".join(f"{v:8.3f}" for v in values.values()))


if __name__ == "__main__":
    main()
