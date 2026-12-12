"""Activity-centre lake stair, in local façade coordinates (metres).

TJAD Y03 plan 3 and sheets 2/26 give the sequence of seats, planted
cheek, oblique rail and rounded quay. Their proportions are taken from
views 8/15/16, fitted to the existing 25.6 m excavation and 18 rises.
The finished heights and post footings are estimates.
"""
from itertools import pairwise
from math import cos, pi, sin
from random import Random

from yibin_lobby import _plate

HIGH, LOW, BOTTOM = 1.70, -.99, -2.15
START, END, STEPS = 4., 18.58, 18
RUN, RISE = (END-START)/STEPS, (HIGH-LOW)/STEPS
# The sandstone return reaches x=-30.792. Only the curb projects into
# its footprint. Keep the post bases and planting bed inside the cut.
CURB, CURB_WIDTH = -30.82, .276
LEFT = -29.27
SEAT_HEIGHT = .117
# Zero-based tread, seat centre, finished width. The first four lengths
# are ~31, 20, 19 and 30% of the clear stair. The last spans just over half.
SEATS = {3: (-17.14, 7.29), 6: (-24.67, 4.82), 8: (-15.76, 4.48),
         12: (-18.78, 6.79), 16: (-19.57, 11.42)}


def tread(i):
    return START+(i+.5)*RUN, HIGH-(i+1)*RISE


def right(t):
    """Toe of the inclined parapet. The top and lower returns are level."""
    r = min(1., max(0., (t-START)/(END-START)))
    return -5.69-2.43*r


