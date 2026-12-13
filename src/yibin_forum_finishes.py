"""Y64 close finishes, parameterised in the local metres of each chair."""
from lookdev import Graph


def _soft(g, p, coord, cloud, seed):
    # A change in the nap has a larger footprint than a single yarn.
    nap = g.vec('MULTIPLY', coord, (1., 2.5, 1.92), -1530, -295)
    span = g.remap(seed, 0., 1., 10., 19., -1530, -550)
    fold = g.noise(nap, 1., 3., -1240, -285, '面料压痕')
    g.set(fold.node.inputs['Scale'], span)
    tuft = g.noise(coord, 175., 2., -1240, -720, '纤维簇')
    fibre = g.noise(nap, 618., 1.6, -1240, -1150, '绒面经纬')
    streak = g.op('ADD', g.remap(fold, .14, .85, -.13, .13, -964, -194),
                  g.remap(tuft, .18, .81, -.14, .14, -964, -533), -725, -182)
    hue = g.op('ADD', g.remap(cloud, .12, .82, .85, 1.12, -938, 540),
               streak, -465, 479)
    g.set(p.inputs['Normal'], g.bump(g.mix(fibre, tuft, .29, -880, -945),
                                     .38, .00053, -328, -670))
    p.inputs['Sheen Tint'].default_value = (.89, .49, .38, 1.)
    p.inputs['Specular IOR Level'].default_value = .20
    g.set(p.inputs['Sheen Weight'], g.remap(fold, .24, .74, .12, .36, -517, -265))
    g.set(p.inputs['Roughness'], g.remap(tuft, .18, .83, .56, .85, -519, 89))
    return hue


def _timber(g, p, coord, cloud, seed, rail):
    # The reference shows a diffuse amber veneer. Keep the fine fibre
    # orientation, but avoid dark, high contrast stripes up every back.
    slope = g.remap(seed, 0., 1., -.067, .067, -1633, -470)
    axis = g.node('SeparateXYZ', -1847, -285)
    g.set(axis.inputs[0], coord)
    drift = g.op('MULTIPLY', slope, axis.outputs['Y' if rail else 'Z'], -1402, -398)
    curl = g.op('ADD', drift, g.op('MULTIPLY', cloud, .024, -1416, 271), -1180, -40)
    wood = g.vec('ADD', coord, g.vec('SCALE', (1., 0., .2), curl, -953, -40), -743, -42)
    scale = g.remap(seed, 0., 1., .77, 1.71, -947, -390)
    grain = g.vec('SCALE', g.vec('MULTIPLY', wood,
                                 (67., 3., 63.) if rail else (63., 18., 3.8),
                                 -488, -33), scale, -261, -77)
    lines = g.noise(grain, 2.4, 2.1, -46, 87, '细木理')
    pores = g.noise(grain, 7.6, 3., -40, -355, '木皮管孔')
    g.set(p.inputs['Normal'], g.bump(pores, .13, .00014, 310, -359))
    p.inputs['Coat Weight'].default_value = .23
    g.set(p.inputs['Coat Roughness'], g.remap(cloud, .16, .8, .23, .45, 292, -26))
    return g.op('ADD', g.remap(lines, .14, .84, -.065, .065, 222, 317),
                g.remap(cloud, .13, .87, .90, 1.10, 222, 601), 468, 500)


def upholstery(material, p, *, cloth, rail):
    g = Graph(material.node_tree)
    pos = g.node('TexCoord', -2440, -30).outputs['Object']
    seed = g.node('ObjectInfo', -2440, 525).outputs['Random']
    offset = g.vec('SCALE', (3.85, 2.71, 8.3), seed, -2224, 374)
    coord = g.vec('ADD', offset, pos, -2016, 127)
    cloud = g.noise(coord, 5.6, 2.5, -1800, 424, '面层反差')
    value = (_soft(g, p, coord, cloud, seed) if cloth
             else _timber(g, p, coord, cloud, seed, rail))
    x = 130 if cloth else 818
    p.location.x = x+340
    for n in material.node_tree.nodes:
        if n.type == 'OUTPUT_MATERIAL':
            n.location.x = x+701
    shade = g.remap(seed, 0., 1., .91, 1.10, x-570, 947)
    tint = g.op('MULTIPLY', value, shade, x-235, 725)
    g.set(p.inputs['Base Color'], g.mix(material.diffuse_color, tint, 1.,
                                      x, 370, 'MULTIPLY'))
