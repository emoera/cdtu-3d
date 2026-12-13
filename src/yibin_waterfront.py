"""Activity-centre lake stair, in local façade coordinates (metres).

See docs/yibin/lake-profile.md for TJAD's 001 plan and 024/026/027/028
photographs. Fit both flights to the existing quay and sill elevations.
"""
from itertools import pairwise
from math import cos, pi, sin

import yibin_quay_plants
from yibin_lake_section import SILL
from yibin_lobby import _plate

HIGH, LOW, BOTTOM = SILL, -.99, -2.15
START, END = 4., 18.58
MAIN_STEPS, LOWER_STEPS = 27, 4
STEPS = MAIN_STEPS+LOWER_STEPS
RISE = (HIGH-LOW)/STEPS
RUN, LOWER_RUN = .40, .52
MAIN_END = START+MAIN_STEPS*RUN
LOWER_START = END-LOWER_STEPS*LOWER_RUN
LANDING = HIGH-MAIN_STEPS*RISE
# Clear widths at the head and foot of the main flight from Y03 001/026/027.
# The planters take up the space to the fixed curb. Below them, the landing
# and short lower flight extend across their full footprint.
CURB, CURB_WIDTH = -30.82, .276
LEFT, TOP_RIGHT, TOE_RIGHT = -27.65, -7.55, -15.31
LAMPS = (-30.4, TOE_RIGHT+1.55)
SEAT_HEIGHT = .117
# First supporting tread (zero-based), visible left and right edges as
# fractions of that row's width in 026. Keep the second seat slightly
# inboard to allow 1.43 m between the timber and the planter edge.
_SEAT_EDGES = {1:(.373,.685), 5:(.078,.276), 11:(.509,.694),
               17:(.322,.627), 23:(.180,.716)}
BAG_SEAT = 5


def tread(i):
    """Centre and nominal elevation, counting both flights from the top."""
    if i < MAIN_STEPS:
        t = START+(i+.5)*RUN
    else:
        t = LOWER_START+(i-MAIN_STEPS+.5)*LOWER_RUN
    return t, HIGH-(i+1)*RISE


def right(t):
    ratio = min(1., max(0., (t-START)/(MAIN_END-START)))
    return TOP_RIGHT+(TOE_RIGHT-TOP_RIGHT)*ratio


def grade(t):
    """Continuous support line under the railing, including both flats."""
    main = min(MAIN_STEPS,max(0.,(t-START)/RUN))
    lower = min(LOWER_STEPS,max(0.,(t-LOWER_START)/LOWER_RUN))
    return HIGH-(main+lower)*RISE


def seat_centre(i):
    # Six boards span two treads with a small overhang at the leading edge.
    return tread(i)[0]+RUN*.5+.044


def _seat_size(i, a, b):
    width = right(seat_centre(i))-LEFT
    return LEFT+width*(a+b)*.5, width*(b-a)


SEATS = {i:_seat_size(i,a,b) for i,(a,b) in _SEAT_EDGES.items()}


def _materials(f):
    b = f.b
    yibin_quay_plants.materials(b)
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
    t,z = seat_centre(i),tread(i)[1]
    top, foot = z+SEAT_HEIGHT, z-2*RISE+.012
    if f.lod == 2:
        f.box(x,t,top-.017,width,.835,.034,'quay_teak')
        f.box(x,t-.025,z+.043,width-.028,.756,.081,'quay_reveal')
        f.box(x,t+.392,(top-.034+foot)*.5,width,.036,top-.034-foot,'quay_end')
        return
    # Pairs of shoes rest on two levels beneath the same continuous bed.
    n = round(width/1.08)
    for k in range(n+1):
        for j in (0,1):
            u = x+(k/n-.5)*(width-.14)
            depth = .34 if j else .36
            f.box(u,t+(j-.5)*RUN-.024,z+.036-j*RISE*.5,
                  .065,depth,.067+j*RISE,'steel')
    f.box(x,t-.013,z+.076,width-.045,.794,.015,'quay_reveal')
    for k in range(6):
        count = max(2,round(width/2.3))
        for j in range(count):
            _plate(f,x+width*((j+.5)/count-.5),t+(k-2.5)*.14,top,
                   width/count-.004,.135,'quay_teak',.034,.003)
    apron = top-.034-foot
    f.box(x,t+.37,foot+apron*.5,width-.03,.026,apron,'quay_reveal')
    count = round(width/.16)
    for j in range(count):
        f.box(x+width*((j+.5)/count-.5),t+.396,foot+apron*.5,
              width/count-.004,.028,apron,'quay_end')
    for sign in (-1,1):
        f.box(x+sign*(width*.5-.018),t-.014,z+.045,.032,.795,.077,'quay_end')
        if not f.lod:
            for a in (-.35,-.07,.21):
                px = x+sign*(width*.5-.069)
                f.line((px,t+a,top-.002),(px,t+a,top+.001),.005,'steel',8)


