"""Bocui Lake timber walk, in survey metres. See docs/yibin/lake-walk.md.

A–E follow the two aerial photographs. The longer southern return spans
the extra water in the model. Both paths end on existing paving edges.
"""
from math import atan2, ceil, hypot


def _paving(x, a, b):
    return x, a[1] + (b[1]-a[1])*(x-a[0])/(b[0]-a[0])


SOUTH = (26.463, 47.380), (46.306, 60.273)
NORTH = (28.805, 130.794), (43.379, 140.509)
BENDS = ((51.10, 95.95), (53.03, 100.24), (45.52, 105.36),
         (47.63, 110.28), (40.24, 115.30))
PATH = (_paving(44.30, *SOUTH), (48.60, 71.80), (49.40, 79.30),
        (56.00, 92.50), *BENDS, (44.40, 125.30), (44.55, 129.30),
        _paving(38.20, *NORTH))
FIRST, LAST = 2, 9  # ends of the timber deck
HALF, RAIL = 1.28, 1.17
HEIGHT = 1.066


def _unit(a, b):
    x, y = b[0]-a[0], b[1]-a[1]
    length = hypot(x, y)
    return x/length, y/length


def _cross_sections():
    """Miter vectors. A unit offset is 1 m from both adjoining centrelines."""
    normals = [(-y, x) for x, y in map(_unit, PATH, PATH[1:])]
    for k, (x, y) in enumerate(PATH):
        if k == 0 or k == len(PATH)-1:
            u, v = _unit(*(SOUTH if k == 0 else NORTH))
            a, b = normals[0 if k == 0 else -1]
            scale = u*a+v*b
        else:
            a, b = normals[k-1]
            c, d = normals[k]
            u, v, scale = a+c, b+d, 1.+a*c+b*d
        yield x, y, u/scale, v/scale


_SECTIONS = tuple(_cross_sections())


def _point(i, offset):
    x, y, u, v = _SECTIONS[i]
    return x+offset*u, y+offset*v


def _rim(i, low=-HALF, high=HALF):
    return (_point(i, low), _point(i+1, low), _point(i+1, high), _point(i, high))


def _edges(rim):
    for p, q in zip(rim[-1:]+rim, rim):
        yield *p, *_unit(p, q)


_FOOTPRINT = tuple(tuple(_edges(_rim(i))) for i in range(len(PATH)-1))


def contains(x, y, margin=0.):
    """Conservative planting clearance in metres, including both approaches."""
    if not (34-margin < x < 60+margin and 54-margin < y < 141+margin):
        return False
    return any(all((y-b)*u-(x-a)*v >= -margin-1e-8 for a,b,u,v in edges)
               for edges in _FOOTPRINT)


def _prism(b, rim, bottom, top, material):
    n = len(rim)
    vertices = [(x,y,z) for z in (bottom, top) for x,y in rim]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces.extend((i, j, j+n, i+n) for i, j in zip(range(n), (*range(1,n), 0)))
    b.mesh(vertices, faces, material)


def _mix(a, b, t):
    return a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t


def _clip(rim, position, limit, direction):
    """Cut a cross-board at a constant station, through either miter."""
    points = []
    for a,b in zip(rim[-1:]+rim, rim):
        p = direction*(position(a)-limit)
        q = direction*(position(b)-limit)
        if p*q < 0:
            points.append(_mix(a,b,p/(p-q)))
        if q >= 0:
            points.append(b)
    return points


def _boards(b, i, z):
    if b.lod == 2:
        _prism(b, _rim(i), z-.072, z, 'walk_plank')
        return
    # Separate solid boards, with grain running across the walk even on
    # the short triangular cuts. A continuous dark liner backs the joints.
    a, c = PATH[i:i+2]
    u, v = _unit(a,c)
    rim = _rim(i)
    _prism(b, _rim(i,-1.25,1.25), z-.072, z-.043, 'walk_joist')

    def station(p):
        return (p[0]-a[0])*u+(p[1]-a[1])*v

    lo, hi = min(map(station,rim)), max(map(station,rim))
    n = round((hi-lo)/.144)
    pitch = (hi-lo)/n
    for j in range(n):
        left = lo+pitch*j
        strip = _clip(rim, station, left+.002, 1)
        strip = _clip(strip, station, left+pitch-.002, -1)
        b.print_uv[len(b.f)+1] = [(station(p), p[1]*u-p[0]*v) for p in strip]
        _prism(b, strip, z-.043, z, 'walk_plank')


def _approach(b, i, z):
    if b.lod == 2:
        _prism(b, _rim(i), 0., z, 'paving')
        return
    # Cut the terminal course to the adjoining paving edge. The mortar
    # bed meets the grass on both banks, clear of the sandstone coping.
    _prism(b, _rim(i), .0, z-.034, 'walk_mortar')
    a, c = PATH[i:i+2]
    rows = round(hypot(a[0]-c[0], a[1]-c[1])/.56)
    for k in range(4):
        p,q,r,s = _rim(i, -HALF+.64*k+.002, -HALF+.64*(k+1)-.002)
        for j in range(rows):
            t, w = (j+.004)/rows, (j+.996)/rows
            tile = _mix(p,q,t), _mix(p,q,w), _mix(s,r,w), _mix(s,r,t)
            _prism(b, tile, z-.034, z, 'paving')


