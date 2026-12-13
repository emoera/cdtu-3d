"""Y56 · local origin on the screen wall at floor level. Viewers face +Y.

November 2020 photographs, with later school images for the lectern,
perforated panels and first tables. Dimensions, pitch, rake, hidden rows and
seating blocks are working estimates. No campus coordinates. No event media.
"""
from math import cos, exp, pi, sin, tau
from random import Random

from lookdev import Graph
import yibin_lecture_tags as tags

HALF = 7.35
DEPTH = 19.2
WIDTH = .56
FIRST = 6.12
PITCH = .89
ROWS = 13
VARIANTS = 11
STAGE = .19
RED = 'Y56 · 深红绒面'
BEECH = 'Y56 · 曲木背板'
EDGE = 'Y56 · 夹板封边'
ARM = 'Y56 · 琥珀扶手'
WALL = 'Y56 · 木纹穿孔板'
TABLE = 'Y56 · 胡桃木'
DECK = 'Y56 · 舞台木地板'
METAL = 'Y56 · 黑色烤漆'
GOLD = 'Y56 · 黄铜'
PANEL = 'Y56 · 白色吊顶'
SHADE = 'Y56 · 浅灰卷帘'
WINDOW = 'Y56 · 窗外散射光'
SASH = 'Y56 · 上悬窗玻璃'
FIXED = 'Y56 · 左窗固定玻璃'
DAYLIGHT = 'Y56 · 左窗漫射天光'
FRAME = 'Y56 · 左窗铝框'
GASKET = 'Y56 · 左窗密封条'
SPOT = 'Y56 · 筒灯'
STRIP = 'Y56 · 灯槽'
SCREEN = 'Y56 · 主幕'
TV = 'Y56 · 侧屏'
LED = 'Y56 · 横屏'
FLOOR = 'Y56 · 灰色地面'


def _surfaces(mat, p, name):
    g = Graph(mat.node_tree)
    pos = g.node('TexCoord', -1610, 220).outputs['Object']
    if name in (SASH, FIXED):
        # Both faces of each 6 mm sheet are present. Let Cycles trace the
        # room and the light beyond the opening at the actual pane angle.
        p.inputs['IOR'].default_value = 1.51
        p.inputs['Transmission Weight'].default_value = 1.
        haze = g.noise(pos, 1.86, 2.7, -986, 244, '玻璃表面')
        g.set(p.inputs['Roughness'], g.remap(haze, .22, .76, .019, .084, -590, 197))
    if name == FRAME:
        finish = g.noise(pos, 8.4, 2.4, -978, 285, '铝框涂层')
        g.set(p.inputs['Roughness'], g.remap(finish, .24, .79, .24, .45, -687, 327))
        p.inputs['Coat Weight'].default_value = .24
        p.inputs['Coat Roughness'].default_value = .17
    if name == DAYLIGHT:
        # The two views show a cooler band of diffuse light shifting behind
        # the mullions. No identifiable skyline or building is established.
        axis = g.node('SeparateXYZ', -1350, 614)
        g.set(axis.inputs[0], pos)
        drift = g.vec('MULTIPLY', pos, (1., 1.8, .65), -1370, 110)
        cloud = g.noise(drift, 1.25, 2.5, -1150, 115, '漫射明暗')
        fall = g.remap(axis.outputs['Z'], .36, 2.82, 1.54, .61, -1070, 596)
        wash = g.remap(cloud, .22, .78, .64, 1.29, -937, 57)
        offset = g.op('ADD', axis.outputs['Y'], 4.65, -1090, 865)
        distance = g.op('ABSOLUTE', offset, 0., -890, 865)
        cool = g.remap(distance, .23, .79, 0., 1., -669, 828)
        cool.node.interpolation_type = 'SMOOTHSTEP'
        sky = g.mix((.048, .126, .235, 1.), (.638, .94, 1., 1.), cool, -411, 820)
        gain = g.op('MULTIPLY', fall, wash, -516, 422)
        g.set(p.inputs['Emission Color'], g.mix(sky, gain, 1., -205, 534, 'MULTIPLY'))
    if name in (WINDOW, SHADE):
        # Only overcast sky glow, modulated vertically and through the cloth.
        split = g.node('SeparateXYZ', -1240, 444)
        g.set(split.inputs[0], pos)
        if name == WINDOW:
            top = g.remap(split.outputs['Z'], .64, 2.72, .06, 1., -995, 452)
            sky = g.mix((.27, .52, .78, 1.), (.88, .94, 1., 1.), top, -668, 503)
            g.set(p.inputs['Emission Color'], sky)
            p.inputs['Coat Weight'].default_value = .58
            p.inputs['Coat Roughness'].default_value = .095
        else:
            fold = g.vec('MULTIPLY', pos, (.7, 6., .29), -1290, 92)
            weave = g.noise(fold, 1.96, 2.2, -982, 90, '帘布起伏')
            gain = g.remap(weave, .25, .75, .90, 1.04, -650, 126)
            g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, gain, 1., -361, 413, 'MULTIPLY'))
            g.set(p.inputs['Normal'], g.bump(weave, .21, .0013, -375, -84))
    if name in (TV, SCREEN, LED):
        # Screens are powered down. Only actual room light and reflections
        # reach the viewer. The matte projection cloth is not a luminous panel.
        if name == TV:
            p.inputs['Coat Weight'].default_value = .61
            p.inputs['Coat Roughness'].default_value = .083
            p.inputs['IOR'].default_value = 1.54
            polish = g.noise(pos, 2.2, 3., -1180, 263, '玻璃反光')
            g.set(p.inputs['Roughness'], g.remap(polish, .22, .81, .095, .26, -736, 360))
            g.set(p.inputs['Normal'], g.bump(polish, .24, .0015, -544, -64))
        elif name == SCREEN:
            vec = g.vec('MULTIPLY', pos, (8., 1., .49), -1380, 266)
            cloth = g.noise(vec, 1.22, 2.1, -1070, 199, '幕布张力')
            value = g.remap(cloth, .21, .80, .95, 1.04, -682, 295)
            g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, value, 1., -386, 446, 'MULTIPLY'))
            g.set(p.inputs['Normal'], g.bump(cloth, .36, .0024, -451, -57))
        else:
            p.inputs['Coat Weight'].default_value = .12
    if name in (SPOT, STRIP):
        light = g.noise(pos, .61, 1., -951, 350, '灯槽漫射')
        high = 17. if name == SPOT else 4.1
        g.set(p.inputs['Emission Strength'], g.remap(light, .25, .78, high*.79, high*1.14, -584, 398))


