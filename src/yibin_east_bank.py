"""East-bank meadow, built margins and the complete southwest road fragment.

Only the carriageway axes are OSM geometry. Soil, staging, terminal treatment
and farm paths are approximate 3D details described in docs/yibin/outskirts.md.
"""
from math import atan2, cos, floor, hypot, pi, sin, tau
from random import Random

from yibin_precinct import _local, _strip, _too_close
from yibin_precinct_edge import _clump, _platform


# OSM 723631024 and 860266822 from the same source XML used for outskirts.
# Order both southwest from the previous export boundary at y=-1650 m.
EXTENSIONS = (
    ((-943.76,-1650.),(-962.91,-1669.85),(-1011.74,-1724.49),(-1022.11,-1736.10),
     (-1086.10,-1807.72),(-1253.26,-1994.80),(-1385.91,-2138.04),(-1398.,-2150.52),
     (-1438.65,-2193.14),(-1551.52,-2295.52),(-1628.37,-2361.33),(-1689.99,-2411.64),
     (-1704.94,-2424.15)),
    ((-914.21,-1650.),(-940.50,-1677.58),(-995.79,-1738.65),(-1005.98,-1749.90),
     (-1189.50,-1953.79),(-1242.99,-2011.63),(-1372.98,-2150.84),(-1385.38,-2162.92),
     (-1394.54,-2171.80),(-1434.78,-2210.79),(-1542.55,-2309.58),(-1685.59,-2429.48)),
)


def _height(y):
    # Change smoothly from the 0.8% approach to the low-lying outer plain.
    s=-1680.-y
    if s<=0:return (y+600)*.008
    t=min(1.,s/750)
    return -8.64+14.69*t*t*(3.-2.*t)-.008*s*(1-t)**2


def form_roadbed(z):
    """Adjust only relief vertices southwest of the original street window."""
    for row in range(16,45):
        y=row*30-3000
        x0,x1=EXTENSIONS[0][-1][0],EXTENSIONS[1][-1][0]
        for side,path in enumerate(EXTENSIONS):
            for (x,v),(u,w) in zip(path,path[1:]):
                if w<=y<=v:
                    q=x+(u-x)*(y-v)/(w-v)
                    if side:x1=q
                    else:x0=q
                    break
        for col in range(33,79):
            d=hypot(max(0,x0-(col*30-3000),(col*30-3000)-x1),max(0,-2430-y))
            t=min(1.,max(0.,(d-53)/63))
            if t<1:
                weight=t*t*(3-2*t)
                z[row][col]=round(_height(y)*(1-weight)+z[row][col]*weight,3)


def _rail(b,line,side,offset,grade,steel='yo_alloy'):
    """Continuous top rail, lower beam and square posts following the grade."""
    for (x,y),(s,t) in zip(line,line[1:]):
        a=atan2(t-y,s-x)
        length=hypot(s-x,t-y)
        n=max(1,round(length/8.))
        p=_local(x,y,a)
        last=None
        for i in range(n+1):
            u,v,_=p(length*i/n,side*offset,0)
            z=grade(v)
            b.box((u,v,z+.54),(.12,.17,1.1),steel,a)
            if last:
                x0,y0,h=last
                b.rod((x0,y0,h+.96),(u,v,z+.96),.098,steel,4)
                if b.lod==0:b.rod((x0,y0,h+.51),(u,v,z+.51),.076,steel,4)
            last=u,v,z


