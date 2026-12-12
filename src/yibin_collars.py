"""Lower stems and soil contact for Yibin's avenue and linked grove trees.

All dimensions are in metres. Root spread, pruning and ground cover are
inferred. The nursery shoots retain their own seeds and placement.
"""
from math import atan2, cos, exp, sin, tau
from random import Random

import bpy
from mathutils import Vector

from campuskit import Kit, linear, material
from yibin_foliage import UP, _dir


def bole(tree, leader, sizes, radius):
    """Flute a single continuous trunk surface into buried lateral roots."""
    # The old stock ended on a flat cut at ground level. Sink the last
    # ring through both the lawn and the soil topping on the raised beds.
    levels = (-.013, .016, .031, .052, .08, .119, .173, .241, .327, .44, .59, .762, .92)
    sides = 36
    start = len(tree.wood)
    tree.limb([UP * z for z in levels] + leader[2:],
              [radius] * len(levels) + sizes[2:], sides)
    _flute(tree, start, levels, sides, radius, leader[2].z, tree.root_seed)


def grove_bole(tree, leader, sizes, radius, sides):
    """Reallocate the old root tubes to one continuous flared collar.

    Keep 90 vertices per grove tree and 105 per clipped tree below the
    leader. Lakeside crown sampling and stake matching both use vertex IDs.
    """
    stem = len(tree.wood)
    tree.limb([UP * .119] + leader[1:], [radius * 1.13] + sizes[1:], sides)
    n = 21 if tree.clipped else 18
    levels = (-.037, .013, .032, .056, .084)
    start = len(tree.wood)
    x, y, _ = tree.wood[stem]
    phase = atan2(y, x)
    for j, z in enumerate(levels):
        row = start + j * n
        for i in range(n):
            a = phase + tau * i / n
            tree.wood.append((cos(a), sin(a), z))
            lo, hi = row+i, row+(i+1) % n
            if j:
                tree.tris.extend(((lo-n, hi-n, hi), (hi, lo, lo-n)))
    # Stitch the tighter folds into the coarser stem, sharing both rings.
    for i in range(n):
        lo, hi = row+i, row+(i+1) % n
        j, k = round(i*sides/n), round((i+1)*sides/n)
        a, b = stem + j % sides, stem + k % sides
        tree.tris.append((lo, hi, b))
        if j != k:
            tree.tris.append((b, a, lo))
    _flute(tree, start, levels, n, radius, .119, tree.seed, compact=True)


def _flute(tree, start, levels, sides, radius, join, seed, *, compact=False):
    """Vary root spread, sweep and height without consuming any shoot seeds."""
    rng = Random(seed)
    u = rng.uniform

    phase, twist = u(0, tau), u(-.37, .37)
    bend = _dir(u(0, tau)) * u(.18, .62)
    if compact:
        bend *= .14
    count = rng.randint(3, 6)
    roots = []
    for i in range(count):
        angle = phase + tau * (i + u(-.23, .23)) / count
        reach = u(.29, 1.35)
        roots.append((angle, reach, u(.17, .345), u(.048, .148), u(-.29, .29)))
    for j, z in enumerate(levels):
        h = max(0., z)
        t = h / join
        # Ease back onto the survey axis under the first brace. Both the
        # long axis and the centre of each section change with elevation.
        centre = bend * (radius * sin(tau * .5 * t))
        for i in range(sides):
            k = start + j * sides + i
            x, y, _ = tree.wood[k]
            a = atan2(y, x)
            theta = a + twist*t
            bulk = 1.003 - .04*t + .135*exp(-h/.13)
            bulk += .051*cos(2*theta-phase) + .024*cos(3*theta+phase)
            bulk += .018*sin(7*theta-3*t+phase) + .012*sin(11*theta+2*t)
            for angle, reach, spread, rise, sweep in roots:
                # Narrow crests spread into one another higher on the stem.
                delta = a - angle - sweep * h / (.092+h)
                fold = (cos(delta)-1) / (spread + .23*h)**2
                bulk += reach * exp(fold - h/rise)
            if compact:
                bulk += (1.13 - bulk) * t*t
            p = centre + _dir(a) * (radius * bulk)
            tree.wood[k] = (p.x, p.y, z)


