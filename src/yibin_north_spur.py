"""Northern street end, in Yibin survey metres, for the two offline builds.

OSM 1237724621/2 meet 1574360284 at 12407592409. The unpaved link
meets concrete 1493016113 at 13681214663. World Imagery z18 shows a
transverse stop and light access track on the playing-field side. Section
widths, bends between nodes, disturbed soil and the low barrier are inferred.
Road nodes © OpenStreetMap contributors, ODbL 1.0. See docs/yibin/outskirts.md.
"""
from itertools import pairwise
from math import cos, dist, pi, radians, sin

import numpy as np

# Local u points up the street, v towards the track. Keep the municipal
# pavement inside its previous 4 m end radius along the street axis.
NODE = (-93.396306, 369.927773)
ANGLE = radians(140)
FACE = .42
GAP = (-2.35, 3.05)


def _point(u, v):
    c, s = cos(ANGLE), sin(ANGLE)
    return NODE[0] + c*u - s*v, NODE[1] + s*u + c*v


def _side(sign):
    """Shared front, 190 mm kerb and walk perimeter. Retain all seam vertices."""
    if sign > 0:
        yield (-81.382, 352.844), (-81.505, 352.698), (-82.892, 351.044)
        edge, stop = 5.32, GAP[1]
    else:
        yield (-31.957, 342.063), (-31.884, 342.239), (-31.061, 344.237)
        edge, stop = -9.92, GAP[0]
        # Smooth the change of direction around the old outside corner.
        # Keep the same incoming edge beyond the first tangent point.
        a = np.array((-31.957, 342.063))
        b = np.array((-59.351, 354.595))
        c = np.array(_point(FACE-1.73, edge))
        enter = b + .3*(a-b)
        leave = b + .26*(c-b)
        for t in np.linspace(0., 1., 13):
            centre = (1-t)**2*enter + 2*t*(1-t)*b + t*t*leave
            tangent = (1-t)*(b-enter) + t*(leave-b)
            outward = tangent[::-1]*(1., -1.) / np.linalg.norm(tangent)
            yield tuple(tuple(centre + r*outward) for r in (0., .19, 2.35))
    offsets = (0., .19, 2.35)
    radius = 1.73
    for i in range(9):
        angle = pi*i/16
        yield tuple(_point(FACE-radius+(radius+r)*sin(angle),
                           edge+sign*((radius+r)*cos(angle)-radius)) for r in offsets)
    yield tuple(_point(FACE+r, stop) for r in offsets)


def reshape(plan):
    """Replace the overlapping semicircular caps, before meshing the plan."""
    from yibin_junctions import rebuild

    if plan.get('_north_stop'):
        return
    layers = {s['label']: s for s in plan['surfaces']}

    def cut(label, count):
        surface = layers[label]
        points = surface['v']
        old = {i for i, p in enumerate(points) if dist(p, NODE) < 7. or
               dist(p, (-59.351, 354.595)) < 2.49}
        keep = [[points[i] for i in tri] for tri in surface['f'] if old.isdisjoint(tri)]
        if len(surface['f']) - len(keep) != count:
            raise ValueError('Check north street seams on ' + label)
        return keep

    road = cut('车行路', 15)
    walk = cut('石材广场及步道', 35)
    rim = cut('路缘石', 29)
    front = []
    for sign in (-1, 1):
        rows = list(_side(sign))
        front.extend(row[0] for row in rows[::-sign])
        for (a, b, c), (d, e, f) in pairwise(rows):
            for face, layer in (((a, d, e), rim), ((a, e, b), rim),
                                ((a, d, f), walk), ((a, f, c), walk)):
                layer.append(face[::sign])
    front.extend(((-66.055, 341.564), (-65.479, 341.213)))
    hub = _point(-24., -2.)
    road.extend((hub, a, b) for a, b in pairwise(front + front[:1]))
    for label, triangles in (('车行路', road), ('石材广场及步道', walk), ('路缘石', rim)):
        rebuild(layers[label], triangles)

    # The last two pairs of dashes converged into the unpaved opening.
    plan['markings'] = [p.copy() for p in plan['markings'] if not (
        p[5] == 'roadpaint' and p[2] == 3.3 and dist(p[:2], NODE) < 14.)]
    for p in plan['markings']:
        if p[5] == 'roadpaint' and p[2] == 3.3 and p[4] > 140. and dist(p[:2], NODE) < 30.:
            u = (p[0]-NODE[0])*cos(ANGLE) + (p[1]-NODE[1])*sin(ANGLE)
            p[:2] = _point(u, -6.03)
            p[4] = 140.
    # Keep the two lamp feet on the adjusted sidewalks and roots in soil.
    moves = {
        (-86.667, 371.16): (-4.36, -11.05),
        (-94.355, 363.154): (-3.62, 6.43),
        (-95.686, 361.768): (-3.49, 10.18),
        (-89.485, 356.17): (-11.84, 9.25),
        (-82.437, 371.895): (-9.35, -14.1),
    }
    for row in plan['props']:
        target = moves.get(tuple(row[1:3]))
        if target:
            row[1:3] = _point(*target)
            if row[0] == 'lamp':
                row[3] = .134
    plan['_north_stop'] = True


