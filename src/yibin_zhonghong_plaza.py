"""Finish the inner corner of Zhonghong Hall, in metres.

The December 2026 wide view in issue #4 looks across uninterrupted granite
towards the wall. Fitting the name, the two ends of the wall and the lines
of the storeys gives an approximate eye (5.73, 34.56, 1.65) in the lake
wing frame above the pavement, heading 20.2 degrees from -Y towards +X,
pitch +4.1, roll -9.65, 24 mm on a 36 mm wide sensor. The projected right
edge on the ground runs approximately along x = .32*y - 5.5. Leave a small
margin for the kerb and low planting. The other side of the grove and the
other four islands retain the aerial trace. The photograph does not resolve
the hidden lawn boundary, the tree species or individual dimensions.
"""

from math import atan2, cos, dist, hypot, radians, sin, tan, tau
from random import Random

import yibin_zhonghong as hall


def _normal(a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = hypot(dx, dy)
    return dy/length, -dx/length


def _offset(point, normal, width=.19):
    return point[0]+width*normal[0], point[1]+width*normal[1]


def _edge(y):
    return .32*y - 6.35


def _intersection(a, b):
    """Where the revised side meets a straight length of the old kerb."""
    x, y = a
    dx, dy = b[0]-x, b[1]-y
    t = (_edge(y)-x)/(dx-.32*dy)
    return x+t*dx, y+t*dy


def _arc(a, corner, b, chords, radius=1.35):
    """Round back to the old straights with the original grove radius."""
    n, m = _normal(a, corner), _normal(corner, b)
    start, stop = atan2(n[1], n[0]), atan2(m[1], m[0])
    run = radius*tan((stop-start)*.5)
    centre = _offset(_offset(corner, (n[1], -n[0]), run), n, -radius)
    for i in range(chords+1):
        angle = start+(stop-start)*i/chords
        yield _offset(centre, (cos(angle), sin(angle)), radius)


def _grove(walk, rim, pose):
    """Move the 13 common vertices and their 190 mm edging in place.

    The walk has already been joined to University Road. Vertex numbers,
    ring order and starting vertices vary. Select the two returns by their
    unchanged end positions. Keep the original triangles and side walls.
    """
    start = (-45.42, -.081)
    index = next(i for i, p in enumerate(walk['v']) if tuple(p) == start)
    ring, = (r[:-1] for r in walk['rings'] if index in r)
    i = ring.index(index)
    old = [tuple(walk['v'][j]) for j in (ring[i:]+ring[:i])[:15]]
    if (old[5], old[6], old[-1]) != ((-60.825, 9.874), (-72.218, -2.174), (-62.255, -8.273)):
        raise ValueError('Check the two corner returns of the Zhonghong grove')
    a, p, q, b = [hall._local(pose, *old[i]) for i in (0, 1, -2, -1)]
    u, v = _intersection(a, p), _intersection(q, b)
    arc = [*_arc(a, u, v, 4), *_arc(u, v, b, 7)]
    new = [old[0], *(hall._world(pose, *p) for p in arc), old[-1]]
    moved = dict(zip(old[1:-1], new[1:-1], strict=True))
    # Each chord has its own outside corner at the round join. Follow both
    # of them to preserve the width all the way around the bend.
    for j in range(1, len(old)-1):
        for k in (j-1, j):
            target = _offset(old[j], _normal(old[k], old[k+1]))
            outer, = (tuple(p) for p in rim['v'] if dist(p, target) < .004)
            moved[outer] = _offset(new[j], _normal(new[k], new[k+1]))
    for layer in (walk, rim):
        for i, p in enumerate(layer['v']):
            if tuple(p) in moved:
                layer['v'][i] = moved[tuple(p)]


def _move_rows(rows, pose, z):
    """Keep row order, species and seeds. Replant only the displaced strip."""
    # The three old camphors retain room for their crowns on the lawn side.
    # Keep the original order of the racks and every occupied slot.
    for row in rows:
        kind, x, y = row[:3]
        if hypot(x-pose[0], y-pose[1]) > 42:
            continue
        u, v = hall._local(pose, x, y)
        if -1 < u < 10 and 14 < v < 31 and u > _edge(v):
            if kind == 'camphor':
                u, v = (-3.22, 16.8) if v < 19 else (-5.4, 21.35) if v < 25 else (-3.9, 25.1)
            elif kind == 'topiary':
                u, v = -1.4, 23.4
            elif kind == 'shrub':
                # Retain the irregular paired groups and their gaps.
                depth = min(8.5, 4.6+.43*(v-15))-u
                v = 14.2+.9*(v-15)
                u = _edge(v)-1.15-.69*depth
            else:
                continue
        elif 19 < u < 21 and 9 < v < 32:
            if kind in ('rack', 'bike', 'scooter'):
                # The original stands cross the new north bed and the B
                # doors. The walk on the far side has a free 12 m stretch.
                u, v = u-32.2, v-6.8
            elif kind in ('notice', 'bin'):
                # Move the board out of the passage, facing the same walk.
                u, v = (-6.25, 27.1) if kind == 'notice' else (-9.6, 25.5)
                row[4] = (pose[2]-144.75) % 360
            else:
                continue
            row[3] = z
        else:
            continue
        row[1:3] = hall._world(pose, u, v)


def prepare(plan):
    """After outskirts.prepare, before the surface and plant samplers."""
    pose = hall._frame(plan)
    if not pose or plan.get('_zhonghong_plaza'):
        return
    layers = {s['label']: s for s in plan['surfaces']}
    walk = layers['石材广场及步道']
    _grove(walk, layers['仲弘楼 · 种植池压边石'], pose)
    _move_rows(plan['props'], pose, walk['z'])
    plan['_zhonghong_plaza'] = True


def _cap(b, x, y, z, length, width, along, depth):
    """Segmented stone cover with a small arris on the exposed edge."""
    count = 1 if b.lod == 2 else max(1, round(length/1.02))
    pitch = length/count
    for j in range(count):
        t = (j+.5)*pitch-length*.5
        u, v = (x+t, y) if along else (x, y+t)
        dx, dy = (pitch-.005, width) if along else (width, pitch-.005)
        if b.lod == 2:
            b.box((u, v, z+depth/2), (dx, dy, depth), 'zh_cap')
            continue
        points = [(u+i*(.5*dx-d), v+k*(.5*dy-d), z+h)
                  for d, h in ((0., 0.), (0., depth-.006), (.006, depth))
                  for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces = [(0, 3, 2, 1), (8, 9, 10, 11)]
        for i in range(8):
            k = i-3 if i % 4 == 3 else i+1
            faces.append((i, k, k+4, i+4))
        b.mesh(points, faces, 'zh_cap')


def _stone(b):
    for x, y, length, width, h, along in hall.BLOCKS:
        _cap(b, x, y, h-.005, length+.036, width+.036, along, .073)
    for x0, x1, y0, y1, h in hall.BEDS:
        for y in (y0+.09, y1-.09):
            _cap(b, (x0+x1)*.5, y, h-.008, x1-x0+.03, .21, True, .041)
        for x in (x0+.09, x1-.09):
            _cap(b, x, (y0+y1)*.5, h-.008, y1-y0-.394, .21, False, .041)


def _tree(b):
    """A small deciduous clump in the December views, with a low whitewash."""
    from mathutils import Vector

    x0, x1, y0, y1, z = hall.BEDS[1]
    cx, cy = (x0+x1)/2, (y0+y1)/2
    u = Random(1280204331).uniform
    twig = Random(1215).uniform

    def offset(a, radius, rise):
        return Vector((radius*cos(a), radius*sin(a), rise))

    for j in range(6):
        a = j*tau/6+u(-.38, .38)
        rise, reach = u(2.63, 3.28), u(.48, 1.17)
        root = Vector((cx, cy, z))+offset(a, u(.13, .43), 0.)
        stem = [root]
        n = 4 if b.lod == 2 else 7
        radius = u(.034, .061)
        for k, t in enumerate((.24, .39, .56, .73, .88, 1.)):
            p = root+offset(a+u(-.16, .16), reach*t**1.35, rise*t)
            r = radius*(1-.94*t)
            b.rod(stem[-1], p, radius if not k else prev*1.035,
                  'zh_bark' if k else 'zh_limewash', n, r)
            prev = r
            stem.append(p)
        for k in range(6):
            angle = a+k*2.4+u(-.36, .36)
            p = stem[2+k % 4]
            length = u(.3, .73)
            off = p+offset(angle, length, min(u(.59, 1.31), z+3.32-p.z))
            elbow = p.lerp(off, .43)+offset(angle+tau/4, u(-.16, .16), -.07)
            if b.lod < 2 or k < 3:
                b.rod(p, elbow, .018, 'zh_bark', 4, .012)
                b.rod(elbow, off, .012, 'zh_bark', 4, .003)
            if b.lod == 2:
                continue
            for m in range(7):
                heading = angle+m*2.4
                q = elbow.lerp(off, (m+1)/7)
                end = q+offset(heading, twig(.08, .32), twig(.11, .31))
                b.rod(q, end, .006, 'zh_bark', 3, .002)
                for side in (-1, 1):
                    tip = end+offset(heading+side*.85, twig(.04, .12), twig(.03, .16))
                    b.rod(q.lerp(end, twig(.58, .96)), tip, .002, 'zh_bark', 3, .0008)


def _clips(parent, col):
    """Linked small-leaved shoots between the darker nursery sprays."""
    import bpy
    from yibin_parterre import _stock
    from yibin_sward import _Clip

    rng = Random(1744)

    def place(mesh, x, y, h, angle, scale):
        obj = bpy.data.objects.new('仲弘楼 · 修剪绿篱', mesh)
        col.objects.link(obj)
        obj.parent = parent
        obj.location = (x, y, h)
        obj.rotation_euler.z = angle
        obj.scale = scale

    # Yellow-green upper leaves against the wall and along the B wing.
    for i in (0, 2, 3):
        x0, x1, y0, y1, h = hall.BEDS[i]
        length = (x1-x0 if i == 0 else y1-y0)-.64
        count = round(length/.238)
        for j in range(count):
            for side in (-1, 1):
                offset = .32+length*(j+.5+rng.uniform(-.16, .16))/count
                spread = side*.149+rng.uniform(-.024, .024)
                x, y = ((x0+offset, y1-.54+spread) if i == 0 else
                        ((x0+x1)*.5+spread, y0+offset))
                v = rng.randrange(9)
                name = f'悦彬楼 · 金叶矮篱 {v+1}'
                mesh = bpy.data.meshes.get(name) or _Clip(607+v).mesh(name, 'hedge')
                place(mesh, x, y, h, rng.random()*tau, (1.14, 1.18, rng.uniform(1., 1.13)))

    # The island around the winter tree has a deeper green, flat top.
    x0, x1, y0, y1, h = hall.BEDS[1]
    for i in range(2):
        for j in range(4):
            x, y = x0+.22+(i+.5)*(x1-x0-.44)/2, y0+.22+(j+.5)*(y1-y0-.44)/4
            place(_stock('hedge', i*4+j), x, y, h, tau*.5*((i+j) % 2), (.92, 1.09, 2.16))


def build(plan, col, lod):
    """Install granite caps, the leafless clump and the two slender lights."""
    from campuskit import Kit
    pose = hall._frame(plan)
    if not pose:
        return
    b = Kit('仲弘楼 · 广场石座与花池', col, lod=lod, uv=lod < 2)
    b.define('zh_cap', '#908f8f', .66)
    b.define('zh_bark', '#735445', .88)
    b.define('zh_limewash', '#ded9cf', .88)
    _stone(b)
    _tree(b)
    for x in (3.75, 15.92):
        b.box((x, 10., 1.77), (.18, .18, 3.08), 'frame')
        b.box((x, 10., 2.11), (.123, .187, 2.19), 'white')
    obj = b.flush()
    z = next(s['z'] for s in plan['surfaces'] if s['label'] == '石材广场及步道')
    obj.location = (*pose[:2], z)
    obj.rotation_euler.z = radians(pose[2])
    if lod < 2:
        _clips(obj, col)
    return obj
