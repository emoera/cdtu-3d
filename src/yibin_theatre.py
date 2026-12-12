"""Student activity centre, audience volume. Local X faces the stage.

The radial seat layout comes from Y03/002. Heights of risers, wall panels,
ceiling shells and lighting are working estimates from the two interior views.
"""
import json
from math import sin, cos, atan2, hypot, sqrt, pi
from pathlib import Path
from random import Random

import bpy
from campuskit import Kit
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
    for m,c,r in (('carpet','8c8a8b',.96),('nosing','c1bcb4',.54),
                  ('recess','262127',.8),('oyster','f0ece5',.57),('back','514740',.72),
                  ('return','a98265',.55),('door','987259',.6),('grille','302d2b',.76),
                  ('display','15161a',.27),('frame','4d4543',.36),('window','607074',.27)):
        b.define('theatre_'+m,'#'+c,r)
    for i,c in enumerate(('c39b76','c69e7e','bd9172','c59b7d','bf9674','c8a483')):
        mat=b.define(f'theatre_oak{i}','#'+c,.53)
        if b.lod<2:
            _grain(mat,False)
    if b.lod<2:
        _grain(b.mat('theatre_carpet'),True)
    for name,base,flux in (('diode','#fff6e3',18.),('cove','#ffdeab',6.4),('exit','#6dc39c',1.5)):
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
    v=g.remap(n,.12,.86,.61 if wool else .73,1.17,-710,150)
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
            b.face([(x0,lo,z),(x1,hi,z),(x3,hi,z),(x2,lo,z)],'theatre_carpet')
            if r1 is None:
                continue
            top=tier(j+1)
            aisle=j>=6 and 6.13<=abs((a+c)*.5)<=7.14
            if aisle:
                mid=(z+top)*.5
                f0,f1=at(r1-.337,a),at(r1-.337,c)
                b.face([(f0,lo,z),(f1,hi,z),(f1,hi,mid),(f0,lo,mid)],'theatre_carpet')
                b.face([(f0,lo,mid),(f1,hi,mid),(x3,hi,mid),(x2,lo,mid)],'theatre_carpet')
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
                    b.box(((x+y)*.5-.017,(lo+hi)*.5,h+.002),(.036,hypot(x-y,hi-lo),.005),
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


def _sides(b):
    rng=Random(7002)
    for s in (-1,1):
        a,c=(REAR,s*WIDTH),(3.2,s*WIDTH)
        _wall(b,*( (a,c) if s<0 else (c,a) ),rng)
        # The lips of the lighting rooms project above the lower wall.
        a,c=(3.2,s*WIDTH),(7.51,s*11.41)
        d,e=(8.85,s*10.73),(PROSCENIUM+.12,s*10.)
        _wall(b,*( (a,e) if s<0 else (e,a) ),rng)
        _line(b,a,c,7.28,1.90,.17,'frame',-s*.155)
        a1=(3.31,s*13.70)
        c1=(7.40,s*11.47)
        _line(b,a1,c1,7.28,1.75,.082,'display',-s*.271)
        _line(b,a,d,5.995,.16,.31,'return',-s*.205)
        _line(b,(7.68,s*11.68),e,7.76,13.51,.13,'return',-s*.089)
        _line(b,(8.71,s*11.29),(9.22,s*10.99),3.63,.59,.32,'grille',-s*.227)
        for x,h in ((-.8,4.68),(-10.,8.46),(-16.38,9.68)):
            b.box((x,AXIS+s*(WIDTH-.206),h),(.29,.266,.563),'theatre_grille')
        # Three interrupted warm light slots on each side, as in 007.
        for x,h,w in ((-10.5,10.75,7.1),(-2.5,12.36,5.17),(-15.,13.07,3.5)):
            b.box((x,AXIS+s*(WIDTH-.203),h),(w,.33,.13),'theatre_return')
            b.box((x,AXIS+s*(WIDTH-.315),h-.073),(w-.18,.102,.044),'theatre_cove')
        _door(b,(2.025,s*WIDTH),pi if s>0 else 0.,tier(5))
    _wall(b,(REAR,WIDTH),(REAR,-WIDTH),rng)
    for s in (-1,1):
        _door(b,(REAR,s*6.89),-pi/2,tier(22))
    # Viewing windows of the control booth and the continuous rear cornice.
    for i in range(6):
        b.box((REAR+.082,AXIS+(i-2.5)*1.616,8.49),(.107,1.614,1.263),'theatre_recess')
        b.box((REAR+.142,AXIS+(i-2.5)*1.616,8.49),(.038,1.574,1.195),'theatre_window')
    for h,len_y in ((9.76,26.52),(11.07,27.29)):
        b.box((REAR+.32,AXIS,h),(.59,len_y,.31),'theatre_oak1')
        b.box((REAR+.52,AXIS,h+.162),(.12,len_y-.12,.042),'theatre_cove')


def _soffit(b):
    # Hanging plaster sails. A narrow black track separates the two banks.
    # The rolled edges face down into the house, as seen from the side aisle.
    n,k=(15,8) if b.lod==2 else (54,24)
    def pt(u,v,i,side):
        x=REAR-.18+(PROSCENIUM+.31-REAR)*u
        along=sin(pi*u)
        seam=.95*sin(pi*(u-.2))-.46
        y=seam*(1.-v*.30) + side*(.20+i*4.70+4.675*v)
        z=13.08+1.21*along+.52*u+.19*i+.47*(1.-sin(v*pi))+.19*cos(u*2.2*pi+v+i)
        return x,AXIS+y,z
    b.box((-3.75,AXIS,15.91),(30.46,28.44,.16),'theatre_recess')
    for side in (-1,1):
        for i in range(3):
            vertices=[pt(x/n,y/k,i,side) for x in range(n+1) for y in range(k+1)]
            faces=[]
            for x in range(n):
                for y in range(k):
                    j=x*(k+1)+y
                    corners=(j,j+1,j+k+2,j+k+1)
                    faces.append(corners if side==1 else corners[::-1])
                for y in (0,k):
                    a=vertices[x*(k+1)+y]
                    c=vertices[(x+1)*(k+1)+y]
                    b.face([a,c,(*c[:2],c[2]+.29),(*a[:2],a[2]+.29)],'theatre_oyster')
            b.mesh(vertices,faces,'theatre_oyster')
            for col in (.26,.74):
                for j in range(10):
                    u=(j+.6+(col-.5)*.3)/10
                    x,y,z=pt(u,col,i,side)
                    if abs(y-AXIS)>13.1 or (x>6.8 and i==2):
                        continue
                    if b.lod<2:
                        b.cylinder((x,y,z-.028),.112,.073,'theatre_frame',12)
                        b.cylinder((x,y,z-.067),.085,.008,'theatre_diode',12)
                    else:
                        b.box((x,y,z-.06),(.161,.161,.067),'theatre_diode')


def _light(b,x,y,z,power,width,depth):
    data=bpy.data.lights.new('大礼堂 · 间接光','AREA')
    data.shape='RECTANGLE'
    data.energy=power
    data.color=(.869,.922,1.)
    data.size=width
    data.size_y=depth
    lamp=b.link(bpy.data.objects.new(data.name,data))
    lamp.location=(x,AXIS+y,z)
    return lamp


def build(parent,collection,lod):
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
                _light(b,x,y,12.32,417.,3.5,2.75)
        _light(b,15.2,0.,BASE+7.82,257.,2.,8.)
        # Broad uplight represents the indirect spill from the cornice.
        for x in (-13.,-3.5,5.5):
            lamp=_light(b,x,0.,10.64,292.,7.82,17.)
            lamp.rotation_euler.x=pi
            lamp.data.color=(.80,.89,1.)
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
