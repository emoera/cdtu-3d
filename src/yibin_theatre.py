"""Student activity centre, audience volume. Local X faces the stage.

The radial seat layout comes from Y03/002. Heights of risers, wall panels,
ceiling shells and lighting are working estimates from the two interior views.
"""
import json
from math import sin, cos, atan2, hypot, sqrt, pi
from pathlib import Path
from random import Random

from yibin_lake_section import SILL

PLAN = json.loads((Path(__file__).resolve().parents[1] / 'data/yibin/theatre.json').read_text())
CX, AXIS = PLAN['centre_xy']
ROWS = PLAN['rows']
PITCH = PLAN['pitch_m']
REAR = -18.77
WIDTH = 13.76
PROSCENIUM = 11.02
BASE = SILL-.75
TOP = 16.48
STRIPS = ((-5.6,9.06,10.73),(-.25,10.76,6.),(-15.,10.66,3.65))


# Inferred fixture centres on the fitted plaster shell in Y03-007.
# Fields are ribbon index, two surface coordinates and intensity class.
BULBS = (
    (0, 0.564, 0.484, 'lit'),
    (0, 0.654, 0.549, 'lit'),
    (0, 0.742, 0.626, 'dim'),
    (0, 0.828, 0.721, 'dim'),
    (0, 0.915, 0.842, 'dim'),
    (1, 0.992, 0.005, 'dim'),
    (1, 0.593, 0.121, 'diode'),
    (1, 0.689, 0.176, 'dim'),
    (1, 0.764, 0.263, 'dim'),
    (1, 0.831, 0.362, 'dim'),
    (1, 0.883, 0.464, 'dim'),
    (1, 0.947, 0.555, 'dim'),
    (1, 0.585, 0.697, 'diode'),
    (1, 0.694, 0.725, 'dim'),
    (1, 0.799, 0.770, 'dim'),
    (1, 0.890, 0.804, 'dim'),
    (1, 0.963, 0.828, 'dim'),
    (1, 0.992, 0.841, 'dim'),
    (2, 0.592, 0.147, 'lit'),
    (2, 0.695, 0.139, 'diode'),
    (2, 0.768, 0.116, 'dim'),
    (2, 0.812, 0.104, 'dim'),
    (2, 0.852, 0.093, 'dim'),
    (2, 0.914, 0.079, 'dim'),
    (2, 0.601, 0.354, 'lit'),
    (2, 0.701, 0.338, 'diode'),
    (2, 0.771, 0.293, 'dim'),
    (2, 0.807, 0.268, 'dim'),
    (2, 0.844, 0.246, 'dim'),
    (2, 0.916, 0.231, 'lit'),
    (3, 0.632, 0.352, 'lit'),
    (3, 0.718, 0.327, 'diode'),
    (3, 0.796, 0.301, 'dim'),
    (3, 0.865, 0.267, 'diode'),
    (3, 0.927, 0.261, 'dim'),
    (4, 0.719, 0.429, 'diode'),
    (4, 0.865, 0.324, 'dim'),
)


def tier(i):
    # One transverse landing behind row 6. The two rear doors meet the
    # higher lobby almost a storey above the front of the auditorium.
    if i<6:
        return BASE+.15*i
    n=i-6
    return SILL+.257*n+(.033625/16)*n*n


def layout():
    """Yield row, block, kind, X, Y, Z, angle. One arm between adjacent pairs."""
    for i,(r,m,w,offset) in enumerate(ROWS):
        for block,n,a in ((0,m,-.5*(m-1)*PITCH),(-1,w,-offset-(w-1)*PITCH),(1,w,offset)):
            for j in range(2*n+1):
                angle=(a+(j-1)*.5*PITCH)/r
                yield (i,block,'chair' if j%2 else 'arm',
                       CX-r*cos(angle),AXIS+r*sin(angle),tier(i),-angle)


