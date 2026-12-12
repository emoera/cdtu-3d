"""Reconstruct the approximate shop bay in Zhixingyuan from two news views.

Run with Python 3 and NumPy. No photographs, network access or model state needed.
Inputs are approximate pixel picks in the two specified public images. The axes
u,v are equal *indices*, not metres, and z is depth in horizontal bay units.
The aperture at upper left starts at (0,0), u goes right, v goes down.
The fitted camera parameters are internal to these two perspective views.
They do not describe a surveyed camera or a geographic error radius.
"""

import json
import math

import numpy as np


# [u, v, x_px, y_px]. Upper window header and bay division intersections.
# Left is the 800 x 600 image https://imagepphcloud.thepaper.cn/pph/image/93/214/46.jpg
# Right is frame 5 (one-based) of https://p0.ssl.qhimgs1.com/t01610cb966b1011360.gif
# reduced uniformly from 2000 x 1500 to 1500 x 1125. The origin is top left.
LEFT = np.array([
    [0, 0, 33, 151], [1, 0, 42, 141], [2, 0, 52, 129],
    [3, 0, 63, 116], [4, 0, 75, 101], [5, 0, 89, 85],
    [6, 0, 105, 64], [7, 0, 124, 41], [8, 0, 145, 15],
    [0, 1, 30, 183], [1, 1, 39, 174], [2, 1, 48, 165],
    [3, 1, 59, 154], [4, 1, 71, 141], [5, 1, 85, 126],
    [6, 1, 101, 110], [7, 1, 118, 92], [8, 1, 140, 70],
    [9, 1, 165, 42], [10, 1, 196, 9],
    [0, 2, 27, 214], [5, 2, 79, 162], [6, 2, 94, 150],
    [7, 2, 112, 134], [8, 2, 134, 116], [9, 2, 159, 97],
    [10, 2, 192, 70], [11, 2, 231, 36],
    [0, 3, 24, 245], [5, 3, 75, 209], [6, 3, 89, 199],
    [7, 3, 108, 186], [8, 3, 130, 171], [9, 3, 154, 153],
    [10, 3, 187, 131], [11, 3, 227, 104], [12, 3, 280, 69],
    [13, 3, 349, 22],
], dtype=float)

RIGHT = np.array([
    [6, 2, 544, 8], [7, 2, 687, 61], [8, 2, 798, 105],
    [9, 2, 894, 145], [10, 2, 977, 182], [11, 2, 1053, 212],
    [12, 2, 1118, 244], [13, 2, 1177, 267], [14, 2, 1225, 285],
    [15, 2, 1268, 309], [16, 2, 1309, 326], [17, 2, 1347, 340],
    [18, 2, 1376, 349],
    [5, 3, 380, 125], [6, 3, 546, 170], [7, 3, 692, 215],
    [8, 3, 802, 254], [9, 3, 901, 285], [10, 3, 984, 307],
    [11, 3, 1061, 325], [12, 3, 1125, 345], [13, 3, 1181, 366],
    [14, 3, 1232, 380], [15, 3, 1275, 392], [16, 3, 1315, 407],
    [17, 3, 1354, 417], [18, 3, 1379, 424],
    [9, 4, 904, 423], [10, 4, 990, 439], [11, 4, 1063, 455],
    [12, 4, 1127, 465], [13, 4, 1184, 472], [14, 4, 1234, 478],
    [15, 4, 1278, 485], [16, 4, 1319, 493], [17, 4, 1358, 500],
    [18, 4, 1384, 504],
], dtype=float)

# Two views of the same features. These carry additional picking uncertainty.
# The canopy's leftmost pier is hidden. Interior labels number piers from left to right.
PAIRS = {
    "pier_2": ((7, 269), (895, 469)),
    "pier_3": ((104, 211), (1234, 515)),
    "shop_sign_divider": ((415, 265), (1303, 601)),
    "shop_sign_right": ((758, 222), (1358, 603)),
    "adjacent_5g": ((71, 318), (967, 592)),
}
RIGHT_PIERS = [(150, 380), (895, 469), (1234, 515), (1415, 540)]


