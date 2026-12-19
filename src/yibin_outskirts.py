"""Off-campus Yibin context in metre AEQD coordinates, derived from OSM.
prepare() and exclude() can also run outside Blender without spatial packages.
"""
import json
from functools import lru_cache
from math import atan2, cos, floor, hypot, radians, sin, tau
from pathlib import Path
from random import Random

import yibin_east_bank as east_bank
import yibin_junctions as junctions
import yibin_lingang as lingang
import yibin_university_town as university_town

DATA = Path(__file__).resolve().parents[1] / 'data/yibin/survey/outskirts.json'


@lru_cache(maxsize=1)
def _model():
    return junctions.district(json.loads(DATA.read_text(encoding='utf8')))


def prepare(plan):
    """Blend the DSM to the building and traffic aprons before surfaces()."""
    z = plan['relief']['z']
    for i, j, h in _model()['grade']:
        z[i][j] = h
    east_bank.form_roadbed(z)
    junctions.apply(plan)
    university_town.prepare(plan)
    return plan


def exclude(x, y):
    """Vegetation exclusion, including a nominal 2 m setback for trunks."""
    if east_bank.reserved(x,y):return True
    if university_town.exclude(x,y):return True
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
    for key, z, m in (('streams',-.043,'fringe_channel'),('yards',.007,'fringe_pad'),
                      ('walks',.134,'yo_slab'), ('roads',.074,'asphalt')):
        for tri in d[key]:
            _face(b,tri,m,z)


def _buildings(b, d, z):
    import yibin_precinct as precinct
    precinct.palette(b)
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
        n = precinct.floors(ident,n)
        h = base+n*3.68
        wall = rng.choice(('yo_cloud','yo_chalk','yo_cloud','yo_taupe'))
        # Counter-clockwise footprints place the street side on each edge's right.
        ccw = g[::-1] if sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(g,g[1:]+g[:1]))<0 else g
        if kind in ('hamlet','shed'):
            top=rng.choice(('yo_slate','yo_sky','yo_tile'))
            if ident in (-13,-14,-15,-16,-21,-22,-23,-24):
                from yibin_workyard import building
                rng.random()  # Preserve _rural's pitch draw for the other settlements.
                building(b,ident,ccw,base,bottom)
                continue
            house = kind == 'hamlet' and b.lod != 2
            _rural(b,g,h,base,top,rng,house)
            if house:
                _house_walls(b,ident,ccw,n,base,bottom,wall,sample)
                continue
            for (x,y),(u,v) in zip(ccw,ccw[1:]+ccw[:1]):
                b.face([(x,y,bottom),(u,v,bottom),(u,v,h),(x,y,h)],wall)
        else:
            if ident in lingang.HIPS:
                lingang.west_wing(b,ident,ccw,roof,base,bottom)
            else:
                precinct.academic(b,ident,kind,ccw,roof,base,bottom,h,n)
                if kind!='link':lingang.roof_detail(b,ident,ccw,h)


def _tangent(x,y,a,u,v,h):
    return (x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,h)


def _rural(b, g, h, base, top, rng, house):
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
        if house:
            # Fold the roof down at both rakes and along the eave. A soffit
            # closes the narrow gap above the wall left by varying pitches.
            trim = 'precinct_oak' if top == 'yo_tile' else 'precinct_basalt'
            y1 = sign*D
            lip = h-.14
            b.face([p(-L,0,peak-.2),p(L,0,peak-.2),p(L,y1,lip-.2),p(-L,y1,lip-.2)][::-sign],trim)
            b.face([p(-L,y1,lip),p(L,y1,lip),p(L,y1,lip-.2),p(-L,y1,lip-.2)][::sign],trim)
            for end in (-1,1):
                x1 = end*L
                b.face([p(x1,0,peak),p(x1,0,peak-.2),p(x1,y1,lip-.2),p(x1,y1,lip)][::sign*end],trim)
            if b.lod == 0:
                _roof_laps(b,p,L,y1,peak,lip,top)
        elif b.lod != 2:
            b.box(p(0,sign*(depth*.5+.035),base+1.62),(length*.55,.12,1.53),'yo_window',a)
    if b.lod == 0:
        b.box(p(0,0,peak), (length+1,.18,.24), top,a)