def _palette(b):
    for m,c,r in (('carpet','8d8e94',.96),('nosing','cbc8c5',.74),('aisle','b1b2b6',.89),
                  ('recess','262127',.8),('oyster','f0ece5',.57),('back','514740',.72),
                  ('return','a98265',.55),('door','987259',.6),('grille','302d2b',.76),
                  ('display','15161a',.27),('frame','4d4543',.36),('window','89989b',.21)):
        b.define('theatre_'+m,'#'+c,r)
    window=b.mat('theatre_window')
    glass=window.node_tree.nodes.get('Principled BSDF')
    glass.inputs['Emission Color'].default_value=(.75,.844,.775,1.)
    glass.inputs['Emission Strength'].default_value=.43
    glass.inputs['Metallic'].default_value=.40
    for i,c in enumerate(('c39b76','c69e7e','bd9172','c59b7d','bf9674','c8a483')):
        mat=b.define(f'theatre_oak{i}','#'+c,.53)
        if b.lod<2:
            _grain(mat,False)
    if b.lod<2:
        _grain(b.mat('theatre_carpet'),True)
        _grain(b.mat('theatre_aisle'),True)
    for name,base,flux in (('diode','#fbfbff',30.),('lit','#fcfdff',98.),('dim','#f7f6f0',9.),('cove','#ffefcc',17.),('exit','#6dc39c',1.5)):
        mat=b.define('theatre_'+name,base,.37)
        node=mat.node_tree.nodes.get('Principled BSDF')
        node.inputs['Emission Color'].default_value=mat.diffuse_color
        node.inputs['Emission Strength'].default_value=flux if b.lod<2 else 1.


def _grain(mat, wool):
    from lookdev import Graph
    tree=mat.node_tree
    p=tree.nodes.get('Principled BSDF')
    if p.inputs['Base Color'].is_linked:
        return
    g=Graph(tree)
    xyz=g.node('TexCoord',-1450,0,'局部坐标').outputs['Object']
    coords=g.vec('MULTIPLY',xyz,(1.,1.,1.) if wool else (1.7,1.7,28.),-1220,0)
    n=g.noise(coords,235. if wool else 4.35,3.2,-970,0,'短绒' if wool else '横向木皮')
    if wool:
        cloud=g.noise(coords,6.7,4.2,-981,-315,'行走磨耗')
        n=g.mix(n,cloud,.42,-778,-47)
    v=g.remap(n,.259 if wool else .12,.71 if wool else .86,.64 if wool else .73,1.17,-710,150)
    g.set(p.inputs['Base Color'],g.mix(tuple(mat.diffuse_color),v,1.,-425,202,'MULTIPLY'))
    g.set(p.inputs['Normal'],g.bump(n,.31,.0022 if wool else .00072,-420,-122,'表层'))


def _steps(b):
    # Every crown and every riser shares its vertices with the adjoining
    # tread. Y is sampled identically on all rows, including the two aisles.
    q=14 if b.lod==2 else 42
    ys=sorted({WIDTH*i/q for i in range(-q,q+1)}|{sign*v for sign in (1,-1) for v in (6.13,7.14)})
    def at(r,y):
        return CX-sqrt(r*r-y*y)
    radii=[(r[0]+s[0])*.5 for r,s in zip(ROWS,ROWS[1:])]
    radii[5]=ROWS[6][0]-.50
    def ring(r,y):
        return at(r,y) if r else PROSCENIUM+.06
    for j,(r0,r1) in enumerate(zip([None]+radii,radii+[None])):
        z=tier(j)
        for a,c in zip(ys,ys[1:]):
            lo,hi=AXIS+a,AXIS+c
            x0,x1=ring(r0,a),ring(r0,c)
            x2,x3=(at(r1,a),at(r1,c)) if r1 else (REAR-.06,REAR-.06)
            tread='theatre_aisle' if 6.13<=abs((a+c)*.5)<=7.14 or j==5 else 'theatre_carpet'
            b.face([(x0,lo,z),(x1,hi,z),(x3,hi,z),(x2,lo,z)],tread)
            if r1 is None:
                continue
            top=tier(j+1)
            aisle=j>=6 and 6.13<=abs((a+c)*.5)<=7.14
            if aisle:
                mid=(z+top)*.5
                f0,f1=at(r1-.337,a),at(r1-.337,c)
                b.face([(f0,lo,z),(f1,hi,z),(f1,hi,mid),(f0,lo,mid)],'theatre_carpet')
                b.face([(f0,lo,mid),(f1,hi,mid),(x3,hi,mid),(x2,lo,mid)],tread)
                for u,f,x in ((lo,f0,x2),(hi,f1,x3)):
                    if abs(abs(u-AXIS)-6.13)<1e-4 or abs(abs(u-AXIS)-7.14)<1e-4:
                        face=[(f,u,z),(f,u,mid),(x,u,mid),(x,u,z)]
                        b.face(face if (u==lo) else face[::-1],'theatre_carpet')
                z0=mid
            else:
                z0=z
            if top>z0:
                b.face([(x2,lo,z0),(x3,hi,z0),(x3,hi,top),(x2,lo,top)],'theatre_carpet')
            if aisle and b.lod!=2:
                for x,y,h in ((x2,x3,top),(f0,f1,z0)):
                    b.box(((x+y)*.5-.046,(lo+hi)*.5,h+.002),(.096,hypot(x-y,hi-lo),.005),
                          'theatre_nosing',-atan2(y-x,hi-lo))


