"""Bocui Lake, the two rounded returns south of the activity-centre stair.

The three straights and all their tangent points come from the existing
sandstone surface. The course depth, joint spacing and edge finish are
inferred. Only film meshes use this profile. The plan stays unsplit for
plant setbacks and the web model.
"""
from itertools import pairwise
from math import dist, sqrt

from mathutils import Vector

CAP = 'yb_quay_cap'
BED = 'yb_quay_bed'


def _palette(b):
    from lookdev import Graph
    b.define(BED, '#655e50', .91)
    stone = b.define(CAP, '#ab9f89', .78)
    shader = next(n for n in stone.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if shader.inputs['Base Color'].is_linked:
        return
    g = Graph(stone.node_tree)
    geom = g.node('NewGeometry', -1450, 520, '岸墙压顶')
    xyz = geom.outputs['Position']
    tint = g.mix((.282, .244, .191, 1.), (.390, .335, .248, 1.),
                 geom.outputs['Random Per Island'], -860, 640)
    grain = g.noise(xyz, 36., 3.1, -1120, 140, '石粒')
    veins = g.noise(xyz, 3.4, 3., -1120, 450, '砂岩层理')
    fleck = g.mix(veins, grain, .58, -830, 290)
    tone = g.remap(fleck, .29, .72, .64, 1.26, -580, 460)
    g.set(shader.inputs['Base Color'], g.mix(tint, tone, 1., -310, 560, 'MULTIPLY'))
    g.set(shader.inputs['Normal'], g.bump(grain, .29, .007, -330, 130))


def _runs(item):
    """Find both edges by their remote ends. Skip the simplified arc chords."""
    ring = item['rings'][0]
    points = [tuple(p) for p in item['v']]
    remove = set()
    sides = []
    for start, end in (((-107.538, 62.026), (-50.608, 75.999)),
                       ((-50.797, 75.752), (-107.323, 61.802))):
        first, last = (ring.index(points.index(p)) for p in (start, end))
        ids = ring[first:last+1]
        remove.update(ids[1:-1])
        path = [Vector(points[i]) for i in ids]
        if start[0] > end[0]:
            path.reverse()
        sides.append([p for a, c in pairwise(path) if dist(a, c) > 4. for p in (a, c)])
    if any(len(side) != 6 for side in sides):
        raise ValueError('Expected three straight reaches on each side of the south bank')
    return list(zip(*sides)), remove


def _bend(a, p, q, d, t):
    """Cubic arc, with end derivatives parallel to the adjoining straights."""
    u, v = (p-a).normalized(), (d-q).normalized()
    arm = 2.*dist(p, q)/(3.*(1.+sqrt(.5+.5*u.dot(v))))
    s = 1.-t
    return p*s**3 + (p+arm*u)*(3*s*s*t) + (q-arm*v)*(3*s*t*t) + q*t**3


def _profile(outer, inner, top, bottom, joint, end=False):
    """From the lake face upwards, across the crown, then down to the lawn."""
    # Dimensions in metres on the 310 mm strip. A 16 mm recess beneath
    # the cap shelters the mortar bed and casts a narrow shadow.
    if end:
        # Match the full rectangular section of the original straight.
        half = [(0., top-bottom), (0., .130), (0., .119), (0., .110),
                (0., .099), (0., .080), (0., .012), (0., 0.), (.010, 0.)]
    else:
        half = [(0., top-bottom), (0., .130), (.016, .124), (.016, .106),
                (.011, .106), (joint, .101), (joint, .010+joint),
                (joint+.003, .003+joint), (joint+.010, joint)]
    section = half + [(.310-r, h) for r, h in reversed(half)]
    return [(*outer.lerp(inner, r/.310), top-h) for r, h in section]


def _return(b, near, far, top, bottom, reverse):
    """Stitch each subdivided edge to one intact edge of the old wall."""
    vertices = _profile(*near, top, bottom, 0., end=True)
    outer, inner = far
    n = len(vertices)
    vertices += [(*outer, bottom), (*outer, top), (*inner, top), (*inner, bottom)]
    faces = []
    for k, (start, end) in enumerate(pairwise((0, 7, 10, 17))):
        faces.append((n+k, n+k+1, end))
        faces.extend((n+k, j+1, j) for j in range(start, end))
    b.mesh(vertices, [f[::-1] for f in faces] if reverse else faces, 'sandstone')


def _stone(b, rows, material):
    """One stone between two recessed half joints. All courses share the arc."""
    n = len(rows[0])
    faces, mats = [], []
    for i, face_mat in enumerate(material):
        for j in range(n-1):
            k = n*i+j
            faces.append((k, k+1, k+n+1, k+n))
            edge = min(j, n-2-j)
            mats.append('sandstone' if edge < 2 else BED if edge == 2 else face_mat)
    b.mesh([p for row in rows for p in row], faces, 'sandstone')
    b.indices[-len(faces):] = [b.slots.setdefault(m, len(b.slots)) for m in mats]


def dress(item, b):
    """Replace only the selected top triangles and side faces in this output."""
    path, remove = _runs(item)
    _palette(b)
    top, bottom = item['z'], item['bottom']
    # Stop a few courses past each bend. The remainder of the two long
    # straights keeps its original rectangular section and exact end points.
    for i, j in ((0, 1), (-1, -2)):
        end = path[i]
        t = 4./dist(end[0], path[j][0])
        path[i] = tuple(a.lerp(c, t) for a, c in zip(path[j], end))
        _return(b, path[i], end, top, bottom, i == -1)

    for i, (start, end) in enumerate(pairwise(path)):
        curved = i % 2
        length = dist(start[0], end[0])
        count = max(1, round(length/.90))
        steps = (16 if b.lod == 0 else 10) if curved else 1

        def section(t, joint=0., terminal=False):
            if curved:
                pair = [_bend(*pts, t) for pts in zip(*path[i-1:i+3])]
            else:
                pair = [p.lerp(q, t) for p, q in zip(start, end)]
            return _profile(*pair, top, bottom, joint, terminal)

        for k in range(count):
            a, c = k/count, (k+1)/count
            first = i == 0 and k == 0
            last = i == len(path)-2 and k+1 == count
            # 9 mm mortar gap. The adjoining 5 mm arrises are cut on a bevel.
            rows = [section(a, .008, first)]
            if not first:
                rows += [section(a+.0045/length, .008), section(a+.0095/length)]
            rows.extend(section(a+(c-a)*j/steps) for j in range(1, steps))
            if not last:
                rows += [section(c-.0095/length), section(c-.0045/length, .008)]
            rows.append(section(c, .008, last))
            mats = [CAP]*(len(rows)-1)
            if not first:
                mats[0] = BED
            if not last:
                mats[-1] = BED
            _stone(b, rows, mats)

    keep = {old: new for new, old in enumerate(i for i in range(len(item['v'])) if i not in remove)}
    return dict(item, v=[item['v'][i] for i in keep],
                f=[[keep[i] for i in t] for t in item['f'] if remove.isdisjoint(t)],
                rings=[(keep[i], keep[j]) for ring in item['rings'] for i, j in pairwise(ring)
                       if i in keep and j in keep])
