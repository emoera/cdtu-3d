"""Zhonghong Hall turnout, at OSM node 11521180406.

The oblique in Y22 (Sichuan Online, 2023-04-26) shows a clear turning
area, approaching dashes and rounded returns. The existing footway limits
the radius here to the kerb itself. Block lengths, surface wear and the
positions of individual inlets are estimates.
"""
import json
from functools import lru_cache
from itertools import pairwise
from math import atan2, cos, dist, radians, sin
from pathlib import Path
from random import Random

import numpy as np


@lru_cache(maxsize=1)
def _axes():
    path = Path(__file__).resolve().parents[1] / 'data/yibin/survey/campus_m.geojson'
    ways = {f['properties']['osm_id']: f for f in json.loads(path.read_text())['features']
            if f['properties']['kind'] == 'road'}
    main, spur = ways[1240078037], ways[1240078038]
    i = main['properties']['osm_nodes'].index(11521180406)
    road = main['geometry']['coordinates']
    branch = spur['geometry']['coordinates']
    assert road[i] == branch[0]
    return np.array([road[i-1], road[i], road[i+1], branch[1]])


def mend_walk(plan):
    """Close the 6.58 degree slit where the forecourt meets the footway."""
    # The automatic connector and the forecourt almost double back on
    # each other behind the lamp. Identify the three plan vertices
    # by position, since the University Road patch renumbers the whole mesh.
    walk = next(it for it in plan['surfaces'] if it['label'] == '石材广场及步道')
    index = {tuple(p): i for i, p in enumerate(walk['v'])}
    a, tip, b = (index[p] for p in ((-92.884, -17.858), (-90.465, -17.925),
                                    (-92.514, -17.631)))
    for ring in walk['rings']:
        if tip not in ring:
            continue
        i = ring.index(tip)
        if ring[(i-1) % (len(ring)-1)] != a or ring[i+1] != b:
            raise ValueError('Check the footway behind the Zhonghong Hall lamp')
        # The tip stays on the top surface. Only the two inward-facing
        # walls disappear, including from the soil and planting samplers.
        walk['f'].append([a, tip, b])
        ring.pop(i)
        ring[-1] = ring[0]
        return


def _rim(b, front, back, bends, height, bottom, rng):
    """Replace a straight prism by jointed stone with a rolled front arris."""
    a, c = front
    length = dist(a, c)
    count = max(1, round(length / 1.01))
    previous = None

    def section(s, drop, material):
        nonlocal previous
        t = s / length
        toe = a + (c-a)*t
        heel = back[0] + (back[1]-back[0])*t
        # A quadratic tangent return. At the shared apex both runs use
        # exactly the same bisector, staying within the existing stone.
        turn = sum(bend * max(0., .5-d)**2 / 2.
                   for bend, d in zip(bends, (s, length-s)))
        lip = toe + turn
        z = height - drop
        profile = [(*toe, bottom), (*toe, .09), (*lip, z-.016),
                   (*(lip + .085*(heel-lip)), z), (*(heel + .045*(lip-heel)), z),
                   (*heel, z-.009), (*heel, bottom)]
        if previous is not None:
            for i in range(len(profile)-1):
                b.face([previous[i], previous[i+1], profile[i+1], profile[i]], material)
        previous = profile

    section(0., 0., 'kerb')
    for i in range(count):
        material = rng.choice(('yb_rim_light', 'yb_rim_mid', 'yb_rim_dark', 'kerb'))
        x, y = i*length/count, (i+1)*length/count
        if i:
            section(x+.006, .006, 'yb_rim_bed')
            section(x+.013, 0., material)
        if not i or i == count-1:
            for j in range(1, 10):
                section(x+(y-x)*j/10, 0., material)
        if i+1 == count:
            section(y, 0., material)
        else:
            section(y-.013, 0., material)
            section(y-.006, .006, material)