def _materials(f):
    b = f.b
    for i,tone in enumerate(('#39532c','#506535','#6a8040','#8d9f50','#986337')):
        b.define('quay_leaf'+str(i), tone, .79)
    b.define('quay_reveal','#514c45',.74)
    b.define('quay_damp','#656357',.39)
    b.define('quay_silt','#45483d',.55)
    lens = b.define('quay_opal','#f0ede2',.4)
    if getattr(lens,'node_tree',None):
        p = next(n for n in lens.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Emission Color'].default_value = (1.,.908,.735,1.)
        p.inputs['Emission Strength'].default_value = .13
    for name,tone in (('teak','#b98260'),('end','#b47857'),('granite','#c6c2b9')):
        m = b.define('quay_'+name, tone, .66)
        if f.lod == 2 or not getattr(m,'node_tree',None):
            continue
        p = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        from lookdev import Graph
        g = Graph(m.node_tree)
        coords = g.node('TexCoord',-1630,70,'构件坐标').outputs['Object']
        island = g.node('NewGeometry',-1420,440,'板材色差').outputs['Random Per Island']
        stone = name == 'granite'
        if stone:
            cloud = g.noise(coords,1.28,4,-1280,55,'石材斑驳')
            grain = g.noise(coords,102.,2,-1280,-240,'荔枝面')
        else:
            scale = (46.,51.,2.6) if name=='end' else (2.6,46.,51.)
            fibre = g.vec('MULTIPLY',coords,scale,-1390,35)
            cloud = g.noise(fibre,.47,3,-1130,34,'木材纹理')
            grain = g.noise(fibre,3.82,2,-1130,-220,'木纤维')
        batch = g.remap(island,0.,1.,.88 if stone else .73,1.09 if stone else 1.19,-960,437)
        patch = g.remap(cloud,.22,.78,.85 if stone else .57,1.18,-861,71)
        fleck = g.remap(grain,.22,.78,.68,1.23,-850,-154)
        gain = g.op('MULTIPLY',batch,patch,-623,362)
        colour = g.vec('SCALE',m.diffuse_color[:3],g.op('MULTIPLY',gain,fleck,-422,363),-214,352)
        g.set(p.inputs['Base Color'],colour)
        g.set(p.inputs['Roughness'],g.remap(grain,.19,.85,.52 if stone else .36,.76,-467,60))
        g.set(p.inputs['Normal'],g.bump(grain,.27,.0028 if stone else .00054,-414,-182))


def _strip(f, a, b, mat):
    """Closed solid between two (out, left, right, base, top) sections."""
    verts = [f.pt(x,t,z) for t,l,r,lo,hi in (a,b)
             for x,z in ((l,lo),(r,lo),(r,hi),(l,hi))]
    faces = [(3,2,1,0),(4,5,6,7)]
    faces.extend((i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4))
    f.b.mesh(verts,faces,mat)


def _seat(f, i, x, width):
    """The boards overhang the nosing. A timber apron wraps the next riser."""
    t,z = tread(i)
    top, foot = z+SEAT_HEIGHT, z-RISE+.012
    if f.lod == 2:
        f.box(x,t+.07,top-.017,width,.835,.034,'quay_teak')
        f.box(x,t+.045,z+.043,width-.028,.756,.081,'quay_reveal')
        f.box(x,t+.462,(top-.034+foot)*.5,width,.036,top-.034-foot,'quay_end')
        return
    # Dark bed behind the board joints, carried by short transverse shoes.
    n = round(width/1.08)
    for k in range(n+1):
        f.box(x+(k/n-.5)*(width-.14),t+.043,z+.037,.065,.764,.067,'steel')
    f.box(x,t+.057,z+.076,width-.045,.794,.015,'quay_reveal')
    for k in range(6):
        # Split long boards over the continuous support plate.
        count = max(2,round(width/2.3))
        for j in range(count):
            _plate(f,x+width*((j+.5)/count-.5),t+(k-2)*.14,top,
                   width/count-.004,.135,'quay_teak',.034,.003)
    apron = top-.034-foot
    f.box(x,t+.44,foot+apron*.5,width-.03,.026,apron,'quay_reveal')
    count = round(width/.16)
    for j in range(count):
        f.box(x+width*((j+.5)/count-.5),t+.466,foot+apron*.5,
              width/count-.004,.028,apron,'quay_end')
    for sign in (-1,1):
        f.box(x+sign*(width*.5-.018),t+.056,z+.045,.032,.795,.077,'quay_end')
        if not f.lod:
            for a in (-.28,0.,.28):
                px = x+sign*(width*.5-.069)
                f.line((px,t+a,top-.002),(px,t+a,top+.001),.005,'steel',8)


def _steps(f):
    # Mortar bed set below the tread. Slab bevels, open joints and the
    # slim diffuser *under* the nose cast independent horizontal lines.
    f.box(-18,2.45,(HIGH-.068+BOTTOM)*.5,25.64,3.10,HIGH-.068-BOTTOM,'stone')
    _plate(f,-18,2.46,HIGH,25.64,3.124,'paving',.069,.005)
    for i in range(STEPS):
        t,z = tread(i)
        a,b = t-RUN*.5,t+RUN*.5
        _strip(f,(a,LEFT-.045,right(a)+.055,BOTTOM,z-.044),
               (b,LEFT-.045,right(b)+.055,BOTTOM,z-.044),'stone')
        lo,hi = LEFT-.014,right(a)+.009
        w = hi-lo
        n = 1 if f.lod==2 else round(w/.96)
        for j in range(n):
            _plate(f,lo+w*(j+.5)/n,t+.011,z+.004,w/n-.005,RUN+.021,
                   'quay_granite',.05,.004)
        if i != STEPS-1 and f.lod < 2:
            span = right(b)-LEFT
            f.box(LEFT+span*.5,b+.004,z-.066,span-.026,.012,.041,'quay_reveal')
            f.box(LEFT+span*.5,b+.011,z-.062,span-.075,.006,.009,'light')
        if i in SEATS:
            _seat(f,i,*SEATS[i])


def _apron(f):
    """Slope on the right widens towards the water. Tie into the old returns."""
    def section(t, z):
        return (t,right(t),-5.11,BOTTOM,z)
    for a,b,za,zb in ((START,END,HIGH,LOW),(END,19.65,LOW,LOW)):
        _strip(f,section(a,za),section(b,zb),'concrete')
        for side in (-1,1):
            def curb(t,z):
                edge = CURB if side<0 else right(t)
                width = CURB_WIDTH if side<0 else .416
                return t,edge,edge+width,BOTTOM if side<0 else z-.025,z+.112
            _strip(f,curb(a,za),curb(b,zb),'stone')
            def coping(t,z):
                _,l,r,_,top = curb(t,z)
                return t,l-.016,r+.016,top,top+.055
            _strip(f,coping(a,za),coping(b,zb),'quay_granite')
    for x,w in ((CURB+.27,.54),(-5.421,.556)):
        f.box(x,2.75,(HIGH+.167+BOTTOM)*.5,w,2.50,HIGH+.167-BOTTOM,'stone')


def _guard(f, side):
    """Stainless posts, shoes and clips. Glass panels stop short of the posts."""
    stops = [1.72,START]+[START+1.5*RUN*i for i in range(1,12)]+[END,19.53]
    def pt(t,h):
        x = CURB+CURB_WIDTH*.5 if side<0 else right(t)+.205
        return x,t,HIGH-min(1.,max(0.,(t-START)/(END-START)))*(HIGH-LOW)+.167+h
    for t in stops:
        x,_,z = pt(t,0.)
        f.line((x,t,z-.006),(x,t,z+1.022),.029,'silver',8)
        if f.lod < 2:
            # Flat post seat with a wedge cut to the pitch of the coping.
            # At both changes of grade the plate spans two different slopes.
            def foot(v):
                return v,x-.071,x+.071,pt(v,-.0005)[2],z+.027
            stations = (t-.0685,t,t+.0685) if t in (START,END) else (t-.0685,t+.0685)
            for a,b in pairwise(stations):
                _strip(f,foot(a),foot(b),'silver')
            f.line((x,t,z+.022),(x,t,z+.104),.042,'steel',8)
            for h in (.194,.847):
                f.box(x,t,z+h,.041,.153,.041,'silver')
    for a,b in pairwise(stops):
        f.line(pt(a,1.022),pt(b,1.022),.037,'silver',10)
        if f.lod<2:
            f.b.face([f.pt(*pt(t,h)) for t,h in ((a+.043,.084),(b-.043,.084),
                      (b-.043,.957),(a+.043,.957))],'glass_room0')
            f.line(pt(a+.043,.955),pt(b-.043,.955),.008,'room_guide')
        else:
            f.line(pt(a,.37),pt(b,.37),.021,'steel')


def _planters(f):
    """Six stepped stone troughs with small, irregular fans of foliage."""
    left = CURB+CURB_WIDTH
    width = LEFT-left
    x = (left+LEFT)*.5
    for i in range(0,STEPS,3):
        rng = Random(8219+i)
        t,depth = START+(i+1.5)*RUN,3*RUN
        z = HIGH-i*RISE+.012
        f.box(x,t,(BOTTOM+z)*.5,width,depth,z-BOTTOM,'stone')
        f.box(x,t,z+.017,width-.123,depth-.12,.035,'soil')
        for s in (-1,1):
            f.box(x+s*(width-.085)*.5,t,z+.059,.085,depth-.006,.119,'quay_granite')
            f.box(x,t+s*(depth-.083)*.5,z+.059,width-.17,.083,.119,'quay_granite')
        nx,ny,shoots = ((5,10,7),(4,8,6),(3,5,5))[f.lod]
        for j in range(nx):
            for k in range(ny):
                u = x+(width-.217)*((j+rng.uniform(.24,.76))/nx-.5)
                v = t+(depth-.232)*((k+rng.uniform(.23,.77))/ny-.5)
                h = rng.uniform(.33,.47)+.065*cos(v*3.5)+.037*sin(u*11.)
                if f.lod < 2:
                    f.line((u,v,z+.021),(u,v,z+h*.73),.011,'quay_reveal',4)
                for m in range(shoots):
                    a = m*2.4+rng.random()*.7
                    dx,dy = cos(a),sin(a)
                    reach = rng.uniform(.08,.29)*(1.+.3*f.lod)
                    height = h*rng.uniform(.56,1.2)
                    w = rng.uniform(.043,.086)*(1.+.28*f.lod)
                    def blade(s,r,lift):
                        return f.pt(u+reach*dx*s+w*dy*r,v+reach*dy*s-w*dx*r,
                                    z+.026+height*lift)
                    tone = rng.choice((0,0,1,1,1,2,2,2,3,4))
                    f.b.mesh([blade(0,0,.0),blade(.46,1,.71),blade(.5,0,.82),
                              blade(.47,-1,.69),blade(1,.15,1.)],
                             [(0,2,1),(0,3,2),(2,4,1),(2,3,4)],'quay_leaf'+str(tone))
                    if f.lod==2 or f.lod and m%2:
                        continue
                    # Small paired leaves catch light above the denser fans.
                    for s in (-1,1):
                        leaf = [blade(.5,0,.82),blade(.49,s*.72,.91),
                                blade(.61,s*1.33,1.09),blade(.74,s*.66,.97)]
                        f.b.face(leaf if s<0 else leaf[::-1],
                                 'quay_leaf'+str(rng.choice((1,2,2,3))))


def _deck(f):
    """Two round ends overhang the rectangular site plinth by the water.

    The back corners start narrow while still between the two old bank
    returns. Their offsets differ by 0.79 m. The stone edge flares only
    beyond the end of each return. The 25.6 x 11 m plinth stays concealed.
    """
    count = (24,16,7)[f.lod]
    def outline(inset):
        radius = 1.8-inset
        def side(s):
            x = -18+s*12.809
            t = 19.06 if s<0 else 19.86
            yield x,END
            yield x,t
            yield -18+s*(11.79+radius),t+.34
            for i in range(count+1):
                a = .5*pi*i/count
                yield -18+s*(11.79+radius*cos(a)),21.75+radius*sin(a)
        return [*side(-1),*reversed(list(side(1)))]

    def layer(inset,lo,hi,mat):
        ring = outline(inset)
        n = len(ring)
        verts = [f.pt(x,t,LOW+z) for z in (lo,hi) for x,t in ring]
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        f.b.mesh(verts,faces,mat)
    layer(.12,BOTTOM-LOW,-.598,'quay_silt')
    layer(.14,-.598,-.512,'quay_damp')
    layer(.141,-.512,-.163,'stone')
    layer(.077,-.163,-.124,'quay_reveal')
    layer(.0,-.124,.002,'paving')
    if f.lod<2:
        # Continue the .68 m bond of the shared paving shader over the lip.
        for i in range(-43,-9):
            f.box(i*.68,23.55,LOW-.061,.008,.004,.123,'quay_reveal')


def _lamp(f,x):
    """A pair of square grey columns with tall inset opal diffusers (Y03-16)."""
    t,z = 20.1,LOW+.002
    f.box(x,t,z+.024,.348,.347,.048,'steel')
    f.box(x,t,z+.59,.234,.237,1.11,'steel')
    f.box(x,t,z+2.026,.197,.196,1.783,'quay_opal')
    f.box(x,t,z+3.005,.235,.237,.188,'steel')
    for dx in (-.1,.1):
        for dt in (-.1,.1):
            f.box(x+dx,t+dt,z+2.026,.034,.037,1.781,'silver')
            if not f.lod:
                f.line((x+dx*1.38,t+dt*1.38,z+.044),
                       (x+dx*1.38,t+dt*1.38,z+.064),.011,'silver')
    if f.lod<2:
        f.box(x,t,z+.59,.142,.241,.342,'frame')
        f.box(x,t,z+.59,.13,.245,.328,'steel')
        f.box(x,t,z+3.105,.249,.25,.017,'silver')


def build(f):
    _materials(f)
    _steps(f)
    _apron(f)
    _planters(f)
    for side in (-1,1):
        _guard(f,side)
    _deck(f)
    for x in (-30.4,-7.35):
        _lamp(f,x)
