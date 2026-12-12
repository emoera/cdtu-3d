"""Approximate the camera and dimensions on the lake side of TJAD's Y03.

Run with NumPy. Inputs are hand readings, in the pixel frames of the original
publications. See docs/yibin/lake-photo.md for the assumptions and limits.
No image downloads or Blender data are required.
"""

import sys
from math import cos, degrees, sin
from pathlib import Path
from typing import NamedTuple

import numpy as np

WIDTH = 66.3  # Reference width in the model. All lengths scale with this.
CX, CY = 850, 331  # Centre of photo 027, 1700 x 662 px.
HORIZON = 362  # Trial lens shift. Does not enter the horizontal fit.
SILL = 1.70  # Local elevation of the top stair platform in the model.


def plan(u, v, photo_u, sheet):
    """Plan pixels to _Wall coordinates (right, out) and measured photo u."""
    u0, v0, span = {1: (885, 496, 664), 2: (885, 381, 664), 5: (1013, 763, 368)}[sheet]
    return (v0-v)*WIDTH/span, (u-u0)*WIDTH/span, photo_u


# The plans are translated vertically by 115 px between floors 1 and 2.
# Use two end walls, two glazing limits, two corners at ground level.
CONTROLS = np.array([
    plan(879, 713, 533, 2), plan(885, 617, 621, 2),
    plan(885, 117, 1114, 2), plan(879, 49, 1178, 2),
    plan(864, 926, 445, 1), plan(862, 123, 1218, 1),
])
# Less certain silhouette correspondences on the auditorium, kept separate.
ROOF = np.array([
    plan(954, 895, 652, 5), plan(954, 704, 954, 5), plan(954, 606, 1112, 5),
])


class Camera(NamedTuple):
    x: float
    out: float
    yaw: float  # From inward normal towards viewer's right, radians.
    focal: float  # Pixels in 027.

    def scale(self, x, t):
        """Vertical pixels per metre at (x,t), assuming level camera."""
        return self.focal/((x-self.x)*sin(self.yaw) + (self.out-t)*cos(self.yaw))

    def project(self, x, t):
        return CX + self.scale(x, t)*((x-self.x)*cos(self.yaw) + (t-self.out)*sin(self.yaw))

    def right(self, u, t):
        """Intersect the ray of image column u with the plane out=t."""
        return self.x + (self.out-t)*np.tan(self.yaw + np.arctan((u-CX)/self.focal))

    def above_eye(self, u, v, t):
        return (HORIZON-v)/self.scale(self.right(u, t), t)


def rms(error):
    return np.sqrt(np.mean(error**2))


def fit(points, focal):
    """Fit x, out, yaw to the horizontal coordinates at fixed focal length."""
    x, t, u = points.T
    # Gauss-Newton iterations on horizontal image residuals. Analytic derivatives
    # are with respect to eye x, eye out and angle from the wall normal.
    eye = Camera(0., focal*WIDTH/(1178-533), 0., focal)
    for _ in range(12):
        k = eye.scale(x, t)
        projected = eye.project(x, t)
        q = (projected-CX)/focal
        c, s = cos(eye.yaw), sin(eye.yaw)
        jac = np.column_stack((k*(s*q-c), -k*(s+c*q), -focal*(1+q*q)))
        dx, dt, da = np.linalg.lstsq(jac, u-projected, rcond=None)[0]
        eye = Camera(eye.x+dx, eye.out+dt, eye.yaw+da, focal)
    return eye


# Columns in night photo 026: tread L/R, seat L/R. Quasi-frontal, so
# individual ratios within each row are approximated as linear in image u.
NIGHT = np.array([
    [490, 1462, 852, 1158], [463, 1469, 528, 730], [423, 1479, 964, 1159],
    [361, 1493, 731, 1072], [266, 1515, 487, 1161],
])
# Corresponding seat ends in 027. A lamp partly occludes two of them.
DAY = np.array([[638, 698], [568, 606], [638, 671], [592, 635], [557, 632]])
# Seat starts on zero-based tread i and covers two treads.
RUN_FRACTION = (np.array([1, 5, 11, 17, 23])[:, None] + 2)/27


