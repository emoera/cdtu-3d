"""Small-scale Yibin site dressing. Metres in the existing survey frame.

Spatial anchors are the lake polyline, actual stair treads, tree wells and
garden edge. Day-to-day movable objects and leaves are illustrative, not a
claim about individual students or a specific date. No camera-facing planes.
"""
from math import cos, sin, radians, hypot, pi, tau, ceil, sqrt
from random import Random

from campuskit import Kit
from yibin_shore import Bank, ROOT, boulder
import yibin_bank_grass
import yibin_lake_walk
import props


# Preserve the five-way draw order. The darkest leaf has its own material
# because the original oak colour also appears on satchel straps.
_LEAVES = (
    ('life_leaf', '#ac7a38', '#d5aa63'),
    ('life_leaf2', '#82753b', '#ac9a5c'),
    ('life_tan', '#d2ae67', '#e7cf90'),
    ('life_dry', '#8d582f', '#b17d4e'),
    ('life_husk', '#473e2e', '#776349'),
)


def _leaf_palette(b):
    from lookdev import Graph
    from campuskit import linear

    for name, colour, rib in _LEAVES:
        m = b.define(name, colour, .81)
        b.define(name+'_rib', rib, .76)['soft_fabric'] = True
        if m.get('soft_fabric'):
            continue
        m['soft_fabric'] = True  # Kit smooths only the connected leaf faces.
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        g = Graph(m.node_tree)
        pos = g.node('TexCoord', -1620, 200).outputs['Object']
        patch = g.noise(pos, 38., 2.4, -1390, 320, '干枯色差')
        grain = g.noise(pos, 211., 2., -1390, -95, '褐斑')
        gain = g.remap(patch, .25, .72, .57, 1.34, -1080, 352)
        tone = g.vec('SCALE', m.diffuse_color[:3], gain, -805, 355)
        fleck = g.remap(grain, .58, .73, 0., .66, -1080, -86)
        g.set(p.inputs['Base Color'], g.mix(tone, linear('#392516'), fleck, -512, 328))
        g.set(p.inputs['Roughness'], g.remap(patch, .21, .76, .59, .91, -512, 32))
        g.set(p.inputs['Normal'], g.bump(grain, .24, .00027, -508, -257))


def _palette(b):
    for key, color in {
        'wet': '4f5345', 'river': '746f62', 'lichen': '66704a', 'shale': '928d81',
        'rush': '405328', 'rush2': '637434', 'tip': '829348', 'reed': '958153',
        'oak': '473e2e', 'silt': '77766b', 'scuff': '94928a', 'damp': '66675e',
        'bag': '253647', 'flax': 'd3c199', 'binding': 'ba5830', 'mint': '5d937c',
        'safety': 'ce4925', 'petal': 'dfb437', 'bloom': 'f4d058', 'clay': '86463b',
    }.items():
        b.define('life_'+key, '#'+color, .81)
    if b.lod < 2:
        _leaf_palette(b)


def _leaf(b, rng, x, y, z, size=1., floating=False):
    """A curled blade and narrow petiole share a tapering midrib."""
    a = rng.random()*tau
    u, v = cos(a), sin(a)
    r = size*rng.uniform(.055, .157)
    breadth = r*rng.uniform(.155, .35)
    skew = r*rng.uniform(-.22, .22)
    lift = r*rng.uniform(.016, .048 if floating else .143)
    tint = rng.choice(_LEAVES)[0]
    if floating and yibin_lake_walk.contains(x,y,r):
        return
    # Vary folds from the existing draw, leaving the next scatter untouched.
    close = not floating and (not b.lod or r >= .09)
    n = (11 if not b.lod else 9) if close else 5
    points, blade, veins = [], [], []

    def vertex(t, offset, h):
        dx, dy = t*r, offset+t*t*skew
        points.append((x+dx*u-dy*v, y+dx*v+dy*u, lift*h))
        return len(points)-1

    # Rows run from the petiole towards the tip, rib first, margins last.
    previous = [vertex(-.58, side*.007*r, .24) for side in (-1, 1)]
    for i in range(n):
        s = .5*i/n+.25*(1.-cos(pi*i/n))
        t = -.45+.95*s
        shape = sin(pi*s)**(.81+.11*sin(3*a)) * (1.+(.45+.22*v)*(.5-s))
        h = .13+.59*s**3+.18*(1.-s)**3+.075*sin(6*s+a)
        row = [vertex(t, side*r*(.009-.007*s), h) for side in (-1, 1)]
        veins.append((previous[0], row[0], row[1], previous[1]))
        if i:
            for j, side in enumerate((-1, 1)):
                wave = sin(19*s+side*3*a)
                width = breadth*shape*(.95+.035*wave+side*.078*cos(a+4*s))
                roll = .10+.23*cos(3*a)+side*.24*sin(4*s+a)+.081*wave
                edge = vertex(t, side*width, h+shape*roll)
                root, end = previous[j], row[j]
                if i > 1:
                    rim = previous[2+j]
                    blade.append((root, rim, edge) if j == 0 else (root, edge, rim))
                # The oblique vein tapers inside the blade triangle. Splitting
                # the face here avoids a second surface flickering above it.
                if close and 3 <= i < n-1 and i % 2 != j:
                    k = len(points)
                    points.append(tuple(.65*p+.30*q+.05*d for p,q,d in
                                        zip(points[root], points[edge], points[end])))
                    veins.append((root, edge, k) if j == 0 else (root, k, edge))
                    blade.extend(((root,k,end),(k,edge,end)) if j == 0 else
                                 ((root,end,k),(k,end,edge)))
                else:
                    blade.append((root, edge, end) if j == 0 else (root, end, edge))
                row.append(edge)
        previous = row
    tip = vertex(.5, 0., .73)
    left, right, lo, hi = previous
    blade.extend(((left, lo, tip), (left, tip, right), (right, tip, hi)))
    # Consume the original clearance above paving and water, leaving a
    # fraction of a millimetre above the surface at the lowest curl.
    base = z-(.0058 if floating else .0018)-min(p[2] for p in points)
    b.mesh([(px,py,base+h) for px,py,h in points], blade+veins, tint)
    rib = b.slots.setdefault(tint+'_rib', len(b.slots))
    b.indices[-len(veins):] = [rib]*len(veins)


