"""The planted island and split road at the Pidu entrance.

P17 and the moving view at 00:00 to 00:05 of video 7398071018763472140
show a low clipped evergreen hedge, stone spheres and two white guardrails.
Gate coordinates are local metres. The building root is at road level.
"""
from math import cos, pi, sin, sqrt, tau
from random import Random

from pidu_ground_detail import DRY, Mesh, STEM, install, rgb

NAME = '中信大道 · 校名墙前常绿篱'
CENTRE = -3.48
EARTH = .158
HALF = 5.57
BARK = tuple(map(rgb, ('273820', '304823', '425428', '364123', '384b25')))
MATURE = tuple(map(rgb, ('526d2b', '405d2b', '657739', '526433', '475922', '5e7328')))
FRESH = tuple(map(rgb, ('7f9133', '829547', '94a346', '718b3f', '899c37')))


def _shape(x, angle):
    """Continuous rolling crown, rounded at the two ends of the island."""
    end = max(0., abs(x)-HALF)/.68
    taper = sqrt(max(.002, 1.-end*end))
    a = cos(angle)
    shoulder = max(0., sin(angle))**.62
    spread = .658+.012*sin(x*5.2+angle)+.009*cos(x*13)
    crest = .318+.017*sin(x*2.9)+.014*cos(x*7.1+angle)+.012*sin(x*14.4-3*angle)
    return CENTRE+taper*spread*a, EARTH-.012+taper*crest*shoulder


def _core(m, lod, rng):
    # The dark inner wood provides volume below the overlapping new growth.
    n, arcs = ((262, 25), (174, 19), (64, 9))[lod]
    for i in range(n+1):
        x = 2*(i/n-.5)*(HALF+.673)
        for j in range(arcs+1):
            theta = pi*j/arcs
            y, z = _shape(x, theta)
            y += rng.uniform(-.013, .013)
            if j not in (0, arcs):
                z += rng.uniform(-.014, .014)
            if lod == 2:
                z += sin(theta)*.038
            glow = (.71+.60*sin(theta))*rng.uniform(.67, 1.25)
            q = m.vertex(x, y, z, rng.choice(MATURE if lod == 2 else BARK), glow)
            if i and j:
                a = q-arcs-2
                m.faces.extend((a, q-arcs-1, q, a, q, q-1))
        if not i or i == n:
            foot = m.vertex(x, CENTRE, EARTH-.014, BARK[0], .40)
            for v in range(q-arcs, q):
                m.faces.extend((v+1, v, foot) if not i else (v, v+1, foot))


def _sprig(m, x, angle, rng, lod):
    u = rng.uniform
    y, z = _shape(x, angle)
    normal = cos(angle)
    tip = u(.036, .078) * (1.25 if rng.random() < .12 else 1.)
    dx, dy = u(-.048, .048), normal*u(.018, .064)
    dz = tip*(.51+.57*sin(angle))
    ax, ay, az = x, y-normal*.042, max(EARTH+.002, z-.045)
    tx, ty, tz = x+dx, y+dy, z+dz
    r = u(.0016, .003)
    v = m.vertex(ax-r, ay, az, STEM, .27)
    m.vertex(ax+r, ay, az, STEM, .32)
    m.vertex(tx+r*.37, ty, tz, STEM, .74)
    m.vertex(tx-r*.37, ty, tz, STEM, .65)
    m.faces.extend((v, v+1, v+2, v, v+2, v+3))
    bearing = u(0., tau)
    pairs = (3, 3, 1)[lod]
    for j in range(pairs):
        for sign in (-1, 1):
            t = .56+.41*(j+1)/pairs
            x0, y0, z0 = ax+t*(tx-ax), ay+t*(ty-ay), az+t*(tz-az)
            azimuth = bearing+sign*pi*.5+j*pi*.47+u(-.34, .34)
            young = j == pairs-1 and rng.random() < .48
            length = u(.039, .071) * (.84 if young else 1.)
            lift = length*(u(.15, .59) if young else u(-.33, .43))
            pigment = rng.choice(FRESH if young else MATURE)
            light = u(.87, 1.25)*(.77+.40*sin(angle))
            m.leaflet(x0, y0, z0, azimuth, length, lift, length*u(.19, .32),
                      pigment, lod == 0 or (lod == 1 and j == 2), light)
            m.counts['leaves'] += 1
    m.counts['shoots'] += 1