def _carriageways(b):
    # Shared mitres. A shallow local hump clears the former end cap.
    for side,path in enumerate(EXTENSIONS):
        points=[]
        distance=0
        for (x,y),(u,v) in zip(path,path[1:]):
            l=hypot(u-x,v-y)
            n=max(1,round(l/9.))
            if not points:
                points.append((x-(u-x)/l,y-(v-y)/l,-1))
                points.extend((x+(u-x)*t/l,y+(v-y)*t/l,t) for t in (.5,2.,7.,11.))
            for i in range(n):
                if distance+i*l/n<=11:continue
                points.append((x+(u-x)*i/n,y+(v-y)*i/n,distance+l*i/n))
            distance+=l
        points.append((*path[-1],distance))
        previous=None
        for i,(x,y,dist) in enumerate(points):
            left=points[max(0,i-1)]
            right=points[min(i+1,len(points)-1)]
            a=atan2(right[1]-left[1],right[0]-left[0])
            p=_local(x,y,a)
            row=[]
            hump=.097*max(0,min(1,(dist+1)/3,(11-dist)/4))
            for offset,h in ((-10,-.22),(-7.81,.136),(-6.25,.136),(-6.23,.077),
                             (6.23,.077),(6.25,.136),(7.81,.136),(10,-.22)):
                u,v,_=p(0,offset,0)
                row.append((u,v,_height(v)+h+hump))
            if previous:
                for j,m in enumerate(('fringe_creek','fringe_paver','yo_slab','asphalt',
                                      'yo_slab','fringe_paver','fringe_creek')):
                    b.face([previous[j],row[j],row[j+1],previous[j+1]],m)
            previous=row
            if b.lod==2 or dist<12 or i==len(points)-1:continue
            for offset in (-2.05,2.05):
                paint=[]
                for s,t in ((-1.71,-.078),(1.71,-.078),(1.71,.078),(-1.71,.078)):
                    u,v,_=p(s,t+offset,0)
                    paint.append((u,v,_height(v)+.091))
                b.face(paint,'yo_chalk')
            if i%4==1:
                u,v,_=p(0,-7.2 if side==0 else 7.2,0)
                h=_height(v)
                b.cylinder((u,v,h+4.7),.119,9.4,'yo_alloy',5,.087)
                b.box((u,v,h+9.48),(.41,1.85,.18),'yo_chalk',a)
        if b.lod!=2:_rail(b,path,-1 if side==0 else 1,6.64,_height)


# The surfaced road actually stops at the last node of 1230333628.
# Keep the nearby worn paths distinct from this road. The north bend is
# routed around the water outline (uncertain age of the OSM shoreline).
TRACKS=(
    ((399,-506),(389,-493),(378,-478),(377,-466),(383,-450),(399,-426),
     (413,-410),(425,-392),(438,-372),(448,-369),(465,-378),(487,-386),
     (508,-390),(537,-386),(566,-371),(599,-363)),
    ((400,-507),(403,-525),(404,-548),(421,-578),(435,-603),(442,-624),
     (452,-630),(475,-636),(496,-646),(532,-662),(573,-679)),
    ((525,-549),(519,-531),(520,-516),(533,-497),(546,-487),(563,-478),
     (580,-478),(604,-463),(617,-453)),
    ((276,-434),(291,-455),(318,-480),(343,-504),(362,-524),(384,-531),(403,-525)),
)
DISTURBANCE=((273,-429),(278,-438),(291,-458),(309,-476),(339,-506),(364,-530),(379,-548))


def meadow_bank(a,b):
    """Both banks between the culvert and the bend past the storage shed."""
    return all(423<x<675 and -571<y<-287 for x,y in (a,b))


# Work compound centred on temporary buildings already in the inventory.
COURT=(512.,-211.)
BEARING=-pi/9


def _yard_coords(x,y):
    u,v=x-COURT[0],y-COURT[1]
    return u*cos(BEARING)+v*sin(BEARING),-u*sin(BEARING)+v*cos(BEARING)


