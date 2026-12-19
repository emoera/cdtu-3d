"""Exterior reveal below the library's isolated upper window, Y22 and BV1XhKr69ESw.

The inclined stair and two doors are fixed by yibin_landmarks.library.
We only finish the outer faces and the forecourt. Local X points into the
library. The high-window side faces -X, perpendicular to the main entrance.
"""
from math import radians


def _stone(frame, top, pitch):
    # Continue the podium's ten upper courses down the visible end return.
    # Each opening exposes the existing glass behind the dry joints.
    course = top / 8
    start, stop = 15.65, 27.4
    frame.box(-50.13, 28.2, top/2, .32, 1.6, top, 'ybc_shell')
    for row in range(8):
        z = (row+.5)*course
        frame.box(-50.124, (stop+start)/2, row*course+.025, .32, stop-start, .05, 'ybc_shell')
        left = stop-pitch*(row % 2)
        while left > start:
            edge = max(left-1.089*pitch, start)
            if left-edge > .02:
                frame.box(-50.125, (left+edge)/2, z+.025, .32, left-edge-.009,
                          course-.055, 'ybc_shell' if row % 3 else 'ybc_limestone')
            left -= 2*pitch
    # The longer stone return carries the warm-coloured jamb on the left.
    for row in range(8):
        frame.box(-50.138, 14.055, (row+.5)*course, .344, 3.18,
                  course-.006, 'ybc_limestone' if row in (1, 4, 6) else 'ybc_shell')


def _door_grid(frame):
    # The full building already supplies handles, door frames and transoms.
    # Web omits those parts in _ribbon for all secondary doors.
    for y in (5., 9.):
        for offset in (-1.88, -1.13, 0., 1.13, 1.88):
            frame.box(-49.71, y+offset, 1.49, .116, .071, 2.80, 'ybs_steel')
        for z in (.18, 2.87):
            frame.box(-49.72, y, z, .126, 3.77, .094, 'ybs_steel')
        for side in (-1, 1):
            frame.box(-49.818, y+side*.147, 1.33, .037, .033, .65, 'ybs_steel')
            frame.box(-49.691, y+side*.57, 1.57, .026, 1.05, .064, 'ybc_shell')
            for z in (1.04, 1.62):
                frame.box(-49.733, y+side*.147, z, .16, .044, .029, 'ybs_steel')
    for y in (3.12, 7., 10.88):
        frame.box(-49.68, y, 3.55, .116, .071, 1.32, 'ybs_totem_dark')


def build(b, plan, local_frame):
    """Add a short stone return, recessed lining and a shallow landing."""
    lib = next(v for v in plan['buildings'] if v['kind'] == 'library')
    x, y, heading = lib['pose']
    w, depth, h = lib['size']
    if (w, depth) != (54., 58.):
        raise ValueError('Check the library stair and side portal against the revised podium')
    frame = local_frame(b, x, y, .134, radians(heading))
    for name, colour in (('shell', '#e3d7c5'), ('limestone', '#d9cdbd'),
                         ('terra', '#bf7550'), ('clay', '#ae6342'),
                         ('joint', '#704539'), ('landing', '#b5b3ac')):
        b.define('ybc_'+name, colour, .67)
    top = h*7.5/60.5
    _stone(frame, top, w/29.)
    # Two door groups at y=5,9. The stair landing ends at y=1.29.
    # Vary the width of the returns, leaving the two approaches clear.
    for lo, hi in ((1.68, 2.90), (11.10, 12.46)):
        centre = (lo+hi)/2
        frame.box(-49.971, centre, 2.116, .63, hi-lo, 4.232, 'ybc_joint')
        for i in range(6):
            frame.box(-50.304, centre, (i+.5)*4.232/6, .036, hi-lo-.006,
                      4.232/6-.006, 'ybc_terra' if i != 4 else 'ybc_clay')
        inside = hi if hi < 7 else lo
        frame.box(-49.97, inside+(.017 if hi < 7 else -.017), 2.116,
                  .628, .034, 4.232, 'ybc_clay')
    frame.box(-49.984, 7.07, (4.232+top)/2, .68, 10.78, top-4.232, 'ybc_shell')
    frame.box(-50.015, 7., 4.185, .61, 8.13, .094, 'ybc_clay')
    frame.box(-50.312, 7., 4.124, .044, 8.13, .033, 'ybc_joint')
    if b.lod == 2:
        _door_grid(frame)
    else:
        for k in range(1, 8):
            frame.box(-50.326, 1.68+10.78*k/8, (top+4.232)/2,
                      .008, .012, top-4.232, 'ybs_granite')
    # Thin jointed apron, terminating outside the existing rubber thresholds.
    for i in range(10):
        frame.box(-51.708, 2.45+(i+.5)*.91, -.036, 2.606, .901, .228, 'ybc_landing')
    frame.box(-50.360, 7., .071, .089, 9.10, .014, 'ybs_iron')
    for i in range(0, 130, 4 if b.lod == 2 else 1):
        frame.box(-50.36, 2.45+(i+.5)*.07, .079, .089, .012, .008, 'ybs_steel')
