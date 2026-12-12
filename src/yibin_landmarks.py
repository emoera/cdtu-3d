"""Yibin campus landmarks, modelled in metres around each asset's centre.

The camera-independent library is made of a glazed core, an offset podium, a
pierced rainscreen with deep returns and two discontinuous ribbons of glass.
See docs/yibin/landmarks.md for the photo key and limits of the reconstruction.
"""
from math import cos, sin, pi, atan2, hypot
from random import Random

# Ceramic, limestone, anodized bronze and differently tinted sealed glazing.
_FACE = ('yb_lime', 'yb_lime', 'yb_ivory', 'yb_lime', 'yb_sand')
_GLASS = ('glass_yb_blue', 'glass_yb_tea', 'glass_yb_blue', 'glass_yb_smoke')
_PALETTE = {
    'yb_lime': ('#e2ded2', .60, 0),
    'yb_ivory': ('#ece9df', .64, 0),
    'yb_sand': ('#d4cfc1', .65, 0),
    'yb_marble': ('#f0ece4', .30, .03),
    'yb_shadow': ('#8e8779', .68, 0),
    'yb_clay': ('#b96337', .54, .03),
    'yb_copper': ('#db8a56', .32, .47),
    'yb_brass': ('#eaba58', .26, .56),
    'yb_oxide': ('#452d26', .71, .24),
    'yb_brown': ('#503e32', .51, .15),
    'glass_yb_blue': ('#264755', .13, .35),
    'glass_yb_tea': ('#305362', .18, .37),
    'glass_yb_lake': ('#698ca1', .13, .31),
    'glass_yb_pale': ('#99afbc', .17, .28),
    'yb_fins': ('#758389', .34, .45),
    'glass_yb_smoke': ('#1d3542', .14, .41),
    'yb_glasscap': ('#507178', .16, .41),
    'yb_frame': ('#273a40', .32, .62),
    'yb_sedge': ('#728244', .86, 0),
    'yb_hedge': ('#42591e', .87, 0),
    'yb_leaf': ('#628032', .86, 0),
    'yb_leaftip': ('#829c3b', .79, 0),
    'yb_marigold': ('#f6b822', .74, 0),
    'yb_yellow': ('#ffee66', .67, 0),
}


def _palette(b):
    for k, spec in _PALETTE.items():
        b.define(k, *spec)


# Right handed local (u, v, z) frame, -v points toward the observer.
class _Side:
    def __init__(self, b, xy, turn=0):
        self.b, self.xy, self.angle = b, xy, turn
        self.c, self.s = cos(turn), sin(turn)

    def pt(self, u, v, z):
        return (self.xy[0] + u*self.c - v*self.s,
                self.xy[1] + u*self.s + v*self.c, z)

    def box(self, u, v, z, w, d, h, mat):
        self.b.box(self.pt(u, v, z), (w, d, h), mat, self.angle)

    def extents(self, x0, x1, v, z0, z1, depth, mat):
        if x1 > x0+.001 and z1 > z0+.001:
            self.box((x0+x1)*.5, v, (z0+z1)*.5, x1-x0, depth, z1-z0, mat)

    def panel(self, x0, x1, z0, z1, depth, mat, face=0.0):
        if self.b.lod < 2:
            self.extents(x0, x1, face+depth*.5, z0, z1, depth, mat)
        elif x1 > x0 and z1 > z0:
            self.b.face([self.pt(x0, face, z0), self.pt(x1, face, z0),
                         self.pt(x1, face, z1), self.pt(x0, face, z1)], mat)


def _ribbon(side, a, b, z0, z1, step=1.33, recess=.22, tint='glass_yb_blue',
            doors=(), lit=False):
    """Continuous glazing including transoms, returns, fins and door pulls."""
    block = side.extents
    atrium = z1-z0 > 7.1
    if atrium:
        tint = 'glass_yb_lake'
    block(a, b, recess+.06, z0, z1, .12, tint)
    for x in (a, b):
        side.box(x, recess*.5, (z0+z1)/2, .1, recess+.1, z1-z0, 'yb_frame')
    for z in (z0+.06, z1-.06):
        side.box((a+b)/2, recess*.5, z, b-a, recess+.08, .12, 'yb_shadow')
    if lit:
        side.box((a+b)/2, .065, z1-.085, b-a, .10, .046, 'light')
    if side.b.lod >= 2:
        return
    count = max(2, round((b-a)/step))
    bays = max(1, round((z1-z0)/3.9))
    for i in range(count+1):
        x = a+(b-a)*i/count
        mullion = (.157 if i%4 == 0 else .114) if atrium else .076
        side.box(x, recess-.07, (z0+z1)/2, mullion, .24 if atrium else .17,
                 z1-z0, 'yb_fins' if atrium else 'yb_frame')
        if i < count and i % 5 == 1:
            side.panel(x+.04, x+(b-a)/count-.04, z0+.10, z1-.10, .008,
                       'glass_yb_pale' if atrium else 'glass_yb_tea', recess-.01)
    for i in range(bays):
        for t, th in ((.72, .046), (.98, .108)):
            z = z0+(z1-z0)*(i+t)/bays
            side.box((a+b)/2, recess-.04, z, b-a, .108, th, 'yb_frame')
    if side.b.lod < 2 and atrium:
        for i in range(1,bays):
            floor = z0+(z1-z0)*i/bays
            side.box((a+b)/2,recess-.025,floor-.31,b-a,.063,.48,'glass_yb_tea')
            for j in range(count):
                if (j*7+i*11)%13 < 4:
                    x = a+(b-a)*(j+.5)/count
                    tint = 'glass_yb_pale' if (j+i)%3 else 'glass_yb_smoke'
                    side.box(x,recess-.032,floor-.92,(b-a)/count-.14,.039,.65,tint)
    for x in doors:
        for dx in (-1.88, -1.13, 0, 1.13, 1.88):
            side.box(x+dx, recess-.15, z0+1.40, .093, .12, 2.80, 'silver')
        for z in (.10, 2.8):
            side.box(x, recess-.16, z0+z, 3.76, .12, .13, 'silver')
        for dx in (-.17, .17):
            side.box(x+dx, recess-.26, z0+1.23, .036, .065, .72, 'yb_brass')


