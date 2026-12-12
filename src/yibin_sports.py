"""Yibin athletic sites. All local rotations are relative to AEQD east.

build(kit, osm_id) appends geometry to an existing kit located at the feature
centroid. S01 and S02 are additional survey IDs. See docs/yibin/sports.md.
"""
from math import pi, sin, cos, radians, atan2, hypot, acos, sqrt, ceil
import props

TAU = pi*2
# Keep the various colour layers together at ground level. A few millimetres
# of vertical separation avoids floating shadows in low-angle Cycles shots.
GROUND = .055
INLAY = .0558
KEY = .0565
MARK = .0578
# Local +Y is the long side of the pitch, rotation relative to map north.
ANGLES = {1280199184:-20.030, 1280199185:-19.303, 1280204334:-19.178,
          1280204329:-43.576, 1280204330:-43.679, 1280204341:-8.468,
          'S01':-43.5, 'S02':-43.5}


class _Frame:
    """Put a court, hoop or structure inside a parent without extra objects."""
    def __init__(self, b, x=0, y=0, z=0, angle=0):
        if isinstance(b, _Frame):
            x,y,z = b.xyz((x,y,z))
            angle += b.angle
            b = b.b
        self.b=b
        self.lod=b.lod
        self.define=b.define
        self.x,self.y,self.z=x,y,z
        self.c,self.s=cos(angle),sin(angle)
        self.angle=angle

    def xyz(self,p):
        x,y,z=p
        return self.x+self.c*x-self.s*y, self.y+self.s*x+self.c*y, self.z+z

    def box(self,loc,size,mat,rot=0):
        self.b.box(self.xyz(loc),size,mat,rot+self.angle)

    def rod(self,p,q,r,mat,n=8,r2=None):
        self.b.rod(self.xyz(p),self.xyz(q),r,mat,n=n,r2=r2)

    def cylinder(self,p,r,h,mat,n=12,r2=None):
        self.b.cylinder(self.xyz(p),r,h,mat,n=n,r2=r2)

    def mesh(self,verts,faces,mat):
        self.b.mesh([self.xyz(p) for p in verts],faces,mat)

    def face(self,verts,mat):
        self.b.face([self.xyz(p) for p in verts],mat)


def _paint(b):
    for name,color in [
        ('sprint','ad4f43'),('sprintborder','974638'),('apron','526e63'),
        ('west','457563'),('east','527eaa'),('netball','cc8888'),
        ('key','bb684b'),('turf1','437d3b'),('turf2','619749'),
        ('fence','29413a'),('seats','275281'),('seats2','325f92'),
        ('membrane','ece7d9'),('roof','e2e2dc'),('glassroof','8399a5'),
        ('timber','b68247'),('surround','757b72'),('chairs','e0dbb6')]:
        metal=.48 if name in ['fence','roof','glassroof'] else .01
        b.define('ys_'+name,'#'+color,.42 if metal>.2 else .76,metal)


def _line(b,x0,y0,x1,y1,z=MARK,width=.072,mat='white'):
    """Mesh paint a few millimetres above the ground, positive normal."""
    dx,dy=x1-x0,y1-y0
    w=width*.5/hypot(dx,dy)
    a,c=dy*w,-dx*w
    b.face([(x0+a,y0+c,z),(x1+a,y1+c,z),(x1-a,y1-c,z),(x0-a,y0-c,z)],mat)


def _arc(b,x,y,r,z=MARK,w=.071,begin=0,end=TAU,mat='white'):
    steps=max(10,ceil((end-begin)*sqrt(r)*[6,4,3][min(b.lod,2)]))
    v=[]
    for i in range(steps+1):
        t=begin+(end-begin)*i/steps
        for d in (r-w/2,r+w/2):
            v.append((x+d*cos(t),y+d*sin(t),z))
    b.mesh(v,[(j,j+1,j+3,j+2) for j in range(0,steps*2,2)],mat)


def _quad(b,x,y,w,d,z,mat):
    a,c=w/2,d/2
    b.face([(x-a,y-c,z),(x+a,y-c,z),(x+a,y+c,z),(x-a,y+c,z)],mat)


