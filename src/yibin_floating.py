"""Floating leaves and pale yellow flowers off the northeast bend of Bocui Lake.

The campus garden photo (yb.cdtu.edu.cn/info/1226/4674.htm, 2022-06-07)
looks WSW between Zhonghong Hall and the activity centre. In the two Y22
views calibrated in docs/yibin/north-terrace.md, the pale patch beside the
walk at (704,663) and (629,656) projects to (31.8,115.2) and (36.6,114.4)
on the water. The patch extent, summer colour, species and number of shoots
are estimates. Neither aerial resolves individual flowers.
"""
from math import cos, hypot, pi, sin, tau
from random import Random

from campuskit import Kit, linear
from lookdev import Graph
from yibin_lake_walk import contains as on_walk
from yibin_shore import Bank


def _wax(b):
    """Veins radiate from the petiole in local coordinates on every linked leaf."""
    m = b.define('湖面 · 浮叶', '#537732', .36)
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if bsdf.inputs['Base Color'].is_linked:
        return m
    g = Graph(m.node_tree)
    pos = g.node('TexCoord', -1890, 50).outputs['Object']
    xy = g.node('SeparateXYZ', -1690, 390)
    g.set(xy.inputs[0], pos)
    a = g.op('ARCTAN2', xy.outputs['Y'], xy.outputs['X'], -1490, 450)
    phase = g.op('MULTIPLY', a, 13., -1280, 450)
    spots = g.noise(pos, 31., 3., -1490, 95, '叶面斑纹')
    vein = g.op('COSINE', g.op('ADD', phase, spots, -1050, 450), 0., -830, 440)
    rib = g.remap(vein, .978, 1., 0., .28, -615, 430, '放射叶脉')
    dye = g.node('ObjectInfo', -870, 105, '叶龄').outputs['Color']
    scale = g.remap(spots, .22, .73, .52, 1.48, -1080, 104)
    base = g.vec('SCALE', dye, scale, -610, 142)
    g.set(bsdf.inputs['Base Color'], g.mix(base, linear('#aabc69'), rib, -364, 327))
    g.set(bsdf.inputs['Roughness'], g.remap(spots, .25, .73, .23, .54, -615, -114))
    g.set(bsdf.inputs['Normal'], g.bump(rib, .52, .0007, -350, -152, '浮叶纹理'))
    return m


def _pad(b, rng, raised):
    # An open sinus and two rounded lobes, with the petiole at the low point.
    n = 24 if b.lod else 36
    rows = (.33, .78, 1.) if b.lod else (.26, .6, .83, .95, 1.)
    gap = rng.uniform(.022, .165)
    phase = rng.random()*tau
    width = rng.uniform(.85, 1.)
    verts, faces = [(0., 0., .001)], []
    for row, t in enumerate(rows):
        for j in range(n+1):
            a = (pi-gap)*(2*j/n-1)+.09*sin(t*pi+phase)
            edge = .97+.035*cos(a)-.22*abs(2*j/n-1)**12+.021*cos(5*a+phase)+.012*sin(9*a)
            r = .145*t*edge
            height = t*(.0014+.0011*cos(3*a+phase)) + t**5*(.0018+.0021*sin(6*a-phase))
            if raised:
                height += .009*(1.-(1.-t)**6)+t*t*(.005+.005*cos(a+phase))
            k = len(verts)
            verts.append((r*cos(a), r*width*sin(a), .001+height))
            if j:
                faces.append((k-1, k, 0) if not row else (k-n-2, k-1, k, k-n-1))
    b.mesh(verts, faces, _wax(b))


