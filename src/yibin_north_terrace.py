"""Bocui Lake north bank, in campus metres. See docs/yibin/north-terrace.md.

The visible arc and splayed supports follow TJAD 005/027 and the opening
aerial shot in Y22. The returns, post footings and path fit the model bank.
"""
from math import cos, sin, sqrt, tau

WEST, EAST = -74.20, -63.10
ACCESS, HALF_WIDTH = -70.30, .90
HEAD, RUN, RISERS = 165.50, .32, 7
TOE = HEAD - (RISERS-1)*RUN
# Inner side of the sandstone ring, not the submerged planting ledge.
BEND = -70.319
POST = (-68.12, 164.12)


def _bank(x):
    dx = x-BEND
    return 166.213 + dx*(6.679/16.811 if dx < 0 else -7.192/12.652)


def _front(x):
    return 173.90-sqrt(13.50**2-(x+68.20)**2)


def _path(x):
    # South side of the existing paved walk, just north of the bend.
    return 172.551+(x+61.961)*.968/36.806


def contains(x, y, margin=0.):
    """Deck and access footprint, expanded in plan for rocks and planting."""
    if not WEST-margin <= x <= EAST+margin or y < 160.40-margin:
        return False
    if abs(x-ACCESS) <= HALF_WIDTH+margin and TOE-margin <= y <= _path(x)+margin:
        return True
    # Bound the portion of each curved/angled edge inside the tested square.
    left, right = max(WEST, x-margin), min(EAST, x+margin)
    return (_front(min(right, max(left, -68.2)))-margin <= y
            <= _bank(min(right, max(left, BEND)))+margin)


def clear_approach(plan):
    """Keep seeded indices intact. Shift two co-located stems clear of the canopy."""
    for row in plan['props']:
        if row[0] in ('plum','topiary') and abs(row[1]+65.56)<.15 and abs(row[2]-166.82)<.3:
            row[2]+=2.03


def _materials(b):
    b.define('terrace_shadow', '#312728', .78)
    b.define('terrace_pile', '#514944', .65)
    b.define('terrace_base', '#262b31', .41, .32)
    b.define('terrace_shell', '#f3f2ec', .34, .16)
    b.define('terrace_seam', '#77766e', .77)
    for name, colour, scale in (
        ('terrace_board', '#745049', (44., 2.4, 48.)),
        ('terrace_end', '#503637', (45., 47., 2.5)),
    ):
        m = b.define(name, colour, .61)
        if b.lod == 2 or not getattr(m, 'node_tree', None):
            continue
        from lookdev import Graph

        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        pos = g.node('TexCoord', -1440, 0, '板面坐标').outputs['Object']
        grain = g.vec('MULTIPLY', pos, scale, -1190, 0)
        streak = g.noise(grain, .74, 3, -995, 12, '木纹')
        pores = g.noise(grain, 4.26, 2, -970, -252, '木孔')
        island = g.node('NewGeometry', -950, 372, '板材色差').outputs['Random Per Island']
        gain = g.op('MULTIPLY', g.remap(island, 0., 1., .83, 1.15, -720, 367),
                    g.remap(streak, .22, .78, .72, 1.20, -703, 87), -454, 239)
        g.set(p.inputs['Base Color'], g.vec('SCALE', m.diffuse_color[:3], gain, -239, 251))
        g.set(p.inputs['Normal'], g.bump(pores, .26, .00055, -440, -170))


def _slab(b, left, right, near, far, low, high, material):
    """Prism with separate starting and ending ordinates on each side."""
    rim = ((left, near(left)), (right, near(right)), (right, far(right)), (left, far(left)))
    verts = [(x, y, z) for z in (low, high) for x, y in rim]
    b.mesh(verts, [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5),
                   (2,3,7,6), (3,0,4,7)], material)


def _deck(b, z):
    # Split at the corner of the wall so no board cuts across the kink.
    web = b.lod == 2
    for start, end in ((WEST, BEND), (BEND, EAST)):
        n = round((end-start)/(.73 if web else .142))
        for i in range(n):
            left = start+(end-start)*i/n
            right = start+(end-start)*(i+1)/n
            # The bedding stops short of the skirt. The boards overhang it.
            if web:
                _slab(b, left, right, _front, _bank, z-.36, z-.054, 'terrace_end')
                _slab(b, left, right, _front, _bank, z-.054, z, 'terrace_board')
                continue
            _slab(b, left, right, lambda x: _front(x)+.078, _bank,
                  z-.342, z-.042, 'terrace_shadow')
            _slab(b, left+.002, right-.002, lambda x: _front(x)+.026,
                  lambda x: _front(x)+.081, z-.36, z-.042, 'terrace_end')
            _slab(b, left+.002, right-.002, _front, _bank, z-.042, z, 'terrace_board')
            if not b.lod:
                x = (left+right)*.5
                for y in (_front(x)+.099, _bank(x)-.095):
                    b.cylinder((x, y, z+.0004), .006, .001, 'terrace_base', 6)
    # The gap below the weatherboards and the discrete posts are visible
    # against the reflection. Continue through the shelf to the lake bed.
    for x in (-73.75, -71.25, -68.70, -66.15, -63.55):
        rows = [_front(x)+.265]
        if _bank(x)-_front(x) > 2.:
            rows.append(_bank(x)-.27)
        for y in rows:
            low, high = -3.17, z-.33
            b.box((x, y, (low+high)*.5), (.21, .21, high-low), 'terrace_pile')
            if not web:
                b.box((x, y, z-.378), (.24, .24, .087), 'terrace_base')