def reserved(x,y):
    """Local cutbacks for the active road, meadow and construction site."""
    if x<105 or x>650 or y< -711 or y> -92:return False
    if y> -288:
        u,v=_yard_coords(x,y)
        if -99<u<93 and -43<v<83:return True
    # Keep an irregular fringe on the meadow, well off the main campus.
    d=x-y
    if d<702:return False
    if 143<x<375 and -657<y< -420:
        west=max(0,144-x,(-y-605)*.47)
        boundary=max(-651.,x-946.)+3.7*sin(x*.14)+2.5*cos(x*.23)
        if x>153+west and y>boundary and x<326+(-y-459)*.48:
            return True
    if 338<x<611 and -526<y<-223:
        right=580.-.42*(-y-260)+5*sin(.133*y)
        if y< -241-(x-520)*.36 and y> -459+(x-416)*.51 and x>374+(.25*(y+422))+5*cos(x*.17) and x<right:
            return True
    return any(_too_close(x,y,path,4.6) for path in TRACKS)


def _meadow():
    """Adjust only the eastern lowland vertex cover, away from the hills."""
    import bpy
    import numpy as np
    terrain=bpy.data.objects.get('宜宾 · 远山与地形 GLO-30')
    if not terrain:return
    mesh=terrain.data
    layer=mesh.color_attributes.get('YB_cover')
    if layer is None:return
    points=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',points.ravel())
    x,y,z=points.T
    def ease(d):
        k=np.clip(d,0,1)
        return k*k*(3-2*k)
    w=ease((x-y-660)/64)*ease((x-80)/90)*ease((744-x)/112)
    w*=ease((y+840)/130)*ease((-y-79)/67)*ease((22-z)/18)
    idx=np.where(w>0)[0]
    x,y,w=x[idx],y[idx],w[idx]
    color=np.empty((len(mesh.vertices),4),'f')
    layer.data.foreach_get('color',color.ravel())
    wet=np.sin(x*.057+y*.082)*np.cos(y*.071-x*.054)
    patch=.55*wet+.24*np.sin(x*.137-y*.092)+.21*np.sin(.36*x+.15*y)
    near=np.fromiter((reserved(a,c) for a,c in zip(x.tolist(),y.tolist())),dtype='f')
    # Darker streamside margin, with breaks in the grass on the works side.
    drying=np.clip((x-251)*.012+(y+537)*.006,0,1)
    target=.201+.116*patch+.096*drying+.034*np.cos(.23*y-.14*x)
    color[idx,1]=color[idx,1]*(1-w)+target*w
    blend=w*near
    color[idx,0]=color[idx,0]*(1-blend)+(.09+.076*wet)*blend
    layer.data.foreach_set('color',color.ravel())
    mesh.update()


