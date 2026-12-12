"""Close finishes in the student activity centre, local facade coordinates.

The polished, dark lobby floor, pale stone, aluminium casings and red call
points follow the TJAD set Y03. Joint pitch, cabinet and personal objects
are interpretations. No baked light, projected photos or camera masks.
"""
from math import cos, sin, pi
from random import Random


def _mineral(b,name,colour,rough,porcelain=False):
    m=b.define(name,colour,rough)
    if not getattr(m,'node_tree',None):
        return
    p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if p is None or p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g=Graph(m.node_tree)
    pos=g.node('TexCoord',-2030,240,'局部米制坐标').outputs['Object']
    patch=g.noise(pos,2.65,3.4,-1730,620,'天然色差')
    wave=g.noise(pos,17.,2.7,-1730,214,'清洁痕')
    grain=g.noise(pos,176.,2.,-1730,-201,'细骨料')
    skew=g.vec('MULTIPLY',pos,(1.,5.,1.),-1710,-684)
    drag=g.noise(skew,11.3,4.1,-1430,-692,'表面磨痕')
    q=g.remap(grain,.36,.73,.63,1.37,-1410,180)
    r=g.remap(patch,.17,.74,.79,1.13,-1410,491)
    a=g.mix(m.diffuse_color,q,.91,-1100,482,'MULTIPLY')
    a=g.mix(a,r,.76,-850,482,'MULTIPLY')
    ao=g.node('AmbientOcclusion',-1150,801,'柱脚沉尘')
    ao.inputs['Distance'].default_value=.187
    ao.samples=3
    contact=g.remap(ao.outputs['AO'],.33,1.,.47,1.,-805,810)
    g.set(p.inputs['Base Color'],g.mix(a,contact,.79,-495,560,'MULTIPLY'))
    grit=g.mix(wave,drag,.33,-1040,-394)
    marks=g.remap(grit,.49,.67,0.,.099,-795,-410)
    dry=g.remap(patch,.27,.68,.67*rough,1.31*rough,-1030,-121)
    worn=g.op('ADD',dry,marks,-560,-95)
    g.set(p.inputs['Roughness'],worn)
    # Each slab has a subtly rippled polished plane and an independent grain
    # relief. A partial wax film loses specular coherence where worn.
    long=g.bump(patch,.28,.0027,-809,-672,'平整度公差')
    bump=g.bump(grain,.23,.000102,-551,-646,'细磨纹理')
    g.set(bump.node.inputs['Normal'],long)
    g.set(p.inputs['Normal'],bump)
    g.set(p.inputs['Coat Normal'],long)
    g.set(p.inputs['Coat Roughness'],g.op('MULTIPLY',worn,.78,-366,-339))
    if porcelain:
        g.set(p.inputs['Coat Weight'],.38)
        g.set(p.inputs['IOR'],1.55)
    else:
        g.set(p.inputs['Coat Weight'],.105)
        g.set(p.inputs['Subsurface Weight'],.034)
        g.set(p.inputs['Subsurface Scale'],.0025)


def _plate(f,x,y,z,w,d,m,thick=.012,bevel=.0018,tilt=0.):
    """Single rebated slab. z is the finished walking surface."""
    points=[]
    for inset,height in ((0.,-thick),(0.,-bevel),(bevel,0.)):
        for i,j in ((-1,1),(1,1),(1,-1),(-1,-1)):
            points.append(f.pt(x+i*(w*.5-inset),y+j*(d*.5-inset),z+height+i*tilt))
    faces=[(3,2,1,0),(8,9,10,11)]
    faces.extend((k+i,k+(i+1)%4,k+(i+1)%4+4,k+i+4) for k in (0,4) for i in range(4))
    f.b.mesh(points,faces,m)


def stonework(f,width,back,floor):
    """Real seams between large polished slabs, including the window bench."""
    finishes=[('#504f50',.057),('#514e4d',.078),('#494747',.041),
              ('#525152',.132),('#4a4847',.064),('#494748',.098)]
    for i,(colour,rough) in enumerate(finishes):
        _mineral(f.b,'room_lobby_granite'+str(i),colour,rough,True)
    _mineral(f.b,'room_lobby_sill','#bcbab3',.235)
    _mineral(f.b,'room_lobby_edge','#a09d95',.305)
    f.b.define('room_lobby_caulk','#454445',.802)
    f.b.define('room_lobby_alloy','#a7abae',.232,.88)
    f.b.define('room_lobby_wax','#544e46',.44)
    # Carry the substrate all the way through the envelope. Retain the same
    # finished level as the rest of the lower landing and its first tread.
    f.box(0,-back*.5,floor-.136,width,back,.263,'room_lobby_caulk')
    rng=Random('Y03 internal ashlar')
    cols=round(width/.8)
    rows=round((back-2.68)/.8)
    pitch=width/cols
    deep=(back-2.68)/rows
    for i in range(cols):
        x=-width/2+(i+.5)*pitch
        for j in range(rows):
            y=-2.68-(j+.5)*deep
            t=rng.choice((0,1,2,3,4,5,0,2,4))
            _plate(f,x,y,floor+.0015,pitch-.0034,deep-.0034,'room_lobby_granite'+str(t),
                   tilt=rng.uniform(-.00055,.00055))
    # Existing solid sill (plaster in yibin_facades) terminates at depth
    # 2.67 m and floor + 0.17 m on the full height curtain wall.
    n=round(width/1.21)
    step=width/n
    f.box(0,-1.391,floor+.176,width,2.611,.017,'room_lobby_caulk')
    f.box(0,-2.682,floor+.092,width,.023,.169,'room_lobby_caulk')
    for j in range(n):
        x=(j+.5)*step-width/2
        _plate(f,x,-1.402,floor+.206,step-.004,2.644,'room_lobby_sill',.026,.004)
        f.box(x,-2.697,floor+.104,step-.005,.012,.144,'room_lobby_edge')
    # Silicone, shoe and a recessed vent slot. Leave breaks at expansion
    # joints. A small band follows the sill, never across either stair.
    f.box(0,-2.703,floor+.022,width,.009,.013,'room_lobby_alloy')
    f.box(0,-.101,floor+.223,width,.044,.051,'room_rail')
    for i in range(13):
        x=width*((i+.5)/13-.5)
        if -10.8<x<-3.6:
            continue
        f.box(x,-.336,floor+.208,1.91,.127,.003,'room_lobby_caulk')
        for j in range(8):
            f.box(x,-.336+(j-3.5)*.015,floor+.211,1.90,.008,.005,'room_lobby_alloy')
        for s in (-1,1):
            f.box(x+.937*s,-.336,floor+.212,.031,.13,.008,'room_lobby_alloy')