def geometry(lod):
    m = Mesh()
    _core(m, lod, Random(191302))
    rng = Random(195431)
    n = (8600, 5700, 230)[lod]
    for i in range(n):
        x = (2*(i+rng.random())/n-1)*(HALF+.65)
        # Dense front, open shoots on the shoulder, dark recessed rear.
        theta = rng.uniform(.14, pi-.09) if i % 3 == 0 else rng.uniform(1.38, pi-.09)
        _sprig(m, x, theta, rng, lod)
    if lod < 2:
        for _ in range(32):
            x = rng.uniform(-5.45, 5.45)
            y = CENTRE-rng.uniform(.70, .756)
            m.leaflet(x, y, EARTH+.002, rng.uniform(0, pi),
                      rng.uniform(.035, .069), .002, .012, rng.choice(DRY), True, .67)
    return m


def _capsule(b, radius, bottom, top, mat):
    # Rounded granite edging, with a thin bevel at the upper rim.
    n = 14 if b.lod < 2 else 7
    pts = [(s*HALF, pi*(i/n-.5)+(pi if s < 0 else 0.))
           for s in (1, -1) for i in range(n+1)]
    verts, faces = [], []
    for r, z in ((radius, bottom), (radius, top-.014), (radius-.014, top)):
        offset = len(verts)
        verts += [(x+r*cos(a), CENTRE+r*sin(a), z) for x, a in pts]
        if offset:
            for i in range(len(pts)):
                j = (i+1) % len(pts)
                faces.append((offset-len(pts)+i, offset-len(pts)+j, offset+j, offset+i))
    faces.append(tuple(range(offset, offset+len(pts))))
    b.mesh(verts, faces, mat)


def island(b):
    _capsule(b, .884, .036, .151, 'pd_granite_beige')
    _capsule(b, .805, .132, EARTH, 'soil')
    m = geometry(b.lod)
    # Keep the same building transform and hierarchy as the name lettering.
    return install(m, b.collection, b.lod, NAME, b.parent)


# Local v is measured from the gate's root (-230 m on the campus axis).
# The road surface is normally at 0.074 m world height. Bring it smoothly up
# over the kerb between the stone spheres, then onto the inner paving.
GRADES = ((-14.25, -.004), (-12.9, .012), (-7.2, .083), (-6.5, .087),
          (-5.4, .079), (3.5, .079), (5.60, .055))


def grade(v):
    for (a, ha), (b, hb) in zip(GRADES, GRADES[1:]):
        if v <= b:
            return ha+(hb-ha)*(v-a)/(b-a)
    return GRADES[-1][1]


def _street_arrow(b, x, y, sign):
    # Each arrow is in its own lane, clear of the central pedestrian approach.
    pts = [(-.105,-1.40), (.105,-1.40), (.105,.24), (.44,.04),
           (0.,1.38), (-.44,.04), (-.105,.24)]
    verts = [(x+sign*u, y+sign*v, grade(y+sign*v)+.005) for u,v in pts]
    b.mesh(verts, [(0,1,2,6), (2,3,4), (2,4,6), (4,5,6)], 'roadpaint')


def forecourt(b):
    """Fill the under-gate lawn cutout, tapering into the surveyed deck."""
    b.define('roadpaint', '#e4e1d8', .82)
    b.define('kerb', '#bbb6ac', .84)
    for (v0, h0), (v1, h1) in zip(GRADES, GRADES[1:]):
        w = 11.48
        b.face([(-w,v0,h0), (w,v0,h0), (w,v1,h1), (-w,v1,h1)], 'asphalt')
        for s in (-1, 1):
            p, q = s*w, s*31.10
            if v1 >= -6.5:
                # The walk under the two pavilions continues the existing
                # transverse paving and closes the exposed green footprint.
                b.face([(p,v0,h0), (q,v0,h0), (q,v1,h1), (p,v1,h1)][::s], 'paving')
                if v0 == -7.2:
                    b.face([(p,v0,-.081),(q,v0,-.081),(q,v0,h0),(p,v0,h0)][::s], 'kerb')
                b.face([(q,v0,-.081),(q,v1,-.081),(q,v1,h1),(q,v0,h0)][::s], 'kerb')
    for s in (-1, 1):
        # Separate the old roadway from the bollard-protected photo area.
        _street_arrow(b, s*8.52, -10.62, s)


