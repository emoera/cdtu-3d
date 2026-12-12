"""Shrubs beside the activity centre stair, local facade coordinates in metres.

TJAD photos 024 and 026 (Y03) show fine, woody growth in the stepped beds,
with exposed tan canes below green tips. The narrow leaves, growth habits
and dimensions are estimates. Broad emergent leaves belong down in the lake.
"""
from math import cos, sin, tau
from random import Random

# Mature, medium, new and sun-dried leaves, then exposed woody growth.
_TONES = ('#54673b', '#718348', '#99a661', '#a28751', '#99794d')


def materials(b):
    for i, colour in enumerate(_TONES):
        woody = i == 4
        m = b.define('quay_stem' if woody else 'quay_leaf'+str(i), colour, .77 if woody else .57)
        if b.lod == 2 or not getattr(m, 'node_tree', None):
            continue
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        from lookdev import Graph
        g = Graph(m.node_tree)
        pos = g.node('TexCoord', -1410, 210).outputs['Object']
        island = g.node('NewGeometry', -1240, 517).outputs['Random Per Island']
        pigment = g.noise(pos, 7.6, 2.5, -1130, 148, '枝叶色斑')
        batch = g.remap(island, 0., 1., .8, 1.23, -887, 493)
        tint = g.remap(pigment, .28, .72, .79, 1.19, -845, 214)
        gain = g.op('MULTIPLY', batch, tint, -612, 387)
        tone = g.vec('SCALE', m.diffuse_color[:3], gain, -356, 366)
        g.set(p.inputs['Base Color'], tone)
        p.inputs['Specular IOR Level'].default_value = .19
        if woody:
            continue
        m['soft_fabric'] = True
        back = g.node('BsdfTranslucent', 51, -250, '薄叶透光')
        g.set(back.inputs[0], tone)
        mix = g.node('MixShader', 346, 260)
        for j,value in enumerate((.27, p.outputs[0], back.outputs[0])):
            g.set(mix.inputs[j], value)
        out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
        out.location = (589, 229)
        g.set(out.inputs[0], mix.outputs[0])


def _between(a, b, t):
    return tuple(u+(v-u)*t for u,v in zip(a,b))


def _leaf(f, p, a, length, pitch, half, twist, tone):
    """Small elliptical leaf, with a skewed tip and arched centre line."""
    x,y,z = p
    c,s = cos(a),sin(a)
    reach,rise = length*cos(pitch),length*sin(pitch)
    def point(t, side):
        u = half*side
        return f.pt(x+c*t*reach-s*u, y+s*t*reach+c*u,
                    z+t*rise+u*twist+.49*length*t*(1.-t))
    if f.lod:
        verts = [point(0,0),point(.49,1),point(.55,-1),point(1,.12)]
        faces = [(0,1,2),(2,1,3)]
    else:
        verts = [point(0,0),point(.29,.79),point(.33,-.86),
                 point(.68,.94),point(.73,-.82),point(1,.19)]
        faces = [(0,1,2),(2,1,3,4),(4,3,5)]
    f.b.mesh(verts, faces, 'quay_leaf'+str(tone))


def _spray(f, rng, fork, tip, count, aged):
    u = rng.uniform
    a = u(0.,tau)
    for k in range(count):
        t = (k+u(.35,.98))/count
        a += u(2.08,3.03)
        p = _between(fork, tip, t)
        length = u(.092,.166)*(1.-.25*t)
        tone = rng.choice((1,1,2,2,2)) if t>.77 else rng.choice((0,0,1,1,1,2))
        if aged and rng.random() > .55:
            tone = 3
        _leaf(f, p, a, length, u(-.37,.86)+.44*t, length*u(.115,.207), u(-.92,.92), tone)


