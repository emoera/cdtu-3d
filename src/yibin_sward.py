"""Planting at the foot of Yuebin Hall, in survey metres.

Sichuan Online Y22, frames 82, 110 and 134, shows yellow-green low
planting following the path and turning towards the red-framed wing.
Extent, habit and local recovery of mown turf are visual estimates.
"""
from math import cos, dist, sin, tau
from random import Random

import bpy
from mathutils.bvhtree import BVHTree

from botany import TREES
from yibin_foliage import UP, _dir
from yibin_parterre import Patch
from yibin_rootbeds import BED, DOWN, _ground


class _Clip(Patch):
    """One rooted crown. Use the gate nursery's opposite-leaved shoots."""

    def hedge(self):
        u = self.rng.uniform
        phase = u(0., tau)
        height = u(.39, .47)
        for i in range(23):
            d = _dir(phase + i*2.4 + u(-.23, .23))
            spread = ((i + .5)/23)**.5
            base = d * u(.001, .032) - UP*.012
            tip = d * (.184*spread) + UP*(height + u(-.034, .034) - .058*spread**4)
            first = len(self.points)
            self.sprig(base, tip, d, spread)
            # Older leaves inside remain green. The exposed ends have a
            # brighter, yellow flush.
            gain = u(.82, 1.04)
            for j in range(first, len(self.points)):
                r, g, b = self.colors[j]
                if r < g:
                    t = max(0., min(1., (self.points[j][2]/height - .45)*2.))
                    self.colors[j] = (r*(1.16 + .92*t)*gain, g*(1.15 + .56*t)*gain, b*.84)


def _verge(plan):
    """Follow the lawn side of the two adjoining walks, away from the bench."""
    walk = next(s for s in plan['surfaces'] if s['label'] == '石材广场及步道')
    points = [tuple(v) for v in walk['v']]
    # Traverse the actual boundary backwards. Union operations on other
    # walks can change the ring's index, its first vertex and all vertex IDs.
    start = points.index((-87.982, -30.697))
    ring = next(r[:-1] for r in walk['rings'] if start in r)
    k = ring.index(start)
    path = [points[ring[(k-j) % len(ring)]] for j in range(7)]
    if path[1] != (-59.237, -31.49) or path[-1] != (-51.599, -37.029):
        raise ValueError('Check the paving return outside Yuebin Hall')
    ground, surfaces, rim = _ground(plan)
    trees = [(x, y, TREES[kind][3]*s) for kind, x, y, _, _, s, *_ in plan['props']
             if kind in TREES and -90 < x < -48 and -40 < y < -29]
    rng = Random(1280199191)
    along = 0.
    planted = []
    for a, b in zip(path, path[1:]):
        length = dist(a, b)
        dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
        count = max(1, round(length/.275))
        for i in range(count):
            station = (i + .5)*length/count
            t = along + station
            if t < 5.3:
                continue
            # Multi-harmonic organic bed width breaks mechanical strip edges.
            width = (1.16 + .24*cos(.57*t+.4) + .18*sin(.37*t-1.1)
                     + .11*cos(1.31*t+.7))
            # Occasional worn-turf gaps along the outer strip edge.
            gap_wave = .5 + .5*sin(.83*t + 1.4*cos(.29*t))
            for row in range(5):
                # Staggered, jittered cross-offsets prevent linear row striping.
                d = .325 + row*(.245 + .028*sin(.7*t+row)) + rng.uniform(-.068, .068)
                if d > width:
                    break
                if row >= 3 and rng.random() > .48 + .44*gap_wave:
                    continue
                f = station + .135*((row * 7 + i) % 3 - 1)*.5 + rng.uniform(-.086, .086)
                x, y = a[0]+f*dx+d*dy, a[1]+f*dy-d*dx
                index = ground.ray_cast((x, y, 1.), DOWN)[2]
                if index is None or surfaces[index]['label'] != '草地与市政退界':
                    continue
                if rim.find_nearest((x, y, 0.))[3] < .285:
                    continue
                if any(dist((x, y), (u, v)) < .31 + radius for u, v, radius in trees):
                    continue
                # The offsets overlap on the inside of the bend. Let the
                # foliage interlace without doubling up the root bundles.
                if any(dist((x, y), site) < .175 for site in planted):
                    continue
                planted.append((x, y))
                # Soft edge taper and organic height clumps. Keep near-curb
                # spread compact so foliage preserves the paving clearance.
                taper = 1.0 - .14*max(0., (d - .72)/max(.3, width - .72))
                spread = rng.uniform(.82, 1.04) if d < .50 else rng.uniform(.84, 1.18)
                yield (x, y,
                       taper*(.94 + .09*sin(.45*t + 1.7*d) + rng.uniform(-.09, .10)),
                       spread)
        along += length


