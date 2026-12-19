"""Two 30-second edits in projection-correct Blender metres, Yibin first.

Use the same 1-based local frame for the scene and the camera. Sensor width
36 mm, square pixels, horizontal fit, 16:9. No scene or camera mutations.
"""
from functools import lru_cache
from math import atan2, cos, hypot, radians, sin
from typing import NamedTuple

FPS = 24
END = 30 * FPS
CAMPUSES = ('yibin', 'pidu')
Vec = tuple[float, float, float]

# Local origins, in world metres, and anticlockwise rotation around world Z.
# Pidu uses the original axial survey frame, 4 m from the library centre.
_YIBIN = (111., 1.7, 0., 69.4)
_PIDU = (131.07, -84.55, 0., 148.737)
# Front 38 m of the 96 m hall, centred 29 m towards the southeast end.
# The upper landing stands 3.60 m above the square, .9 m in this local frame.
_CHANGHONG = (133.9819142281, 128.3608710981, 2.834, 59.737)


class Shot(NamedTuple):
    name: str
    start: int
    end: int
    kind: str
    lens: float
    eye0: Vec
    eye1: Vec
    aim0: Vec
    aim1: Vec
    basis: tuple[float, float, float, float]
    actor: str = ''


# For a tracking shot, offsets are (left of vehicle, ahead, above road).
_Y = (
    Shot('沿大学路下降', 1, 144, 'aerial', 37,
         (13, -530, 89), (2, -418, 44), (2, -35, 42), (0, -35, 26), _YIBIN),
    Shot('大学路车流', 145, 240, 'road', 27.5,
         (3.67, 6.62, 1.52), (4.18, 4.73, 1.16),
         (-.20, .67, 1.61), (-.36, .64, 1.39), _YIBIN, 'Trip_01_07'),
    Shot('大学路校门', 241, 336, 'exterior', 35,
         (-2.4, -307, 3.75), (2.35, -299, 6.1),
         (2, -270, 5.48), (2, -270, 5.05), _YIBIN),
    Shot('图书馆前庭', 337, 456, 'exterior', 20.3,
         (-25.4, -73.35, 3.72), (-16.8, -73.1, 2.96),
         (-4.6, -23, 22.1), (-3.7, -24.4, 21.35), _YIBIN),
    Shot('中庭与采光顶', 457, 600, 'interior', 18,
         (-1.45, -13.17, 1.954), (.08, -3.1, 1.954),
         (-1.45, 2, 4.98), (.08, 0, 34), _YIBIN),
    Shot('博翠湖畔回望', 601, 720, 'exterior', 27,
         (83, 222, 1.56), (76, 211, .91),
         (-39, 106, 3.8), (-31, 101, 3.12), _YIBIN),
)

_P = (
    Shot('中信大道校门', 1, 108, 'exterior', 28.5,
         (-1.58, -259.5, 1.745), (1.25, -254.12, 1.815),
         (-.35, -230, 2.99), (.06, -230, 2.87), _PIDU),
    Shot('主轴水景与钟楼', 109, 216, 'exterior', 33,
         (-3.6, -166, 3.96), (1.8, -143, 3.14),
         (-.5, -45, 14.8), (0, -34, 16.7), _PIDU),
    Shot('德五楼路段', 217, 324, 'road', 27.5,
         (3.84, 4.66, 1.35), (3.22, 6.51, 1.68),
         (-.38, .54, 1.47), (-.28, .56, 1.82), _PIDU, 'Trip_00_01'),
    Shot('长虹会堂正门', 325, 432, 'exterior', 28.5,
         (-4.21, -47.75, 1.84), (1.21, -41.27, 3.47),
         (-.2, -19.25, 6.27), (.05, -19.32, 6.70), _CHANGHONG),
    Shot('长虹会堂池座', 433, 540, 'interior', 13.75,
         (.22, -9.41, 5.71), (-.57, -6.65, 5.12),
         (0, 10.40, 8.65), (0, 10.40, 6.67), _CHANGHONG),
    Shot('钟楼上空', 541, 720, 'aerial', 30,
         (-39, -104, 20), (-69, -140, 65),
         (0, -5.5, 26.5), (1, -5, 18.4), _PIDU),
)


