"""Y66b reverse camera. Run with Python, NumPy and SciPy, no image files.

Only fixed furniture anchors the camera. Half-resolution working pixels
are relative to a crop starting on line 533. Report native errors.
The separate ceiling correspondence check relates Y66b to September Y64.
"""

import json
import numpy as np
from scipy.optimize import least_squares

# Centres of the first five aisle numbers, three arm pivots and two
# anchors of the first foot. Less certain headrest centres have lower weight.
AISLE = [(703, 393), (842, 315), (941, 260), (1015, 219), (1078, 185)]
PIVOT = [(816, 408), (913, 435), (1031, 466)]
FOOT = [(667, 510), (728, 488)]
PADS = [
    (0, 0, 965, 280),
    (0, 1, 1069, 292),
    (0, 2, 1194, 307),
    (0, 3, 1346, 333),
    (0, 4, 1530, 358),
    (0, 5, 1782, 411),
    (1, 0, 1071, 214),
    (1, 1, 1168, 220),
    (1, 2, 1275, 230),
    (1, 3, 1404, 238),
    (1, 4, 1556, 253),
    (1, 5, 1740, 272),
    (1, 6, 1966, 289),
]
HELD = [(2344, 1328), (2413, 1292), (2470, 1258)]
STEP = [(40, 425), (200, 448), (350, 487), (451, 525), (560, 569), (635, 606)]
# Y66b x,y and Y64 x,y. Points 11-16 are not used to fit the homography.
LIGHTS = np.array(
    [
        [382.322, 745.844, 4042.000, 992.625],
        [880.519, 719.954, 4200.515, 904.392],
        [1369.705, 671.833, 4288.171, 768.337],
        [1896.039, 595.089, 4239.371, 536.127],
        [2521.165, 473.471, 3821.303, 93.564],
        [128.678, 675.444, 3673.421, 997.982],
        [638.954, 644.962, 3735.228, 923.696],
        [1127.177, 585.355, 3680.353, 815.007],
        [1653.919, 496.452, 3465.914, 649.448],
        [2271.164, 349.016, 2893.104, 387.278],
        [307.315, 545.024, 3304.827, 940.444],
        [803.400, 476.270, 3178.169, 855.631],
        [1317.570, 361.462, 2885.556, 737.282],
        [1924.266, 186.216, 2327.410, 573.184],
        [333.000, 311.000, 2753.338, 888.324],
        [832.227, 168.335, 2447.229, 802.393],
    ]
)


def lamps():
    a = LIGHTS[:10]
    matrix, dest = [], []
    for x, y, u, v in a:
        matrix.extend(
            ([x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y])
        )
        dest.extend((u, v))
    H = np.r_[np.linalg.lstsq(matrix, dest, rcond=None)[0], 1].reshape(3, 3)
    P = np.c_[LIGHTS[10:, :2], np.ones(6)] @ H.T
    return np.linalg.norm(P[:, :2] / P[:, 2:] - LIGHTS[10:, 2:], axis=1)


def point(row, along, dy, z):
    r = 14.67 + 0.872 * row
    a = along / r
    return [(r - dy) * np.sin(a), 8.632 - (r - dy) * np.cos(a), -0.32 + 0.133 * row + z]


def rotation(p):
    a, b, c = p[3:6]
    h = np.array([np.cos(a), -np.sin(a), 0])
    v = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])
    d = np.cross(v, h)
    return np.array([h * np.cos(c) - d * np.sin(c), h * np.sin(c) + d * np.cos(c), v])


def project(p, xyz):
    local = (np.asarray(xyz) - p[:3]) @ rotation(p).T
    return p[6] * local[:, :2] / local[:, 2:] + [1020, 41]


def intersect(p, uv, axis, height):
    rays = np.c_[(np.asarray(uv) - [1020, 41]) / p[6], np.ones(len(uv))] @ rotation(p)
    return p[:3] + rays * ((height - p[axis]) / rays[:, axis, None])


def report():
    verts = [point(i, -3.5, 0.29, 0.50) for i in range(5)]
    verts.extend(point(0, -4.55 - 0.50 * i, 0.523, 0.625) for i in range(3))
    verts.extend(point(0, -3.5, 0.444 - 0.289 * i, 0.024) for i in range(2))
    verts.extend(point(i, -4.55 - (n + 0.5) * 0.5, 0.06, 1.004) for i, n, x, y in PADS)
    obs = np.vstack([AISLE, PIVOT, FOOT, np.asarray(PADS)[:, 2:]])

    def residual(p):
        diff = project(p, verts) - obs
        return np.r_[diff[:10].ravel(), 0.44 * diff[10:].ravel(), 180 * p[5]]

    p = least_squares(
        residual,
        [-6.9, -1.15, 1.4, 2.675, 0.025, 0.006, 1343.0],
        loss="soft_l1",
        f_scale=8,
    ).x
    test = project(p, [point(i, -3.5, 0.29, 0.50) for i in (6, 7, 8)])
    delta = 2 * (test + [0, 533]) - HELD
    first = intersect(p, STEP, 2, -0.32)
    nose = 14.67 - np.linalg.norm(first[:, :2] - [0, 8.632], axis=1)
    # Position conditional on rear wall depth. Do not solve depth from these.
    jambs = np.array([[823, 493], [890, 491], [1414, 451], [1542, 444]]) - [0, 533]

    def door(depth):
        ends = intersect(p, jambs, 1, -depth)
        return ends.reshape((2, 2, 3)).mean(axis=1)[:, 0].tolist()

    light = lamps()
    return dict(
        view=[p[:3].tolist(), p[3:6].tolist(), 36 * p[6] / 2040],
        rms_fit_px=np.sqrt(
            np.mean(np.sum((2 * (project(p, verts) - obs)) ** 2, axis=1))
        ),
        rms_rear_px=np.sqrt(np.mean(np.sum(delta**2, axis=1))),
        rear_errors_px=np.linalg.norm(delta, axis=1).tolist(),
        front_nosing_m=nose.tolist(),
        median_m=np.median(nose),
        jamb_centres_m={str(d): door(d) for d in (13.46, 14.46, 15.46)},
        independent_lamps_px=light.tolist(),
        lamp_mean_px=light.mean(),
        lamp_max_px=light.max(),
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