def stair(eye, start, end):
    """Solve three independent step edges using ten seat ends in 027."""
    r = RUN_FRACTION
    f = (NIGHT[:, 2:]-NIGHT[:, :1])/(NIGHT[:, 1:2]-NIGHT[:, :1])
    t = start+(end-start)*r
    x = eye.right(DAY, t)
    # Left edge stays fixed. The right edge varies linearly over the run.
    a = np.stack([1-f, f*(1-r), f*r], axis=2).reshape(-1, 3)
    edges = np.linalg.lstsq(a, x.ravel(), rcond=None)[0]
    error = eye.project((a @ edges).reshape(DAY.shape), t)-DAY
    return edges, rms(error)


def plan_edges():
    """Read the stair independently in the floor plan and the roof plan."""
    for sheet, u0, u1, left, upper, lower in (
        (1, 930, 1018, 772, 568, 656), (5, 1038, 1085, 925, 817, 861),
    ):
        points = [plan(u, v, 0, sheet) for u, v in ((u0, left), (u0, upper), (u1, lower))]
        x, t, _ = np.array(points).T
        print(f"Plan {sheet:03d}, run {t[0]:.2f}..{t[2]:.2f} m, edges", x.round(2),
              "widths", (x[1:]-x[0]).round(2), "centres", ((x[1:]+x[0])/2).round(2))


def check_stair_model(eye):
    """Project the timber aprons with the old and current stair widths."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
    import yibin_waterfront as stair_model

    before, after = [], []
    for i, (centre, width) in sorted(stair_model.SEATS.items()):
        t = stair_model.seat_centre(i)
        ends = centre + np.array([-.5, .5])*width
        fraction = (ends-stair_model.LEFT)/(stair_model.right(t)-stair_model.LEFT)
        # The old flight had the same run, seats and apron offset.
        r = (t-stair_model.START)/(stair_model.MAIN_END-stair_model.START)
        old = -29.27 + fraction*(23.58*(1-r) + 13.96*r)
        before.append(eye.project(old, t+.396))
        after.append(eye.project(ends, t+.396))
    for label, projected in (("Prior widths", before), ("Model", after)):
        print(f"{label}, seat RMS {rms(np.array(projected)-DAY):.2f} px")


def report(eye, controls):
    x, t, u = controls.T
    rx, rt, ru = ROOF.T
    z = SILL-eye.above_eye(620, 358, -2.1)
    print(f"f={eye.focal} px, {len(u)} controls, RMS {rms(eye.project(x,t)-u):.2f} px")
    print("  Roof offsets (px)", (eye.project(rx, rt)-ru).round(2))
    print(f"  Eye x,t,z = {eye.x:.2f}, {eye.out:.2f}, {z:.2f} m, yaw {degrees(eye.yaw):.2f} deg")
    print(f"  Aim at {eye.right(CX,0):.2f}, 0, {z:.2f} m")
    print(f"  Lens {eye.focal*36/1700:.2f} mm on 36 mm, shift_y {(HORIZON-CY)/1700:.4f}")
    for label, pair, depth in (
        ("Glass", (621, 1114), 0), ("Opening", (763, 872), 0),
        ("Outer rise", (805, 847), 1.8), ("Gallery", (854, 963), 1.3),
    ):
        print(f"  {label} x (m)", eye.right(np.array(pair), depth).round(2))
    for start, end in ((45*WIDTH/664, 133*WIDTH/664), (4., 14.8)):
        edges, error = stair(eye, start, end)
        print(f"  Run {start:.2f}..{end:.2f} m, seat RMS {error:.2f} px")
        print("    Edges (m)", edges.round(2), "widths", (edges[1:]-edges[0]).round(2),
              "centres", ((edges[1:]+edges[0])/2).round(2))
    # 027 above left doors, near the glass edge. Positive height from sill.
    for label, u, v, t in (
        ("Header", 620, 337, -2.1), ("Soffit", 620, 321, -2.1),
        ("Glass base", 620, 313, 0), ("Glass top", 620, 212, 0),
        ("Opening base", 799, 306, 0), ("Opening top", 800, 231, 0),
    ):
        print(f"  {label} above sill {z+eye.above_eye(u,v,t)-SILL:.2f} m")


if __name__ == "__main__":
    plan_edges()
    check_stair_model(fit(CONTROLS, 930))
    for points, f_px in ((CONTROLS, 930), (np.vstack((CONTROLS, ROOF)), 930),
                         (CONTROLS, 1150)):
        report(fit(points, f_px), points)
    print("Alternate view over water to clear the model's willow")
    report(fit(CONTROLS, 770), CONTROLS)