def centreline():
    """Restore the four omitted legs of 1493016113 to the existing hillside.

    OSM nodes 13681214663 down to 13681214660, the 32 m setback cut and
    two more nodes along the original line. The first few metres beyond
    the cut would still be buried under the 59 m municipal lawn.
    """
    from yibin_outskirts import _model

    hill = next(p for p in _model()['paths'] if p[0] == [-326.12, 249.21])
    # Cubic handles in metres. The intermediate point on the unpaved
    # section and curve tangents are estimates from the overhead view.
    nodes = np.array([
        _point(FACE, .35), _point(3.25, .35), (-112.4, 387.59),
        (-156.616466, 403.566287), (-181.063966, 366.725735),
        (-228.045883, 329.519908), (-290.038849, 257.346815),
        hill[0], hill[9], hill[16],
    ])
    legs = np.diff(nodes, axis=0)
    tangents = legs / np.linalg.norm(legs, axis=1)[:, None]
    direction = np.vstack((tangents[0], tangents[1:] + tangents[:-1], tangents[-1]))
    direction[:2] = tangents[0]
    direction[3] = (-1., -.29)
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    reach = np.array([7., 7., 7., 8.2, 9., 13., 8., 8., 4., 5.])
    samples = []
    for i, (a, d) in enumerate(pairwise(nodes)):
        n = round(dist(a, d)/.45)
        b = a + direction[i]*min(dist(a, d)/3, reach[i])
        c = d - direction[i+1]*min(dist(a, d)/3, reach[i+1])
        t = np.arange(n)[:, None]/n
        samples.extend(a*(1-t)**3 + 3*b*t*(1-t)**2 + 3*c*t*t*(1-t) + d*t**3)
    return np.array([*samples, nodes[-1]]), nodes[3]


def meet_trail(x, y, depth):
    """Keep the old grassy lip under the slab up to its buried end."""
    # Only the shared first 16 segments, fading over the last 3.5 metres.
    join = (x > -373.) & (x < -323.) & (y > 241.) & (y < 252.)
    rise = np.clip((-x[join]-369.5)/3.5, 0., 1.)
    depth[join] = np.minimum(depth[join], .039 + .31*rise)


def _materials(b):
    from lookdev import Graph

    for name, colour in (('trail_gravel', '#ae9c80'), ('trail_rut', '#9b886b'),
                         ('trail_clay', '#926d50'), ('trail_slab', '#888579')):
        m = b.define(name, colour, .86)
        g = Graph(m.node_tree)
        p = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        xyz = g.node('NewGeometry', -1510, 65).outputs['Position']
        weather = g.noise(xyz, .29, 4., -1205, 145, '路肩土色')
        grit = g.noise(xyz, 8.4, 3.6, -1205, -150, '砂石')
        wear = g.op('MULTIPLY', g.remap(weather, .25, .72, .5, 1.37, -943, 163),
                    g.remap(grit, .35, .72, .66, 1.35, -943, -60), -695, 87)
        g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, wear, .9, -402, 184, 'MULTIPLY'))
        g.set(p.inputs['Normal'], g.bump(grit, .33, .012, -398, -77))


