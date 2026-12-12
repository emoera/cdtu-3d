"""Yibin campus landmarks, modelled in metres around each asset's centre.

The camera-independent library is made of a glazed core, an offset podium, a
pierced rainscreen with deep returns and two discontinuous ribbons of glass.
See docs/yibin/landmarks.md for the photo key and limits of the reconstruction.
"""
from math import cos, sin, pi, atan2, hypot
from random import Random

# Ceramic, limestone, anodized bronze and differently tinted sealed glazing.
_FACE = ('yb_lime', 'yb_lime', 'yb_ivory', 'yb_lime', 'yb_sand')
_GLASS = ('glass_yb_blue', 'glass_yb_tea', 'glass_yb_blue', 'glass_yb_smoke')
_PALETTE = {
    'yb_lime': ('#e2ded2', .60, 0),
    'yb_ivory': ('#ece9df', .64, 0),
    'yb_sand': ('#d4cfc1', .65, 0),
    'yb_marble': ('#f0ece4', .30, .03),
    'yb_shadow': ('#8e8779', .68, 0),
    'yb_clay': ('#b96337', .54, .03),
    'yb_copper': ('#db8a56', .32, .47),
    'yb_brass': ('#efad3e', .184, .802),
    'yb_oxide': ('#452d26', .71, .24),
    'yb_brown': ('#503e32', .51, .15),
    'glass_yb_blue': ('#264755', .13, .35),
    'glass_yb_tea': ('#305362', .18, .37),
    'glass_yb_lake': ('#698ca1', .13, .31),
    'glass_yb_pale': ('#99afbc', .17, .28),
    'yb_fins': ('#758389', .34, .45),
    'glass_yb_smoke': ('#1d3542', .14, .41),
    'yb_glasscap': ('#507178', .16, .41),
    'yb_frame': ('#273a40', .32, .62),
    'yb_sedge': ('#728244', .86, 0),
    'yb_hedge': ('#42591e', .87, 0),
    'yb_leaf': ('#628032', .86, 0),
    'yb_leaftip': ('#829c3b', .79, 0),
    'yb_marigold': ('#f6b822', .74, 0),
    'yb_yellow': ('#ffee66', .67, 0),
}


_ROOMS = {**{'glass_room'+str(i): (c,.16,.33) for i,c in
             enumerate(('#8aa8af','#73969f','#62838e','#486978','#365766'))},
          'yb_stacks': ('#614d3a',.66,0),
          'yb_wall': ('#90887b',.74,0),
          'yb_floor': ('#898680',.37,.07),
          'yb_drape': ('#b7b4a4',.79,0),
          'yb_blackout': ('#726659',.87,0),
          'yb_pale': ('#c1c2b8',.81,0),
          'yb_book1': ('#8e4031',.79,0),
          'yb_book2': ('#466353',.73,0),
          'yb_book3': ('#294554',.74,0),
          'yb_warm': ('#ffdea2',.39,.11),
          'yb_cool': ('#deefff',.36,.11),
          'yb_screen': ('#69b7ca',.24,.27),
          'yb_diode': ('#78e8a5',.37,.1),
          'yb_rubber': ('#1c2728',.63,.08),
          'yb_canopy': ('#9e522e',.47,.46),
          'yb_soffit': ('#c1aa91',.32,.28),
          'yb_edge': ('#736b60',.51,.08),
          'yb_strata': ('#e5e1d8',.42,.03),
          'yb_petal': ('#eca139',.75,0),
          'yb_hardy': ('#273d16',.84,0),
          'yb_chartreuse': ('#a4ad43',.86,0),
          'yb_olive': ('#687735',.81,0),
          'yb_bud': ('#c4630b',.81,0),
          'yb_goldedge': ('#9f671f',.34,.64),
          'yb_coin': ('#be8151',.35,.57)}


def _palette(b):
    for k,spec in {**_PALETTE,**_ROOMS}.items():
        mat=b.define(k,*spec)
        if k in ('yb_warm','yb_cool','yb_screen','yb_diode') and b.lod<2:
            p=mat.node_tree.nodes.get('Principled BSDF')
            if p:
                p.inputs['Emission Color'].default_value=mat.diffuse_color
                p.inputs['Emission Strength'].default_value={
                    'yb_warm':1.286,'yb_cool':1.542,'yb_screen':.24,'yb_diode':.48}[k]


def _travertine(b):
    """Gate and medallion stone with mineral bands, fine pores and vertical runoff."""
    if b.lod>=2:
        return
    from lookdev import Graph
    m=b.mat('yb_strata')
    p=m.node_tree.nodes.get('Principled BSDF')
    if not p or p.inputs['Base Color'].is_linked:
        return
    g=Graph(m.node_tree)
    pos=g.node('TexCoord',-2070,330,'米制石板坐标').outputs['Object']
    xyz=g.node('SeparateXYZ',-1870,-650)
    g.set(xyz.inputs[0],pos)
    stone=g.vec('MULTIPLY',pos,(.48,.67,2.27),-1800,480)
    bands=g.noise(stone,1.48,5.2,-1530,560,'矿脉与晶粒')
    face=g.mix((.562,.543,.496,1),(.936,.925,.883,1),
               g.remap(bands,.239,.766,.01,1,-1290,590),-969,600)
    stain=g.vec('MULTIPLY',pos,(3.32,2.87,.46),-1790,20)
    drips=g.noise(stain,2.45,4,-1520,-90,'檐口雨痕')
    streak=g.remap(drips,.414,.735,.0165,.28,-1190,-20)
    foot=g.remap(xyz.outputs['Z'],.28,1.29,1.36,.397,-1300,-494,'石脚积尘')
    weather=g.op('MULTIPLY',streak,foot,-870,-75)
    face=g.mix(face,(.28,.211,.174,1),weather,-637,381,'MULTIPLY','自然风化')
    grain=g.noise(pos,86,2.9,-931,-490,'细微石孔')
    bump=g.bump(grain,.34,.0018,-371,-480,'石材微表面')
    g.set(p.inputs['Base Color'],face)
    g.set(p.inputs['Normal'],bump)
    g.set(p.inputs['Roughness'],g.remap(bands,.218,.85,.219,.568,-441,-86))


def _pane(f,a,c,bot,top,depth,mat=1,splay=0):
    """Thin panes: one interface only, to avoid doubling optical density."""
    if c<=a+.002:
        return
    name='glass_room'+str(mat) if isinstance(mat,int) else mat
    f.b.face([f.pt(a,depth,bot),f.pt(c,depth+splay,bot),
              f.pt(c,depth+splay,top),f.pt(a,depth,top)],name)


def _bookcase(f,x,y,z,w,h,rng):
    shelves=max(3,round(h/.396))
    f.box(x,y+.147,z+h*.5,w,.055,h,'yb_blackout')
    for s in (-1,1):
        f.box(x+s*(w*.5-.025),y,z+h*.5,.051,.391,h,'yb_stacks')
    for i in range(shelves):
        z0=z+i*h/shelves
        f.box(x,y,z0+.023,w,.407,.047,'yb_stacks')
        count=9 if f.b.lod==0 else 4
        for j in range(count):
            if rng.random()<.17:
                continue
            height=rng.uniform(.19,min(.32,h/shelves-.03))
            material=rng.choice(('yb_book1','yb_book2','yb_book3','yb_pale','yb_wall','yb_blackout'))
            f.box(x+(w-.13)*((j+.5)/count-.5),y-.03,z0+.042+height/2,
                  (w-.15)/count,.204+rng.random()*.071,height,material)
    f.box(x,y,z+h+.005,w,.438,.059,'yb_wall')


def _workstation(f,x,y,z,seed,office=False):
    rng=Random(seed)
    for sign in (-1,1):
        f.box(x+.726*sign,y,z+.39,.062,.692,.721,'steel')
    f.box(x,y,z+.771,1.76,.795,.082,'yb_stacks')
    f.box(x+.134,y+.758,z+.416,.544,.468,.139,'yb_rubber')
    f.box(x+.134,y+.981,z+.69,.54,.094,.61,'yb_frame')
    f.box(x+.134,y+.758,z+.214,.084,.084,.418,'steel')
    f.box(x+.134,y+.758,z+.068,.508,.438,.081,'yb_frame')
    if office or rng.random()>.47:
        f.box(x+.127,y,z+.947,.098,.063,.297,'steel')
        f.box(x+.127,y,z+1.217,.664,.117,.398,'yb_rubber')
        f.box(x+.127,y-.064,z+1.217,.612,.018,.343,'yb_screen' if office and seed%3 else 'yb_frame')
        f.box(x+.103,y-.212,z+.829,.475,.167,.027,'yb_rubber')
    for j in range(2+seed%3):
        f.box(x-.537,y+.031*j,z+.836+j*.044,.292,.296,.043,
              'yb_pale' if j%2 else 'yb_book2')
    if office or f.b.lod==0:
        f.b.cylinder(f.pt(x+.593,y-.144,z+.891),.047,.166,'yb_pale',8)
        f.b.cylinder(f.pt(x+.593,y-.144,z+.981),.05,.024,'yb_frame',8)


def _reading(f,a,c,z0,z1,depth,office=False):
    """Physical floor, varied interior lighting and furnished near-window bays."""
    if abs(f.c)<.15 and not office:
        # Keep the perpendicular glazed corner open at either end.
        a=max(a,-22.58)
        c=min(c,22.58)
    if f.b.lod>=2 or c-a<1.41:
        return
    seed=round(a*13+c*19+z0*100+123*f.angle)
    rng=Random(seed)
    front=depth+.128
    back=depth+(3.78 if office else 4.36)
    width=c-a
    h=z1-z0
    center=(a+c)*.5
    f.box(center,back,z0+h*.5,width,.146,h,'yb_wall')
    f.box(center,(front+back)/2,z0+.082,width,back-front,.164,'yb_floor')
    f.box(center,(front+back)/2,z1-.187,width,back-front,.216,'yb_pale')
    n=max(1,round(width/5.02))
    for i in range(n):
        x=a+(i+.5)*width/n
        q=rng.random()
        light='yb_warm' if q<.27 else 'yb_cool' if q<.63 else 'yb_pale'
        f.box(x,front+1.17,z1-.252,1.469,.281,.079,light)
        f.box(x,front+2.94,z1-.249,1.399,.263,.065,
              'yb_cool' if i%2 else 'yb_pale')
        if width/n>3:
            xp=x-width/(2*n)+.26
            f.box(xp,front+1.176,z0+h*.5,.37,.416,h,'yb_lime')
            if i%3==0:
                f.box(xp,front+2.47,z0+h*.5,.179,2.91,h,'yb_wall')
        if not office and h>2.29 and width/n>3.4:
            _bookcase(f,x+.521,back-.324,z0+.17,2.28,min(h-.62,2.171),rng)
        if h>2.45 and (office or q>.32):
            _workstation(f,x-.288,front+1.104,z0+.166,i+seed,office)
        if i%4==2 and h>2.3 and z0<1.3 and f.c>.91:
            f.box(x+1.13,front+.541,z0+1.34,.361,.313,2.48,'yb_clay')
            f.box(x+1.13,front+.373,z0+1.67,.283,.031,.479,'yb_screen')
        # Vary the depth and colour of real roller blinds, never over doors.
        if not office and z0>1.25 and q<.41:
            drop=rng.uniform(.27,.75)*h
            f.box(x,front+.086,z1-.186-drop*.5,width/n*.7,.042,drop,
                  'yb_drape' if q>.16 else 'yb_blackout')
            f.box(x,front+.086,z1-.192-drop,width/n*.7,.069,.044,'silver')