def _compound(b,grade,rng):
    """Survey grid from the fence azimuth; positions read to 1–3 metres."""
    p=_local(*COURT,BEARING)
    # The southeast corner is unpaved. A diagonal footpath bypasses the
    # temporary offices. Do not run the main driveway through a roof.
    rim=((-91,-33),(17,-33),(64,5),(64,78),(-91,78))
    top=[p(u,v,.028) for u,v in rim]
    b.face(top,'fringe_pad')
    for i,(x,y) in enumerate(rim):
        prev=rim[i-1]
        b.face([p(*prev,-.99),p(x,y,-.99),top[i],top[i-1]],'fringe_walls')
        a=atan2(y-prev[1],x-prev[0])
        n=round(hypot(x-prev[0],y-prev[1])/4.93)
        for j in range(n):
            u=prev[0]+(x-prev[0])*(j+.5)/n
            v=prev[1]+(y-prev[1])*(j+.5)/n
            if x==prev[0]==-91 and (-22<v<-9 or 46<v<54):continue
            if y==prev[1]==78 and abs(u+75)<7:continue
            w=hypot(x-prev[0],y-prev[1])/n
            b.box(p(u,v,1.18),(w,.12,2.42),'fringe_awning' if j%5 else 'yo_alloy',a+BEARING)
            if b.lod!=2:b.box(p(u,v,2.43),(w,.16,.134),'yo_chalk',a+BEARING)
    for u,v,w,d,h in ((-77.8,26,11.7,90,.064),(-87.5,-16,32.2,9.62,.092),
                      (-31,-18.3,87,4.68,.066),(-4,19.3,136,4.26,.066),
                      (-87.8,49.04,12.6,9.32,.077)):
        _platform(b,p,grade,u,v,w,d,h,'fringe_deck')
    # Two differently sized construction courts, intersecting pale rafts
    # around a green opening, plus three independent long strips.
    slabs=((-42.3,70.8,45.1,7.1),(-45.1,30.3,40.7,7.36),
           (-21.5,43.8,7.12,32.68),(-8.94,50.55,7.14,46.62),
           (20.35,30.21,30.8,7.15),(32.32,56.99,7.16,34.67),
           (42.43,50.23,7.38,46.22),(57.62,50.4,7.23,46.85))
    for j,(u,v,w,d) in enumerate(slabs):
        _platform(b,p,grade,u,v,w+.92,d+.92,.083,'fringe_fill')
        _platform(b,p,grade,u,v,w,d,.163,'fringe_stack' if j%3 else 'fringe_slab')
        if b.lod==2:continue
        a=BEARING+(0 if w>d else .5*pi)
        for k in range(1,round(max(w,d)/5.23)):
            t=max(w,d)*(k/round(max(w,d)/5.23)-.5)
            o=p(u+t if w>d else u,v if w>d else v+t,.166)
            b.box(o,(.024,min(w,d),.012),'fringe_lichen',a)
    _platform(b,p,grade,-45,50.2,21.9,17.,.089,'fringe_lichen')
    _platform(b,p,grade,13.8,54.1,27.,37.2,.088,'fringe_paver')
    if b.lod!=2:
        from yibin_workyard import stockyard
        stockyard(b,p,BEARING)
    # Preserve the random sequence used to plant the off-site creek.
    for _ in range(20):rng.random()


def _end(b,axis,grade,ground,rng):
    (u,v),(x,y)=axis[-2:]
    a=atan2(y-v,x-u)
    p=_local(x,y,a)
    # A small concrete cap, drainage channel and edge posts. The length
    # and detail are estimates. No asphalt link across the undeveloped plot.
    _platform(b,p,grade,2.08,0,7.56,15.35,.171,'fringe_slab')
    _platform(b,p,grade,-1.6,0,1.46,9.05,.189,'fringe_deck')
    for sign in (-1,1):
        b.box(p(3,sign*7.42,.56),(5.94,.37,1.07),'fringe_walls',a)
        b.box(p(3,sign*7.42,1.16),(5.96,.43,.18),'yo_chalk',a)
    for j in range(8):
        b.box(p(5.61,-6.17+j*1.76,.57),(.7,.94,.83),'concrete',a)
    if b.lod!=2:
        _rail(b,axis[3:],-1,3.47,grade)
        for j in range(18):
            b.box(p(-1.61,-4.2+j*.5,.21),(1.35,.22,.067),'precinct_dark',a)
        for j in range(4):
            b.box(p(12+j*2.13,11,.39),(1.76,4.76,.78),'fringe_stack',a)