def stones(plan, item, b):
    """Substitute only the seven kerb strips incident on this node.

    Match by coordinates since the off-campus junction patch renumbers
    vertices. Keep the site's original surfaces for all samplers.
    """
    _, node, _, _ = _axes()
    road = next(it for it in plan['surfaces'] if it['label'] == '车行路')
    edge = set(map(tuple, road['v']))
    v = np.array(item['v'])
    corners = {i for i, p in enumerate(v) if dist(p, node) < 7.}
    walls = [(i, j) for ring in item['rings'] for i, j in pairwise(ring)]
    runs = [(i, j) for i, j in walls if (i in corners or j in corners)
            and tuple(v[i]) in edge and tuple(v[j]) in edge]
    if not runs:
        return item
    faces = [t for t in item['f'] if corners.isdisjoint(t)]
    sides = [(i, j) for i, j in walls if i not in corners and j not in corners]
    if len(runs) != 7 or len(item['f'])-len(faces) != 2*len(runs):
        raise ValueError('Check the kerb section at OSM node 11521180406')
    for name, colour in (('light', '#b7b4ab'), ('mid', '#a8a59c'),
                         ('dark', '#989791'), ('bed', '#564e45')):
        b.define('yb_rim_'+name, colour, .82)
    rear = {}
    bends = np.zeros_like(v)
    for i, j in runs:
        d = (v[j]-v[i])/dist(v[i], v[j])
        if i in corners:
            bends[i] += d
        if j in corners:
            bends[j] -= d
        for k in (i, j):
            if k not in rear:
                r = np.linalg.norm(v-v[k], axis=1)
                r[k] = np.inf
                rear[k] = int(r.argmin())
                assert .16 < r.min() < .26 and tuple(v[rear[k]]) not in edge
    for i, j in rear.items():
        # On the small reverse bend, a tangent fillet would project over
        # the asphalt. Keep that single joint square at pavement level.
        if bends[i] @ (v[j]-v[i]) < 0.:
            bends[i] = 0.
    rng = Random(11521180406)
    for i, j in runs:
        _rim(b, v[[i, j]], v[[rear[i], rear[j]]], bends[[i, j]],
             item['z'], item['bottom'], rng)
    keep = {k: i for i, k in enumerate(j for j in range(len(v)) if j not in corners)}
    return dict(item, v=v[list(keep)], f=[[keep[i] for i in t] for t in faces],
                rings=[(keep[i], keep[j]) for i, j in sides])


def _inlets():
    # Continue the 780 x 330 mm inlets in plan_yibin.plant_zhonghong on
    # the two other approaches. Leave the swept corners free of grating.
    south, node, _, west = _axes()
    for target, half, first in ((south, 4., 8.6), (west, 3., 9.7)):
        d = (target-node)/dist(target, node)
        n = np.array([-d[1], d[0]])
        for side in (-1, 1):
            for station in (first, first+21.7):
                yield node + station*d + side*(half-.23)*n, atan2(d[1], d[0])


def markings(plan, b):
    """Suppress the two dashes painted across the turning area."""
    _, node, _, _ = _axes()
    for x, y, w, h, a, m, z in plan['markings']:
        if m in ('roadpaint', 'yellowline') and w == 3.3 and dist(node, (x, y)) < 4.:
            continue
        yield x, y, w, h, a, m, z
    if b.lod >= 2:
        return
    b.define('yb_inlet', '#49413a', .61, .4)
    for centre, angle in _inlets():
        def box(u, v, z, w, h, mat, centre=centre, angle=angle):
            x, y = centre
            b.box((x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle), z),
                  (w, h, .004), mat, angle)
        box(0., 0., .076, .78, .33, 'black')
        for side in (-1, 1):
            box(0., side*.148, .080, .78, .034, 'yb_inlet')
            box(side*.372, 0., .080, .036, .262, 'yb_inlet')
        for j in range(-4, 5):
            box(j*.078, 0., .080, .042, .262, 'steel')


# Local metric weights, projected in world space. Each texel represents
# several aggregate stones. The existing material supplies the fine scan.
SIZE = 1152
SPAN = 90.