def _braces(plan):
    """The angled stakes extend well beyond a sapling's root flare."""
    gaps = plan.get('planting_gaps', {})
    skipped = 0
    for i, (kind, x, y, *_) in enumerate(plan['props']):
        skipped += gaps.get(i, 0)
        if kind != 'sapling' or not (-90 < x < -48 and -40 < y < -29):
            continue
        obj = bpy.data.objects.get(f'{kind} · {i+skipped:04d}')
        if obj and obj.type == 'MESH':
            world = obj.matrix_world
            mesh = obj.data
            yield BVHTree.FromPolygons([world @ v.co for v in mesh.vertices],
                                       [f.vertices[:] for f in mesh.polygons])


def plant(plan):
    """Link low crowns into the same planting collection as the tree mounds."""
    soil = bpy.data.objects.get(BED)
    if not soil:
        return
    collection = soil.users_collection[0]
    braces = list(_braces(plan))
    rng = Random(3151)
    for x, y, height, spread in _verge(plan):
        variant, angle = rng.randrange(9), rng.random()*tau
        # Five overlapping spheres cover the 0.246 m crown radius up to
        # 0.60 m. Draw the variant first to preserve all unrelated crowns.
        if any(tree.find_nearest((x, y, z), .27)[0] is not None
               for tree in braces for z in (0., .15, .30, .45, .60)):
            continue
        name = f'悦彬楼 · 金叶矮篱 {variant+1}'
        mesh = bpy.data.meshes.get(name) or _Clip(607 + variant).mesh(name, 'hedge')
        obj = bpy.data.objects.new('悦彬楼 · 步道矮篱', mesh)
        collection.objects.link(obj)
        obj.location = (x, y, 0.)
        obj.rotation_euler.z = angle
        obj.scale = (spread, spread * rng.uniform(.91, 1.09), height)


def finish(g, shader, pos, base, roots, edge, humus, blades):
    """Model the transition from open turf to thin cover at tree collars.

    Keep both the scanned normal and its microdetail. The additional blade
    height changes over a few decimetres and responds to incident light.
    """
    # Blend the two courts back into the surrounding lawns over 28 m.
    # At grade the same treatment reaches the outer slope of the root beds.
    delta = g.vec('SUBTRACT', pos, (-84., -14., 0.), -2660, -6910)
    d2 = g.vec('DOT_PRODUCT', delta, delta, -2450, -6910)
    court = g.remap(d2, 45.**2, 73.**2, 1., 0., -2230, -6910, '两院草坪')
    court.node.interpolation_type = 'SMOOTHERSTEP'
    z = g.vec('DOT_PRODUCT', pos, (0., 0., 1.), -2450, -7190)
    low = g.remap(z, .06, .11, 1., 0., -2240, -7190, '保留高台种植池')
    area = g.op('MULTIPLY', court, low, -2010, -7010)

    # Freshly cut grass in the open, straw showing through at the margin
    # of a root bed and along walked edges. Avoid a ring at every tree.
    tread = g.op('MULTIPLY', edge, .74, -2400, -6410)
    fringe = g.op('MAXIMUM', roots, tread, -2190, -6480)
    pressure = g.op('MULTIPLY', fringe, .215, -1980, -6500)
    drying = g.op('ADD', humus, pressure, -1770, -6530)
    straw = g.remap(drying, .643, .762, 0., .63, -1550, -6530, '零星露出的枯草层')
    straw.node.interpolation_type = 'SMOOTHERSTEP'
    stems = g.mix((.082, .062, .024, 1.), (.241, .185, .059, 1.), blades,
                  -1540, -6800, label='修剪后残茎')
    lawn = g.mix(base, (.58, .79, .58, 1.), .91, -1320, -6430, mode='MULTIPLY')
    cut = g.mix(lawn, stems, straw, -1110, -6570)
    recovery = g.op('SUBTRACT', 1., straw, -1300, -6990)
    height = g.op('MULTIPLY', recovery, blades, -1070, -7000)
    normal = shader.inputs['Normal']
    bump = g.bump(height, 1., .052, -865, -7010, '林下草丛疏密')
    g.set(bump.node.inputs['Strength'], g.op('MULTIPLY', area, .69, -1090, -7240))
    g.set(bump.node.inputs['Normal'], normal.links[0].from_socket)
    g.set(normal, bump)
    return g.mix(base, cut, area, -874, -6510, label='仲弘楼与悦彬楼草坪')