def _lay(g, xyz, seed, *, cloth):
    """Sample the lay of the pile or the cut of a sheet in object space."""
    # Independent of the dye. The lip and the broad face share one wood cut.
    key = g.node('CombineXYZ', -2540, 1090)
    g.set(key.inputs['X'], seed)
    key.inputs['Y'].default_value = 1. if cloth else 2.
    sample = g.node('TexWhiteNoise', -2320, 1090, '每件独立下料')
    g.set(sample.inputs['Vector'], key.outputs[0])
    split = g.node('SeparateXYZ', -2110, 1090)
    g.set(split.inputs[0], sample.outputs['Color'])
    tilt = .32 if cloth else .033
    spread = .44 if cloth else .22
    angle = g.remap(split.outputs['X'], 0., 1., -tilt, tilt, -1900, 1220, '绒向' if cloth else '顺纹偏角')
    scale = g.remap(split.outputs['Y'], 0., 1., 1.-spread, 1.+spread, -1900, 915, '纹理疏密')
    turn = g.node('VectorRotate', -1900, 582)
    turn.rotation_type = 'Y_AXIS'
    g.set(turn.inputs['Vector'], xyz)
    g.set(turn.inputs['Angle'], angle)
    return g.vec('SCALE', turn.outputs[0], scale, -1670, 674)


def _veneer(g, xyz, seed):
    """Use one continuous grain around the radius and across the trim."""
    lay = _lay(g, xyz, seed, cloth=False)
    warp = g.noise(lay, 2.17, 2.2, -1450, 1080, '木纹缓弯')
    drift = g.vec('SCALE', (.073, 0., .025), warp, -1230, 920)
    cut = g.vec('ADD', lay, drift, -1240, 611)
    vec = g.vec('MULTIPLY', cut, (12., 1.5, .76), -1030, 659)
    return g.noise(vec, 4.5, 3., -816, 760, '曲木饰面')


