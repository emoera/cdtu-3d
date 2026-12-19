"""Deterministic campus traffic. World metres, +X east, +Y north, +Z up.

There is only one routing / speed planner. Blender samples it directly. The
Web renderer reads the same per-lane clock, road coordinates and deployment
from glTF extras, adding driver response to the person exploring the campus.
The clock has identical first and last speeds and explicit stops at crossings.
"""
from pathlib import Path
import json
import math

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'data'
FORMAT = 1


def _norm(v):
    return np.linalg.norm(v, axis=-1)


def _position(polyline, arc, s):
    return np.column_stack([np.interp(np.mod(s, arc[-1]), arc, axis) for axis in polyline.T])


def _pace(s, vmax, accel, brake):
    # Closed-lane envelope, including the bend/stop straddling the join. The
    # squared speed satisfies v1² <= v0² + 2*a*ds. Carry one lap on each side.
    length = s[-1]
    extended = np.concatenate((s[:-1]-length, s[:-1], s[:-1]+length, [length*2]))
    high = np.r_[np.tile(vmax[:-1], 3), vmax[0]] ** 2
    high = np.minimum.accumulate(high - 2*accel*extended) + 2*accel*extended
    high = np.minimum.accumulate((high + 2*brake*extended)[::-1])[::-1] - 2*brake*extended
    v = np.sqrt(np.maximum(0.0, high[len(s)-1:2*len(s)-1]))
    v[-1] = v[0]
    return v


def plan(route):
    """Return a compact, monotone table of position and time, one lap only."""
    pts = np.asarray(route['points'], dtype=float)
    if pts.ndim != 2 or pts.shape[1] != 3 or len(pts) < 10 or not np.isfinite(pts).all():
        raise ValueError('Invalid geometry on ' + route['id'])
    pts = np.vstack((pts, pts[0]))
    lengths = _norm(np.diff(pts, axis=0))
    if min(lengths) < .0001 or max(lengths) > 15.1:
        raise ValueError('Bad point spacing on ' + route['id'])
    arc = np.r_[0.0, lengths.cumsum()]
    length = arc[-1]
    bike = route['kind'] == 'bike'
    limit = float(route['speed'])
    if not 0.5 <= limit <= 20 or not 0 < route['count'] <= 60:
        raise ValueError('Invalid fleet')
    stops = {float(o['s']): float(o['dwell']) for o in route['stops']}
    if not all(0 < x < length and .2 <= t <= 30 for x, t in stops.items()):
        raise ValueError('Invalid stop position or duration')
    # Keep all surveyed vertices for interpolation. Additional samples improve
    # anticipation of curves at road transitions. Never shortcut a tight bend.
    extra = np.linspace(0, length, math.ceil(length / 1.6) + 1)
    extra = extra[np.min(np.vstack([np.abs(extra - arc[i]) for i in (
        np.searchsorted(arc, extra), np.searchsorted(arc, extra)-1)]), axis=0) > .24]
    s = np.sort(np.r_[arc, extra])
    if stops:
        s = np.sort(np.r_[s[np.min([abs(s-point) for point in stops], axis=0) > .012], list(stops)])
    pos = _position(pts, arc, s)
    # Average heading over a virtual wheelbase. Prevent chattering at short
    # OSM segments. Sample curvature ahead and behind the centre of the body.
    half = .65 if bike else 1.15

    def heading(x):
        t = _position(pts, arc, x + half) - _position(pts, arc, x - half)
        return np.arctan2(t[:, 0], -t[:, 1])
    yaw = np.unwrap(heading(s))
    delta = heading(s + half) - heading(s - half)
    bend = np.arctan2(np.sin(delta), np.cos(delta)) / (2*half)
    # Smooth steering transitions through compound curves while enforcing
    # a conservative lateral-acceleration envelope at the entrance.
    k = np.array([np.interp((s + shift) % length, s, bend) for shift in (-.75, 0., .75)])
    curvature = k.mean(axis=0)
    lateral = 1.07 if bike else 1.46
    vmax = np.minimum(limit, np.sqrt(lateral / np.maximum(np.abs(k).max(axis=0), .00001)))
    accel, brake = (.84, 1.28) if bike else (1.24, 1.78)
    pause = np.zeros(len(s))
    for station, duration in stops.items():
        ix = np.searchsorted(s, station)
        vmax[ix] = 0
        pause[ix] = duration
    speed = _pace(s, vmax, accel, brake)
    speed[pause > 0] = 0.
    if np.any(speed[1:] + speed[:-1] < .001):
        raise ValueError('Stop points too close')
    times = np.r_[0., (2 * np.diff(s)/(speed[:-1]+speed[1:]) + pause[:-1]).cumsum()]
    # The two rows at each stop have equal stations. Exact integration on
    # either side makes braking distance independent of frame or tick rate.
    axle = _position(pts, arc, s + half) - _position(pts, arc, s - half)
    # The front points along -Y. A rising road needs a negative X rotation.
    slope = -np.arctan2(axle[:, 2], _norm(axle[:, :2]))
    fields = np.column_stack([s, times, speed, pos, yaw, curvature, slope])
    ix = np.flatnonzero(pause)
    leave = fields[ix].copy()
    leave[:, 1] += pause[ix]
    fields = np.insert(fields, ix+1, leave, axis=0)
    fields = np.round(fields, 6)
    if not np.all(np.diff(fields[:, 1]) > 0):
        raise ValueError('Non-increasing time base')
    return {
        'id': route['id'], 'name': route['name'], 'kind': route['kind'],
        'count': route['count'], 'cruise': limit, 'table': fields.tolist(),
    }