def furniture(b):
    """Stone spheres on their own feet and low white metal approach rails."""
    from campuskit import Kit
    stones = Kit('中信大道校门 · 石球', b.collection, b.lod, b.parent, uv=False)
    stones.define('pd_gate_sphere', '#a6a6a2', .65, .04)
    n = (20, 16, 10)[b.lod]
    for side in (-1, 1):
        for k in range(8):
            y = -4.65-1.25*k
            x = side*(6.37+.024*k)
            z = grade(y)
            b.cylinder((x,y,z+.031), .238, .076, 'pd_granite_beige', n, r2=.199)
            b.cylinder((x,y,z+.075), .190, .034, 'pd_plinth', n, r2=.146)
            stones.sphere((x,y,z+.263), .205, 'pd_gate_sphere', n=n, rings=(11,8,5)[b.lod])
        px, lo, hi = side*10.54, -8.58, .24
        for i in range(6):
            y = lo+(hi-lo)*i/5
            z = grade(y)
            b.box((px, y, z+.035), (.188, .23, .08), 'pd_plinth')
            b.box((px, y, z+.488), (.064, .068, .948), 'white')
        for j in range(7):
            b.box((px, (hi+lo)/2, .23+j*.13), (.049, hi-lo, .044), 'white')
        # The arm is raised for the open vehicle lane in this view.
        x = side*10.29
        b.box((x, .48, .611), (.33, .32, 1.07), 'pd_crimson')
        b.rod((x,.48,1.04), (x-side*.42,.48,4.17), .043, 'white', n=6)
        if b.lod < 2:
            for i in range(5):
                a = (i+.22)/5.
                b.rod((x-side*.42*a,.48,1.04+3.13*a),
                      (x-side*.42*(a+.072),.48,1.04+3.13*(a+.072)), .045, 'pd_crimson', n=6)


    stone = stones.flush()
    for poly in stone.data.polygons:
        poly.use_smooth = True


def _round_head(b, x, y, z, radius, width):
    """Pale stone arch built into the dark attic wall."""
    segments = 16 if b.lod < 2 else 9
    pts, faces = [], []
    for i in range(segments+1):
        a = pi*i/segments
        for depth, r in ((-.1, radius), (-.1, radius-width), (.05, radius-width), (.05, radius)):
            pts.append((x+r*cos(a), y+depth, z+r*.59*sin(a)))
        if i:
            for k in range(4):
                a, d = (i-1)*4+k, (i-1)*4+(k+1)%4
                faces.append((a, a+4, d+4, d))
    b.mesh(pts, faces, 'pd_ivory')