def _gravel(b, rng, x, y, radius):
    tint = rng.choice(('life_wet','life_lichen','life_river'))
    from yibin_north_terrace import contains
    height = .17+radius*rng.uniform(.48,.92)
    if yibin_lake_walk.contains(x,y,1.4*radius):
        return
    if not contains(x,y,radius+.1):
        boulder(b, x, y, radius, height, tint)


def _tuft(b, rng, x, y, z, height, count, damp=False, *, upright=False):
    """Asymmetric arching iris / sedge blades, bent midrib in the near LODs."""
    from yibin_shore import activity_bank

    close = damp and b.lod < 2 and activity_bank(x,y)
    dry = close and z > -1 and yibin_bank_grass.dry_return(x,y)
    groups = {}
    lean = rng.uniform(-.29,.08)*height
    if upright:
        lean *= .48
    for _ in range(count):
        a = rng.random()*tau
        u, v = cos(a), sin(a)
        h = height*rng.uniform(.47,1.14)
        width = h*rng.uniform(.025,.073)
        reach = rng.uniform(.13,.93)*h
        if upright:
            width *= .58
            reach *= .52
        droop = reach*rng.uniform(.10,.67)
        color = rng.choices(('life_rush','life_rush2','life_tip','life_reed'),
                            weights=(6,4,2,2) if damp else (5,6,3,1))[0]
        if dry:
            verts, faces = groups.setdefault(yibin_bank_grass.BLADES[color], ([], []))
            yibin_bank_grass.blade(verts, faces, b.lod, x,y,z,a,h,width,reach,lean,droop)
            continue
        verts, faces = groups.setdefault(color, ([], []))
        base = len(verts)
        steps = 1 if b.lod == 2 else 2 if b.lod else 3
        if close:
            # Fold the two halves along a curved keel. The shared rib runs
            # from the original root to a wind-bent tip and twists with age.
            rx = x+u*reach*.12
            ry = y+v*reach*.12
            tip = (x+u*reach+lean,y+v*reach,z+h-droop)
            for side in (-1,1):
                for j in range(steps):
                    t = j/steps
                    run = reach*(.23*t+.65*t*t)
                    px,py = rx+u*run+lean*t,ry+v*run
                    pz = z+h*t-droop*t**3
                    w = width*(.56+.23*sin(3.8*t)-.24*t)
                    twist = a+.67*t*sin(3*a)
                    edge = (px+side*w*sin(twist),py-side*w*cos(twist),
                            pz+w*t*(.36+side*.29*cos(2*a)))
                    rib = (px,py,pz)
                    verts.extend((edge,rib) if side == -1 else (rib,edge))
                    if j:
                        k = len(verts)-2
                        faces.append((k-2,k-1,k+1,k))
                k = len(verts)
                verts.append(tip)
                faces.append((k-2,k-1,k))
            continue
        for j in range(steps):
            t = j/steps
            px = x+u*reach*(.12+t*t*.72)+lean*t
            py = y+v*reach*(.12+t*t*.72)
            pz = z+h*t-droop*t*t*t
            w = width*(1-.22*t)
            verts.extend([(px+w*v,py-w*u,pz), (px-w*v,py+w*u,pz+(w*.3 if j else 0.))])
            if j:
                k = base+2*j
                faces.append((k-2,k-1,k+1,k))
        verts.append((x+u*reach+lean,y+v*reach,z+h-droop))
        k = base+steps*2
        faces.append((k-2,k-1,k))
    from yibin_north_terrace import contains
    if damp and yibin_lake_walk.contains(x,y,1.36*height):
        return
    if contains(x,y,.75*height):
        return
    for color, (verts, faces) in groups.items():
        b.mesh(verts, faces, color)


