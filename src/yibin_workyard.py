"""East bank, across University Road from the main gate.

The eight outlines are the existing estimates in outskirts.json. The two
tiers facing the road, blue runs of roof and stacks are visible in the
00:33.5 aerial of 7503560646833016123. Sections, access and loads are
interpretations for these distant views. All dimensions are in metres.
"""
from math import atan2, cos, dist, pi, sin, tau
from random import Random

from yibin_precinct import _local


def _paint(b):
    """Powder-coated sheet with broad fade and dirt towards the plinth."""
    for name, color in (('yard_blue', '#416e91'), ('yard_mist', '#6b8b9c'),
                        ('yard_grey', '#7c8889'), ('yard_siding', '#b1b2ab'),
                        ('yard_faded', '#527996')):
        mat = b.define(name, color, .53, .21)
        if b.lod == 2:
            continue
        from lookdev import Graph
        g = Graph(mat.node_tree)
        p = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        pos = g.node('NewGeometry', -1410, 100, '场地坐标').outputs['Position']
        noise = g.noise(pos, .39, 4., -1150, 240, '板面褪色')
        fade = g.remap(noise, .26, .73, .65, 1.18, -889, 195)
        height = g.node('SeparateXYZ', -1150, -178)
        g.set(height.inputs[0], pos)
        stain = g.remap(height.outputs['Z'], .13, 1., .56, 1., -885, -104, '近地积灰')
        value = g.op('MULTIPLY', fade, stain, -645, 180)
        g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, value, 1., -394, 210, 'MULTIPLY'))
        g.set(p.inputs['Roughness'], g.remap(noise, .26, .73, .41, .69, -391, -44))
    b.define('yard_trim', '#384c59', .47, .43)
    b.define('yard_zinc', '#859499', .38, .58)


def _roof(b, p, a, length, depth, z, roof, low, rng):
    """Shallow pitch, folded sheet laps, boxed edges and rainwater goods."""
    slope = .16 if low else .095
    half = length / 2 + .26
    run = depth / 2 + .3
    peak = z + depth / 2 * slope
    lip = peak - run * slope
    for s in (-1, 1):
        end = s * length / 2
        b.face([p(end, -depth/2, z), p(end, depth/2, z), p(end, 0, peak)][::s], 'yard_siding')
        n = 1 if b.lod == 2 else round(2 * half / 1.03)
        shade = roof
        for i in range(n):
            x = half * (2*i/n - 1)
            u = half * (2*(i+1)/n - 1)
            if i and rng.random() < .29:
                shade = 'yard_faded' if roof == 'yard_blue' and rng.random() < .28 else roof
            if length > 60 and -.48*half < x < .51*half:
                shade = 'yard_mist'
            b.face([p(x, 0, peak), p(u, 0, peak), p(u, s*run, lip), p(x, s*run, lip)][::s], shade)
            if not i:
                continue
            # Fold neighbouring sheets over a standing seam, aligned downhill.
            last = None
            for dx, dz in ((-.050, 0), (-.023, .046), (.023, .046), (.050, 0)):
                edge = (p(x+dx, 0, peak+dz), p(x+dx, s*run, lip+dz))
                if last:
                    b.face([last[0], edge[0], edge[1], last[1]][::s], shade)
                last = edge
        if b.lod == 2:
            continue
        for t in (-1, 1):
            x = t*half
            b.face([p(x, 0, peak), p(x, 0, peak-.125), p(x, s*run, lip-.125),
                    p(x, s*run, lip)][::s*t], 'yard_trim')
            throat = t*(length/2-.24)
            for y, v, h, k in ((run, run-.22, lip-.14, lip-.44),
                               (run-.22, run-.22, lip-.44, .028)):
                b.rod(p(throat, s*y, h), p(throat, s*v, k), .068, 'yard_zinc', 6)
        b.box(p(0, s*run, lip-.079), (half*2, .16, .18), 'yard_trim', a)
        b.box(p(0, s*run, lip), (half*2, .18, .042), 'yard_zinc', a)
    if b.lod != 2:
        b.box(p(0, 0, peak+.022), (2*half+.06, .28, .107), 'yard_zinc', a)