def _roof_laps(b, p, half, run, peak, lip, top):
    """Folded seams down sheet roofs, overlapping courses across tile roofs."""
    sign = 1 if run>0 else -1
    if top == 'yo_sky':
        sheets = round(2*half/.96)
        for i in range(1,sheets):
            x = half*(2*i/sheets-1)
            rib = [p(x+dx,y,z+dz) for y,z in ((0,peak),(run,lip))
                   for dx,dz in ((-.047,0),(0,.054),(.047,0))]
            b.mesh(rib, [face[::sign] for face in ((0,1,4,3),(1,2,5,4),(3,4,5))], top)
    else:
        courses = round(hypot(run,peak-lip)/.39)
        for i in range(1,courses+1):
            t = i/courses
            lap = [p(x,run*u,peak+(lip-peak)*u+dz)
                   for u,dz in ((t-.46/courses,0),(t,.036),(t,0))
                   for x in (-half,half)]
            b.mesh(lap, [face[::sign] for face in ((0,1,3,2),(2,3,5,4),(0,2,4),(1,5,3))], top)


def _house_walls(b, ident, corners, levels, base, bottom, wall, ground):
    """Inferred low houses on WorldCover built-up cells, in survey metres."""
    from yibin_precinct import _local

    # The footprint, storeys and roof pitch share a stream with the other
    # settlements. Keep all opening choices local to this house.
    rng = Random(7521-ident)
    lengths = [hypot(u-x,v-y) for (x,y),(u,v) in zip(corners, corners[1:]+corners[:1])]
    long_edge = lengths.index(max(lengths))
    pitch = rng.uniform(3.42,4.18)
    fronts, entries = [], []
    for k, (x,y) in enumerate(corners):
        u,v = corners[(k+1)%4]
        a = atan2(v-y,u-x)
        p = _local(x,y,a)
        gable = (k-long_edge)%2
        count = max(2,round(lengths[k]/pitch))
        bay = lengths[k]/count
        fronts.append((p,a,gable,count,bay))
        # Favour an entrance near grade, usually on a long face. In the
        # hills the low side of the same plinth can stand several metres tall.
        for i in range(count):
            x0 = (i+.5)*bay
            drop = base-ground(*p(x0,-.55,0)[:2])
            score = abs(drop-.15) + .16*gable + .035*abs(i+.5-count/2)
            entries.append((drop<0,score,k,i))
    _, _, front, door = min(entries)
    for k, (p,a,gable,count,bay) in enumerate(fronts):
        length = lengths[k]
        b.face([p(0,0,bottom),p(length,0,bottom),p(length,0,base),p(0,0,base)],'precinct_warm')
        width = min(bay*.6,rng.uniform(1.31,1.73) if gable else rng.uniform(1.72,2.32))
        sill, head = rng.uniform(.82,1.07), rng.uniform(2.5,2.84)
        for floor in range(levels):
            z = base+floor*3.68
            for i in range(count):
                x = (i+.5)*bay
                entry = (k,i,floor) == (front,door,0)
                outer = [p(s,0,t) for s,t in ((i*bay,z),((i+1)*bay,z),
                                               ((i+1)*bay,z+3.68),(i*bay,z+3.68))]
                if not entry and rng.random() < (.24 if gable else .09):
                    b.face(outer,wall)
                    continue
                w, lo, hi = (1.58,.045,2.55) if entry else (width,sill,head)
                fill = ('precinct_oak' if entry else
                        'precinct_pane'+str(rng.choice((0,1,1,2,3,4))))
                opening = [(x-w/2,z+lo),(x+w/2,z+lo),(x+w/2,z+hi),(x-w/2,z+hi)]
                rim = [p(s,0,t) for s,t in opening]
                pane = [p(s,.18,t) for s,t in opening]
                faces = [(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
                b.mesh(outer+rim,faces,wall)
                b.mesh(rim+pane,faces,'precinct_basalt')
                b.face(pane,fill)
                if entry:
                    b.box(p(x,-.51,z+hi+.21),(w+.65,1.06,.15),'precinct_flashing',a)
                    # Stay inside the 2 m planting setback. Re-sample at
                    # each possible foot of the stair before dividing the rise.
                    for steps in range(1,6):
                        edge = .55+(steps-1)*.3
                        rise = (z+.03-ground(*p(x,-edge,0)[:2]))/steps
                        if rise <= .18:
                            break
                    for j in range(steps):
                        d = .55+j*.3
                        step = z+.03-j*rise
                        run = .56 if not j else .3
                        b.box(p(x,run/2-d,(bottom+step)/2),(w+.42,run,step-bottom),'precinct_screed',a)
                elif b.lod == 0:
                    b.box(p(x,0,z+lo-.035),(w+.16,.34,.1),'precinct_rib',a)
                    if w>1.6:
                        b.box(p(x,.14,z+(hi+lo)/2),(.081,.096,hi-lo),'precinct_flashing',a)


def _road_detail(b,d):
    # Street paint and staggered lamps on University Road. Existing short
    # approach roads already have paint and vehicles from the campus plan.
    from campuskit import Kit
    parked = Kit('校外公路 · 静帧车流', b.collection, lod=b.lod)
    rng = Random(12407592405)
    gaps = junctions.clearances(d['axes'])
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
                if width<10 or b.lod==2 or (east and py>-543):
                    continue
                if any(hypot(px-u,py-v)<r for u,v,r in gaps[ident]):continue
                for off in (-2.05,2.05):
                    verts = [_tangent(px,py,a,ds,off+dt,0) for ds,dt in
                             ((-1.67,-.08),(1.67,-.08),(1.67,.08),(-1.67,.08))]
                    b.face([(X,Y,_grade(Y)+.084) for X,Y,H in verts],'yo_paint')
                if not (east and py>-565) and index%8 == 1 and rng.random() < .54 and hypot(px,py)<1320:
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
    # Yibin ART (智轨) sleek streamlined silver-white capsule cantilevered canopy & low glass screen doors (Y67/Y68).
    x,y=anchor
    a=radians(69.62)
    def p(s,t,h):return _tangent(x,y,a,s,t,h)
    def block(s,t,h,w,d,H,m):b.box(p(s,t,h),(w,d,H),m,a)
    # Raised island platform with stone paving & tactile safety borders
    block(0,0,.128,35,5.14,.32,'yo_slab')
    for sign in (-1,1):
        block(0,2.19*sign,.30,34,.19,.03,'yo_tactile')
    # Sleek tapered central silver Y-pylons
    for j in (-11,-5.5,0,5.5,11):
        block(j,0,1.98,.22,.34,3.45,'yo_art_silver')
        for k in (-1,1):
            b.rod(p(j,0,2.92),p(j,2.08*k,3.74),.065,'yo_art_silver',5)
    # Streamlined rounded-pill silver-white capsule canopy (32 m x 4.9 m, thin aerodynamic edge profile)
    r_cap = 2.45
    straight = 13.5  # total length = 2*straight + 2*r_cap = 31.9 m
    n_arc = 10 if b.lod != 2 else 6
    ring_2d = []
    for k in range(n_arc + 1):
        th = -tau * 0.25 + (tau * 0.5) * k / n_arc
        ring_2d.append((straight + r_cap * cos(th), r_cap * sin(th)))
    for k in range(n_arc + 1):
        th = tau * 0.25 + (tau * 0.5) * k / n_arc
        ring_2d.append((-straight + r_cap * cos(th), r_cap * sin(th)))
    z_bot, z_mid, z_top = 3.74, 3.88, 3.98
    m_pts = len(ring_2d)
    # Aerodynamic beveled capsule shell (slightly inset soffit + crisp bright rim + gently domed crown)
    top_v = [p(u * 0.96, v * 0.92, z_top) for u, v in ring_2d]
    rim_v = [p(u, v, z_mid) for u, v in ring_2d]
    bot_v = [p(u * 0.93, v * 0.86, z_bot) for u, v in ring_2d]
    c_top = p(0, 0, z_top + 0.09)
    c_bot = p(0, 0, z_bot - 0.03)
    for i in range(m_pts):
        j = (i + 1) % m_pts
        b.face([rim_v[i], rim_v[j], top_v[j], top_v[i]], 'yo_art_edge')
        b.face([bot_v[i], bot_v[j], rim_v[j], rim_v[i]], 'yo_art_silver')
        b.face([top_v[i], top_v[j], c_top], 'yo_art_silver')
        b.face([bot_v[j], bot_v[i], c_bot], 'yo_art_soffit')
    # Low translucent glass platform screen doors along both boarding edges + slim route totems
    if b.lod != 2:
        for side in (-1, 1):
            for u in (-11.2, -5.6, 0.0, 5.6, 11.2):
                block(u, side * 2.02, 0.96, 3.4, 0.06, 1.32, 'yo_art_glass')
                block(u, side * 2.02, 1.64, 3.45, 0.09, 0.07, 'yo_art_silver')
                for ds in (-1.72, 1.72):
                    block(u + ds, side * 2.02, 0.98, 0.08, 0.10, 1.38, 'yo_alloy')
        for u in (-8.2, -2.7, 2.7, 8.2):
            block(u, 0, 0.70, 3.1, 0.92, 0.08, 'yo_art_silver')
            for ds in (-1.1, 1.1):
                block(u + ds, 0, 0.46, 0.09, 0.86, 0.42, 'yo_alloy')
        for u in (-14.5, 14.5):
            block(u, 0, 1.55, 0.18, 0.72, 2.55, 'yo_art_silver')
            block(u, 0, 2.15, 0.22, 0.62, 1.05, 'yo_art_glass')


def _fields(b,d):
    for ident,kind,outline in d['fields']:
        mat = {'running':'yo_track','soccer':'yo_field','basketball':'yo_sport'}.get(kind,'yo_turf')
        if sum(x*v-y*u for (x,y),(u,v) in zip(outline,outline[1:]+outline[:1]))<0:
            outline=outline[::-1]
        if ident in lingang.FIELDS:
            lingang.field(b,_grade,ident,outline)
            continue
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


def _verge(b,d,lingang_shore):
    """Broken banks along the water. The hillside paths share the ridge mesh shader."""
    rng=Random(685190062)
    for shore in d['waterlines']:
        last=None
        for (x,y),(u,v) in zip(shore,shore[1:]):
            # Keep the original random draws even on replaced banks, so
            # meadows and waterways elsewhere retain their exact geometry.
            detailed = shore is lingang_shore or east_bank.meadow_bank((x,y),(u,v))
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
                if last and not detailed:
                    for j in range(2):
                        b.face([last[j],row[j],row[j+1],last[j+1]],'yo_verge')
                last=row


def _trees(col,lod,sites,ground):
    import bpy,botany
    from campuskit import Kit
    if lod==2:return
    seeds={}
    rng=Random(16326)
    for x,y in sites:
        key=rng.choice(('camphor','camphor','sapling','ginkgo')),rng.randrange(2)
        if key not in seeds:
            b=Kit('大学路 · 乔木种源',col,lod=1,uv=False)
            source=botany.build(b,*key)
            seeds[key]=source.data
            bpy.data.objects.remove(source,do_unlink=True)
        obj=bpy.data.objects.new('大学路 · 行道树',seeds[key])
        col.objects.link(obj)
        k=rng.uniform(.94,1.49) if x<100 and y<-430 else rng.uniform(.63,.95)
        obj.location=(x,y,ground(x,y)-.23)
        obj.scale=(k,k,k*rng.uniform(.96,1.17))
        obj.rotation_euler.z=rng.random()*tau


def build(plan,col,lod):
    """Build separately selectable external meshes using the shared Kit."""
    from campuskit import Kit,material
    d = _model()
    for key, tint in (('trackearth','#6e5d46'),('tactile','#cb9949'),('alloy','#778287'),('notice','#8fa0a4'),
                      ('paint','#dad7cd'),('track','#984939'),('field','#547651'),
                      ('sport','#647878'),('turf','#52746a'),('verge','#6a7650'),('sand','#948f81'),('slab','#7d7971'),('slate','#888a87'),
                      ('sky','#5e8293'),('cloud','#cccac1'),('chalk','#b5b4a5'),
                      ('taupe','#a79682'),('tile','#774436'),('window','#465960'),
                      ('art_silver','#e2e6ea'),('art_edge','#f2f5f7'),('art_soffit','#b9c0c7'),('art_glass','#8fb0be')):
        rough = .29 if key in ('window','art_glass') else (.32 if key in ('art_silver','art_edge') else .84)
        metal = .22 if key in ('window','art_glass') else (.52 if key in ('art_silver','art_edge') else 0)
        material('yo_'+key,tint,rough,metal)
    b = Kit('宜宾周边 · 外延路网与滨水',col,lod=lod)
    import yibin_precinct_edge as edge
    edge.palette(b)
    lingang.palette(b)
    _layers(b,d)
    _fields(b,d)
    if lod!=2:
        import yibin_lingang_bank
        shore = yibin_lingang_bank.waterline(d['waterlines'])
        _verge(b,d,shore)
    b.flush()
    import yibin_precinct as precinct
    b = Kit('邻校 · 院落与水道',col,lod=lod)
    precinct.palette(b)
    extra = precinct.yards(b,_grade,exclude)
    b.flush()
    ground=_ground(plan['relief']['z'],lod)
    b = Kit('邻校 · 道路界面与工地',col,lod=lod)
    edge.build(b,_grade,ground,exclude,extra)
    b.flush()
    b = Kit('大学路 · 滨水场地与外延道路',col,lod=lod)
    east_bank.build(b,d,_grade,ground,extra)
    b.flush()
    if lod!=2:
        # Match field margins to the final lowland cover and lawn perimeter.
        import yibin_meadow
        yibin_meadow.build(plan,col,lod,d['waterlines'])
        if shore:
            yibin_lingang_bank.build(col,lod,shore,ground)
    b = Kit('邻校 · 临港一期校园与看台',col,lod=lod)
    lingang.grounds(b,_grade,ground,exclude,extra)
    b.flush()
    _trees(col,lod,d['trees']+extra,ground)
    b = Kit('大学路 · 站台与道路附属物',col,lod=lod)
    _road_detail(b,d)
    b.flush()
    b = Kit('宜宾周边 · 远山杆塔',col,lod=lod)
    _pylons(b,d,plan['relief']['z'])
    b.flush()
    b = Kit('宜宾周边 · 科研院落与毗邻校舍',col,lod=lod)
    _buildings(b,d,plan['relief']['z'])
    b.flush()
    university_town.build(plan,col,lod,ground)