def _track(b, ground, props):
    path, joint = centreline()
    step = np.gradient(path, axis=0)
    normal = step[:, ::-1] * (-1., 1.) / np.linalg.norm(step, axis=1)[:, None]
    length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    seam = length[np.argmin(np.linalg.norm(path-joint, axis=1))]
    # Preserve all seeded tree variants and their order. Move only stems
    # too close to the restored path, before creating the root beds.
    for row in props:
        if row[0] not in ('sapling', 'ginkgo', 'camphor', 'shrub'):
            continue
        x, y = row[1:3]
        if not (-380 < x < -92 and 230 < y < 413):
            continue
        delta = (x, y) - path
        d = np.linalg.norm(delta, axis=1)
        j = d.argmin()
        if d[j] < 4.8:
            offset = 5.9 if delta[j]@normal[j] > 0 else -5.9
            row[1:3] = (path[j]+offset*normal[j]).tolist()

    last = None
    for (x, y), (nx, ny), t in zip(path, normal, length):
        dirt = t <= seam
        fade = min(1., max(0., (t-3.)/5.))
        half = 2.70 + fade*((2.06 + .12*sin(.51*t) + .08*sin(.86*t)
                             if dirt else 1.66) - 2.70)
        # Lower the last cross sections into the existing GLO-30 trail.
        end = max(0., 1.-(length[-1]-t)/4.)
        row = []
        for j, r in enumerate((-half-.55, -half, -1.12, -.55, 0., .55, 1.12, half, half+.55)):
            a, h = x+nx*r, y+ny*r
            base = ground(a, h)
            if j in (0, 8):
                z = min(-.1, base-.08)
            else:
                z = max(0., base+.025) + .074 - .022*fade
                z += fade*(.009*sin(t*.75) - .014*(j in (2, 3, 5, 6)) if dirt else .003*sin(t))
                z -= .018*fade*(j in (1, 7))
                z -= end*.28
            row.append((a, h, z))
        if last:
            for j in range(8):
                if j in (0, 7):
                    mat = 'yo_trackearth'
                elif dirt:
                    mat = 'trail_rut' if j in (2, 5) else 'trail_gravel'
                else:
                    mat = 'trail_slab'
                b.face([last[j], row[j], row[j+1], last[j+1]], mat)
        last = row


def build(b, ground, plant, props):
    _materials(b)
    _track(b, ground, props)
    # The short dark crossbar is visible from overhead. Height and
    # construction of this possible site enclosure are illustrative.
    for i in range(4):
        v = -7.77 + 1.51*i
        b.box((*_point(.93, v), .32), (.44, 1.49, .51), 'concrete', ANGLE)
        b.box((*_point(.93, v), 1.18), (.115, 1.45, 1.3), 'yo_sky', ANGLE)
        b.box((*_point(.93, v-.74), 1.04), (.13, .075, 1.84), 'steel', ANGLE)
    b.box((*_point(.93, -5.51), 1.85), (.16, 6.11, .085), 'yo_alloy', ANGLE)
    # Bare ground north of the end. Uneven edges return into the lawn.
    last = None
    for i in range(65):
        theta = pi*i/32
        variation = .94 + .10*cos(5*theta) + .08*sin(9*theta) + .047*cos(23*theta)
        row = []
        for r, z in ((.54, .061), (.85, .039), (1., -.08)):
            x, y = _point(23+18*r*variation*cos(theta), -25+15*r*variation*sin(theta))
            row.append((x, y, z+.023*cos(7*theta+r)))
        if last:
            b.face([(*_point(23, -25), .074), last[0], row[0]], 'trail_clay')
            for j in range(2):
                b.face([last[j], last[j+1], row[j+1], row[j]], 'trail_clay' if j == 0 else 'soil')
        last = row
    # Match the original nine shrub and three tree draws so the remaining
    # municipal planting retains its deterministic grouping and positions.
    for i, (u, v) in enumerate(((4., -4.), (4.7, -5.1), (4.4, -6.7), (5.3, -7.8),
                                (3.4, -10.), (4.2, 4.6), (5.6, 5.8), (7.2, 5.9), (8., 5.1))):
        plant('shrub', *_point(u, v), -.06, 1.16+.19*sin(i))
    for u, v, size in ((11., -9.2, 1.10), (26., -8.4, 1.18), (15.3, 7.9, 1.31)):
        plant('camphor', *_point(u, v), -.10, size)
