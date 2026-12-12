"""Low tree mounds on the surveyed lawn, measured in world metres.

The tree inventory fixes the centres. Soil relief, leaf fall and new growth
are inferred. All detail shares the same ground in direct and reflected views.
"""

from collections import Counter
from math import cos, hypot, sin, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
from mathutils.kdtree import KDTree

from botany import TREES
from campuskit import Kit, material

BED = '林下 · 树穴 腐殖土与落叶'
SCATTER = '林下 · 落叶与返青'
DOWN = (0, 0, -1)


def _ground(plan):
    """Topmost finish and distance to the nearest lawn boundary in XY.

    Use exterior edges of the triangulated surfaces. Interior diagonals
    must never cut a tree pit or the vegetation around it.
    """
    points, faces, tops = [], [], []
    walls, sides = [], []
    for surface in plan['surfaces']:
        z = surface['z']
        if z < 0 and surface['mat'] != 'stone':
            continue
        base = len(points)
        points.extend((x, y, z) for x, y in surface['v'])
        faces.extend(tuple(base + i for i in face) for face in surface['f'])
        tops.extend([surface] * len(surface['f']))
        rim = Counter(tuple(sorted((a, b))) for f in surface['f']
                      for a, b in zip(f, f[1:] + f[:1]))
        for (a, b), count in rim.items():
            if count != 1:
                continue
            i = len(walls)
            walls.extend((*surface['v'][k], h) for h in (-1., 1.) for k in (a, b))
            sides.append((i, i+1, i+3, i+2))
    return (BVHTree.FromPolygons(points, faces, all_triangles=True), tops,
            BVHTree.FromPolygons(walls, sides))


def _well(b, tree, plan, surface, ground, tops):
    """Support the existing tree and five shrubs on the recessed quay.

    The stone terrace steps up from the platform in 143 mm increments.
    Carry the wall down through the treads to the continuous platform.
    """
    _, x, y, *_ = tree
    disks = [(x, y, .73)]
    for kind, a, c, _, _, size, *_ in plan['props']:
        if kind != 'shrub':
            continue
        index = ground.ray_cast((a, c, 1.), DOWN)[2]
        if index is not None and tops[index] is surface:
            # Shrub stems emerge within 0.44 m per unit of nursery scale.
            disks.append((a, c, .505*size+.08))
    samples = []
    for a, c, r in disks:
        for i in range(32):
            u, v = cos(tau*i/32), sin(tau*i/32)
            samples.append((a+r*u, c+r*v, u, v))
    hull = convex_hull_2d([Vector(row[:2]) for row in samples])
    rim = [samples[i] for i in hull]
    bottom = surface['z'] - .009
    rows = ((-.01, bottom), (.107, bottom), (.107, .052),
            (.095, .064), (.002, .064), (-.01, .052))
    n = len(rows)
    points = [(a+d*u, c+d*v, z) for a, c, u, v in rim for d, z in rows]
    faces = []
    for i in range(len(rim)):
        k = (i+1) % len(rim)
        for j in range(n):
            l = (j+1) % n
            faces.append((i*n+j, k*n+j, k*n+l, i*n+l))
    b.mesh(points, faces, 'stone')
    # A solid infill enters the rebate under the lip on all sides.
    count = len(rim)
    fill = [(a, c, z) for z in (bottom+.004, 0.) for a, c, _, _ in rim]
    faces = [tuple(reversed(range(count))), tuple(range(count, count*2))]
    for i in range(count):
        j = (i+1) % count
        faces.append((i, j, j+count, i+count))
    b.mesh(fill, faces, 'grass')
    return .69


def _mound(b, rng, x, y, radius, scale, *, turf=False):
    """Softly sloped root collar with shared vertices and a buried rim."""
    n = 12 if b.lod else 17
    u = rng.uniform
    height = min(.058, .077*radius, u(.031, .048)*scale**.55)
    phase, lean = u(0, tau), u(0, tau)
    directions = []
    for i in range(n):
        t = tau*(i + u(-.16, .16))/n + phase
        # Leave more intact lawn on one side of an open tree. The gardens
        # in raised stone boxes keep their existing compact planting holes.
        width = .72 + .132*sin(t+phase) if turf else .855
        r = radius*(width + .078*sin(2*t+lean) + .045*cos(3*t+phase) + u(-.022, .022))
        directions.append((r*cos(t), r*sin(t), sin(5*t+lean)))
    points = [(x, y, height)]
    faces = []
    for k, (width, rise) in enumerate(((.32, .78), (.63, .405), (.87, .08), (1., -.13))):
        for i, (a, c, ridge) in enumerate(directions):
            t = width * u(.97, 1.03)
            z = height*rise*(1. + ridge*.13 + u(-.079, .079))
            points.append((x+a*t, y+c*t, z))
            v = 1 + k*n + i
            w = 1 + k*n + (i+1) % n
            if k:
                faces.extend(((v-n, v, w), (v-n, w, w-n)))
            else:
                faces.append((0, v, w))
    b.mesh(points, faces, 'grass')
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