def _flower(b, rng):
    """Folded, cupped petals surround a raised golden centre."""
    spread = rng.uniform(.70, 1.04)
    h = rng.uniform(.023, .060)
    b.define('湖面 · 外瓣', '#fff5b0', .52)
    b.define('湖面 · 内瓣', '#ffdf63', .49)
    gold = b.define('湖面 · 花蕊', '#dc881c', .58)
    for count, radius, rise, colour in ((10, .065, .027, '湖面 · 外瓣'),
                                         (8, .042, .042, '湖面 · 内瓣')):
        for j in range(count):
            a = (j+rng.uniform(-.1, .1))*tau/count
            u, v = cos(a), sin(a)
            r = radius*spread*rng.uniform(.88, 1.08)
            dz = rise*(1.62-spread*.76)*rng.uniform(.79, 1.19)
            verts, faces = [(0., 0., h)], []
            for t in ((.32, .66, .91) if b.lod else (.19, .41, .65, .83, .94)):
                k = len(verts)
                for side in (-1, 0, 1):
                    w = side*.32*r*sin(pi*t)**.72
                    verts.append((r*t*u-w*v, r*t*v+w*u, h+dz*t**1.65+.37*abs(w)))
                for i in (k, k+1):
                    faces.append((0, i, i+1) if k == 1 else (i-3, i, i+1, i-2))
            tip = len(verts)
            verts.append((r*u, r*v, h+dz))
            faces.extend(((tip-3, tip, tip-2), (tip-2, tip, tip-1)))
            b.mesh(verts, faces, colour)
    b.sphere((0, 0, h+.005), (.015, .015, .012), gold, n=10, rings=5)
    if not b.lod:
        for j in range(15):
            a = j*tau/15
            b.rod((0., 0., h), (.016*cos(a), .016*sin(a), h+rng.uniform(.015, .023)),
                  .0019, gold, 4, .0011)
    return h


_FLOWER = 2
# The colour belongs to each instance. Linked pads can age differently.
_GREEN = ('#2c592a', '#457534', '#60913c', '#30692f', '#668941', '#578831',
          '#406225', '#537839', '#748c38', '#3a7338', '#4f7534', '#507c32', '#887938')


def _layout():
    """A few flowers in gaps, then broad pads and a smaller broken fringe."""
    rng = Random(220607)
    taken = []
    for i in range(8500):
        flower = i < 21
        angle = rng.uniform(0., tau)
        t = rng.random()**.69
        if flower:
            t *= .74
        elif t > .89+.10*sin(5*angle)+.089*cos(9*angle) and rng.random() < .98:
            continue
        u = 3.25*t*cos(angle)
        v = 2.22*t*sin(angle)
        # Facing 245° from the bend, the centre of the floating leaves
        # (134,126 in the 258 × 158 crop) falls near (35,114) on the lake.
        x, y = 35.5-.423*u-.906*v, 114.1+.906*u-.423*v
        # Smaller late shoots fit the remaining openings in the broad leaves.
        spread = (.123, .218) if i < 5400 else (.102, .145)
        r = rng.uniform(.054, .075) if flower else rng.uniform(*spread)*(1.-.28*t*t)
        tier = _FLOWER if flower else int(rng.random() < .40)
        # Allow the raised rims to lap over flatter pads, keeping all stems clear.
        if any(hypot(x-a, y-c) < (1.015*(r+s) if tier == layer else max(r, s)+.205*min(r, s))
               for a, c, s, layer in taken):
            continue
        taken.append((x, y, r, tier))
        yield x, y, r, tier, rng.randrange(4 if flower else 7), rng.random()*tau


def build(plan, col, lod):
    if lod == 2:
        return
    water = next(q['z'] for q in plan['surfaces'] if q['mat'] == 'water')
    bed = next(q['z'] for q in plan['surfaces'] if q['mat'] == 'soil')
    bank = Bank(plan)
    cache = {}
    rng = Random(6172)
    for x, y, radius, tier, seed, rotation in _layout():
        # The long stalks belong beyond the 3.58 m return of Bank.shelf().
        # Reserve their full horizontal reach as well as the visible blade.
        margin = (3.05 if tier == _FLOWER else 1.3)*radius
        near = bank.nearest(x, y)
        if (near and near[-1] < 3.58+margin) or on_walk(x, y, .30+margin):
            continue
        key = tier, seed
        if key in cache:
            obj = cache[key].copy()
            col.objects.link(obj)
        else:
            b = Kit('博翠湖 · '+('浮叶' if tier != _FLOWER else '黄花'), col, lod, uv=False)
            stock = Random(4674+10*tier+seed)
            if tier != _FLOWER:
                _pad(b, stock, tier)
                height = .001
            else:
                height = _flower(b, stock)
            b.define('湖面 · 叶柄', '#46572a', .59)
            b.rod((stock.uniform(-.18, .18), 0., bed-water-.03), (0., 0., height),
                  .005, '湖面 · 叶柄', 5, .0035)
            obj = cache[key] = b.flush()
            obj.data.shade_smooth()
        if tier != _FLOWER:
            obj.color = linear(rng.choice(_GREEN))
        scale = radius/(.145 if tier != _FLOWER else .061)
        obj.scale = (scale, scale, 1.)
        obj.location = (x, y, water)
        obj.rotation_euler.z = rotation