def _pave(f, a, b, z, left, landing=False):
    """Bed and slab row. The outside rail conceals the diagonal end cut."""
    _strip(f,(a,left-.014,right(a)+.022,BOTTOM,z-.044),
           (b,left-.014,right(b)+.022,BOTTOM,z-.044),'stone')
    lo,hi = left-.008,right(a)+.009
    w = hi-lo
    n = 1 if f.lod==2 else round(w/.96)
    lip = 0 if landing else .022
    for j in range(n):
        _plate(f,lo+w*(j+.5)/n,(a+b+lip)*.5,z+.004,w/n-.005,b-a+lip-.001,
               'quay_granite',.05,.004)


def _steps(f):
    # Each diffuser lies under the lip above its riser. The landing
    # continues the last main tread beyond the nine planted bays.
    f.box(-18,2.45,(HIGH-.068+BOTTOM)*.5,25.64,3.10,HIGH-.068-BOTTOM,'stone')
    _plate(f,-18,2.46,HIGH,25.64,3.124,'paving',.069,.005)
    lower_left = CURB+CURB_WIDTH
    for i in range(STEPS):
        t,z = tread(i)
        left,run = (LEFT,RUN) if i<MAIN_STEPS else (lower_left,LOWER_RUN)
        a,b = t-run*.5,t+run*.5
        _pave(f,a,b,z,left,i in (MAIN_STEPS-1,STEPS-1))
        if f.lod<2:
            span = right(a)-left
            f.box(left+span*.5,a+.004,z+RISE-.065,span-.026,.012,.035,'quay_reveal')
            f.box(left+span*.5,a+.011,z+RISE-.061,span-.075,.006,.009,'light')
        if i in SEATS:
            _seat(f,i,*SEATS[i])
    _pave(f,MAIN_END,LOWER_START,LANDING,lower_left)


def _side_bay(f):
    """Y03 028 shows paving passing under a short terrace on the right.

    The lawn ends 12 m from the facade. Recess only the volume over the
    existing cut, with a closed backing and two load-bearing side walls.
    """
    turn, back, lip = 9.55,12.12,14.36
    cheek,inset = .51,.131
    left,outer = right(turn)+cheek,-5.11
    # Extend the low walking surface under the projecting slab. Leave a
    # narrow sloping cheek immediately beyond the stair's own parapet.
    _strip(f,(12.,right(12.),outer,BOTTOM,LOW+.002),
           (MAIN_END,right(MAIN_END),outer,BOTTOM,LOW+.002),'paving')
    _strip(f,(MAIN_END,right(MAIN_END),outer,BOTTOM,LOW+.002),
           (END,right(END),outer,BOTTOM,LOW+.002),'paving')
    # The high side wall follows the diagonal until it can return to the
    # rear of the bay. Close the triangular corner behind the sloped cheek.
    def rear(t):
        return t,right(t)+cheek,outer,BOTTOM,HIGH
    _strip(f,rear(START),rear(turn),'stone')
    _strip(f,(turn,left,outer,BOTTOM,HIGH),(back,left,outer,BOTTOM,HIGH),'stone')
    _strip(f,(turn,right(turn)+.46,left,BOTTOM,grade(turn)-.005),
           (back,right(back)+.46,left,BOTTOM,grade(back)-.005),'concrete')
    width,depth = outer-left,lip-back
    mid,centre = (outer+left)*.5,(lip+back)*.5
    f.box(mid,centre,HIGH-.192,width,depth,.384,'stone')
    f.box(mid,back+.015,(HIGH+LOW-.38)*.5,width-.28,.034,HIGH-LOW-.38,'quay_reveal')
    for u in (left+.12,outer-.12):
        f.box(u,centre-.126,(HIGH+LOW-.38)*.5,.24,depth-.246,HIGH-LOW-.38,'stone')
    if f.lod<2:
        # Y03 028: the lower surface continues into shadow. Keep the rear
        # wall closed. Estimate the width and joints of the stone courses
        # from adjacent wall finishes, not a basement doorway.
        clear = width-.48
        lift = (HIGH-.384-LOW-.142)/4
        for j in range(4):
            for k in range(5):
                f.box(mid+(k-2)*clear/5,back+.048,LOW+.142+(j+.5)*lift,
                      clear/5-.009,.034,lift-.009,'quay_granite')
        f.box(mid,back+.052,LOW+.07,clear-.004,.041,.135,'quay_damp')
        yibin_quay_plants.return_bed(f, outer, lip, LOW+.002)
    # Follow the same diagonal as the stone below. Leave the short side
    # open onto the upper landing, now wide enough to enter the terrace.
    corners = [(TOP_RIGHT+cheek+inset,START),(left+inset,turn),(left+inset,lip-.127),
               (outer-.142,lip-.127),(outer-.154,START)]
    for (x,y),(u,v) in pairwise(corners):
        n = max(1,round(((u-x)**2+(v-y)**2)**.5/1.28))
        def pt(j,h):
            return x+(u-x)*j/n,y+(v-y)*j/n,HIGH+h
        f.line(pt(0,1.081),pt(n,1.081),.031,'silver',8)
        f.line(pt(0,.041),pt(n,.041),.046,'stone',8)
        for j in range(n):
            f.line(pt(j,-.009),pt(j,1.082),.024,'silver',8)
            if f.lod<2:
                f.b.face([f.pt(*pt(i,h)) for i,h in ((j+.032,.085),(j+.968,.085),
                          (j+.968,1.02),(j+.032,1.02))],'glass_room0')
            else:
                f.line(pt(j,.44),pt(j+1,.44),.015,'steel',6)
    x,t = corners[-1]
    f.line((x,t,HIGH-.009),(x,t,HIGH+1.082),.024,'silver',8)