def finishes(b):
    for name, tint, rough, metallic, glow in (
        (RED, '#a51331', .79, 0, 0), (BEECH, '#873c23', .46, 0, 0),
        (ARM, '#d88641', .38, 0, 0), (EDGE, '#b37045', .46, 0, 0),
        (TABLE, '#532924', .38, 0, 0), (DECK, '#c99359', .49, 0, 0),
        (WALL, '#d5ab60', .68, 0, 0), (METAL, '#25242a', .37, .38, 0),
        (GOLD, '#dfad66', .3, .7, 0), (PANEL, '#d2dde9', .77, 0, 0),
        (FLOOR, '#aca8a5', .52, 0, 0), (SHADE, '#c3c4c5', .84, 0, .21),
        (SASH, '#ace6f3', .05, 0, 0), (FIXED, '#d1f4fe', .05, 0, 0),
        (DAYLIGHT, '#111721', .95, 0, 3.27), (FRAME, '#74818c', .36, .44, 0),
        (GASKET, '#272b2d', .66, 0, 0),
        (WINDOW, '#4d7899', .14, .28, 2.18), (SPOT, '#fff7ea', .34, 0, 19.),
        (STRIP, '#fff5e7', .55, 0, 3.8), (SCREEN, '#c7cbd4', .81, 0, 0),
        (TV, '#101821', .184, .21, 0), (LED, '#201f26', .47, 0, 0),
    ):
        mat = b.define(name, tint, rough, metallic)
        p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Emission Strength'].default_value = glow
        if glow:
            p.inputs['Emission Color'].default_value = mat.diffuse_color
            if hasattr(mat.cycles, 'emission_sampling'):
                mat.cycles.emission_sampling = 'NONE'
        if name in (TV, LED, SCREEN, SHADE, WINDOW, SASH, FIXED, FRAME, DAYLIGHT, SPOT, STRIP):
            _surfaces(mat, p, name)
        if name not in (WALL, BEECH, ARM, EDGE, DECK, TABLE, RED, GOLD) or p.inputs['Base Color'].is_linked:
            continue
        g = Graph(mat.node_tree)
        coord = g.node('TexCoord', -2530, 200)
        pos = coord.outputs['Object']
        seed = g.node('ObjectInfo', -2530, -165).outputs['Random']
        offset = g.vec('SCALE', (4.49, 1.08, 2.37), seed, -2310, 52)
        xyz = g.vec('ADD', pos, offset, -2090, 230)
        if name == RED:
            p.inputs['Sheen Tint'].default_value = (.69, .202, .185, 1.)
            p.inputs['Specular IOR Level'].default_value = .12
            # The pressure marks and tufts follow the lay. Keep individual
            # fibres the same size even where the brushing is broad.
            lay = _lay(g, xyz, seed, cloth=True)
            direction = g.vec('MULTIPLY', lay, (1., .75, 2.7), -1450, 820)
            brushed = g.noise(direction, 6.8, 3., -1230, 820, '受压的绒面')
            nap = g.noise(lay, 65., 2.6, -1460, 239, '短绒')
            fibre = g.noise(xyz, 530., 1.8, -1690, -198)
            dye = g.remap(seed, 0., 1., .90, 1.10, -1020, 1200)
            marks = g.remap(brushed, .20, .79, .75, 1.18, -1000, 642)
            lint = g.remap(nap, .23, .72, .88, 1.1, -1220, 16)
            base = g.op('MULTIPLY', marks, dye, -778, 1005)
            value = g.op('MULTIPLY', base, lint, -774, 137)
            g.set(p.inputs['Sheen Weight'], g.remap(brushed, .2, .76, .08, .20, -601, 701))
            g.set(p.inputs['Roughness'], g.remap(brushed, .23, .76, .87, .63, -671, 392))
            # In the concave welt the pile can fill or expose the groove by
            # a fraction of a millimetre. Leave the convex shoulders alone.
            bend = g.node('NewGeometry', -2020, -720, '包缝内弯').outputs['Pointiness']
            delta = g.op('SUBTRACT', bend, .476, -1790, -721)
            fold = g.remap(g.op('ABSOLUTE', delta, 0., -1580, -779), 0., .034, 1., 0., -1360, -783)
            fill = g.remap(brushed, .28, .72, -3., 5., -1380, -310, '缝内倒绒')
            edge = g.op('MULTIPLY', fold, fill, -1160, -623)
            pressed = g.op('MULTIPLY', brushed, 6., -990, -270)
            shape = g.op('ADD', edge, pressed, -937, -540)
            relief = g.op('ADD', fibre, shape, -707, -306)
            g.set(p.inputs['Normal'], g.bump(relief, .24, .00055, -408, -92))
        elif name == BEECH:
            grain = _veneer(g, xyz, seed)
            polish = g.noise(xyz, 7.3, 3., -1120, -116, '漆面擦痕')
            gloss = g.remap(polish, .16, .78, .17, .35, -706, 25)
            stain = g.remap(grain, .19, .8, .74, 1.18, -590, 698)
            tone = g.remap(seed, 0., 1., .89, 1.095, -848, 1168)
            value = g.op('MULTIPLY', stain, tone, -374, 825)
            p.inputs['Coat Weight'].default_value = .39
            g.set(p.inputs['Coat Roughness'], gloss)
            g.set(p.inputs['Roughness'], g.remap(polish, .16, .78, .28, .44, -550, -251))
            g.set(p.inputs['Normal'], g.bump(grain, .13, .00028, -385, -88))
        elif name == EDGE:
            # Thin glue lines run within the rounded trim. UV.v follows
            # the thickness of the board, even at the four corners.
            grain = _veneer(g, xyz, seed)
            phase = g.vec('DOT_PRODUCT', coord.outputs['UV'], (0., 5*tau, 0.), -1420, -9)
            line = g.op('COSINE', phase, 0., -963, 219)
            layers = g.remap(line, -.97, -.28, .60, 1., -741, 128, '夹板层纹')
            cut = g.remap(grain, .21, .79, .70, 1.30, -600, 757, '封边木纤维')
            value = g.op('MULTIPLY', layers, cut, -389, 547)
            p.inputs['Coat Weight'].default_value = .24
            g.set(p.inputs['Coat Roughness'], g.remap(grain, .21, .79, .19, .33, -499, 25))
        elif name == GOLD:
            cut = g.vec('MULTIPLY', xyz, (.43, 1.3, 26.), -1770, 315)
            scuffs = g.noise(cut, 33., 2., -1520, 358, '横向拉丝')
            patina = g.noise(xyz, 15., 3., -1510, -45, '表面氧化')
            reflection = g.remap(scuffs, .24, .75, .24, .55, -1140, 443)
            g.set(p.inputs['Roughness'], reflection)
            g.set(p.inputs['Normal'], g.bump(scuffs, .18, .00012, -600, -80))
            value = g.remap(patina, .26, .74, .5, 1.12, -884, 172)
        else:
            axis = (1., 17., 12.) if name in (DECK, TABLE) else (12., 10., 1.)
            if name == WALL:
                # Each perforated panel is a disconnected cuboid in the shell.
                # Break the grain at its edge, but keep the bore grid in UV.
                sheet = g.node('NewGeometry', -2550, 1030, '单块饰面').outputs['Random Per Island']
                slip = g.vec('SCALE', (2.18, 2.97, 3.74), sheet, -2270, 808)
                sample = g.vec('ADD', xyz, slip, -2040, 742)
                warp = g.noise(sample, 1.63, 2.6, -1840, 1203, '纤维缓弯')
                turn = g.vec('SCALE', (.048, .041, 0), warp, -1600, 975)
                cut = g.vec('ADD', sample, turn, -1400, 732)
                vec = g.vec('MULTIPLY', cut, (8.3, 8.3, .69), -1200, 772)
                grain = g.noise(vec, 4.1, 2.7, -991, 761, '纵切木纹')
                dye = g.remap(sheet, 0., 1., .946, 1.054, -985, 1128, '批次色差')
                stain = g.remap(grain, .22, .81, .86, 1.14, -766, 695)
                value = g.op('MULTIPLY', dye, stain, -520, 611)
                satin = g.remap(grain, .24, .74, .62, .77, -752, 1084, '哑光表层')
                g.set(p.inputs['Roughness'], satin)
                uv = g.node('TexCoord', -1870, -540).outputs['UV']
                # Regular bore pattern fades in the distance to avoid aliasing.
                u = g.vec('DOT_PRODUCT', uv, (tau/.023, 0, 0), -1590, -322)
                v = g.vec('DOT_PRODUCT', uv, (0, tau/.023, 0), -1590, -602)
                a = g.op('COSINE', u, 0, -1290, -322)
                c = g.op('COSINE', v, 0, -1290, -602)
                dots = g.op('ADD', a, c, -1060, -380)
                holes = g.remap(dots, 1.35, 1.78, 1., .22, -830, -380)
                d = g.node('CameraData', -1060, -636).outputs['View Distance']
                fade = g.remap(d, 4., 11., 0., 1., -810, -646)
                relief = g.mix(holes, (.94, .94, .94, 1.), fade, -600, -390)
                value = g.op('MULTIPLY', value, relief, -460, 280)
                g.set(p.inputs['Normal'], g.bump(relief, .44, .003, -314, -303))
            else:
                vec = g.vec('MULTIPLY', xyz, axis, -1360, 400)
                grain = g.noise(vec, 5., 3.4, -1060, 395, '木纹')
                value = g.remap(grain, .2, .8, .79, 1.22, -782, 376)
                p.inputs['Coat Weight'].default_value = .11
                g.set(p.inputs['Normal'], g.bump(grain, .16, .0004, -524, -58))
        if name == DECK:
            # Short-range occlusion for narrow contacts under the plinths.
            ao = g.node('AmbientOcclusion', -988, -457, '台面触地遮蔽')
            ao.samples = 4
            ao.inputs['Distance'].default_value = .32
            contact = g.remap(ao.outputs['AO'], .24, 1., .25, 1., -723, -348)
            value = g.op('MULTIPLY', value, contact, -461, 263)
        g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, value, 1., -262, 236, 'MULTIPLY'))


def _loft(b, rings, mat):
    n = len(rings[0])
    end = n*(len(rings)-1)
    faces = [tuple(reversed(range(n))), tuple(range(end, end+n))]
    for offset in range(0, end, n):
        for i in range(n):
            j = (i+1) % n
            faces.append((offset+i, offset+j, offset+j+n, offset+i+n))
    b.mesh([p for ring in rings for p in ring], faces, mat)


def _round(w, h, r):
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(5):
            a = (i+j/4)*pi/2
            yield x*(w/2-r)+r*cos(a), y*(h/2-r)+r*sin(a)