# Right handed local (u, v, z) frame, -v points toward the observer.
class _Side:
    def __init__(self, b, xy, turn=0):
        self.b, self.xy, self.angle = b, xy, turn
        self.c, self.s = cos(turn), sin(turn)

    def pt(self, u, v, z):
        return (self.xy[0] + u*self.c - v*self.s,
                self.xy[1] + u*self.s + v*self.c, z)

    def box(self, u, v, z, w, d, h, mat):
        self.b.box(self.pt(u, v, z), (w, d, h), mat, self.angle)

    def extents(self, x0, x1, v, z0, z1, depth, mat):
        if x1 > x0+.001 and z1 > z0+.001:
            self.box((x0+x1)*.5, v, (z0+z1)*.5, x1-x0, depth, z1-z0, mat)

    def panel(self, x0, x1, z0, z1, depth, mat, face=0.0):
        if self.b.lod < 2:
            self.extents(x0, x1, face+depth*.5, z0, z1, depth, mat)
        elif x1 > x0 and z1 > z0:
            self.b.face([self.pt(x0, face, z0), self.pt(x1, face, z0),
                         self.pt(x1, face, z1), self.pt(x0, face, z1)], mat)


def _silver_units(b):
    """Solar-control coatings on the lake and side reading-room elevations.

    At low incidence the silver-blue coating is more reflective than the
    transparent entrance glass. A low-frequency bump provides slight bowing.
    """
    if b.lod>=2:
        return
    from lookdev import Graph
    for i,base in enumerate(('#aec5cf','#99b2bf','#7796a6')):
        m=b.define('yb_coat'+str(i),base,.047+.013*i,.81)
        tree=m.node_tree
        if tree.nodes.get('Library coating'):
            continue
        p=tree.nodes.get('Principled BSDF')
        g=Graph(tree)
        coords=g.node('NewGeometry',-1630,32,'幕墙坐标').outputs['Position']
        wave=g.noise(coords,.491,2.35,-1420,123,'板面温差变形')
        normal=g.bump(wave,.38,.032,-1190,136,'微曲镀膜面')
        g.set(p.inputs['Normal'],normal)
        p.inputs['Coat Weight'].default_value=.52
        p.inputs['Coat Roughness'].default_value=.063
        p.inputs['Metallic'].default_value=.77+.041*i
        p.inputs['Base Color'].default_value=((.519,.79,.922,1),
                                            (.418,.686,.842,1),
                                            (.372,.622,.813,1))[i]
        fres=g.node('Fresnel',-940,309,'斜入射')
        g.set(fres.inputs['Normal'],normal)
        weight=g.remap(fres.outputs[0],.041,1.,.738-.091*i,1.,-677,331)
        through=g.node('BsdfTransparent',-504,267,'可见光透射')
        through.inputs[0].default_value=(.772,.903,.928,1)
        p.location=(-458,-43)
        mix=g.node('MixShader',-103,233,'幕墙中空单元')
        mix.name='Library coating'
        g.set(mix.inputs[0],weight)
        g.set(mix.inputs[1],through.outputs[0])
        g.set(mix.inputs[2],p.outputs[0])
        out=next(x for x in tree.nodes if x.type=='OUTPUT_MATERIAL')
        out.location=(116,246)
        g.set(out.inputs[0],mix.outputs[0])
        if hasattr(m,'surface_render_method'):
            m.surface_render_method='DITHERED'


def _open_light(f,lo,hi,z,h,push,mat):
    """Top-hung opening sash, complete perimeter and two extension stays."""
    a,b=lo+.058,hi-.058
    top=z+h-.032
    sill=top-.746
    extension=.348+.113*sin(lo*2.183+z*.834)
    corners=[f.pt(a,push-extension,sill),f.pt(b,push-extension,sill),
             f.pt(b,push-.084,top),f.pt(a,push-.084,top)]
    f.b.face(corners,mat)
    for p,q in zip(corners,corners[1:]+corners[:1]):
        f.b.rod(p,q,.037,'yb_fins',6)
    for u in (a,b):
        f.b.rod(f.pt(u,push-.01,sill-.07),f.pt(u,push-extension+.016,sill+.041),.026,'silver',6)


def _perimeter(f,a,c,z0,z1,depth):
    """Thin shadow-box trim with the paired terracotta jamb returns."""
    for z in (z0,z1):
        f.box((a+c)*.5,depth*.45,z,c-a,depth+.34,.213,'yb_ivory')
        f.box((a+c)*.5,-.216,z,c-a,.187,.058,'yb_shadow')
    for i in range(1,round((c-a)/3.04)):
        x=a+i*3.04
        f.box(x,depth-.183,(z0+z1)*.5,.114,.257,z1-z0,'yb_fins')
        f.box(x,depth-.338,(z0+z1)*.5,.046,.094,z1-z0,'silver')


def _ribbon(side,a,b,z0,z1,step=1.33,recess=.22,tint='glass_yb_blue',
            doors=(),lit=False,office=False):
    """Glazed openings. Keep web bands opaque, use single panes in movie views."""
    atrium=z1-z0>7.1
    if side.b.lod>=2:
        side.extents(a,b,recess+.06,z0,z1,.12,'glass_yb_lake' if atrium else tint)
    for x in (a,b):
        side.box(x,recess*.5,(z0+z1)/2,.102,recess+.1,z1-z0,'yb_frame')
    for z in (z0+.06,z1-.06):
        side.box((a+b)/2,recess*.5,z,b-a,recess+.08,.12,'yb_shadow')
    if lit:
        side.box((a+b)/2,.065,z1-.085,b-a,.10,.046,'yb_warm')
    if side.b.lod>=2:
        return
    count=max(2,round((b-a)/step))
    bays=max(1,round((z1-z0)/3.9))
    rng=Random(round(a*79+b*46+z0*345))
    frames=[a+i*(b-a)/count for i in range(count+1)]
    if doors:
        frames=[x for x in frames if not any(abs(dx-x)<2.15 for dx in doors)]
        frames+= [x+d for x in doors for d in (-1.88,-1.13,0,1.13,1.88)
                  if a<x+d<b]
        frames=sorted(set([a,b,*frames]))
    for i,x in enumerate(frames):
        mullion=(.155 if i%4==0 else .111) if atrium else .078
        side.box(x,recess-.07,(z0+z1)/2,mullion,.244 if atrium else .17,z1-z0,'yb_frame')
        side.box(x,recess-(.193 if atrium else .161),(z0+z1)/2,
                 mullion*.32,.021,z1-z0,'yb_fins')
    if atrium:
        _perimeter(side,a,b,z0,z1,recess)
    for i in range(bays):
        bottom=z0+(z1-z0)*i/bays
        height=(z1-z0)/bays
        top=bottom+height
        _reading(side,a,b,bottom,top,recess,office=office)
        transom=min(bottom+2.81,top-.241) if doors else bottom+height*.786
        for z,th in ((transom,.082),(top-.073,.114)):
            side.box((a+b)/2,recess-.04,z,b-a,.159,th,'yb_frame')
        for j,(lo,hi) in enumerate(zip(frames,frames[1:])):
            t=rng.choice((0,0,1,1,2) if doors else (0,1,1,1,2,2,3))
            if office:
                t=0
            # Very slight variations in glazing normals break repeated highlights.
            delta=rng.uniform(-.013,.013)
            if atrium:
                tint=rng.choice(('yb_coat0','yb_coat0','yb_coat1','yb_coat2'))
                _pane(side,lo,hi,bottom,transom,recess,tint,delta*2.81)
                if rng.random() < (.19,.0,.472,.022)[min(3,i)]:
                    _open_light(side,lo,hi,transom,top-transom,recess,'yb_coat0')
                else:
                    _pane(side,lo,hi,transom,top,recess,tint,delta*1.83)
            else:
                _pane(side,lo,hi,bottom,transom,recess,t,delta)
                _pane(side,lo,hi,transom,top,recess,2 if j%5 else 3,delta*.7)
            if atrium and rng.random()<.26:
                drop=rng.uniform(.163,.698)*height
                side.box((lo+hi)/2,recess+.236,top-drop*.5,hi-lo,.042,drop,'yb_drape')
        if i:
            side.box((a+b)/2,recess-.026,bottom+.04,b-a,.092,.458,'glass_yb_tea')
    for x in doors:
        for dx in (-1.88,-1.13,0,1.13,1.88):
            if not a<=x+dx<=b:
                continue
            side.box(x+dx,recess-.15,z0+1.378,.093,.12,2.735,'silver')
        for z in (.102,2.741):
            side.box(x,recess-.16,z0+z,3.76,.12,.13,'silver')
        for dx in (-.17,.17):
            side.box(x+dx,recess-.26,z0+1.23,.036,.065,.72,'yb_brass')
            for z in (.903,1.567):
                side.box(x+dx,recess-.211,z0+z,.038,.163,.037,'yb_brass')
        side.box(x,recess-.048,z0+.407,2.21,.031,.261,'yb_fins')
        side.box(x,recess-.019,z0+1.432,3.715,.022,.092,'yb_pale')
        side.box(x,recess-.018,z0+1.364,3.715,.023,.028,'yb_canopy')
        side.box(x,recess-.087,z0+2.927,.627,.071,.49,'yb_frame')
        side.box(x,recess-.149,z0+2.927,.494,.042,.217,'yb_diode' if z0<1.3 else 'yb_fins')
        if not office:
            side.box(x,recess-.591,z0+.083,2.731,.858,.043,'yb_rubber')


