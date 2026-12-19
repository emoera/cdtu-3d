"""Yibin University's west precinct, outside CDTU.

The local U axis follows the long sides of OSM 1204664876. Dimensions and
sources are listed in docs/yibin/outskirts.md. All geometry is in metres.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from yibin_precinct import COURTS, GABLES, _inside, _local, _side
from yibin_precinct_edge import _clump

ANGLE=-.736
ORIGIN=(-872.41,-1185.20)
FRAME=_local(*ORIGIN,ANGLE)
FIELDS=(1204664872,1204664875,1204664876)
HIPS=(1204664861,1204664863,1204664864,1204664867,1204664870)


def _site(x,y):
    u,v=x-ORIGIN[0],y-ORIGIN[1]
    return u*cos(ANGLE)+v*sin(ANGLE),v*cos(ANGLE)-u*sin(ANGLE)


def palette(b):
    for key,color in {
        'oval':'#8c4737','lanes':'#a0513d','edge':'#663e30','brick':'#975d49',
        'turf':'#366138','lime':'#537c39','moss':'#415e2e','dark':'#333b2f',
        'blue':'#557478','vermilion':'#824630','stripe':'#e1dcc3',
        'ceramic':'#eeebe2','slate':'#2e3540','tiles':'#373f4b',
        'return':'#514f49','render':'#e2ddd1','metal':'#66665e',
        'membrane':'#777668','stain':'#8a8477','porch':'#928a78',
        'green':'#374b30','patch':'#4e6136','pond':'#263a40',
    }.items():
        m=b.define('lg_'+key,color,.41 if key=='pond' else .81)
        if b.lod==2 or key in ('pond','metal','stripe','return','dark'):continue
        from lookdev import Graph
        g=Graph(m.node_tree)
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:continue
        geo=g.node('NewGeometry',-1510,195,'校外场地米制纹理').outputs['Position']
        aging=g.noise(geo,.094,3.9,-1210,257,'面层老化')
        grain=g.noise(geo,1.36,3.2,-1210,-65,'表面色差')
        coarse=g.remap(aging,.27,.71,.51,1.3,-882,220)
        fine=g.remap(grain,.32,.72,.68,1.16,-882,-61)
        tone=g.op('MULTIPLY',coarse,fine,-663,192)
        g.set(p.inputs['Base Color'],g.mix(m.diffuse_color,tone,.82,-431,235,'MULTIPLY'))
        g.set(p.inputs['Normal'],g.bump(grain,.33,.014,-394,-71))


class Yard:
    def __init__(self,b,grade):
        self.b=b
        self.grade=grade

    def p(self,u,v,h):
        x,y,_=FRAME(u,v,0)
        return x,y,self.grade(y)+h

    def box(self,u,v,h,w,d,t,mat,a=0):
        self.b.box(self.p(u,v,h),(w,d,t),'lg_'+mat,ANGLE+a)

    def quad(self,u,v,h,w,d,mat):
        self.b.face([self.p(u+sx*w/2,v+sy*d/2,h) for sx,sy in
                     ((-1,-1),(1,-1),(1,1),(-1,1))],'lg_'+mat)

    def curve(self,pts,h,w,mat):
        # Mitred planar bands at a fixed height above the actual local grade.
        old=None
        for i,(u,v) in enumerate(pts):
            lo=pts[max(0,i-1)]
            hi=pts[min(len(pts)-1,i+1)]
            a=atan2(hi[1]-lo[1],hi[0]-lo[0])
            row=[self.p(u-s*sin(a),v+s*cos(a),h) for s in (-w/2,w/2)]
            if old:self.b.face([old[0],row[0],row[1],old[1]],'lg_'+mat)
            old=row

    def circle(self,u,v,r,h,w,mat,n=30):
        self.curve([(u+r*cos(i*tau/n),v+r*sin(i*tau/n))for i in range(n+1)],h,w,mat)


def _oval(y):
    # Keep all lane lines inside the supplied 23-corner sports polygon.
    # The fitted axis is 1.9 m north of the frame origin in local V.
    def loop(r):
        return [(s*(42.2+r*cos(t*pi/32)),1.9+s*r*sin(t*pi/32))
                for s in (1,-1) for t in range(-16,17)]
    for j,r in enumerate((35.94,37.16,38.38,39.6,40.82,42.04,43.26)):
        pts=loop(r)
        pts.append(pts[0])
        if j==0:y.curve(pts,.062,.46,'edge')
        if y.b.lod<2 or j in (0,6):y.curve(pts,.076,.105 if j not in (0,6) else .163,'stripe')
    for u in (-42.2,42.2):
        for sign in (-1,1):
            y.quad(u,1.9+39.6*sign,.084,.158,7.32,'stripe')
    # Alternating mowing direction and a worn patch near each goal.
    for i in range(16):
        y.quad(-52.5+3.28125+i*6.5625,1.9,.094,6.5625,66.7,'lime' if i%2 else 'turf')
    y.quad(0,1.9,.102,.183,64.,'stripe')
    y.circle(0,1.9,9.15,.106,.182,'stripe')
    for side in (-1,1):
        y.quad(0,1.9+32*side,.104,100.,.19,'stripe')
        y.quad(50*side,1.9,.104,.19,64.,'stripe')
        y.quad(47.28*side,1.9,.10,3.87,9.,'moss')
        for w,d in ((16.5,40.32),(5.5,18.32)):
            y.quad((50-w)*side,1.9,.109,.18,d,'stripe')
            for j in (-1,1):
                y.quad((50-w*.5)*side,1.9+j*d/2,.109,w,.18,'stripe')
        y.box(51*side,1.9,2.54,.16,7.48,.16,'stripe')
        for k in (-1,1):
            y.box(51*side,1.9+k*3.66,1.32,.16,.16,2.44,'stripe')
    # Stepped spectator banks on the southwest side, with stair gaps.
    for u in (-35.,-8.,19.):
        for j in range(7):
            y.box(u,-47.6-j*1.44,.19+.18*j,24.67,1.51,.64+.36*j,'render' if j%3 else 'stain')
        y.box(u,-57.47,1.57,24.72,.54,3.21,'porch')
        if y.b.lod!=2:
            for j in range(13):
                y.box(u+13.36,-47.6-j*.72,.16+j*.09,1.97,.75,.56+j*.18,'stain')
    if y.b.lod==2:return
    # Stadium luminaires and the three ground-side flag poles in the photo.
    for u in (-66,0,66):
        for v in (-59.,98.):
            y.b.cylinder(y.p(u,v,9.5),.24,19.,'lg_metal',6,.13)
            y.box(u,v,19.,3.27,.42,1.47,'return')
            for k in (-1,0,1):
                y.box(u+k,v+(.26 if v<0 else -.26),19.,.9,.27,1.14,'render')
    for u in (40,44,48):
        y.b.cylinder(y.p(u,-50,5.3),.111,10.6,'lg_metal',5,.067)


def _courts(y):
    for i in range(3):
        x=-7.66+33.12*i
        for v in (60.61,80.15):
            y.quad(x,v,.058,30.6,17.28,'blue')
            for side in (-1,1):
                y.quad(x+11.1*side,v,.067,5.8,4.96,'brick')
                y.quad(x+14.*side,v,.074,.15,15.,'stripe')
                y.quad(x,v+7.5*side,.074,28.,.15,'stripe')
                if y.b.lod!=2:
                    y.box(x+15.*side,v,1.61,.2,.22,3.24,'return')
                    y.box(x+13.49*side,v,3.44,.14,1.83,1.22,'render')
            y.quad(x,v,.073,.15,15.,'stripe')
            if y.b.lod!=2:y.circle(x,v,1.81,.075,.15,'stripe',14)
    for j in range(3):
        x=-102.18
        t=-38+j*23.04
        y.quad(x,t,.058,12.1,20.7,'turf')
        for s in (-1,1):
            y.quad(x+s*4.5,t,.068,.145,18.,'stripe')
            y.quad(x,t+s*9,.068,9.,.145,'stripe')
        y.box(x,t,2.,10.3,.086,.86,'dark')
        for side in (-1,1):y.box(x+side*5,t,1.29,.13,.13,2.62,'render')
    if y.b.lod!=2:
        for x0,v0,length,angle in ((-24.,49.,100.,0),(-24.,91.9,100.,0),(-113.,-49.,70.,pi*.5)):
            n=round(length/5.)
            for j in range(n+1):
                y.box(x0+j*5*cos(angle),v0+j*5*sin(angle),2.29,.12,.12,4.61,'green')
            y.box(x0+.5*length*cos(angle),v0+.5*length*sin(angle),4.55,length,.14,.14,'green',angle)


def field(b,grade,ident,outline):
    mat={1204664876:'lg_oval',1204664875:'lg_vermilion',1204664872:'lg_brick'}[ident]
    b.face([(x,y,grade(y)+.033) for x,y in outline],mat)
    if ident==1204664876:
        y=Yard(b,grade)
        _oval(y)
        _courts(y)


def _hip(b,center,a,z,w,d):
    """Dark metal-tile hip roof with a raised short ridge and shadow fascia."""
    if w<d:w,d,a=d,w,a+pi/2
    p=_local(*center,a)
    l,r=.5*w+.62,.5*d+.62
    top=z+min(4.78,.376*r)
    ridge=max(1.6,l-.63*r)
    b.box(p(0,0,z-.36),(2*l,2*r,.88),'lg_ceramic',a)
    for sign in (-1,1):
        q0=p(-l,r*sign,z)
        q1=p(l,r*sign,z)
        b.face([q0,q1,p(ridge,0,top),p(-ridge,0,top)][::-sign],'lg_slate')
        b.face([p(l*sign,-r,z),p(l*sign,r,z),p(ridge*sign,0,top)][::sign],'lg_tiles')
        if b.lod!=2:
            b.box(p(0,sign*(r-.33),z-1.24),(2*l-.79,.39,1.23),'lg_dark',a)
            for s in (-1,1):
                b.rod(p(s*l,sign*r,z+.084),p(s*ridge,0,top+.084),.139,'lg_metal',4)
    b.box(p(0,0,top+.09),(2*ridge+.38,.24,.19),'lg_metal',a)


def west_wing(b,ident,g,roof,base,bottom):
    """Original west-block perimeters, with internal courts visible from above."""
    storeys=4 if ident in (1204664861,1204664864) else 3
    h=base+storeys*3.68
    court=ident in (1204664861,1204664867)
    rng=Random(ident)
    if not court:
        for tri in roof:
            b.face([(*xy,h) for xy in tri],'lg_return')
    if court:
        # Rectangular inner void, with separate inner corners for the stepped wing.
        c=FRAME(-89,-196,0)
        inner=[(c[0]+.47*(x-c[0]),c[1]+.47*(y-c[1])) for x,y in g]
        if ident==1204664867:
            j=min(range(len(g)),key=lambda i:hypot(_site(*g[i])[0]-20,_site(*g[i])[1]+164))
            g=g[j:]+g[:j]
            inner=[FRAME(u,v,0)[:2] for u,v in ((26,-143),(29,-147),(61,-147),(64,-103),
                                               (67,-100),(64,-99),(27,-101),(26,-133))]
    for i,q in enumerate(g):
        s=g[(i+1)%len(g)]
        def wall(u,v):
            a=atan2(v[1]-u[1],v[0]-u[0])
            length=hypot(v[0]-u[0],v[1]-u[1])
            b.face([(*u,bottom),(*v,bottom),(*v,h),(*u,h)],'lg_render')
            _side(b,((u[0]+v[0])/2,(u[1]+v[1])/2),a,length,base,h,storeys,
                  'lg_render',rng,'brick',length>31)
            if length>5:
                b.box(((u[0]+v[0])/2,(u[1]+v[1])/2,h-.72),
                      (length,.86,.68),'lg_ceramic',a)
        wall(q,s)
        if court:
            v=inner[(i+1)%len(g)]
            u=inner[i]
            wall(v,u)
            b.face([(*j,h) for j in (q,s,v,u)],'lg_return')
    shapes={
        1204664861:((-90,-165,61,17),(-90,-225,61,17),(-114,-195,15,45),(-67,-195,15,45)),
        1204664863:((-92,-90,50,28),(-107,-118,22,26)),
        1204664864:((-42,-113,43,50),),
        1204664867:((48,-90,87,19),(53,-160,65,19),(18,-126,19,55),(74,-126,19,50)),
        1204664870:((170,-95,66,23),(170,-148,66,25),(190,-121,25,30)),
    }
    for u,v,w,d in shapes[ident]:
        _hip(b,FRAME(u,v,h)[:2],ANGLE,h+.19,w,d)


def roof_detail(b,ident,g,h):
    """Inferred stair heads, screened services, drains and roof walkways."""
    if ident in GABLES:return
    if not (1204664856<=ident<=1204664871 or 1280201957<=ident<=1280204328):return
    pairs=list(zip(g,g[1:]+g[:1]))
    lengths=[hypot(c[0]-q[0],c[1]-q[1]) for q,c in pairs]
    first=lengths.index(max(lengths))
    if ident==1280201960:
        # Five darker transverse seams are visible on the pale shed. Follow
        # the two slopes of yibin_precinct._pitched, including its eaves.
        (x,y),(s,t)=pairs[first]
        a=atan2(t-y,s-x)
        p=_local((x+s)/2,(y+t)/2,a)
        mid=max((v-y)*cos(a)-(u-x)*sin(a) for u,v in g)/2
        for side in (-1,1):
            for j in range(-2,3):
                c=j*lengths[first]/6
                b.face([p(c+dx,mid+side*(mid+.73)*f,h+1.05*(1-f)+.038)
                        for dx,f in ((-1.,0),(1.,0),(1.,1),(-1.,1))][::side],'lg_stain')
        return
    rng=Random(ident+931)
    zones=[]
    for i,((x,y),(s,t)) in enumerate(pairs):
        l=lengths[i]
        if l<18:continue
        a=atan2(t-y,s-x)
        p=_local((x+s)/2,(y+t)/2,a)
        # Existing pitched outer wings are on the even-numbered sides.
        if ident in COURTS and i%2==0:continue
        if ident not in COURTS and i==first:
            zones.extend(p(u,7,h)[:2] for u in (-.21*l,.21*l))
        if b.lod!=2:
            b.box(p(0,1.17,h+.045),(l*.87,1.84,.076),'lg_return',a)
            b.box(p(0,1.51,h+.148),(l*.83,.23,.224),'lg_metal',a)
        if i==first and ident not in COURTS:continue
        if ident==1280201974:continue
        for j,u in enumerate((-.16*l,.18*l) if l>43 else (0,)):
            v=7.36 if ident not in COURTS else 5.24
            loc=p(u,v,h)
            if any(hypot(loc[0]-q,loc[1]-r)<15 for q,r in zones):continue
            if not all(_inside(g,p(u+dx,v+dy,h))for dx in (-6,0,6) for dy in (-4.,4.)):continue
            zones.append(loc[:2])
            b.box(p(u,v,h+.13),(11.52,7.34,.24),'lg_membrane',a)
            if (j+i+ident)%3==1:
                b.box(p(u,v,h+1.45),(8.17,5.4,2.84),'lg_render',a)
                b.box(p(u,v,h+2.94),(8.74,5.89,.22),'lg_stain',a)
                b.box(p(u,v-2.74,h+1.45),(6.33,.26,1.94),'lg_return',a)
            elif (j+i+ident)%3==2:
                b.box(p(u,v,h+.37),(10.36,6.24,.45),'precinct_pane0',a)
                if b.lod!=2:
                    for k in range(5):
                        b.box(p(u+(k-2)*2.54,v,h+.631),(.14,6.21,.116),'lg_metal',a)
            elif b.lod!=2:
                for j in range(rng.choice((2,3))):
                    v0=u-3.41+j*3.39
                    b.box(p(v0,v,h+1.03),(3.04,4.13,1.61),'lg_stain',a)
                    b.cylinder(p(v0,v,h+1.89),1.06,.20,'lg_return',7)
                b.box(p(u,v+2.53,h+.71),(10.61,1.1,1.04),'lg_metal',a)


def _forecourt(y):
    # The newspaper's entrance view has axial planting and an elliptical
    # water basin between the light-coloured gateway and academic wings.
    y.quad(60,-202,.023,213,69,'porch')
    y.quad(218,-202,.025,84,74,'stain')
    y.quad(160,-202,.034,52,46,'render')
    for i in range(3):
        for side in (-1,1):
            y.quad(-13+i*31,-201+side*17,.041,25,15.1,'patch')
            y.quad(-13+i*31,-201+side*17,.051,22,12.,'green')
    for i in range(36):
        def pt(j,r,h):
            a=tau*j/36
            return y.p(124+12*r*cos(a),-201+27*r*sin(a),h)
        y.b.face([pt(i,0,.109),pt(i,1,.109),pt(i+1,1,.109)],'lg_pond')
        y.b.face([pt(i,1,.134),pt(i,1.073,.134),pt(i+1,1.073,.134),pt(i+1,1,.134)],'lg_metal')
    for i in range(5):
        y.box(202+i*2.31,-201,.36-i*.061,2.31,46,.73-i*.122,'render')
    if y.b.lod==2:return
    # Three apertures, each with a complete arc and soffit.
    for v,r,h,H in ((-201.,4.63,3.89,11.),(-213.,2.56,3.19,8.5),(-189.,2.56,3.19,8.5)):
        for i in range(14):
            def arc(j,side,top=False):
                t=j*pi/14
                return y.p(181+side*2.53,v+r*cos(t),H if top else h+r*sin(t))
            for side in (-1,1):
                y.b.face([arc(i,side),arc(i+1,side),arc(i+1,side,True),arc(i,side,True)][::-side],'lg_render')
            y.b.face([arc(i,-1),arc(i+1,-1),arc(i+1,1),arc(i,1)],'lg_return')
        y.box(181,v,H+.18,5.68,2*r+2.8,.38,'ceramic')
        y.box(181,v,H+.82,5.12,2*r+2.1,.86,'ceramic')
        y.box(181,v,H+1.34,5.48,2*r+2.5,.24,'ceramic')
        for side in (-1,1):
            y.box(181,v+side*(r+1.2),H*.5,5.06,2.4,H,'render')
    for sign in (-1,1):
        y.box(181,-201+sign*8,4.18,5.06,2.67,8.36,'render')
        y.box(181,-201+sign*23,2.1,4,12.,4.2,'render')
        y.box(181,-201+sign*23,4.35,4.45,12.5,.34,'ceramic')
        for j in range(6):
            y.box(181,-201+sign*(18.32+j*2),2.06,4.05,1.1,3.02,'dark')


def grounds(b,grade,ground,exclude,trees):
    y=Yard(b,grade)
    _forecourt(y)
    for sign in (-1,1):
        y.quad(4,129.4+sign*4.6,.041,212,2.64,'green')
    for path in (((-121,-56),(-56,-54),(-40,-45)),((0,-66),(0,-45)),
                 ((84,4),(106,3),(121,4)),((-120,29),(-79,28)),
                 ((49,101),(48,121)),((-39,-177),(-6,-177),(85,-177))):
        y.curve(path,.071,4.07,'porch')
    if b.lod==2:return
    rng=Random(1204664876)
    # Copy no new assets. Use the street-tree seed bank and read the real
    # terrain at each root instead of relying on the athletic court height.
    rows=((-105,105,103,103),(-106,131,207,129),(-90,154,212,149),
          (-113,-59,-116,87),(110,-50,111,95),(215,-154,215,63),
          (228,-125,229,56),(246,-103,246,98),
          (5,-246,146,-246),(8,-186,73,-185),(110,-54,211,-54),
          (-131,-226,-131,-80),(-3,-258,181,-259),
          (-116,-57,115,-56),(30,-74,206,-74))
    for u,v,s,t in rows:
        count=max(1,round(hypot(s-u,t-v)/9.2))
        for j in range(count):
            f=(j+rng.uniform(.36,.7))/count
            X=u+(s-u)*f+rng.uniform(-.91,.91)
            Y=v+(t-v)*f+rng.uniform(-1.2,1.2)
            x,c,_=y.p(X,Y,0)
            if -114<X<90 and -62<Y<97:continue
            if abs(Y+200)<31 and -48<X<253:continue
            if exclude(x,c) or any(hypot(x-a,c-d)<5.8 for a,d in trees):continue
            if j%3==1 or rng.random()<.55:trees.append((x,c))
            for offset in (-1.8,1.2):
                _clump(b,rng,x+offset,c,ground,rng.uniform(1.27,2.88),rng.uniform(.82,1.96))