def _pad(b, x, y, z, w, d, h, r, mat):
    lip = min(.016, h*.28, r*.5)
    _loft(b, [[(x+a, y+c, z+t) for a, c in _round(w-2*k, d-2*k, r-k)]
              for t, k in ((-h/2, lip), (-h/2+lip, 0), (h/2-lip, 0), (h/2, lip))], mat)


def _rear(x, z):
    return .162*(1.035-z)+.031*(x/.235)**2


def _shoulders(width, radius, steps, intervals, inset=0.):
    """Symmetric circular fillets, tangent to the central span at both ends."""
    middle, r = width-radius, radius-inset
    arc = [(middle+r*sin(a), radius-r*cos(a))
           for a in (i*pi/(2*steps) for i in range(steps+1))]
    span = [(-x, h) for x, h in reversed(arc)]
    span.extend((middle*(2*i/intervals-1.), inset) for i in range(1, intervals))
    return span+arc


def _cushion(b, rng, cloth):
    """Across the crown, vary foam set and tension independently of the shell."""
    # Front panel, crown, welt and rear panel. Keep the seam above the
    # plywood lip. Offsets and compressed foam are estimates, in metres.
    profile = (
        (.022, .313), (.077, .317), (.108, .341), (.113, .524),
        (.122, .744), (.115, .908), (.107, .973), (.098, 1.006),
        (.083, 1.024), (.057, 1.033), (.032, 1.033), (.016, 1.027),
        (.006, 1.017), (.004, 1.012), (.005, 1.009), (.003, 1.006),
        (.001, .981), (.001, .907), (.001, .408), (.004, .33))
    crown = rng.uniform(.004, .016)
    lean = rng.uniform(-.004, .004)
    pinch = rng.uniform(-.14, .14)
    depth = rng.uniform(.002, .009)
    radius = rng.uniform(.04, .057)
    width = rng.uniform(.243, .246)
    roll = rng.uniform(-.0018, .0018)
    # Tension at the welting is distinct from the foam shape. Let the
    # seam move gently between the sewn ends without moving the plate.
    slack = cloth.uniform(-.0035, .004)
    phase = cloth.uniform(-pi, pi)
    drift = cloth.uniform(-.0031, .0031)
    tuck = cloth.uniform(-.154, .154)
    take = cloth.uniform(.001, .006)
    span = cloth.uniform(.036, .072)
    rings = []
    for x, edge in _shoulders(width, radius, 12, 16):
        t = x/width
        set_in = depth*exp(-((x-pinch)/.058)**2)
        dent = take*exp(-((x-tuck)/span)**2)
        lift = crown*(1.-t*t)+lean*t-set_in-.67*dent
        pull = slack+.00165*sin(5*t+phase)+drift*t-.56*dent
        ring = []
        for dy, z in profile:
            high = min(1., max(0., (z-.91)/.1))
            seam = exp(-((z-1.008)/.033)**2) if dy < .016 else 0.
            h = z + high*(lift-edge) + max(0., (.40-z)/.09)*edge
            h += seam*pull*(1.-abs(t)**8)
            takeup = high*(roll*t-.34*set_in-.21*dent)
            y = .057+(dy-.057)*(1.-.68*abs(t)**20)+takeup
            ring.append((x, _rear(x, h)+y, h))
        rings.append(ring)
    _loft(b, rings, RED)


def _ply(b):
    """A single bent shell with a rolled outer lip and continuous ply edge."""
    # Keep the old fastening planes (-19, +5 mm). Each ring follows a
    # smaller concentric radius at the corners of the 43 mm roundover.
    points, faces, sides = [], [], []
    section = ((.004, -.019), (.0024, -.019), (.0012, -.01868),
               (.00032, -.0178), (0., -.0166), (0., .0034), (.0016, .005))
    previous, v0 = None, 0.
    start = len(b.f)
    for k, (inset, offset) in enumerate(section):
        v1 = (offset+.019)/.024
        span = _shoulders(.226, .043, 12, 12, inset)
        base = len(points)
        for sign in (-1, 1):
            for x, h in span:
                z = .689+sign*(.284-h)
                points.append((x, _rear(x, z)+offset, z))
        n = len(span)
        ring = list(range(base, base+n))+list(range(base+2*n-1, base+n-1, -1))
        if k in (0, len(section)-1):
            for i in range(base, base+n-1):
                face = (i, i+1, i+1+n, i+n)
                faces.append(face if k == 0 else face[::-1])
        if previous is not None:
            for i, v in enumerate(ring):
                j = (i+1) % len(ring)
                if k in (4, 5):
                    sides.append(len(faces))
                    b.print_uv[start+len(faces)] = [(0., v0), (0., v1), (1., v1), (1., v0)]
                faces.append((previous[i], v, ring[j], previous[j]))
        previous, v0 = ring, v1
    b.mesh(points, faces, BEECH)
    edge = b.slots.setdefault(EDGE, len(b.slots))
    for i in sides:
        b.indices[start+i] = edge


def _plate(b, rng):
    """Brushed plate with an illustrative, per-object index."""
    shift = rng.uniform(-.004, .004)
    height = rng.uniform(.934, .942)
    angle = rng.uniform(-.028, .028)

    def place(u, v, depth):
        x = shift+u*cos(angle)-v*sin(angle)
        z = height+v*cos(angle)+u*sin(angle)
        return x, _rear(x, z)-.019-depth, z

    front = len(b.indices)+1
    _loft(b, [[place(x, z, dy) for x, z in _round(w, h, .002)]
              for dy, w, h in ((-.0015, .059, .022), (.0021, .059, .022),
                               (.003, .057, .02))], GOLD)
    tags.stamp(b, front, _round(.057, .020, .002))
    for u in (-.023, .023):
        b.rod(place(u, 0., .0029), place(u, 0., .0042), .0022, METAL, 8, .0016)
        v = rng.uniform(-pi, pi)
        du, dv = .0014*cos(v), .0014*sin(v)
        b.rod(place(u-du, -dv, .0042), place(u+du, dv, .0042), .00026, GOLD, 4)