def coppice(tree, shoots):
    """Several shoots fork from each old stool. Keep their tips fixed."""
    rng = Random(tree.root_seed if tree.root_seed is not None else tree.seed)
    u = rng.uniform
    count = rng.randint(4, 7)
    phase = u(0., tau)
    groups = [[] for _ in range(count)]
    for mid, tip in shoots:
        angle = atan2(mid.y, mid.x)
        groups[round(count * (angle-phase) / tau) % count].append((mid, tip))

    for i, group in enumerate(groups):
        if not group:
            continue
        angle = phase + tau * (i + u(-.27, .27)) / count
        out, side = _dir(angle), _dir(angle + tau*.25)
        foot = out * u(.068, .218)
        knee = foot + out*u(.008, .050) + side*u(-.019, .019) + UP*u(.047, .112)
        thick = u(.011, .017) * len(group)**.5
        tree.limb([foot - UP*.011, foot + UP*.024, knee],
                  [thick*1.44, thick*1.09, thick*.95], 7)
        for mid, tip in group:
            joint = knee.lerp(mid, u(.31, .64)) + side*u(-.035, .035) + UP*u(-.01, .029)
            r = u(.011, .018)
            tree.limb([knee, joint, mid, tip], [r*1.12, r, r*.78, .005], 6)


def bark():
    """Per-stem bark plates with a damp, mottled base and softer fissures."""
    from lookdev import Graph

    name = "中轴 · 枝干、地衣与根颈"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, "#625849", .85)
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    g.set(p.inputs['Specular IOR Level'], .201)
    pos = g.node('TexCoord', -2010, -190, '树干局部坐标').outputs['Object']
    stem = g.node('ObjectInfo', -2010, 215, '植株差异').outputs['Random']
    shift = g.vec('SCALE', (8.37, 16.27, 5.91), stem, -1800, 270)
    xyz = g.vec('ADD', pos, shift, -1570, 260)
    patina = g.noise(xyz, 6.1, 3.8, -1350, 265, '苔藓与地衣')
    streaks = g.vec('MULTIPLY', xyz, (24., 24., 5.4), -1350, -195)
    grain = g.noise(streaks, 1., 3.1, -1110, -179, '树皮浅裂')
    flake = g.noise(xyz, 79., 2.6, -1100, -610, '细鳞片')
    warm = g.mix(linear('#554d43'), linear('#796854'), stem, -1100, 525)
    weather = g.remap(patina, .46, .66, 0., .54, -1095, 254)
    base = g.mix(warm, linear('#92907e'), weather, -875, 443)
    relief = g.mix(grain, flake, .19, -850, -138)
    value = g.remap(relief, .31, .69, .42, 1.49, -645, 132)
    tone = g.mix(base, value, 1., -439, 346, 'MULTIPLY')
    z = g.vec('DOT_PRODUCT', pos, (0., 0., 1.), -1350, -941)
    speckle = g.op('MULTIPLY', patina, .53, -852, -655)
    line = g.op('SUBTRACT', z, speckle, -634, -528)
    damp = g.remap(line, -.245, .032, .76, 0., -428, -283, '根颈水渍')
    soil = g.mix(tone, (.35, .451, .24, 1.), damp, -212, 294, 'MULTIPLY')
    g.set(p.inputs['Base Color'], soil)
    g.set(p.inputs['Normal'], g.bump(relief, .24, .0048, -215, -510, '浅纹'))
    return m


