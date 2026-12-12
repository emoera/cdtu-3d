"""Y48 forecourt grove and the short parking row beside workshop S08.

Match the aerial to the existing roads. Positions of the cars, paint and
individual trees are estimates. The original circulation axes stay fixed.
"""
from itertools import pairwise
from math import atan2, cos, degrees, dist, radians, sin

from yibin_junctions import rebuild
from yibin_training_site import ORIGIN, YAW, world

# Endpoints on the south-east edge of 1240078039 in the assembled mesh.
# s follows the street towards the bend. t increases away from the road.
A, B = (-230.541, -202.338), (-308.583, -281.884)
ANGLE = atan2(B[1]-A[1], B[0]-A[0])
C, S = cos(ANGLE), sin(ANGLE)
MID = 65.8
PITCH = 2.76
HALF = 4.5*PITCH + 1.
RAMP, DEPTH = 1.1, 5.6
BACK = RAMP + DEPTH


def _row(s, t):
    return A[0]+(s+MID)*C-t*S, A[1]+(s+MID)*S+t*C


def _cad(x, y):
    a = radians(YAW)
    x, y = x-ORIGIN[0], y-ORIGIN[1]
    return x*cos(a)+y*sin(a), y*cos(a)-x*sin(a)


def _triangles(surface):
    return [tuple(tuple(surface['v'][i]) for i in f) for f in surface['f']]


def _ribbon(triangles, sections):
    for (a, b), (c, d) in pairwise(sections):
        triangles.extend(((a, c, b), (b, c, d)))


def _recess(faces, ends, sections):
    """Replace just the two long triangles between the end sections."""
    corners = set(ends[0]+ends[1])
    old = [tri for tri in faces if corners.issuperset(tri)]
    if len(old) != 2:
        raise ValueError('Check the sidewalk beside S08')
    for tri in old:
        faces.remove(tri)
    for strip in sections:
        _ribbon(faces, strip)


def _sidewalk(walk, kerb):
    # Keep the through walk behind the cars, tapering out at both ends.
    # Another metre along the back takes the existing bench and lamp.
    start = (A, (-229.394, -204.525))
    end = (B, (-306.905, -283.529))

    def section(s, width):
        return _row(s, 0.), _row(s, width)

    def shoulder(sign):
        return [section(sign*(HALF+extra), width)
                for extra, width in ((11., 2.35), (9., 2.76), (4., 9.35), (2., 10.05))]

    def opening(s):
        return _row(s, 0.), _row(s, BACK), _row(s, 10.05)

    a, b, c = opening(-HALF)
    d, e, f = opening(HALF)
    left, right = shoulder(-1), shoulder(1)[::-1]
    _recess(walk, (start, end), [[start, *left, (a, b)], [(b, c), (e, f)],
                                  [(d, e), *right, end]])
    # Split the last cross-section where it meets the rear walk.
    walk.extend(((left[-1][1], b, c), (f, e, right[0][1])))
    # Interrupt both the front and back of the kerb, with solid end faces.
    start = (A, (-230.461, -202.528))
    end = (B, (-308.447, -282.016))
    _recess(kerb, (start, end), [[start, section(-HALF, .19)], [section(HALF, .19), end]])


def _forecourt(walk):
    # The former twelve-bay slab grazed P04 at its last corner. Retain
    # the two vertices shared with the path and turn the blind end back
    # through the grove to the existing footway beside 1240078037.
    def retired(p):
        x, y = _cad(*p)
        return (69.5 < x < 76.7 and -65.15 < y < -31 and p != (-255.171, -106.069)
                or 80 < x < 84 and -56.45 < y < -20)
    count = len(walk)
    walk[:] = [tri for tri in walk if not any(map(retired, tri))]
    if count-len(walk) != 19:
        raise ValueError('Check the paving at the former Y48 bays and P04')
    a, b = (-230.893, -190.159), (-124.3, -101.814)
    adjacent, = (tri for tri in walk if a in tri and b in tri)
    walk.remove(adjacent)
    tip, = set(adjacent) - {a, b}

    def join(s):
        return tuple(x+s*(y-x)/dist(a, b) for x, y in zip(a, b))

    left, right = join(44.85), join(42.45)
    walk.extend(((tip, b, left), (tip, left, right), (tip, right, a)))
    sections = [((-263.595, -106.677), (-262.191, -109.227))]
    nodes = [(80.186,-56.317), (80.86,-52.3), (77.,-46.), (68.,-38.),
             (57.,-33.9), (43.,-33.1), (31.,-34.2), (18.,-38.3),
             (8.,-46.9), (2.,-56.7), (-1.3,-62.7), (-4.693,-63.679)]
    # Catmull-Rom interpolation, with normals from the analytic tangent.
    # Guide the two end tangents into the fixed cuts. Ease the 2.90 m
    # existing walk down to 2.40 m through the first bend.
    pts = [(78.34,-60.85), *nodes, (-8.1,-62.01)]
    for i in range(1, len(nodes)):
        for j in range(0 if i > 1 else 1, 6):
            t = j/6
            def component(p, q, r, s):
                u, v, w = r-p, 2*p-5*q+4*r-s, 3*q-p-3*r+s
                return q+.5*t*(u+t*(v+t*w)), .5*(u+t*(2*v+3*t*w))
            (x, dx), (y, dy) = [component(*axis) for axis in zip(*pts[i-1:i+3])]
            half = 1.2 + .255*max(0., 1-(i-1+t)/2)
            width = half/(dx*dx+dy*dy)**.5
            sections.append((world(x+dy*width,y-dx*width), world(x-dy*width,y+dx*width)))
    sections.append((right, left))
    _ribbon(walk, sections)