def _north_sedges(b, bank):
    """Y03-027 shows an almost continuous fringe on the return north of the steps.

    Group height, species and patch boundaries are estimates. Use arclength
    along the two edges, leaving both the public stair and the bend clear.
    """
    rng = Random(327027)
    for ring in bank.rings:
        for x,y,u,v,length,nx,ny in ring:
            if length < 5 or not (-90 < x < -86 and 120 < y < 160):
                continue
            # End the planting short of the timber terrace at the bend.
            start, end = (3.6,length-.4) if y < 130 else (.45,length-4.9)
            t = start
            while t < end:
                depth = rng.uniform(.52,.90)
                span = rng.uniform(.74,2.58)
                height = rng.uniform(1.27,1.97)
                crowns = max(2,round(span*rng.uniform(3.7,5.5)))
                for i in range(crowns):
                    s = min(t+span*(i+rng.random())/crowns,end)
                    r = depth+rng.uniform(-.14,.72)
                    a,c = bank.seat(x+u*s+nx*r, y+v*s+ny*r, .49)
                    h = height*rng.uniform(.79,1.14)*(1.12-.22*r)
                    _tuft(b,rng,a,c,ROOT,h,(27,20,9)[b.lod], True)
                t += span+rng.uniform(-.37,.26)


def _quay_sedges(b, bank):
    """Taller stands close to both stair returns in Y03-027.

    Approximate centres, half lengths and peak heights in survey metres.
    Follow the curved coping on both sides, with shorter shoots towards
    open water and low grass on the dry side. Leave the stone stair clear.
    """
    rng = Random(27036)
    for x,y,span,high in (
        (-93.8,86.2,1.78,1.74), (-91.2,88.2,2.04,2.29),
        (-89.0,90.2,1.84,2.16), (-88.6,92.6,1.42,2.34),
        (-88.5,124.7,1.64,2.28), (-88.3,127.6,2.27,2.39),
        (-88.2,131.1,1.98,2.05), (-88.1,134.9,2.59,2.25),
        (-88.0,139.2,2.14,1.92), (-87.8,144.6,1.61,1.47),
    ):
        x,y,nx,ny,_ = bank.nearest(x,y)
        for wet in (True, False):
            for _ in range(round(span*(16 if wet else 21))):
                t = rng.uniform(-1.,1.)
                a,c,u,v,_ = bank.nearest(x-ny*t*span,y+nx*t*span)
                vigour = (1.-.22*t*t)*rng.uniform(.76,1.08)
                if wet:
                    depth = rng.uniform(.52,1.67)
                    h = high*vigour*(1.-.24*max(0.,depth-.94))
                    _tuft(b,rng,a+u*depth,c+v*depth,ROOT,h,
                          (26,19)[b.lod],True,upright=True)
                else:
                    depth = rng.uniform(.57,1.18)
                    h = high*vigour*rng.uniform(.104,.235)
                    _tuft(b,rng,a-u*depth,c-v*depth,-.013,h,(18,13)[b.lod],True)


