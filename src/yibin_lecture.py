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
SPOT = 'Y56 · 筒灯'
STRIP = 'Y56 · 灯槽'
SCREEN = 'Y56 · 主幕'
TV = 'Y56 · 侧屏'
LED = 'Y56 · 横屏'
FLOOR = 'Y56 · 灰色地面'


def _surfaces(mat, p, name):
    g = Graph(mat.node_tree)
    pos = g.node('TexCoord', -1610, 220).outputs['Object']
    if name == SASH:
        output = next(n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
        pane = g.node('BsdfTransparent', -425, 260, '上悬扇透光')
        pane.inputs[0].default_value = (.966, .985, 1., 1.)
        mix = g.node('MixShader', 337, 212)
        mix.inputs[0].default_value = .055
        g.set(mix.inputs[1], pane.outputs[0])
        g.set(mix.inputs[2], p.outputs[0])
        g.set(output.inputs[0], mix.outputs[0])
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


def finishes(b):
    for name, tint, rough, metallic, glow in (
        (RED, '#a51331', .79, 0, 0), (BEECH, '#873c23', .46, 0, 0),
        (ARM, '#d88641', .38, 0, 0), (EDGE, '#b37045', .46, 0, 0),
        (TABLE, '#532924', .38, 0, 0), (DECK, '#c99359', .49, 0, 0),
        (WALL, '#d5ab60', .68, 0, 0), (METAL, '#25242a', .37, .38, 0),
        (GOLD, '#dfad66', .3, .7, 0), (PANEL, '#d2dde9', .77, 0, 0),
        (FLOOR, '#aca8a5', .52, 0, 0), (SHADE, '#c3c4c5', .84, 0, .21),
        (SASH, '#7a98ae', .136, .18, 0),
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
        if name in (TV, LED, SCREEN, SHADE, WINDOW, SASH, SPOT, STRIP):
            _surfaces(mat, p, name)
        if name not in (WALL, BEECH, ARM, EDGE, DECK, TABLE, RED, GOLD) or p.inputs['Base Color'].is_linked:
            continue
        g = Graph(mat.node_tree)
        pos = g.node('TexCoord', -2530, 200).outputs['Object']
        seed = g.node('ObjectInfo', -2530, -165).outputs['Random']
        offset = g.vec('SCALE', (4.49, 1.08, 2.37), seed, -2310, 52)
        xyz = g.vec('ADD', pos, offset, -2090, 230)
        if name == RED:
            p.inputs['Sheen Tint'].default_value = (.69, .202, .185, 1.)
            p.inputs['Specular IOR Level'].default_value = .12
            # The pressure on the pile is broader than the fibre bump.
            direction = g.vec('MULTIPLY', xyz, (1., .75, 2.7), -1820, 305)
            brushed = g.noise(direction, 6.8, 3., -1570, 371, '受压的绒面')
            nap = g.noise(xyz, 65., 2.6, -1550, 49, '短绒')
            fibre = g.noise(xyz, 530., 1.8, -1540, -260)
            dye = g.remap(seed, 0., 1., .90, 1.10, -1270, 778)
            marks = g.remap(brushed, .20, .79, .77, 1.16, -1270, 437)
            lint = g.remap(nap, .23, .72, .88, 1.1, -1220, 16)
            base = g.op('MULTIPLY', marks, dye, -1000, 526)
            value = g.op('MULTIPLY', base, lint, -774, 137)
            g.set(p.inputs['Sheen Weight'], g.remap(brushed, .2, .76, .08, .20, -601, 701))
            g.set(p.inputs['Roughness'], g.remap(brushed, .23, .76, .87, .63, -671, 392))
            g.set(p.inputs['Normal'], g.bump(fibre, .24, .00055, -408, -92))
        elif name == BEECH:
            # Curved gloss-lacquered wood. The large blooms are reflected
            # room lights, broken up by changes in grain and surface wear.
            warp = g.noise(xyz, 2.17, 2.2, -1770, 655, '木纹缓弯')
            drift = g.vec('SCALE', (.073, 0., .025), warp, -1520, 570)
            cut = g.vec('ADD', xyz, drift, -1310, 411)
            vec = g.vec('MULTIPLY', cut, (12., 1.5, .76), -1100, 443)
            grain = g.noise(vec, 4.5, 3., -886, 534, '曲木饰面')
            polish = g.noise(xyz, 7.3, 3., -1120, -116, '漆面擦痕')
            gloss = g.remap(polish, .16, .78, .17, .35, -706, 25)
            stain = g.remap(grain, .19, .8, .74, 1.18, -660, 528)
            tone = g.remap(seed, 0., 1., .89, 1.095, -850, 844)
            value = g.op('MULTIPLY', stain, tone, -465, 563)
            p.inputs['Coat Weight'].default_value = .39
            g.set(p.inputs['Coat Roughness'], gloss)
            g.set(p.inputs['Roughness'], g.remap(polish, .16, .78, .28, .44, -550, -251))
            g.set(p.inputs['Normal'], g.bump(grain, .13, .00028, -385, -88))
        elif name == EDGE:
            # Thin glue lines run within the rounded trim. UV.v follows
            # the thickness of the board, even at the four corners.
            uv = g.node('TexCoord', -1390, 260).outputs['UV']
            phase = g.vec('DOT_PRODUCT', uv, (0., 5*tau, 0.), -1170, 245)
            line = g.op('COSINE', phase, 0., -963, 219)
            value = g.remap(line, -.97, -.28, .60, 1., -761, 330, '夹板层纹')
            p.inputs['Coat Weight'].default_value = .24
            p.inputs['Coat Roughness'].default_value = .26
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


def _glazing(b, side, y0, y1, top, count):
    x = HALF*side
    pitch = (y1-y0)/count
    for i in range(count):
        v = y0+(i+.5)*pitch
        b.box((x+side*.06, -v, top/2), (.025, pitch, top), WINDOW)
        b.box((x, -v+pitch/2, top/2), (.077, .06, top), METAL)
        for z in ((1.26, 2.39) if side < 0 else (1.06, 2.14)):
            b.box((x, -v, z), (.062, pitch, .06), METAL)
        # One top-hung sash seen at the low windows in both photographs.
        if side < 0 and i == 2:
            for sign in (-1, 1):
                y = -v+sign*(pitch/2-.047)
                b.rod((x, y, 2.35), (x+.21, y, 1.295), .029, METAL, 8)
                b.rod((x+.08, y, 1.948), (x+.18, y, 1.457), .008, '#888b8b')
                b.box((x+.051, y, 2.34), (.071, .128, .043), METAL)
            span = pitch/2-.055
            _loft(b, [[(x+dx+u, -v+w, z) for u, w in
                      ((-.003, -span), (.003, -span), (.003, span), (-.003, span))]
                      for dx, z in ((.21, 1.295), (0., 2.35))], SASH)
            b.box((x+.207, -v, 1.297), (.048, pitch-.056, .058), METAL)
            b.box((x+.19, -v, 1.296), (.107, .109, .023), METAL)
        # Visible opening stays below the head panel on the left.
        bottom = .56 if side > 0 else top-.065
        if y0 > 9:
            bottom = 1.74+(i % 4)*.078
        b.box((x-side*.104, -v, (top+bottom)/2), (.016, pitch-.014, top-bottom), SHADE)
        b.rod((x-side*.104, -v-pitch/2+.007, bottom),
              (x-side*.104, -v+pitch/2-.007, bottom), .013, '#b0a898')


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
    _glazing(b, -1, 3.07, 9.55, 2.76, 8)
    _glazing(b, 1, 3.07, 9.55, 5.12, 9)
    _glazing(b, 1, 10.49, 17.98, 5.78, 9)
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


def pots(b):
    """Both 2020 views show narrow crowns with low leaves reaching the rim."""
    from itertools import combinations
    from mathutils.bvhtree import BVHTree

    rng = Random(56)
    glaze = 'Y56 · 乳白釉盆'
    b.define(glaze, '#c8c6bc', .29)

    class Crown:
        """Queue leaf lofts until all the stems of this plant are in place."""
        def __init__(self):
            self.leaves = []
            self.start = len(b.f)

        def mesh(self, verts, faces, mat):
            self.leaves.append((verts, faces, mat))

        def place(self):
            wood = BVHTree.FromPolygons(b.v, b.f[self.start:])
            placed = []
            # Turn about the petiole, shorten if crowded and omit a leaf
            # if it would still intersect another blade or a woody shoot.
            for verts, faces, mat in self.leaves:
                x, y, z = (sum(c)/4 for c in zip(*verts[:4]))
                # Cover either diagonal of each quad when testing overlaps.
                tris = [tri for f in faces for tri in combinations(f, 3)]
                blade = [tri for tri in tris if min(tri) >= 4]
                for angle, scale in ((0., 1.), (.52, 1.), (-.52, 1.), (1.03, .93),
                                     (-1.03, .93), (.21, .82), (-.21, .82),
                                     (.79, .78), (-.79, .78), (0., .62)):
                    u, v = scale*cos(angle), scale*sin(angle)
                    shape = [(x+(px-x)*u-(py-y)*v, y+(px-x)*v+(py-y)*u,
                              z+(pz-z)*scale) for px, py, pz in verts]
                    if wood.overlap(BVHTree.FromPolygons(shape, blade, all_triangles=True)):
                        continue
                    tree = BVHTree.FromPolygons(shape, tris, all_triangles=True)
                    if not any(tree.overlap(other) for other in reversed(placed)):
                        b.mesh(shape, faces, mat)
                        placed.append(tree)
                        break

    def spray(nodes, angle, count):
        # Alternate leaves along the shoot. Petiole, folded blade and
        # drooping tip form one closed section sweep per leaf.
        for j in range(count):
            t = (j+rng.uniform(.45, .95))/count*(len(nodes)-1)
            k = int(t)
            p, q = nodes[k:k+2]
            x, y, z = (a+(c-a)*(t-k) for a, c in zip(p, q))
            a = angle+(-1)**j*rng.uniform(.52, 1.73)*(1.-.63*j/count)
            u, v = cos(a), sin(a)
            young = j >= count-2 and z > 1.18
            length = rng.uniform(.115, .172) if young else rng.uniform(.154, .224)
            width = length*rng.uniform(.20, .32)
            bend = rng.uniform(-.039, .039)
            roll = rng.uniform(-.61, .61)
            lift = rng.uniform(.065, .167)
            fall = rng.uniform(-.051, .041) if young else rng.uniform(.057, .155)
            fall = min(fall, z-.707)
            leaf = rng.choice(('#3d7036', '#547a37') if young else
                              ('#204425', '#225332', '#285b31', '#386533'))
            rings = []
            for s, w in ((0., .002), (.14, .0025), (.36, .76*width),
                         (.61, width), (.84, .67*width), (1., .001)):
                h = z+lift*s-(lift+fall)*s**3
                rings.append([(x+u*length*s-v*(bend*s*s+w*c),
                               y+v*length*s+u*(bend*s*s+w*c),
                               h+w*(c*roll-.16*abs(c))+dz)
                              for c, dz in ((-1, 0), (0, -.001), (1, 0), (0, .001))])
            _loft(crown, rings, leaf)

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
        # One closed profile from the recessed foot up over the rolled
        # rim and down into the soil. No coincident disks at the lip.
        profile = ((STAGE, .132), (.198, .136), (.202, .146), (.208, .151),
                   (.223, .152), (.229, .149), (.237, .148), (.26, .149),
                   (.358, .159), (.372, .159), (.379, .156), (.385, .157),
                   (.393, .164), (.408, .168), (.535, .191), (.617, .209),
                   (.654, .215), (.662, .214), (.666, .221), (.672, .227),
                   (.682, .229), (.69, .226), (.695, .22), (.696, .212),
                   (.693, .205), (.686, .201), (.654, .196), (.662, .134),
                   (.666, .061))
        start = len(b.indices)
        sides = 32
        _loft(b, [[(x+r*cos(i*tau/sides), y+r*sin(i*tau/sides), z) for i in range(sides)]
                  for z, r in profile], glaze)
        soil = b.slots.setdefault('#413225', len(b.slots))
        b.indices[start+1] = soil  # Top cap and two inner annuli.
        b.indices[-2*sides:] = [soil]*(2*sides)

        # A taller leader and three shorter canes arise at separate
        # roots. Exact habit, leaf shapes and ceramic profile are estimates.
        crown = Crown()
        phase = rng.uniform(0., tau)
        for i in range(4):
            a = phase+i*tau/3+rng.uniform(-.27, .27)
            u, v = cos(a), sin(a)
            root = rng.uniform(.071, .106) if i else .013
            lean = rng.uniform(.072, .132) if i else .056
            height = rng.uniform(1.24, 1.53) if i else rng.uniform(1.64, 1.72)
            fork = rng.uniform(.783, .848)
            bow = rng.uniform(-.058, .058)
            stem = []
            for j in range(8):
                t = j/7
                d, w = root+lean*t*t, bow*sin(pi*t)
                z = fork+(height-fork)*(j-1)/6 if j else .631
                stem.append((x+u*d-v*w, y+v*d+u*w, z))
            shoot(stem, .017, .004, '#56482d', 8)
            for j, (px, py, pz) in enumerate(stem[1:6]):
                az = a+(2.4*j if not i else (-1)**j*rng.uniform(.36, 1.35))
                reach = rng.uniform(.141, .226)
                rise = rng.uniform(.103, .203)
                curve = rng.uniform(-.46, .46)
                twig = [(px+reach*t*cos(az+curve*t), py+reach*t*sin(az+curve*t),
                         pz+rise*t*(.64+.36*t)) for t in (0., .33, .67, 1.)]
                shoot(twig, .007, .0026, '#444a26', 6)
                spray(twig, az+curve, rng.randint(8, 10))
            spray(stem[-3:], a, 8)
        crown.place()