def _crown(f, rng, root, height, spread, bounds):
    x,y,z = root
    left,right,start,end = bounds
    u = rng.uniform
    phase = u(0.,tau)
    dry = u(.01,.34)
    for j in range(rng.randint(10,14) if not f.lod else rng.randint(6,9)):
        a = phase+2.4*j+u(-.39,.39)
        radius = u(.16,1.)
        h = max(.4,height*u(.84,1.15)*(1.-.293*radius**2))
        # Keep the base within the stone lips. Constrain growth on the
        # uphill side against the next wall and on the left by the glass.
        def node(angle, r, lift):
            gap = .11 if lift<.5 else -.16
            return (min(right-gap,max(left+.108, x+spread*r*cos(angle))),
                    min(end-gap,max(start+.182, y+spread*r*sin(angle))), z+lift*h)
        foot = node(a,.137,0.)
        fork = node(a+u(-.3,.3),radius*.58,max(.19/h,u(.32,.46)))
        top = node(a+u(-.31,.31),radius,1.)
        side = node(a+rng.choice((-1,1))*u(.42,1.22),radius*u(.68,1.1),u(.62,.96))
        for p,q,r,s in ((foot,fork,.009,.005),(fork,top,.005,.0016),(fork,side,.004,.001)):
            f.b.rod(f.pt(*p), f.pt(*q), r, 'quay_stem', 3, s)
        aged = rng.random() < dry
        _spray(f,rng,fork,top,10 if not f.lod else 8,aged)
        _spray(f,rng,fork,side,7 if not f.lod else 5,aged)


def _web_crown(f, rng, root, height, spread, bounds):
    """A low irregular mound with two exposed shoots. 24 triangles per shrub."""
    x,y,z = root
    left,right,start,end = bounds
    phase = rng.uniform(0.,tau)
    rings = []
    for t,r,gap in ((.45,1.,.11),(.83,.83,-.1)):
        row = []
        for j in range(5):
            a = phase+j*tau/5
            w = spread*r*rng.uniform(.86,1.17)
            row.append((min(right-gap,max(left+.11,x+w*cos(a))),
                        min(end-gap,max(start+.129,y+w*sin(a))),
                        z+height*(t+rng.uniform(-.085,.085))))
        rings.append(row)
    foot = f.pt(*root)
    tip = f.pt(x,y,z+height)
    for i in range(5):
        a,b = (f.pt(*p) for p in (rings[0][i],rings[0][i-1]))
        c,d = (f.pt(*p) for p in (rings[1][i],rings[1][i-1]))
        f.b.face([foot,b,a], 'quay_stem' if i==1 else 'quay_leaf0')
        f.b.face([a,b,d,c], rng.choice(('quay_leaf0','quay_leaf1')))
        f.b.face([c,d,tip], rng.choice(('quay_leaf1','quay_leaf2')))
    for j in (1,3):
        _leaf(f,rings[1][j],phase+j*tau/5,.152,.86,.031,.4,2)


def bed(f, x, t, top, width, depth, index):
    """Keep the spacing across the bed close to the spacing down the stair."""
    seed = Random(8219+index*107)
    nx = max(1,round(width/.58))
    ny = max(1,round(depth/(.58 if f.lod==2 else .49)))
    vigour = seed.uniform(.87,1.08)
    col_pitch,row_pitch = width/nx,depth/ny
    shoot = _web_crown if f.lod==2 else _crown
    bounds = x-width/2,x+width/2,t-depth/2,t+depth/2
    for j in range(ny):
        for i in range(nx):
            stagger = .092 if i%2 else -.092
            dx = col_pitch*(i+.5-nx*.5+seed.uniform(-.09,.09))
            dy = row_pitch*(j+.5-ny*.5+stagger+seed.uniform(-.056,.056))
            p = (x+dx, t+dy, top-.018)
            h = vigour*seed.uniform(.572,.76)
            spread = seed.uniform(.31,.432)
            # Isolate random streams so changing the number of leaves
            # never rearranges the adjacent shrubs or the other beds.
            rng = Random(seed.getrandbits(32))
            shoot(f, rng, p, h, spread, bounds)