def _tiles(side, a, b, z0, rows, pitch, course, rng, phase=0, margin=1.6):
    """Staggered silver-white panels in front of recessed strip glazing."""
    if b <= a+.1 or rows < 1:
        return
    block = side.extents
    h = rows*course
    block(a, b, .29, z0, z0+h, .10, 'glass_yb_blue')
    margin = min((b-a)/3, margin)
    for lo, hi in ((a, a+margin), (b-margin, b)):
        block(lo, hi, .113, z0, z0+h, .232, 'yb_lime')
    start, finish = a+margin, b-margin
    for j in range(rows):
        bot, top = z0+j*course, z0+(j+1)*course
        if side.b.lod == 0:
            for lo, hi in ((a, start), (finish, b)):
                side.box((lo+hi)*.5, -.005, bot, hi-lo, .012, .014, 'yb_shadow')
        # Only the cladding alternates. Slender supports remain behind it.
        x = start - ((j+phase) % 2)*pitch
        while x < finish:
            x0, x1 = max(start, x), min(finish, x+pitch*1.15)
            if x1 > x0+.025:
                side.panel(x0+.005, x1-.005, bot+.008, top-.008, .246,
                           rng.choice(_FACE))
            lo, hi = max(start, x+pitch*1.15), min(finish, x+2*pitch)
            if hi > lo+.07 and side.b.lod < 2:
                if rng.random() < .45:
                    side.b.face([side.pt(lo, .235, bot), side.pt(hi, .235, bot),
                                 side.pt(hi, .235, top), side.pt(lo, .235, top)],
                                rng.choice(_GLASS))
                if side.b.lod == 0 and j % 6 == 0:
                    side.box((lo+hi)/2, .156, bot+.022, hi-lo, .17, .041, 'yb_frame')
            x += 2*pitch


def _line(side, path, width, face, depth, mat):
    """Rectangular solid stroke in the local elevation plane."""
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        dx, dz = x1-x0, z1-z0
        length = hypot(dx, dz)
        if length < 1e-6:
            continue
        ux, uz = dx/length*width*.5, dz/length*width*.5
        ring = [(x0-ux+uz, z0-uz-ux), (x1+ux+uz, z1+uz-ux),
                (x1+ux-uz, z1+uz+ux), (x0-ux-uz, z0-uz+ux)]
        _extrusion(side, ring, face, depth, mat)


def _extrusion(side, ring, face, depth, mat):
    n = len(ring)
    if sum(p[0]*q[1] - p[1]*q[0] for p,q in zip(ring, ring[1:]+ring[:1])) < 0:
        ring = list(reversed(ring))
    verts = [side.pt(x, v, z) for v in (face, face+depth) for x,z in ring]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    faces.extend((i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n))
    side.b.mesh(verts, faces, mat)


def _seal(side, z, size):
    """Front square seal. Orthogonal strokes measured on the 2022 facade photo."""
    side.box(0, -.047, z, size, .16, size, 'yb_copper')
    # Control points in a 456-unit square. Top-left origin.
    paths = [
        [(0,18),(60,18),(60,1)], [(17,43),(59,43),(59,64),(2,64)],
        [(86,0),(86,63),(128,63),(128,438)], [(107,61),(107,21),(304,21)],
        [(129,43),(304,43)], [(3,85),(61,85),(61,20)],
        [(3,107),(61,107),(61,405)], [(3,131),(3,453)],
        [(43,130),(21,130),(21,105)], [(43,454),(43,151),(62,151)],
        [(20,454),(20,409),(42,409)], [(17,390),(61,390)],
        [(87,237),(87,85),(106,85),(106,195)], [(88,215),(125,215)],
        [(88,259),(128,259)], [(87,260),(87,282),(108,282)],
        [(84,305),(128,305)], [(87,327),(126,327)],
        [(151,107),(151,85)], [(151,240),(151,129),(193,129)],
        [(172,108),(193,108),(193,68),(325,68),(325,43)],
        [(151,219),(193,219),(193,151),(151,151)], [(151,174),(193,174)],
        [(216,67),(216,259),(65,259)], [(216,85),(260,85),(260,63)],
        [(238,64),(238,86)], [(238,107),(349,107)],
        [(285,85),(370,85),(370,130),(216,130)], [(261,109),(261,172),(303,172)],
        [(218,151),(326,151),(326,194),(218,194)], [(217,216),(371,216)],
        [(235,239),(349,239),(349,260),(197,260),(197,239)],
        [(329,132),(329,193),(413,193),(413,174)], [(348,151),(369,151),(369,172),(348,172),(348,151)],
        [(348,23),(348,64),(454,64)], [(365,42),(394,42),(394,3)],
        [(414,65),(414,21),(452,21)], [(391,62),(391,259),(434,259)],
        [(391,85),(413,85)], [(413,128),(413,106),(453,106)],
        [(414,215),(456,215)], [(454,237),(454,368),(391,368),(391,262)],
        [(152,258),(152,306),(372,306)], [(174,283),(371,283)],
        [(65,328),(392,328),(392,404)], [(194,348),(86,348),(86,371),(218,371)],
        [(217,328),(217,389),(130,389)], [(261,329),(261,349),(281,349)],
        [(260,391),(260,371),(302,371),(302,329)], [(325,389),(325,348),(349,348)],
        [(372,327),(372,372)], [(108,437),(108,391),(348,391),(348,454)],
        [(88,407),(88,436)], [(150,453),(150,410),(237,410)],
        [(239,433),(173,433)], [(261,391),(261,434),(282,434)],
        [(305,392),(305,436)], [(371,416),(371,452),(454,452)],
        [(392,434),(412,434),(412,392),(454,392)], [(437,392),(437,434)],
        [(390,304),(437,304),(437,281)], [(413,344),(434,344),(434,324)],
        [(434,133),(434,193)], [(435,155),(454,155)],
    ]
    k = size/456
    for i,path in enumerate(paths):
        _line(side, [((x-228)*k, z+(228-y)*k) for x,y in path],
              k*10.4, -.191-i*.00002, .07, 'yb_oxide')
    for x,y in ((19,18),(107,237),(172,196),(172,238),(236,173),(370,237),(325,21),
                (369,21),(435,44),(435,107),(435,237),(414,282),(239,370),(348,370),
                (282,414),(325,415),(325,436),(86,455),(19,432)):
        side.box((x-228)*k, -.165, z+(228-y)*k, k*10, .072, k*10, 'yb_oxide')