def _parking(plan, road, walk):
    # The pad and the walk share a height. Lower its first edge 60 mm
    # to meet the unchanged asphalt. No wall across the ramp or footway.
    slab = dict(label='实训车间 · 路侧停车带', mat='concrete', z=walk['z'], bottom=None)
    triangles = []
    _ribbon(triangles, [(_row(-HALF,t), _row(HALF,t)) for t in (BACK, RAMP, 0.)])
    rebuild(slab, triangles)
    slab['rings'] = []
    slab['levels'] = {i:road['z'] for i,p in enumerate(slab['v'])
                      if p in (_row(-HALF,0.), _row(HALF,0.))}
    plan['surfaces'].append(slab)

    def old_stripe(m):
        x, y = _cad(*m[:2])
        return 69 < x < 77 and -66 < y < -32 and m[5:] == ['roadpaint', .142]
    marks = [m for m in plan['markings'] if not old_stripe(m)]
    if len(plan['markings'])-len(marks) != 36:
        raise ValueError('Check the superseded Y48 parking marks')
    yaw = degrees(ANGLE) % 360
    for i in range(10):
        marks.append([*_row((i-4.5)*PITCH, RAMP+DEPTH/2), .09, 5.36,
                      yaw, 'roadpaint', slab['z']+.003])
    plan['markings'] = marks
    cars = []
    for row in plan['props']:
        kind, x, y, z = row[:4]
        if kind == 'car' and z >= .13:
            u, v = _cad(x, y)
            if 69 < u < 77 and -66 < v < -32:
                cars.append(row)
        s = (x-A[0])*C+(y-A[1])*S-MID
        t = (y-A[1])*C-(x-A[0])*S
        if abs(s) < 24 and 0 < t < 4:
            if kind in ('sapling','ginkgo','camphor'):
                row[1:3] = _row(s, 11.65 if abs(s)<17 else 9.8 if abs(s)<21 else 4.95)
            elif kind in ('lamp','bench','bin'):
                row[1:3] = _row(s, 9.51)
    for car, bay, turn in zip(cars, (-4,-2,2,4), (-.73,179.2,.8,-.46), strict=True):
        car[1:5] = [*_row(bay*PITCH,RAMP+DEPTH/2), slab['z'], (yaw+turn)%360]


def apply(plan):
    if plan.get('_training_parking'):
        return
    layers = {s['label']:s for s in plan['surfaces']}
    paving, rim = layers['石材广场及步道'], layers['路缘石']
    walk, kerb = _triangles(paving), _triangles(rim)
    _forecourt(walk)
    _sidewalk(walk, kerb)
    rebuild(paving, walk)
    rebuild(rim, kerb)
    _parking(plan, layers['车行路'], paving)
    # Append to preserve the ordinals of every existing plant and vehicle.
    for i, (x,y,size) in enumerate([
            (6,-30,.95), (13,-26,1.07), (20,-30,.9), (27,-24,.88),
            (35,-26,1.07), (45,-23,1.03), (53,-25,.91), (61,-22,.93),
            (68,-29,1.1), (74,-22,.85), (79,-31,1.14), (83,-23,.87),
            (87,-37,.99), (93,-28,1.11), (95,-34,.84), (74,-36,.95)]):
        plan['props'].append(['ginkgo' if i%4==2 else 'camphor', *world(x,y), 0.,
                              137*i%360, size, 1, i%2])
    plan['_training_parking'] = True