def fittings(f,width,back,floor,deck,left,low):
    """Glass shoe fixings and the transition onto the returned flight."""
    for j in range(1,8):
        x=width*(j/8-.5)
        y=-back*.708
        # Split brushed collar with two lapped halves and recessed screws.
        for sign in (-1,1):
            f.box(x+sign*.247,y,floor+.086,.003,.006,.131,'room_gasket')
            for dz in (.049,.128):
                f.line((x+sign*.246,y+.018,floor+dz),(x+sign*.251,y+.018,floor+dz),
                       .0047,'room_lobby_alloy',8)
        f.b.cylinder(f.pt(x,y,floor+.009),.259,.012,'room_lobby_caulk',80)
        f.b.cylinder(f.pt(x,y,floor+.029),.253,.007,'room_lobby_alloy',80)
    for sign in (-1,1):
        x=left+sign*.955
        for k in range(1,6):
            t=k/6
            y=-2.407-3.983*t
            z=low+(floor-low)*t
            if z-.463>floor:
                f.box(x+sign*.002,y,z-.197,.005,.009,.525,'room_grout')
            f.line((x,y,z-.041),(x+sign*.012,y,z-.041),.018,'room_lobby_alloy',8)
        for dz,mat in ((-.387,'room_grout'),(-.435,'room_lobby_alloy')):
            f.line((x,-2.407,low+dz),(x,-6.39,floor+dz),.007,mat,6)
        for i in range(8):
            t=(2*i+.5)/16
            y=-2.407-3.982*t
            z=low-(low-floor)*t
            f.box(left+sign*.894,y,z+.048,.077,.068,.085,'room_lobby_alloy')
            f.line((left+sign*.896,y,z+.582),(left+sign*.932,y,z+.582),.017,'silver',8)
    for j in range(16):
        z=low-(low-floor)*(j+1)/16
        y=-2.407-3.982*(j+1)/16
        f.box(left,y+.009,z+.027,1.787,.019,.006,'room_guide')
    # Light exposed joint between the flat landing and the enclosure panel.
    west=left-.916
    for j in range(1,4):
        y=-2.56+j*1.118
        f.box(west-.002,y,low-.312,.004,.009,.887,'room_grout')
    f.box(west-.003,-.324,low-.682,.009,4.462,.015,'room_lobby_alloy')
    for j in range(8):
        x=width*((j+.5)/8-.5)
        if j not in (0,2,5,7):
            continue
        y=-back+.30
        f.box(x+.996,y+.086,floor+1.547,.236,.067,.159,'room_lobby_alloy')
        f.box(x+.996,y+.121,floor+1.551,.216,.007,.141,'room_guide')
        f.box(x+.996,y+.126,floor+1.532,.132,.004,.008,'room_ceiling')
        f.box(x+1.117,y+.078,floor+1.129,.098,.057,.097,'white')
        if j in (2,5):
            f.box(x-.986,y+.103,floor+1.329,.123,.111,.133,'sign')
            f.box(x-.986,y+.161,floor+1.345,.078,.012,.063,'red')
            f.box(x-.986,y+.162,floor+1.298,.073,.011,.014,'room_ceiling')
            f.box(x-1.261,y+.095,floor+.385,.362,.092,.151,'room_lobby_alloy')
            f.box(x-1.261,y+.146,floor+.385,.338,.017,.127,'room_guide')
            for s in (-1,1):
                f.line((x-1.373,y+.158,floor+.385),(x-1.325,y+.158,floor+.385+s*.035),
                       .007,'room_ceiling')
            f.line((x-1.372,y+.158,floor+.385),(x-1.253,y+.158,floor+.385),.007,'room_ceiling')
    # A student's things on the interior sill, firmly on the solid stone.
    # The return to the gallery passes well to the west of this bay.
    if not f.lod:
        from yibin_rooms import _study_finishes, _PersonalItems
        _study_finishes(f.b)
        f.b.define('room_ink','#444f74',.513)
        f.b.define('room_latch','#a1a2a0',.218,.72)
        f.b.define('room_red','#903831',.418)
        f.b.define('room_steel','#494d51',.291,.414)
        z=floor+.206
        _PersonalItems(f,-1.86,-2.29,z,-2.18).backpack(False)
        _PersonalItems(f,-1.218,-2.389,z,-.151).volume('jade',.024)
        _PersonalItems(f,-1.196,-2.399,z+.025,.167).volume('rust',.019)
        _PersonalItems(f,-1.497,-2.33,z,.73).bottle('tea')
        _PersonalItems(f,-.558,-2.516,z,.066).notebook(Random(1701))
