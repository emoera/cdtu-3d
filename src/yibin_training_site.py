"""Y48 fit in the campus AEQD frame. CAD +X points to the north-west.

Derived scene geometry only. The OSM source and its campus border stay intact.
See docs/yibin/training.md for image residuals and the local fit constraint.
"""
from math import cos, radians, sin

ORIGIN = (-245.338, -204.353)
YAW = 135.402
# local centre x/y, nominal width, depth, height, storeys
WINGS = {
    'S06': (114.3, 35.4, 36.90, 73.10, 24.2, 5),
    'S07': (53.5, 9., 55.60, 20.30, 24.2, 5),
    'S07C': (88.6, 6.1, 16.05, 13.40, 19.4, 4),
    'S08': (44., 60.75, 89.20, 68.70, 12.8, 1),
}
# Ground-level outlines, including the west stair and the low extension.
# The inset of the link is visible above the entrance.
FOOTPRINTS = {
    'S06': [(96.6,-.35),(132.45,-.35),(132.45,71.65),(96.1,71.65),
            (96.1,12.81),(96.6,12.81)],
    'S07': [(10.9,-5.35),(17.8,-5.35),(17.8,-3.3),(79.85,-3.3),
            (79.85,-.6),(80.55,-.6),(80.55,18.35),(77.05,18.35),
            (77.05,18.85),(29.6,18.85),(29.6,18.35),(13.85,18.35),
            (13.85,9.15),(10.9,9.15)],
    'S07C': [(80.56,-.60),(96.59,-.60),(96.59,12.8),(80.56,12.8)],
    'S08': [(-.45,26.45),(88.45,26.45),(88.45,95.05),(-.45,95.05)],
}
WALK = [(-409.963,-166.866),(-399.831,-155.938),(-353.49,-108.942),
        (-345.757,-102.524),(-340.812,-101.782),(-336.209,-102.811),(-319.552,-112.491)]


def world(x, y):
    c, s = cos(radians(YAW)), sin(radians(YAW))
    return ORIGIN[0]+x*c-y*s, ORIGIN[1]+x*s+y*c


def outline(zone):
    return [world(*p) for p in FOOTPRINTS[zone]]


def road(points):
    """Shared edge used by pedestrian paving, asphalt and the animated traffic."""
    p = list(points)
    assert abs(p[2][0]+395.5)<.15 and abs(p[2][1]+189.6)<.15
    p[2] = [-398.814, -192.920]
    return p
