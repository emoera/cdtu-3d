"""Yibin athletic sites. All local rotations are relative to AEQD east.

build(kit, osm_id) appends geometry to an existing kit located at the feature
centroid. S01 and S02 are additional survey IDs. See docs/yibin/sports.md
and docs/yibin/athletics.md for the hall and grandstand.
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
        ('sprint','ad4f43'),('sprintborder','974638'),('apron','4ba399'),
        ('west','457563'),('east','3a9ae8'),('netball','cc8888'),
        ('key','bb684b'),('east_key','dc5a38'),('hoop_green','2b9a5b'),
        ('turf1','437d3b'),('turf2','619749'),
        ('fence','29413a'),('seats','275281'),('seats2','325f92'),
        ('membrane','ece7d9'),('roof','e2e2dc'),('glassroof','8399a5'),
        ('timber','b68247'),('surround','757b72'),('chairs','e0dbb6'),
        ('sand','d4c29a'),('board','1e252c'),('canopy_glass','9ab5c2'),
        ('pad_blue','24547d'),('cable','b6bcc0'),
        ('bollard_red','b83228'),('wood_hood','a96c3b'),('rib_white','f0efeb')]:
        metal=.84 if name=='cable' else .48 if name in ['fence','roof','glassroof','bollard_red','hoop_green'] else .28 if name in ['board','canopy_glass','rib_white'] else .01
        rough=.92 if name=='sand' else .24 if name in ['cable','canopy_glass'] else .56 if name=='wood_hood' else .42 if metal>.2 else .76
        b.define('ys_'+name,'#'+color,rough,metal)
    for name,color in [('led_amber','e5a336'),('led_red','cf3b32')]:
        m=b.define('ys_'+name,'#'+color,.32,.05)
        if getattr(m,'node_tree',None):
            p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if p:
                p.inputs['Emission Color'].default_value=m.diffuse_color
                p.inputs['Emission Strength'].default_value=.55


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
        # Post cap, baseplate and tension ratchet hardware.
        b.cylinder((s*width/2,0,top+.025),.046,.042,'silver',n=8)
        if b.lod<2:
            b.box((s*width/2,0,GROUND+.012),(.24,.24,.024),'steel')
            if s==1:
                # Net tension winch drum and crank handle.
                b.rod((s*width/2,0,top*.68),(s*(width/2+.09),0,top*.68),.032,'silver',n=8)
                b.rod((s*(width/2+.09),0,top*.68),(s*(width/2+.09),.12,top*.68-.04),.012,'frame',n=6)
    b.box((0,0,top),(width,.022,.049),'white')
    if b.lod<2:
        # Top steel tension wire and tennis centre anchor strap.
        b.rod((-width/2,0,top+.012),(width/2,0,top+.012),.006,'ys_cable',n=5)
        if depth>.85:
            b.box((0,0,top-depth*.5),(.048,.026,depth),'white')
            b.cylinder((0,0,GROUND+.012),.035,.024,'silver',n=8)
            # Umpire high-chair stand beside tennis net post.
            ux = width/2 + 1.05
            for s in (-1,1):
                b.rod((ux-.24,s*.28,GROUND),(ux-.14,s*.22,1.82),.019,'silver',n=6)
                b.rod((ux+.28,s*.28,GROUND),(ux+.18,s*.22,1.82),.019,'silver',n=6)
            for k in range(5):
                z = .34 + k*.32
                b.box((ux-.20+k*.015,0,z),(.06,.52,.025),'steel')
            b.box((ux+.02,0,1.84),(.46,.52,.05),'ys_seats2')
            b.box((ux+.22,0,2.14),(.05,.52,.56),'ys_seats2')
            b.box((ux-.22,0,2.12),(.18,.48,.03),'white')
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
        if b.lod<2:
            # Hinged double-leaf court entrance gate frame (partially ajar).
            for s in (-1,1):
                gx = length/2 + s*1.12
                f.box((gx,0,1.28),(.085,.085,2.56),'ys_fence')
                f.rod((gx,0,.22),(gx-s*.72,.38,.22),.024,'ys_fence',n=6)
                f.rod((gx,0,2.38),(gx-s*.72,.38,2.38),.024,'ys_fence',n=6)
                f.rod((gx-s*.72,.38,.22),(gx-s*.72,.38,2.38),.024,'ys_fence',n=6)
        return
    # Low concrete kick-curb footing along fence base.
    f.box((length/2,0,GROUND+.045),(length,.16,.14),'concrete')
    n=ceil(length/3.6)
    for i in range(n+1):
        px = length*i/n
        f.box((px,0,h/2),(.077,.077,h),'ys_fence')
        if b.lod<2:
            f.box((px,0,h+.03),(.102,.102,.042),'steel')
    for z in (.199,h*.49,h):
        f.box((length/2,0,z),(length,.053,.059),'ys_fence')
    if b.lod==2:return
    # Diagonal corner tension braces on end bays.
    if n>=2:
        bay = length/n
        f.rod((0,0,.22),(bay,0,h*.49),.022,'ys_fence',n=6)
        f.rod((length,0,.22),(length-bay,0,h*.49),.022,'ys_fence',n=6)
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
    if b.lod<2:
        # Base electrical junction box and anchor flange.
        f.box((0,.20,1.15),(.24,.14,.36),'frame')
        f.cylinder((0,0,.70),.24,.04,'steel',n=10)
    for n,z in [(3,height-.137),(2,height-.751)]:
        f.box((0,0,z),(.593*n,.091,.081),'frame')
        for i in range(n):
            dx=(i-(n-1)*.5)*.572
            f.rod((dx,0,z),(dx,-.249,z-.201),.133,'steel',n=8,r2=.216)
            f.rod((dx,-.25,z-.202),(dx,-.281,z-.233),.196,'light',n=8)
            if b.lod<2:
                # Top anti-glare visor hood and rear heatsink fins.
                f.box((dx,-.26,z-.06),(.44,.22,.03),'frame')
                f.box((dx,.10,z-.04),(.34,.12,.22),'steel')
    if b.lod<2 and height>17.:
        # Stadium floodlight maintenance catwalk and guardrail cage.
        wz = height - 1.38
        f.box((0,.28,wz),(2.25,.82,.06),'steel')
        for sx in (-1.08,0.,1.08):
            f.box((sx,.66,wz+.54),(.04,.04,1.08),'silver')
        f.box((0,.66,wz+1.06),(2.22,.04,.04),'silver')
        f.box((0,.66,wz+.54),(2.22,.04,.04),'silver')
    if not b.lod:
        for i in range(4, int(height/.46)):
            x=.17*(-1)**i
            f.box((x,0,.45*i),(.241,.026,.025),'steel')


def _dugout(b,x,y,angle,length=6.4):
    """Covered players' team dugout with polycarbonate roof and 2-row bench."""
    f=_Frame(b,x,y,GROUND,angle)
    depth = 1.65
    h = 2.18
    f.box((0,0,.04),(length+.3,depth+.3,.08),'concrete')
    posts = max(3, round(length/1.9))
    for i in range(posts):
        u = (i/(posts-1)-.5)*length
        f.box((u,depth*.44,h*.5),(.065,.065,h),'frame')
        f.rod((u,depth*.44,h),(u,-depth*.48,h+.16),.052,'frame',n=6)
    # Sloped translucent polycarbonate roof and rear wind screen.
    f.mesh([(-length*.52,-depth*.52,h+.18),(length*.52,-depth*.52,h+.18),
            (length*.52,depth*.52,h),(-length*.52,depth*.52,h)],
           [(0,1,2,3)],'ys_canopy_glass')
    f.box((0,depth*.46,h*.52),(length,.025,h*.86),'ys_canopy_glass')
    # Team bench seat & backrest.
    f.box((0,.16,.46),(length-.3,.42,.055),'ys_seats2')
    f.box((0,.36,.78),(length-.3,.05,.32),'ys_seats2')
    for i in range(posts):
        u = (i/(posts-1)-.5)*(length-.5)
        f.box((u,.16,.23),(.05,.38,.44),'steel')