def shots(campus):
    """Ordered camera moves. Both endpoints are included."""
    if campus == 'yibin':
        return _Y
    if campus == 'pidu':
        return _P
    raise ValueError(f'Unknown campus {campus!r}')


def _mix(a, b, t):
    return tuple(x + (y-x)*t for x, y in zip(a, b))


def _world(basis, point):
    x, y, z, angle = basis
    u, v, w = point
    c, s = cos(radians(angle)), sin(radians(angle))
    return x+c*u-s*v, y+s*u+c*v, z+w


@lru_cache(maxsize=2)
def _road(campus, shot):
    """Take the actual scene trajectory and align the rig to its chord."""
    if __package__:
        from . import mobility
    else:
        import mobility
    import numpy as np
    _, lane, index = shot.actor.split('_')
    route = mobility.network(campus)['lanes'][int(lane)]
    seconds = np.arange(shot.start-1, shot.end) / FPS + route['phases'][int(index)]
    points = mobility.sample(route, seconds)['xyz']
    dx, dy, _ = points[-1] - points[0]
    angle = atan2(dy, dx)
    return points.tolist(), cos(angle), sin(angle)


def pose(campus, frame):
    """World (eye, target, lens_mm) at local frame 1..720, including subframes.

    Hold the last position of each shot until the next integer frame.
    """
    if not 1 <= frame <= END:
        raise ValueError(f'Frame must be in [1, {END}]')
    shot = next(s for s in shots(campus) if frame < s.end + 1)
    u = min(1., (frame-shot.start)/(shot.end-shot.start))
    # Keep the cut moving. A mild ease on rig travel never changes car speed.
    smooth = u*u*(3-2*u)
    t = .72*u + .28*smooth
    eye = _mix(shot.eye0, shot.eye1, t)
    aim = _mix(shot.aim0, shot.aim1, t)

    if shot.actor:
        path, c, s = _road(campus, shot)
        f = u*(shot.end-shot.start)
        i = min(int(f), len(path)-2)
        x, y, z = _mix(path[i], path[i+1], f-i)

        def follow(offset):
            left, ahead, high = offset
            return x-s*left+c*ahead, y+c*left+s*ahead, z+high

        return follow(eye), follow(aim), shot.lens

    if campus == 'yibin' and shot.kind == 'interior':
        # Tilt in angle space to avoid a sudden sweep overhead. Keep the
        # upward sight line short of vertical so the camera never rolls.
        def pitch(a, b):
            return atan2(b[2]-a[2], hypot(b[0]-a[0], b[1]-a[1]))
        a = pitch(shot.eye0, shot.aim0)
        angle = a + (pitch(shot.eye1, shot.aim1)-a)*smooth
        reach = 10 + 22*smooth
        aim = eye[0], eye[1]+reach*cos(angle), eye[2]+reach*sin(angle)
    return _world(shot.basis, eye), _world(shot.basis, aim), shot.lens


def lighting(campus, frame):
    """AgX exposure offset in stops plus downward area disks in world metres."""
    if not 1 <= frame <= END:
        raise ValueError(f'Frame must be in [1, {END}]')
    shot = next(s for s in shots(campus) if frame < s.end+1)
    if shot.basis == _CHANGHONG and shot.kind == 'exterior':
        return .8, []
    if shot.kind != 'interior':
        return 0., []
    if campus == 'yibin':
        u = (frame-shot.start)/(shot.end-shot.start)
        t = min(1., max(0., (u-.15)/.78))
        # A gentle iris pull as the glazing enters the frame. Low and high
        # pairs expose the return walls without washing out the skylight.
        lights = [(*_world(_YIBIN, (x, y, z)), watts, width)
                  for y, z, watts, width in ((-2.6, 9, 60, 5.2),
                                             (2.6, 9, 70, 5.2),
                                             (0, 22, 470, 7),
                                             (0, 35.5, 770, 7))
                  for x in (-3, 3)]
        return 2.45 - 1.3*t*t*(3-2*t), lights
    return -.22, [(*_world(_CHANGHONG, (x, y, h)), watts, diameter)
                  for y, h, watts, diameter in ((-5, 10.3, 471, 7),
                                                 (3, 10.3, 521, 7),
                                                 (9.5, 9.25, 440, 5.8))
                  for x in (-3.2, 3.2)]