def homography(points):
    """Fit the upper wall only. Weight the linear system by inverse depth."""
    rows, values = [], []
    for u, v, x, y in points:
        rows.extend(
            [
                [u, v, 1, 0, 0, 0, -u*x, -v*x],
                [0, 0, 0, u, v, 1, -u*y, -v*y],
            ]
        )
        values.extend([x, y])
    weights = np.ones(len(rows))
    for _ in range(6):
        h = np.linalg.lstsq(np.asarray(rows)*weights[:, None], values*weights, rcond=None)[0]
        weights = np.repeat(1 / (1 + h[6]*points[:, 0] + h[7]*points[:, 1]), 2)
    return np.r_[h, 1].reshape(3, 3)


def calibration(h, center):
    """Central principal point, square pixels, zero skew and perpendicular grid."""
    a = h.copy()
    a[:2] -= np.outer(center, h[2])
    focal_squared = -np.dot(a[:2, 0], a[:2, 1]) / np.prod(a[2, :2])
    if focal_squared <= 0:
        raise ValueError("No real focal length for these controls")
    focal = math.sqrt(focal_squared)
    a[:2] /= focal
    u, v, q = a.T
    n = np.cross(u, v)
    camera = np.array(
        [
            -np.dot(u, q)/np.dot(u, u),
            -np.dot(v, q)/np.dot(v, v),
            np.dot(n, q)/np.linalg.norm(n)/np.linalg.norm(u),
        ]
    )
    return camera, focal


def view(points, center):
    h = homography(points)
    camera, focal = calibration(h, center)
    pp = h @ np.vstack([points[:, :2].T, np.ones(len(points))])
    errors = pp[:2].T / pp[2, :, None] - points[:, 2:]
    residual = np.sqrt(np.mean(np.sum(errors**2, axis=1)))
    return h, camera, focal, residual


def ray(model, pixel):
    """A ray as uv(z) = origin + z * delta in the upper wall grid."""
    h, camera, _, _ = model
    q = np.linalg.solve(h, np.r_[pixel, 1])
    origin = q[:2] / q[2]
    return origin, (camera[:2] - origin) / camera[2]


def solve(left, right):
    models = [view(left, (400, 300)), view(right, (750, 562.5))]
    ties = {}
    for name, (px1, px2) in PAIRS.items():
        a, da = ray(models[0], px1)
        b, db = ray(models[1], px2)
        z = (b[0]-a[0])/(da[0]-db[0])
        u, v = a + z*da
        # The independent vertical discrepancy is deliberately left in the report.
        ties[name] = dict(u=u, z=z, discrepancy_v=abs(v - (b + z*db)[1]))
    depth = (ties["pier_2"]["z"] + ties["pier_3"]["z"]) / 2
    piers = []
    for pixel in RIGHT_PIERS:
        origin, delta = ray(models[1], pixel)
        piers.append((origin + depth*delta)[0])
    return {
        "views": [
            {
                "n": len(pts),
                "matrix_uv_to_image": h.tolist(),
                "center_uv_depth": camera.tolist(),
                "focal_px": focal,
                "upper_rmse_px": residual,
            }
            for pts, (h, camera, focal, residual) in zip((left, right), models)
        ],
        "intersections": ties,
        "visible_pier_u": piers,
        "spacing_u": np.diff(piers).tolist(),
    }


def main():
    out = solve(LEFT, RIGHT)
    trials = [solve(LEFT[::2], RIGHT[::2]), solve(LEFT[1::2], RIGHT[1::2])]
    out["alternating_control_subsets"] = [
        {
            "visible_pier_u": trial["visible_pier_u"],
            "sign_divider_u": trial["intersections"]["shop_sign_divider"]["u"],
        }
        for trial in trials
    ]
    # Local +Y is the southwest face. This direction comes from the model.
    angle = math.radians(154.6)
    out["face_190"] = {
        "rotation_ccw_from_east_deg": 154.6,
        "azimuth_cw_from_north_deg": (-math.degrees(angle)) % 360,
        "normal_en": [-math.sin(angle), math.cos(angle)],
        "model_shop_center_xy": [38 - 76 * 14/18, 12.9],
        "model_local_x_limits": [38 - 76 * i/18 for i in (12, 16)],
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