def _base(b,w,d,mat):
    b.box((0,0,GROUND-.155),(w,d,.31),mat)


def _net(b,width,top,depth):
    for s in (-1,1):
        b.cylinder((s*width/2,0,top*.5),.038,top,'frame',n=8)
        b.box((s*width/2,0,.112),(.19,.59,.146),'steel')
    b.box((0,0,top),(width,.022,.049),'white')
    if b.lod<2:
        for j in range(7):
            b.box((0,0,top-depth*(j+1)/7),(width,.006,.007),'frame')
        n=ceil(width/(.108 if not b.lod else .226))
        for j in range(1,n):
            x=width*(j/n-.5)
            b.face([(x-.004,0,top-depth),(x+.004,0,top-depth),(x+.004,0,top),(x-.004,0,top)],'frame')


def _fence(b,x0,y0,x1,y1,h=4.25,gate=False):
    length=hypot(x1-x0,y1-y0)
    f=_Frame(b,x0,y0,0,atan2(y1-y0,x1-x0))
    if gate:
        _fence(f,0,0,length/2-1.15,0,h)
        _fence(f,length/2+1.15,0,length,0,h)
        f.box((length/2,0,2.55),(2.42,.071,.069),'ys_fence')
        return
    n=ceil(length/3.6)
    for i in range(n+1):
        f.box((length*i/n,0,h/2),(.077,.077,h),'ys_fence')
    for z in (.199,h*.49,h):
        f.box((length/2,0,z),(length,.053,.059),'ys_fence')
    if b.lod==2:return
    # Open diamond mesh built as thin clipped strips. No alpha or camera plane.
    spacing=.151 if not b.lod else .319
    for s in (-1,1):
        for i in range(1,int((length+h-.19)/spacing)):
            k=i*spacing
            a,c=max(0,k-length),min(k,h-.19)
            x=k-a
            if c-a<.014:continue
            x1=k-c
            if s==1:x,x1=length-x,length-x1
            p=[(x-.0035,.006*s,.19+a),(x+.0035,.006*s,.19+a),
               (x1+.0035,.006*s,.19+c),(x1-.0035,.006*s,.19+c)]
            f.face(p,'ys_fence')


def _enclose(b,w,d,h,ends=True):
    for s in [-1,1]:
        _fence(b,s*w*.5,-d*.5,s*w*.5,d*.5,h,True)
        if ends:_fence(b,-w*.5,s*d*.5,w*.5,s*d*.5,h)


def _lamp(b,x,y,angle,height=14.2):
    f=_Frame(b,x,y,0,angle)
    f.cylinder((0,0,.34),.301,.68,'concrete')
    f.cylinder((0,0,height*.5),.166,height,'silver',n=10,r2=.085)
    f.cylinder((0,0,height+.37),.015,1.03,'steel',n=6)
    for n,z in [(3,height-.137),(2,height-.751)]:
        f.box((0,0,z),(.593*n,.091,.081),'frame')
        for i in range(n):
            dx=(i-(n-1)*.5)*.572
            f.rod((dx,0,z),(dx,-.249,z-.201),.133,'steel',n=8,r2=.216)
            f.rod((dx,-.25,z-.202),(dx,-.281,z-.233),.196,'light',n=8)
    if not b.lod:
        for i in range(4, int(height/.46)):
            x=.17*(-1)**i
            f.box((x,0,.45*i),(.241,.026,.025),'steel')