def _wateredge(b, plan):
    # Shore ring can have many short segments near bends. Cluster density
    # depends on arc length and exposure, not the number of vertices.
    rng = Random(21082023)
    bank = Bank(plan)
    # Allow the full 9 m width of the arched deck plus a 3 m fringe for
    # individual blade tips, not just the centre points of shore clumps.
    bridges = [(path[0],path[-1]) for path in plan['bridges'] if len(path) > 1]
    def near_bridge(x,y):
        for (a,c),(d,e) in bridges:
            dx,dy = d-a,e-c
            t = min(1.,max(0.,((x-a)*dx+(y-c)*dy)/(dx*dx+dy*dy or 1.)))
            if hypot(x-a-dx*t,y-c-dy*t) < 8.4:
                return True
        return False
    for outline in plan['shore']:
        segments = list(zip(outline, outline[1:]))
        winding = 1 if sum(p[0]*q[1]-p[1]*q[0] for p,q in segments) < 0 else -1
        dist, next_patch = 0., 1.36
        for station, ((x0,y0), (x1,y1)) in enumerate(segments):
            length = hypot(x1-x0, y1-y0)
            if length < .00001:
                continue
            u, v = (x1-x0)/length, (y1-y0)/length
            def pt(t,r,h):
                return x0+t*u+r*v*winding, y0+t*v-r*u*winding, h
            x, y, _ = pt(.5*length,0,0)
            protected = (abs(x+89.1) < 9.61 and abs(y-105.9) < 15.6) or hypot(x+21.44,y-64.30)<7.66
            if not protected:
                # Partially submerged, undulating dark wet line under bank.
                n = max(1, ceil(length/2.39))
                points = []
                def normal(point, neighbor):
                    dx,dy=point[0]-neighbor[0], point[1]-neighbor[1]
                    scale=hypot(dx,dy) or 1.
                    return dx/scale,dy/scale
                before = normal((x0,y0), segments[station-1][0])
                after = normal(segments[(station+1)%len(segments)][1], (x1,y1))
                for i in range(n+1):
                    t = length*i/n
                    variation = .096*sin((dist+t)*.72)+.065*sin((dist+t)*1.8)
                    tangent = before if i == 0 else after if i == n else (u,v)
                    sx,sy = v+tangent[1], -u-tangent[0]
                    edge = .203*winding/max(1.45,1.+u*tangent[0]+v*tangent[1])
                    px, py = x0+t*u+edge*sx, y0+t*v+edge*sy
                    # Taper into the masonry above and the ledge below.
                    points.extend([(px,py,ROOT),
                                   (px-.92*edge*sx,py-.92*edge*sy,-1.25+variation)])
                faces = [(i,i+2,i+3,i+1) for i in range(0,2*n,2)]
                b.mesh(points, faces if winding == 1 else [q[::-1] for q in faces], 'life_wet')
            while next_patch < dist+length:
                t = next_patch-dist
                x, y, _ = pt(t,0.,0.)
                near = -139 < x < 44 and 39 < y < 149
                next_patch += rng.uniform(1.2,4.33) if near else rng.uniform(6.6,19.3)
                if b.lod == 2 and rng.random() > .57:
                    continue
                if near_bridge(x,y) or protected or (abs(x+89.1) < 10.8 and abs(y-106.) < 16.2):
                    continue
                if hypot(x+21.44,y-64.30) < 8.25 or (b.lod == 2 and not near):
                    continue
                size = rng.uniform(.61,1.46)
                for _ in range(1 if b.lod == 2 else rng.randrange(2,6)):
                    a, c, _ = pt(t+rng.uniform(-1.28,1.28), rng.uniform(.21,1.28), 0.)
                    r = size*rng.uniform(.135,.67)
                    a, c = bank.seat(a,c,.12)
                    _gravel(b, rng, a, c, r)
                if rng.random() > .8:
                    continue
                count = rng.randint(3,8) if b.lod < 2 else 3
                for _ in range(count):
                    a, c, _ = pt(t+rng.uniform(-1.54,1.54), rng.uniform(.47,1.72), 0.)
                    a, c = bank.seat(a,c,.44)
                    _tuft(b,rng,a,c,ROOT,size*rng.uniform(.39,1.18),
                          (18,12,7)[b.lod],True)
                # Keep the dry root fans in soil behind the 28 cm coping.
                for _ in range(2 if b.lod == 2 else rng.randint(3,7)):
                    a, c, _ = pt(t+rng.uniform(-1.52,1.52), rng.uniform(-1.03,-.52), 0.)
                    a, c = bank.seat(a,c,-.52)
                    _tuft(b,rng,a,c,-.013,size*rng.uniform(.21,.75),
                          (14,10,6)[b.lod], True)
                if b.lod < 2:
                    for _ in range(rng.randrange(3,13)):
                        a,c,_ = pt(t+rng.uniform(-2,2),rng.uniform(.86,3.25),0.)
                        _leaf(b,rng,a,c,-1.574,1.43,True)
            dist += length
    _north_sedges(b, bank)
    if b.lod < 2:
        _quay_sedges(b, bank)
        yibin_bank_grass.materials(b)
        yibin_bank_grass.understorey(b, bank)


def _satchel(b,x,y,z,tint):
    b.sphere((x,y,z+.214),(.178,.128,.223),tint,12,7)
    b.sphere((x,y-.077,z+.143),(.141,.091,.12),tint,10,5)
    for sign in (-1,1):
        for a,c in (((.078,.06,.391),(.147,.16,.201)),
                    ((.147,.16,.201),(.131,.03,.046))):
            p = x+sign*a[0], y+a[1], z+a[2]
            q = x+sign*c[0], y+c[1], z+c[2]
            b.rod(p,q,.017,'life_oak',n=5)
    b.box((x,y-.167,z+.162),(.079,.009,.038),'life_flax')
    b.rod((x-.051,y,z+.41),(x,y,z+.475),.009,'black',n=5)
    b.rod((x+.051,y,z+.41),(x,y,z+.475),.009,'black',n=5)


def _bottle(b,x,y,z):
    b.cylinder((x,y,z+.104),.041,.208,'glass_light',n=10)
    b.cylinder((x,y,z+.222),.041,.029,'glass_light',n=10,r2=.023)
    b.cylinder((x,y,z+.249),.022,.025,'life_mint',n=10)
    b.cylinder((x,y,z+.132),.042,.061,'white',n=10)