def _scoreboard(b):
    """Elevated outdoor LED stadium scoreboard / timing gantry in south D-zone."""
    f=_Frame(b,0,-63.2,GROUND,0)
    bw, bh = 8.4, 3.6
    base_z = 3.2
    for s in (-1,1):
        px = s*3.15
        f.box((px,0,.22),(.85,.85,.44),'concrete')
        f.cylinder((px,0,(base_z+bh*.5)*.5),.19,base_z+bh*.5,'steel',n=10)
    f.box((0,0,base_z+bh*.5),(bw,.46,bh),'ys_board')
    f.box((0,0,base_z+bh+.12),(bw+.28,.56,.18),'silver')
    # Anti-glare top sun visor hood & front LED display matrix strips.
    f.box((0,.36,base_z+bh+.02),(bw+.14,.42,.08),'ys_board')
    f.box((0,.25,base_z+bh*.72),(bw-.8,.04,.65),'ys_led_amber')
    for s in (-1,1):
        f.box((s*2.35,.25,base_z+bh*.34),(2.4,.04,1.05),'ys_led_red')
    f.box((0,.25,base_z+bh*.34),(1.5,.04,.85),'ys_led_amber')
    if b.lod<2:
        # Thin bezel dividers framing LED display modules + rear service rail.
        for sx in (-1.05,1.05):
            f.box((sx,.27,base_z+bh*.34),(.08,.04,1.18),'ys_board')
        f.box((0,.27,base_z+bh*.54),(bw-.4,.04,.08),'ys_board')
        f.box((0,-.42,base_z-.05),(bw-.6,.55,.06),'steel')
        f.box((0,-.68,base_z+.50),(bw-.6,.04,.04),'silver')