def _panel(b, p, a, x, width, z, height, kind, rng):
    """One wall panel, with a return on all four sides of a recessed opening."""
    if kind == 'shutter':
        w, sill, head, fill = width*.81, .015, height-.51, 'yard_blue'
    elif kind == 'door':
        w, sill, head, fill = 1.04, .018, 2.21, 'yard_mist'
    else:
        sill = 1.9 if kind == 'high' else .82
        w, head = min(width*.71, 2.33), height-.53
        fill = rng.choice(('precinct_pane0', 'precinct_pane3', 'precinct_pane1', 'yo_window'))

    def ring(half, d, bottom, top):
        return [p(x+u, d, z+v) for u, v in ((-half, bottom), (half, bottom), (half, top), (-half, top))]

    outer = ring(width*.5, 0, 0, height)
    hole = ring(w*.5, 0, sill, head)
    if b.lod == 2:
        b.face(outer, 'yard_siding')
        b.face(ring(w*.5, -.025, sill, head), fill)
        return
    inset = ring(w*.5-.038, .108, sill+.017, head-.042)
    frame = [(i, (i+1)%4, (i+1)%4+4, i+4) for i in range(4)]
    b.mesh(outer+hole, frame, 'yard_siding')
    b.mesh(hole+inset, frame, 'yard_trim')
    b.face(inset, fill)
    if kind == 'shutter':
        for i in range(1, 11):
            b.box(p(x, .078, z+head*i/11), (w-.067, .068, .041), 'yard_trim', a)
    elif kind == 'door':
        b.box(p(x, .091, z+1.62), (.6, .048, .71), 'precinct_pane0', a)
        if z < 1:
            b.box(p(x, -.17, z-.065), (1.28, .52, .13), 'fringe_slab', a)
    else:
        b.box(p(x, .064, z+(head+sill)/2), (.065, .112, head-sill), 'yard_zinc', a)
        b.box(p(x, -.026, z+sill), (w+.11, .28, .078), 'yard_zinc', a)


def _awning(b, p, a, x, width, depth, z):
    """Braced sloping canopy over a loading or entrance door."""
    w = width/2
    b.face([p(x-w, 0, z), p(x-w, -depth, z-.15), p(x+w, -depth, z-.15), p(x+w, 0, z)], 'yard_blue')
    b.box(p(x, -depth, z-.19), (width, .086, .12), 'yard_trim', a)
    for t in (x-w+.12, x+w-.12):
        b.rod(p(t, 0, z-.64), p(t, -depth, z-.17), .049, 'yard_zinc', 4)


def _gallery(b, p, a, length, step, base, storey):
    """Open side gallery with a stair in the first two bays."""
    level = base+storey
    x0 = .45
    x1 = x0+4.4
    mid = (x1+length)/2
    b.box(p(mid, -.594, level-.088), (length-x1, 1.19, .176), 'yard_trim', a)
    b.box(p(length/2, -.623, base+2*storey-.105), (length+.14, 1.32, .15), 'yard_blue', a)
    for i in range(16):
        x = x0 + 4.4*(i+.5)/16
        b.box(p(x, -.58, base+(i+1)*storey/16-.055), (.282, 1.14, .11), 'yard_zinc', a)
    for side in (-.07, -1.12):
        b.rod(p(x0, side, .028), p(x1, side, level-.12), .107, 'yard_trim', 4)
    for h in (.5, 1.03):
        b.rod(p(x0, -1.12, base+h), p(x1, -1.12, level+h), .041, 'yard_trim', 4)
        b.box(p(mid, -1.12, level+h), (length-x1, .082, .082), 'yard_trim', a)
        b.box(p(length, -.56, level+h), (.082, 1.12, .082), 'yard_trim', a)
    for i in range(5):
        x = x0+i*1.1
        b.box(p(x, -1.12, base+storey*i/4+.46), (.071, .071, 1.2), 'yard_trim', a)
    for i in range(1+round(length/step)):
        b.box(p(i*step, -1.12, storey+base/2), (.101, .11, 2*storey+base), 'yard_trim', a)


