"""Off-campus Yibin context in metre AEQD coordinates, derived from OSM.
prepare() and exclude() can also run outside Blender without spatial packages.
"""
import json
from functools import lru_cache
from math import atan2, cos, floor, hypot, radians, sin, tau
from pathlib import Path
from random import Random

DATA = Path(__file__).resolve().parents[1] / 'data/yibin/survey/outskirts.json'


@lru_cache(maxsize=1)
def _model():
    return json.loads(DATA.read_text(encoding='utf8'))


def prepare(plan):
    """Blend the DSM to the building and traffic aprons before surfaces()."""
    z = plan['relief']['z']
    for i, j, h in _model()['grade']:
        z[i][j] = h
    return plan


def exclude(x, y):
    """Vegetation exclusion, including a nominal 2 m setback for trunks."""
    for x0, x1 in _model()['avoid'].get(str(round(y)), ()):
        if x < x0:
            return False
        if x <= x1:
            return True
    return False


def _grade(y):
    return min(0, (y+600)*.008)


def _dsm(z, x, y):
    u, v = x/30+100, y/30+100
    i,j = floor(u),floor(v)
    s,t = u-i,v-j
    return (1-t)*(z[j][i]*(1-s)+z[j][i+1]*s)+t*(z[j+1][i]*(1-s)+z[j+1][i+1]*s)


def _face(b, tri, m, z):
    b.face([(x,y,_grade(y)+z) for x,y in tri],m)


def _layers(b,d):
    for key, z, m in (('streams',-.043,'water'),('yards',.007,'yo_sand'),
                      ('walks',.134,'yo_slab'), ('roads',.074,'asphalt')):
        for tri in d[key]:
            _face(b,tri,m,z)


def _buildings(b, d, z):
    rng = Random(7521)
    sample=_ground(z,b.lod)
    for ident, kind, g, roof in d['blocks']:
        x0,y0 = [sum(q)/len(g) for q in zip(*g)]
        ground = [sample(x,y) if kind=='hamlet' else _dsm(z,x,y) for x,y in g]
        base = max(ground)+.12
        bottom = min(ground)-(2. if kind=='hamlet' else 1.)
        n = (rng.choice((1,2)) if kind=='hamlet' else 1 if kind=='shed' else
             6 if kind=='dormitory' else 3 if kind in ('stadium','yes') else rng.choice((4,5,5,6)))
        if kind=='link':
            bottom=base+4.2
            n=3
        h = base+n*3.68
        wall = rng.choice(('yo_cloud','yo_chalk','yo_cloud','yo_taupe'))
        top = 'yo_slate' if kind not in ('shed','hamlet') else rng.choice(('yo_slate','yo_sky','yo_tile'))
        if kind in ('hamlet','shed'):
            _rural(b,g,h,base,top,rng)
        else:
            for tri in roof:
                b.face([(x,y,h) for x,y in tri],top)
                if kind=='link':
                    b.face([(x,y,bottom) for x,y in reversed(tri)],'yo_slab')
        # Counter-clockwise footprints place the street side on each edge's right.
        if sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(g,g[1:]+g[:1]))<0:
            g = g[::-1]
        for (x,y),(u,v) in zip(g,g[1:]+g[:1]):
            b.face([(x,y,bottom),(u,v,bottom),(u,v,h),(x,y,h)],wall)
            l=hypot(u-x,v-y)
            if l<5 or kind in ('shed','hamlet'):
                continue
            a = atan2(v-y,u-x)
            cx,cy=(x+u)/2,(y+v)/2
            for k in range(1 if kind=='link' else 0,n):
                b.box((cx+.046*sin(a),cy-.046*cos(a),base+2+k*3.68),
                      (l-.84,.10,1.94),'yo_window',a)
            b.box((cx,cy,h+.24),(l,.32,.48),wall,a)
            if b.lod<2:
                # At a distance the piers and floor shadows are the strongest
                # cues for scale. Give the nearer court denser projecting fins.
                count=max(2,round(l/(3.36 if kind=='court' else 4.55)))
                for j in range(1,count):
                    u0=l*(j/count-.5)
                    b.box(_tangent(cx,cy,a,u0,-.146,(max(base,bottom)+h)*.5),
                          (.36 if kind=='court' else .67,.375,h-max(base,bottom)),wall,a)
                if l>21:
                    px,py,_=_tangent(cx,cy,a,l*.18,min(3.4,l*.12),h)
                    b.box((px,py,h+.53),(3.47,2.84,1.06),'yo_chalk',a)
                    b.box((px,py,h+1.1),(3.53,2.93,.105),'yo_slate',a)
                if b.lod==0 and (kind=='court' or hypot(cx,cy)<803):
                    for j in range(1,n):
                        b.box(_tangent(cx,cy,a,0,-.124,base+j*3.68),
                              (l,.49,.193),'yo_chalk',a)


