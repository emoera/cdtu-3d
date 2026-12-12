"""Set the inferred low shrubs at the ends of the gate apron in turf.

Y21 shows the planting to either side of a clear paved entrance. These are
the ends of two procedural rows, not surveyed tree or building positions.
The coordinates below are metres in the campus frame.
"""
from math import cos, radians, sin

from yibin_rootbeds import DOWN, _ground


# Existing centres -> staggered groups just inside the flanking lawns.
# At (-38.6, -266.77) the centre clears the stone by 10 cm but three of
# the sixteen basal stems still enter its side.
ENDS = {
    (-35.0, -267.46): (-39.87, -263.92),
    (-38.6, -266.77): (-39.98, -266.67),
    (35.0, -264.50): (44.21, -262.23),
    (38.6, -265.76): (43.94, -266.78),
    (42.2, -264.33): (46.67, -267.12),
}


def seat(plan):
    """Preserve row order, species, size, orientation and the seed sequence."""
    ox, oy = plan['origin']
    angle = radians(plan['yaw'])
    c, s = cos(angle), sin(angle)
    ground, tops, edge = _ground(plan)
    count = 0
    for row in plan['props']:
        if row[0] != 'shrub':
            continue
        x, y, z = row[1:4]
        dx, dy = x - ox, y - oy
        u, w = c*dx + s*dy, c*dy - s*dx
        dst = ENDS.get((round(u, 2), round(w, 2)))
        if dst is None:
            continue
        # Check both the centre and the inner stems against the built apron.
        offset = .17 if u < 0 else -.17
        for d in (0., offset):
            hit, _, face, _ = ground.ray_cast((x + c*d, y + s*d, 1.), DOWN)
            if face is not None and tops[face]['mat'] == 'paving' and hit.z > z:
                break
        else:
            continue
        u, w = dst
        a, b = ox + c*u - s*w, oy + s*u + c*w
        hit, _, face, _ = ground.ray_cast((a, b, 1.), DOWN)
        if (face is None or tops[face]['mat'] != 'grass'
                or edge.find_nearest((a, b, 0.))[3] < row[5]):
            raise ValueError(f'Insufficient turf for gate shrub at {dst}')
        row[1:4] = a, b, hit.z - .012
        count += 1
    return count