def _line(b,a,c,z,height,depth,mat,offset=0.):
    dx,dy=c[0]-a[0],c[1]-a[1]
    l=hypot(dx,dy)
    angle=atan2(dy,dx)
    b.box(((c[0]+a[0])*.5-offset*dy/l,AXIS+(c[1]+a[1])*.5+offset*dx/l,z),
          (l,depth,height),'theatre_'+mat,angle)


def _wall(b,a,c,rng,low=BASE-.04,high=TOP):
    mid=(low+high)/2
    _line(b,a,c,mid,high-low,.19,'back' if b.lod<2 else 'oak1',-.11)
    # The broad horizontal reveals in 007 are functional acoustic breaks.
    step=.378
    for j in range(41):
        z0=max(low,BASE+j*step)
        z1=min(high,BASE+(j+1)*step-(.024 if b.lod<2 else .035))
        if z1-z0>.02:
            _line(b,a,c,(z0+z1)*.5,z1-z0,.056,'oak'+str(rng.randrange(6)),.012)


def _door(b,centre,angle,z):
    def panel(u,v,h,w,d,t,mat):
        x,y=centre
        b.box((x+u*cos(angle)-v*sin(angle),AXIS+y+u*sin(angle)+v*cos(angle),z+h),
              (w,d,t),'theatre_'+mat,angle)
    panel(0,.069,1.117,1.94,.081,2.234,'recess')
    for side in (-1,1):
        panel(.464*side,.113,1.09,.919,.065,2.16,'door')
        panel(.38*side,.154,1.46,.242,.013,.81,'frame')
        panel(.38*side,.165,1.46,.194,.018,.751,'window')
        panel(.125*side,.19,.979,.019,.045,.281,'nosing')
    panel(0,.098,2.323,.36,.079,.137,'frame')
    panel(0,.143,2.324,.30,.016,.083,'exit')


def _curve(b,side,rng):
    """Rounded returns run into the wooden side lining beside the booth."""
    r=1.38
    n=6 if b.lod==2 else 32
    for j in range(41):
        z=BASE+.378*j
        mat='theatre_oak'+str(rng.randrange(6))
        for k in range(n):
            verts=[]
            for theta in (k*pi/(2*n),(k+1)*pi/(2*n)):
                x=REAR+r-(r-.046)*cos(theta)
                y=AXIS+side*(WIDTH-r+(r-.046)*sin(theta))
                verts.extend(((x,y,z),(x,y,z+.35)))
            face=(0,2,3,1) if side==1 else (0,1,3,2)
            b.mesh(verts,[face],mat)


