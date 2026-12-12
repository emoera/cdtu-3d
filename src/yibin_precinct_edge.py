"""Offsite planting, low campus edge and work-yard transitions in Yibin.

No extra buildings. Coordinates in metres are estimates between the OSM
street axes and the inferred courtyard entrances in yibin_precinct.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from yibin_precinct import _local, _paved, _strip, _too_close


def _cover():
    """Update the ground colour classes, preserving the terrain and canopy.

    The 2021 built/bare composite predates campus completion. Tone down
    its orange soil on the planted and cultivated southern apron. Feather
    into the unaltered land cover well clear of CDTU's outline.
    """
    import bpy
    import numpy as np
    terrain=bpy.data.objects.get('宜宾 · 远山与地形 GLO-30')
    if not terrain:return
    m=terrain.data
    a=m.color_attributes.get('YB_cover')
    if a is None or a.domain!='POINT':return
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    x,y,z=p.T
    def fade(d):
        k=np.clip(d,0.,1.)
        return k*k*(3.-2.*k)
    w=fade((-401-y)/93)*fade((y+1710)/85)*fade((215-x)/111)*fade((x+1540)/125)
    w*=fade((31-z)/22)
    idx=np.where(w>0)[0]
    x,y,w=x[idx],y[idx],w[idx]
    color=np.empty((len(m.vertices),4),'f')
    a.data.foreach_get('color',color.ravel())
    old=color[idx,1]
    # Separate cultivated patches from the harder institutional apron.
    field=np.sin(.071*x-.06*y)*np.sin(.037*x+.043*y)
    patch=.56*field+.21*np.cos(.17*x+.094*y)+.23*np.sin(.21*y-.24*x)
    planted=.193+.137*patch+.075*old
    color[idx,1]=old*(1-w)+np.minimum(old,planted)*w
    # Retain existing forest chemistry. Feather in small shrub masses only
    # on the mixed open slope between the two universities.
    middle=fade((x+565)/130)*fade((115-x)/45)*fade((y-x+639)/80)
    cover=.15+np.clip(patch+.115,0.,1.)*.39
    color[idx,0]=np.maximum(color[idx,0],cover*w*middle)
    a.data.foreach_set('color',color.ravel())
    m.update()
    terrain['southern apron']='2021 land cover softened in estimated developed yards · docs/yibin/outskirts.md'


def palette(b):
    colors={
        'channel':'#2a4038', 'walls':'#837b6b','kerb':'#827c6c','sand':'#918675',
        'cedar':'#273320','privet':'#354327','rust':'#443922','ash':'#323427',
        'creek':'#49573b','lichen':'#696547','soil':'#4b4336','deck':'#77715f',
        'pad':'#7c7764','slab':'#a19980','stack':'#b0a38a','awning':'#56666a',
        'fill':'#685c44','pale':'#acaba3','paver':'#6a6b61',
    }
    for key,hex_ in colors.items():
        m=b.define('fringe_'+key,hex_,.35 if key=='channel' else .86)
        foliage=key in ('cedar','privet','rust','creek')
        if b.lod==2 or not foliage and key not in ('channel','pad','slab','stack','soil','deck','fill','paver'):continue
        from lookdev import Graph
        g=Graph(m.node_tree)
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:continue
        geo=g.node('NewGeometry',-1450,200,'场地世界坐标').outputs['Position']
        noise=g.noise(geo,1.61 if foliage else .09,4.1,-1210,220,'叶团疏密' if foliage else '场地排水与褪色')
        grain=g.noise(geo,7.2 if foliage else 1.41,3.5,-1210,-83,'表面粗糙度')
        k=g.remap(noise,.27,.72,.14 if foliage else .54,1.57 if foliage else 1.28,-913,257)
        l=g.remap(grain,.29,.74,.68,1.12,-913,10)
        v=g.op('MULTIPLY',k,l,-677,257)
        g.set(p.inputs['Base Color'],g.mix(m.diffuse_color,v,.89,-427,230,'MULTIPLY'))
        g.set(p.inputs['Normal'],g.bump(grain,.46,.018 if key=='channel' else .062,-353,-45))
        if foliage:p.inputs['Specular IOR Level'].default_value=.13
        if key=='channel':
            p.inputs['Specular IOR Level'].default_value=.15
            p.inputs['IOR'].default_value=1.333


# Approximate local footpath positions visible between the road and the
# fieldwork clearings. These are unsurveyed and carry no transport semantics.
TRAILS=(
    ((-548,-666),(-528,-637),(-504,-635),(-486,-650),(-465,-662),(-435,-665),
     (-420,-693),(-406,-740),(-383,-777),(-355,-786),(-332,-803),(-313,-819)),
    ((-503,-634),(-478,-603),(-455,-568),(-425,-557),(-397,-542),(-384,-512),
     (-360,-493),(-323,-489),(-291,-475),(-265,-432),(-238,-415)),
    ((-470,-657),(-464,-607),(-426,-584),(-399,-594),(-370,-621),(-324,-626)),
    ((-354,-780),(-335,-753),(-290,-738),(-270,-725),(-241,-716)),
    ((-301,-598),(-268,-598),(-225,-576),(-210,-561),(-188,-528),(-169,-494),
     (-170,-477),(-193,-439),(-201,-407)),
    ((-289,-869),(-272,-851),(-254,-859),(-230,-878)),
)

# OSM 1231080160 continues as 1231080159. These are the outer residential
# fronts only. The University Road carriageways are left untouched.
FRONTS=(((-714,-510),(-554.5,-666.1)),((-554.5,-666.1),(-300.6,-916)),
        ((-300.6,-916),(-359.5,-981.8)))


def _track(b,path,sample,rng):
    prior=None
    for (x,y),(u,v) in zip(path,path[1:]):
        angle=atan2(v-y,u-x)
        p=_local(x,y,angle)
        length=hypot(u-x,v-y)
        n=max(1,int(length/2.5))
        for j in range(n+1):
            if j==0 and prior:continue
            width=rng.uniform(.82,1.26)
            row=[]
            for offset in (-width-.87,-width,width,width+.87):
                tx,ty,_=p(j*length/n,offset,0)
                z=sample(tx,ty)+(-.14 if abs(offset)>width else .124)
                row.append((tx,ty,z))
            if prior:
                for k,m in enumerate(('creek','fill','lichen')):
                    b.face([prior[k],row[k],row[k+1],prior[k+1]],'fringe_'+m)
            prior=row


def _clump(b,rng,x,y,ground,size,height):
    """Two offset masses and broken terminal sprays on the sampled slope."""
    z=ground(x,y)
    seed=rng.uniform(0,tau)
    # Draw the six ground contacts first, keeping tree anchors deterministic
    # even when high-detail leaf growth changes in the future.
    ring=[]
    for i in range(6):
        t=seed+tau*i/6
        r=size*rng.uniform(.77,1.23)
        u,v=x+r*cos(t),y+r*sin(t)
        ring.append((u,v,ground(u,v)-rng.uniform(.092,.23)))
    mat=rng.choice(('fringe_cedar','fringe_privet','fringe_privet','fringe_creek','fringe_rust'))
    scatter=Random(int(seed*10**10))
    pts=list(ring)
    faces=[]
    for u,v,w in ring:
        r=scatter.uniform(.67,1.03)
        pts.append((x+(u-x)*r-(v-y)*.14,y+(v-y)*r+(u-x)*.14,
                    z+.32*(w-z)+scatter.uniform(.48,.88)*height))
    for i in range(6):
        j=(i+1)%6
        faces.append((i,j,6+j,6+i))
    # Two off-centre lobes separated by a saddle, so there is no common
    # apex. The shoulder follows the local fall of the ground.
    a=seed+pi/3
    for sign in (1,-1):
        r=sign*size*scatter.uniform(.20,.44)
        pts.append((x+r*cos(a),y+r*sin(a),z+height*scatter.uniform(.81,1.09)))
    faces.extend([(11,6,12),(6,7,12),(7,8,12),(8,9,13),(9,10,13),(10,11,13),
                  (11,12,13),(12,8,13)])
    # Folded shoots interrupt the silhouette on each side of the crown.
    for i in range(6):
        u,v,w=pts[6+i]
        t=seed+tau*i/6+scatter.uniform(-.34,.42)
        dx,dy=cos(t),sin(t)
        r=size*scatter.uniform(.13,.42)
        h=height*scatter.uniform(.16,.42)
        k=len(pts)
        pts.extend(((u-r*dy,v+r*dx,w-h*.21),(u+r*dy,v-r*dx,w-h*.14),
                    (u+r*dx,v+r*dy,w+h*.90),(u-r*dx,v-r*dy,w+h*.51)))
        faces.extend(((k,k+1,k+2),(k+1,k,k+3)))
    b.mesh(pts,faces,mat)


def _street(b,rng,ground,grade,exclude,trees):
    for segment in FRONTS:
        (x,y),(u,v)=segment
        length=hypot(u-x,v-y)
        angle=atan2(v-y,u-x)
        p=_local(x,y,angle)
        # Low plinths and dark open fence runs, allowing the service entries.
        for j in range(int(length/5.6)):
            s=(j+.5)*5.6
            if min(s,length-s)<14 or any(abs(s/length-f)<.038 for f in (.28,.71)):continue
            tx,ty,_=p(s,6.11,0)
            z=grade(ty)
            b.box((tx,ty,z+.26),(5.61,.54,.73),'fringe_walls',angle)
            a,c,_=p(s-2.8,6.11,0)
            b.box((a,c,grade(c)+.94),(.56,.52,2.08),'fringe_kerb',angle)
            if b.lod==2:continue
            b.box((tx,ty,z+1.63),(5.63,.14,.15),'precinct_basalt',angle)
            for k in range(6):
                b.box(p(s+(k-2.5)*.91,6.11,z+.99),(.095,.14,1.25),'precinct_dark',angle)
            # Strips of mature planting on the road berm and related clumps.
            for k in range(rng.randint(1,4)):
                a,c,_=p(s+rng.uniform(-3.,3.),rng.uniform(7.6,10.2),0)
                if not exclude(a,c):_clump(b,rng,a,c,ground,rng.uniform(1.32,2.51),rng.uniform(.67,1.62))
            if j%2!=0:continue
            a,c,_=p(s+rng.uniform(-1.4,1.4),rng.uniform(9.2,14.4),0)
            if exclude(a,c) or _paved(a,c) or any(_too_close(a,c,line,2.5) for line in TRAILS):continue
            if any(hypot(a-A,c-C)<4.95 for A,C in trees):continue
            trees.append((a,c))
            if j%4==0:
                a,c,_=p(s,4.16,0)
                z=grade(c)
                b.cylinder((a,c,z+3.61),.103,7.21,'yo_alloy',5)
                b.box(p(s,3.69,z+7.24),(.43,1.59,.26),'yo_alloy',angle)


def _platform(b,p,grade,u,v,w,d,offset,mat):
    verts=[]
    for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
        a,c,_=p(u+i*w*.5,v+j*d*.5,0)
        verts.append((a,c,grade(c)+offset))
    b.face(verts,mat)
    for i in range(4):
        a,c=verts[i-1],verts[i]
        b.face([(*a[:2],a[2]-1.37),(*c[:2],c[2]-1.37),c,a],mat)


def _forecourt(b,grade,rng):
    """Plaza opening to the local side street outside Lingang's radial court."""
    angle=pi/4
    p=_local(-402,-1007,angle)
    _platform(b,p,grade,0,0,67,74,.161,'fringe_slab')
    for i in range(-3,4):
        _platform(b,p,grade,i*9.3,-.55,.59,64,.177,'fringe_deck')
    # The central planted median is a raised oval, with a narrow stone lip.
    for i in range(24):
        def pt(n,scale,h):
            t=tau*n/24
            x,y,_=p(14.5*scale*cos(t),5.79*scale*sin(t),0)
            return x,y,grade(y)+h
        b.face([pt(i,0,.36),pt(i,.91,.36),pt(i+1,.91,.36)],'fringe_privet')
        b.face([pt(i,.91,.36),pt(i,1,.36),pt(i+1,1,.36),pt(i+1,.91,.36)],'fringe_kerb')
        b.face([pt(i,1,.098),pt(i+1,1,.098),pt(i+1,1,.36),pt(i,1,.36)],'fringe_kerb')
    if b.lod==2:return
    for side in (-1,1):
        for i in range(5):
            a=side*(16.92+3.69*i)
            x,y,_=p(a,20,0)
            z=grade(y)
            b.box((x,y,z+2.04),(.69,.71,4.17),'fringe_walls',angle)
            b.box(p(a,20,z+4.03),(3.71,4.36,.39),'fringe_deck',angle)
            b.box(p(a,20,z+4.29),(3.63,4.14,.19),'fringe_pale',angle)
        for i in range(8):
            a=side*(10+i*2.65)
            x,y,_=p(a,-19,0)
            b.cylinder((x,y,grade(y)+.63),.206,.97,'yo_alloy',5)


