"""S01 manual points in unscaled source images, pixel origin at top left.
No files read or changed. Run via OPENBLAS_NUM_THREADS=1 python tools/measure_yibin_gym_court.py.
The transforms use assumed proportions, not surveyed control points.
"""

from math import sin, cos, hypot, atan2, degrees
import numpy as np
from scipy.optimize import least_squares

np.set_printoptions(precision=3, suppress=True)

# Y32 at 32.5 s, 640x360. y=0 group selected to match 11 pairs and two
# end singles. 5 is concealed by a white column. NW side from lamp/dorm.
slits = np.array(
    [
        [-2, 24, 95],
        [-1, 93, 114],
        [0, 149, 130],
        [1, 195, 141],
        [2, 234, 153],
        [3, 268, 161],
        [4, 296, 167],
        [6, 345, 179],
    ]
)
ii, uu, vv = slits.T


def residual_1d(q):
    a, b, c = q
    return (a + ii * b) / (1 + ii * c) - uu


f1 = least_squares(residual_1d, [148.0, 64.0, 0.09])
print("High-window x(i) = (a+bi)/(1+ci), a,b,c =", f1.x)
print("Pixel errors in x only, by increasing i:", f1.fun)

# Image lines selected on the rear balcony, upper windows, slats, floor and
# transverse wall. Hardware and camera deformation introduce a few pixels of
# uncertainty. The first X segment follows a splayed head and is deliberately
# excluded from the axis-parallel constraints.
along_y = [
    [0.56, 222.75, 241.86, 239.58],
    [79.33, 209.78, 250.71, 227.28],
    [80.97, 72.06, 158.17, 96.74],
    [75.57, 84.56, 145.69, 105.4],
    [0.51, 45.99, 64.45, 66.65],
    [164.13, 98.92, 225.36, 117.74],
    [93.14, 161.77, 153.23, 172.53],
    [164.33, 110.78, 216.73, 126.12],
    [0.59, 293.42, 170.64, 287.35],
    [63.16, 326.05, 218.13, 313.18],
    [109.36, 278.16, 184.39, 277.4],
    [200.6, 277.33, 270.64, 276.35],
]
along_x = [
    [481, 139, 625, 99],
    [406, 187.5, 622, 141],
    [430, 212, 615, 188],
    [487, 244, 629, 234],
    [44, 299, 77, 358],
    [418, 277, 639, 279],
    [540, 313, 586.86, 317.01],
]
# Foot/head on each post. First two span a nominal 6.10m court. Third has
# unknown spacing in X. All three assumed at the same Y and 1.55m tall.
posts = [((198, 279), (201, 246)), ((273, 284), (274, 239)), ((337, 286), (337, 225))]


def matrix(q):
    f, a, e, r = q[:4]
    # Local projection convention [Y, -X, Z]. Camera yaw a from -X to +Y.
    basis = np.array(
        [
            [cos(a), -sin(a), 0],
            [sin(e) * sin(a), sin(e) * cos(a), -cos(e)],
            [sin(a) * cos(e), cos(a) * cos(e), sin(e)],
        ]
    )
    K = np.array([[f * cos(r), -f * sin(r), 320], [f * sin(r), f * cos(r), 180], [0, 0, 1]])
    return K @ basis


def project(M, v):
    p = M @ np.asarray(v)
    return p[:2] / p[2]


def axis_error(vp, line):
    x0, y0, x1, y1 = line
    return ((y1 - y0) * (vp[0] - x0) - (x1 - x0) * (vp[1] - y0)) / hypot(
        vp[0] - (x0 + x1) / 2, vp[1] - (y0 + y1) / 2
    )


