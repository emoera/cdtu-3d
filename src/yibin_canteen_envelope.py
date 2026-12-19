"""S05 above the existing walk-through dining rooms. Local +X runs north-east.

Y31 at 05.5, 10.5–13 and 16.5 s shows the two bays, four tall openings,
ribbed return and yellow screen. Roof bounds come from the July 2025 image.
The step down, supports and glazing modules are a fit to the existing model.
See docs/yibin/canteen-evidence.md for the measurement and its limits.
"""
from math import atan2, cos, hypot, pi, sin
from yibin_sports import _Frame

# The site anchor still refers to the original 88 x 48 m lower footprint.
WEST, EAST = -53., 9.
FRONT, BACK = -23., 23.
LOW = 9.46
RIM = .04  # tools/build.py places the roof finish this far above height
BAYS = ((-42.1, -28.0), (-22.4, -9.6))
POST_X = -50.6
POSTS = tuple(-21.6 + i * 5.4 for i in range(9))
CORNER = -6.95


def _block(b, x0, x1, y0, y1, z0, z1, mat):
    b.box(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), (x1-x0, y1-y0, z1-z0), mat)


def _windows(b, left, right, sill, head, y, module=1.48):
    """A dark reveal between the white piers. Outward normal along local -Y."""
    length = right-left
    n = max(1, round(length/module))
    b.face([(left,y,sill), (right,y,sill), (right,y,head), (left,y,head)], 'glass_dark')
    mid = (sill+head)/2
    for k in range(n+1):
        x = left + k*length/n
        if b.lod == 2 and k not in (0, n):
            b.face([(x-.04,y-.03,sill), (x+.04,y-.03,sill),
                    (x+.04,y-.03,head), (x-.04,y-.03,head)], 'cdtuf_gasket')
        else:
            b.box((x,y-.035,mid), (.065,.114,head-sill), 'cdtuf_gasket')
    z = head - (head-sill)*.24
    b.box(((left+right)/2,y-.04,z), (length,.095,.065), 'frame')
    if b.lod < 2:
        for z in (sill,head):
            b.box(((left+right)/2,y-.067,z), (length+.08,.172,.072), 'frame')
        if not b.lod:
            for k in range(2,n,4):
                x = left + (k-.5)*length/n
                b.box((x,y-.097,head-(head-sill)*.24), (length/n-.067,.071,.093), 'silver')


def _balustrade(b, left, right, y, floor):
    length = right-left
    x = (right+left)/2
    b.box((x,y,floor+.078), (length,.101,.153), 'frame')
    b.box((x,y,floor+1.10), (length,.082,.063), 'frame')
    tubes = max(1,round(length/1.72))
    for k in range(tubes+1):
        b.box((left+length*k/tubes,y,floor+.57), (.049,.068,1.07), 'frame')
    b.face([(left,y,floor+.14), (right,y,floor+.14), (right,y,floor+1.09),
            (left,y,floor+1.09)], 'ybi_vitrine_glass')


def _colonnade(b, pitch):
    # Preserve the existing path at X=-47.30..-44.00. Supports are on the
    # adjoining grass (world z=0); the facade origin is 134 mm above it.
    _block(b, -52.15,-44., -22.4,22.4, pitch-.23,pitch+.10, 'cdtuf_ceiling')
    for y in POSTS:
        b.box((POST_X,y,.04), (.84,.84,.40), 'stone')
        _block(b, POST_X-.29,POST_X+.29, y-.31,y+.31, .23,pitch-.20, 'white')
        _block(b, -51.,-43.30, y-.271,y+.271, pitch-.61,pitch-.223, 'cdtuf_panel')
        if b.lod < 2:
            b.box((POST_X,y,.27), (.624,.664,.095), 'cdtuf_zinc')
            if y != POSTS[-1]:
                b.box((-46.82,y+2.70,pitch-.251), (.193,1.062,.046), 'light')
    _block(b, -50.99,-50.21, -22.37,22.37, pitch-.53,pitch-.22, 'white')
    if b.lod < 2:
        # Anchor the downpipes to the two end piers, not to the former
        # upper corners in the middle of the path.
        for y in (POSTS[0],POSTS[-1]):
            x = POST_X-.37
            b.rod((x,y,.26),(x,y,pitch-.26),.061,'ybi_downspout')
            b.rod((x,y,.27),(x-.29,y,.084),.061,'ybi_downspout')
            for z in (.56,2.23,3.81):
                b.box((x+.03,y,z),(.192,.151,.058),'ybi_steel')
        # Original entry air curtain and plate, supported on the transom
        # and an actual arcade column. Neither touches the opening.
        b.box((0.,-22.59,3.05),(2.15,.26,.22),'ybi_steel')
        for x in (-.87,.87):
            b.box((x,-22.54,2.90),(.081,.23,.135),'frame')
        b.box((8.484,-23.794,1.65),(1.48,.08,.54),'ybi_plaque_bronze')
        b.box((8.484,-23.843,1.65),(1.32,.02,.40),'ybi_plaque_face')