def _underframe(b, i, z, bed):
    # Shallow end shoes cross dry lawn, followed by the existing coping.
    # Start the deep members over open water, clear of the irregular wall.
    first, last = i == FIRST, i == LAST-1
    a,c = PATH[i:i+2]
    length = hypot(c[0]-a[0], c[1]-a[1])
    start, stop = (3.45/length if first else 0.), (1.-3.55/length if last else 1.)

    def beam(low, high, t=start, w=stop):
        p,q,r,s = _rim(i, low, high)
        return _mix(p,q,t), _mix(p,q,w), _mix(s,r,w), _mix(s,r,t)

    if first or last:
        t,w = (0.,.54/length) if first else (1.-.54/length,1.)
        _prism(b, beam(-1.21,1.21,t,w), 0., z-.072, 'concrete')
    for side in (-1,1):
        u = side*.88
        _prism(b, beam(u-.088,u+.088), z-.364, z-.072, 'walk_joist')
        u = side*1.215
        _prism(b, beam(u-.034,u+.034), z-.408, z-.072, 'walk_skirt')
    # A pair of piles and a crosshead at each turn and between turns.
    bays = ceil(length*(stop-start)/3.25)
    for j in range(bays+int(last)):
        t = start+(stop-start)*j/bays
        left, right = (_mix(_point(i,d), _point(i+1,d), t) for d in (-.88,.88))
        x,y = _mix(left,right,.5)
        angle = atan2(right[1]-left[1],right[0]-left[0])
        width = hypot(right[0]-left[0], right[1]-left[1])
        b.box((x,y,z-.462), (width+.35,.29,.196), 'walk_joist', angle)
        for x, y in (left, right):
            top = z-.56
            b.box((x,y,(bed+top)*.5), (.226,.226,top-bed), 'walk_pile', angle)
            if b.lod < 2:
                b.box((x,y,top-.045), (.258,.258,.09), 'walk_shoe', angle)


def _rail(b, i, z, side):
    d = side*RAIL
    a, c = _point(i,d), _point(i+1,d)
    ux, uy = _unit(a,c)
    angle = atan2(c[1]-a[1], c[0]-a[0])
    bays = round(hypot(c[0]-a[0], c[1]-a[1])/1.22)
    for j in range(bays+int(i == LAST-1)):
        x,y = _mix(a,c,j/bays)
        b.box((x,y,z+.503), (.05,.05,1.006), 'walk_post', angle)
        if b.lod < 2:
            b.box((x,y,z+.017), (.124,.124,.034), 'walk_shoe', angle)
        if not b.lod:
            for u in (-.042,.042):
                for v in (-.042,.042):
                    b.cylinder((x+u*ux-v*uy,y+u*uy+v*ux,z+.037), .009, .006, 'steel', 6)
    _prism(b, _rim(i,d-.047,d+.047), z+1.006, z+HEIGHT, 'walk_cap')
    if b.lod == 2:
        for h in (.34,.69):
            _prism(b, _rim(i,d-.012,d+.012), z+h-.012, z+h+.012, 'walk_post')
    else:
        for h in (.17,.35,.53,.71,.89):
            b.rod((*a,z+h), (*c,z+h), .007, 'steel', 5 if b.lod else 8)


def _materials(b):
    b.define('walk_skirt', '#714942', .64)
    b.define('walk_post', '#5f605a', .41, .53)
    b.define('walk_cap', '#c5b395', .43, .24)
    b.define('walk_pile', '#5d5752', .72)
    b.define('walk_joist', '#3b302c', .67)
    m = b.define('walk_plank', '#a1745c', .63)
    if b.lod == 2:
        return
    from lookdev import Graph
    b.define('walk_shoe', '#393b39', .39, .47)
    b.define('walk_mortar', '#82796e', .82)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    g = Graph(m.node_tree)
    uv = g.node('TexCoord', -1360, 0, '横铺木板').outputs['UV']
    grain = g.vec('MULTIPLY', uv, (37.,2.,1.), -1150, 0)
    fibre = g.noise(grain, 1., 3., -934, 0, '板纹')
    colour = g.node('NewGeometry', -966, 419).outputs['Random Per Island']
    tone = g.op('MULTIPLY', g.remap(colour, 0., 1., .81, 1.13, -714, 347),
                g.remap(fibre, .25, .75, .68, 1.23, -714, 71), -503, 236)
    g.set(p.inputs['Base Color'], g.vec('SCALE', m.diffuse_color[:3], tone, -276, 250))
    g.set(p.inputs['Normal'], g.bump(fibre, .31, .0007, -470, -70))


def build(plan, collection, lod):
    from campuskit import Kit

    levels = {s['label']: s['z'] for s in plan['surfaces']}
    z = levels['石材广场及步道']
    b = Kit('博翠湖 · 东北岸折形栈道', collection, lod=lod, uv=lod < 2)
    _materials(b)
    for i in range(len(PATH)-1):
        if FIRST <= i < LAST:
            _boards(b, i, z)
        else:
            _approach(b, i, z)
    # Keep only the two traversable surfaces on the web footway node.
    if lod == 2:
        b.name = '亲水步道 · 博翠湖东北岸折形栈道'
        b.flush()
        b.name = '博翠湖 · 东北岸折形栈道栏杆与支承'
    for i in range(FIRST,LAST):
        _underframe(b, i, z, levels['湖床']-.025)
        for side in (-1,1):
            _rail(b, i, z, side)
    b.flush()
    return b.objects
