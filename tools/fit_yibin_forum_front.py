"""Conditional Y66a camera and independent measurements of the stage backdrop.

Run python tools/fit_yibin_forum_front.py with NumPy and SciPy. Optionally
pass --image Y66a.png to extract the four outer screen edges with Pillow.
Source: https://pc.yibinrm.cn/cms/a/131017363/content (28 April 2026 lecture)
https://alifile.yibinrm.cn/cms/2026-04-28/233097262/1A72A7B42A487B700427838DC52B2971.png

The origin, axes and 2.10 m door assumption follow fit_yibin_forum.py.
A frontal screen alone provides little leverage on camera depth. Fifteen
seat plate centres on three arcs anchor the Y66a camera to the Y64 study.
The row index is conditional. The displayed plate digits are not row IDs.
"""
import argparse
from collections import namedtuple
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from fit_yibin_forum import project
from measure_yibin_forum_wall import SEAMS64, Y64, project as transfer


WIDTH, HEIGHT = 4080, 2296
DIGEST = "385d0aeccaea6f58d954c8e85ed7abfafe3ca0dc913f522029f74e944cc2d7a7"
# Outer black frame, clockwise from upper left. Image origin is top left.
FRAME = np.array([[1476.987, 869.249], [2664.074, 874.161],
                  [2661.347, 1393.900], [1478.844, 1398.870]])
SCREEN = np.array([[-3.06165, 0, 3.4357], [3.06165, 0, 3.4357],
                   [3.06165, 0, .7381], [-3.06165, 0, .7381]])
# Independent Y66a seam intersections. The right pair is low contrast.
# Project the measured seams from Y64 directly, without imposing a panel count.
SEAMS = np.array([[1090.5, 988], [2845, 991], [3034, 992]])
# Independent right and left wall corners at their junction with the floor.
# The narrow strip is included, with its lower boundary at z = 0.
FEET = np.array([[692, 1541], [3403, 1525]])
# Distance in seat pitches from the middle of the bank, then u and v.
# From the closest clearly readable arc towards the stage. A plate in
# glare is located by its patch. Only the first three arcs enter the fit.
PLATES = (
    ((.5, 2295, 2095), (1.5, 2890, 2086), (-2.5, 553, 2070), (2.5, 3472, 2060)),
    ((-2.5, 914, 1909), (-1.5, 1324, 1909), (.5, 2185, 1909),
     (1.5, 2596, 1906), (2.5, 3018, 1905)),
    ((-3.5, 833, 1824), (-2.5, 1145, 1829), (-1.5, 1467, 1832),
     (1.5, 2458, 1817), (2.5, 2780, 1807), (3.5, 3103, 1805)),
    ((-3.5, 1021, 1749), (-2.5, 1287, 1757), (-1.5, 1554, 1763),
     (2.5, 2627, 1749), (3.5, 2896, 1750)),
)
Camera = namedtuple("Camera", "f cx cy yaw pitch roll k x y z")


def frame_from_image(path):
    from PIL import Image

    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Y66a digest mismatch")
    with Image.open(path) as im:
        gray = np.asarray(im.convert("L"), dtype=float)

    def edge(vertical, limits, guide, direction):
        pixels = gray.T if vertical else gray
        x = np.arange(*limits)
        y = np.interp(x, limits, guide)
        ref = np.rint(y).astype(int)
        offsets = np.arange(-5, 5)
        band = pixels[ref[:, None] + offsets, x[:, None]]
        g = np.diff(band, axis=1) * direction
        j = np.argmax(g, axis=1)

        def gradient(delta):
            return g[np.arange(len(x)), np.clip(j + delta, 0, g.shape[1] - 1)]

        # Quadratic interpolation of the largest signed luminance gradient.
        low, mid, high = (gradient(i) for i in (-1, 0, 1))
        fraction = .5 * (low - high) / (2 * mid - low - high + 1e-6)
        z = ref + offsets[j] + .5 + fraction
        mask = (abs(z - y) < 3) & (mid > 10)
        for tol in (3, 1.7, 1.4, 1.2):
            if mask.sum() < 200:
                raise ValueError("Too few frame edge samples")
            a, b = np.polyfit(x[mask], z[mask], 1)
            mask &= abs(z - a*x - b) < tol
        return [1, -a, -b] if vertical else [-a, 1, -b]

    lines = np.array([
        edge(False, (1490, 2650), (869.8, 874.3), -1),
        edge(True, (882, 1382), (2664.7, 2661.4), 1),
        edge(False, (1490, 2650), (1399.4, 1394), 1),
        edge(True, (882, 1382), (1477.3, 1478.9), -1),
    ])
    c = np.cross(np.roll(lines, 1, axis=0), lines)
    return (c[:, :2] / c[:, 2:]).round(3)