def building(b, ident, ccw, base, bottom):
    """Build directly on the four stored edges, preserving centimetre rounding."""
    _paint(b)
    rng = Random(218-ident)
    low = ident in (-23, -24)
    # Orient the long edges up the court, or along the south fence.
    corners = ccw[-1:]+ccw[:-1] if low else ccw
    levels, storey = (1, 3.78) if low else (2, 2.89)
    roof = ('yard_blue' if low or ident in (-14, -16) else
            'yard_grey' if ident == -15 else 'yard_mist')
    center = [sum(q)/4 for q in zip(*corners)]
    length, depth = (dist(corners[i], corners[i+1]) for i in (0, 1))
    a = atan2(corners[1][1]-corners[0][1], corners[1][0]-corners[0][0])
    _roof(b, _local(*center, a), a, length, depth, base+storey*levels, roof, low, rng)
    # Open onto the wider aisle. The clear distance between -13 and -14
    # is only 1.1 m, so these two galleries face away from one another.
    access = 2 if ident in (-13, -16, -21) else 0
    for edge, start in enumerate(corners):
        end = corners[(edge+1)%4]
        a = atan2(end[1]-start[1], end[0]-start[0])
        p = _local(*start, a)
        width = dist(start, end)
        bays = 2 if edge%2 else round(width/(5.8 if low else 3.6))
        pitch = width/bays
        b.face([p(0, 0, bottom), p(width, 0, bottom), p(width, 0, base), p(0, 0, base)], 'fringe_kerb')
        gallery = not low and edge == access
        if gallery and b.lod != 2:
            _gallery(b, p, a, width, pitch, base, storey)
        for level in range(levels):
            z = base + level*storey
            if b.lod != 2:
                b.box(p(width/2, -.017, z+.038), (width, .098, .113), 'yard_trim', a)
            for i in range(bays):
                x = (i+.5)*pitch
                if b.lod != 2:
                    b.box(p(i*pitch, -.044, z+storey/2), (.122, .11, storey), 'yard_trim', a)
                if gallery and i >= 2:
                    _panel(b, p, a, x-pitch/2+.72, 1.44, z, storey, 'door', rng)
                    _panel(b, p, a, x+.72, pitch-1.44, z, storey, 'pane', rng)
                else:
                    if low and edge == 2 and i%3 == 1:
                        kind = 'shutter'
                    elif not level and edge == 1 and i == 0 and ident != -23:
                        kind = 'door'
                    else:
                        kind = 'high' if low else 'pane'
                    _panel(b, p, a, x, pitch, z, storey, kind, rng)
                    if b.lod != 2 and kind == 'door':
                        _awning(b, p, a, x, 2.08, 1.05, z+storey-.29)
                    if b.lod != 2 and kind == 'shutter':
                        _awning(b, p, a, x, pitch*.9, .75, z+storey-.29)
                        b.face([p(x+u, d, h) for u, d, h in ((-pitch*.41, 0, z+.01),
                                (-pitch*.41, -.81, .028), (pitch*.41, -.81, .028),
                                (pitch*.41, 0, z+.01))], 'fringe_slab')


def _pipes(b, p, a, z, length):
    """Two tiers of open pipe on timber sleepers, chocked at both ends."""
    for t in (-.32*length, .32*length):
        b.box(p(t, 0, z+.09), (.21, 2.84, .18), 'precinct_oak', a)
        for s in (-1, 1):
            b.box(p(t, 1.26*s, z+.31), (.21, .15, .26), 'fringe_fill', a)
    for tier in range(2):
        h = z+.58+tier*.4*3**.5
        for j in range(3-tier):
            y = (j-1+.5*tier)*.8
            x = length/2 - j*.083
            verts = [p(u, y+r*cos(i*tau/12), h+r*sin(i*tau/12))
                     for u, r in ((-x, .4), (x, .4), (x, .31), (-x, .31)) for i in range(12)]
            faces = []
            for k in range(4):
                start, end = k*12, (k+1)%4*12
                for i in range(12):
                    nxt = (i+1)%12
                    faces.append((start+i, start+nxt, end+nxt, end+i))
            b.mesh(verts, faces, 'fringe_walls')