def _book(b,x,y,z):
    b.box((x,y,z+.013),(.208,.293,.026),'life_flax',-.12)
    b.box((x,y,z+.029),(.217,.301,.006),'life_binding',-.12)
    b.box((x,y-.052,z+.033),(.139,.035,.003),'paving',-.12)


def _stairs(b):
    from yibin_waterfront import (BAG_SEAT, CURB, CURB_WIDTH, LEFT, LOWER_RUN,
                                  MAIN_STEPS, RISE, RUN, SEATS, SEAT_HEIGHT,
                                  STEPS, right, seat_centre, tread)
    rng = Random(10546)
    for i in range(STEPS):
        t,z = tread(i)
        y = -21.-t
        if i == BAG_SEAT:
            x,width = SEATS[i]
            cy = -21.-seat_centre(i)
            _satchel(b,x-.04,cy+.032,z+SEAT_HEIGHT,'life_bag')
            _bottle(b,x+.30,cy-.018,z+SEAT_HEIGHT)
            _book(b,x+width*.36,cy+.023,z+SEAT_HEIGHT)
        if b.lod == 2:
            continue
        left,run = (LEFT,RUN) if i<MAIN_STEPS else (CURB+CURB_WIDTH,LOWER_RUN)
        for side in (-1,1):
            edge = left+.31 if side<0 else right(t+run*.5)-.31
            # Keep leaves on their own tread and out from under timber seats.
            reach = .78 if side<0 else 1.25
            for k in range(rng.randrange(1,7)):
                _leaf(b,rng,edge-side*rng.random()**2*reach,
                      y+rng.uniform(-.2,.2)*run,z+.007,1.12)
            b.box((edge-side*.32,y+run*.38,z+.006),(.91,.047,.004),'life_silt')
            if i % 3 == 1 and i<STEPS-1:
                # Narrow scuppers sit below the diffuser on these low risers.
                b.box((edge,y-run*.5-.012,z-RISE+.013),(.325,.029,.015),'life_damp')
                for j in range(-2,3):
                    b.box((edge+j*.051,y-run*.5-.028,z-RISE+.013),(.017,.009,.014),'frame')
    # Landing paving expansion joints and two narrow slotted drains.
    for x in [-29.8,-6.2]:
        b.box((x,-41.87,-.987),(.134,4.5,.012),'life_damp')
        if b.lod < 2:
            for j in range(47):
                b.box((x,-39.69-j*.094,-.978),(.116,.058,.007),'steel')
    for j in range(-4,5):
        b.box(((-26+4*j)*.68,-42.06,-.986),(.019,4.9,.006),'life_silt')
    if b.lod < 2:
        for _ in range(92):
            _leaf(b,rng,rng.uniform(-30.5,-5.4),-39.7-rng.random()**2*3.93,-.986,1.27)


def _cone(b,x,y,a):
    if b.lod < 2:
        from yibin_gatework import cone
        return cone(b,x,y,a)
    b.box((x,y,.159),(.406,.407,.052),'rubber',a)
    b.cylinder((x,y,.466),.158,.579,'life_safety',n=14,r2=.029)
    for i in range(2):
        b.cylinder((x,y,.409+.176*i),.119-.039*i,.081,'white',n=14,r2=.101-.039*i)
    b.cylinder((x,y,.751),.029,.017,'life_safety',n=14,r2=.023)


def _wear(b,rng,x,y,z,r,color):
    n = 9
    points = [(x,y,z)]
    for i in range(n):
        a = i*tau/n
        w = rng.uniform(.46,1.28)*r
        points.append((x+w*cos(a),y+.69*w*sin(a),z+rng.uniform(0,.0008)))
    b.mesh(points, [(0,i+1,(i+1)%n+1) for i in range(n)], color)


def _gate(b):
    rng = Random(5301)
    # End of the drainage line and folding gate. Keep the centre lane
    # usable and the front of the name stone clear.
    for x,y in ((-5.88,-276.66),(-6.38,-280.44),(9.86,-276.04),(18.38,-278.73)):
        _cone(b,x,y,rng.uniform(-.58,.73))
    for sign in (-1,1):
        x = 2+sign*16.79
        b.box((x,-275.1,.205),(.528,.69,.148),'stone')
        b.box((x,-275.1,.783),(.38,.485,1.073),'life_damp')
        b.box((x,-275.1,1.32),(.39,.49,.077),'frame')
        b.box((x,-275.35,1.119),(.246,.022,.251),'glass_dark')
        b.box((x,-275.37,1.08),(.21,.021,.024),'life_mint')
        if b.lod == 2:
            continue
        # Faint disjoint rubber scuffs and small aggregates along the
        # two vehicle wheelpaths. The middle slab is a separate level.
        for side in (-1,1):
            cx = 2+sign*11.52+side*.819
            for j in range(58):
                y = rng.uniform(-303.,-275.63)
                x = cx+sign*.0032*(y+275.)**2
                angle = -.0064*sign*(y+275.)
                b.box((x+rng.uniform(-.16,.16),y,rng.uniform(.1353,.1362)),
                      (rng.uniform(.012,.094),rng.uniform(.028,.78),.001),
                      'life_scuff',angle)
        for _ in range(98):
            x = 2+sign*rng.uniform(5.3,19.5)
            y = -275.34-14.*rng.random()**2
            if rng.random() > .5:
                _leaf(b,rng,x,y,.1365,1.12)
            else:
                _wear(b,rng,x,y,.1357,rng.uniform(.015,.107),'life_silt')
        for _ in range(42):
            _leaf(b,rng,2+sign*rng.uniform(1.,7.6),rng.uniform(-275.67,-275.25),.136,1.19)
    # Two dissimilar tie-down grates for the paved apron.
    for x,y,a in ((-11.45,-285.75,.43),(14.93,-291.24,-.58)):
        b.cylinder((x,y,.131),.408,.017,'frame',n=24)
        b.cylinder((x,y,.142),.37,.009,'life_damp',n=24)
        for j in range(-4,5):
            k = j*.068
            b.box((x-k*sin(a),y+k*cos(a),.147),
                  (2*sqrt(.337**2-k*k),.018,.006),'steel',a)


