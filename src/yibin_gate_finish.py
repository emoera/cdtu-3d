"""Wear on the two rolling gates and the four cones at the Yibin entrance."""

from campuskit import linear
from lookdev import Graph


# The tyre and foot are different compounds. The coordinates are those of
# their respective kit meshes, so rubber near the ground starts at two levels.
_PARTS = {
    'cone_foot': ('#272524', .76, 0.),
    'cone_vinyl': ('#c64120', .46, 0.),
    'cone_tape': ('#deded6', .36, .09),
    'gate_tyre': ('#212122', .71, 0.),
    'gate_hub': ('#8a8c89', .44, .74),
}


def _rubber(g, p, pos, z, base, tyre):
    grade = .004 if tyre else .134
    grain = g.noise(pos, 172., 2.1, -1300, -500, '橡胶颗粒')
    rub = g.noise(pos, 19., 3.7, -1320, 470, '擦痕与干泥')
    # Separate broad differences in dust coverage from the local grain.
    dust = g.noise(pos, 2.62, 1.7, -1660, 827, '积尘差异')
    rub = g.mix(rub, dust, .38, -1310, 807)
    powder = g.remap(rub, .33, .71, .006, .24, -1040, 440)
    colour = g.mix(base, linear('#796a58'), powder, -770, 470, label='浅浮灰')
    # Keep the lower return dark below the dusty shoulder of the shoe.
    lift = g.remap(z, grade, grade+(.029 if tyre else .012), .27, 1., -1010, 35)
    g.set(p.inputs['Base Color'], g.mix(colour, lift, 1., -511, 417, 'MULTIPLY'))
    g.set(p.inputs['Roughness'], g.remap(rub, .31, .72, .57, .88, -510, 89))
    g.set(p.inputs['Normal'], g.bump(grain, .39, .00063, -471, -283))


def _cone(g, p, pos, z, base, tape):
    # Vertical water traces cross from the film onto the exposed vinyl.
    streaks = g.vec('MULTIPLY', pos, (1., 1., .25), -1840, 190)
    rain = g.noise(streaks, 21., 3.4, -1590, 221, '雨水流痕')
    dirt = g.remap(rain, .48, .705, .005, .38, -1330, 257)
    collar = g.remap(z, .19, .44, 1.62, .52, -1330, -94, '下缘溅泥')
    stain = g.op('MULTIPLY', dirt, collar, -1050, 233)
    # Long, broken rubs from stacking, concentrated in patches.
    rubs = g.vec('MULTIPLY', pos, (.12, .12, 1.), -1770, -433)
    grain = g.noise(rubs, 139., 3.3, -1500, -453, '叠放擦痕')
    scuff = g.remap(grain, .61, .735, 0., .38, -1210, -425)
    age = g.noise(pos, 1.24, 2.1, -1500, 775, '日晒褪色')
    fade = g.remap(age, .34, .68, .0, .29, -1180, 725)
    sun = linear('#b6ad99' if tape else '#f48b50')
    pigment = g.mix(base, sun, fade, -887, 697)
    pigment = g.mix(pigment, linear('#594634'), stain, -593, 440)
    # On the film a scrape exposes grey backing. On the shell it leaves
    # chalky streaks. No emissive layer: highlights follow the actual light.
    mark = linear('#73685a' if tape else '#eeaa7a')
    g.set(p.inputs['Base Color'], g.mix(pigment, mark, scuff, -307, 317))
    wear = g.op('MAXIMUM', stain, scuff, -720, -118)
    g.set(p.inputs['Roughness'], g.remap(wear, .0, .45, .31 if tape else .455, .77, -447, -87))
    g.set(p.inputs['Coat Weight'], g.remap(wear, .0, .40, .41 if tape else .097, 0., -467, -542))
    g.set(p.inputs['Coat Roughness'], .236 if tape else .37)
    relief = grain
    if tape:
        beads = g.noise(pos, 614., 1.5, -1030, -813, '反光膜颗粒')
        relief = g.mix(grain, beads, .48, -774, -788)
    g.set(p.inputs['Normal'], g.bump(relief, .31, .00022, -350, -865))


def finish(b, part):
    """Use one shared material per part with spatially varying wear."""
    name = 'yb_' + part
    mat = b.define(name, *_PARTS[part])
    p = next(node for node in mat.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return name
    mat['soft_fabric'] = True
    g = Graph(mat.node_tree)
    pos = g.node('TexCoord', -2350, 370, '门前构件米制坐标').outputs['Object']
    base = mat.diffuse_color
    if part == 'gate_hub':
        grime = g.noise(pos, 11.6, 4., -1450, 314, '轮毂油尘')
        dull = g.remap(grime, .34, .665, .015, .54, -1150, 272)
        g.set(p.inputs['Base Color'], g.mix(base, linear('#483a2e'), dull, -600, 412))
        g.set(p.inputs['Roughness'], g.remap(dull, 0., .54, .32, .72, -608, 35))
        return name
    z = g.vec('DOT_PRODUCT', pos, (0., 0., 1.), -1880, -74)
    if part in ('cone_foot', 'gate_tyre'):
        _rubber(g, p, pos, z, base, part == 'gate_tyre')
    else:
        _cone(g, p, pos, z, base, part == 'cone_tape')
    return name