def _roof(b, w, d, h):
    """Ribbed roof lantern and parapet over the reading atrium."""
    b.box((0, 0, h-.94), (w-.34, d-.34, .3), 'yb_shadow')
    for i in (-1,1):
        for j in range(-2,3):
            v = j*3.5
            _ramp(b,(i*(w/2-1.2),v,h-.64),(i*(w/2-1.2),v+3.45,h-.64),.38,.22,'silver')
    for i in (1,-1):
        b.box((0, i*(d/2-.32), h-.4), (w-.35, .35, .82), 'yb_ivory')
        b.box((i*(w/2-.32), 0, h-.4), (.35, d-.32, .82), 'yb_ivory')
    r = min(w,d)*.168
    # Low cap. A high hemisphere breaks the straight parapet in the 2023
    # main-axis aerial view, even after accounting for the camera's pitch.
    rise = r*.15
    b.cylinder((0, 0, h-.35), r+.37, .91, 'yb_sand', 40)
    b.cylinder((0, 0, h+.093), r+.23, .12, 'yb_frame', 40)
    n, m = ((32,8) if b.lod < 2 else (20,5))
    def pt(i,j,delta=0):
        u,v = 2*pi*i/n, j/m*pi/2
        return ((r+delta)*cos(u)*cos(v), (r+delta)*sin(u)*cos(v), h+.15+(rise+delta)*sin(v))
    for i in range(n):
        for j in range(m):
            ring = [pt(i,j), pt(i+1,j), pt(i+1,j+1)]
            if j < m-1:
                ring.append(pt(i,j+1))
            b.face(ring, 'yb_glasscap' if i%4 else 'glass_yb_tea')
            if b.lod < 2:
                b.rod(pt(i,j,.04), pt(i,j+1,.04), .044, 'silver', 5)
                if j and j%2:
                    b.rod(pt(i,j,.05), pt(i+1,j,.05), .037, 'yb_frame', 5)
    b.cylinder((0,0,h+.16+rise), .46, .10, 'silver', 12)
    for x in (-w*.34, w*.34):
        for y in (-d*.235, 0, d*.235):
            b.box((x,y,h-.47), (6.3,10,.65), 'stone')
            for i in range(2):
                for j in range(3):
                    xx,yy = x+(i-.5)*2.8, y+(j-1)*3.05
                    b.box((xx,yy,h+.21), (2.45,2.76,.81), 'steel')
                    b.cylinder((xx,yy,h+.64), .94, .09, 'yb_frame', 12)
                    if b.lod == 0:
                        for a in range(4):
                            b.box((xx,yy,h+.7), (1.81,.048,.041), 'steel', a*pi*.25)
                        b.cylinder((xx,yy,h+.75), .19, .10, 'silver', 8)


def _ramp(b, p, q, width, depth, mat):
    x,y,z = p
    i,j,k = q
    length = hypot(i-x,j-y)
    u,v = (j-y)*width/length/2, (x-i)*width/length/2
    path = [(x+u,y+v,z), (i+u,j+v,k), (i-u,j-v,k), (x-u,y-v,z)]
    b.mesh([(a,b,c+t) for t in (-depth,0) for a,b,c in path],
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat)