def _undergrowth(b, rng, bed, x, y, radius, clearance, leaves, greens, *, stem=None):
    """Bent leaves and narrow fresh blades. Each midrib or root touches soil."""
    u = rng.uniform

    def height(a, c):
        point = bed.ray_cast((a, c, .15), DOWN)[0]
        return max(0., point.z) if point else 0.

    # Windrows accumulate on one side of the stem with a few outliers.
    wind = u(0, tau)
    count = round(u(10, 19)*radius*(.53 if b.lod else 1.))
    for _ in range(count):
        t = wind + (rng.gauss(0, .71) if rng.random() < .55 else u(0, tau))
        d = radius*u(.31, 1.35)
        size = u(.059, .136)
        if d + size*.61 >= clearance:
            continue
        a, c = x + d*cos(t), y + d*sin(t)
        angle = u(0, tau)
        dx, dy = size*cos(angle), size*sin(angle)
        width = u(.14, .27)
        curl = u(.02, .102)
        points = []
        for f, w, lift in ((-.5, 0., .016), (-.1, -width, curl),
                           (.24, -.72*width, curl*.45), (.5, 0., u(.016, .122)),
                           (.23, .8*width, .04), (-.15, width, curl*.57), (0., 0., 0.)):
            px, py = a+f*dx-w*dy, c+f*dy+w*dx
            points.append((px, py, height(px, py)+size*lift-.0004))
        b.mesh(points, [(i, (i+1) % 6, 6) for i in range(6)], rng.choice(leaves))

    def blades(t, d, vigour, *, sedge=False):
        a, c = x+d*cos(t), y+d*sin(t)
        pigment = rng.choice(greens)
        for i in range(rng.randint(4, 7)):
            angle = t + i*2.4 + u(-.34, .34)
            dx, dy = cos(angle), sin(angle)
            w = u(.0025, .0065)
            shoot = vigour*u(.58, 1.06)
            reach = u(.031, .114)
            px, py = a + .016*dx, c + .016*dy
            z = height(px, py)
            if sedge:
                w *= 1.9
            elif stem is not None:
                w *= .75
            points = [(px+dx*reach*f-dy*w*q, py+dy*reach*f+dx*w*q, z+h)
                      for f, q, h in ((0., -1., -.009), (0., 1., -.009),
                                      (.37, -.79, shoot*.69), (.37, .79, shoot*.69),
                                      (1., 0., shoot*u(.64, 1.)))]
            b.mesh(points, [(0, 2, 3, 1), (2, 4, 3)],
                   pigment if rng.random() < .75 else rng.choice(greens))

    # Narrow blades bend outwards from several off-centre crowns.
    count = round(u(7., 14.)*radius*(.54 if b.lod else 1.))
    for _ in range(count):
        t = u(0, tau)
        d = radius*u(.65, 1.35)
        if d + .142 < clearance:
            blades(t, d, u(.046, .142))

    # Grass missed by the mower grows against the flutes and into the
    # exposed patch. Scatter from a few offsets, leaving open gaps. This
    # stream is local to a single inventory tree and ends at this bed.
    if stem is None or clearance <= stem*1.19 + .142:
        return
    inner = stem*1.19
    outer = min(clearance-.142, max(inner, min(stem*2.95, radius*.66)))
    count = rng.randint(4, 8) if b.lod else rng.randint(7, 12)
    phase = u(0, tau)
    for i in range(count):
        if i % 2 == 0:
            angle = phase + i*1.2 + u(-.55, .55)
            distance = u(inner, outer)
        # Two neighbouring crowns of different heights share a patch.
        t = angle + u(-.036, .036)/distance
        d = max(inner, min(outer, distance + u(-.036, .036)))
        blades(t, d, u(.052, .127))

    # Low, spreading sedges under the clipped trees on either side of the
    # activity-centre stair. Run short rhizomes out from the root flutes.
    # The shoots get smaller towards each off-centre tip, leaving gaps of
    # mown turf between patches. Keep the leaf reach inside the lawn.
    if -102 < x < -89 and (86 < y < 95 or 125 < y < 155):
        for j in range(rng.randint(3, 6)):
            heading = phase + j*2.4 + u(-.58, .58)
            sweep = u(-.92, .92)
            run = min(clearance-.142-inner, u(.18, .68))
            high = u(.122, .264)
            for _ in range(rng.randint(6, 15)):
                s = rng.random()**1.4
                d = inner + s*run
                t = heading + s*sweep + rng.gauss(0., .048)/d
                blades(t, d, high*(1.-.44*s)*u(.73, 1.15), sedge=True)


