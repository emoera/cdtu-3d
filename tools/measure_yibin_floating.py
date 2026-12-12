"""Reproject the garden photograph Y61 (lower right, 258 x 158 pixels).

The camera station is an estimate by the boardwalk. The optical axis is
measured anticlockwise from local +X. The six roof edges are used to report
residuals. Two base points also enter the weighted orientation fit.
"""

from math import sin, cos, radians
import numpy as np
import scipy.optimize as opt

# principal point = photo centre. XY, z, observed u,v, weighting
points = np.array(
    [
        (-8.4, -2.8, 17.84, 14, 30, 0.4),
        (-7.8, 33.2, 17.84, 42, 28, 1.0),
        (-23.2, 33.5, 17.84, 61, 32, 1.0),
        (-80, 59.5, 17.84, 130, 40, 1.0),
        (-107.5, 92.7, 16.84, 163, 47, 1.0),
        (-109.4, 158.9, 16.84, 234, 44, 0.85),
        (-107.5, 92.7, 1.84, 163, 58, 0.4),
        (-7.8, 33.2, 0.14, 42, 57, 0.5),
        (-21.44, 64.3, -0.66, 50, 62, 0.0),
    ]
)


def project(p, points=points):
    x, y, z, t, a, f = p
    t, a = radians(t), radians(a)
    u, v, w = points[:, :3].T - np.array([[x], [y], [z]])
    right, forward = sin(t) * u - cos(t) * v, cos(t) * u + sin(t) * v
    dz, depth = cos(a) * w - sin(a) * forward, sin(a) * w + cos(a) * forward
    return np.stack([129 + f * right / depth, 79 - f * dz / depth]).T


def fit(p):
    return ((project(p) - points[:, 3:5]) * points[:, 5:]).ravel()


def pose(x, y, z):
    r = opt.least_squares(
        lambda m: fit([x, y, z, *m]),
        [205, -11, 112],
        bounds=[[165, -24, 65], [262, 0, 243]],
    )
    return np.array([x, y, z, *r.x])


def inverse(q, u, v):
    x, y, z, t, a, f = q
    t, a = radians(t), radians(a)
    r, d = (u - 129) / f, (79 - v) / f
    m = (-1.58 - z) / (d * cos(a) + sin(a))
    s = m * (cos(a) - d * sin(a))
    return x + s * cos(t) + r * m * sin(t), y + s * sin(t) - r * m * cos(t)


if __name__ == "__main__":
    for xyz in [(39.7, 116.0, 1.6), (38.9, 115.6, 1.4), (38.0, 115.7, 0.5)]:
        q = pose(*xyz)
        print("station / yaw / pitch / focal px", q.round(3))
        print(
            "roof RMS (px)",
            np.sqrt(np.mean(np.sum((project(q)[:6] - points[:6, 3:5]) ** 2, axis=1))),
        )
        print("patch (m)", np.round(inverse(q, 134, 126), 3))