def _tangent(x,y,a,u,v,h):
    return (x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,h)


def _rural(b, g, h, base, top, rng):
    # A pair of sloping roof planes and gables, with a small eave.
    i = max(range(4), key=lambda j:hypot(g[j][0]-g[(j+1)%4][0],g[j][1]-g[(j+1)%4][1]))
    (x,y),(u,v),(w,t)= [g[k%4] for k in (i,i+1,i+2)]
    length,depth = hypot(u-x,v-y),hypot(w-u,t-v)
    a=atan2(v-y,u-x)
    c,d=(w+x)*.5,(y+t)*.5
    def p(s,j,k):
        return _tangent(c,d,a,s,j,k)
    peak=h+depth*rng.uniform(.14,.29)
    L,D=length*.5+.43,depth*.5+.52
    for sign in (-1,1):
        b.face([p(-L,0,peak),p(L,0,peak),p(L,sign*D,h-.14),p(-L,sign*D,h-.14)][::sign],top)
        b.face([p(sign*length/2,-depth/2,h),p(sign*length/2,depth/2,h),
                p(sign*length/2,0,peak)][::sign],'yo_chalk')
        if b.lod != 2:
            b.box(p(0,sign*(depth*.5+.035),base+1.62),(length*.55,.12,1.53),'yo_window',a)
    if b.lod == 0:
        b.box(p(0,0,peak), (length+1,.18,.24), top,a)