def wear(plan):
    """Red = tyre polish, green = runoff, blue = extent of local finish."""
    from yibin_traffic import Lane
    south, node, east, west = _axes()
    pixels = np.zeros((SIZE, SIZE, 4), dtype='f')
    pixels[:, :, 3] = 1
    axis = (np.arange(SIZE)+.5-SIZE/2)*(SPAN/SIZE)
    # The surveyed branch reaches its next bend before the ring road.
    # Finish the traces smoothly before either end of the sampled axes.
    dx, dy = (west-node)/dist(west, node)
    to_bend = dist(west, node) - dx*axis - dy*axis[:, None]
    fade = np.clip(np.minimum((43.-np.hypot(axis[:, None], axis))/13., to_bend/9.), 0., 1.)
    pixels[:, :, 2] = fade*fade*(3.-2.*fade)

    def strip(p, q, band, radius, falloff):
        lo = np.searchsorted(axis, np.minimum(p, q)-node-radius)
        hi = np.searchsorted(axis, np.maximum(p, q)-node+radius)
        i, j = slice(lo[0], hi[0]), slice(lo[1], hi[1])
        x = axis[i]+node[0]-p[0]
        y = axis[j, None]+node[1]-p[1]
        d = q-p
        t = np.clip((x*d[0]+y*d[1])/(d@d), 0., 1.)
        r = np.hypot(x-t*d[0], y-t*d[1])
        region = pixels[j, i, band]
        np.maximum(region, falloff(r, t), out=region)

    # Use the traffic module's right-hand lanes on 1240078037. The lighter
    # traces merging from 1240078038 and wheel gauge are approximations.
    rng = np.random.default_rng(11521180406)
    for a, c, offset, strength in ((south, east, 1.86, 1.), (east, south, 1.86, .93),
                                   (east, west, [1.86, 1.38], .65),
                                   (west, east, [1.38, 1.86], .6)):
        lane = Lane([a, node, c], offset)
        s = np.linspace(0., lane.length, int(lane.length/.68))
        centres = np.array([np.interp(s, lane.stations, uv) for uv in lane.points.T]).T
        normals = np.gradient(centres, axis=0)[:, ::-1] * [1., -1.]
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        # Drivers take slightly different lines. The two wheels follow
        # one path but the patches of exposed aggregate vary independently.
        knots = np.arange(0., lane.length+7., 7.)
        drift = np.interp(s, knots, rng.uniform(-.19, .19, len(knots)))
        patches = np.arange(0., lane.length+2.8, 2.8)
        for side in (-1, 1):
            gauge = side*.772 + drift
            tyres = centres+normals*gauge[:, None]
            polish = strength*np.interp(s, patches, rng.uniform(.04, 1., len(patches)))
            for (p, q), (u, v) in zip(pairwise(tyres), pairwise(polish)):
                strip(p, q, 0, 1.7, lambda r, t, u=u, v=v: (u+t*(v-u)) * (
                    .6*np.exp(-(r/.308)**2) + .4*np.exp(-(r/.68)**2)))

    # Follow the as-meshed pavement rather than carrying parallel runoff
    # lines through the centre of the junction. The thin seal sits between
    # the main paving pass and the channel beside the kerb.
    road = next(it for it in plan['surfaces'] if it['label'] == '车行路')
    v = np.array(road['v'])
    for ring in road['rings']:
        for i, j in pairwise(ring):
            if min(dist(v[i], node), dist(v[j], node)) < 7.:
                strip(v[i], v[j], 1, 1.1, lambda r, t:
                      .61*np.exp(-(r/.215)**2) + .29*np.exp(-((r-.392)/.056)**2))
    drains = list(_inlets()) + [(np.array([x, y]), radians(a))
        for x, y, w, h, a, m, _ in plan['markings'] if m == 'steel' and w == .78]
    for centre, angle in drains:
        d = np.array([cos(angle), sin(angle)])
        strip(centre-.5*d, centre+.5*d, 1, 1.3,
              lambda r, t: .91*np.exp(-(r/.46)**2))
    pixels[:, :, :2] *= pixels[:, :, 2:3]
    return pixels


def finish(plan, g, p, pos, original):
    """Vary both reflection and pigment, retaining the scan normal."""
    import bpy
    _, node, _, _ = _axes()
    im = bpy.data.images.new('仲弘楼 · 轮迹与雨水口', width=SIZE, height=SIZE, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(wear(plan).ravel())
    im.update()
    im.pack()
    uv = g.vec('ADD', pos, (SPAN/2-node[0], SPAN/2-node[1], 0.), -2120, -5480)
    image = g.node('TexImage', -1670, -5480, '路口磨耗')
    image.image = im
    image.extension = 'CLIP'
    g.set(image.inputs[0], g.vec('SCALE', uv, 1./SPAN, -1900, -5480))
    split = g.node('SeparateColor', -1370, -5480, '行驶与排水')
    g.set(split.inputs[0], image.outputs[0])
    tread, runoff, area = split.outputs[:3]
    dust = g.noise(pos, 1.23, 3.7, -1630, -5870, '砂粒与轮尘')
    density = g.remap(dust, .29, .69, .41, 1.24, -1370, -5870)
    tread = g.op('MULTIPLY', density, tread, -1090, -5360)
    runoff = g.op('MULTIPLY', density, runoff, -1090, -5650)
    rough = p.inputs['Roughness']
    source = rough.links[0].from_socket if rough.is_linked else rough.default_value
    polish = g.remap(tread, 0., 1., 1., .88, -810, -5370)
    g.set(rough, g.op('MULTIPLY', source, polish, -550, -5300))
    # Reduce the broad cloud mottling on this short asphalt repair.
    scan = p.inputs['Base Color'].links[0].from_socket
    recover = g.op('MULTIPLY', area, .55, -840, -5970)
    base = g.mix(original, scan, recover, -510, -5940)
    base = g.mix(base, (.88, .89, .90, 1.), tread, -265, -5820, 'MULTIPLY', '磨光骨料')
    return g.mix(base, (.26, .23, .19, 1.), runoff, -45, -5680, 'MULTIPLY', '沟边沉积')
