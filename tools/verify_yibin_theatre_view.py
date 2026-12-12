"""Reproject 28 auditorium landmarks into TJAD Y03 photo 007.

    python tools/verify_yibin_theatre_view.py [--points]

Uses NumPy and the source tree. No photograph, Blender scene or network
access is required. These are residuals of a fitted view. The inferred row
numbers, photographed silhouettes and approximate elevations limit accuracy.
"""

import argparse
from math import asin, cos, sin
from pathlib import Path
import sys

import numpy as np


WIDTH, HEIGHT = 1700, 1133
# Local eye and target in metres, lens in mm on a 36 mm sensor, shift X, Y.
# Shared with check_yibin_theatre.py. Retain the old view for comparison.
T181 = ((-10.31773, -1.85257, 6.02867), (-10.184, 20.14703, 6.00160),
        13.20989, .08793, .09395)
PRIOR = ((-9.61, -2.024, 6.087), (-2.9, 18.1, 6.32), 19.2, 0., 0.)

# Hand readings in original pixels, from top left. Follow the upper outline
# of the far (+Y) wing towards the stage. Its two shorter rows (8, 7) and
# the transverse aisle behind row 6 locate the break in the sequence.
ROW_ENDS = (
    (578, 691), (612, 701), (644, 712), (676, 721), (710, 731),
    (742, 741), (774, 750), (807, 760), (840, 770), (873, 778),
    (906, 788), (939, 798), (972, 808), (1005, 818),
    (1055, 838), (1090, 848),
    (1156, 848), (1198, 856), (1241, 864), (1285, 873), (1335, 882),
)


def landmarks():
    """Yield a name, a model point and the corresponding photo pixel."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
    import yibin_stage as stage
    import yibin_theatre as hall

    # layout() enumerates each positive wing from the aisle to the wall.
    # Approximate the top of the rounded headrest in chair-local axes.
    last = {}
    for i, block, part, x, y, z, angle in hall.layout():
        if block == 1 and part == 'chair':
            last[i+1] = x-.21*cos(angle), y-.21*sin(angle), z+1.04
    for i, uv in enumerate(ROW_ENDS):
        row = 22-i
        yield f'row {row:02d}', last[row], uv

    # Side entrance header on the row 6 landing. The frame and the wall
    # lining differ by a few centimetres. Use one plane for all three picks.
    y = hall.AXIS+hall.WIDTH-.16
    z = hall.tier(5)+2.23
    yield 'door centre', (2.025, y, z), (1079, 797)
    yield 'door left', (1.05, y, z), (1055, 797)
    yield 'door right', (2.995, y, z), (1108, 797)

    # Stage opening, end of the curved apron and centre of its outer grille.
    z = hall.BASE+.90
    jamb = stage._PORTAL, hall.AXIS+stage._JAMB
    yield 'jamb foot', (*jamb, z), (1581, 917)
    yield 'jamb head', (*jamb, z+8.30), (1578, 548)
    for name, offset, h, uv in (('apron', 9.54, z, (1504, 899)),
                                ('grille', 5.94, hall.BASE+.408, (1636, 969))):
        angle = asin(offset/stage._RADIUS)
        yield name, stage._arc(hall.AXIS, angle, 0., h), uv


def project(camera, points):
    """Blender perspective with -Z forward, Y up and horizontal sensor fit."""
    eye, target, lens, shift_x, shift_y = camera
    forward = np.subtract(target, eye)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, (0., 0., 1.))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    delta = np.subtract(points, eye)
    depth = delta @ forward
    if not np.all(depth > 0.):
        raise ValueError('A landmark is behind the camera')
    # Both Blender shifts are fractions of the image width. Pixel Y runs down.
    origin = (WIDTH*(.5-shift_x), HEIGHT*.5+WIDTH*shift_y)
    return origin + (lens*WIDTH/36.) * (delta @ np.array([right, -up]).T) / depth[:, None]


def verify(show_points=False):
    names, xyz, observed = zip(*landmarks())
    if len(names) != 28:
        raise ValueError('Expected 21 row ends, 3 door points and 4 stage points')
    print(f'Y03 007   {WIDTH} x {HEIGHT}   {len(names)} points   Euclidean errors in px')

    def report(label, camera):
        projected = project(camera, xyz)
        errors = np.linalg.norm(projected-observed, axis=1)
        rms = np.sqrt(np.mean(errors**2))
        print(f'{label:5}   mean {errors.mean():6.2f}   median {np.median(errors):6.2f}'
              f'   RMS {rms:6.2f}   max {errors.max():6.2f} at {names[errors.argmax()]}')
        return projected, errors, rms

    report('Prior', PRIOR)
    projected, errors, rms = report('T181', T181)
    if show_points:
        print('T181             photo u,v       projected u,v     error')
        for name, (u, v), (x, y), error in zip(names, observed, projected, errors):
            print(f'{name:13} {u:5d} {v:5d}     {x:7.2f} {y:7.2f}    {error:6.2f}')
    # T181 originally measured about 19 px RMS, with the largest mismatch
    # at the partly obscured jamb. Guard against drifting from that framing.
    if not (rms < 20. and errors.max() < 55.):
        raise ValueError('T181 exceeds the recorded framing tolerances')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--points', action='store_true', help='show all 28 T181 projections')
    verify(parser.parse_args().points)