def _badge_lamps(b, cx, cy):
    """Seven garden spots on the original pivots. Fittings are inferred."""
    from yibin_gatework import _turn

    shell = b.define('yb_spot_housing', '#3c4344', .43, .32)
    shell['soft_fabric'] = True  # Kit smooths only this material's connected faces.
    if b.lod < 2:
        cup = b.define('yb_spot_reflector', '#aeb7b7', .23, .87)
        cup['soft_fabric'] = True
    n = (48, 32, 12)[b.lod]
    length = hypot(.143, .076)
    c, s = .143/length, .076/length
    for i in range(7):
        a = (i+.17)*tau/7
        u, v = cos(a), sin(a)
        x, y = cx+5.13*u, cy+5.13*v

        def point(side, up, depth):
            radial = up*s-depth*c
            return x+radial*u+side*v, y+radial*v-side*u, .51+up*c+depth*s

        if b.lod == 2:
            # One recessed aperture, no individual optics or hardware.
            b.cylinder((x,y,.425),.096,.176,'frame',n=8)
            circle = [(cos(j*tau/n), sin(j*tau/n)) for j in range(n)]
            rings = [[point(r*p,r*q,d) for p,q in circle]
                     for r,d in ((.078,-.034),(.122,.181),(.084,.166))]
            faces = [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
            b.mesh(rings[0]+rings[1],faces,shell)
            b.mesh(rings[1]+rings[2],faces,'frame')
            b.face(rings[0][::-1],'frame')
            b.face(rings[2],'light')
            continue

        # Plate bites 5 mm into the turf at .342. The fork carries the
        # cross-pin above the swivel, clear of the back of the tilted can.
        b.cylinder((x,y,.351),.187,.028,'life_damp',n=n)
        b.cylinder((x,y,.376),.073,.022,'frame',n=n)
        b.box((x,y,.394),(.048,.222,.014),'frame',a)
        for h in range(3):
            t = h*tau/3
            b.cylinder((x+.149*cos(t),y+.149*sin(t),.371),.017,.023,'steel',n=6)
        for side in (-1,1):
            p, q, _ = point(side*.105,0,0)
            b.box((p,q,.4555),(.048,.012,.109),'frame',a)
            b.rod(point(side*.078,0,0),point(side*.116,0,0),.028,'frame',16)
            b.rod(point(side*.116,0,0),point(side*.125,0,0),.014,'steel',6)

        # Rolled rear shoulder, cast barrel and a lip that shades the
        # recessed optics when viewed from the side. (depth, radius) in m.
        _turn(b, point, ((-.033,.043),(-.033,.069),(-.031,.076),(-.026,.081),
                         (-.018,.084),(.014,.088),(.123,.111),(.141,.113),
                         (.145,.114),(.148,.120),(.152,.122),(.177,.122),
                         (.181,.119),(.182,.115),(.182,.108),(.180,.105),
                         (.175,.104),(.153,.104),(.150,.097),(-.019,.043)), n, shell)
        b.rod(point(0,0,-.036),point(0,0,-.024),.049,'frame',n)
        for d in (.054,.076,.098):
            r = .088+(d-.014)*.211
            _turn(b,point,((d,r-.002),(d,r+.007),(d+.002,r+.009),
                           (d+.007,r+.009),(d+.009,r+.007),(d+.009,r-.001)), n, shell)

        # Seven spun reflectors around warm cores. Retain the common light
        # material so the blue-hour rig still controls all the emitters.
        b.rod(point(0,0,.154),point(0,0,.158),.105,'rubber',n)
        for j in range(7):
            t = j*tau/6
            r = .064 if j < 6 else 0.
            p, q = r*cos(t), r*sin(t)
            def cell(dx,dy,d):
                return point(p+dx,q+dy,d)
            _turn(b,cell,((.157,.029),(.167,.030),(.170,.028),
                          (.170,.026),(.159,.014),(.157,.014)), 16, cup)
            b.face([cell(.015*cos(k*tau/16),.015*sin(k*tau/16),.159)
                    for k in range(16)],'light')


def _badge(b):
    rng = Random(15973)
    # The real emblem rises from a yellow flower ring. Leave the existing
    # trimmed shrubs in place and plant the exposed edge with varied heads.
    cx, cy, r = 1.8, -221., 10.28
    n = 100
    for i in range(n):
        a = tau*(i+.5)/n
        u, v = cos(a), sin(a)
        b.box((cx+r*u,cy+r*v,.207+rng.uniform(-.004,.003)),
              (.17,r*tau/n-.004,.153), 'stone' if i % 7 else 'concrete', a)
    # Film accents use the same linked crowns as the full border.
    for i in range(29 if b.lod == 2 else 0):
        a = rng.uniform(0,tau)
        x, y = cx+10.05*cos(a), cy+10.05*sin(a)
        _tuft(b,rng,x,y,.195,rng.uniform(.23,.49),6)
        for _ in range(2):
            t = a+rng.uniform(-.044,.044)
            q = 9.94+rng.uniform(-.19,.13)
            p, k = cx+q*cos(t), cy+q*sin(t)
            h = .25+rng.uniform(.16,.38)
            tint = 'life_bloom' if rng.random() < .72 else 'life_petal'
            b.rod((x,y,.205),(p,k,h),.007,'life_rush',n=4)
            b.sphere((p,k,h),(.054,.055,.031),tint,6,2)
    _badge_lamps(b,cx,cy)
    if b.lod == 2:
        return
    # Leave a maintenance ring around every housing.
    scatter = Random(83941)
    blades = [b.define('校徽草叶%02d'%j, c, .86) for j,c in enumerate(
        ('#4f702d','#597238','#6a7a3b','#364920','#8e934e','#72763a'))]
    for _ in range(9700):
        t=scatter.random()*tau
        d=6.9*sqrt(scatter.uniform(.044,1.))
        if abs(d-5.13)<.23 and abs((t*7/tau-.17+.5)%1-.5)<.047:continue
        x,y=cx+d*cos(t),cy+d*sin(t)
        n=int((2+sin(2*x+1.8*y)+cos(d*3)+scatter.random()*2)*.84)
        h=scatter.uniform(.043,.127) * (.9+.172*sin(x+3*y))
        for j in range(3):
            a=t+2.21*j+scatter.random()
            i,k=cos(a)*.017,sin(a)*.017
            b.face([(x-k,y+i,.338),(x+k,y-i,.338),(x+3*i,y+3*k,.342+h)], blades[n])
    for _ in range(392):
        angle = rng.uniform(pi*1.03,pi*1.94)
        radius = 10.42+7.3*rng.random()**4
        x,y = cx+radius*cos(angle),cy+radius*sin(angle)
        if rng.random() < .32:
            _wear(b,rng,x,y,.1358,rng.uniform(.028,.12),'life_scuff')
        else:
            _leaf(b,rng,x,y,.1362,1.09)
    for _ in range(61):
        _leaf(b,rng,rng.uniform(-9.85,10.55),rng.uniform(-244.9,-238.3),.1362)


def _library(b):
    rng = Random(12340)
    for sign in (-1, 1):
        for j in range(10):
            x = sign*(29+3.5*j)
            # Clipped shrubs stand above small beds, with sparse shoots
            # and mulched corners. Topsoil is .61 m above campus datum.
            for _ in range(2 if b.lod == 2 else 7):
                p = x+rng.uniform(-1.05,1.05)
                q = -47.3+rng.uniform(-1.,1.)
                _tuft(b,rng,p,q,.59,rng.uniform(.13,.49),10)
            if b.lod < 2:
                for _ in range(16):
                    _leaf(b,rng,x+rng.uniform(-1.,1.),-47.3+rng.uniform(-1.,1.),.613,1.14)
                for _ in range(9):
                    _leaf(b,rng,x+rng.uniform(-1.53,1.46),-48.52-rng.random()**2*1.72,.136)
    # Recessed entrance mats, low queue delineators, and a few damp patches
    # at the drip edge of the canopy. Keep the axial flag steps unobstructed.
    for x in (-2.,3.,8.,16.):
        b.box((x,-30.63,.15),(2.28,1.48,.029),'life_damp')
        if b.lod < 2:
            for i in range(10):
                b.box((x,-31.28+.13*i,.169),(2.21,.061,.009),'frame')
    for x in (1.42,4.66):
        for y in (-31.38,-33.66,-35.94):
            b.cylinder((x,y,.166),.174,.065,'frame')
            b.cylinder((x,y,.61),.043,.89,'silver')
            b.cylinder((x,y,1.018),.058,.091,'frame')
        b.box((x,-33.66,1.025),(.021,4.56,.046),'life_binding')
    if b.lod < 2:
        for j in range(156):
            x = rng.uniform(-46.41,26.07)
            y = -29.33-rng.random()**2*5.68
            if any(abs(x-door) < 1.5 for door in (-2.,3.,8.,16.)):
                continue
            _leaf(b,rng,x,y,.136,1.04)
        for x in (-13.7,-8.79,10.91,23.38):
            for j in range(18):
                _wear(b,rng,x+rng.uniform(-.82,.69),-31.89+rng.uniform(-.39,.37),
                      .1357,rng.uniform(.014,.17),'life_scuff')
    # Scattered items at the semicircular landing opposite the lake.
    for r,a in ((7.47,2.174),(8.45,3.934)):
        z = .48+.31*round((r-6.5)/.97)
        _satchel(b,12+r*cos(a),146+r*sin(a),z,'life_bag')
        _bottle(b,12+r*cos(a+.084),146+r*sin(a+.084),z)
    if b.lod < 2:
        for i in range(68):
            a = rng.uniform(-1.51,1.51)
            r = rng.uniform(3.1,5.47)
            _leaf(b,rng,12+r*cos(a),146+r*sin(a),-.726,1.18)


def _fixtures(plan,col,lod):
    # Store one copy per kind and paint variation. Locations follow the main
    # library coordinate frame. Irregular stagger leaves space between bars.
    x0,y0 = plan['origin']
    yaw = radians(plan['yaw'])
    c, s = cos(yaw), sin(yaw)
    meshes = {}
    def place(kind, x, y, offset, seed=0, z=.134):
        key = kind, seed
        if key in meshes:
            o = meshes[key].copy()
            col.objects.link(o)
        else:
            label = '校园生活 · '+{'bike':'单车','scooter':'电动车','bin':'分类桶',
                                 'yibin_bin':'不锈钢分类桶',
                                 'bench':'长椅','rack':'车架'}[kind]
            b = Kit(label, col, lod=max(1,lod),uv=lod != 2)
            if kind in ('bike','scooter') and lod < 2:
                import yibin_cycles
                o = yibin_cycles.prototype(b,kind,seed)
            else:
                props.build(b,kind,seed)
                o = b.flush()
            meshes[key] = o
        o.location = (x0+c*x-s*y,y0+s*x+c*y,z)
        o.rotation_euler.z = yaw+radians(offset)
    if lod < 2:
        for x,y,a,kind,seed in (
            (-18.27,-276.64,-7,'scooter',1), (-19.45,-277.28,13,'bike',0),
            (23.28,-278.17,-24,'bike',2), (-13.72,-235.74,-140,'bike',1),
            (-14.61,-235.34,-147,'scooter',5), (15.89,-234.81,27,'bike',4),
            (-22.574,-35.70,3,'bike',5), (-18.67,-35.85,-9,'scooter',1),
            (-21.23,-35.716,14,'bike',3), (23.912,-36.08,-11,'bike',2),
            (26.86,-35.57,-7,'scooter',5), (-38.52,-37.25,74,'bike',4),
        ):
            place(kind,x,y,a,seed)
    place('rack',-21.1,-36.24,0)
    place('rack',24.53,-36.61,0)
    place('bench',-31.84,-32.34,0)
    place('bench',-29.40,-32.34,0,1)
    # Stainless bin with a cigarette tray, after a Dec 2026 photo of the
    # bin beside the library (sizes estimated, see props._yibin_bin).
    place('yibin_bin',-27.11,-32.42,3)
    place('bin',15.41,-238.29,-45)
    place('bench',-17.86,-241.33,59,1)
    place('bin',-15.97,-242.89,59)


def build(plan,col,lod):
    """Install once with the Yibin site layout, before assigning lookdev."""
    axis = (*plan['origin'],0.)
    yaw = radians(plan['yaw'])
    def part(title,proc,origin=axis,angle=yaw,smooth=False):
        b = Kit('校园生活 · '+title, col, lod=lod, uv=False)
        _palette(b)
        proc(b)
        o = b.flush()
        if smooth:
            for face in o.data.polygons:
                face.use_smooth = True
        o.location = origin
        o.rotation_euler.z = angle
    part('岸石与水草', lambda b:_wateredge(b,plan), (0.,0.,0.), 0., smooth=True)
    if lod < 2:
        from yibin_floating import build as floating_leaves
        floating_leaves(plan, col, lod)
    stage = next(q for q in plan['buildings'] if q['kind']=='activity')
    x,y,a = stage['pose']
    part('临水台阶',_stairs,(x,y,.134),radians(a))
    part('校门车行区',_gate)
    part('校徽花池',_badge)
    part('图书馆与亲水平台',_library)
    _fixtures(plan,col,lod)
    import yibin_streetscape
    yibin_streetscape.build(plan,col,lod)