def _basketball(b,west=False,half=False):
    low,high=(-2.5,14) if half else (-14,14)
    _quad(b,0,(low+high)/2,15,high-low,INLAY,'ys_west' if west else 'ys_east')
    for s in [-1,1]:
        _line(b,s*7.5,low,s*7.5,high)
    if not half:
        b.cylinder((0,0,KEY-.0005),1.805,.001,'ys_key',n=36)
        _arc(b,0,0,1.8)
        _line(b,-7.5,0,7.5,0,MARK+.0002)
    for s in ([1] if half else [-1,1]):
        f=_Frame(b,angle=0 if s>0 else pi)
        _line(f,-7.5,14,7.5,14,MARK)
        _quad(f,0,11.099,4.9,5.8,KEY,'ys_key')
        _line(f,-2.45,8.2,2.45,8.2)
        _arc(f,0,8.2,1.8,MARK,begin=pi,end=TAU)
        _arc(f,0,12.425,1.3,MARK,begin=pi,end=TAU)
        t=acos(6.60/6.75)
        _arc(f,0,12.425,6.75,MARK,begin=pi+t,end=TAU-t)
        for side in [-1,1]:
            _line(f,side*2.45,8.2,side*2.45,14)
            _line(f,side*6.60,14,side*6.60,12.425-6.75*sin(t))
            if not b.lod:
                for y in [9.23,10.17,11.004,12.251]:
                    _line(f,side*2.45,y,side*2.56,y,MARK,.05)
        props.build(_Frame(f,0,14.64,GROUND),'hoop',seed=1)


def _eastern_courts(b):
    _base(b,58.51,65.87,'ys_apron')
    for x in (-19.27,0,19.27):
        for s in [-1,1]:
            _basketball(_Frame(b,x,s*16.25))
    _fence(b,-29,-32.7,29,-32.7,4.18,True)
    _fence(b,-29,-32.7,-29,32.7,4.18,True)
    for x in (-27.71,27.71):
        for y in [-30.69,.08,30.69]:
            _lamp(b,x,y,-pi*.5 if x<0 else pi*.5)
    for x in [-9.62,9.62]:
        for y in [-9.75,9.75]:
            b.box((x,y,.482),(.41,1.85,.127),'stone')
            for s in [-1,1]:
                b.box((x,y+s*.625,.21),(.33,.188,.42),'concrete')


def _rackets(b,tennis=False):
    width,depth,inside,service=(10.97,23.77,8.23,6.40) if tennis else (6.1,13.4,5.18,1.98)
    _quad(b,0,0,width,depth,INLAY,'ys_netball' if tennis else 'ys_east')
    w,d=width*.5,depth*.5
    for s in (-1,1):
        for x in (w,inside/2):
            _line(b,s*x,-d,s*x,d,width=.056)
        for y in (d,service):
            _line(b,-w,s*y,w,s*y,MARK,.056)
        if not tennis:
            _line(b,-w,s*(d-.76),w,s*(d-.76),MARK,.046)
            _line(b,0,s*service,0,s*d,MARK,.046)
    if tennis:_line(b,0,-service,0,service,MARK,.056)
    _net(b,width+1.81 if tennis else width,.998 if tennis else 1.59,.928 if tennis else .758)


def _badminton(b):
    _base(b,58.03,15.53,'ys_apron')
    for i in range(7):
        _rackets(_Frame(b,(i-3)*8.11))
    _fence(b,-28.98,-7.69,-28.98,7.69)
    _fence(b,-28.98,7.69,29,7.69)


def _western_courts(b,north):
    w,d=(65.8,40.38) if north else (63.16,39.92)
    f=_Frame(b,5,-9.94) if north else b
    _base(f,w,d,'ys_key')
    for x in [-w/4,w/4]:
        for y in [-d/4,d/4]:
            _basketball(_Frame(f,x,y,0,pi/2),True)
    for s in [-1,1]:
        for x in [-w*.481,w*.481]:
            _lamp(f,x,s*18.9,-pi*.5 if x<0 else pi*.5,12.9)
    if north:
        _base(_Frame(b,-11.25,19.98),32.55,18.93,'ys_key')
        _basketball(_Frame(b,-11.25,19.98,0,pi*.5),True)
        _base(_Frame(b,-18.72,39.24),17.67,18.98,'ys_key')
        _basketball(_Frame(b,-24.4,39.24,0,-pi*.5),True,True)
        # Two red-pink rectangles on the open apron between N courts and S02.
        t=_Frame(b,4,-50.35)
        _base(t,48,38.3,'ys_surround')
        for s in [-1,1]:
            _rackets(_Frame(t,0,s*9.72,0,pi*.5),True)
        _enclose(t,47.6,38.01,3.85)
    else:
        _enclose(f,w-.31,d-.31,3.78)