def plate_data(nearest, arcs):
    """Y64 nominal middle block, dimensions fixed independently of this image."""
    xyz, uv = [], []
    for j in arcs:
        i = nearest - 1 - j
        radius = 14.67 + .872*i
        for offset, u, v in PLATES[j]:
            angle = .5 * offset / radius
            xyz.append([radius * np.sin(angle), 8.632 - radius * np.cos(angle), .655 + .133*i])
            uv.append([u, v])
    return np.array(xyz), np.array(uv)


def fit(frame, nearest):
    xyz, uv = plate_data(nearest, range(3))

    def pose(q):
        return Camera(q[0], WIDTH/2, HEIGHT/2, *q[1:4], 0., *q[4:])

    def residual(q):
        cam = pose(q)
        # Tight constraint on the screen. The plate geometry is inferred
        # from another view, so allow much larger residuals in native pixels.
        return np.r_[(project(cam, SCREEN) - frame).ravel()/2,
                     (project(cam, xyz) - uv).ravel()/40]

    depth = 6.038 + .872*(nearest - 1) + 2.
    sol = least_squares(residual, [193*depth, -.015, -.03, -.004, 0., -depth, 2.15], x_scale="jac")
    if not sol.success:
        raise RuntimeError(sol.message)
    return pose(sol.x), float(sol.fun @ sol.fun)


def errors(predicted, observed):
    delta = predicted - observed
    d = np.linalg.norm(delta, axis=1)
    return {"count": len(d), "rms_px": float(np.sqrt(np.mean(d*d))),
            "max_px": float(d.max()), "delta_px": delta.round(3).tolist()}


def report(frame):
    mapped = transfer(Y64, frame, SEAMS64)
    trials = {}
    for nearest in (6, 7, 8):
        cam, score = fit(frame, nearest)
        trials[nearest] = {"sum_squared_weighted_residuals": score,
                           "depth_m": -cam.y, "lens_mm": cam.f * 36 / WIDTH}
    nearest = min(trials, key=lambda k: trials[k]["sum_squared_weighted_residuals"])
    cam, _ = fit(frame, nearest)
    xyz, uv = plate_data(nearest, range(3))
    check_xyz, check_uv = plate_data(nearest, [3])
    feet = [[-7.212, .15, 0.], [7.212, .15, 0.]]
    return {
        "frame_px": frame.tolist(),
        "Y64_to_Y66a_wall_transfer": {"mapped_px": mapped.round(3).tolist(), **errors(mapped, SEAMS)},
        "nearest_model_row_trials": trials,
        "selected_nearest_model_row": nearest,
        "camera": {"xyz_m": list(cam[7:]), "yaw_pitch_roll_rad": list(cam[3:6]),
                   "focal_px": cam.f, "lens_mm_horizontal_36": cam.f * 36 / WIDTH,
                   "shift": [0., 0.], "format": [WIDTH, HEIGHT]},
        "fit_screen": errors(project(cam, SCREEN), frame),
        "fit_seat_plates": errors(project(cam, xyz), uv),
        "held_out_fourth_arc": errors(project(cam, check_xyz), check_uv),
        "held_out_wall_feet": errors(project(cam, feet), FEET),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, help="original 4080 x 2296 PNG")
    args = parser.parse_args()
    print(json.dumps(report(frame_from_image(args.image) if args.image else FRAME), indent=2, allow_nan=False))