def _oriel(b, left, right, floor):
    """Two shallow framed projections with stone roof terraces, Y31 11 s."""
    y = -26.15
    _block(b,left,right,y,-23.60,floor-.31,floor,'white')
    _block(b,left,right,y,-23.60,LOW-.63,LOW,'white')
    for x in (left+.27,right-.27):
        _block(b,x-.27,x+.27,y,-23.53,floor,LOW-.63,'white')
    _windows(b,left+.53,right-.53,floor,LOW-.63,y+.54)
    _block(b,left+.54,right-.54,y,y+.57,floor,floor+.22,'white')
    _block(b,left+.54,right-.54,y,y+.57,LOW-.75,LOW-.63,'cdtuf_soffit')
    _block(b,left+.14,right-.14,y+.15,-23.68,LOW,LOW+.033,'paving')
    b.box(((left+right)/2,y+.064,LOW+.078),(right-left,.14,.16),'frame')
    for x in (left+.066,right-.066):
        b.box((x,y+1.27,LOW+.078),(.14,2.55,.16),'frame')
    if b.lod < 2:
        for i in range(1,round(right-left)):
            b.box((left+.5+i,y+1.29,LOW+.034),(.018,2.24,.005),'stone')
    # The rails stay on the recessed walk, leaving the pale tile caps clear.
    _balustrade(b,left,right,-23.72,LOW+.033)


def _return(b, length, sill, top, count, depth):
    """White splayed fins at the top of the east return and the front corner."""
    step = length/count
    _windows(b,0,length,sill,top,depth,step/2 if step>3 else step)
    for k in range(count+1):
        x = step*k
        # Broad outer noses and splayed reveals produce deep triangular shade.
        half = .39 if step>3 else .21
        section = ((x-half,0), (x+half,0), (x+.16,depth+.05), (x-.16,depth+.05))
        b.mesh([(u,v,z) for z in (sill,top) for u,v in section],
               [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], 'white')