def _road_detail(b,d):
    # Blend over the terminal kerbs of the five short pre-existing civil roads.
    for x,y,tx,ty,width in d['transitions']:
        def p(u,v,h):
            return x+tx*u-ty*v,y+ty*u+tx*v,h
        steps = ((-.75,.075),(2,.175),(width/2+3,.175),(width/2+8,.075))
        for (s,z),(q,t) in zip(steps,steps[1:]):
            w=width*.49
            b.face([p(s,-w,z),p(q,-w,t),p(q,w,t),p(s,w,z)], 'asphalt')
    # Street paint and staggered lamps on University Road. Existing short
    # approach roads already have paint and vehicles from the campus plan.
    from campuskit import Kit
    parked = Kit('校外公路 · 静帧车流', b.collection, lod=b.lod)
    rng = Random(12407592405)
    for ident,kind,width,line in d['axes']:
        if kind not in ('primary','secondary','tertiary'):
            continue
        distance = 0
        for (x,y),(u,v) in zip(line,line[1:]):
            a = atan2(v-y,u-x)
            length = hypot(u-x,v-y)
            for index in range(int(distance//8),int((distance+length)//8)+1):
                s=index*8+4-distance
                if s<0 or s>=length:continue
                px,py,_=_tangent(x,y,a,s,0,0)
                east = ident in (723631024,860266822)
                near = east and py>-541
                if near and index%4==0 and min(hypot(px-h,py-j) for h,j in
                    [(383,-207),(415,-94),(510,134),(256,-414)])>24:
                    l,r,_=_tangent(px,py,a,0,-width/2-1.22,0)
                    side = a+tau*.25
                    b.cylinder((l,r,4.43),.117,9,'yo_alloy',7,.073)
                    b.cylinder((l,r,.52),.184,.89,'yo_alloy',7,.14)
                    q = _tangent(l,r,side,2.5,0,9.41)
                    b.rod((l,r,8.54),q,.062,'yo_alloy',6)
                    b.box(q,(1.17,.39,.175),'yo_alloy',side)
                    b.box((q[0],q[1],q[2]-.09),(.91,.34,.038),'yo_paint',side)
                if near or (ident in (1237724621,1237724622) and px<630) or width<10:
                    continue
                if py>-565 and east or b.lod==2:
                    continue
                for off in (-2.05,2.05):
                    verts = [_tangent(px,py,a,ds,off+dt,0) for ds,dt in
                             ((-1.67,-.08),(1.67,-.08),(1.67,.08),(-1.67,.08))]
                    b.face([(X,Y,_grade(Y)+.084) for X,Y,H in verts],'yo_paint')
                if index%8 == 1 and rng.random() < .54 and hypot(px,py)<1320:
                    cx,cy,_=_tangent(px,py,a,0,-3.86,0)
                    h=_grade(cy)
                    color=rng.choice(('yo_cloud','yo_sky','yo_chalk','yo_slate','yo_window'))
                    parked.box((cx,cy,h+.68),(4.38,1.83,.88),color,a)
                    parked.box((cx,cy,h+1.3),(2.65,1.71,.51),'yo_window',a)
                    parked.box((cx,cy,h+1.57),(2.2,1.68,.08),color,a)
            distance+=length
    parked.flush()
    _stop(b,d['stop'])


def _stop(b,anchor):
    # OSM stop node is 9.48/9.66 m from the parallel street centre lines.
    x,y=anchor
    a=radians(69.62)
    def p(s,t,h):return _tangent(x,y,a,s,t,h)
    def block(s,t,h,w,d,H,m):b.box(p(s,t,h),(w,d,H),m,a)
    block(0,0,.128,35,5.14,.32,'yo_slab')
    for sign in (-1,1):
        block(0,2.19*sign,.30,34,.19,.03,'yo_tactile')
    for j in (-10,-5,0,5,10):
        block(j,0,1.85,.25,.36,3.47,'yo_alloy')
        for k in (-1,1):
            b.rod(p(j,0,2.85),p(j,2.42*k,3.78),.089,'yo_alloy',5)
    for s in (-1,1):
        block(0,s*1.13,3.85,25,2.29,.13,'yo_chalk')
        block(0,s*2.31,3.78,25,.12,.33,'yo_sky')
        block(0,s*2.32,3.92,25,.13,.047,'yo_paint')
    for j in (-7.5,-2.5,2.5,7.5):
        block(j,0,1.83,4.72,.12,2.54,'yo_window' if abs(j)>3 else 'yo_notice')
        block(j,0,.72,3.64,1.23,.115,'yo_alloy')
        for k in (-1,1):
            block(j+1.35*k,0,.48,.11,1.19,.41,'yo_alloy')
    for j in (-14,14):
        block(j,0,1.44,.15,.15,2.37,'yo_alloy')
        block(j,0,2.24,1.89,.21,.85,'yo_sky')


def _fields(b,d):
    for ident,kind,outline in d['fields']:
        mat = {'running':'yo_track','soccer':'yo_field','basketball':'yo_sport'}.get(kind,'yo_turf')
        if sum(x*v-y*u for (x,y),(u,v) in zip(outline,outline[1:]+outline[:1]))<0:
            outline=outline[::-1]
        b.face([(x,y,_grade(y)+.033) for x,y in outline],mat)
        if kind not in ('running','soccer') or b.lod==2:
            continue
        cx,cy=[sum(p)/len(p) for p in zip(*outline)]
        if kind=='running':
            b.face([(cx+(x-cx)*.745,cy+(y-cy)*.853,
                     _grade(cy+(y-cy)*.853)+.054) for x,y in outline], 'yo_field')
        else:
            r=37.8
            for sign in (1,-1):
                def edge(v,u):
                    x,y=cx+sign*v,cy+u
                    return x,y,_grade(y)+.052
                b.face([edge(r,-43),edge(r+7.5,-43),edge(r+7.5,43),edge(r,43)][::sign],'yo_track')
                row=[]
                for i in range(19):
                    a=tau*(i/36 if sign==1 else i/36+.5)
                    def pt(t):
                        x,y=cx+t*cos(a),cy+sign*43+t*sin(a)
                        return x,y,_grade(y)+.052
                    row.append((pt(r),pt(r+7.5)))
                for (a,c),(e,f) in zip(row,row[1:]):
                    b.face([a,c,f,e],'yo_track')


def _pylons(b,d,z):
    # Three skyline hints from Y21. No implied engineering geometry.
    heads=[]
    a=radians(53.)
    for x,y,height in d['pylons']:
        base = _dsm(z,x,y)
        def point(i,h):
            t=a+tau*(i+.5)*.25
            r=max(1.02,4.3-.165*h)
            return x+r*cos(t),y+r*sin(t),base+h
        steps=(-4,4,11,17,height-8,height-3,height)
        for i in range(4):
            for j,(h,t) in enumerate(zip(steps,steps[1:])):
                b.rod(point(i,h),point(i,t),.148,'yo_alloy',4)
                if b.lod<2:
                    b.rod(point(i,h),point(i+1,t),.079,'yo_alloy',4)
                    b.rod(point(i+1,h),point(i,t),.079,'yo_alloy',4)
                b.rod(point(i,t),point(i+1,t),.095,'yo_alloy',4)
        tips=[]
        for level in (height-8,height-3):
            for k in (-1,1):
                tip=_tangent(x,y,a,0,k*(6.25 if level<height-5 else 5.2),base+level)
                b.rod((x,y,base+level),tip,.145,'yo_alloy',4)
                b.rod((x,y,base+level-3.45),tip,.11,'yo_alloy',4)
                tips.append(tip)
        heads.append(tips)
    if b.lod<2:
        for first,second in zip(heads,heads[1:]):
            for c,e in zip(first,second):
                def sag(t):
                    x,y,h=[u+t*(v-u) for u,v in zip(c,e)]
                    return x,y,h-19.*t*(1-t)
                for j in range(12):
                    b.rod(sag(j/12),sag((j+1)/12),.041,'yo_window',3)


def _ground(z,lod):
    """Sample the precise terrain triangles, including the artist's grain."""
    import bpy
    terrain=bpy.data.objects.get('宜宾 · 远山与地形 GLO-30')
    n=201 if lod==2 else 601
    if terrain is None or len(terrain.data.vertices)!=n*n:
        return lambda x,y:_dsm(z,x,y)-.112
    verts=terrain.data.vertices
    def elevation(x,y):
        a=(x+3000)*(n-1)/6000
        c=(y+3000)*(n-1)/6000
        i,j=floor(a),floor(c)
        u,v=a-i,c-j
        q=i+j*n
        low,high=verts[q].co.z,verts[q+n+1].co.z
        if u>v:return low*(1-u)+high*v+(u-v)*verts[q+1].co.z
        return low*(1-v)+high*u+(v-u)*verts[q+n].co.z
    return elevation


def _verge(b,d,z):
    """Foot-of-hill access tracks and narrow broken banks along the water."""
    ground=_ground(z,b.lod)
    bank=Random(1139)
    for key,tint in [('trackweeds','#49512a'),('trackwear','#5f503b'),('trackloam','#4b4935')]:
        from campuskit import material
        material('yo_'+key,tint,.96,0)
    for path in d['paths']:
        previous=None
        for i,(x,y) in enumerate(path):
            p=path[max(i-1,0)]
            q=path[min(i+1,len(path)-1)]
            a=atan2(q[1]-p[1],q[0]-p[0])
            row=[]
            width=.87+.118*sin(i*.17)+bank.uniform(-.09,.09)
            for shift in (-width-.58,-width,0,width,width+.64):
                u,v,_=_tangent(x,y,a,0,shift,0)
                edge=abs(shift)>width
                row.append((u,v,ground(u,v)+(-.082 if edge else .118)))
            if previous:
                for j in range(4):
                    band=('yo_trackearth','yo_trackwear','yo_trackloam') if j in (1,2) else ('yo_trackweeds','yo_trackloam')
                    b.face([previous[j],row[j],row[j+1],previous[j+1]],bank.choice(band))
                if b.lod!=2:
                    for _ in range(bank.randint(0,4)):
                        shift=bank.choice((-1,1))*bank.uniform(.75,2.81)
                        u,v,_=_tangent(x,y,a,bank.uniform(-1.,1.),shift,0)
                        h=ground(u,v)
                        e=bank.uniform(.21,.69)
                        b.sphere((u,v,h+.1),(1.27*e,e,.84*e),'yo_trackweeds',5,3)
            previous=row
    rng=Random(685190062)
    for shore in d['waterlines']:
        last=None
        for (x,y),(u,v) in zip(shore,shore[1:]):
            a=atan2(v-y,u-x)
            n=max(1,round(hypot(u-x,v-y)/5.4))
            for k in range(n+1):
                if k==0 and last:continue
                tx,ty=x+(u-x)*k/n,y+(v-y)*k/n
                margin=rng.uniform(.59,1.68)
                row=[]
                for sign in (-1,0,1):
                    px,py,_=_tangent(tx,ty,a,0,sign*margin,0)
                    row.append((px,py,_grade(py)+(-.139 if sign else rng.uniform(.16,.33))))
                if last:
                    for j in range(2):
                        b.face([last[j],row[j],row[j+1],last[j+1]],'yo_verge')
                last=row


def _trees(col,lod,sites):
    import bpy,botany
    from campuskit import Kit
    if lod==2:return
    seeds={}
    rng=Random(16326)
    for x,y in sites:
        key=rng.choice(('camphor','camphor','sapling','ginkgo')),rng.randrange(2)
        if key not in seeds:
            b=Kit('大学路 · 乔木种源',col,lod=2,uv=False)
            source=botany.build(b,*key)
            seeds[key]=source.data
            bpy.data.objects.remove(source,do_unlink=True)
        obj=bpy.data.objects.new('大学路 · 行道树',seeds[key])
        col.objects.link(obj)
        k=rng.uniform(.63,.95)
        obj.location=(x,y,_grade(y)-.37)
        obj.scale=(k,k,k*rng.uniform(.96,1.17))
        obj.rotation_euler.z=rng.random()*tau


def build(plan,col,lod):
    """Build separately selectable external meshes using the shared Kit."""
    from campuskit import Kit,material
    d = _model()
    for key, tint in (('trackearth','#6e5d46'),('tactile','#cb9949'),('alloy','#778287'),('notice','#8fa0a4'),
                      ('paint','#dad7cd'),('track','#984939'),('field','#547651'),
                      ('sport','#647878'),('turf','#52746a'),('verge','#6a7650'),('sand','#948f81'),('slab','#a6a297'),('slate','#888a87'),
                      ('sky','#5e8293'),('cloud','#cccac1'),('chalk','#b5b4a5'),
                      ('taupe','#a79682'),('tile','#774436'),('window','#465960')):
        material('yo_'+key,tint,.84 if key!='window' else .29,.22 if key=='window' else 0)
    b = Kit('宜宾周边 · 外延路网与滨水',col,lod=lod)
    _layers(b,d)
    _fields(b,d)
    if lod!=2:
        _verge(b,d,plan['relief']['z'])
    b.flush()
    _trees(col,lod,d['trees'])
    b = Kit('大学路 · 站台与道路附属物',col,lod=lod)
    _road_detail(b,d)
    b.flush()
    b = Kit('宜宾周边 · 远山杆塔',col,lod=lod)
    _pylons(b,d,plan['relief']['z'])
    b.flush()
    b = Kit('宜宾周边 · 科研院落与毗邻校舍',col,lod=lod)
    _buildings(b,d,plan['relief']['z'])
    b.flush()