def residual(q):
    M = matrix(q)
    D, Y, H, h, d, py, pg = q[4:]
    vpY, vpX, vpZ = (project(M, v) for v in np.eye(3))
    errs = [axis_error(vpY, j) for j in along_y] + [axis_error(vpX, j) for j in along_x]
    for i, u, v in slits:
        errs.extend(project(M, [i * 3.63 - Y, D, H]) - [u, v])
    for (bot, top), off in zip(posts, [0, 6.10, pg]):
        errs.extend(project(M, [py - Y, d - off, -h]) - bot)
        errs.extend(project(M, [py - Y, d - off, 1.55 - h]) - top)
    return errs


f2 = least_squares(residual, [318, 0.72, 0.28, 0, 26, -5, 11, 0.37, 15.0, 1.0, 9.0], loss="soft_l1")
q = f2.x
f, a, e, r, D, Y, H, h, d, py, pg = q
M = matrix(q)
C = np.array([D - 31, Y, h])
print("VPs along Y and X", project(M, [1, 0, 0]), project(M, [0, 1, 0]))
print("Approximate camera C if rear slit plane lies at X = -31 m and court z=0:", C)
print("View vector", [round(u, 4) for u in (-cos(a) * cos(e), sin(a) * cos(e), sin(e))])
print(
    "Horizontal FOV degrees, pixel RMS, max absolute pixel error including posts:",
    degrees(2 * atan2(320, f)),
    np.sqrt(np.mean(f2.fun**2)),
    max(abs(f2.fun)),
)
print(
    "Window height above court, possible net centres (X1,X2,Y) in m:",
    H + h,
    np.array([C[0] - d + 3.05, C[0] - d + 3.05 + pg, py]),
)


# art3_10.jpg, 1080x719. Translate X at three parallel court ends.
# Projection matrix for mat coordinates [distance from baseline along image right, parallel to Y, X].
# Local baseline right in image. Use right-hand post and sidelines to fit
# a common plane with nominal width 6.1m, inner-line offset .46m, long-service
# offset .76m. Approximate centre line near screen bottom for nearest court.
def court_points(pitch):
    return np.array(
        [
            [955.7, 140, 0, 3.05],
            [960, 314, 0, -3.05],
            [899, 136, -0.76, 3.05],
            [875, 303, -0.76, -3.05],
            [957.7, 208, 0, 0],
            [889, 202, -0.76, 0],
            [635, 116, -4.72, 3.05],
            [480, 252, -4.72, -3.05],
            [955.8, 148, 0, 2.59],
            [960, 294, 0, -2.59],
            [967, 396, 0, 3.05 - pitch],
            [968, 425, 0, 2.59 - pitch],
            [982, 657, 0, -pitch],
            [838, 626, -0.76, -pitch],
            [951.5, 35, 0, 3.05 + pitch],
            [953, 108.5, 0, -3.05 + pitch],
            [912, 34, -0.76, 3.05 + pitch],
            [902, 105, -0.76, -3.05 + pitch],
        ]
    )


def court_residual(s):
    pts = court_points(s[8])
    A = np.r_[s[:8], 1].reshape(3, 3)
    projected = (A @ np.c_[pts[:, 2:], np.ones(len(pts))].T).T
    return (projected[:, :2] / projected[:, 2:] - pts[:, :2]).ravel()


f3 = least_squares(court_residual, [70, 64, 958, 4.56, -13, 207, -0.022, 0.068, 7.9], loss="soft_l1")
pitch = f3.x[8]
B = np.linalg.inv(np.r_[f3.x[:8], 1].reshape(3, 3))
print(
    "Mat repeat distance m, median and maximum corner error px:",
    pitch,
    np.median(np.linalg.norm(f3.fun.reshape(-1, 2), axis=1)),
    max(abs(f3.fun)),
)
for p in [(1013, 133), (1059, 350), (1075, 388), (840, 322), (819, 351)]:
    print("Green corner", p, "in court coords [long axis, X]", project(B, [*p, 1]))
print("Hypothesis, X centres if four rows run flush with a wall at X=+10:", 10 - pitch * (np.arange(4) + 0.5))