def _ribbon(b,path,width,ground,rng,track=False):
    """Follow the actual assembled terrain triangles, including low spots."""
    if track and b.lod!=2:
        # The detailed wheel ruts now share a single surface with the bank.
        # Preserve the subsequent swale, shrub and linked street-tree draws.
        steps=sum(max(1,round(hypot(q-x,r-y)/2.12)) for (x,y),(q,r) in zip(path,path[1:]))
        for _ in range(1+steps*(2 if width>4 else 1)):rng.random()
        return
    old=None
    for (x,y),(q,r) in zip(path,path[1:]):
        length=hypot(q-x,r-y)
        p=_local(x,y,atan2(r-y,q-x))
        n=max(1,round(length/2.12))
        for j in range(n+1):
            if j==0 and old:continue
            w=length*j/n
            gate=min(hypot(x-path[0][0],y-path[0][1])+w,
                     hypot(q-path[-1][0],r-path[-1][1])+length-w)
            scale=width*rng.uniform(.87,1.13)
            # Receding water and raised ditch lips settle into the grass.
            fade=min(1.,max(0.,gate/11.))
            if b.lod==2:
                scale*=.19+.81*min(1.,(max(0.,gate)/13)**.63)
                fade=1.
            weave=.29*sin(w*.26)*sin(pi*j/n)
            row=[]
            # Small drainage banks sit above the channel. The pair of
            # wheel tracks have different worn surfaces and a grassy crown.
            heights=(-.12,.16,.09,.17,.13,.09,.16,-.12) if track else (-.08,.32,.16,.098,.098,.16,.36,-.08)
            for f,h in zip((-1.25,-1.,-.69,-.27,.27,.69,1.,1.25),heights):
                a,c,_=p(w,scale*f+weave,0)
                row.append((a,c,ground(a,c)+h*fade-.19*(1.-fade)))
            if old:
                keys=(('lichen','fill','sand','fill','sand','soil','creek') if track else
                      ('creek','lichen','soil','channel','soil','creek','privet'))
                for i,m in enumerate(keys):
                    b.face([old[i],row[i],row[i+1],old[i+1]],'fringe_'+m)
            old=row


def _equipment(b,grade):
    # Low salmon-coloured cover discernible between work site and shoreline.
    # The function of the feature and the height of its roof are unconfirmed.
    a=.68
    p=_local(520,-346,a)
    w,d=59.,29.
    b.define('bank_cover','#977669',.82)
    b.box(p(0,0,1.22),(w,d,5.94),'fringe_paver',a)
    for sign in (-1,1):
        b.face([p(-29.85,0,5.83),p(29.85,0,5.83),p(29.85,sign*15.2,4.18),
                p(-29.85,sign*15.2,4.18)][::sign],'bank_cover')
        b.face([p(29.5*sign,-14.5,4.18),p(29.5*sign,14.5,4.18),p(29.5*sign,0,5.83)][::sign],
               'fringe_deck')
        b.box(p(0,14.97*sign,4.12),(59.76,.46,.28),'fringe_kerb',a)
        if b.lod==2:continue
        for j in range(-5,6):
            b.box(p(5.37*j,14.56*sign,2.1),(.32,.34,4.35),'fringe_walls',a)
            b.box(p(5.37*j+2.58,14.57*sign,3.12),(4.1,.15,1.26),'precinct_pane1',a)
    b.box(p(0,0,5.85),(59.87,.33,.22),'fringe_deck',a)
    if b.lod!=2:
        for side in (-1,1):
            for i in range(-6,7):
                b.rod(p(i*4.39,0,5.86),p(i*4.39,side*15.17,4.22),.061,'fringe_deck',4)



