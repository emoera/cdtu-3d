"""Estimate the Zhonghong forecourt camera from the December 2026 wide view.

Run python tools/fit_yibin_zhonghong.py [--json] with NumPy and SciPy.
No image file or network access is needed. The image in issue #4 is by
@AaaaaHS88 and is for project reference only. The wall model is based on
PR #7 by @xianhe51920. All dimensions and the resulting pose are estimates.

Measurements are in a 1300 x 1398 working frame, origin at top left. The
active picture is 1300 x 975, between y = 168 and y = 1143. X and Y below
are in the lake wing frame, Z in metres above the paving. Heading increases
from -Y to +X. Pitch is positive upwards. Positive roll rotates the camera
frame clockwise as seen by the photographer.
Use the opposite roll about Blender's local camera Z after tracking -Z.

The 4.425 m storeys set the scale. Wall feet are partly hidden by planting.
Corner returns, cropped fasciae and window reveals can belong to different
planes. The phone's processing and lens distortion are unknown. The residuals
describe consistency with the assumed model. Ground intersections become
especially uncertain near the horizon. The sensitivity runs vary just one
prior at a time and give no statistical confidence bounds.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_zhonghong as hall

CENTRE = np.array([650., 655.5])
# Wall corners followed by the centres of the three blue characters.
# Keep the dimensions used in the fit independent of future facade edits.
WALL = np.array([
    (16.5, 7.67, 9.05, 647, 500), (5.3, 7.67, 9.05, 1010, 524),
    (16.5, 7.67, 0., 606, 753),   (5.3, 7.67, 0., 967, 830),
    (14.1, 7.67, 7.15, 711, 563), (10.9, 7.67, 7.15, 805, 569),
    (7.7, 7.67, 7.15, 910, 579),
])
# Endpoints of hand-picked segments assumed parallel to each local axis.
# X follows the lake wing bands. Y follows the shorter, receding B facade.
# Z includes stone joints, the glazing and the B portal jamb.
LINES = (
    [(371, 222, 1299, 174), (437, 341, 1299, 353), (409, 459, 1299, 505),
     (408, 590, 620, 612), (646, 501, 1010, 525), (367, 247, 1299, 216),
     (436, 361, 1299, 379)],
    [(411, 459, 0, 185), (411, 496, 22, 301), (299, 426, 22, 303),
     (276, 554, 424, 596)],
    [(650, 500, 612, 752), (1010, 526, 966, 833), (975, 527, 931, 816),
     (685, 502, 644, 748), (315, 423, 250, 715), (924, 248, 897, 346),
     (471, 395, 458, 458), (329, 449, 304, 540), (403, 504, 385, 589)],
)
# Lower silhouette picks and sign centres were excluded from the camera fit.
# They guided the model layout. Leaves partly obscure the two bed corners.
BED = [(730, 858), (954, 924)]
SEAT = (620, 835)
FOREGROUND = [(1300, 902), (1300, 1140), (0, 1140)]
A_SIGN, B_SIGN = (1200, 690), (110, 471)


def axes(p):
    """Right, up and forward vectors in the lake wing frame."""
    a, b, c = np.radians(p[3:6])
    right = np.array([-np.cos(a), -np.sin(a), 0.])
    forward = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    up = np.cross(right, forward)
    return np.array([np.cos(c)*right-np.sin(c)*up, np.sin(c)*right+np.cos(c)*up, forward])


def project(p, xyz):
    q = (xyz-p[:3]) @ axes(p).T
    return CENTRE + q[:, :2]/q[:, 2:] * [p[6], -p[6]]


def intersect(p, uv, axis=2, value=0.):
    xy = (np.asarray(uv)-CENTRE)/[p[6], -p[6]]
    ray = np.r_[xy, 1.] @ axes(p)
    t = (value-p[axis])/ray[axis]
    if not np.isfinite(t) or t <= 0:
        raise ValueError('Plane is behind the camera')
    return p[:3]+t*ray


def line_errors(p):
    """Distance of the second endpoint to the line joining the first
    endpoint and the axis vanishing point. Homogeneous image coordinates
    also handle vanishing points at infinity.
    """
    matrix = axes(p)
    errors = []
    for k, group in enumerate(LINES):
        vanish = matrix[:, k]*[p[6], -p[6], 1.]
        pixels = np.array(group).reshape(-1, 2, 2)-CENTRE
        endpoints = np.concatenate([pixels, np.ones((*pixels.shape[:2], 1))], axis=2)
        line = np.cross(vanish, endpoints[:, 0])
        errors.extend(np.sum(line*endpoints[:, 1], axis=1)/np.linalg.norm(line[:, :2], axis=1))
    return np.asarray(errors)


def fit(height=1.65, focal=870.):
    """Round the phone's nominal 23 mm diagonal equivalent to ~870 px.
    Scale the more uncertain point picks down fourfold against line errors.
    Use soft constraints on standing eye height and approximate focal length.
    """
    def residual(p):
        points = project(p, WALL[:, :3])-WALL[:, 3:]
        return np.r_[points.ravel()*.25, line_errors(p),
                     (p[6]-focal)*.15, (p[2]-height)*20.]

    start = [6.5, 30., height, 21., 5., -8., focal]
    result = least_squares(residual, start, loss='soft_l1', f_scale=2.)
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def describe():
    p = fit()
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf8'))
    wing = hall._frame(plan)
    paving = next(s['z'] for s in plan['surfaces'] if s['label'] == '石材广场及步道')

    def world(point):
        return [*hall._world(wing, *point[:2]), point[2]+paving]

    wall = np.linalg.norm(project(p, WALL[:, :3])-WALL[:, 3:], axis=1)
    lines = line_errors(p)
    bed = np.array([intersect(p, uv) for uv in BED])
    x0, x1, _, y1, _ = hall.BEDS[1]
    x, y, length, width, _, along = hall.BLOCKS[0]
    dx, dy = (length/2, width/2) if along else (width/2, length/2)
    model = np.array([(x1, y1, 0.), (x0, y1, 0.), (x+dx, y+dy, 0.)])
    floor_errors = np.linalg.norm(project(p, model)-[*BED, SEAT], axis=1)
    edge = np.array([intersect(p, uv)[:2] for uv in FOREGROUND])
    # Where the rightmost image column meets the paving. The build moves
    # the planting edge slightly further out to make room for its coping.
    dx, dy = edge[1]-edge[0]
    slope = dx/dy
    variations = []
    for height, focal in ((1.55, 870.), (1.75, 870.), (1.65, 825.), (1.65, 915.)):
        trial = fit(height, focal)
        corner = intersect(trial, BED[-1])
        variations.append([height, focal, *trial[:3], *corner[:2]])
    return {
        'eye_local_m': p[:3], 'heading_pitch_roll_deg': p[3:6],
        'focal_px': p[6], 'lens_36mm_sensor_mm': p[6]*36/1300,
        'blender_eye_m': world(p[:3]), 'blender_target_m': world(p[:3]+24*axes(p)[2]),
        'blender_local_z_roll_deg': -p[5],
        'wall_rms_px': np.sqrt(np.mean(wall**2)), 'wall_max_px': max(wall),
        'line_rms_px': np.sqrt(np.mean(lines**2)), 'line_max_px': max(abs(lines)),
        'line_median_abs_px': np.median(abs(lines)),
        'forecourt_edge_xy_m': edge,
        'right_edge_x_per_y_and_intercept_m': [slope, edge[0, 0]-slope*edge[0, 1]],
        'bed_near_edge_xy_m': bed[:, :2], 'seat_end_xy_m': intersect(p, SEAT)[:2],
        'model_bed_corners_and_seat_end_error_px': floor_errors,
        'a_disc_on_y7.30_m': intersect(p, A_SIGN, 1, 7.30),
        'b_disc_on_x21.60_m': intersect(p, B_SIGN, 0, 21.60),
        'sensitivity_h_f_eyeXYZ_bedXY': variations,
    }


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--json', action='store_true')
    args = cli.parse_args()
    report = {key: np.round(v, 4).tolist() for key, v in describe().items()}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for key, value in report.items():
            print(key, value)