def _bundle(b, p, a, z, length, layers, mat, rng):
    """Spacer timbers carry each tier. Straps follow the uneven total height."""
    floor = z
    for _ in range(layers):
        for s in (-1, 1):
            b.box(p(length*.33*s, 0, z+.055), (.167, 2.29, .11), 'precinct_oak', a)
        z += .11
        for j in (-1, 0, 1):
            b.box(p(rng.uniform(-.12, .12), .74*j, z+.142), (length, .696, .284), mat, a)
        z += .284
    strap = 1.096
    if mat == 'yo_sky':
        # A loose cover, pulled tight directly under the restraining straps.
        previous = None
        for i in range(-9, 10):
            x = length*.055*i
            slack = 0 if abs(i) == 6 else rng.uniform(.045, .155)
            hem = z-.43-slack
            row = [p(x, v, h) for v, h in ((-1.13-slack, hem), (-1.105, z+.018),
                   (-.32, z+.015+slack), (.51, z+.014+slack*.46), (1.105, z+.018),
                   (1.13+slack, hem+.065))]
            if previous:
                for j in range(len(row)-1):
                    b.face([previous[j], row[j], row[j+1], previous[j+1]], 'yard_cover')
            previous = row
        z += .022
        strap = 1.14
    for s in (-1, 1):
        x = length*.33*s
        b.box(p(x, 0, z+.012), (.076, 2*strap+.03, .029), 'precinct_dark', a)
        for t in (-1, 1):
            b.box(p(x, strap*t, (z+floor)/2), (.076, .031, z-floor), 'precinct_dark', a)


def stockyard(b, court, bearing):
    """Work facing the north apron, leaving the transverse drives open."""
    rng = Random(51602)
    b.define('yard_cover', '#38637b', .71)
    # Modelled heights of the pad, grass island, paved court and rafts.
    # Each load rests entirely on a single horizontal support.
    for u, v, angle, level, length, layers, mat in (
        (-35.4, -3.4, 1.52, .028, 9.5, 3, 'yo_slate'),
        (-31.2, 4.8, 1.56, .028, 7.1, 2, 'fringe_stack'),
        (20.7, 12.8, .03, .028, 8.0, 4, 'fringe_awning'),
        (22.2, 8.3, -.03, .028, 7.3, 2, 'fringe_fill'),
        (33.9, 13.5, -.06, .028, 8.8, 2, 'yo_sky'),
        (42., 11.5, pi/2, .028, 6.7, 3, 'fringe_pale'),
        (-46., 52.3, 0, .089, 10.9, 4, 'precinct_basalt'),
        (-49.1, 47.6, 0, .089, 7.7, 2, 'fringe_walls'),
        (-53.7, 30.4, 0, .163, 13.2, 3, 'fringe_kerb'),
        (-30.3, 71., 0, .163, 10.1, 2, 'fringe_walls'),
        (9.3, 55.5, 1.56, .088, 11.5, 4, 'fringe_awning'),
        (50.8, 62.7, pi/2, .028, 10.9, 3, 'yo_slate'),
    ):
        a = bearing+angle
        p = _local(*court(u, v, 0)[:2], a)
        _bundle(b, p, a, level, length, layers, mat, rng)
    for u, v, angle, level, length in ((-35.5, 8.4, 1.55, .028, 8.6),
                                       (5.4, 58., pi/2, .088, 10.4),
                                       (18., 45., .013, .088, 8.1)):
        a = bearing+angle
        _pipes(b, _local(*court(u, v, 0)[:2], a), a, level, length)
    # Low division visible behind the short blocks. Keep two loading gaps.
    for left, right in ((-70., -37.), (-26., 13.), (25., 63.)):
        n = round((right-left)/4.2)
        step = (right-left)/n
        for i in range(n+1):
            x = left+i*step
            b.box(court(x, 22.9, 1.06), (.21, .2, 2.1), 'fringe_pale', bearing)
            if i:
                b.box(court(x-step/2, 22.9, .957), (step, .105, 1.876), 'yo_alloy', bearing)