def _field(b,rng,ground,grade,trees):
    for i,path in enumerate(TRACKS):
        _ribbon(b,path,1.73 if i<2 else 1.19,ground,rng,True)
    # A short drivable culvert carries the worn trail across the mapped
    # creek. Endpoints remain on opposite banks. No through road is added.
    line=((435,-603),(442,-624))
    _strip(b,line,5.12,.38,'fringe_deck',grade)
    # Swales break the hard boundary between the developed edges and
    # unimproved grass. Their detailed profiles have no survey status.
    ditches=(
        ((152,-661),(171,-642),(188,-632),(209,-607),(224,-594),(246,-571),(251,-557),(268,-547),(286,-524),(310,-508)),
        ((299,-457),(319,-474),(337,-493),(354,-511),(363,-529),(367,-541),(385,-561)),
        ((201,-645),(226,-642),(248,-638),(264,-639),(280,-635),(300,-618),(322,-595),(346,-573)),
        ((455,-266),(484,-276),(524,-285),(572,-286)),
    )
    for d in ditches:_ribbon(b,d,1.04,ground,rng)
    if b.lod==2:return
    for side in (-1,1):_rail(b,line,side,2.4,lambda y:grade(y)+.32)
    # The broad disturbance adjacent to 1230333628 has grasses breaking
    # through a pale compacted base. It does not connect as finished asphalt.
    _ribbon(b,DISTURBANCE,5.49,ground,rng,True)
    # Broken shoulder clumps under the roadside hedges and swale edges.
    for line in (*ditches,TRACKS[0],TRACKS[3]):
        for (x,y),(u,v) in zip(line,line[1:]):
            length=hypot(u-x,v-y)
            p=_local(x,y,atan2(v-y,u-x))
            for _ in range(round(length/4)):
                a,c,_=p(rng.uniform(0,length),rng.choice((-1,1))*rng.uniform(2.38,4.88),0)
                if a-c<727:continue
                if line is not TRACKS[3] and _too_close(a,c,TRACKS[3],6.):continue
                if line is TRACKS[3] and rng.random()>.44:continue
                _clump(b,rng,a,c,ground,rng.uniform(.89,2.21),rng.uniform(.56,1.4))
    # Broken planting at the meadow's edges. The same tree meshes as the
    # other streets are linked and each root is placed on a terrain face.
    for cx,cy,r,n in ((204,-575,27,13),(234,-536,18,5),(249,-627,22,9),
                      (311,-536,11,4),(369,-458,18,6),(401,-366,22,9),
                      (460,-304,23,11),(491,-278,21,7),(521,-293,13,7),
                      (489,-385,13,7),(529,-262,14,6),(437,-317,11,5),
                      (214,-619,8,6),(324,-561,13,10),(548,-284,12,5)):
        for _ in range(n):
            x=cx+r*rng.uniform(-1.,1.)
            y=cy+r*rng.uniform(-1.,1.)
            if x-y<738 or not reserved(x,y):continue
            if any(_too_close(x,y,path,3.8) for path in TRACKS+ditches):continue
            if hypot(x-520,y+346)<36 or _yard_coords(x,y)[1]>-41:continue
            h=rng.uniform(1.28,3.1)
            for j in range(rng.randint(2,6)):
                a=x+rng.uniform(-1.9,1.9)
                c=y+rng.uniform(-1.9,1.9)
                _clump(b,rng,a,c,ground,rng.uniform(1.46,3.17),h*rng.uniform(.41,1.04))
            if rng.random()>.55 and all(hypot(x-a,y-c)>6 for a,c in trees):
                trees.append((x,y))


def _bank_shrubs(b,waterlines,ground):
    """Occasional waterside thickets break up the lower herbaceous bank."""
    rng=Random(685190062)
    for line in waterlines:
        for a,c in zip(line,line[1:]):
            if not meadow_bank(a,c):continue
            x,y=a
            u,v=c
            p=_local(x,y,atan2(v-y,u-x))
            length=hypot(u-x,v-y)
            s=rng.uniform(1.,16.)
            while s<length:
                height=rng.uniform(.71,1.69)
                for _ in range(rng.randint(3,7)):
                    tx,ty,_=p(s+rng.uniform(-3.7,3.7),rng.uniform(-1.46,1.93),0.)
                    _clump(b,rng,tx,ty,ground,rng.uniform(.58,1.95),height*rng.uniform(.68,1.17))
                s+=rng.uniform(8.,26.)


def build(b,data,grade,ground,trees):
    rng=Random(1230333628)
    if b.lod!=2:_meadow()
    _carriageways(b)
    _compound(b,grade,rng)
    _equipment(b,grade)
    _end(b,next(line for i,k,w,line in data['axes'] if i==1230333628),grade,ground,rng)
    _field(b,rng,ground,grade,trees)
    if b.lod!=2:_bank_shrubs(b,data['waterlines'],ground)