def _humus():
    """Dark, granular earth at the centre with worn sod along the lip."""
    from lookdev import Graph

    name = "中轴 · 树下腐殖土"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, "#594635", .93)
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pos = g.node('TexCoord', -1420, 250, '土层坐标').outputs['Object']
    grit = g.noise(pos, 56., 2.6, -1190, 220, '土粒')
    rise = g.vec('DOT_PRODUCT', pos, (0., 0., 1.), -1190, -210)
    bare = g.remap(rise, 0., .017, 0., 1., -909, -218, '露土')
    grain = g.remap(grit, .27, .76, 0., 1., -921, 240)
    soil = g.mix(linear('#2d241d'), linear('#81633d'), grain, -679, 241)
    hue = g.mix(linear('#556034'), soil, bare, -437, 241)
    g.set(p.inputs['Base Color'], hue)
    g.set(p.inputs['Normal'], g.bump(grit, .65, .008, -435, -188, '腐殖质'))
    return m


def _tussock(cover, bed, rng, x, y, tint, raised):
    """Bent blades spring from the surface, including on inclined soil."""
    from yibin_rootbeds import DOWN

    u = rng.uniform
    lean = _dir(u(0., tau)) * u(.01, .074)
    # The lawn is mown. In the stone wells the sedges stand above the lip.
    height = u(.114, .233) if raised else u(.065, .164)
    for i in range(rng.randint(9, 18)):
        a = i*2.4 + u(-.28, .28)
        out = _dir(a)
        foot = Vector((x, y, .14)) + out*u(.003, .028)
        hit = bed.ray_cast(foot, DOWN)[0]
        foot.z = max(0., hit.z) if hit else 0.
        w = _dir(a + tau*.25) * u(.0032, .0082)
        growth = UP * (height * u(.56, 1.03))
        reach = out * u(.033, .126) + lean
        mid = foot + growth*.68 + reach*.3
        tip = foot + growth*u(.53, 1.04) + reach
        foot -= UP*.006
        cover.mesh([foot-w, foot+w, mid-w*.78, mid+w*.78, tip],
                   [(0, 2, 3, 1), (2, 4, 3)], rng.choice(tint))


def dress(avenue):
    """Dress the nursery rows omitted from the site tree inventory.

    Survey topiaries already have soil mounds from yibin_rootbeds. The two
    raised, three-plant beds have 0.517 m of soil to the closest coping.
    Keep the full blade reach inside that limit.
    """
    from yibin_rootbeds import _mound, _undergrowth

    if not avenue:
        return 0
    leaves = [material(f'中轴 · 枯叶 {i}', c, .91) for i, c in enumerate(
        ('#59482c', '#82562c', '#8e793d', '#775236'))]
    greens = [material(f'中轴 · 林下草 {i}', c, .78) for i, c in enumerate(
        ('#374229', '#4e6034', '#72813e', '#586536', '#837736'))]
    for raised in (False, True):
        name = "中轴 · 花池根际" if raised else "中轴 · 草坪根际"
        if name in bpy.data.objects:
            continue
        col = avenue[0].users_collection[0]
        soil = Kit(name, col, uv=False)
        cover = Kit(name + " · 草叶", col, uv=False)
        for plant in avenue:
            x, y, z = plant.matrix_world.translation
            if (z > .2) != raised:
                continue
            # Plant bases sit 12 mm under the soil box of the formal beds.
            datum = z + .012 if raised else 0.
            small = plant.data["habit"] == "灌木"
            rng = Random(round(x*100)*4271 + round(y*100))
            u = rng.uniform
            limit = .503 if raised else (.57 if small else .74)
            radius = limit * u(.69, .93)
            bed = _mound(soil, rng, x, y, radius, plant.scale.x)
            _undergrowth(cover, rng, bed, x, y, radius, limit, leaves, greens)
            # Grass survives in uneven patches, including between flutes.
            start = u(0., tau)
            clumps = rng.randint(9, 14) if raised else rng.randint(6, 12)
            for _ in range(clumps):
                a = start + rng.gauss(0., 1.5)
                distance = u(.126, limit-.24)
                _tussock(cover, bed, rng, x+distance*cos(a), y+distance*sin(a),
                         greens, raised)
        mound = soil.flush()
        if mound:
            mound.data.materials[0] = _humus()
            mound.data.shade_smooth()
            mound.location.z = cover.flush().location.z = datum
    return len(avenue)