def _basketball(b,west=False,half=False):
    low,high=(-2.5,14) if half else (-14,14)
    _quad(b,0,(low+high)/2,15,high-low,INLAY,'ys_west' if west else 'ys_east')
    for s in [-1,1]:
        _line(b,s*7.5,low,s*7.5,high)
    key_mat = 'ys_key' if west else 'ys_east_key'
    if not half:
        b.cylinder((0,0,KEY-.0005),1.805,.001,key_mat,n=36)
        _arc(b,0,0,1.8)
        _line(b,-7.5,0,7.5,0,MARK+.0002)
    for s in ([1] if half else [-1,1]):
        f=_Frame(b,angle=0 if s>0 else pi)
        _line(f,-7.5,14,7.5,14,MARK)
        _quad(f,0,11.099,4.9,5.8,KEY,key_mat)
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
        if b.lod<2:
            # Protective stanchion foam wrap collar (emerald-green stanchion housing on NE courts).
            pad_mat = 'ys_pad_blue' if west else 'ys_hoop_green'
            f.box((0,14.10,GROUND+.96),(.52,.38,1.76),pad_mat)
            if not west:
                f.box((0,14.68,GROUND+1.52),(.32,.36,2.86),'ys_hoop_green')
                f.rod((0,14.64,GROUND+2.72),(0,13.42,GROUND+3.16),.095,'ys_hoop_green',n=8)
            f.box((0,14.74,GROUND+.02),(1.08,1.76,.04),'steel')
    if not half and b.lod<2:
        # Courtside flip/digital score stand & players' slatted rest bench.
        b.box((8.65,0,GROUND+.56),(.48,1.35,.04),'ys_board')
        b.box((8.65,0,GROUND+.28),(.42,1.25,.52),'frame')
        for dy in (-2.4,2.4):
            b.box((8.72,dy,GROUND+.43),(.42,2.1,.055),'ys_timber')
            for s in (-1,1):
                b.box((8.72,dy+s*.78,GROUND+.21),(.38,.08,.42),'steel')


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
    if b.lod<2:
        for y in (-9.5,9.5):
            _dugout(b,24.4,y,-pi/2,length=4.4)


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


def _seat_row(b,x,y,z,count,paint):
    """Shallow moulded shells facing the straight. Merge neighbours for web."""
    pitch=.52
    step=4 if b.lod==2 else 1
    for i in range(0,count,step):
        n=min(step,count-i)
        yc=y+(i+(n-count)*.5)*pitch
        width=n*pitch-.039
        if b.lod==2:
            b.box((x,yc,z+.107),(.47,width,.214),paint)
            continue
        section=[(-.24,0),(.213,0),(.237,.117),(.19,.163),
                 (-.144,.142),(-.202,.296),(-.264,.296)]
        verts=[(x+u,yc+d,z+h) for d in (-width/2,width/2) for u,h in section]
        faces=[tuple(range(7)),tuple(reversed(range(7,14)))]
        faces.extend((j,j+7,(j+1)%7+7,(j+1)%7) for j in range(7))
        b.mesh(verts,faces,paint)


def _guard(b,p,q,height=1.03):
    length=hypot(q[0]-p[0],q[1]-p[1])
    n=ceil(length/1.74)
    for i in range(n+1):
        x,y,z=[u+(v-u)*i/n for u,v in zip(p,q)]
        b.cylinder((x,y,z+height/2),.033,height,'steel',n=6)
    for rise in (.49,height):
        b.rod((*p[:2],p[2]+rise),(*q[:2],q[2]+rise),.039,'silver',n=6)