def pavilion(b, side, roof):
    """Gray gatehouse tower, lower hipped side porch and recessed windows."""
    b.define('pd_gate_ashlar', '#827f79', .65)
    b.define('pd_gate_flash', '#a4a8a6', .52, .13)
    canopy = 'pd_gate_canopy_blue' if side < 0 else 'pd_gate_canopy_grey'
    b.define(canopy, '#36538a' if side < 0 else '#6b6a72', .78)

    def block(x, y, z, w, d, h, mat='pd_gate_ashlar'):
        b.box((side*x,y,z), (w,d,h), mat)

    # Inner porch shares its outside support with the tall guardhouse.
    for width, height, z, mat in ((8.25,.24,.16,'pd_plinth'), (8.09,.15,.33,'pd_granite_rough'),
                                  (8.18,.07,.44,'pd_stone')):
        block(14.94, .75, z, width, 6.45, height, mat)
    for i in range(3):
        block(16.48, -3.28+.32*i, .115+.123*i, 4.10, .37, .13, 'pd_granite_rough')
        block(16.48, -3.42+.32*i, .18+.123*i, 4.13, .08, .024, 'pd_stone')
    block(16.56,.85,3.07,4.58,5.72,5.31)
    block(16.56,.85,5.73,4.74,5.88,.16,'pd_ochre_stone')
    block(16.56,.85,5.97,4.46,5.56,.36,'pd_granite_rough')
    # Two storey windows with pale reveals and a dark recessed glass plane.
    for z, h in ((1.64,2.20), (4.52,1.44)):
        block(16.56,-2.034,z,3.58,.09,h+.22,'pd_portico_frame')
        block(16.56,-2.102,z,3.44,.07,h+.09,'pd_glass_dark')
        for i in range(5):
            block(14.83+.865*i,-2.169,z,.072,.12,h+.08,'pd_ivory')
        for j in (-1,1):
            block(16.56,-2.18,z+j*(h*.5+.04),3.59,.13,.10,'pd_ivory')
        block(16.56,-2.17,z+h*.21,3.52,.10,.065,'pd_ivory')
        if b.lod < 2:
            # Return glazing under the high part of the roof.
            for s in (-1,1):
                x = 16.56+2.30*s
                block(x,.78,z,.07,3.22,h,'pd_glass_dark')
                for k in range(4):
                    block(x+.046*s,-.83+k*1.075,z,.085,.064,h+.10,'pd_ivory')
    for x in (14.47,18.65):
        block(x,-2.21,3.05,.55,.56,5.34)
        block(x,-2.21,.74,.62,.66,.52,'pd_granite_rough')
        block(x,-2.21,5.62,.70,.70,.18,'pd_stone')
    for top, thickness, width, mat in ((3.00,.19,4.54,'pd_granite_rough'),
                                       (3.37,.34,4.60,'pd_gate_ashlar'),
                                       (3.64,.16,4.99,'pd_ivory'),
                                       (5.40,.16,4.92,'pd_stone')):
        block(16.56,-2.39,top,width,.61,thickness,mat)
    # Raised attic and shallow ornamental arch seen at 00:02.5.
    block(16.56,-2.19,6.07,4.52,.35,1.28,'pd_granite_rough')
    block(16.56,-2.28,6.72,4.62,.50,.115,'pd_gate_ashlar')
    block(16.56,-2.41,5.88,3.25,.10,.73,'pd_portico_frame')
    _round_head(b,side*16.56,-2.50,5.56,1.79,.26)
    block(16.56,-2.50,5.49,3.79,.24,.14,'pd_ivory')
    block(12.65,.78,1.81,3.66,2.37,2.74,'pd_granite_rough')
    block(12.65,-.46,1.79,3.20,.135,2.55,'pd_glass_dark')
    for x in (11.08,12.12,13.16,14.22):
        block(x,-.54,1.79,.063,.094,2.60,'silver')
    for x in (11.04,14.21):
        for y in (-2.10,3.51):
            block(x,y,1.94,.48,.48,2.99)
            block(x,y,.63,.61,.61,.36,'pd_granite_rough')
            block(x,y,3.20,.67,.67,.18,'pd_granite_rough')
            block(x,y,3.34,.75,.75,.10,'pd_stone')
    block(12.65,.74,3.43,4.16,6.54,.32,'pd_granite_rough')
    block(12.65,.74,3.59,4.31,6.59,.11,'pd_stone')
    roof(b,side*12.61,.73,3.91,3.60,6.05,1.04,inset=.98,mat='pd_gate_flash',ribs=True)
    # Front joints and downlights are resolved only in offline views.
    if b.lod < 2:
        for i in range(8):
            z = 1.04+i*.58
            for x in (14.47,18.65):
                block(x,-2.498,z,.544,.015,.009,'pd_granite_rough')
            if z < 3.17:
                block(11.04,-2.347,z,.467,.014,.009,'pd_granite_rough')
        for x in (11.82,13.39):
            b.cylinder((side*x,-1.67,3.24),.094,.046,'frame',n=9)
            b.cylinder((side*x,-1.67,3.211),.077,.014,'pd_stone',n=9)
        # Low folding shade under the inner eave. Staff stay out of the lane.
        col = canopy
        for x in (11.29,13.72):
            for y in (-3.62,-1.35):
                block(x,y,1.27,.039,.039,2.38,'frame')
        base = [(side*x,y,2.43) for x,y in ((11.17,-3.74),(13.84,-3.74),
                                           (13.84,-1.23),(11.17,-1.23))]
        apex = (side*12.5,-2.485,2.96)
        for i,a in enumerate(base):
            q = base[(i+1)%4]
            b.face([a,q,apex][::side],col)
            b.face([a,(*a[:2],2.30),(*q[:2],2.30),q][::side],col)
        block(12.51,-2.64,.50,2.87,.43,.84,'pd_granite_rough')
        block(12.51,-2.64,.92,2.98,.51,.085,'pd_plinth')