def sample(route, seconds):
    """Sample scalar or vector time. Angles and odometry unwrap over the seam."""
    a = np.asarray(route['table'])
    t = np.atleast_1d(seconds)
    laps, phase = np.divmod(t, a[-1, 1])
    i = np.searchsorted(a[:, 1], phase, side='right').clip(1, len(a)-1) - 1
    p, q = a[i], a[i+1]
    dt = phase - p[:, 1]
    accel = (q[:, 2] - p[:, 2]) / (q[:, 1] - p[:, 1])
    speed = p[:, 2] + accel*dt
    distance = dt * (speed + p[:, 2]) * .5
    mix = (distance / np.maximum(q[:, 0] - p[:, 0], 1.e-8)).clip(0, 1)
    pose = p[:, 3:] + mix[:, None]*(q[:, 3:] - p[:, 3:])
    pose[:, 3] += laps * (a[-1, 6] - a[0, 6])
    return dict(xyz=pose[:, :3], yaw=pose[:, 3], bend=pose[:, 4],
                slope=pose[:, 5] if pose.shape[1]>5 else np.zeros(len(pose)),
                s=p[:, 0]+distance+laps*a[-1, 0], speed=speed, accel=accel)


def phases(route):
    """Non-uniform spacing in time preserves safe headway even near stops."""
    a = route['table']
    lap = a[-1][1]
    count = route['count']
    stops = [p[1] for p in a if p[2] == 0]
    # The first vehicle approaches a visible crossing when the visitor arrives.
    offset = (stops[0] if stops else .31*lap) - (4.1 if route['kind'] == 'car' else 3.4)
    phase = [float((offset + (i + .142*math.sin(i*2.31))*lap/count) % lap) for i in range(count)]
    return [round(p, 6) for p in phase]


def network(campus):
    files = [DATA / campus / 'mobility.json']
    if campus == 'yibin' and (DATA / campus / 'town-mobility.json').exists():
        files.append(DATA / campus / 'town-mobility.json')
    result = []
    for f in files:
        data = json.loads(f.read_text(encoding='utf8'))
        assert data['campus'] == campus
        for route in data['routes']:
            lane = plan(route)
            lane['phases'] = phases(lane)
            result.append(lane)
    if len({r['id'] for r in result}) != len(result):
        raise ValueError('Route IDs must be unique')
    return dict(version=FORMAT, campus=campus, lanes=result)