def _second_storey(b, floor):
    # Keep the full rear wall and the existing openings below the side hoods.
    _block(b,-52.04,43.91,-23.86,23.99,9.20,LOW,'cdtuf_roof')
    _block(b,-52.15,44.,23.65,24.,floor,9.20,'cdtuf_panel')
    _block(b,-52.15,-44.,-24.,-22.39,floor-.38,floor,'white')
    _block(b,-52.15,-44.,22.39,24.,floor-.38,floor,'white')
    _block(b,-52.15,44.,-24.01,-23.52,floor-.15,floor+.31,'white')
    _block(b,-52.15,44.,-24.015,-23.54,LOW-.52,LOW+.012,'white')
    last = -51.63
    for left,right in BAYS:
        _windows(b,last,left,floor+.30,LOW-.51,-23.675)
        _oriel(b,left,right,floor)
        last = right
    _windows(b,last,CORNER,floor+.30,LOW-.51,-23.675)
    _return(_Frame(b,CORNER,-24.02), 15.54, floor+.30, LOW-.51, 4, .72)
    _windows(b,8.59,43.48,floor+.30,LOW-.51,-23.675)
    for k in range(1,7):
        x = 8.59+k*(43.48-8.59)/7
        _block(b,x-.114,x+.114,-23.92,-23.52,floor+.26,LOW-.49,'white')
    # The side windows enclose the new west extension over the colonnade.
    for x, angle in ((-52.15,-pi/2),(44.,pi/2)):
        side = _Frame(b,x,0,angle=angle)
        _block(side,-24.,24.,0,.56,floor-.11,floor+.54,'white')
        _block(side,-23.54,24.,0,.56,LOW-.62,LOW+.009,'white')
        _windows(side,-23.54,23.54,floor+.54,LOW-.62,.41)
        for k in range(13):
            side.box(((k-6)*3.936,.27,(floor+LOW)/2),(.76,.56,LOW-floor),'white')
    # Recessed service openings on the uphill side.
    rear = _Frame(b,0,24.,angle=pi)
    for k in range(12):
        x = -39.8 + k*7.86
        _windows(rear,x-2.52,x+2.52,floor+1.05,floor+3.62,-.014)
    # The low roof terminates at the east end, leaving the upper fins exposed.
    for y in (-23.86,23.86):
        b.box((26.45,y,LOW+.24),(34.98,.22,.49),'white')
        b.box((26.45,y,LOW+.497),(35.,.27,.043),'frame')
    b.box((43.87,0,LOW+.24),(.22,47.50,.49),'white')
    b.box((43.87,0,LOW+.497),(.27,47.49,.043),'frame')


def build(b, pitch, h):
    b.define('ybd_canteen_ochre','#e1a047',.53,.16)
    _colonnade(b,pitch)
    _second_storey(b,pitch+.10)
    # Continuous white edge over a dark, recessed lake-facing gallery.
    head = h-.88
    _block(b,WEST+.54,EAST-.54,FRONT+.54,BACK-.54,h-.24,h+RIM,'cdtuf_roof')
    for y in (FRONT,BACK-.69):
        _block(b,WEST,EAST,y,y+.69,head,h+.24,'white')
    for x in (WEST,EAST-.69):
        _block(b,x,x+.69,FRONT+.69,BACK-.69,head,h+.24,'white')
    for y in (FRONT+.13,BACK-.13):
        b.box((-22.,y,h+.25),(62.03,.28,.07),'frame')
    for x in (WEST+.13,EAST-.13):
        b.box((x,0,h+.25),(.28,45.72,.07),'frame')
    # A continuous soffit closes the shadow over the recessed glazing.
    _block(b,WEST+.69,EAST-.69,FRONT+.69,BACK-.69,head,h-.24,'cdtuf_ceiling')
    _windows(b,-51.23,CORNER,LOW,head,-19.51)
    _block(b,CORNER-.35,CORNER+.35,-21.18,-19.48,LOW,head,'white')
    _return(_Frame(b,CORNER,FRONT+.027),15.54,LOW,head,4,1.85)
    _return(_Frame(b,EAST-.016,FRONT+.26,angle=pi/2),32.50,LOW,head,15,1.37)
    _block(b,7.57,8.92,-22.86,-21.02,LOW,head,'white')
    # A short run of ochre vertical blades occurs at the end facing the dorms.
    end = _Frame(b,EAST,0,angle=pi/2)
    _windows(end,9.76,22.31,LOW,head,1.36)
    for k in range(7):
        end.box((10.53+k*1.79,.73,(head+LOW)/2),(1.268,.90,head-LOW),'ybd_canteen_ochre',.071)
    _block(b,-51.6,8.23,21.86,22.62,LOW,head,'white')
    _block(b,-51.64,-50.96,-19.66,22.38,LOW,head,'white')
    west = _Frame(b,-51.63,0,angle=-pi/2)
    for k in range(10):
        y = -19.3+k*4.05
        _windows(west,y-1.5,y+1.5,LOW+.57,head-.28,-.02)
    for left,right in ((-51.42,BAYS[0][0]), (BAYS[0][1],BAYS[1][0]), (BAYS[1][1],CORNER)):
        _balustrade(b,left,right,-23.72,LOW)
    _balustrade(_Frame(b,-51.4,0,angle=-pi/2),19.52,23.72,-.02,LOW)
    # The roof bearings follow the visible fins on the rear and front sides.
    for k in range(8):
        x = -49.96+k*5.59
        b.box((x,-19.82,(LOW+head)/2),(.25,.64,head-LOW),'frame')