def _football(b,large):
    w,d,goal,box,penalty,circle=(68,105,7.32,16.5,11,9.15) if large else (46,74,5,11,8,6)
    width,length=w/2,d/2
    _arc(b,0,0,circle,MARK,.109)
    _line(b,-width,0,width,0,MARK,.109)
    b.cylinder((0,0,MARK-.0005),.158,.001,'white',n=16)
    for s in (-1,1):
        f=_Frame(b,angle=0 if s==1 else pi)
        _line(f,-width,length,width,length,MARK,.11)
        _line(f,width,-length,width,length,MARK,.11)
        for dep in (box,5.5 if large else 3.5):
            x=dep+goal*.5
            _line(f,-x,length-dep,x,length-dep,MARK,.11)
            for sign in (-1,1):_line(f,sign*x,length,sign*x,length-dep,MARK,.11)
        t=pi/2-acos((box-penalty)/circle)
        _arc(f,0,length-penalty,circle,MARK,.11,pi+t,TAU-t)
        _arc(f,width,length,1,MARK,.11,pi,pi*1.5)
        f.cylinder((0,length-penalty,MARK-.0005),.135,.001,'white',n=12)
        if large:
            props.build(_Frame(f,0,length,INLAY),'goal')
        else:
            for sign in (-1,1):
                x=sign*(goal*.5+.05)
                f.rod((x,length,INLAY),(x,length,2.115),.05,'white')
                f.rod((x,length,2.115),(x,length+1.41,.095),.036,'white')
                f.rod((x,length,.095),(x,length+1.41,.095),.036,'steel')
            f.rod((-2.55,length,2.115),(2.55,length,2.115),.051,'white')
            f.rod((-2.55,length+1.41,.095),(2.55,length+1.41,.095),.036,'steel')
            if f.lod<2:
                for j in range(-15,16):
                    f.rod((j*.163,length,2.106),(j*.163,length+1.41,.096),.006,'white',n=4)
                for i in range(1,12):
                    y,z=length+1.41*i/12,2.115-2.02*i/12
                    f.rod((-2.55,y,z),(2.55,y,z),.006,'white',n=4)


def _soccer(b):
    _base(b,52.16,81.83,'ys_turf1')
    for i in range(10):
        _quad(b,0,(i*2-9.5)*4.05,51.83,4.05,INLAY,'ys_turf2')
    _football(b,False)
    _enclose(b,51.82,81.44,5.65)
    for y in (-32.6,0,32.6):
        _lamp(b,25.18,y,pi/2)


def _track_shell(b,r,z,mat):
    half=42.195
    n=[94,65,46][min(2,b.lod)]
    outline=[(r*cos(a),s*half+r*sin(a)) for s,start in ((1,0),(-1,pi))
             for a in (start+pi*i/n for i in range(n+1))]
    count=len(outline)
    v=[(x,y,h) for h in (z-.391,z) for x,y in outline]
    f=[tuple(reversed(range(count))),tuple(range(count,count*2))]
    f.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
    b.mesh(v,f,mat)