def _sides(b):
    rng=Random(7002)
    for s in (-1,1):
        a,c=(REAR,s*WIDTH),(3.2,s*WIDTH)
        _wall(b,*( (a,c) if s<0 else (c,a) ),rng)
        _curve(b,s,rng)
        # The lips of the lighting rooms project above the lower wall.
        a,c=(3.2,s*WIDTH),(7.51,s*11.41)
        d,e=(8.85,s*10.73),(PROSCENIUM+.12,s*10.)
        _wall(b,*( (a,e) if s<0 else (e,a) ),rng)
        _line(b,(5.89,s*12.08),(8.58,s*10.73),7.32,1.80,.17,'frame',-s*.115)
        a1=(5.93,s*12.06)
        c1=(8.54,s*10.75)
        _line(b,a1,c1,7.32,1.72,.056,'display',-s*.217)
        _line(b,(5.71,s*12.17),d,6.07,.143,.31,'return',-s*.265)
        _line(b,(8.76,s*11.09),e,7.76,13.51,.13,'return',-s*.089)
        _line(b,(8.71,s*11.29),(9.22,s*10.99),3.63,.59,.32,'grille',-s*.227)
        for x,h in ((-.25,5.18),(-7.13,7.),(-16.72,9.23)):
            b.box((x,AXIS+s*(WIDTH-.206),h),(.29,.266,.563),'theatre_grille')
        b.box((4.38,AXIS+s*(WIDTH-.775),4.38),(.88,.092,.485),'theatre_frame',-s*.448)
        if b.lod<2:
            for j in range(12):
                b.box((4.38,AXIS+s*(WIDTH-.833),4.176+.037*j),(.806,.028,.014),'theatre_nosing',-s*.448)
        # Three interrupted warm light slots on each side, as in 007.
        for x,h,w in STRIPS:
            b.box((x,AXIS+s*(WIDTH-.203),h),(w,.33,.13),'theatre_return')
            b.box((x,AXIS+s*(WIDTH-.315),h-.073),(w-.18,.102,.044),'theatre_cove')
        _door(b,(2.025,s*WIDTH),pi if s>0 else 0.,tier(5))
    _wall(b,(REAR,WIDTH),(REAR,-WIDTH),rng)
    for s in (-1,1):
        _door(b,(REAR,s*6.89),-pi/2,tier(22))
    # Viewing windows of the control booth and the continuous rear cornice.
    for i in range(6):
        b.box((REAR+.082,AXIS+(i-2.5)*1.16,9.06),(.107,1.158,1.04),'theatre_recess')
        b.box((REAR+.142,AXIS+(i-2.5)*1.16,9.06),(.038,1.115,.962),'theatre_window')
    for h,len_y in ((9.76,26.52),(11.07,27.29)):
        b.box((REAR+.32,AXIS,h),(.59,len_y,.31),'theatre_oak1')
        b.box((REAR+.52,AXIS,h+.162),(.12,len_y-.12,.042),'theatre_cove')


def _soffit(b):
    """The lens in Y03/007 looks across the raked house.

    The long black lighting track curves between acoustic ribbons running
    from side to side. Gaps, sag, fixtures and recessed carriers are inferred.
    """
    n,k=(16,9) if b.lod==2 else (52,26)
    wing=13.51
    def pt(u,v,i):
        y=wing*(2*u-1.)
        t=(2*u-1.)**2
        slot=-7.99+.342*t+1.957*t*t
        boundaries=(REAR+.017,-13.16-.34*t,slot,2.20+.62*t,7.17+.45*t,PROSCENIUM+.05)
        left,right=boundaries[i:i+2]
        if i in (2,4):
            left+=.181 if i==2 else .031
        if i in (1,3):
            right-=.181 if i==1 else .031
        x=left+(right-left)*v
        # Deepest rolls over the two banks of audience seats. The aprons
        # return towards the control room cornice and the proscenium head.
        base=(12.46,11.83,12.04,12.92,12.97)[i]
        roll=(.91,1.34,1.01,.66,.56)[i]
        z=base+1.16*(1.-t)+roll*(1.-sin(pi*v))+.18*sin(2*pi*u+1.3*i)
        return x,AXIS+y,z
    b.mat('theatre_oyster')['soft_fabric']=True
    b.box((-3.75,AXIS,15.91),(30.46,28.44,.16),'theatre_recess')
    for i in range(5):
        verts=[pt(j/n,l/k,i) for j in range(n+1) for l in range(k+1)]
        faces=[]
        for j in range(n):
            for l in range(k):
                q=j*(k+1)+l
                # A short dark bay appears over the stage flank. Do not
                # extend the recess to the centre of the auditorium.
                bay=6.1<abs(verts[q][1]-AXIS)<8.6 and 6.88<verts[q][0]<10.19
                if bay:
                    b.mesh(verts[q:q+2]+verts[q+k+1:q+k+3],[(0,2,3,1)],'theatre_recess')
                else:
                    faces.append((q,q+k+1,q+k+2,q+1))
            for l in (0,k):
                a,c=verts[j*(k+1)+l],verts[(j+1)*(k+1)+l]
                b.face([a,c,(*c[:2],c[2]+.27),(*a[:2],a[2]+.27)],'theatre_oyster')
                if l==k and i in (1,3):
                    offset=.362 if i==1 else .062
                    b.face([(x+step,y,z+.194) for (x,y,z),step in
                            ((a,0.),(c,0.),(c,offset),(a,offset))],'theatre_recess')
                    if b.lod<2 and j%2==0:
                        b.box((a[0]+offset*.5,a[1],a[2]+.114),(offset,.049,.051),'theatre_frame')
        used=sorted({v for face in faces for v in face})
        remap={v:j for j,v in enumerate(used)}
        b.mesh([verts[v] for v in used],[tuple(remap[v] for v in f) for f in faces],'theatre_oyster')
        for at in (0,n):
            for l in range(k):
                a,c=verts[at*(k+1)+l],verts[at*(k+1)+l+1]
                b.face([a,c,(*c[:2],c[2]+.23),(*a[:2],a[2]+.23)],'theatre_oyster')
                if i<3:
                    y0=a[1]+(-.104 if at==0 else .104)
                    b.face([(x,y0+step,z+.097) for (x,y,z),step in
                            ((a,-.08),(a,.08),(c,.08),(c,-.08))],'theatre_cove')
        for index,u,col,power in BULBS:
            if index!=i:
                continue
            # Only the visible bank is measured in photograph 007.
            # The corresponding opposite fixtures are mirrored estimates.
            for position in (u,1.-u):
                x,y,z=pt(position,col,i)
                if abs(y-AXIS)>13.46 or (x>7.8 and abs(y-AXIS)>10.42):
                    continue
                if b.lod<2:
                    b.cylinder((x,y,z-.006),.090,.095,'theatre_oyster',16)
                    b.cylinder((x,y,z-.062),.067,.021,'theatre_frame',16)
                    b.cylinder((x,y,z-.078),.051,.015,'theatre_'+power,16)
                else:
                    b.box((x,y,z-.052),(.098,.098,.081),'theatre_diode')