def _apron(f):
    """Keep a narrow solid cheek behind the handrail and close the cut."""
    _side_bay(f)
    for a,b in pairwise((START,MAIN_END,LOWER_START,END,19.65)):
        za,zb = grade(a),grade(b)
        if a < END:
            _strip(f,(a,right(a),right(a)+.53,BOTTOM,za),
                   (b,right(b),right(b)+.53,BOTTOM,zb),'concrete')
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
    for x,w in ((CURB+.27,.54),(TOP_RIGHT+.269,.556)):
        f.box(x,2.75,(HIGH+.167+BOTTOM)*.5,w,2.50,HIGH+.167-BOTTOM,'stone')


POSTS = (1.72,START,*(START+(MAIN_END-START)*i/12 for i in range(1,12)),
         MAIN_END,(MAIN_END+LOWER_START)/2,LOWER_START,(LOWER_START+END)/2,END,19.53)


def post_x(t, side):
    return CURB+CURB_WIDTH*.5 if side<0 else right(t)+.205


def _guard(f, side):
    """Split panels and shoe bases at the bends of the coping."""
    def pt(t,h):
        return post_x(t,side),t,grade(t)+.167+h
    for t in POSTS:
        x,_,z = pt(t,0.)
        f.line((x,t,z-.006),(x,t,z+1.022),.029,'silver',8)
        if f.lod < 2:
            def foot(v):
                return v,x-.071,x+.071,pt(v,-.0005)[2],z+.027
            for a,b in pairwise((t-.0685,t,t+.0685)):
                _strip(f,foot(a),foot(b),'silver')
            f.line((x,t,z+.022),(x,t,z+.104),.042,'steel',8)
            for h in (.194,.847):
                for delta in (-.069,.069):
                    f.line(pt(t,h),pt(t+delta,h),.023,'silver',6)
    for a,b in pairwise(POSTS):
        f.line(pt(a,1.022),pt(b,1.022),.037,'silver',10)
        if f.lod<2:
            f.b.face([f.pt(*pt(t,h)) for t,h in ((a+.043,.084),(b-.043,.084),
                      (b-.043,.957),(a+.043,.957))],'glass_room0')
            f.line(pt(a+.043,.955),pt(b-.043,.955),.008,'room_guide')
        else:
            f.line(pt(a,.37),pt(b,.37),.021,'steel')


def _planters(f, main_steps=MAIN_STEPS):
    """Left cheek in Y03-026, roughly one trough per three main risers."""
    left = CURB+CURB_WIDTH
    width = LEFT-left
    x = (left+LEFT)*.5
    count = max(1,round(main_steps/3))
    bounds = [round(j*main_steps/count) for j in range(count+1)]
    for i,end in pairwise(bounds):
        t,depth = START+(i+end)*RUN*.5,(end-i)*RUN
        z = HIGH-i*RISE+.012
        f.box(x,t,(BOTTOM+z)*.5,width,depth,z-BOTTOM,'stone')
        f.box(x,t,z+.017,width-.17,depth-.166,.035,'soil')
        for s in (-1,1):
            f.box(x+s*(width-.085)*.5,t,z+.059,.085,depth-.006,.119,'quay_granite')
            f.box(x,t+s*(depth-.083)*.5,z+.059,width-.17,.083,.119,'quay_granite')
        yibin_quay_plants.bed(f,x,t,z+.0345,width,depth,i)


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
    """A pair of square grey columns with tall inset opal diffusers (Y03 028)."""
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
    for x in LAMPS:
        _lamp(f,x)