# Heights in the following functions are relative to the finished main deck.
# The interrupted edge gives access to the return on the dormitory side.
SCREEN = ((-51.46,-21.47), (7.46,-21.47), (7.46,2.12), (3.58,2.12),
          (3.58,14.46), (7.46,14.46), (7.46,21.47), (-51.46,21.47))
SLOT = (-28., -10.5, 5.75, 10.25)


def _screen(b, length):
    """Model actual gaps in the welded wire field for both Cycles and GLB."""
    n = round(length/1.59)
    high = 2.79
    for k in range(n):
        x = length*k/n
        b.box((x,0,high/2),(.088,.108,high),'yroof_grille')
        if b.lod < 2:
            b.box((x,0,.086),(.252,.28,.164),'yroof_base')
            if not b.lod and k%3==0 and x>.89:
                b.rod((x,.04,1.96),(x,.866,.104),.035,'yroof_tin',n=5)
                b.box((x,.866,.064),(.26,.209,.124),'yroof_base')
    for z in (.14,high*.47,high):
        b.box((length*.5,0,z),(length,.117,.072),'yroof_tin')
    # A set of narrow strips rather than a second, transparent sheet avoids
    # depth sorting against glass and lets the daylight reach the equipment.
    count = (32,18,10)[b.lod]
    for k in range(count):
        z = .16+(high-.18)*(k+.5)/count
        dz = .34/count
        b.face([(0,-.025,z-dz),(length,-.025,z-dz),
                (length,-.025,z+dz),(0,-.025,z+dz)],'yroof_tin')
    if b.lod < 2:
        count = (9 if not b.lod else 4)*n
        for k in range(count):
            x = length*(k+.5)/count
            b.face([(x-.0104,-.027,.14),(x+.0104,-.027,.14),
                    (x+.0104,-.027,high),(x-.0104,-.027,high)],'yroof_tin')


def _condenser(b, x, y, height):
    """Seated cabinet with slatted intake and a round recessed fan grille."""
    b.box((x,y,.136),(1.32,1.47,.258),'yroof_base')
    b.box((x,y,height/2+.25),(1.16,1.34,height),'yroof_hood')
    b.box((x,y-.673,height/2+.264),(.957,.026,height-.20),'yroof_grille')
    z = height+.25
    b.cylinder((x,y,z+.009),.473,.049,'yroof_grille',n=(20,12,8)[b.lod])
    if b.lod < 2:
        for t in range(3):
            b.box((x,y,z+.049),(.92,.024,.035),'yroof_zinc',t*pi/3)
        b.cylinder((x,y,z+.068),.118,.068,'yroof_duct',n=10)
        if not b.lod:
            for j in range(8):
                b.box((x,y-.694,.404+(j+.5)*(height-.272)/8),(.942,.038,.027),'yroof_tin')


def _elbow(b):
    """Sheet-steel horizontal quarter bend, from (0,0) to (1.28,1.28)."""
    pieces = (10,6,3)[b.lod]
    pts, faces = [], []
    for i in range(pieces+1):
        a = pi*.5*i/pieces
        for r,z in ((1.91,.575),(1.91,1.385),(.65,1.385),(.65,.575)):
            pts.append((r*sin(a),1.28-r*cos(a),z))
        if i:
            p = 4*(i-1)
            for j in range(4):
                m = (j+1)%4
                faces.append((p+j,p+4+j,p+4+m,p+m))
    p = 4*pieces
    b.mesh(pts,faces+[(0,1,2,3),(p+3,p+2,p+1,p)], 'yroof_duct')