def _terrace(b, west, back, x0, y0, h):
    b.box(((west+x0)/2, (y0+back)/2, h-.27),
          (x0-west, back-y0, .54), 'yb_sedge')
    # Grass terrace and meandering paved path visible along the lower west wing.
    for i in range(32):
        def p(t):
            return (west+(x0-west)*(.36+.11*sin(t*pi*4)),
                    y0+1.55+(back-y0-3.1)*t,h+.032)
        _ramp(b, p(i/32), p((i+1)/32), 1.65,.10,'paving')
        if i in (0,31):
            x,y,z = p(i//31)
            _ramp(b,(x,y,z),(x0,y,z),1.65,.10,'paving')
    # Triangular sunken light well with a raised stone curb.
    ring = [(x0-1.35,-4.8), (west+9.5,4.55), (x0-1.35,5.55)]
    b.face([(x,y,h+.055) for x,y in reversed(ring)], 'glass_dark')
    for p,q in zip(ring, ring[1:]+ring[:1]):
        _ramp(b, (*p,h+.42), (*q,h+.42), .27,.43,'yb_ivory')
    for x in (west+.14, x0-.14):
        b.box((x, (back+y0)*.5, h+.08), (.28, back-y0, .30), 'yb_lime')
    for y in (y0+.14, back-.14):
        b.box(((west+x0)*.5,y,h+.08), (x0-west,.28,.30), 'yb_lime')
    rail = [(x0-.4,y0+.22),(west+.22,y0+.22),(west+.22,y0+26.5),
            (west+.22,y0+32.),(west+.22,back-.22),(x0-.4,back-.22)]
    for j,(p1,p2) in enumerate(zip(rail,rail[1:])):
        if j == 2:
            continue
        for z in (.58,1.05):
            b.rod((*p1,h+z),(*p2,h+z),.031,'steel',6)
        if b.lod == 0:
            n = int(hypot(p2[0]-p1[0],p2[1]-p1[1])/1.48)
            for i in range(n+1):
                x,y = [v+(w-v)*i/n for v,w in zip(p1,p2)]
                b.cylinder((x,y,h+.61),.03,.91,'steel',6)
    # The open exterior stair runs from the front up the outside of the terrace.
    y1, y2 = y0+1.35, y0+27
    x = west-2.15
    n = max(2,round(h/.167))
    for i in range(n):
        step = (y2-y1)/n
        top = (i+1)*h/n
        b.box((x,y1+(i+.5)*step,top/2), (4.24,step+.006,top), 'stone')
    for a in (-2.06,2.06):
        _ramp(b,(x+a,y1,.8),(x+a,y2,h+.8),.23,1.3,'yb_lime')
        if b.lod == 0:
            b.rod((x+a,y1,.94),(x+a,y2,h+.94),.036,'steel')
    b.box((x, y2+1.64, h/2), (4.34,3.3,h), 'yb_lime')


def _annex(b, w, d, plinth):
    """Lake-facing lower pavilion. Recessed sloping glazing under a turf roof."""
    for a,c,xy,turn in ((-24,7,(0,d/2+17.5),pi),(-8,12,(w/2+12,13),pi/2)):
        s = _Side(b,xy,turn)
        h = plinth*.52
        recess = 2.14
        depth = 18 if turn == pi else 12.2
        _ramp(b,s.pt(a,0,h),s.pt(c,0,h),.41,.55,'yb_ivory')
        s.box((a+c)/2,(recess+depth)*.5,-.075,c-a,depth-recess,.18,'concrete')
        s.box((a+c)/2,depth*.5,h-.31,c-a,depth,.62,'yb_lime')
        s.box((a+c)/2,depth*.5,h+.06,c-a-.39,depth-.32,.12,'yb_sedge')
        for x in (a,c):
            s.box(x,depth*.5,h*.5,.37,depth,h,'yb_lime')
            _ramp(b,s.pt(x,recess,.04),s.pt(x,0,h),.56,.50,'yb_lime')
        x1=a+(c-a)*.22
        for x,y,mat in ((a,x1,'yb_clay'),(x1,c,'glass_yb_blue')):
            b.face([s.pt(x,recess,0),s.pt(y,recess,0),s.pt(y,.03,h),
                    s.pt(x,.03,h)],mat)
        for i in range(16):
            x = x1+(c-x1)*i/15
            b.rod(s.pt(x,recess-.05,0),s.pt(x,-.02,h),.083,'yb_frame',6)
        _ribbon(s, a+.2,c-.2,0,h-.58,1.72,3.8)
        for j in range(1,4):
            s.box(a+(c-a)*j/4,depth-.25,h*.5,.48,.42,h,'concrete')


def library(b, w=54.0, d=58.0, h=40.2, floors=8):
    """Build around the centre of the tall block. The podium extends to its left.

    Bay courses come from the elevations. 'floors' is a compatibility argument
    and is not interpreted as a count of alternating rows in the stone screen.
    """
    _palette(b)
    rng = Random(231)
    u = h/60.5
    pitch = w/29
    a,c = -w/2,w/2
    back = d/2
    west = a-23.2
    plinth = 17.5*u
    z1,z2,z3,z4 = 17.5*u,21*u,38*u,41.5*u
    def fill(s,x0,x1,z0,z1,mat='yb_lime'):
        s.extents(x0,x1,.137,z0,z1,.278,mat)
    def fascia(s,x0,x1,z0,z1,rows,phase=0,margin=2.1):
        _tiles(s,x0,x1,z0,rows,pitch,(z1-z0)/rows,rng,phase,margin)
    f = _Side(b,(0,-back))
    left = _Side(b,(a,0),-pi/2)
    right = _Side(b,(c,0),pi/2)
    rear = _Side(b,(0,back),pi)
    baseleft = _Side(b,(west,0),-pi/2)
    # Shadowed masses close the envelope even at grazing angles.
    b.box(((west+c)/2,0,(z1-.16)/2), (c-west-2.95,d-3.1,z1-.16), 'yb_frame')
    b.box((0,0,(z1+h-1.1)/2), (w-5.2,d-4.9,h-1.1-z1), 'yb_frame')
    b.box(((west+c)/2,0,.095), (c-west-.14,d-.14,.19), 'yb_sand')
    b.box(((west+c)/2,0,-.077), (c-west-.25,d-.25,.17), 'concrete')
    b.box((west-2.17,-back+15.72,-.077), (4.25,28.61,.17),'concrete')
    # Main entrance and the separate side door behind the upper pedestrian deck.
    ledge = 7.5*u
    _ribbon(f,-5,c-.27,.11,ledge,1.48,1.11,doors=(-2,3,8,16))
    fill(f,-17.75,-5,0,ledge)
    for j in range(1,8):
        f.box(-11.38,-.008,ledge*j/8,12.73,.016,.024,'yb_shadow')
    for i in range(1,6):
        f.box(-17.75+i*2.125,-.008,ledge*.5,.021,.016,ledge,'yb_shadow')
    f.box(6.26,-1.34,ledge+.11,41.5,2.96,.24,'yb_copper')
    f.box(6.26,-2.68,ledge-.025,41.3,.068,.047,'light')
    if b.lod < 2:
        for i in range(13):
            x = -13.72 + 3.30*i
            f.box(x,-1.25,ledge-.033,.19,.20,.068,'yb_frame')
            f.box(x,-1.25,ledge-.072,.146,.15,.015,'light')
            f.box(x,-1.43,ledge+.24,.026,2.76,.027,'yb_brown')
    _ribbon(f,west+6.6,west+15,.08,ledge,1.44,.69,doors=(west+10.7,))
    fill(f,west,west+6.6,0,ledge)
    fascia(f,west+15,-17.75,0,ledge,8,1,.55)
    fascia(f,west,c,ledge,z1-.6*u,9,0,2.2)
    fill(f,west,c,z1-.6*u,z1)
    # Front view. The upper glass slit runs to the right, the lower one to the left.
    _ribbon(f,a,c-11.85,z1,z2,1.34,2.04,lit=True)
    fascia(f,c-11.85,c,z1,z2,4,1,.85)
    fill(f,a,c,z2,z2+u)
    fascia(f,a,c,z2+u,z3-u,15,1,4.65)
    fill(f,a,c,z3-u,z3)
    _seal(f,(z2+z3)*.5,15*u)
    # A thin panel joint under the cap, returns and trimmed corners.
    if b.lod < 2:
        for x in (a+1.87,a+3.71,c-3.71,c-1.87):
            for lo,hi in ((z4,h),(z2,z3)):
                f.box(x,-.004,(lo+hi)*.5,.025,.011,hi-lo,'yb_shadow')
        for z in (h-.65,h-1.29):
            f.box(0,-.004,z,w,.011,.019,'yb_shadow')
    fascia(f,a,a+11.85,z3,z4,4,1,.82)
    _ribbon(f,a+11.85,c,z3,z4,1.32,2.04,lit=True)
    fill(f,a,c,z4,z4+1.5*u)
    fascia(f,a,c,z4+1.5*u,h-2*u,15,0,4.65)
    fill(f,a,c,h-2*u,h)
    for bot,top in ((z1,z2),(z3,z4)):
        for z in (bot,top):
            f.box(0,1.12,z,w,2.3,.11,'yb_sand')
    for x,corner_lo,corner_hi in ((a,z1,z2),(c,z3,z4),(c,0,ledge)):
        f.box(x*.972,.85,(corner_lo+corner_hi)/2,1.51,1.62,corner_hi-corner_lo,'glass_yb_blue')
        f.box(x*.998,.32,(corner_lo+corner_hi)/2,.071,.081,corner_hi-corner_lo,'yb_frame')
    # Left facade, facing the service forecourt. The upper reading room has
    # a single large reveal. Its outline is carried around all four jambs.
    _ribbon(left,-back,back,z1,z2,1.45,1.82)
    fascia(left,-back,back,z2,36.5*u,15,0,2.9)
    fascia(left,-back,-13.5,36.5*u,h-2*u,22,1,1.65)
    fascia(left,6.1,back,36.5*u,h-2*u,22,1,1.95)
    _ribbon(left,-13.5,6.1,36.5*u,h-2*u,1.47,.86)
    for x in (-13.5,6.1):
        left.box(x,.22,47.5*u,.24,1.38,22*u,'yb_shadow')
    fill(left,-back,back,h-2*u,h)
    _ribbon(baseleft,-back,back,0,ledge,1.46,.64,doors=(-5,-9))
    fascia(baseleft,-back,back,ledge,plinth,10,0,1.6)
    # The lake corner has a broad glazed wraparound slot. The orange returns
    # separate the curtain wall from the checkerboard skin.
    for s,p,q,opening,upper_slot in (
        (right,-back,back,8.9,True), (rear,a,c,4.75,False)):
        _ribbon(s,p,q,0,ledge,1.38,.57)
        fascia(s,p,q,ledge,plinth,10,1,1.3)
        if upper_slot:
            fascia(s,p,opening,z1,z3,19,1,2.5)
            _ribbon(s,p,opening,z3,z4,1.48,1.15)
            _ribbon(s,opening,q,z1,z4,1.53,1.1)
        else:
            _ribbon(s,p,opening,z1,z4,1.48,1.04)
            _ribbon(s,opening,q,z1,z2,1.58,1.32)
            fascia(s,opening,q,z2,z4,19,0,2.1)
        s.box(opening,.47,(z1+z4)*.5,.32,1.35,z4-z1,'yb_clay')
        s.box((p+q)/2, .72,z4,q-p,1.54,.15,'yb_ivory')
        fascia(s,p,q,z4,h-2*u,17,1,.85)
        fill(s,p,q,h-2*u,h)
    fascia(rear,-a,-west,0,z1,17,1,.85)
    # Seal the corner at the recessed glazing and cap the roof.
    b.box((c-.53,back-.53,(z1+z4)/2),(1.09,1.09,z4-z1),'glass_yb_smoke')
    _terrace(b,west,back,a,-back,plinth)
    _annex(b,w,d,plinth)
    _roof(b,w,d,h)


# Brush centrelines measured against the front stone. Each tuple is x,y,width
# on the glyph's own square. This preserves the irregular stroke widths and
# the traditional 業 and 學 visible in the site inscription.
_NAME = [
    # 成
    [[(6,82,5),(15,56,12),(34,26,8),(43,27,4)],
     [(34,28,6),(59,30,13),(68,32,3)],
     [(29,53,3),(44,48,6),(54,48,3),(37,74,2)],
     [(52,6,3),(56,9,11),(63,45,5),(72,73,8),(83,94,4)],
     [(86,34,1),(67,52,5),(51,69,3)],
     [(76,10,5),(81,18,14),(86,17,6)]],
    # 都
    [[(12,33,1),(26,32,4),(43,25,6)],
     [(27,10,2),(34,20,7),(35,45,3)],
     [(0,53,2),(23,45,5),(48,40,3)],
     [(61,19,3),(39,42,3),(8,73,6),(28,56,2)],
     [(24,62,4),(25,77,3),(39,62,4)],
     [(22,60,2),(46,49,6),(46,62,2),(42,73,5),(29,77,2)],
     [(52,38,4),(53,59,6),(49,103,4)],
     [(50,37,2),(66,28,4),(89,21,5),(71,42,5),(90,46,5),
      (93,54,5),(87,65,6),(72,69,5),(59,64,1)]],
    # 工
    [[(14,33,2),(26,26,7),(44,24,8),(69,24,9),(73,26,3)],
     [(38,26,8),(46,34,5),(50,56,8),(43,66,6)],
     [(4,68,1),(20,69,9),(41,67,11),(74,65,9),(92,67,3)]],
    # 業
    [[(37,11,3),(37,30,5)],[(51,4,4),(45,34,5)],
     [(23,18,2),(29,24,11),(29,29,5)],[(74,14,5),(63,22,9),(55,30,1)],
     [(2,40,1),(29,37,5),(64,32,5),(90,33,2)],
     [(21,42,3),(42,51,5)],[(63,39,2),(44,51,5)],
     [(21,55,2),(49,52,5),(73,51,2)],
     [(22,65,2),(47,62,5),(71,61,2)],
     [(17,76,3),(42,72,6),(73,71,5),(79,74,2)],
     [(42,55,2),(47,66,5),(44,99,2)],
     [(44,73,3),(25,88,7),(25,93,3)],[(48,75,3),(65,88,7),(78,89,2)]],
    # 學
    [[(18,8,1),(23,24,5),(20,42,4)],[(33,5,3),(23,19,4),(31,27,2)],
     [(36,16,2),(54,26,3)],[(55,11,3),(35,29,3)],
     [(35,32,2),(50,27,3)],[(55,13,1),(71,8,6),(69,35,5)],
     [(55,24,2),(67,20,5)],
     [(12,40,2),(8,49,8),(10,66,3)],
     [(12,47,2),(38,39,6),(73,35,8),(87,36,5),(66,51,2)],
     [(26,57,2),(52,47,7),(57,52,6),(43,65,4),(49,81,5),(53,94,4),(26,85,1)],
     [(22,71,2),(48,69,6),(78,66,6),(81,67,2)]],
    # 院
    [[(9,18,4),(17,34,6),(24,74,6),(22,92,3)],
     [(2,17,3),(26,11,10),(15,31,6),(32,34,5),(27,48,3)],
     [(39,6,2),(45,11,10),(52,13,2)],
     [(36,26,3),(33,53,7)],
     [(35,26,2),(55,21,7),(85,25,8),(74,39,2)],
     [(40,41,2),(65,38,6)],[(42,51,2),(79,47,6)],
     [(62,49,1),(48,61,5),(34,80,7)],
     [(64,52,2),(57,72,5),(64,85,6),(72,88,6),(94,80,9),(93,66,1)]],
]


def _brush(side, x, z, size, strokes):
    for j,points in enumerate(strokes):
        for _ in range(2 if side.b.lod < 2 else 1):
            smooth = [points[0]]
            for p,q in zip(points,points[1:]):
                for t in (.29,.71):
                    smooth.append(tuple(a*(1-t)+b*t for a,b in zip(p,q)))
            points = [*smooth,points[-1]]
        edges = []
        for i,(px,py,width) in enumerate(points):
            before = points[max(i-1,0)]
            after = points[min(i+1,len(points)-1)]
            angle = atan2(after[1]-before[1],after[0]-before[0])
            r = max(1.5,width)*.60
            edges.append([(x+(px-47-sign*r*sin(angle))*size/100,
                           z+(50-py-sign*r*cos(angle))*size/100) for sign in (1,-1)])
        verts = []
        faces = []
        for i,(p,q) in enumerate(edges):
            t = -.076-j*.00061
            for point,depth in ((p,t),(q,t),(q,.004),(p,.004)):
                verts.append(side.pt(point[0],depth,point[1]))
            k = i*4
            if k == 0:
                faces.append((3,2,1,0))
            else:
                for a in range(4):
                    c = (a+1)%4
                    faces.append((k-4+a,k-4+c,k+c,k+a))
        faces.append(tuple(range(k,k+4)))
        side.b.mesh(verts,[tuple(reversed(f)) for f in faces],'yb_brass')


def _hedge(b, x, y, w, d, side=0):
    b.box((x,y,.095),(w,d,.19),'soil')
    b.box((x,y,.195),(w-.04,d-.04,.21),'yb_hedge')
    rng = Random(110+side)
    for k in (1,-1):
        b.box((x+k*(w-.37)*.5,y,.22),(.37,d,.33),'yb_hedge')
        b.box((x,y+k*(d-.37)*.5,.22),(w,.37,.33),'yb_hedge')
    count = ((293,132,41) if side else (635,305,107))[min(2,b.lod)]
    for i in range(count):
        px = x+rng.uniform(-w*.49,w*.49)
        py = y+rng.uniform(-d*.45,d*.45)
        exterior = abs(px-x)>w/2-.51 or abs(py-y)>d/2-.50
        r = rng.uniform(.08,.19) * (1 if b.lod < 2 else 1.68)
        z = (.31 if exterior else .37) + rng.uniform(-.046,.046)
        b.sphere((px,py,z),(r,r*.81,r*.67),rng.choice(('yb_leaf','yb_hedge','yb_leaftip')),5,3)
        if not exterior and rng.random()<.89:
            if side:
                tone = rng.choice(('yb_marigold','yb_clay','red','red'))
            else:
                tone = rng.choice(('yb_yellow','yb_marigold','yb_marigold'))
            if b.lod == 0:
                for j in range(2 if side else 3):
                    theta = rng.random()*pi*2
                    xx = px+.65*r*cos(theta)
                    yy = py+.65*r*sin(theta)
                    head = z+r*.72+rng.uniform(.014,.087)
                    b.sphere((xx,yy,head),(r*.24,r*.24,r*.18),tone,5,2)
            else:
                b.sphere((px,py,z+.13),(r*.42,r*.42,r*.29),tone,5,3)


def _wicket(b, center, direction, width, d, h, rng):
    """Open vehicle canopy, a glazed office and the cut-out pedestrian gate."""
    x, s = center, direction
    a, c = -width*.5,width*.5
    low = .47*h
    edge = .77*h
    for k in (-1,1):
        side = _Side(b,(x+k*width*.5,0),k*pi*.5)
        side.extents(-d*.5,d*.5,.19,0,h,.39,'yb_lime')
    for z in (edge,h):
        b.box((x,0,z-.10),(width,d,.20),'yb_sand')
    b.box((x+s*width*.215,0,low*.5), (width*.48,d-1,low),'glass_yb_tea')
    for k in (-1,1):
        f = _Side(b,(x,-k*d*.5),0 if k==1 else pi)
        u = s*k
        # Offset glazed guard room tucked behind the open canopy.
        i,j = sorted((-.08*width*u,.46*width*u))
        _ribbon(f,i,j,.09,low,1.14,.45,doors=(u*width*.16,))
        f.box(.42*width*u,.21,h*.5,width*.16,.45,h,'yb_marble')
        i,j = sorted((-u*width*.5,u*width*.36))
        fascia = sorted((-u*width*.10,u*width*.36))
        _tiles(f,*fascia,0,7,.15*h/2.25,low/7,rng,0,.30)
        _tiles(f,i,j,low,7,.48,(edge-low)/7,rng,1,.30)
        f.box(0,.06,edge,width,.24,.21,'yb_lime')
        _tiles(f,i,j,edge,4,.52,(h-edge)/4,rng,0,.41)
        f.box(0,.07,h,width,.22,.10,'yb_marble')
        f.box(-width*.299*u,.08,low-.064,width*.37,.22,.17,'light')
        for px in (-.48,-.11):
            f.box(width*px*u,.21,low/2,.25,.52,low,'yb_marble')
        if b.lod < 2:
            for t in (-.39,-.285,-.18):
                f.box(width*t*u,.57,.48,.34,.85,.96,'steel')
                f.box(width*t*u,.57,.97,.29,.70,.06,'yb_frame')
                f.box(width*t*u,.50,1.23,.072,.075,.50,'steel')
                f.box(width*t*u,.50,1.51,.19,.13,.28,'yb_frame')
    # Two impact posts outside, one on either side of the pedestrian opening.
    for distance in (.64,.373*width):
        xx = x-s*(width*.5-distance)
        yy = -d*.5-.76
        b.cylinder((xx,yy,.051),.187,.094,'yb_frame',14)
        b.cylinder((xx,yy,.422),.109,.813,'steel',14)
        for zz in (.645,.736):
            b.cylinder((xx,yy,zz),.113,.05,'red',14)
        b.cylinder((xx,yy,.831),.113,.047,'silver',14,.086)
        if b.lod == 0:
            for angle in (0,pi/2,pi,3*pi/2):
                b.cylinder((xx+.146*cos(angle),yy+.146*sin(angle),.109),.018,.033,'silver',6)


def _concertina(b, s, length):
    """Scissor links, fixed rim and wheeled drive. Leave one vehicle lane clear."""
    origin = 7.28
    count = 14
    spacing = length/count
    for j in range(count+1):
        x = s*(origin+j*spacing)
        b.box((x,0,1.39),(.037,.51,.039),'silver')
        b.box((x,0,.17),(.065,.53,.058),'yb_frame')
        for k in (-1,1):
            y = .237*k
            b.box((x,y,.764),(.044,.043,1.30),'silver')
            b.rod((x,y,.113),(x,y+.081*k,.113),.108,'rubber',10)
            if b.lod < 2:
                b.rod((x,y+.082*k,.113),(x,y+.090*k,.113),.057,'steel',8)
                b.box((x,y,1.12),(.051,.054,.067),'yb_frame')
            if j < count:
                nextx = x+s*spacing
                for a in (-1,1):
                    offset = y+k*(.035+a*.013)
                    b.rod((x,offset,.686-a*.301),(nextx,offset,.686+a*.301),
                          .014,'steel',5)
                if b.lod == 0:
                    mid = (x+nextx)*.5
                    b.rod((mid,y+k*.017,.686),(mid,y+k*.078,.686),.028,'steel',8)
    xx = s*(origin+length+.175)
    b.box((xx,0,.769),(.31,.61,1.486),'yb_frame')
    for k in (-1,1):
        b.box((xx,.311*k,.843),(.272,.028,1.29),'steel')
        b.box((xx,.331*k,1.043),(.208,.022,.51),'black')
        b.box((xx,.348*k,1.157),(.15,.014,.065),'yb_brass')
        b.rod((xx,k*.257,.118),(xx,k*.342,.118),.112,'rubber',10)
    b.box((xx,0,1.52),(.34,.64,.065),'silver')
    b.cylinder((xx,0,1.588),.073,.107,'yb_marigold',12,.067)


def _gate_floor(b,w,d):
    # Seats the three separate elements on one slab, including the drive lanes.
    b.box((0,0,-.078),(w-.90,d-.90,.164),'paving')
    for i in range(-25,26):
        b.box((i*1.19,0,.004),( .014,d-.91,.009),'stone')
    for j in range(-5,6):
        b.box((0,j*.88,.004),(w-.91,.018,.010),'stone')
    for k in (-1,1):
        b.box((k*7.48,0,.006),(.176,d-.91,.01),'yb_shadow')
        b.box((k*16.34,0,.006),(.176,d-.91,.01),'yb_shadow')
        # Dark slotted drainage channel across the vehicle gate.
        b.box((k*11.89,-4.38,.008),(8.71,.19,.016),'yb_frame')
        if b.lod < 2:
            for j in range(74):
                b.box((k*(7.59+.117*j),-4.38,.014),(.035,.187,.008),'steel')


def gate(b, w=62, d=10, h=6.0):
    """Yibin south-east entrance including the eight-slab white name stone."""
    _palette(b)
    rng = Random(913)
    _gate_floor(b,w,d)
    sw = 14.5
    height = 2.16
    b.box((0,0,.18),(sw+.06,2.04,.36),'yb_sand')
    b.box((0,0,1.25),(sw-.20,1.79,1.77),'yb_shadow')
    for i in range(8):
        tone = 'yb_ivory' if i in (1,5) else 'yb_marble'
        b.box(((i-3.5)*sw/8,0,(height+.36)*.5),
              (sw/8-.017,1.92,height-.36),tone)
    f = _Side(b,(0,-.962))
    for i,strokes in enumerate(_NAME):
        _brush(f,(i-2.5)*sw/8,1.28,1.24,strokes)
    _hedge(b,0,-3.01,sw+.05,4.08)
    for i in (-1,1):
        b.box((0,i*.984,.316),(sw+.02,.075,.08),'stone')
        width = w*.228
        _wicket(b,i*(w-width)*.5,i,width,d,h,rng)
        _hedge(b,i*(w*.5+2.7),-d*.5-1.73,8.1,3.5,side=i)
        _concertina(b,i,5.04 if i==1 else 4.75)


def _medal_letters(b, point, text, r, span, height, z, top=False):
    import bpy
    from campuskit import font
    # Bake one master per letter into the same mesh. Duplicate letters reuse
    # vertex tables. No external typeface dependency remains in the GLB.
    source = bpy.data.curves.new('Seal type', 'FONT')
    source.font = font()
    source.resolution_u = 3
    source.align_x = 'CENTER'
    source.align_y = 'CENTER'
    source.size = height
    source.extrude = .025
    obj = bpy.data.objects.new('Seal type', source)
    glyphs = {}
    try:
        for letter in set(text.strip()) - {' '}:
            source.body = letter
            mesh = obj.to_mesh()
            verts = [tuple(v.co) for v in mesh.vertices]
            faces = [tuple(p.vertices) for p in mesh.polygons]
            obj.to_mesh_clear()
            if not verts:
                continue
            xmin,xmax = min(p[0] for p in verts),max(p[0] for p in verts)
            ymin,ymax = min(p[1] for p in verts),max(p[1] for p in verts)
            glyphs[letter] = (verts,faces,max(xmax-xmin,.1*height),
                               (xmin+xmax)/2,(ymin+ymax)/2)
        # Different CJK and Latin fonts expose very different units per em.
        # Calibrate a capital height and a common baseline from the actual mesh.
        measured = [p[1] for p in glyphs[text[0]][0]]
        baseline = (min(measured)+max(measured))/2
        fy = height/(max(measured)-min(measured))
        widths = [glyphs[x][2]*fy+height*.10 if x in glyphs else .39*height for x in text]
        factor = span/sum(widths)
        fx = fy*min(1.15, factor*r)
        a = -span/2
        for letter,width in zip(text,widths):
            u = a + width*factor/2
            a += width*factor
            if letter not in glyphs:
                continue
            verts,faces,extent,ox,oy = glyphs[letter]
            angle = -u if top else u
            x,y = r*sin(u), r*cos(u)*(1 if top else -1)
            oy = oy if top else baseline
            b.mesh([point(x+cos(angle)*(vx-ox)*fx-sin(angle)*(vy-oy)*fy,
                          y+sin(angle)*(vx-ox)*fx+cos(angle)*(vy-oy)*fy,z+vz)
                    for vx,vy,vz in verts],faces,'yb_copper')
    finally:
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(source)


def emblem(b, diameter=8.0):
    """Inclined freestanding school badge on the garden axis; soil at z=0."""
    _palette(b)
    angle = .278
    scale = diameter/8
    ca,sa = cos(angle),sin(angle)
    def p(x,y,z):
        return x*scale, (ca*y-sa*z)*scale, (1.47+sa*y+ca*z)*scale
    def ring(r0,r1,z,thickness,mat):
        n = 96 if b.lod < 2 else 48
        verts,faces = [],[]
        for i in range(n):
            a = 2*pi*i/n
            for r,t in ((r0,z),(r1,z),(r1,z+thickness),(r0,z+thickness)):
                verts.append(p(cos(a)*r,sin(a)*r,t))
            a,c = 4*i,4*((i+1)%n)
            for j in range(4):
                k = (j+1)%4
                faces.append((a+j,c+j,c+k,a+k))
        b.mesh(verts,faces,mat)
    def bar(x0,x1,y0,y1,z0,z1,mat='yb_copper',shift=0.0):
        verts = [p(x+off,y,z) for z in (z0,z1)
                 for x,y,off in ((x0,y0,0),(x1,y0,0),(x1,y1,shift),(x0,y1,shift))]
        b.mesh(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)],mat)
    b.cylinder((0,0,.70*scale),1.17*scale,1.4*scale,'stone',32)
    b.rod(p(0,0,-.26),p(0,0,.025),diameter/2,'yb_marble',96)
    ring(3.94,4.0,.02,.065,'yb_ivory')
    ring(2.61,2.70,.02,.071,'yb_ivory')
    # Low-relief laurel sprays curve up to both wings of the badge.
    for k in (-1,1):
        for j in range(29):
            a = (j+.15)*2.03/29
            for u,shift in ((1.49,-.106),(1.34,.058),(1.20,.103)):
                point0 = p(k*u*sin(a),-.29-u*cos(a),.081)
                point1 = p(k*(u+shift)*sin(a+.134),-.29-(u+shift)*cos(a+.134),.115)
                b.rod(point0,point1,.056*scale,'yb_ivory',6,.025*scale)
    # Raised copper wing, hand tool and foundation year.
    bar(-.71,.71,-.77,-.48,.02,.187)
    bar(-.13,.13,-.54,.05,.02,.187)
    bar(-.72,.72,-.04,.18,.02,.187)
    bar(-.073,.073,-2.12,-.77,.115,.201)
    # The hand forms the upper part of the 工, with four raised fingers.
    bar(-.15,.16,.15,.42,.027,.187)
    bar(-.295,.266,.36,1.06,.027,.174,'yb_copper')
    for a,c in ((-.229,1.47),(-.084,1.63),(.061,1.73),(.206,1.56)):
        bar(a-.052,a+.052,.94,c,.026,.194)
    bar(-.27,.27,.50,.91,.17,.186,'yb_oxide')
    def trace(path,z,r):
        for (x,y),(nx,ny) in zip(path,path[1:]):
            b.rod(p(x,y,z),p(nx,ny,z),r*scale,'yb_copper',8)
    trace([(-.26,.52),(-.24,.93),(-.12,1.1),(.10,1.07),(.14,.96),(-.07,.89)],.20,.051)
    trace([(-.06,.89),(.125,.81),(.15,.71)],.20,.044)
    trace([(.24,.51),(.30,.72),(.48,1.02),(.33,1.03),(.17,.89)],.19,.064)
    for k in (1,-1):
        for i in range(4):
            x0,x1 = sorted((k*(.48+.12*i),k*(1.53+.28*i)))
            bar(x0,x1,.02+.23*i,.22+.23*i,.027,.163,shift=k*.19)
            if b.lod < 2:
                for j in range(8):
                    x=x0+(x1-x0)*(j+.64)/8
                    b.rod(p(x,.12+.23*i,.161),p(x,.12+.23*i,.174),
                          .037*scale,'yb_brown',5)
    _medal_letters(b,p,'成都工业学院',3.29,2.37,.64,.09,True)
    _medal_letters(b,p,'Chengdu Technological University',3.37,3.39,.43,.085)
    _medal_letters(b,p,'1913',2.35,.48,.25,.082)