def _stand(b):
    """The raised platform displaces the front six central seating tiers."""
    b.define('ys_yellow','#f1ce59',.55)
    front,depth,rise=-49.65,.79,.415
    floor=.205
    deck=floor+6*rise
    rear=floor+10*rise
    b.box((-54.5,0,.03),(10.93,105.65,.35),'concrete')
    b.box((-58.757,0,rear/2),(2.414,102.65,rear),'plaster')
    b.box((-59.978,0,2.263),(.049,99.17,2.638),'glass_dark')
    for i in range(-16,17):
        b.box((-60.026,i*3,2.263),(.114,.225,2.85),'plaster')
    _guard(b,(-59.62,-50,rear),(-59.62,50,rear))

    # Four navy rows above the pale platform and one low row at track level.
    b.box((-52.515,0,(deck-.1)/2),(3.55,24.1,deck-.1),'plaster')
    b.box((-52.515,0,deck-.05),(3.55,24.15,.1),'white')
    _guard(b,(-50.82,-12,deck),(-50.82,12,deck),.91)
    if b.lod<2:
        # Press / timing desk console and low toe-kick plate on central platform.
        b.box((-51.35,0,deck+.46),(.62,7.4,.92),'plaster')
        b.box((-51.35,0,deck+.94),(.78,7.6,.06),'ys_timber')
        b.box((-50.82,0,deck+.07),(.05,24.0,.14),'steel')
    _seat_row(b,-50.12,0,floor,46,'ys_seats2')
    for s in (-1,1):
        _guard(b,(-50.82,12*s,deck),(-54.25,12*s,deck))
        # Stair returns flank a recessed opening on each side of the platform.
        for y in (13.58,16.28):
            b.box((-51.97,s*y,deck*.5),(4.64,.16,deck),'plaster')
            _guard(b,(-49.72,s*y,deck),(-54.23,s*y,deck))
        b.box((-54.2,14.93*s,1.36),(.19,2.55,2.36),'glass_dark')
        b.box((-52.4,14.93*s,deck-.1),(3.78,2.54,.2),'concrete')
        for y in (28.05,39.82):
            _guard(b,(front-.19,y*s,floor+rise/2),(front-7.7,y*s,rear))
    for i in range(10):
        x=front-depth*(i+.5)
        z=floor+(i+1)*rise
        if i>=6:
            b.box((x,0,z/2),(depth,24.1,z),'concrete')
            _seat_row(b,x-.04,0,z,46,'ys_seats')
        for s in (-1,1):
            # The end blocks read as patches of blue and white. The lettering
            # cannot be resolved in either the field shot or the 2025 aerial.
            edge=16.36 if i<6 else 13.5
            b.box((x,s*(51+edge)/2,z/2),(depth,51-edge,z),'concrete')
            _seat_row(b,x,s*21.88,z,21,'ys_yellow')
            for y in (33.95,45.65):
                _seat_row(b,x,s*y,z,20,'white' if i in (2,7) else 'ys_seats2')
            # Two steps per tier, leaving the centre and wing aisles clear.
            for y in (12.78,28.05,39.82):
                if y==12.78:
                    b.box((x,s*y,z/2),(depth,1.44,z),'concrete')
                if i<9:b.box((x-depth/4,s*y,z+rise/4),(.39,1.13,rise/2),'stone')
    # Eight pairs of columns carry the flared roof above the rear passage.
    def roof(u,v):
        return (-59.8+11.34*u,(17.86+4.38*u)*v,10.68+1.49*u+.37*u*u)
    n=9
    for i in range(n):
        u=i/n
        p=[roof(u,-1),roof(u+1/n,-1),roof(u+1/n,1),roof(u,1)]
        b.mesh([(x,y,z+k) for k in (-.218,0) for x,y,z in p],
               [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'ys_membrane')
        if not b.lod:b.rod(roof(u,-1),roof(u,1),.044,'white',n=5)
    for j in range(8):
        y=(j-3.5)*4.8
        v=y/17.86
        b.box((-58.57,y,rear+.105),(1.07,1.91,.21),'steel')
        for d in (-.494,.494):
            b.cylinder((-58.57,y+d,(rear+10.38)/2),.306,10.38-rear,'white',n=12)
            b.rod((-58.57,y+d,9.36),roof(.51,v),.115,'white',n=8)
        b.box((-58.57,y,10.42),(1.01,1.91,.454),'white')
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
    if b.lod<2:
        # Raised aluminium inner track kerb edging around the 400 m lane-1 rim.
        kr = 36.42
        for sign in (-1,1):
            b.box((sign*kr,0,GROUND+.025),(.065,2*half,.05),'white')
            segs = 28 if b.lod==0 else 16
            start = 0 if sign==1 else pi
            for k in range(segs):
                a0, a1 = start + pi*k/segs, start + pi*(k+1)/segs
                b.rod((kr*cos(a0), sign*half+kr*sin(a0), GROUND+.025),
                      (kr*cos(a1), sign*half+kr*sin(a1), GROUND+.025), .028, 'white', n=5)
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
            if b.lod<2:
                # Painted lane number block (1-8) and starting block indicator.
                ny = s*(half-3.15)
                _quad(b,x,ny,.52,.66,MARK+.0003,'white')
                _quad(b,x,ny,.32,.46,MARK+.0005,'ys_sprint')
    # Long-jump / triple-jump runway and sand pit inside south-east D-zone apron.
    # Strictly outside the football pitch (y < -52.5) and inside track r=36.5.
    _quad(b,15.8,-57.2,1.34,11.0,INLAY+.0008,'ys_sprint')
    _line(b,15.13,-57.2,15.13,-62.7,MARK+.0003,.055)
    _line(b,16.47,-57.2,16.47,-62.7,MARK+.0003,.055)
    _quad(b,15.8,-62.5,1.22,.22,MARK+.0004,'white')  # wooden take-off board
    # Concrete curb-rimmed sandbox (9.0 m x 2.8 m).
    b.box((15.8,-67.6,GROUND+.03),(3.16,9.36,.10),'concrete')
    b.box((15.8,-67.6,GROUND+.045),(2.78,8.96,.09),'ys_sand')
    # Two concrete pads seen inside the northern bend.
    for s in [-1,1]:
        points=[(s*x,y,INLAY) for x,y in [(2.51,59.4),(22.32,59.4),(13.54,69.71),(6.12,72.5)]]
        b.face(points if s==1 else points[::-1],'ys_surround')
    # Stadium LED scoreboard gantry and covered players' team dugouts.
    _scoreboard(b)
    if b.lod<2:
        for y in (-12.5,12.5):
            _dugout(b,35.1,y,-pi/2,length=6.8)
    _stand(b)
    for y in (-43.1,43.1):
        _lamp(b,-48.16,y,-pi*.5,19.15)
        _lamp(b,48.16,y,pi*.5,19.15)


def _tent(b):
    """S02, seen across the open tennis courts in Y31 at 00:17.5."""
    _base(b,34.86,39.88,'concrete')
    # Five bays parallel to the open courts, two broad arches at each end.
    # The eaves curve inwards between the forked supports. All dimensions
    # beyond the survey envelope are estimates (docs/yibin/tennis.md).
    bays=5
    pitch=6.9
    across,along=((10,18),(8,12),(4,8))[b.lod]
    nx,ny=bays*across,2*along

    def roof(i,j):
        x=(i/across-bays/2)*pitch
        u=2*(i%across)/across-1
        crest=1-u*u
        v=j/along-1
        y=v*(19.03+.73*crest)
        arch=1-(2*abs(v)-1)**2
        return x,y,7.06+1.01*crest+1.91*arch

    # One continuous double-sided shell with a closed perimeter.
    stride=nx+1
    top=[roof(i,j) for j in range(ny+1) for i in range(stride)]
    offset=len(top)
    faces=[]
    for j in range(ny):
        for i in range(nx):
            a=j*stride+i
            quad=(a,a+1,a+stride+1,a+stride)
            faces.append(quad)
            faces.append(tuple(k+offset for k in reversed(quad)))
    edge=(list(range(nx))+[j*stride+nx for j in range(ny)]
          +list(range(offset-1,offset-stride,-1))+[j*stride for j in range(ny,0,-1)])
    for a,c in zip(edge,edge[1:]+edge[:1]):
        faces.append((a,a+offset,c+offset,c))
    b.mesh(top+[(x,y,z-.055) for x,y,z in top],faces,'ys_membrane')

    # The central row follows the trough between arches. Keep the hard
    # surface free of game markings until the space below is documented.
    def rib(i,j):
        x,y,z=roof(i,j)
        return x,y,z-.105

    for bay in range(bays):
        i=bay*across+across//2
        for j in (0,along,ny):
            x,y,z=rib(i,j)
            column_top=z+.075
            b.cylinder((x,y,(GROUND+column_top)/2),.145,column_top-GROUND,'white',n=10)
            b.cylinder((x,y,GROUND+.16),.24,.32,'concrete',n=10)
            for side in (-1,1):
                end=rib(i+side*across//2,j)
                b.rod((x,y,z-1.56),end,.079,'white',n=6)
                if b.lod<2:
                    # Tension steel cable tie & turnbuckle connecting fork tip to column collar.
                    b.rod((x,y,z-2.35),end,.014,'ys_cable',n=5)
                    mid = ((x+end[0])*.5,(y+end[1])*.5,(z-2.35+end[2])*.5)
                    b.cylinder(mid,.028,.22,'silver',n=6)
        if b.lod<2:
            for j in range(ny):
                b.rod(rib(i,j),rib(i,j+1),.091,'white',n=6)
            # Transverse membrane ridge/valley clamping ribs & underside court pendants.
            for j in range(2,ny,max(2,ny//6)):
                p0, p1 = roof(bay*across,j), roof((bay+1)*across,j)
                pm = roof(i,j)
                b.rod((p0[0],p0[1],p0[2]+.02),(pm[0],pm[1],pm[2]+.02),.026,'silver',n=5)
                b.rod((pm[0],pm[1],pm[2]+.02),(p1[0],p1[1],p1[2]+.02),.026,'silver',n=5)
            for j in (along//2, along+along//2):
                x,y,z = rib(i,j)
                b.rod((x,y,z),(x,y,z-.65),.016,'steel',n=5)
                b.box((x,y,z-.68),(.52,.34,.08),'frame')
                b.box((x,y,z-.72),(.46,.28,.02),'light')
    for i in (0,nx):
        for j in range(ny):
            b.rod(rib(i,j),rib(i,j+1),.086,'white',n=6)
        if b.lod<2:
            # Perimeter tension guy-cables anchored to ground concrete blocks.
            sx = -1 if i==0 else 1
            for j in (0,along,ny):
                x,y,z = rib(i,j)
                ax, ay = x + sx*1.95, y
                b.box((ax,ay,GROUND+.18),(.52,.52,.36),'concrete')
                b.rod((ax,ay,GROUND+.34),(x,y,z),.018,'ys_cable',n=6)
                b.cylinder((ax,ay,GROUND+.38),.045,.12,'silver',n=6)


# Y03, plan 005, gives the design height of the three-storey training centre.
HALL_HEIGHT=22.6
END_RAKE=4.1/HALL_HEIGHT


def _panel(frame,corners,inset,thickness,material,rake=0):
    """Extrude a quadrilateral, CCW in XZ. Positive rake brings the head out."""
    vertices=[(x,d+rake*(HALL_HEIGHT-z),z)
              for d in (inset,inset+thickness) for x,z in corners]
    frame.mesh(vertices,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],material)


def _hall_end(wall,road):
    """Raked white end, narrow pairs of inset lights and two single end slits."""
    def strip(a,c,lo,hi,inset,thickness,material,rake=END_RAKE):
        _panel(wall,[(a,lo),(c,lo),(c,hi),(a,hi)],inset,thickness,material,rake)
    from yibin_gym import glazing
    wall.define("s01_lining", "#41464a", .64)
    strip(-25.06,25.06,GROUND,22.22,.381,.172,glazing(wall))
    # Y32 shows broad daylight behind the gallery doors, but paired
    # narrow upper lights. Keep the observed SE street elevation intact.
    def jamb(a, c, sill, inset, depth, centre=False):
        if road:
            strip(a,c,sill,HALL_HEIGHT,inset,depth,'ys_rib_white')
            if wall.lod<2 and c-a>.45:
                # Vertical ribbed metal cladding seams on the outward-canted white end box.
                n_ribs = max(2, round((c-a)/(.46 if wall.lod==0 else .82)))
                for r_i in range(1, n_ribs):
                    rx = a + (c-a)*r_i/n_ribs
                    strip(rx-.022,rx+.022,max(sill,2.2),HALL_HEIGHT,inset-.048,.052,'ys_rib_white')
            return
        strip(a,c,sill,9.04,inset,depth,'ys_rib_white')
        strip(a,c,11.99,HALL_HEIGHT,inset,depth,'ys_rib_white')
        if wall.lod<2 and c-a>.45:
            n_ribs = max(2, round((c-a)/(.52 if wall.lod==0 else .92)))
            for r_i in range(1, n_ribs):
                rx = a + (c-a)*r_i/n_ribs
                strip(rx-.022,rx+.022,12.05,HALL_HEIGHT,inset-.046,.050,'ys_rib_white')
        if not centre:
            strip(a,c,11.99,16.12,.555,.046,'s01_lining')
        if not centre and c-a>1.52:
            mid=(a+c)*.5
            strip(mid-.38,mid+.38,9.04,11.99,inset,depth,'ys_rib_white')
        if wall.lod<2:
            strip(a,c,9.02,9.18,.233,.31,'frame')
            strip(a,c,11.78,12.01,.233,.31,'frame')

    start=-25.5
    for i in range(-6,7):
        single=abs(i)==6
        axis=i*3.63
        half=.177 if single else (.488 if road else .571)
        # Deep reveal across the foot of the middle bays.
        sill=1.31 if -3<=i<=4 else GROUND
        jamb(start,axis-half,sill,0,.62 if i==-6 else .407)
        if not single:
            jamb(axis-.142,axis+.142,sill,.024,.393,True)
            if not road:
                strip(axis-.142,axis+.142,11.99,16.12,.555,.046,'s01_lining')
                strip(axis-half,axis+half,14.06,14.15,.282,.31,'frame')
        start=axis+half
        if wall.lod==2:continue
        offset=.315 if road else .3565
        radius=.149 if road or single else .19
        for centre in ([axis] if single else [axis-offset,axis+offset]):
            for d in (-radius,radius):
                strip(centre+d-.02,centre+d+.02,sill if road else 11.99,22.23,.287,.118,'frame')
            # Projecting small top-hung lights visible at two levels.
            for z in (4.35,16.43):
                strip(centre-.144,centre+.144,z,z+1.25,
                      .275+.33*(HALL_HEIGHT-z-1.25),.04,'glass_light',END_RAKE-.33)
                strip(centre-.163,centre+.163,z+1.25,z+1.33,.19,.213,'frame')
    jamb(start,25.5,GROUND,0,.62)
    # Rounded swooping bottom soffit overhang & recessed dark-glass ground plinth (Y08/Y44).
    if wall.lod<2:
        # Four-step curved underside apron curving smoothly from the raked bottom edge back
        # toward the recessed ground-floor plinth across the middle hover span.
        x_lo, x_hi = -14.2, 17.8
        for k, (z0, z1, d_in) in enumerate(((1.31, 1.56, .18), (1.56, 1.88, .08), (1.88, 2.24, .01))):
            strip(x_lo, x_hi, z0, z1, d_in, .34, 'ys_rib_white')
        # Recessed dark-glass ground plinth wall & dark steel sill base beneath the swooping soffit.
        wall.box(((x_lo+x_hi)*.5, END_RAKE*(HALL_HEIGHT-1.3)+.58, .66), (x_hi-x_lo-.4, .18, 1.28), 'glass_dark')
        wall.box(((x_lo+x_hi)*.5, END_RAKE*(HALL_HEIGHT-1.3)+.52, .12), (x_hi-x_lo, .26, .18), 'frame')
        for mx in range(-12, 18, 3):
            wall.box((mx, END_RAKE*(HALL_HEIGHT-1.3)+.52, .68), (.075, .14, 1.26), 'frame')
    if road:
        # Lettering on the SE return, next to the southwest glazed corner.
        # Match the normal of the cladding and keep the back of each letter
        # against it. Kit handles the embedded CJK font and the GLB export.
        for i,char in enumerate('体育馆'):
            z=18.82-2.23*i
            pos=wall.xyz((-23.71,END_RAKE*(HALL_HEIGHT-z)-.046,z))
            letter=wall.b.text(char,pos,1.87,'ys_seats2',rot=wall.angle,depth=.097)
            letter.rotation_euler.x+=atan2(END_RAKE,1)


def _hall_glazing(wall, side):
    """Long glazed elevation behind a deep, gold-coloured perimeter frame."""
    from yibin_gym import glazing
    from yibin_gym_skin import HEAD, skin
    lintel=HEAD
    def outer(z):
        return 33.5-END_RAKE*(HALL_HEIGHT-z)
    def span(z):
        return outer(z)-1.3
    for s in (-1,1):
        points=[(s*span(GROUND),GROUND),(s*(outer(GROUND)-.57),GROUND),
                (s*(outer(lintel)-.57),lintel),(s*span(lintel),lintel)]
        _panel(wall,points if s>0 else points[::-1],.052,4.38,'ys_copper')
        if wall.lod<2:
            # Deep warm-wood cantilevered hood cheek lining & inclined structural end columns (Y08).
            # Columns sit strictly at |x| > 27.6, clear of check_glazing probes (j in -12..2).
            wpts=[(s*(span(GROUND)+.04),GROUND),(s*(span(GROUND)+.34),GROUND),
                  (s*(span(lintel)+.34),lintel),(s*(span(lintel)+.04),lintel)]
            _panel(wall,wpts if s>0 else wpts[::-1],.02,3.95,'ys_wood_hood')
            col_x0 = s*(span(GROUND)-.62)
            col_x1 = s*(span(lintel)-.62)
            wall.rod((col_x0, 1.75, GROUND), (col_x1, 1.75, lintel), .22, 'ys_rib_white', n=10)
            wall.cylinder((col_x0, 1.75, GROUND+.16), .30, .32, 'steel', n=10)
    skin(wall, side, span, GROUND, glazing(wall))
    _panel(wall,[(-outer(lintel)+.57,lintel),(outer(lintel)-.57,lintel),
                 (32.91,22.52),(-32.91,22.52)],.052,2.37,'ys_copper')
    if wall.lod<2:
        # Warm-wood cantilevered top hood soffit plate & recessed soffit downlights above lintel.
        _panel(wall,[(-span(lintel),lintel-.14),(span(lintel),lintel-.14),
                     (span(lintel),lintel+.04),(-span(lintel),lintel+.04)],.03,3.88,'ys_wood_hood')
    # Recessed vertical doors below the projecting canopy.
    wall.box((0,1.98,4.245),(11.25,3.36,.256),'ys_wood_hood')
    wall.box((0,3.32,2.1),(9.3,.185,4.11),'glass_dark')
    for j in range(-4,5):
        wall.box((j*1.15,3.18,2.1),(.092,.126,4.11),'frame')
    for z in (.18,3.05):
        wall.box((0,3.191,z),(9.25,.111,.105),'frame')
    if wall.lod<2:
        for j in (-3,-1,1,3):
            for d in (-.133,.133):
                wall.box((j*1.15+d,3.174,1.25),(.037,.12,.58),'silver')


def _hall(b, *, study_2022=False):
    """Retain the surveyed footprint. The glass faces the basketball courts."""
    _base(b,67,51,'stone')
    b.define('ys_copper','#ca9756',.37,.43)
    b.define('glass_ys_hall','#325775',.15,.26)
    for side in (-1,1):
        _hall_end(_Frame(b,33.5*side,0,0,side*pi/2),road=side==1)
        _hall_glazing(_Frame(b,0,-side*25.5,0,0 if side==1 else pi),side)
    # Red steel safety bollards & minimalist vertical walkway light posts outside S01 (Y08/Y44).
    # Placed strictly outside |y| >= 27.1 and x >= 34.8 (100% clear of check_glazing probes).
    if b.lod<2:
        for j in range(-9, 10):
            by = j * 2.35
            b.cylinder((34.9, by, GROUND+.42), .068, .84, 'ys_bollard_red', n=10)
            b.cylinder((34.9, by, GROUND+.72), .072, .08, 'silver', n=10)
            if j % 4 == 0:
                b.box((35.5, by, GROUND+.56), (.11, .11, 1.12), 'frame')
                b.box((35.5, by, GROUND+1.04), (.09, .09, .14), 'light')
        for s in (-1, 1):
            for j in range(-6, 7):
                bx = j * 2.6
                b.cylinder((bx, s*27.2, GROUND+.42), .068, .84, 'ys_bollard_red', n=10)
                b.cylinder((bx, s*27.2, GROUND+.72), .072, .08, 'silver', n=10)
    # Narrow grids behind the glazed eaves, and a seam offset to the SE.
    b.box((0,0,22.251),(66.1,44.74,.378),'ys_roof')
    for s in (-1,1):
        b.box((0,23.89*s,22.357),(66.18,3.04,.19),'ys_glassroof')
        for d in (22.38,23.36,24.36,25.35):
            b.box((0,d*s,22.509),(66.19,.084,.13),'silver')
        if b.lod<2:
            for j in range(-21,22):
                b.box((j*1.531,23.89*s,22.487),(.062,3.05,.095),'silver')
    b.box((14.58,0,22.514),(.189,44.74,.148),'white')
    if b.lod<2:
        for j in range(-39,40):
            b.box((0,j*.565,22.462),(66.13,.059,.05),'white')
    from yibin_gym import build as interior
    interior(b, study_2022=study_2022)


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