def _tiles(side,a,b,z0,rows,pitch,course,rng,phase=0,margin=1.6):
    """Ceramic rainscreen running in front of separate, inset clerestories."""
    if b<=a+.1 or rows<1:
        return
    margin=min((b-a)/3,margin)
    h=rows*course
    front=side.b.lod<2
    if not front:
        side.extents(a,b,.29,z0,z0+h,.10,'glass_yb_blue')
    start,finish=a+margin,b-margin
    # Deep aperture plane, glass joints independent from the stonework.
    for lo,hi in ((a,start),(finish,b)):
        side.extents(lo,hi,.109,z0,z0+h,.231,'yb_lime')
        if front:
            for j in range(rows):
                side.box((lo+hi)/2,-.009,z0+j*course,hi-lo,.022,.014,'yb_edge')
            n=max(1,round((hi-lo)/1.69))
            for j in range(1,n):
                side.box(lo+j*(hi-lo)/n,-.011,z0+h*.5,.017,.021,h,'yb_edge')
    is_gate=pitch<.81
    if front and not is_gate:
        rooms=max(1,round(h/3.81))
        for i in range(rooms):
            bot=z0+i*h/rooms
            _reading(side,start,finish,bot,bot+h/rooms,.546)
    for j in range(rows):
        bot,top=z0+j*course,z0+(j+1)*course
        x=start-((j+phase)%2)*pitch
        if front:
            side.box((start+finish)/2,.31,bot,finish-start,.372,.058,'yb_edge')
        while x<finish:
            x0,x1=max(start,x),min(finish,x+pitch*1.089)
            if x1>x0+.025:
                side.panel(x0+.005,x1-.005,bot+.009,top-.009,.246,rng.choice(_FACE))
                if front and not is_gate:
                    side.box((x0+x1)*.5,-.021,bot+.016,x1-x0,.073,.025,'yb_sand')
            lo,hi=max(start,x+pitch*1.089),min(finish,x+2*pitch)
            if hi>lo+.07 and front:
                mid=(lo+hi)*.5
                depth=.277 if is_gate else .482
                light=rng.random()
                mat=0 if is_gate else rng.choice((0,1,1,2,2,3,3,4))
                _pane(side,lo,hi,bot,top,depth,mat,rng.uniform(-.011,.011))
                side.box(mid,depth-.03,(bot+top)/2,.042,.104,course,'yb_frame')
                if not is_gate:
                    # A continuous bevelled sill and cast shadow beneath each tile.
                    side.box(mid,.199,bot+.021,hi-lo,.541,.048,'yb_fins')
                    side.box(mid,.32,top-.034,hi-lo,.34,.065,'yb_frame')
                    for k in (lo,hi):
                        side.box(k,.34,(bot+top)*.5,.063,.331,course,'yb_edge')
                    if light<.161:
                        side.box(mid,depth+.159,(bot+top)*.5,hi-lo,.053,course,
                                 'yb_drape' if light<.103 else 'yb_blackout')
                    if side.b.lod==0 and .17<light<.226:
                        side.b.face([side.pt(lo,.326,bot+.08),side.pt(mid,.326,bot+.08),
                                     side.pt(mid,.47,top-.047),side.pt(lo,.47,top-.047)],
                                    'glass_yb_smoke')
                    if .28<light<.318:
                        side.box(mid,.175,bot+.063,(hi-lo)*.528,.069,.036,'yb_pale')
            x+=2*pitch


def _line(side, path, width, face, depth, mat):
    """Rectangular solid stroke in the local elevation plane."""
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        dx, dz = x1-x0, z1-z0
        length = hypot(dx, dz)
        if length < 1e-6:
            continue
        ux, uz = dx/length*width*.5, dz/length*width*.5
        ring = [(x0-ux+uz, z0-uz-ux), (x1+ux+uz, z1+uz-ux),
                (x1+ux-uz, z1+uz+ux), (x0-ux-uz, z0-uz+ux)]
        _extrusion(side, ring, face, depth, mat)


def _extrusion(side, ring, face, depth, mat):
    n = len(ring)
    if sum(p[0]*q[1] - p[1]*q[0] for p,q in zip(ring, ring[1:]+ring[:1])) < 0:
        ring = list(reversed(ring))
    verts = [side.pt(x, v, z) for v in (face, face+depth) for x,z in ring]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    faces.extend((i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n))
    side.b.mesh(verts, faces, mat)


def _seal(side, z, size):
    """Front square seal. Orthogonal strokes measured on the 2022 facade photo."""
    side.box(0, -.047, z, size, .16, size, 'yb_copper')
    # Control points in a 456-unit square. Top-left origin.
    paths = [
        [(0,18),(60,18),(60,1)], [(17,43),(59,43),(59,64),(2,64)],
        [(86,0),(86,63),(128,63),(128,438)], [(107,61),(107,21),(304,21)],
        [(129,43),(304,43)], [(3,85),(61,85),(61,20)],
        [(3,107),(61,107),(61,405)], [(3,131),(3,453)],
        [(43,130),(21,130),(21,105)], [(43,454),(43,151),(62,151)],
        [(20,454),(20,409),(42,409)], [(17,390),(61,390)],
        [(87,237),(87,85),(106,85),(106,195)], [(88,215),(125,215)],
        [(88,259),(128,259)], [(87,260),(87,282),(108,282)],
        [(84,305),(128,305)], [(87,327),(126,327)],
        [(151,107),(151,85)], [(151,240),(151,129),(193,129)],
        [(172,108),(193,108),(193,68),(325,68),(325,43)],
        [(151,219),(193,219),(193,151),(151,151)], [(151,174),(193,174)],
        [(216,67),(216,259),(65,259)], [(216,85),(260,85),(260,63)],
        [(238,64),(238,86)], [(238,107),(349,107)],
        [(285,85),(370,85),(370,130),(216,130)], [(261,109),(261,172),(303,172)],
        [(218,151),(326,151),(326,194),(218,194)], [(217,216),(371,216)],
        [(235,239),(349,239),(349,260),(197,260),(197,239)],
        [(329,132),(329,193),(413,193),(413,174)], [(348,151),(369,151),(369,172),(348,172),(348,151)],
        [(348,23),(348,64),(454,64)], [(365,42),(394,42),(394,3)],
        [(414,65),(414,21),(452,21)], [(391,62),(391,259),(434,259)],
        [(391,85),(413,85)], [(413,128),(413,106),(453,106)],
        [(414,215),(456,215)], [(454,237),(454,368),(391,368),(391,262)],
        [(152,258),(152,306),(372,306)], [(174,283),(371,283)],
        [(65,328),(392,328),(392,404)], [(194,348),(86,348),(86,371),(218,371)],
        [(217,328),(217,389),(130,389)], [(261,329),(261,349),(281,349)],
        [(260,391),(260,371),(302,371),(302,329)], [(325,389),(325,348),(349,348)],
        [(372,327),(372,372)], [(108,437),(108,391),(348,391),(348,454)],
        [(88,407),(88,436)], [(150,453),(150,410),(237,410)],
        [(239,433),(173,433)], [(261,391),(261,434),(282,434)],
        [(305,392),(305,436)], [(371,416),(371,452),(454,452)],
        [(392,434),(412,434),(412,392),(454,392)], [(437,392),(437,434)],
        [(390,304),(437,304),(437,281)], [(413,344),(434,344),(434,324)],
        [(434,133),(434,193)], [(435,155),(454,155)],
    ]
    k = size/456
    for i,path in enumerate(paths):
        _line(side, [((x-228)*k, z+(228-y)*k) for x,y in path],
              k*10.4, -.191-i*.00002, .07, 'yb_oxide')
    for x,y in ((19,18),(107,237),(172,196),(172,238),(236,173),(370,237),(325,21),
                (369,21),(435,44),(435,107),(435,237),(414,282),(239,370),(348,370),
                (282,414),(325,415),(325,436),(86,455),(19,432)):
        side.box((x-228)*k, -.165, z+(228-y)*k, k*10, .072, k*10, 'yb_oxide')


def _roof(b, w, d, h):
    """Ribbed roof lantern and parapet over the reading atrium."""
    b.box((0, 0, h-.94), (w-.34, d-.34, .3), 'yb_shadow')
    for i in (-1,1):
        for j in range(-2,3):
            v = j*3.5
            _ramp(b,(i*(w/2-1.2),v,h-.64),(i*(w/2-1.2),v+3.45,h-.64),.38,.22,'silver')
    for i in (1,-1):
        b.box((0, i*(d/2-.32), h-.4), (w-.35, .35, .82), 'yb_ivory')
        b.box((i*(w/2-.32), 0, h-.4), (.35, d-.32, .82), 'yb_ivory')
    r = min(w,d)*.168
    # Low cap. A high hemisphere breaks the straight parapet in the 2023
    # main-axis aerial view, even after accounting for the camera's pitch.
    rise = r*.15
    b.cylinder((0, 0, h-.35), r+.37, .91, 'yb_sand', 40)
    b.cylinder((0, 0, h+.093), r+.23, .12, 'yb_frame', 40)
    n, m = ((32,8) if b.lod < 2 else (20,5))
    def pt(i,j,delta=0):
        u,v = 2*pi*i/n, j/m*pi/2
        return ((r+delta)*cos(u)*cos(v), (r+delta)*sin(u)*cos(v), h+.15+(rise+delta)*sin(v))
    for i in range(n):
        for j in range(m):
            ring = [pt(i,j), pt(i+1,j), pt(i+1,j+1)]
            if j < m-1:
                ring.append(pt(i,j+1))
            b.face(ring, 'yb_glasscap' if i%4 else 'glass_yb_tea')
            if b.lod < 2:
                b.rod(pt(i,j,.04), pt(i,j+1,.04), .044, 'silver', 5)
                if j and j%2:
                    b.rod(pt(i,j,.05), pt(i+1,j,.05), .037, 'yb_frame', 5)
    b.cylinder((0,0,h+.16+rise), .46, .10, 'silver', 12)
    for x in (-w*.34, w*.34):
        for y in (-d*.235, 0, d*.235):
            b.box((x,y,h-.47), (6.3,10,.65), 'stone')
            for i in range(2):
                for j in range(3):
                    xx,yy = x+(i-.5)*2.8, y+(j-1)*3.05
                    b.box((xx,yy,h+.21), (2.45,2.76,.81), 'steel')
                    b.cylinder((xx,yy,h+.64), .94, .09, 'yb_frame', 12)
                    if b.lod == 0:
                        for a in range(4):
                            b.box((xx,yy,h+.7), (1.81,.048,.041), 'steel', a*pi*.25)
                        b.cylinder((xx,yy,h+.75), .19, .10, 'silver', 8)


def _ramp(b, p, q, width, depth, mat):
    x,y,z = p
    i,j,k = q
    length = hypot(i-x,j-y)
    u,v = (j-y)*width/length/2, (x-i)*width/length/2
    path = [(x+u,y+v,z), (i+u,j+v,k), (i-u,j-v,k), (x-u,y-v,z)]
    b.mesh([(a,b,c+t) for t in (-depth,0) for a,b,c in path],
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat)