def check_y32_installed_grid():
    """Fixed 640 × 360 camera. Hold the building, aperture and photo points constant."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import yibin_gym as gym

    eye = np.array(gym.Y32_EYE)
    dx, dy, dz = np.subtract(gym.Y32_AIM, eye)
    fixed = matrix([gym.Y32_LENS * 640 / 36, atan2(dy, -dx), atan2(dz, hypot(dx, dy)), 0.0])
    regular = [(gym.WALL - 4.48 - 7.745 * row, 0.0) for row in (3, 2)]
    for label, centres in (("regular", regular), ("Y32 study", gym.STUDY_CENTRES)):
        errors = []
        for (row, side), (foot, cap) in zip(((0, -1), (0, 1), (1, -1)), posts):
            cx, cy = centres[row]
            x = cx + 3.05 * side
            for z, ref in ((0, foot), (1.55, cap)):
                predicted = project(fixed, [cy - eye[1], eye[0] - x, z - eye[2]])
                errors.append(np.linalg.norm(predicted - ref))
                print(label, row, side, "measured", ref, "predicted", predicted)
        print(label, "errors in pixels (foot, cap):", np.round(errors, 2))
        print("Median, max:", round(np.median(errors), 2), round(max(errors), 2))
        if label == "Y32 study":
            assert max(errors) < 5.5


check_y32_installed_grid()


def check_floor_bands(y32_fit):
    """Independent of the fitted posts' own pixel residuals. Metres and px.

    Y32 00:32.5 at 640x360. Hold the camera and z=0 floor from the free
    fit; below, refit neither the post nor the floor coordinates. Very short
    intervals near the horizon are sensitive to a single pixel of error.
    """
    inverse = np.linalg.inv(matrix(y32_fit))
    eye_x, eye_y, eye_z = y32_fit[4] - 31, y32_fit[5], y32_fit[7]

    def ground(u, v):
        ray = inverse @ [u, v, 1.0]
        dy, dx, _ = -eye_z * ray / ray[2]
        return np.array([eye_x - dx, eye_y + dy])

    lines = [
        ("centre line", (63, 326), (218, 313)),
        ("transverse, near", (41, 300), (77, 359)),
        ("transverse, far", (540, 313), (587, 317)),
    ]
    for name, a, b in lines:
        print("Y32 XY", name, ground(*a), ground(*b))
    for u, a, b in [(3, 292.9, 298.2), (60, 291.3, 296.4), (127, 288.9, 293.5)]:
        x0, x1 = ground(u, a)[0], ground(u, b)[0]
        print("Y32 strip X limits and width", u, np.round([x0, x1, x1 - x0], 2))

    # Y50, Fengmian on Sina, 700x467. Median over columns 277–317, looking
    # toward the screen. Third and fourth row singles/doubles sidelines.
    # The two pairs are both 0.46 m apart. Cross ratio removes perspective.
    a, b, c, d = 356.15, 365.1, 405.5, 419.45
    gap = 0.46 * (np.sqrt((c - a) * (d - b) / ((b - a) * (d - c))) - 1)
    # Inverse homography from the first three lines, origin at outer b.
    k = ((c - b) / gap - (b - a) / 0.46) / (c - a)
    scale = (c - b) / gap - k * (c - b)

    def along(v):
        return (v - b) / (k * (v - b) + scale)

    print("Y50 row 3/4 pitch and wood width", np.round([6.1 + gap, along(390.5) - along(373.5)], 2))


check_floor_bands(q)


def check_y32_alignment():
    """Recover the X vanishing point from cross-lines only, excluding posts."""
    vp = least_squares(lambda v: [axis_error(v, line) for line in along_x], [30, 270], loss="soft_l1").x
    print("Y32 independent X vanishing point", vp)
    for name, points in zip(("feet", "heads"), zip(*posts)):
        dx, dy = (np.array(points) - vp).T
        slope = (dx @ dy) / (dx @ dx)
        print("Y32 post residuals, vertical px", name, np.round(dy - slope * dx, 2))


check_y32_alignment()