def _stand(b):
    # Readers on the playing field see C D T U, from the south towards north.
    letters={
        'C':(14,17,16,16,16,17,14),'D':(30,17,17,17,17,17,30),
        'T':(31,4,4,4,4,4,4),'U':(17,17,17,17,17,17,14)}
    b.box((-54.5,0,.261),(10.93,105.65,.762),'concrete')
    b.box((-58.395,0,2.18),(3.13,102.65,4.35),'plaster')
    b.box((-59.978,0,2.263),(.049,99.17,2.638),'glass_dark')
    for i in range(-16,17):
        b.box((-60.026,i*3,2.263),(.114,.225,2.85),'plaster')
    for i in range(10):
        x,z=-49.97-i*.772,1.014+i*.371
        b.box((x,0,z*.5),(.771,102,z),'concrete')
        for j in range(10):
            y=(j-4.5)*10
            b.box((x+.193,y,z-.091),(.383,1.093,.19),'stone')
            b.box((x-.194,y,z+.09),(.384,1.093,.186),'stone')
        # Baked lettering in the seat colours survives export without fonts.
        for block in range(-4,5):
            glyph={-4:'C',-3:'D',3:'T',4:'U'}.get(block)
            for seat in range(15):
                column=seat//3
                bright=glyph and 1<=i<=7 and letters[glyph][7-i]&(16>>column)
                paint='ys_chairs' if bright else ('ys_seats' if (i+block)%3 else 'ys_seats2')
                if b.lod==2 and seat%3:continue
                span=3 if b.lod==2 else 1
                y=block*10+(seat-7+(span-1)/2)*.574
                b.box((x-.075,y,z+.088),(.477,.539*span,.175),paint)
                if b.lod<2:b.box((x-.286,y,z+.298),(.071,.528,.316),paint)
        if b.lod<2:
            for s in [-1,1]:
                for j in range(8):
                    b.box((x-.074,s*(46.0+.551*j),z+.121),(.492,.49,.242),'ys_seats')
    # Vertical steel balusters and segmented handrails along rear and stairways.
    for y in range(-50,51,2):
        b.cylinder((-59.62,y,4.925),.035,1.2,'steel',n=6)
    for z in [4.967,5.485]:
        b.rod((-59.62,-50,z),(-59.62,50,z),.042,'steel',n=6)
    for y in [-45,-25,-15,15,25,45]:
        b.rod((-49.64,y,1.951),(-57.114,y,5.519),.036,'steel',n=6)
        for j in [0,3,6,9]:
            b.cylinder((-49.73-.789*j,y,1.46+.371*j),.039,1.013,'steel',n=6)
    # Cream cantilever; the leading edge is longer than the rear edge.
    def roof(u,v):
        return (-59.8+11.34*u,(15.83+5.35*u)*v,10.68+1.49*u+.37*u*u)
    n=9
    for i in range(n):
        u=i/n
        p=[roof(u,-1),roof(u+1/n,-1),roof(u+1/n,1),roof(u,1)]
        b.mesh([(x,y,z+k) for k in (-.218,0) for x,y,z in p],
               [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'ys_membrane')
        if not b.lod:b.rod(roof(u,-1),roof(u,1),.044,'white',n=5)
    for j in range(-3,4):
        v=j/3
        y=v*15.83
        b.box((-59.17,y,7.358),(.391,.59,6.186),'white')
        corner=(-59.15,y,9.15)
        b.rod(corner,roof(1,v),.134,'white',n=8)
        b.rod((-59.15,y,6.918),roof(.45,v),.134,'white',n=8)
        if b.lod<2:
            for i in range(6):
                u=i/6
                x1,y1,z1=roof(u,v)
                b.rod((x1+.42,y1,z1-1.346*(1-u)),roof(u+.13,v),.059,'steel',n=6)
        b.rod(roof(0,v),roof(1,v),.139,'white')
    b.rod(roof(1,-1),roof(1,1),.149,'white')


def _stadium(b):
    # Regulation track: 2*84.39 + 2*pi*36.80 at the measurement line.
    _track_shell(b,48.5,GROUND-.01,'ys_sprintborder')
    _track_shell(b,47.89,GROUND,'ys_sprint')
    half=42.195
    # Trim turf at the four corners to stay inside the inner kerb.
    def edge(y):
        return min(35.78,sqrt(36.31**2-max(0,abs(y)-half)**2))
    for i in range(28):
        y=-54.78+i*109.56/28
        for j in range(4):
            y0=y+109.56*j/112
            y1=y0+109.56/112
            b.face([(-edge(y0),y0,INLAY),(edge(y0),y0,INLAY),
                    (edge(y1),y1,INLAY),(-edge(y1),y1,INLAY)],'ys_turf1' if i%2 else 'ys_turf2')
    _football(b,True)
    for i in range(9):
        r=36.5+1.22*i
        for sign,start in [(-1,pi),(1,0)]:
            _arc(b,0,sign*half,r,MARK,.103 if i==0 else .058,start,start+pi)
            _line(b,sign*r,-half,sign*r,half,MARK,.103 if i==0 else .058)
    for s in [-1,1]:
        _line(b,36.5*s,half*s,46.26*s,half*s,MARK+.0002,.111)
        # 400 m staggered starts on the bend, outer lanes first.
        for lane in range(1,8):
            r=36.5+lane*1.22
            t=TAU*(lane*1.22-.10)/(r+.2)
            _line(b,s*r*cos(t),s*(half+r*sin(t)),s*(r+1.22)*cos(t),
                  s*(half+(r+1.22)*sin(t)),MARK,.081)
        for i in range(8):
            y=s*(half-1.85)
            x=s*(37.11+1.22*i)
            _line(b,x-.294,y,x+.294,y,MARK+.0002,.147,'ys_chairs')
    # Two concrete pads seen inside the northern bend.
    for s in [-1,1]:
        points=[(s*x,y,INLAY) for x,y in [(2.51,59.4),(22.32,59.4),(13.54,69.71),(6.12,72.5)]]
        b.face(points if s==1 else points[::-1],'ys_surround')
    _stand(b)
    for y in (-43.1,43.1):
        _lamp(b,-48.16,y,-pi*.5,19.15)
        _lamp(b,48.16,y,pi*.5,19.15)


def _tent(b):
    """Five roof ridges visible on the separate smaller sports shelter."""
    _base(b,34.86,39.88,'concrete')
    for j in range(6):
        x=-17.25+j*6.9
        b.box((x,0,7.82),(.212,39.8,.349),'steel')
        for y in (-19.57,0,19.57):
            b.box((x,y,3.89),(.201,.201,7.78),'steel')
            b.box((x,y,.372),(.451,.451,.744),'concrete')
            for s in (-1,1):
                if abs(y+s*1.7)<20:
                    b.rod((x,y,6.147),(x,y+s*1.7,7.815),.089,'silver')
    for j in range(5):
        x0=-17.25+6.9*j
        for side in [-1,1]:
            for end in [-1,1]:
                v=[]
                for x,y in [(0,0),(1,0),(1,1),(0,1)]:
                    v.append((x0+3.45+side*x*3.45,end*y*19.88,9.983-1.721*x-.44*y))
                if side*end<0:v.reverse()
                b.mesh(v+[(x,y,z-.056) for x,y,z in v],
                       [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
                       'ys_membrane')
            for y in [-19.85,0,19.85]:
                z=9.983-.44*abs(y)/19.88
                b.rod((x0+3.45,y,z-.081),(x0+3.45+side*3.45,y,z-1.8),.087,'silver')
        b.rod((x0+3.45,-19.88,9.463),(x0+3.45,0,9.903),.079,'silver')
        b.rod((x0+3.45,19.88,9.463),(x0+3.45,0,9.903),.079,'silver')


def _panel(frame, corners, y, thickness, material):
    """Extrude a quadrilateral in the wall plane. Corners run CCW in XZ."""
    vertices=[(x,d,z) for d in (y,y+thickness) for x,z in corners]
    frame.mesh(vertices,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],material)


def _hall(b):
    """Y12 aerial: pale slanted cladding and deep warm frame around end glass."""
    _base(b,67,51,'stone')
    b.define('ys_copper','#bc865d',.37,.43)
    b.define('glass_ys_hall','#325775',.15,.26)
    # Repeat the visible long wall on the unobserved side.
    for side in [-1,1]:
        wall=_Frame(b,0,-side*24.34,0,0 if side==1 else pi)
        wall.box((0,0,1.835),(63.66,.658,3.67),'plaster')
        wall.box((0,-.408,1.853),(26.3,.19,3.58),'glass_dark')
        for j in range(-8,9):
            wall.box((1.607*j,-.537,1.853),(.099,.151,3.58),'frame')
        wall.box((0,-.657,2.712),(26.23,.15,.143),'silver')
        wall.box((0,-.503,3.618),(34.1,1.26,.216),'plaster')
        wall.box((0,-.045,9.301),(63.73,.329,11.291),'glass_ys_hall')
        for z in [6.313,10.15,13.934]:
            wall.box((0,-.241,z),(63.74,.168,.12),'frame')
        # Narrow pair of dark ribbons between adjacent pale panels. The upper
        # edge leans to the west on the southwest elevation.
        n=14
        pitch=61.34/n
        lower,upper=3.667,15.079
        cuts=[-29.77+j*pitch for j in range(n+1)]
        for j in range(n):
            a,c=cuts[j],cuts[j+1]-.953
            _panel(wall,[(a,lower),(c,lower),(c-1.63,upper),(a-1.63,upper)],-.927,.548,'white')
            if j!=n-1:
                d=c+.4765
                _panel(wall,[(d-.079,lower),(d+.079,lower),
                             (d+.079-1.63,upper),(d-.079-1.63,upper)],-.768,.391,'white')
        _panel(wall,[(-32.46,lower),(cuts[0],lower),(cuts[0]-1.63,upper),(-32.46,upper)],-.927,.548,'white')
        _panel(wall,[(cuts[-1]-.953,lower),(32.46,lower),(32.46,upper),
                     (cuts[-1]-.953-1.63,upper)],-.927,.548,'white')
        end=_Frame(b,31.77*side,0,0,side*pi/2)
        end.box((0,0,7.092),(48.881,1.018,14.184),'glass_ys_hall')
        for j in range(-15,16):
            end.box((1.5*j,-.684,7.025),(.152,.423,14.05),'frame')
            if b.lod<2:
                end.box((1.5*j,-.921,7.025),(.053,.051,14.05),'silver')
        for z in [.293,3.016,7.197,11.341,13.755]:
            end.box((0,-.602,z),(47.77,.193,.163),'frame')
        end.box((0,-.807,14.372),(50.48,1.689,1.173),'ys_copper')
        for s in (-1,1):
            points=[(s*21.56,.041),(s*25.24,.041),(s*25.24,13.793),(s*23.92,13.793)]
            if s<0:points.reverse()
            _panel(end,points,-1.647,1.782,'ys_copper')
            end.box((s*25.15,-.814,7.456),(.249,1.691,14.912),'white')
        end.box((0,-1.067,3.589),(11.25,1.146,.214),'ys_copper')
    # Keep the linear clerestory near the SE end, not in the centre.
    for x,w,mat in ((-10.72,45.56,'ys_roof'),(14.576,5.032,'ys_glassroof'),(25.296,16.408,'ys_roof')):
        b.box((x,0,15.094),(w,51,.357),mat)
    for y in [-24.72,24.72]:
        b.box((0,y,15.346),(66.922,1.103,.199),'white')
    for x in [12.202,16.911]:
        b.box((x,0,15.32),(.144,50.94,.177),'silver')
    for i in range(-10,11):
        b.box((14.58,2.34*i,15.313),(4.792,.147,.133),'silver')
    if b.lod<2:
        for i in range(-31,32):
            if not 12<i<17:
                b.box((i*1.019,0,15.288),(.063,49.18,.048),'white')
        for i in range(-12,13):
            b.box((i*2.37,0,13.779),(.247,46.22,.361),'ys_timber')
        for y in (-19,-9.5,0,9.5,19):
            b.box((0,y,14.368),(63.12,.38,.908),'white')
            for x in (-30.41,30.41):
                b.cylinder((x,y,7.047),.338,14.094,'white')


def build(b,osm_id):
    """Append a single site, centred and oriented as in the project survey."""
    key=int(osm_id) if str(osm_id).isdigit() else osm_id
    site=_Frame(b,angle=radians(ANGLES[key]))
    _paint(site)
    if key in (1280204329,1280204330):
        _western_courts(site,key==1280204330)
    else:
        generators={1280199184:_eastern_courts,1280199185:_badminton,1280204334:_soccer,
                    1280204341:_stadium,'S01':_hall,'S02':_tent}
        generators[key](site)