def _approach(b, z, walk):
    left, right = ACCESS-HALF_WIDTH, ACCESS+HALF_WIDTH
    # The top slab crosses the coping. Even its underside clears the bank.
    cap = .063
    top = walk-cap
    _slab(b, left, right, lambda x: HEAD, _path, top, walk if b.lod == 2 else walk-.024,
          'paving' if b.lod == 2 else 'terrace_seam')
    _slab(b, left+.055, right-.055, lambda x: _bank(x)+.32, _path,
          -.018, top, 'concrete')
    if b.lod < 2:
        # Cut the last row to the oblique pavement line.
        for i in range(12):
            for j in range(3):
                x = left+.60*j
                y = HEAD+.57*i
                _slab(b, x+.002, x+.598, lambda x: y+.002,
                      _path if i == 11 else lambda x: y+.568, walk-.024, walk, 'paving')
    rise = (walk-z)/RISERS
    for i in range(RISERS-1):
        y = TOE+(i+.5)*RUN
        high = z+(i+1)*rise
        b.box((ACCESS, y, (high+z)*.5), (2*HALF_WIDTH, RUN, high-z), 'stone')
        if b.lod < 2:
            b.box((ACCESS, y-RUN*.5+.049, high+.001), (1.735, .025, .002), 'terrace_seam')
    # Continue the last riser up to the underside of the landing.
    _slab(b, left, right, lambda x: HEAD, _bank, z, top, 'stone')


def _panel(b, x, y, z, angle, a, d):
    """Thin projecting white sheet with a shallow crown and folded edge."""
    n = (44, 28, 14)[b.lod]
    points = [(x, y, z+.103), (x, y, z-.028)]
    faces = []
    for i in range(n):
        t = tau*i/n
        u, v = a*cos(t), d*sin(t)*(1-.18*cos(t))
        px = x+u*cos(angle)-v*sin(angle)
        py = y+u*sin(angle)+v*cos(angle)
        h = z+.035*u
        k, m = 2+2*i, 2+2*((i+1)%n)
        points.extend(((px, py, h), (px, py, h-.111)))
        faces.extend(((0,k,m), (1,m+1,k+1), (k,k+1,m+1,m)))
    b.mesh(points, faces, 'terrace_shell')


def _shelter(b, z):
    x, y = POST
    n = (24, 16, 8)[b.lod]
    height = z+3.57
    # Low dark drum under a centre post and a pair of splayed white props.
    b.cylinder((x, y, z+.205), .61, .41, 'terrace_base', 2*n)
    b.cylinder((x, y, z+.435), .647, .05, 'terrace_base', 2*n)
    b.cylinder((x, y, (z+.43+height)*.5), .102, height-z-.43, 'terrace_shell', n)
    for side in (-1, 1):
        low = (x+.34*side, y+.17*side, z+.447)
        high = (x+.87*side, y+.39*side, height-.037)
        b.rod(low, high, .085, 'terrace_shell', n, .079)
        if b.lod < 2:
            b.cylinder((low[0], low[1], z+.478), .116, .049, 'terrace_shell', n)
            b.cylinder((high[0], high[1], height-.104), .125, .092, 'terrace_shell', n)
    _panel(b, x-.59, y-.45, height, .65, 1.93, 1.32)
    # The higher leaf bears on the same support cluster, not on the path.
    b.rod((x, y, height-.18), (x+1.9, y+1.15, height+.195),
          .078, 'terrace_shell', n)
    _panel(b, x+1.99, y+1.21, height+.265, .38, 1.73, 1.28)


def build(plan, collection, lod):
    """One static, world-space mesh shared by the film and web exports."""
    from campuskit import Kit

    levels = {s['label']: s['z'] for s in plan['surfaces']}
    z = levels['博翠湖 · 双池']+.60
    b = Kit('博翠湖 · 北岸木台与白色挑棚', collection, lod=lod)
    _materials(b)
    _deck(b, z)
    _approach(b, z, levels['石材广场及步道'])
    _shelter(b, z)
    return b.flush()