def _extract(b, length, run):
    """Straight duct and an elbow into a plenum. Feet sit on this slab only."""
    b.box((-length/2,0,.98),(length,1.26,.81),'yroof_duct')
    _elbow(b)
    b.box((1.28,1.28+run/2,.98),(1.26,run,.81),'yroof_duct')
    for f,size in ((_Frame(b,-length),length),(_Frame(b,1.28,1.28,angle=pi/2),run)):
        n = max(1,round(size/2.12))
        for k in range(n+1):
            x = size*k/n
            f.box((x,0,.301),(.24,1.47,.592),'yroof_base')
            if b.lod < 2:
                f.box((x,0,.98),(.063,1.34,.884),'yroof_tin')
    b.box((-length-.35,0,.702),(.72,1.26,1.406),'yroof_duct')
    b.box((-length-.35,0,.087),(.95,1.51,.164),'yroof_bitumen')
    b.box((1.28,run+2.62,.122),(3.36,3.24,.233),'yroof_base')
    b.box((1.28,run+2.62,1.029),(3.11,2.97,1.61),'yroof_duct')
    b.box((1.28,run+2.62,1.857),(3.17,3.04,.089),'yroof_hood')
    for x in (.57,1.99):
        b.box((x,run+2.62,1.912),(1.16,2.48,.06),'yroof_grille')
        if b.lod < 2:
            for j in range(9):
                b.box((x,run+2.62+.274*(j-4),1.959),(1.14,.096,.05),'yroof_tin')


def plant(b):
    for p,q in zip(SCREEN,SCREEN[1:]+SCREEN[:1]):
        x,y = q[0]-p[0],q[1]-p[1]
        _screen(_Frame(b,*p,angle=atan2(y,x)), hypot(x,y))
    # A dark, flush infill with a low metal curb. No assumption of a void
    # through the slab, a particular rooflight system or another public room.
    a,c,d,e = SLOT
    _block(b,a-.17,c+.17,d-.17,e+.17,.01,.293,'yroof_zinc')
    _block(b,a,c,d,e,.293,.325,'yroof_grille')
    if b.lod < 2:
        for i in range(1,10):
            b.box((a+(c-a)*i/10,8.,.337),(.038,e-d,.033),'yroof_edge')
    # Low pale enclosure and plant banks visible in Y31 10.5–11.5 s.
    _block(b,-39.6,-15.7,-6.74,3.64,.008,2.49,'white')
    _block(b,-39.75,-15.55,-6.89,3.79,2.49,2.62,'yroof_hood')
    for x in (-39.62,-15.68):
        b.box((x,-1.55,2.68),(.16,10.74,.169),'yroof_tin')
    for y in (-6.82,3.72):
        b.box((-27.65,y,2.68),(23.84,.15,.169),'yroof_tin')
    b.box((-19.16,-6.79,1.08),(1.54,.12,2.09),'yroof_grille')
    for j in range(3):
        for k in range(4):
            _condenser(b,-46.4+1.48*k,-13.87+1.88*j,1.29)
    for x in (-14.23,-12.56,-10.89):
        _condenser(b,x,-9.63,2.06)
    for y in (11.68,13.61,15.54):
        _condenser(b,-45.45,y,1.54)
    _extract(_Frame(b,-2.26,-14.52),6.48,4.23)
    _extract(_Frame(b,-3.63,-2.12),8.44,3.22)
    _extract(_Frame(b,-32.56,15.49,angle=pi),13.8,4.22)
    if b.lod < 2:
        # On the long white side the paired pipes turn up into the enclosure.
        for i in range(2):
            y = -7.185-.33*i
            b.rod((-41.62,y,.679),(-20.72,y,.679),.13,'yroof_pipe')
            b.rod((-20.72,y,.68),(-20.72,-6.70,.68),.13,'yroof_pipe')
            b.rod((-41.62,y,.035),(-41.62,y,.68),.13,'yroof_pipe')
        for i in range(7):
            b.box((-41.62+i*3.29,-7.34,.301),(.235,1.02,.585),'yroof_base')