def _light(b,x,y,z,power,width,depth):
    import bpy
    data=bpy.data.lights.new('大礼堂 · 间接光','AREA')
    data.shape='RECTANGLE'
    data.energy=power
    data.color=(.827,.907,1.)
    data.size=width
    data.size_y=depth
    lamp=b.link(bpy.data.objects.new(data.name,data))
    lamp.location=(x,AXIS+y,z)
    return lamp


def build(parent,collection,lod):
    import bpy
    from campuskit import Kit
    from yibin_seating import arm,chair
    from yibin_stage import stage
    members=[]
    for name,fn in [('观众席地坪',_steps),('声学侧墙',_sides),('曲面吊顶',_soffit),
                    ('台口与侧幕',lambda kit:stage(kit,AXIS,BASE))]:
        b=Kit('大礼堂 · '+name,collection,lod,parent,uv=lod<2)
        _palette(b)
        fn(b)
        obj=b.flush()
        members.append(obj)
    if lod<2:
        for x in (-13.,-3.2,6.26):
            for y in (-8.5,0.,8.5):
                _light(b,x,y,11.45,266.,2.15,2.25)
        _light(b,15.2,0.,BASE+7.82,206.,2.,8.)
        # Broad uplight represents the indirect spill from the cornice.
        for x in (-13.,-3.5,5.5):
            lamp=_light(b,x,0.,10.64,266.,7.82,17.)
            lamp.rotation_euler.x=pi
            lamp.data.color=(.80,.89,1.)
        for side in (-1,1):
            for xx in (-14.27,-7.54,-1.19):
                lamp=_light(b,xx,side*13.586,12.38,46.,5.74,.086)
                lamp.rotation_euler.x=pi
                lamp.data.color=(1.,.853,.676)
            for x,z,w in STRIPS:
                lamp=_light(b,x,side*(WIDTH-.55),z-.158,29.,w-.33,.097)
                lamp.data.color=(1.,.87,.64)
            lamp=_light(b,-17.86,side*6.,11.39,110.,.26,10.93)
            lamp.rotation_euler.x=pi
            lamp.data.color=(1.,.804,.61)
    stock={}
    rng=Random(92007)
    for i,block,kind,x,y,z,angle in layout():
        var=rng.choices((0,1,2),(5,2,1))[0] if kind=='chair' and lod<2 else 0
        key=kind,var
        tag='座椅' if kind=='chair' else '扶手'
        if key not in stock:
            b=Kit('礼堂 · '+tag+str(var),collection,lod,parent,uv=lod<2)
            if kind=='chair':
                chair(b,var)
            else:
                arm(b)
            inst=b.flush()
            stock[key]=inst.data
        else:
            inst=b.link(bpy.data.objects.new(tag,stock[key]))
        inst.name='礼堂 %02d排 · %s · %s'%(i+1,('中','左','右')[block],tag)
        inst.location=(x,y,z)
        inst.rotation_euler.z=angle
        members.append(inst)
    return members