def seat(b, variant):
    """Padded seat with raked back, plywood shell, tag and diamond mesh pocket."""
    rng = Random(5610+variant)
    _cushion(b, rng, Random(56040+variant))
    _ply(b)
    _plate(b, rng)
    # A lower cross member connects each shell to its two shared pedestals.
    b.box((0., .214, .352), (.547, .062, .032), METAL)
    for side in (-1, 1):
        x = side*.18
        b.box((x, .167, .37), (.035, .151, .04), METAL)
    _pad(b, 0, .325, .389, .455, .422, .054, .055, BEECH)
    _pad(b, 0, .33, .451, .458, .428, .094, .061, RED)
    # The bag stands slightly proud of the curved shell between two rails.
    def pocket(x, z):
        return (x, _rear(x, z)-.029-.009*(1-(x/.154)**2), z)
    for x in (-.151, .151):
        b.rod(pocket(x, .45), pocket(x, .598), .006, METAL)
        for z in (.45, .598):
            b.rod(pocket(x, z), (x, _rear(x, z)-.011, z), .007, METAL)
    for z in (.45, .598):
        for j in range(4):
            x = -.151+.302*j/4
            b.rod(pocket(x, z), pocket(x+.302/4, z), .004, METAL, 6)
    for sign in (-1, 1):
        for i in range(-6, 12):
            x = -.151+i*.025
            a, c = max(x, -.151), min(x+.148, .151)
            if c-a < .005:
                continue
            p = pocket(sign*a, .45+a-x)
            q = pocket(sign*c, .45+c-x)
            b.rod(p, q, .00225, METAL, 5)


def arm(b):
    """Shared arm, red aisle end, fixed pedestal and open cup holder."""
    b.box((0, .235, .012), (.058, .35, .024), METAL)
    b.box((0, .235, .235), (.053, .289, .43), METAL)
    _pad(b, 0, .267, .468, .061, .45, .316, .023, RED)
    _pad(b, 0, .266, .645, .068, .463, .038, .022, ARM)
    b.rod((-.034, .391, .56), (.034, .391, .56), .013, GOLD, 16)
    b.box((0, .066, .458), (.049, .121, .11), METAL)
    b.cylinder((0, .007, .407), .044, .012, METAL, 20)
    # Roll a single closed lip instead of capping a rod at every segment.
    rim = [(r*cos(i*tau/20), .007+r*sin(i*tau/20), z)
           for i in range(20) for r, z in ((.048, .51), (.044, .514), (.04, .51), (.044, .506))]
    b.mesh(rim, [(4*i+j, 4*((i+1) % 20)+j, 4*((i+1) % 20)+(j+1) % 4,
                  4*i+(j+1) % 4) for i in range(20) for j in range(4)], METAL)
    for i in range(10):
        x, y = .044*cos(i*tau/10), .007+.044*sin(i*tau/10)
        b.rod((x, y, .41), (x, y, .51), .0028, METAL, 6)