def _index(trees):
    nearest = KDTree(len(trees))
    for i, (_, x, y, *_) in trees:
        nearest.insert((x, y, 0.), i)
    nearest.balance()
    return nearest


def build(plan, col, level):
    if level == 2:
        return
    soil = Kit(BED, col, lod=level)
    cover = Kit(SCATTER, col, lod=level, uv=False)
    leaves = [material(f'林下 · 枯落物 {i}', c, .91) for i, c in enumerate(
        ('#4d3926', '#685135', '#725539', '#85562d', '#956e38', '#867538', '#5a592d'))]
    greens = [material(f'林下 · 草叶 {i}', c, .78) for i, c in enumerate(
        ('#374229', '#44532e', '#536334', '#5c692e', '#647740', '#797338'))]
    ground, tops, edge = _ground(plan)
    trees = [(i, row) for i, row in enumerate(plan['props'])
             if row[0] in TREES and -.045 <= row[3] <= .015
             and hypot(row[1]-111, row[2]-2) <= 515]
    # A clipped shrub within a mature tree's root flare shares the mound.
    # Keep both plant placements, with one continuous exposed-soil surface.
    stems = _index(trees)
    trees = [(i, t) for i, t in trees if t[0] != 'topiary' or not any(
        j != i and plan['props'][j][0] != 'topiary'
        for _, j, _ in stems.find_range((t[1], t[2], 0.), .34))]
    nearest = _index(trees)
    for i, tree in trees:
        kind, x, y, _, _, scale, *_ = tree
        site = (x, y, 0.)
        index = ground.ray_cast((x, y, 1.), DOWN)[2]
        if index is None:
            continue
        top = tops[index]
        if top['label'] == '仲弘楼亲水圆台':
            clearance = _well(soil, tree, plan, top, ground, tops)
        elif top['mat'] == 'grass' and top['z'] == 0:
            clearance = edge.find_nearest(site)[3] - .018
        else:
            # Keep hardscape and formal raised beds free of soil and grass.
            continue
        if len(trees) > 1:
            clearance = min(clearance, .49*nearest.find_n(site, 2)[1][2])
        if clearance < .16:
            continue
        rng = Random(2314 + i*331)
        stem = TREES[kind][3]
        radius = min(clearance, (.55 + 2.52*stem)*scale*rng.uniform(.83, 1.14))
        lawn = top['mat'] == 'grass'
        bed = _mound(soil, rng, x, y, radius, scale, turf=lawn)
        _undergrowth(cover, rng, bed, x, y, radius, clearance, leaves, greens,
                     stem=stem*scale if lawn else None)
    obj = soil.flush()
    if obj:
        # Preserve the quay coping and only smooth the mound triangles.
        faces = obj.data.polygons
        sizes = np.empty(len(faces), dtype='i')
        faces.foreach_get('loop_total', sizes)
        faces.foreach_set('use_smooth', sizes == 3)
    cover.flush()


def finish():
    """Blend humus into a copy of the fully shaded turf at matching UVs."""
    from lookdev import Graph
    obj = bpy.data.objects.get(BED)
    if not obj:
        return
    beds = obj.data
    slot = beds.materials.find('grass')
    if slot < 0:
        return
    soil = beds.materials[slot].copy()
    soil.name = '林下 · 草皮与腐殖质'
    beds.materials[slot] = soil
    graph = Graph(soil.node_tree)
    bsdf = next(n for n in soil.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pos = graph.node('NewGeometry', -1620, -5620, '根际地表').outputs['Position']
    rise = graph.vec('DOT_PRODUCT', pos, (0., 0., 1.), -1380, -5530)
    height = graph.remap(rise, .004, .034, 0., 1., -1140, -5520, '土层厚度')
    height.node.interpolation_type = 'SMOOTHERSTEP'
    mulch = graph.noise(pos, 4.75, 3.6, -1380, -5820, '草根与苔藓')
    dust = graph.noise(pos, 39., 2.2, -1380, -6240, '土粒')
    clods = graph.remap(mulch, .36, .63, .07, 1.26, -1130, -5870)
    exposed = graph.op('MULTIPLY', height, clods, -886, -5510)
    exposed.node.use_clamp = True
    tone = graph.remap(dust, .24, .75, .01, .96, -1130, -6240)
    earth = graph.mix((.018, .011, .006, 1.), (.123, .074, .032, 1.), tone,
                      -895, -6190, label='腐叶土')
    socket = bsdf.inputs['Base Color']
    graph.set(socket, graph.mix(socket.links[0].from_socket, earth, exposed,
                                1180, 1010, label='树穴边缘返青'))
    normal = bsdf.inputs['Normal']
    bump = graph.bump(dust, 1., .008, 935, -620, '腐殖土颗粒')
    graph.set(bump.node.inputs['Strength'], exposed)
    graph.set(bump.node.inputs['Normal'], normal.links[0].from_socket)
    graph.set(normal, bump)