def _terrace(b, west, back, x0, y0, h):
    b.box(((west+x0)/2, (y0+back)/2, h-.27),
          (x0-west, back-y0, .54), 'yb_sedge')
    # Grass terrace and meandering paved path visible along the lower west wing.
    for i in range(32):
        def p(t):
            return (west+(x0-west)*(.36+.11*sin(t*pi*4)),
                    y0+1.55+(back-y0-3.1)*t,h+.032)
        _ramp(b, p(i/32), p((i+1)/32), 1.65,.10,'paving')
        if i in (0,31):
            x,y,z = p(i//31)
            _ramp(b,(x,y,z),(x0,y,z),1.65,.10,'paving')
    # Triangular sunken light well with a raised stone curb.
    ring = [(x0-1.35,-4.8), (west+9.5,4.55), (x0-1.35,5.55)]
    b.face([(x,y,h+.055) for x,y in reversed(ring)], 'glass_dark')
    for p,q in zip(ring, ring[1:]+ring[:1]):
        _ramp(b, (*p,h+.42), (*q,h+.42), .27,.43,'yb_ivory')
    for x in (west+.14, x0-.14):
        b.box((x, (back+y0)*.5, h+.08), (.28, back-y0, .30), 'yb_lime')
    for y in (y0+.14, back-.14):
        b.box(((west+x0)*.5,y,h+.08), (x0-west,.28,.30), 'yb_lime')
    rail = [(x0-.4,y0+.22),(west+.22,y0+.22),(west+.22,y0+26.5),
            (west+.22,y0+32.),(west+.22,back-.22),(x0-.4,back-.22)]
    for j,(p1,p2) in enumerate(zip(rail,rail[1:])):
        if j == 2:
            continue
        for z in (.58,1.05):
            b.rod((*p1,h+z),(*p2,h+z),.031,'steel',6)
        if b.lod == 0:
            n = int(hypot(p2[0]-p1[0],p2[1]-p1[1])/1.48)
            for i in range(n+1):
                x,y = [v+(w-v)*i/n for v,w in zip(p1,p2)]
                b.cylinder((x,y,h+.61),.03,.91,'steel',6)
    # The open exterior stair runs from the front up the outside of the terrace.
    y1, y2 = y0+1.35, y0+27
    x = west-2.15
    n = max(2,round(h/.167))
    for i in range(n):
        step = (y2-y1)/n
        top = (i+1)*h/n
        b.box((x,y1+(i+.5)*step,top/2), (4.24,step+.006,top), 'stone')
    for a in (-2.06,2.06):
        _ramp(b,(x+a,y1,.8),(x+a,y2,h+.8),.23,1.3,'yb_lime')
        if b.lod == 0:
            b.rod((x+a,y1,.94),(x+a,y2,h+.94),.036,'steel')
    b.box((x, y2+1.64, h/2), (4.34,3.3,h), 'yb_lime')


def _annex(b,w,d,plinth):
    """Two turf-covered wings. Y21 places the clay facing at the right-hand
    end when looking towards the library from the lake."""
    for a,c,xy,turn in ((-24,7,(0,d/2+17.5),pi),(-8,12,(w/2+12,13),pi/2)):
        f=_Side(b,xy,turn)
        h=plinth*.52
        recess=1.91
        depth=17.72 if turn==pi else 12.2
        centre=(a+c)*.5
        width=c-a
        f.box(centre,(recess+depth)*.5,-.044,width,depth-recess,.197,'concrete')
        f.box(centre,depth*.5,h-.32,width,depth,.642,'yb_lime')
        f.box(centre,depth*.5,h+.059,width-.388,depth-.314,.121,'yb_sedge')
        f.box(centre,.024,h-.31,width+.228,.32,.81,'yb_ivory')
        f.box(centre,-.142,h+.077,width+.302,.12,.136,'yb_sand')
        f.box(centre,.412,h-.748,width,.294,.21,'yb_shadow')
        # The wall at each end returns from the tilted glass rather than
        # closing the deep shade underneath with a flat blank white box.
        for x in (a,c):
            f.box(x,(depth+recess)*.5,h*.5,.357,depth-recess+.112,h,'yb_lime')
            _ramp(b,f.pt(x,recess,.14),f.pt(x,0,h+.107),.431,.483,'yb_ivory')
            f.box(x,depth*.5,h+.067,.31,depth,.283,'yb_ivory')
        # Clay cladding around the recessed service entrance, only on the
        # lake-facing wing. The side pavilion is glazed to both jambs.
        start=a+.119
        end=c-(6.157 if turn==pi else .119)
        glass_h=h-.703
        def pt(u,z):
            t=z/glass_h
            return f.pt(u,recess*(1-t)+.327*t,z)
        if turn==pi:
            f.box((end+c)/2,recess+.237,glass_h*.5,c-end,.461,glass_h,'yb_canopy')
            f.box(c-.211,recess-.072,glass_h*.5,.469,.312,glass_h,'yb_lime')
            for j in range(1,12):
                f.box(end+j*(c-end)/12,recess-.023,glass_h*.5,.025,.047,glass_h,'yb_brown')
            for z in (.227,2.184,4.332):
                f.box((end+c)/2,recess-.056,z,c-end-.352,.131,.064,'yb_brown')
            u=end+1.284
            f.box(u,recess-.142,1.572,1.962,.219,3.141,'yb_frame')
            f.box(u,recess-.257,1.561,1.754,.067,2.893,'glass_yb_tea')
            for x in (u-.071,u+.071):
                f.box(x,recess-.335,1.243,.033,.128,.615,'silver')
            f.box(u,recess-.309,.434,1.738,.026,.258,'yb_fins')
            f.box(u,recess-.546,3.216,2.371,1.56,.137,'yb_brown')
            f.box(end,.97,glass_h/2,.203,1.991,glass_h,'yb_frame')
        _reading(f,start,end,.04,glass_h,recess+.13)
        n=max(9,round((end-start)/1.371))
        rng=Random(131+round(turn*39))
        for i in range(n):
            x,y=start+(end-start)*i/n,start+(end-start)*(i+1)/n
            tint='glass_yb_blue' if b.lod>=2 else 'glass_room'+str(rng.choice((1,2,2,3,4)))
            b.face([pt(x,0),pt(y,0),pt(y,glass_h),pt(x,glass_h)],tint)
            b.rod(pt(x,0),pt(x,glass_h),.09,'yb_frame',6)
            if b.lod<2:
                b.rod(pt(x,3.33),pt(y,3.33),.058,'yb_fins',6)
                b.rod(pt(x,.32),pt(y,.32),.066,'yb_frame',6)
            if turn==pi and i in (5,6,11,12):
                f.box((x+y)*.5,recess-.057,1.406,y-x-.079,.13,2.812,'glass_yb_tea')
                for u in (x+.031,y-.031):
                    f.box(u,recess-.138,1.407,.082,.163,2.814,'steel')
                f.box((x+y)*.5,recess-.173,2.794,y-x,.146,.122,'yb_frame')
        for j in range(1,4):
            f.box(a+width*j/4,depth-.57,h*.5,.48,.42,h,'concrete')
        if b.lod<2:
            for i in range(1,round(width/.931)):
                f.box(a+i*.931,-.143,h-.318,.021,.044,.698,'yb_edge')
            for i in range(8):
                f.box(a+width*(i+.5)/8,.932,h-.685,.357,.217,.113,
                      'yb_warm' if i%3==0 else 'yb_pale')
            # Drainage down the white side returns and gravel margins to turf.
            for x in (a+.285,c-.285):
                f.box(x,depth/2,h+.113,.287,depth-.523,.057,'yb_shadow')
                b.rod(f.pt(x,recess+.55,.02),f.pt(x,recess+.55,h-.342),
                      .068,'yb_fins',8)
    # Slender rear reading-room columns and the planted library terrace.
    f=_Side(b,(0,d/2),pi)
    f.box(-10.86,-6.81,plinth*.52+.11,31.43,14.074,.514,'yb_lime')
    f.box(-10.86,-6.79,plinth*.52+.376,31.16,13.711,.073,'yb_sedge')
    f.box(-10.86,-6.914,plinth*.52+.49,25.44,1.496,.184,'paving')
    for u in (-23.61,-17.369,-11.086,-4.691,1.635):
        f.box(u,-.328,plinth*.761,.886,1.46,plinth*.469,'yb_ivory')
    f.box(-10.57,-.262,plinth-.234,31.742,1.758,.491,'yb_lime')
    if b.lod<2:
        for i in range(21):
            u=-25.674+i*1.451
            f.box(u,-13.523,plinth*.52+.88,.069,.077,.976,'silver')
        for z in (.796,1.338):
            f.box(-11.16,-13.523,plinth*.52+z,29.187,.088,.071,'steel')


def _court_gardens(b):
    """Raised beds, shrub skirts and young trees at the two library courts.

    Library local coordinates. The tree meshes keep their own leaf UVs and
    are linked inside the same editable parent as the building.
    """
    if b.lod>=2:
        return
    from campuskit import Kit
    import botany
    palette={}
    rng=Random(13051)
    def plant(kind,x,y,z,scale):
        if kind not in palette:
            proto=Kit('图书馆庭院 · '+kind,b.collection,lod=1,parent=b.parent,uv=False)
            obj=botany.build(proto,kind,seed=13051)
            palette[kind]=obj
            b.objects.append(obj)
        else:
            obj=palette[kind].copy()
            b.link(obj)
        obj.location=(x,y,z)
        obj.rotation_euler.z=rng.uniform(-pi,pi)
        obj.scale=(scale,scale*rng.uniform(.93,1.076),scale*rng.uniform(.91,1.051))
    # Leave the travel lanes, rear service door and front cycle racks clear.
    rear=[(-43.102,34.451,12.08,3.253,1.04),(-26.452,35.17,11.13,3.277,.9),
          (-12.858,42.781,6.971,3.26,.94),(27.41,41.207,6.035,3.15,.817),
          (35.213,32.916,8.114,3.514,1.04)]
    front=[(-48.044,-33.225,4.461,2.782,.765),
           (-13.347,-33.45,4.469,2.115,.568),(29.621,-33.121,3.651,2.44,.789)]
    for i,(x,y,w,d,scale) in enumerate(rear+front):
        b.box((x,y,.086),(w,d,.435),'stone')
        b.box((x,y,.31),(w-.283,d-.284,.11),'soil')
        for k in (-1,1):
            b.box((x,y+k*(d/2-.066),.364),(w+.073,.204,.134),'yb_lime')
            b.box((x+k*(w/2-.061),y,.366),(.213,d-.057,.127),'yb_lime')
        plant('camphor' if i in (0,2,4) else 'sapling',x+.14,y,.32,scale)
        if w>8:
            plant('sapling',x-w*.294,y+.11,.319,scale*.897)
        for j in range(round(w*.87)):
            xx=x+w*((j+.5)/round(w*.87)-.5)
            plant('shrub',xx,y-.291*d,.341,rng.uniform(.516,.984))
            if w>5:
                plant('shrub',xx+.166,y+.259*d,.356,rng.uniform(.571,.811))
        if i<5:
            for k in (-1,1):
                b.rod((x+k*.891,y+.477,.296),(x+.146,y,2.086),.035,'wood',6)
    # A ground path from the lake-side glazed wing back past the reading room.
    b.box((8.568,47.542,-.021),(31.822,3.45,.106),'paving')
    b.box((-8.449,38.812,-.03),(3.087,20.892,.129),'paving')
    for j in range(7):
        x=-5.729+j*4.57
        b.box((x,49.496,.226),(.211,.212,.721),'yb_frame')
        b.box((x,49.496,.546),(.218,.217,.238),'yb_pale')
    # Low exterior landings at the independent doors.
    for x in (-39.531,-3.163,6.512,16.403):
        b.box((x,-29.196,.061),(3.95,1.104,.11),'stone')


def _entrance(f,ledge):
    # Suspended edge channels, discreet glass vestibule, book return and directories.
    b=f.b
    for yy in (-2.678,-2.765):
        f.box(6.197,yy,ledge+.112,41.284,.047,.147,'yb_canopy')
    for i in range(26):
        f.box(-13.781+i*1.606,-1.253,ledge-.063,.041,2.693,.089,'yb_soffit')
    for z in (ledge+.249,ledge+.292):
        f.box(6.241,-2.746,z,41.44,.073,.058,'yb_brown')
    f.box(6.235,-2.765,ledge+.051,41.386,.061,.141,'yb_canopy')
    for i,xx in enumerate((-4.422,.584,5.487,10.654,18.736,25.027)):
        f.box(xx,.781,1.807,.674,.154,.996,'yb_frame')
        f.box(xx,.692,1.807,.596,.032,.918,'yb_pale')
        f.box(xx,.666,2.157,.59,.034,.146,'yb_clay' if i%2 else 'yb_book3')
        for j in range(5):
            f.box(xx,.663,1.981-j*.104,.429-.03*(j%3),.028,.037,'yb_wall')
    for xx in (12.314,13.031):
        f.box(xx,-.118,.843,.687,.683,1.356,'yb_lime')
        f.box(xx,-.474,1.109,.576,.064,.688,'yb_rubber')
        f.box(xx,-.517,1.218,.433,.054,.327,'yb_screen')
        f.box(xx,-.54,.94,.445,.031,.088,'yb_frame')
        f.box(xx,-.541,.672,.411,.031,.076,'yb_diode')
    for x in (-8.,21.941):
        for s in (-1,1):
            f.box(x+s*.523,-.823,.081,.123,.629,.157,'yb_frame')
            f.box(x+s*.523,-.823,.845,.081,.092,1.536,'yb_frame')
        f.box(x,-.823,1.396,1.132,.164,1.233,'yb_stacks')
        f.box(x,-.916,1.387,.987,.063,1.098,'yb_pale')
        f.box(x,-.967,1.826,.968,.057,.188,'yb_book2')
        for i in range(5):
            f.box(x,-.958,1.602-i*.158,.785-(i%2)*.165,.038,.041,'yb_shadow')
    for x in (-16.477,24.365):
        for j in range(2):
            px=x+j*.548
            f.box(px,-.452,.592,.531,.518,.904,'yb_frame')
            f.box(px,-.452,.965,.523,.559,.091,'yb_book2' if j else 'yb_book3')
            f.box(px,-.736,.877,.417,.043,.129,'yb_rubber')
            f.box(px,-.452,1.071,.562,.566,.054,'silver')
            f.box(px,-.731,.491,.233,.027,.167,'yb_pale')
    # Paired short rails with an unobstructed main entry.
    for xx in (-5.299,20.461):
        for yy in (-2.24,.485):
            b.rod(f.pt(xx,yy,.088),f.pt(xx,yy,1.127),.044,'silver',8)
        for h in (.57,1.128):
            b.rod(f.pt(xx,-2.24,h),f.pt(xx,.485,h),.043,'steel',8)


def library(b, w=54.0, d=58.0, h=40.2, floors=8):
    """Build around the centre of the tall block. The podium extends to its left.

    Bay courses come from the elevations. 'floors' is a compatibility argument
    and is not interpreted as a count of alternating rows in the stone screen.
    """
    _palette(b)
    _silver_units(b)
    rng = Random(231)
    u = h/60.5
    pitch = w/29
    a,c = -w/2,w/2
    back = d/2
    west = a-23.2
    plinth = 17.5*u
    z1,z2,z3,z4 = 17.5*u,21*u,38*u,41.5*u
    def fill(s,x0,x1,z0,z1,mat='yb_lime'):
        s.extents(x0,x1,.137,z0,z1,.278,mat)
    def fascia(s,x0,x1,z0,z1,rows,phase=0,margin=2.1):
        _tiles(s,x0,x1,z0,rows,pitch,(z1-z0)/rows,rng,phase,margin)
    f = _Side(b,(0,-back))
    left = _Side(b,(a,0),-pi/2)
    right = _Side(b,(c,0),pi/2)
    rear = _Side(b,(0,back),pi)
    baseleft = _Side(b,(west,0),-pi/2)
    # Shadowed masses close the envelope even at grazing angles.
    b.box(((west+c)/2,0,(z1-.16)/2), (c-west-(12 if b.lod<2 else 2.95),d-(12 if b.lod<2 else 3.1),z1-.16), 'yb_frame')
    b.box((0,0,(z1+h-1.1)/2), (w-(13.8 if b.lod<2 else 5.2),d-(13.8 if b.lod<2 else 4.9),h-1.1-z1), 'yb_frame')
    b.box(((west+c)/2,0,.095), (c-west-.14,d-.14,.19), 'yb_sand')
    b.box(((west+c)/2,0,-.077), (c-west-.25,d-.25,.17), 'concrete')
    b.box((west-2.17,-back+15.72,-.077), (4.25,28.61,.17),'concrete')
    # Main entrance and the separate side door behind the upper pedestrian deck.
    ledge = 7.5*u
    _ribbon(f,-5,c-.27,.11,ledge,1.48,1.11,doors=(-2,3,8,16))
    fill(f,-17.75,-5,0,ledge)
    for j in range(1,8):
        f.box(-11.38,-.008,ledge*j/8,12.73,.016,.024,'yb_shadow')
    for i in range(1,6):
        f.box(-17.75+i*2.125,-.008,ledge*.5,.021,.016,ledge,'yb_shadow')
    f.box(6.26,-1.34,ledge+.11,41.5,2.96,.24,'yb_copper')
    f.box(6.26,-2.68,ledge-.025,41.3,.068,.047,'light')
    if b.lod < 2:
        for i in range(13):
            x = -13.72 + 3.30*i
            f.box(x,-1.25,ledge-.033,.19,.20,.068,'yb_frame')
            f.box(x,-1.25,ledge-.072,.146,.15,.015,'light')
            f.box(x,-1.43,ledge+.24,.026,2.76,.027,'yb_brown')
    _ribbon(f,west+6.6,west+15,.08,ledge,1.44,.69,doors=(west+10.7,))
    fill(f,west,west+6.6,0,ledge)
    fascia(f,west+15,-17.75,0,ledge,8,1,.55)
    fascia(f,west,c,ledge,z1-.6*u,9,0,2.2)
    fill(f,west,c,z1-.6*u,z1)
    # Front view. The upper glass slit runs to the right, the lower one to the left.
    _ribbon(f,a,c-11.85,z1,z2,1.34,2.04,lit=True)
    fascia(f,c-11.85,c,z1,z2,4,1,.85)
    fill(f,a,c,z2,z2+u)
    fascia(f,a,c,z2+u,z3-u,15,1,4.65)
    fill(f,a,c,z3-u,z3)
    _seal(f,(z2+z3)*.5,15*u)
    # A thin panel joint under the cap, returns and trimmed corners.
    if b.lod < 2:
        for x in (a+1.87,a+3.71,c-3.71,c-1.87):
            for lo,hi in ((z4,h),(z2,z3)):
                f.box(x,-.004,(lo+hi)*.5,.025,.011,hi-lo,'yb_shadow')
        for z in (h-.65,h-1.29):
            f.box(0,-.004,z,w,.011,.019,'yb_shadow')
    fascia(f,a,a+11.85,z3,z4,4,1,.82)
    _ribbon(f,a+11.85,c,z3,z4,1.32,2.04,lit=True)
    fill(f,a,c,z4,z4+1.5*u)
    fascia(f,a,c,z4+1.5*u,h-2*u,15,0,4.65)
    fill(f,a,c,h-2*u,h)
    for bot,top in ((z1,z2),(z3,z4)):
        for z in (bot,top):
            f.box(0,1.12,z,w,2.3,.11,'yb_sand')
    for x,corner_lo,corner_hi in ((a,z1,z2),(c,z3,z4),(c,0,ledge)):
        f.box(x*.972,.85,(corner_lo+corner_hi)/2,1.51,1.62,corner_hi-corner_lo,'glass_yb_blue')
        f.box(x*.998,.32,(corner_lo+corner_hi)/2,.071,.081,corner_hi-corner_lo,'yb_frame')
    # Left facade, facing the service forecourt. The upper reading room has
    # a single large reveal. Its outline is carried around all four jambs.
    _ribbon(left,-back,back,z1,z2,1.45,1.82)
    fascia(left,-back,back,z2,36.5*u,15,0,2.9)
    fascia(left,-back,-13.5,36.5*u,h-2*u,22,1,1.65)
    fascia(left,6.1,back,36.5*u,h-2*u,22,1,1.95)
    _ribbon(left,-13.5,6.1,36.5*u,h-2*u,1.47,.86)
    for x in (-13.5,6.1):
        left.box(x,.22,47.5*u,.24,1.38,22*u,'yb_shadow')
    fill(left,-back,back,h-2*u,h)
    _ribbon(baseleft,-back,back,0,ledge,1.46,.64,doors=(-5,-9))
    fascia(baseleft,-back,back,ledge,plinth,10,0,1.6)
    # The lake corner has a broad glazed wraparound slot. The orange returns
    # separate the curtain wall from the checkerboard skin.
    for s,p,q,opening,upper_slot in (
        (right,-back,back,8.9,True), (rear,a,c,4.75,False)):
        _ribbon(s,p,q,0,ledge,1.38,.57)
        if upper_slot:
            fascia(s,p,q,ledge,plinth,10,1,1.3)
            fascia(s,p,opening,z1,z3,19,1,2.5)
            _ribbon(s,p,opening,z3,z4,1.48,1.15)
            _ribbon(s,opening,q,z1,z4,1.53,1.1)
        else:
            _ribbon(s,p,opening,ledge,plinth,1.346,.917,doors=(-11.81,))
            fascia(s,opening,q,ledge,plinth,10,1,1.3)
            _ribbon(s,p,opening,z1,z4,1.48,1.04)
            _ribbon(s,opening,q,z1,z2,1.58,1.32)
            fascia(s,opening,q,z2,z4,19,0,2.1)
        s.box(opening,.47,(z1+z4)*.5,.491,1.71,z4-z1,'yb_canopy')
        if b.lod<2:
            for j in range(20):
                s.box(opening,-.405,z1+(j+.5)*(z4-z1)/20,.501,.055,.024,'yb_brown')
        s.box((p+q)/2, .72,z4,q-p,1.54,.15,'yb_ivory')
        fascia(s,p,q,z4,h-2*u,17,1,.85)
        fill(s,p,q,h-2*u,h)
    fascia(rear,-a,-west,0,z1,17,1,.85)
    # Seal the corner at the recessed glazing and cap the roof.
    b.box((c-.53,back-.53,(z1+z4)/2),(1.09,1.09,z4-z1),'glass_yb_smoke')
    _terrace(b,west,back,a,-back,plinth)
    _annex(b,w,d,plinth)
    _roof(b,w,d,h)
    if b.lod<2:
        _entrance(f,ledge)
        _court_gardens(b)
    import yibin_landscape
    yibin_landscape.build(b)


# Brush centrelines measured against the front stone. Each tuple is x,y,width
# on the glyph's own square. This preserves the irregular stroke widths and
# the traditional 業 and 學 visible in the site inscription.
_NAME = [
    # 成
    [[(6,82,5),(15,56,12),(34,26,8),(43,27,4)],
     [(34,28,6),(59,30,13),(68,32,3)],
     [(29,53,3),(44,48,6),(54,48,3),(37,74,2)],
     [(52,6,3),(56,9,11),(63,45,5),(72,73,8),(83,94,4)],
     [(86,34,1),(67,52,5),(51,69,3)],
     [(76,10,5),(81,18,14),(86,17,6)]],
    # 都
    [[(12,33,1),(26,32,4),(43,25,6)],
     [(27,10,2),(34,20,7),(35,45,3)],
     [(0,53,2),(23,45,5),(48,40,3)],
     [(61,19,3),(39,42,3),(8,73,6),(28,56,2)],
     [(24,62,4),(25,77,3),(39,62,4)],
     [(22,60,2),(46,49,6),(46,62,2),(42,73,5),(29,77,2)],
     [(52,38,4),(53,59,6),(49,103,4)],
     [(50,37,2),(66,28,4),(89,21,5),(71,42,5),(90,46,5),
      (93,54,5),(87,65,6),(72,69,5),(59,64,1)]],
    # 工
    [[(14,33,2),(26,26,7),(44,24,8),(69,24,9),(73,26,3)],
     [(38,26,8),(46,34,5),(50,56,8),(43,66,6)],
     [(4,68,1),(20,69,9),(41,67,11),(74,65,9),(92,67,3)]],
    # 業
    [[(37,11,3),(37,30,5)],[(51,4,4),(45,34,5)],
     [(23,18,2),(29,24,11),(29,29,5)],[(74,14,5),(63,22,9),(55,30,1)],
     [(2,40,1),(29,37,5),(64,32,5),(90,33,2)],
     [(21,42,3),(42,51,5)],[(63,39,2),(44,51,5)],
     [(21,55,2),(49,52,5),(73,51,2)],
     [(22,65,2),(47,62,5),(71,61,2)],
     [(17,76,3),(42,72,6),(73,71,5),(79,74,2)],
     [(42,55,2),(47,66,5),(44,99,2)],
     [(44,73,3),(25,88,7),(25,93,3)],[(48,75,3),(65,88,7),(78,89,2)]],
    # 學
    [[(18,8,1),(23,24,5),(20,42,4)],[(33,5,3),(23,19,4),(31,27,2)],
     [(36,16,2),(54,26,3)],[(55,11,3),(35,29,3)],
     [(35,32,2),(50,27,3)],[(55,13,1),(71,8,6),(69,35,5)],
     [(55,24,2),(67,20,5)],
     [(12,40,2),(8,49,8),(10,66,3)],
     [(12,47,2),(38,39,6),(73,35,8),(87,36,5),(66,51,2)],
     [(26,57,2),(52,47,7),(57,52,6),(43,65,4),(49,81,5),(53,94,4),(26,85,1)],
     [(22,71,2),(48,69,6),(78,66,6),(81,67,2)]],
    # 院
    [[(9,18,4),(17,34,6),(24,74,6),(22,92,3)],
     [(2,17,3),(26,11,10),(15,31,6),(32,34,5),(27,48,3)],
     [(39,6,2),(45,11,10),(52,13,2)],
     [(36,26,3),(33,53,7)],
     [(35,26,2),(55,21,7),(85,25,8),(74,39,2)],
     [(40,41,2),(65,38,6)],[(42,51,2),(79,47,6)],
     [(62,49,1),(48,61,5),(34,80,7)],
     [(64,52,2),(57,72,5),(64,85,6),(72,88,6),(94,80,9),(93,66,1)]],
]


def _brush(side, x, z, size, strokes, bevel=False):
    for j,points in enumerate(strokes):
        for _ in range(2 if side.b.lod < 2 else 1):
            smooth = [points[0]]
            for p,q in zip(points,points[1:]):
                for t in (.29,.71):
                    smooth.append(tuple(a*(1-t)+b*t for a,b in zip(p,q)))
            points = [*smooth,points[-1]]
        edges = []
        for i,(px,py,width) in enumerate(points):
            before = points[max(i-1,0)]
            after = points[min(i+1,len(points)-1)]
            angle = atan2(after[1]-before[1],after[0]-before[0])
            r = max(1.5,width)*.60
            edges.append([(x+(px-47-sign*r*sin(angle))*size/100,
                           z+(50-py-sign*r*cos(angle))*size/100) for sign in (1,-1)])
        verts = []
        faces = []
        if bevel and side.b.lod<2:
            # Slightly rolled front and foot of each metal stroke. At glancing
            # angles their highlights remain independent of the stone behind.
            for i,(p,q) in enumerate(edges):
                t=-.082-j*.00083
                k=i*8
                for u,v in ((.074,t),(.926,t),(1,t+.008),(1,-.008),
                            (.945,.008),(.055,.008),(0,-.008),(0,t+.008)):
                    verts.append(side.pt(p[0]+u*(q[0]-p[0]),v,p[1]+u*(q[1]-p[1])))
                if i==0:
                    faces.append(tuple(reversed(range(8))))
                else:
                    for a in range(8):
                        c=(a+1)%8
                        faces.append((k-8+a,k-8+c,k+c,k+a))
            faces.append(tuple(range(k,k+8)))
            side.b.mesh(verts,[tuple(reversed(f)) for f in faces],'yb_brass')
            continue
        for i,(p,q) in enumerate(edges):
            t = -.076-j*.00061
            for point,depth in ((p,t),(q,t),(q,.004),(p,.004)):
                verts.append(side.pt(point[0],depth,point[1]))
            k = i*4
            if k == 0:
                faces.append((3,2,1,0))
            else:
                for a in range(4):
                    c = (a+1)%4
                    faces.append((k-4+a,k-4+c,k+c,k+a))
        faces.append(tuple(range(k,k+4)))
        side.b.mesh(verts,[tuple(reversed(f)) for f in faces],'yb_brass')


def _hedge(b,x,y,w,d,side=0):
    """Clipped boxwood edge, loose flowering stems and marigold heads."""
    if b.lod>=2:
        _web_hedge(b,x,y,w,d,side)
        return
    rng=Random(4101+side)
    b.box((x,y,.062),(w-.226,d-.227,.151),'soil')
    # Individual kerbstones around the lowered planting bed.
    for s in (-1,1):
        n=round(w/.77)
        for j in range(n):
            px=x+w*((j+.5)/n-.5)
            b.box((px,y+s*(d/2-.054),.052),(w/n-.009,.101,.133),
                  'yb_edge' if rng.random()<.15 else 'stone')
        n=round((d-.234)/.64)
        for j in range(n):
            py=y+(d-.226)*((j+.5)/n-.5)
            b.box((x+s*(w/2-.056),py,.052),(.106,(d-.23)/n-.009,.133),'stone')
    def leaf(px,py,z,theta,rise,size,tone):
        c,s=cos(theta),sin(theta)
        q=size*.294
        a=(px,py,z)
        e=(px+size*c,py+size*s,z+rise)
        m=(px+size*.5*c,py+size*.5*s,z+rise*.5+size*.168)
        p=(m[0]-q*s,m[1]+q*c,m[2]+size*.084)
        t=(m[0]+q*s,m[1]-q*c,m[2]+size*.12)
        b.mesh([a,e,m,p,t],[(0,2,3),(2,1,3),(0,4,2),(2,4,1)],tone)
    def flower(px,py,z,rg):
        hue=rng.choice(('red','yb_clay','yb_petal') if side else (
            'yb_marigold','yb_marigold','yb_yellow','yb_petal','yb_petal'))
        a0=rng.uniform(0,6.283)
        if not side or b.lod==0:
            verts=[(px,py,z+.012)]
            faces=[]
            for k in range(10):
                a=a0+pi*.2*k
                r=rg*(1 if k%2 else .64)
                verts.append((px+r*cos(a),py+r*sin(a),z+(.021 if k%2 else -.001)))
                faces.append((0,k+1,1+(k+1)%10))
            b.mesh(verts,faces,hue)
            if not b.lod:
                b.sphere((px,py,z+.017),(.012,.012,.011),'yb_bud',5,2)
        else:
            b.sphere((px,py,z),(rg,rg,.027),hue,5,2)
    # Dense staggered cores are screened by folded, twisted leaves.
    nx=max(3,round(w/.221))
    ny=max(3,round(d/.209))
    for i in range(nx):
        for j in range(ny):
            px=x+(w-.55)*(i/(nx-1)-.5)+rng.uniform(-.042,.042)
            py=y+(d-.56)*(j/(ny-1)-.5)+rng.uniform(-.04,.04)
            edge=min(i,nx-i-1,j,ny-j-1)<2
            h=.236+.039*sin(i*.72+j*.36)+rng.uniform(-.039,.041)
            tone=rng.choice(('yb_hedge','yb_hardy','yb_leaf') if edge else
                            ('yb_leaf','yb_hardy','yb_olive','yb_hedge'))
            b.sphere((px,py,h),(.196,.188,.137),tone,6,3)
            for _ in range((11 if b.lod==0 else 6)+(3 if edge else 0)):
                a=rng.random()*2*pi
                colour=rng.choice((tone,'yb_leaf','yb_hedge','yb_olive',
                                   'yb_leaftip' if edge else 'yb_chartreuse'))
                r=rng.uniform(.039,.159)
                dz=rng.uniform(-.006,.124)
                leaf(px+r*cos(a),py+r*sin(a),h+dz,a,rng.uniform(.03,.128),
                     rng.uniform(.067,.161),colour)
            if j==0:
                for _ in range(13):
                    theta=-pi*.5+rng.uniform(-.96,.96)
                    leaf(px+rng.uniform(-.101,.101),py-.098,h-.028,theta,
                         rng.uniform(-.078,.118),rng.uniform(.081,.182),
                         rng.choice(('yb_leaf','yb_hardy','yb_hedge','yb_olive')))
            if edge or rng.random()<.046:
                continue
            for k in range(3 if b.lod==0 else 2):
                angle=rng.uniform(0,2*pi)
                fx=px+rng.uniform(.019,.142)*cos(angle)
                fy=py+rng.uniform(.04,.15)*sin(angle)
                top=h+.219+rng.uniform(-.042,.123)
                b.rod((px,py,h+.056),(fx,fy,top),.007,'yb_leaf',4)
                leaf(fx,fy,top-.062,angle+.362,.065,.093,'yb_leaftip')
                flower(fx,fy,top,rng.uniform(.036,.061))
    if not side:
        # Low adjustable floodlights, visible in the white gate reference.
        for i in range(6):
            px=x+(i-2.5)*w*.124
            py=y+d*.29
            b.cylinder((px,py,.355),.028,.452,'yb_frame',8)
            b.box((px,py,.548),(.326,.143,.143),'yb_frame')
            b.box((px,py+.071,.56),(.287,.018,.083),'yb_warm')
            for s in (-1,1):
                b.box((px+s*.154,py,.526),(.025,.089,.181),'yb_rubber')


def _slab(b,x,width,h,tone):
    """Stone block with shallow bevels, continuous returns and ashlar joints."""
    if b.lod>=2:
        b.box((x,0,(h+.36)*.5),(width,1.92,h-.36),tone)
        return
    rings=[]
    for z,inset in ((.361,.021),(.378,0),(h-.021,0),(h,.021)):
        u=width/2-inset
        v=.961-inset
        r=.021
        rings.extend([(x+px,py,z) for px,py in
                      ((-u+r,-v),(u-r,-v),(u,-v+r),(u,v-r),
                       (u-r,v),(-u+r,v),(-u,v-r),(-u,-v+r))])
    faces=[tuple(reversed(range(8))),tuple(range(24,32))]
    for i in range(3):
        for j in range(8):
            k=i*8+j
            m=i*8+(j+1)%8
            faces.append((k,m,m+8,k+8))
    b.mesh(rings,faces,tone)
    b.box((x,0,h+.003),(width-.048,.019,.015),'yb_edge')


def _booth(b,x,s,width,d,low):
    """Shaded office, passage-side service window, shelves and desk fixtures."""
    center=x+s*width*.186
    depth=width*.527
    b.box((center,0,.096),(depth+.114,d-.882,.194),'yb_floor')
    b.box((center,0,low-.097),(depth+.114,d-.89,.179),'yb_pale')
    b.box((center+s*(depth*.5-.052),0,low/2),(.205,d-.926,low),'yb_wall')
    f=_Side(b,(x-s*.091*width,0),-s*pi/2)
    f.box(0,.165,.496,d-.845,.235,.991,'yb_shadow')
    f.box(0,.191,low-.199,d-.822,.31,.397,'yb_lime')
    for i in range(7):
        step=(d-.898)/6
        u=(i-3)*step
        f.box(u,.041,1.715,.095,.196,1.736,'yb_frame')
        if i<6 and i!=2:
            _pane(f,u,u+step,.932,low-.346,.088,0)
        if i==2:
            f.box(u+.5*step,-.113,.99,step+.38,.69,.114,'yb_stacks')
            f.box(u+.5*step,-.196,1.235,.412,.162,.391,'yb_rubber')
            f.box(u+.5*step,-.282,1.235,.352,.016,.314,'yb_screen')
    for j in (-1,0,1):
        _workstation(f,2.37*j,1.014,.178,32+j+s,True)
        _bookcase(f,2.572*j,depth-.528,.192,2.145,2.165,Random(18+j*s))
        f.box(j*2.42,1.484,low-.214,1.191,.36,.061,'yb_cool' if j+s else 'yb_pale')
    for k in (-1,1):
        t=_Side(b,(x,-k*d/2),0 if k==1 else pi)
        a,c=sorted((-.086*width*s*k,.457*width*s*k))
        _pane(t,a,c,.133,low,.494,0)
        for i in range(6):
            t.box(a+(c-a)*i/5,.48,low/2,.091,.124,low,'yb_frame')
        t.box((a+c)/2,.421,low-.051,c-a,.293,.14,'yb_lime')


def _web_hedge(b, x, y, w, d, side=0):
    b.box((x,y,.095),(w,d,.19),'soil')
    b.box((x,y,.195),(w-.04,d-.04,.21),'yb_hedge')
    rng = Random(110+side)
    for k in (1,-1):
        b.box((x+k*(w-.37)*.5,y,.22),(.37,d,.33),'yb_hedge')
        b.box((x,y+k*(d-.37)*.5,.22),(w,.37,.33),'yb_hedge')
    count = ((293,132,41) if side else (635,305,107))[min(2,b.lod)]
    for i in range(count):
        px = x+rng.uniform(-w*.49,w*.49)
        py = y+rng.uniform(-d*.45,d*.45)
        exterior = abs(px-x)>w/2-.51 or abs(py-y)>d/2-.50
        r = rng.uniform(.08,.19) * (1 if b.lod < 2 else 1.68)
        z = (.31 if exterior else .37) + rng.uniform(-.046,.046)
        b.sphere((px,py,z),(r,r*.81,r*.67),rng.choice(('yb_leaf','yb_hedge','yb_leaftip')),5,3)
        if not exterior and rng.random()<.89:
            if side:
                tone = rng.choice(('yb_marigold','yb_clay','red','red'))
            else:
                tone = rng.choice(('yb_yellow','yb_marigold','yb_marigold'))
            if b.lod == 0:
                for j in range(2 if side else 3):
                    theta = rng.random()*pi*2
                    xx = px+.65*r*cos(theta)
                    yy = py+.65*r*sin(theta)
                    head = z+r*.72+rng.uniform(.014,.087)
                    b.sphere((xx,yy,head),(r*.24,r*.24,r*.18),tone,5,2)
            else:
                b.sphere((px,py,z+.13),(r*.42,r*.42,r*.29),tone,5,3)


def _wicket(b, center, direction, width, d, h, rng):
    """Open vehicle canopy, a glazed office and the cut-out pedestrian gate."""
    x, s = center, direction
    a, c = -width*.5,width*.5
    low = .47*h
    edge = .77*h
    for k in (-1,1):
        side = _Side(b,(x+k*width*.5,0),k*pi*.5)
        side.extents(-d*.5,d*.5,.19,0,h,.39,'yb_lime')
    if b.lod<2:
        for i in range(5):
            b.box((x+s*(width*.5-.22),-d*.033,h*(i+1)/6),
                  (.37,d-.091,.044),'yb_shadow')
    for z in (edge,h):
        b.box((x,0,z-.10),(width,d,.20),'yb_sand')
    if b.lod<2:
        _booth(b,x,s,width,d,low)
    else:
        b.box((x+s*width*.215,0,low*.5), (width*.48,d-1,low),'glass_yb_tea')
    for k in (-1,1):
        f = _Side(b,(x,-k*d*.5),0 if k==1 else pi)
        u = s*k
        # Offset glazed guard room tucked behind the open canopy.
        i,j = sorted((-.08*width*u,.46*width*u))
        if b.lod>=2:
            _ribbon(f,i,j,.09,low,1.14,.45,doors=(u*width*.16,))
        f.box(.42*width*u,.21,h*.5,width*.16,.45,h,'yb_marble')
        i,j = sorted((-u*width*.5,u*width*.36))
        fascia = sorted((-u*width*.10,u*width*.36))
        _tiles(f,*fascia,0,7,.15*h/2.25,low/7,rng,0,.30)
        _tiles(f,i,j,low,7,.48,(edge-low)/7,rng,1,.30)
        f.box(0,.06,edge,width,.24,.21,'yb_lime')
        _tiles(f,i,j,edge,4,.52,(h-edge)/4,rng,0,.41)
        f.box(0,.07,h,width,.22,.10,'yb_marble')
        f.box(-width*.299*u,.08,low-.064,width*.37,.22,.17,'light')
        for px in (-.48,-.11):
            f.box(width*px*u,.21,low/2,.25,.52,low,'yb_marble')
        if b.lod < 2:
            for t in (-.39,-.285,-.18):
                f.box(width*t*u,.57,.48,.34,.85,.96,'steel')
                f.box(width*t*u,.57,.97,.29,.70,.06,'yb_frame')
                f.box(width*t*u,.50,1.23,.072,.075,.50,'steel')
                f.box(width*t*u,.50,1.51,.19,.13,.28,'yb_frame')
                f.box(width*t*u,.425,1.49,.155,.025,.205,'yb_screen')
                f.box(width*t*u,.414,1.576,.051,.024,.066,'yb_rubber')
                f.box(width*t*u,.128,.778,.248,.051,.089,'yb_diode')
                f.box(width*t*u,.128,.271,.261,.053,.049,'yb_frame')
            # Brushed cap, vent grille and removable access panels.
            for z in (.19,low-.153,h-.151):
                f.box(.43*width*u,-.034,z,.137*width,.14,.041,'yb_shadow')
            for n in range(8):
                f.box(.425*width*u,-.071,.39+n*.047,.712,.078,.022,'yb_fins')
    # Two impact posts outside, one on either side of the pedestrian opening.
    for distance in (.64,.373*width):
        xx = x-s*(width*.5-distance)
        yy = -d*.5-.76
        b.cylinder((xx,yy,.051),.187,.094,'yb_frame',14)
        b.cylinder((xx,yy,.422),.109,.813,'steel',14)
        for zz in (.645,.736):
            b.cylinder((xx,yy,zz),.113,.05,'red',14)
        b.cylinder((xx,yy,.831),.113,.047,'silver',14,.086)
        if b.lod == 0:
            for angle in (0,pi/2,pi,3*pi/2):
                b.cylinder((xx+.146*cos(angle),yy+.146*sin(angle),.109),.018,.033,'silver',6)


def _concertina(b, s, length):
    """Scissor links, fixed rim and wheeled drive. Leave one vehicle lane clear."""
    origin = 7.28
    count = 14
    spacing = length/count
    for j in range(count+1):
        x = s*(origin+j*spacing)
        b.box((x,0,1.39),(.037,.51,.039),'silver')
        b.box((x,0,.17),(.065,.53,.058),'yb_frame')
        for k in (-1,1):
            y = .237*k
            b.box((x,y,.764),(.058,.059,1.30),'silver')
            b.rod((x,y,.113),(x,y+.081*k,.113),.108,'rubber',10)
            if b.lod < 2:
                b.rod((x,y+.082*k,.113),(x,y+.090*k,.113),.057,'steel',8)
                b.box((x,y,1.12),(.051,.054,.067),'yb_frame')
            if j < count:
                nextx = x+s*spacing
                for a in (-1,1):
                    offset = y+k*(.035+a*.013)
                    b.rod((x,offset,.686-a*.301),(nextx,offset,.686+a*.319),
                          .023,'steel',5)
                if b.lod < 2:
                    mid = (x+nextx)*.5
                    b.rod((mid,y+k*.017,.686),(mid,y+k*.078,.686),.028,'steel',8)
    xx = s*(origin+length+.175)
    b.box((xx,0,.769),(.31,.61,1.486),'yb_frame')
    for k in (-1,1):
        b.box((xx,.311*k,.843),(.272,.028,1.29),'steel')
        b.box((xx,.331*k,1.043),(.208,.022,.51),'black')
        b.box((xx,.348*k,1.157),(.15,.014,.065),'yb_brass')
        b.rod((xx,k*.257,.118),(xx,k*.342,.118),.112,'rubber',10)
    b.box((xx,0,1.52),(.34,.64,.065),'silver')
    b.cylinder((xx,0,1.588),.073,.107,'yb_marigold',12,.067)


def _gate_floor(b,w,d):
    # Seats the three separate elements on one slab, including the drive lanes.
    b.box((0,0,-.078),(w-.90,d-.90,.164),'paving')
    for i in range(-25,26):
        b.box((i*1.19,0,.004),( .014,d-.91,.009),'stone')
    for j in range(-5,6):
        b.box((0,j*.88,.004),(w-.91,.018,.010),'stone')
    for k in (-1,1):
        b.box((k*7.48,0,.006),(.176,d-.91,.01),'yb_shadow')
        b.box((k*16.34,0,.006),(.176,d-.91,.01),'yb_shadow')
        # Dark slotted drainage channel across the vehicle gate.
        b.box((k*11.89,-4.38,.008),(8.71,.19,.016),'yb_frame')
        if b.lod < 2:
            for j in range(74):
                b.box((k*(7.59+.117*j),-4.38,.014),(.035,.187,.008),'steel')


def gate(b, w=62, d=10, h=6.0):
    """Yibin south-east entrance including the eight-slab white name stone."""
    _palette(b)
    _travertine(b)
    rng = Random(913)
    _gate_floor(b,w,d)
    sw = 14.5
    height = 2.16
    b.box((0,0,.18),(sw+.06,2.04,.36),'yb_sand')
    b.box((0,0,1.25),(sw-.20,1.79,1.77),'yb_shadow')
    for i in range(8):
        tone='yb_ivory' if i in (1,5) else 'yb_strata'
        _slab(b,(i-3.5)*sw/8,sw/8-.017,height,tone)
    f = _Side(b,(0,-.962))
    for i,strokes in enumerate(_NAME):
        _brush(f,(i-2.5)*sw/8,1.28,1.24,strokes,bevel=True)
    _hedge(b,0,-3.01,sw+.05,4.08)
    for i in (-1,1):
        b.box((0,i*.984,.316),(sw+.02,.075,.08),'stone')
        width = w*.228
        _wicket(b,i*(w-width)*.5,i,width,d,h,rng)
        _hedge(b,i*(w*.5+2.7),-d*.5-1.73,8.1,3.5,side=i)
        _concertina(b,i,5.04 if i==1 else 4.75)


def _medal_letters(b, point, text, r, span, height, z, top=False):
    import bpy
    from mathutils.geometry import area_tri
    from campuskit import font
    # Bake one master per letter into the same mesh. Duplicate letters reuse
    # vertex tables. No external typeface dependency remains in the GLB.
    source = bpy.data.curves.new('Seal type', 'FONT')
    source.font = font()
    source.resolution_u = 3
    source.align_x = 'CENTER'
    source.align_y = 'CENTER'
    source.size = height
    source.extrude = .025
    obj = bpy.data.objects.new('Seal type', source)
    glyphs = {}
    try:
        for letter in set(text.strip()) - {' '}:
            source.body = letter
            mesh = obj.to_mesh()
            verts = [tuple(v.co) for v in mesh.vertices]
            faces = [tuple(p.vertices) for p in mesh.polygons]
            obj.to_mesh_clear()
            if not verts:
                continue
            xmin,xmax = min(p[0] for p in verts),max(p[0] for p in verts)
            ymin,ymax = min(p[1] for p in verts),max(p[1] for p in verts)
            glyphs[letter] = (verts,faces,max(xmax-xmin,.1*height),
                               (xmin+xmax)/2,(ymin+ymax)/2)
        # Different CJK and Latin fonts expose very different units per em.
        # Calibrate a capital height and a common baseline from the actual mesh.
        measured = [p[1] for p in glyphs[text[0]][0]]
        baseline = (min(measured)+max(measured))/2
        fy = height/(max(measured)-min(measured))
        widths = [glyphs[x][2]*fy+height*.10 if x in glyphs else .39*height for x in text]
        factor = span/sum(widths)
        fx = fy*min(1.15, factor*r)
        a = -span/2
        for letter,width in zip(text,widths):
            u = a + width*factor/2
            a += width*factor
            if letter not in glyphs:
                continue
            verts,faces,extent,ox,oy = glyphs[letter]
            angle = -u if top else u
            x,y = r*sin(u), r*cos(u)*(1 if top else -1)
            oy = oy if top else baseline
            placed=[point(x+cos(angle)*(vx-ox)*fx-sin(angle)*(vy-oy)*fy,
                          y+sin(angle)*(vx-ox)*fx+cos(angle)*(vy-oy)*fy,z+vz)
                    for vx,vy,vz in verts]
            # Subsetting CJK fonts can split straight outlines into three
            # collinear vertices. Cull these before glTF triangulation.
            keep=[face for face in faces if len(face)!=3 or
                  area_tri(*(placed[i] for i in face))>1e-7]
            b.mesh(placed,keep,'yb_copper')
    finally:
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(source)


def emblem(b, diameter=8.0):
    """Inclined freestanding school badge on the garden axis; soil at z=0."""
    _palette(b)
    _travertine(b)
    angle = .278
    scale = diameter/8
    ca,sa = cos(angle),sin(angle)
    def p(x,y,z):
        return x*scale, (ca*y-sa*z)*scale, (1.47+sa*y+ca*z)*scale
    def ring(r0,r1,z,thickness,mat):
        n = 96 if b.lod < 2 else 48
        verts,faces = [],[]
        for i in range(n):
            a = 2*pi*i/n
            for r,t in ((r0,z),(r1,z),(r1,z+thickness),(r0,z+thickness)):
                verts.append(p(cos(a)*r,sin(a)*r,t))
            a,c = 4*i,4*((i+1)%n)
            for j in range(4):
                k = (j+1)%4
                faces.append((a+j,c+j,c+k,a+k))
        b.mesh(verts,faces,mat)
    def bar(x0,x1,y0,y1,z0,z1,mat='yb_copper',shift=0.0):
        verts = [p(x+off,y,z) for z in (z0,z1)
                 for x,y,off in ((x0,y0,0),(x1,y0,0),(x1,y1,shift),(x0,y1,shift))]
        b.mesh(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)],mat)
    b.cylinder((0,0,.70*scale),1.17*scale,1.4*scale,'stone',32)
    b.rod(p(0,0,-.26),p(0,0,.025),diameter/2,'yb_strata',96)
    ring(3.94,4.0,.02,.065,'yb_ivory')
    ring(2.61,2.70,.02,.071,'yb_ivory')
    if b.lod<2:
        # Pale rim, recessed seams between stone segments and tarnished lower bead.
        ring(3.933,3.964,-.019,.127,'yb_lime')
        ring(3.977,4.014,-.271,.043,'yb_sand')
        ring(2.594,2.697,.087,.049,'yb_strata')
        for i in range(24):
            a=i*pi/12
            for r0,r1 in ((2.71,3.94),(.14,2.56)):
                b.rod(p(r0*cos(a),r0*sin(a),.022),p(r1*cos(a),r1*sin(a),.022),
                      .006*scale,'yb_edge',4)
            b.rod(p(4*cos(a),4*sin(a),-.244),p(4*cos(a),4*sin(a),.062),
                  .007*scale,'yb_edge',4)
        for r in (.95,1.08,1.21,1.34):
            for i in range(24):
                u=(-.618+i*1.236/24)*pi
                v=u+1.236*pi/24
                b.rod(p(r*sin(u),-.29-r*cos(u),.099),p(r*sin(v),-.29-r*cos(v),.099),
                      .059*scale,'yb_lime',8)
        for i in range(12):
            a=i*pi/6
            b.rod(p(1.13*cos(a),1.13*sin(a),-.46),
                  p(2.4*cos(a),2.4*sin(a),-.283),.047*scale,'yb_fins',8)
    # Low-relief laurel sprays curve up to both wings of the badge.
    for k in (-1,1):
        for j in range(29):
            a = (j+.15)*2.03/29
            for u,shift in ((1.49,-.106),(1.34,.058),(1.20,.103)):
                point0 = p(k*u*sin(a),-.29-u*cos(a),.081)
                point1 = p(k*(u+shift)*sin(a+.134),-.29-(u+shift)*cos(a+.134),.115)
                b.rod(point0,point1,.056*scale,'yb_ivory',6,.025*scale)
    # Raised copper wing, hand tool and foundation year.
    bar(-.71,.71,-.77,-.48,.02,.187)
    bar(-.13,.13,-.54,.05,.02,.187)
    bar(-.72,.72,-.04,.18,.02,.187)
    bar(-.073,.073,-2.12,-.77,.044,.201)
    # The hand forms the upper part of the 工, with four raised fingers.
    bar(-.15,.16,.15,.42,.027,.187)
    bar(-.295,.266,.36,1.06,.027,.174,'yb_copper')
    for a,c in ((-.229,1.47),(-.084,1.63),(.061,1.73),(.206,1.56)):
        bar(a-.052,a+.052,.94,c,.026,.194)
    bar(-.27,.27,.50,.91,.17,.186,'yb_oxide')
    def trace(path,z,r):
        for (x,y),(nx,ny) in zip(path,path[1:]):
            b.rod(p(x,y,z),p(nx,ny,z),r*scale,'yb_copper',8)
    trace([(-.26,.52),(-.24,.93),(-.12,1.1),(.10,1.07),(.14,.96),(-.07,.89)],.20,.051)
    trace([(-.06,.89),(.125,.81),(.15,.71)],.20,.044)
    trace([(.24,.51),(.30,.72),(.48,1.02),(.33,1.03),(.17,.89)],.19,.064)
    for k in (1,-1):
        for i in range(4):
            x0,x1 = sorted((k*(.48+.12*i),k*(1.53+.28*i)))
            bar(x0,x1,.02+.23*i,.22+.23*i,.027,.163,shift=k*.19)
            if b.lod < 2:
                for j in range(8):
                    x=x0+(x1-x0)*(j+.64)/8
                    b.rod(p(x,.12+.23*i,.161),p(x,.12+.23*i,.174),
                          .037*scale,'yb_brown',5)
    _medal_letters(b,p,'成都工业学院',3.29,2.37,.64,.09,True)
    _medal_letters(b,p,'Chengdu Technological University',3.37,3.39,.43,.085)
    _medal_letters(b,p,'1913',2.35,.48,.25,.082)