def level(row):
    return ((row+1)//2)*.245


def blocks(row):
    # Left rear landing and short lateral banks remain conjectural.
    yield '中', 0., 11, 0.
    for side, key in ((-1, '左'), (1, '右')):
        if side < 0 and row >= 6:
            continue
        yield key, 5.58*side, 3, .14*side


def front_tables(b):
    for _, center, n, angle in blocks(0):
        length = n*WIDTH
        c, s = cos(angle), sin(angle)
        def plank(x, y, z, w, d, h):
            b.box((center+x*c-y*s, -FIRST+x*s+y*c, z), (w, d, h), TABLE, angle)
        plank(0, .872, .745, length, .442, .044)
        plank(0, 1.046, .409, length-.045, .035, .628)
        for x in (-length/2+.02, 0., length/2-.02):
            plank(x, .867, .363, .04, .426, .726)


def tiers(b):
    start = FIRST+.098
    b.box((0, -DEPTH/2, -.09), (2*HALF, DEPTH, .18), FLOOR)
    for i in range(1, ROWS, 2):
        end = start+2*PITCH if i < ROWS-2 else DEPTH
        top = level(i)
        b.box((0, -(start+end)/2, top/2), (HALF*2, end-start, top), FLOOR)
        b.box((0, -start+.004, top-.019), (HALF*2, .013, .038), '#706964')
        for sign in (-1, 1):
            w = 1.24 if sign > 0 or i < 9 else 3.8
            x = sign*(3.22+w/2)
            b.box((x, -start+.16, top-.18375), (w, .32, .1225), FLOOR)
            b.box((x, -start+.322, top-.136), (w, .007, .026), '#716861')
        start = end


def _awning(b, y, width, low, high):
    """Outward tilt from the two 2020 views. Hardware and angle estimated."""
    x = -HALF-.071
    angle = .271
    c, s = cos(angle), sin(angle)
    h = high-low-.008
    half = width/2-.012

    def point(u, v, z):
        # Pivot runs along Y. The free edge travels away from the seats.
        return (x+c*u+s*z, y+v, high-s*u+c*z)

    def part(u, v, z, d, w, height, mat):
        _loft(b, [[point(u+i*d/2, v+j*w/2, z+k*height/2)
                   for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                  for k in (-1, 1)], mat)

    for sign in (-1, 1):
        v = sign*(half-.019)
        part(0., v, -h/2, .038, .038, h, FRAME)
        part(.011, v-sign*.022, -h/2, .016, .006, h-.076, GASKET)
        part(0., 0., -h/2+sign*(h/2-.019), .038, 2*half-.076, .038, FRAME)
        part(.011, 0., -h/2+sign*(h/2-.041), .016, 2*half-.088, .006, GASKET)
        # Pivot pin through the jamb. Each stay bridges the moving stile and
        # fixed reveal, with both ends attached in their local coordinates.
        b.rod(point(0., v-sign*.022, 0.), point(0., v+sign*.040, 0.), .013, METAL, 12)
        b.box((x+.004, y+sign*(half+.030), high), (.036, .034, .062), FRAME)
        joint = sign*(half+.006)
        p = (x+.04, y+joint, high-.40)
        q = point(0., joint, -.84)
        b.rod(p, q, .007, '#929b9e', 10)
        for centre in (p, q):
            a, t, z = centre
            b.rod((a, t-.010, z), (a, t+.010, z), .015, FRAME, 12)
    part(0., 0., -h/2, .006, 2*half-.076, h-.076, SASH)
    part(.031, 0., -h+.019, .024, .050, .031, METAL)
    part(.054, .041, -h+.019, .022, .136, .020, FRAME)


def _low_windows(b):
    # Both photos show one transom over the opening, with a continuous
    # lower rail. The bay widths outside this view are estimates.
    x = -HALF
    top, rail, head = 2.76, 1.18, 2.47
    posts = (3.11, 4.30, 5.64, 6.61, 7.58, 8.55, 9.52)
    # Set diffuse light back from the glass to leave the opening clear.
    b.box((x-.93, -6.31, 1.40), (.022, 14., 4.8), DAYLIGHT)
    for v in posts:
        b.box((x, -v, top/2), (.114, .06, top), FRAME)
        b.box((x+.060, -v, top/2), (.006, .047, top), METAL)
        for sign in (-1, 1):
            b.box((x+.065, -v+sign*.020, top/2), (.004, .006, top), FRAME)
    for i, (a, end) in enumerate(zip(posts, posts[1:])):
        y = -(a+end)/2
        span = end-a-.06
        bars = (.03, rail, head, top-.03) if i == 1 else (.03, rail, top-.03)
        for z in bars:
            b.box((x, y, z), (.096, span, .06), FRAME)
            b.box((x+.052, y, z), (.008, span, .046), METAL)
        for lo, hi in zip(bars, bars[1:]):
            low, high = lo+.03, hi-.03
            if lo == rail and hi == head:
                _awning(b, y, span, low, high)
                continue
            mid, height = (high+low)/2, high-low
            b.box((x-.028, y, mid), (.006, span, height), FIXED)
            for sign in (-1, 1):
                # Dark gasket against glass, recessed from the aluminium cap.
                b.box((x-.018, y+sign*(span/2-.006), mid), (.014, .012, height), GASKET)
                b.box((x-.018, y, mid+sign*(height/2-.006)), (.014, span-.024, .012), GASKET)
        # The roller is raised above the low windows.
        b.box((x+.104, y, top-.0325), (.016, end-a-.014, .065), SHADE)
        b.rod((x+.104, -end+.007, top-.065), (x+.104, -a-.007, top-.065), .013, '#b0a898')


def _right_windows(b, y0, y1, top, count):
    x = HALF
    pitch = (y1-y0)/count
    for i in range(count):
        v = y0+(i+.5)*pitch
        b.box((x+.06, -v, top/2), (.025, pitch, top), WINDOW)
        b.box((x, -v+pitch/2, top/2), (.077, .06, top), METAL)
        for z in (1.06, 2.14):
            b.box((x, -v, z), (.062, pitch, .06), METAL)
        bottom = .56
        if y0 > 9:
            bottom = 1.74+(i % 4)*.078
        b.box((x-.104, -v, (top+bottom)/2), (.016, pitch-.014, top-bottom), SHADE)
        b.rod((x-.104, -v-pitch/2+.007, bottom),
              (x-.104, -v+pitch/2-.007, bottom), .013, '#b0a898')


def shell(b):
    # The blank rear and left landing follow the transport-school preview.
    for j in range(12):
        x = (j-5.5)*HALF/6
        b.box((x, -DEPTH-.057, 3.), (HALF/6-.004, .114, 6.), WALL)
        for k in range(4):
            b.box((x, .058, (k+.5)*1.16), (HALF/6-.004, .116, 1.155), WALL)
    b.box((0, .117, 2.32), (HALF*2, .04, 4.64), '#795b39')
    b.box((0, -.009, .246), (10.45, .036, .118), METAL)
    for side in (-1, 1):
        # Shallow entrance portals either side of the dais.
        x = side*6.28
        b.box((side*HALF, -1.54, 2.5), (.16, 3.08, 5.), WALL)
        b.box((x, -.87, 3.56), (2.14, 1.74, 2.14), WALL)
        b.box((side*7.07, -2.22, 2.4), (.56, 1.70, 4.8), WALL)
        b.box((x, -.046, 1.097), (1.52, .095, 2.194), TABLE)
        for i in (-1, 1):
            b.box((x+i*.356, -.104, 1.07), (.701, .046, 2.14), '#885739')
            b.box((x+i*.076, -.151, 1.08), (.024, .063, .32), GOLD)
        b.box((x, -.05, 2.357), (.39, .048, .12), '#287553')
        b.box((x, -.078, 2.357), (.215, .01, .033), '#d2f9b1')
        b.box((side*7.09, -10.02, 2.91), (.52, .94, 5.82), WALL)
        b.box((side*7.35, -18.58, 3.), (.14, 1.24, 6.), WALL)
    b.box((-HALF, -6.315, 4.), (.14, 6.47, 2.48), WALL)
    b.box((-HALF, -14.24, 3.), (.14, 7.53, 6.), WALL)
    _low_windows(b)
    _right_windows(b, 3.07, 9.55, 5.12, 9)
    _right_windows(b, 10.49, 17.98, 5.78, 9)
    for side in (-1, 1):
        for y in (-3.25, -10.34):
            x = 6.02*side
            z = 2.71 if y > -4 else 3.39
            b.box((x, y, z), (1.786, .085, 1.002), METAL)
            b.box((x, y-.046, z), (1.744, .01, .967), TV)
            b.box((6.63*side, y+.112, z), (.63, .126, .126), METAL)
            b.box((6.51*side, y+.098, z+.98), (.34, .33, .483), METAL, -.27*side)
            b.box((6.75*side, y+.173, z+.98), (.38, .08, .08), METAL)


def ceiling(b):
    # Each transverse light cove follows a shallow camber. The lens adds
    # further apparent curvature in wide-angle photographs.
    b.box((0, -1.67, 4.59), (2*HALF, 3.34, .19), PANEL)
    for y, count in ((-.45, 5), (-2.67, 9)):
        for i in range(count):
            x = 12.*(i/(count-1)-.5)
            b.cylinder((x, y, 4.486), .088, .018, '#ad9a87')
            b.cylinder((x, y, 4.475), .07, .009, SPOT)
    for sign in (-1, 1):
        b.box((sign*7.03, -11.28, 5.36), (.71, 16., 1.10), PANEL)
    b.box((0, -11.27, 5.95), (2*HALF+.1, 16., .19), PANEL)
    for i in range(8):
        y = -3.34-i*1.99
        z = 4.77+.135*i

        def band(front, back, low, high, mat):
            rings = []
            for j in range(25):
                x = (j-12)*.56
                h = z-.215*(x/6.72)**2
                rings.append([(x, y+u, h+v) for u, v in
                              ((back, low), (front, low), (front, high), (back, high))])
            _loft(b, rings, mat)

        band(.005, -1.79, -.052, .06, PANEL)
        band(.014, -.09, -.18, .05, PANEL)
        band(-1.82, -1.99, .015, .09, STRIP)
        band(-1.79, -1.82, -.047, .1, PANEL)
        for j in range(10):
            x = (j-4.5)*1.37
            h = z-.215*(x/6.72)**2
            b.cylinder((x, y-1.9, h-.003), .086, .038, '#ac9f91', 16)
            b.cylinder((x, y-1.9, h-.024), .07, .011, SPOT, 16)


def dais(b):
    # Rounded apron corners, a narrow dark plinth and a separate deck finish.
    _pad(b, 0, -1.575, .086, 10.36, 3.15, .172, .47, FLOOR)
    _pad(b, 0, -1.575, .181, 10.39, 3.15, .018, .47, DECK)
    b.box((0, -.09, 2.42), (3.60, .065, 2.28), METAL)
    b.box((0, -.127, 2.42), (3.49, .013, 2.17), SCREEN)
    b.box((0, -.085, 3.61), (3.88, .17, .097), PANEL)
    b.box((0, -.078, 4.071), (8.65, .148, .81), METAL)
    b.box((0, -.155, 4.071), (8.57, .009, .73), LED)

    # White data projector, lens and bracket. Blank screens at all angles.
    b.cylinder((0, -7.16, 4.118), .028, 1.586, PANEL)
    b.box((0, -7.16, 3.316), (.32, .185, .052), '#989894')
    _pad(b, 0, -7.16, 3.216, .554, .404, .15, .034, PANEL)
    b.rod((-.14, -6.958, 3.212), (-.14, -6.91, 3.212), .058, METAL, 20)
    for i in range(16):
        b.box((.012+i*.014, -7.364, 3.215), (.006, .004, .062), '#afa9a5')

    from yibin_lecture_stage import furniture
    furniture(b)


def _foliage(b, name, tint, transmission):
    """In blade UVs, U follows the midrib and V spans the two margins."""
    mat = b.define(name, tint, .39)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return name
    g = Graph(mat.node_tree)
    coords = g.node('TexCoord', -1640, 460)
    split = g.node('SeparateXYZ', -1420, 460)
    g.set(split.inputs[0], coords.outputs['UV'])
    side = g.op('ABSOLUTE', split.outputs['Y'], 0., -1210, 400)
    midrib = g.remap(side, .008, .066, 1., 0., -994, 428, '主脉')
    tip = g.remap(split.outputs['X'], .14, 1., .68, 1.18, -999, 702)
    wax = g.noise(coords.outputs['Object'], 37., 2.4, -1190, 90, '叶表')
    shade = g.remap(wax, .19, .79, .54, 1.35, -940, 93)
    value = g.op('MULTIPLY', shade, tip, -717, 495)
    green = g.mix(mat.diffuse_color, value, 1., -490, 545, 'MULTIPLY')
    color = g.mix(green, (.15, .235, .036, 1.), midrib, -257, 565)
    g.set(p.inputs['Base Color'], color)
    # Small ridges run obliquely from the midrib towards each margin.
    pitch = g.op('MULTIPLY', side, .136, -1268, -349)
    slope = g.op('SUBTRACT', split.outputs['X'], pitch, -1088, -345)
    ribs = g.op('SINE', g.op('MULTIPLY', slope, 59., -920, -343), 0., -724, -348)
    relief = g.op('ADD', midrib, g.op('MULTIPLY', ribs, .16, -526, -313), -345, -248)
    g.set(p.inputs['Normal'], g.bump(relief, .59, .00074, -151, -103))
    g.set(p.inputs['Roughness'], g.remap(wax, .19, .79, .19, .44, -580, 100))
    p.inputs['Specular IOR Level'].default_value = .42

    # Trace diffuse transmission once through the closed blade. Its exit
    # face contributes no second layer of pigment or extra shadow.
    light = g.node('BsdfTranslucent', 66, 692, '叶片透光')
    g.set(light.inputs['Color'], g.mix(color, (2., 1.73, 1.22, 1.), 1., -165, 822, 'MULTIPLY'))
    scatter = g.node('MixShader', 364, 467)
    g.set(scatter.inputs[0], transmission)
    g.set(scatter.inputs[1], p.outputs[0])
    g.set(scatter.inputs[2], light.outputs[0])
    inner = g.node('NewGeometry', 369, 883).outputs['Backfacing']
    clear = g.node('BsdfTransparent', 380, 229)
    mix = g.node('MixShader', 604, 513)
    g.set(mix.inputs[0], inner)
    g.set(mix.inputs[1], scatter.outputs[0])
    g.set(mix.inputs[2], clear.outputs[0])
    out = next(n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    out.location = (830, 525)
    g.set(out.inputs[0], mix.outputs[0])
    return name


def pots(b):
    """Two narrow crowns in the 2020 views. Species and dimensions estimated."""
    from mathutils.bvhtree import BVHTree

    rng = Random(56)
    variation = Random(5602)
    glaze = 'Y56 · 乳白釉盆'
    porcelain = b.define(glaze, '#c8c6bc', .29)
    p = next(n for n in porcelain.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Coat Weight'].default_value = .26
    p.inputs['Coat Roughness'].default_value = .19
    young = (_foliage(b, 'Y56 · 新叶', '#608735', .28),
             _foliage(b, 'Y56 · 浅绿叶', '#487633', .24))
    mature = (_foliage(b, 'Y56 · 深绿叶', '#204626', .15),
              _foliage(b, 'Y56 · 成叶', '#305929', .18),
              _foliage(b, 'Y56 · 向阳叶', '#396731', .19))

    # Sweep a petiole into a cambered blade, matching triangulation on
    # either side of the thin skin even where a margin curls out of plane.
    outline = ((0., .025), (.13, .032), (.23, .48), (.36, .83), (.49, 1.),
               (.63, .96), (.76, .74), (.88, .42), (.965, .12), (1., .016))
    section = ((-1., 0.), (-.46, -.72), (0., -1.), (.46, -.72),
               (1., 0.), (.46, .72), (0., 1.), (-.46, .72))
    uv = [(s, c) for s, _ in outline for c, _ in section]
    n = len(section)
    end = len(uv)-n
    faces = [tuple(reversed(range(n))), tuple(range(end, end+n))]
    for offset in range(0, end, n):
        for i in range(n):
            a, c = offset+i, offset+(i+1) % n
            if i < n//2:
                faces.extend(((a, c, c+n), (a, c+n, a+n)))
            else:
                faces.extend(((a, c, a+n), (c, c+n, a+n)))
    blade = [tri for tri in faces if min(tri) >= n]
    face_uv = [tuple(uv[i] for i in f) for f in faces]

    def place():
        # Fit leaves after the canes and branches. Check the pot too so
        # downward-facing leaves can overhang the lip without cutting it.
        wood = BVHTree.FromPolygons(b.v, b.f[start:])
        placed = []
        for origin, verts, mat in leaves:
            x, y, z = origin
            for angle, scale in ((0., 1.), (.52, 1.), (-.52, 1.), (1.03, .93),
                                 (-1.03, .93), (.21, .82), (-.21, .82),
                                 (.79, .78), (-.79, .78), (0., .62)):
                u, v = scale*cos(angle), scale*sin(angle)
                shape = [(x+px*u-py*v, y+px*v+py*u, z+pz*scale) for px, py, pz in verts]
                if wood.overlap(BVHTree.FromPolygons(shape, blade)):
                    continue
                tree = BVHTree.FromPolygons(shape, faces)
                if not any(tree.overlap(other) for other in reversed(placed)):
                    for j, coords in enumerate(face_uv, len(b.f)):
                        b.print_uv[j] = coords
                    b.mesh(shape, faces, mat)
                    placed.append(tree)
                    break

    def spray(nodes, angle, count):
        for j in range(count):
            t = (j+rng.uniform(.45, .95))/count*(len(nodes)-1)
            k = int(t)
            p, q = nodes[k:k+2]
            xyz = tuple(a+(c-a)*(t-k) for a, c in zip(p, q))
            a = angle+(-1)**j*rng.uniform(.52, 1.73)*(1.-.63*j/count)
            u, v = cos(a), sin(a)
            new = j >= count-2 and xyz[2] > 1.23
            length = rng.uniform(.129, .179) if new else rng.uniform(.155, .238)
            width = length*rng.uniform(.197, .282)
            bend = rng.uniform(-.047, .047)
            roll = rng.uniform(-.76, .76)
            twist = rng.uniform(-.73, .73)
            curl = rng.uniform(-.41, .09)
            lift = rng.uniform(.086, .193)
            fall = rng.uniform(-.078, .025) if new else rng.uniform(.051, .164)
            mat = rng.choice(young if new else mature)
            # Some blades stay broad until just before the tip while
            # others taper early. Vary the roll independently of the fork.
            fullness = variation.uniform(.47, 1.13)
            turn = variation.uniform(-.45, .45)
            bend_power = variation.uniform(2.05, 2.95)
            verts = []
            for s, weight in outline:
                if .14 < s < 1.:
                    weight = weight**fullness
                w = weight*width
                h = lift*s-(lift+fall)*s**bend_power
                wave = .14*sin(3*pi*s+roll)
                for c, thickness in section:
                    lateral = bend*s*s+w*c
                    dz = w*(c*(roll+twist*s+turn*sin(1.5*pi*s))+c*c*weight*(curl+wave))
                    dz += thickness*(.0011 if s < .14 else .00057)
                    verts.append((u*length*s-v*lateral, v*length*s+u*lateral, h+dz))
            leaves.append((xyz, verts, mat))

    def shoot(nodes, base, tip, mat, sides):
        # Every node is higher than the previous one. The same nodes
        # locate both the continuous taper and its branching points.
        rings = []
        for i, (x, y, z) in enumerate(nodes):
            r = base+(tip-base)*i/(len(nodes)-1)
            rings.append([(x+r*cos(j*tau/sides), y+r*sin(j*tau/sides), z)
                          for j in range(sides)])
        _loft(b, rings, mat)

    for sign in (-1, 1):
        x, y = sign*4.81, -1.37
        # A continuous flare with a shallow lower collar, rounded heel
        # and a turned lip. Close the same profile across the potting mix.
        profile = ((STAGE, .133), (.192, .138), (.196, .142), (.201, .144),
                   (.209, .145), (.241, .146), (.290, .149), (.333, .153),
                   (.339, .1534), (.342, .153), (.344, .152), (.346, .1522),
                   (.348, .1535), (.351, .1546), (.356, .1554), (.425, .165),
                   (.494, .176), (.552, .186), (.605, .197), (.647, .207),
                   (.666, .212), (.670, .214), (.674, .218), (.678, .221),
                   (.682, .222), (.686, .2218), (.690, .220), (.693, .217),
                   (.695, .213), (.696, .209), (.695, .205), (.692, .201),
                   (.688, .199), (.681, .198), (.654, .193), (.662, .134),
                   (.666, .061))
        start = len(b.f)
        sides = 72
        _loft(b, [[(x+r*cos(i*tau/sides), y+r*sin(i*tau/sides), z) for i in range(sides)]
                  for z, r in profile], glaze)
        soil = b.slots.setdefault('#413225', len(b.slots))
        b.indices[start+1] = soil
        b.indices[-2*sides:] = [soil]*(2*sides)

        # The left plant spreads towards the door. The right one is taller
        # in both photographs. The lowest branches hide most of the canes.
        leaves = []
        phase = rng.uniform(0., tau)
        for i in range(4):
            a = phase+i*tau/3+rng.uniform(-.27, .27)
            u, v = cos(a), sin(a)
            root = rng.uniform(.071, .106) if i else .013
            lean = rng.uniform(.074, .127) if i else .056
            height = rng.uniform(1.34, 1.53) if i else 1.687
            if sign > 0:
                height += .154
            fork = rng.uniform(.731, .774)
            bow = rng.uniform(-.058, .058)
            stem = []
            for j in range(8):
                t = j/7
                d, w = root+lean*t*t, bow*sin(pi*t)
                z = fork+(height-fork)*(j-1)/6 if j else .631
                drift = -.164*sin(pi*t*t) if sign < 0 else .025*t
                stem.append((x+u*d-v*w+drift, y+v*d+u*w, z))
            shoot(stem, .015, .0035, '#56482d', 8)
            for j, (px, py, pz) in enumerate(stem[1:7]):
                az = a+(2.4*j if not i else (-1)**j*rng.uniform(.36, 1.35))
                reach = rng.uniform(.148, .199)+(.035 if sign < 0 else .102)*sin(pi*j/5)
                rise = rng.uniform(.114, .196)
                curve = rng.uniform(-.46, .46)
                twig = [(px+reach*t*cos(az+curve*t), py+reach*t*sin(az+curve*t),
                         pz+rise*t*(.64+.36*t)) for t in (0., .33, .67, 1.)]
                shoot(twig, .006, .0024, '#444a26', 6)
                spray(twig, az+curve, rng.randint(9, 12))
            spray(stem[1:], a, 31)
        place()
