"""Fit two approximate plaza views and check the emblem's projected rim.

Requires NumPy. Measurements are in source pixels, top left origin. The
framing uses the two widths, two centres and vertical separation. Reserve
the height of the disc for the angle estimate and the recesses for checking.
"""
from math import cos, degrees, radians, sin

import numpy as np


# Frame, library left/right/top, badge left/right/top/bottom, four ledges.
VIEWS = {
    "Y53": ((600, 363), (235, 377, 169), (232, 383, 253, 296), (201, 205, 235, 241)),
    "Y19": ((1700, 955), (401, 1291, 110), (514, 1207, 697, 903), (303, 341, 531, 561)),
}
PHASE = np.linspace(0, 2*np.pi, 721)
X, Y = np.cos(PHASE), np.sin(PHASE)


def project(q, size, tilt, thickness=.345):
    x, y, z, yaw, pitch, focal = q
    cy, sy = cos(yaw), sin(yaw)
    cp, sp = cos(pitch), sin(pitch)
    w, h = size

    def uv(a, b, c):
        u = cy*(a-x) - sy*(b-y)
        d = sy*(a-x) + cy*(b-y)
        v = cp*(c-z) - sp*d
        t = sp*(c-z) + cp*d
        return w/2+focal*u/t, h/2-focal*v/t

    left, right = uv(-27, -29, 40.334), uv(27, -29, 40.334)
    c, s = cos(tilt), sin(tilt)
    # Outer faces of the inclined stone slab and its raised rim.
    # Include both outer beads, and the 193 mm and 134 mm base elevations
    # of the plaza emblem and library respectively (tools/build.py).
    edge = np.array([.085-thickness, .085, .108, .074-thickness])[:, None]
    radius = np.array([4., 4., 3.964, 4.014])[:, None]
    u, v = uv(1.8+radius*X, -221+c*radius*Y-edge*s, 1.663+s*radius*Y+edge*c)
    frame = [left[0], right[0], (left[1]+right[1])/2, u.min(), u.max(), (v.min()+v.max())/2]
    ledges = np.array([uv(0, -29, .134+40.2*t/60.5)[1] for t in (41.5, 38, 21, 17.5)])
    return np.array(frame), np.ptp(v), ledges


def fit(view, tilt, thickness=.345):
    size, library, disc, ledges = view
    left, right, top, bottom = disc
    observed = np.asarray([*library, left, right, (top+bottom)/2])
    # Start with the widths only. The assumed axial distances and dimensions
    # are constraints from the existing model, not new survey measurements.
    ratio = (right-left)/(library[1]-library[0])
    distance = 192/(54*ratio/8-1)
    q = np.array([1.8, -221-distance, 2., 0., .06, (right-left)*distance/8])
    for _ in range(8):
        projection = project(q, size, tilt, thickness)[0]
        jac = np.column_stack([
            (project(q+step, size, tilt, thickness)[0]-projection)/1.e-6
            for step in np.eye(len(q))*1.e-6
        ])
        q += np.linalg.solve(jac, observed-projection)
    frame, height, offsets = project(q, size, tilt, thickness)
    assert np.max(np.abs(frame-observed)) < .01
    return q, height-(bottom-top), offsets-ledges


def infer(view, thickness=.345):
    tilt = .25
    for _ in range(5):
        # Projected ellipse height changes by about one diameter per radian.
        tilt -= fit(view, tilt, thickness)[1]/(view[2][1]-view[2][0])
    return degrees(tilt)


if __name__ == "__main__":
    for name, view in VIEWS.items():
        print(name, "tilt (deg) at .295/.345/.395 m:",
              [round(infer(view, t), 2) for t in (.295, .345, .395)])
        for tilt in (.278, radians(14.)):
            q, err, check = fit(view, tilt)
            print("  angle %.2f, eye" % degrees(tilt), q[:3].round(3),
                  "yaw/pitch", np.degrees(q[3:5]).round(2),
                  "lens %.2f mm, rim delta %.2f px, ledges" % (36*q[-1]/view[0][0], err),
                  check.round(2))