def _work(b,rng,grade,ground):
    # Two low-lying, partially developed strips. No permanent landmark or
    # floor count is inferred here. Preserve the existing shed footprints.
    angle=pi/4
    for x,y,w,d in ((-251,-856,71,40),(-62,-615,91,59)):
        p=_local(x,y,angle)
        _platform(b,p,grade,0,0,w,d,.041,'fringe_pad')
        entry=0 if x<-200 else -29
        end=-34.85 if x<-200 else -68.5
        road=(p(entry,-d/2+.13,0)[:2],p(entry,end,0)[:2])
        _strip(b,road,6.15,.069,'fringe_deck',grade)
        for a in (-1,1):
            for j in range(int(w/4.62)):
                s=j*4.62-w/2+2.31
                if a<0 and abs(s-entry)<5.2:continue
                X,Y,_=p(s,a*d*.5,0)
                b.box((X,Y,grade(Y)+1.08),(4.62,.15,2.4),'fringe_awning',angle)
        if b.lod==2 or x>-200:continue
        for i in range(10):
            s=-w*.38+i*w*.08
            t=rng.uniform(3.6,7)
            X,Y,_=p(s,t,0)
            h=rng.uniform(.38,1.46)
            b.box((X,Y,grade(Y)+h*.5),(4.67,rng.uniform(5.86,8.92),h),'fringe_stack',angle)
            for side in (-1,1):
                b.box(p(s+side*1.4,t,grade(Y)+h),( .26,7.31,.17),'fringe_deck',angle)
        for i in range(3):
            X,Y,_=p(-28,-10+i*4.5,0)
            b.box((X,Y,grade(Y)+.86),(9.84,3.2,1.72),'fringe_fill',angle)


def build(b,grade,ground,exclude,trees):
    rng=Random(1231080159)
    _forecourt(b,grade,rng)
    _work(b,rng,grade,ground)
    # Leave the approach and paved opening clear of the earlier street rows.
    trees[:]=[(x,y) for x,y in trees if abs(x+y+1409)>52 or abs(x-y-605)>56]
    _street(b,rng,ground,grade,exclude,trees)
    if b.lod==2:return
    _cover()
    for row in TRAILS:_track(b,row,ground,rng)
    # Groundcover at existing tree anchors. Height is sampled on the exact
    # terrain rather than a nominal flat datum.
    for x,y in trees:
        if x>100 or y>-426:continue
        for _ in range(rng.randint(1,4)):
            a=rng.uniform(0,tau)
            r=rng.uniform(.67,3.3)
            u,v=x+r*cos(a),y+r*sin(a)
            if not exclude(u,v) and not _paved(u,v):
                _clump(b,rng,u,v,ground,rng.uniform(1.32,2.81),rng.uniform(.66,2.04))
