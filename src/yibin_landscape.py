"""Detail layer in the Yibin library's 69.4 degree local frame, in metres.

The courtyard surface is z=0 in this frame (site z=.134). Rim, shrub and
lamp positions are estimates from the axial and oblique photographs. The
tree models describe growth habits rather than a survey of species.
"""
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
from random import Random

import bpy
from campuskit import Kit


def _palette(b):
    for name, rgb in {
        'yb_silvergrey': '#a5aaaa', 'yb_pearl': '#b9bebc', 'yb_pinkgrey': '#b8aea5',
        'yb_honed': '#c3bebb', 'yb_honed_dk': '#a3a09d', 'yb_coping': '#a49385',
        'yb_terra': '#a9654f', 'yb_terra_pale': '#b57963', 'yb_terra_dk': '#87574a',
        'yb_wayfinding': '#1d7188', 'yb_wayline': '#64acb7', 'yb_waybase': '#f1efdf',
        'yb_stake': '#8f6c4c', 'yb_belt': '#404c3c', 'yb_map': '#67856a',
    }.items():
        mat=b.define(name,rgb,.71)
        if b.lod>=2 or name not in ('yb_silvergrey','yb_pearl','yb_honed','yb_pinkgrey','yb_honed_dk'):
            continue
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        if not bs or bs.inputs['Base Color'].is_linked:
            continue
        uv=nt.nodes.new('ShaderNodeTexCoord')
        uv.location=(-870,100)
        # Local metre coordinates remain continuous across joints. Individual
        # pieces also vary slightly through the site-specific stone mix.
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.location=(-633,150)
        noise.inputs['Scale'].default_value=3.36
        noise.inputs['Detail'].default_value=5.1
        nt.links.new(uv.outputs['Object'],noise.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        ramp.location=(-378,210)
        for e,(at,factor) in zip(ramp.color_ramp.elements,[(.26,.73),(.743,1.18)]):
            e.position=at
            e.color=tuple(v*factor for v in mat.diffuse_color[:3])+(1.,)
        nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
        grain=nt.nodes.new('ShaderNodeTexNoise')
        grain.location=(-597,-115)
        grain.inputs['Scale'].default_value=102.
        grain.inputs['Detail'].default_value=2.
        nt.links.new(uv.outputs['Object'],grain.inputs['Vector'])
        bump=nt.nodes.new('ShaderNodeBump')
        bump.location=(-248,-145)
        bump.inputs['Strength'].default_value=.37
        bump.inputs['Distance'].default_value=.0031
        nt.links.new(grain.outputs[0],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],bs.inputs['Normal'])


class Nursery:
    """Separate prototypes retain the bark and sprig atlas UVs at every LOD."""
    def __init__(self, owner):
        self.owner=owner
        self.stock={}
        self.rng=Random(6104)

    def plant(self,kind,x,y,z,scale=1.,tall=None,angle=None,variant=0):
        from botany import build
        b=self.owner
        key=kind,variant if b.lod<2 else 0
        if key not in self.stock:
            tag={'topiary':'造型树','sapling':'幼树','ginkgo':'行道树','camphor':'庭荫树',
                 'shrub':'灌木','hedge':'矮篱','purplehedge':'红叶篱','grass':'地被'}[kind]
            p=Kit('中轴 · '+tag,b.collection,0 if kind in ('ginkgo','camphor','topiary') and b.lod==1 else b.lod,b.parent,uv=False)
            # Fixed seeds keep all anchor points independent of mesh detail.
            o=build(p,kind,seed=5327+71*key[1])
            self.stock[key]=o
            b.objects.append(o)
        else:
            o=self.stock[key].copy()
            b.link(o)
        o.location=(x,y,z)
        o.rotation_euler.z=self.rng.uniform(-pi,pi) if angle is None else angle
        o.scale=(scale,scale*self.rng.uniform(.95,1.03),tall if tall is not None else scale)
        return o

    def row(self,kind,x,y,z,length,height=.82,*,variants=1):
        n=max(1,round(length/1.86))
        # Each clipped crown can face either way along the bed. Shuffle the
        # pairs locally so the nursery keeps every subsequent tree placement.
        trays=list(range(2*variants))
        if variants>1 and self.owner.lod<2:
            Random(f'{kind}:{x}:{y}').shuffle(trays)
        for j in range(n):
            variant,turn=divmod(trays[j%len(trays)],2)
            self.plant(kind,x+length*((j+.5)/n-.5),y,z,
                       length/n*.537,height*self.rng.uniform(.914,1.049),
                       pi*turn+self.rng.uniform(-.041,.041),variant)


def _band(b, x, y, width, rows, warm=False):
    """Transverse granite courses, including their narrow expansion joints."""
    rng=Random(round(451*y))
    n=round(width/.89) if b.lod<2 else 1
    tones=('yb_honed','yb_honed','yb_pinkgrey') if warm else ('yb_silvergrey','yb_silvergrey','yb_pearl')
    for j in range(rows):
        yy=y+.45*(j-(rows-1)/2)
        for k in range(n):
            xx=x+((k+.5)/n-.5)*width
            b.box((xx,yy,-.0061+rng.uniform(-.00022,.00021)),
                  (width/n-.009,.441,.0171),rng.choice(tones))


def _wayfinding(b,x,y):
    """The inclined notice by the right entrance. Recreate a schematic from
    the building survey rather than guessing the small print in the photo."""
    for dx in (-.634,.634):
        b.box((x+dx,y,.048),(.23,.35,.093),'yb_frame')
        b.box((x+dx,y,.472),(.074,.086,.865),'steel')
        b.rod((x+dx,y,.367),(x+dx,y+.295,1.124),.035,'yb_frame',6)
    # The panel's local normal faces back towards the gate and slightly up.
    a=.592
    def patch(u,v,w,h,d,t,material,az=0.):
        vertices=[]
        for r in (d-t,d):
            for p,q in ((-w,-h),(w,-h),(w,h),(-w,h)):
                vx=u+.5*(p*cos(az)-q*sin(az))
                vy=v+.5*(p*sin(az)+q*cos(az))
                vertices.append((x+vx,y+vy*sin(a)-r*cos(a),.948+vy*cos(a)+r*sin(a)))
        b.mesh(vertices,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)
    patch(0,0,1.987,1.184,.067,.161,'yb_wayfinding')
    patch(0,-.055,1.809,.875,.073,.009,'yb_waybase')
    patch(0,.438,1.805,.051,.074,.011,'yb_wayline')
    if b.lod==2:
        return
    plan=json.loads((Path(__file__).resolve().parents[1]/'data/yibin/site.json').read_text('utf8'))
    x0,y0=plan['origin']
    theta=radians(plan['yaw'])
    c,s=cos(theta),sin(theta)
    for u in (-.793,.793):
        for v in (.528,-.538):
            patch(u,v,.022,.022,.078,.016,'silver')
    # Small embossed footprints. The real contents of the sign are unresolved.
    for item in plan['buildings']:
        east,north,ang=item['pose']
        X=(east-x0)*c+(north-y0)*s
        Y=-(east-x0)*s+(north-y0)*c
        w,d,_=item['size']
        if abs(X)>334 or abs(Y)>368:
            continue
        patch((Y-17)*.00171,-.055-X*.00106,w*.0011,d*.00151,
              .0753,.0029,'yb_map' if item['kind']!='library' else 'yb_terra',radians(ang)-theta-pi/2)
    patch(-.56,-.064,.023,.083,.077,.003,'yb_wayfinding')


def _bed(b,x,y,width,depth,h=.26,brick=False):
    """Soil, inset rim and either stone or coursed terracotta sides."""
    b.box((x,y,h/2-.061),(width-.05,depth-.05,h+.102),'yb_terra_dk' if brick else 'stone')
    b.box((x,y,h-.024),(width-.196,depth-.196,.044),'soil')
    for side in (-1,1):
        for along,w,d in ((True,width,depth),(False,depth-.17,width)):
            def position(u,v,z):
                return (x+u,y+side*v,z) if along else (x+side*v,y+u,z)
            def profile(w,t,h):
                return (w,t,h) if along else (t,w,h)
            b.box(position(0,d/2-.054,h+.021),profile(w,.129,.083),
                  'yb_terra_pale' if brick else 'yb_honed')
            if b.lod>=2:
                continue
            n=max(1,round(w/(.69 if brick else 1.53)))
            m=4 if brick else 1
            for i in range(n):
                for j in range(m):
                    mat=('yb_terra_pale' if (i*11+3*j)%8==0 else 'yb_terra') if brick else 'yb_honed_dk'
                    b.box(position(w*((i+.5)/n-.5),d/2-.031,(j+.5)*h/m),
                          profile(w/n-.009,.069,h/m-.011),mat)


def _entry(b,nursery):
    # Site photos show broad cool bands on both sides of the folding gate.
    for y in (-297.16,-292.65,-287.26,-281.41,-277.37):
        _band(b,2.,y,47.17,2 if y<-278 else 1)
    for y in (-259.58,-243.83,-238.88,-233.93):
        _band(b,2.,y,34.71,2)
    # Slightly stagger the two stands. Leave the inner bollards, bays and
    # benches at y=-263 and y=-256.6 clear on both sides.
    _wayfinding(b,18.03,-259.58)
    for side in (-1,1):
        x=2+side*20.53+(.91 if side<0 else 0)
        _bed(b,x,-258.46,5.48,3.69,.173)
        nursery.plant('sapling',x+.34*side,-258.41,.16,1.32,1.38,variant=1)
        nursery.row('hedge',x,-259.72,.17,5.12,.68)
        nursery.row('purplehedge',x,-257.23,.17,5.12,.64)
        for j in (-1,1):
            nursery.plant('shrub',x+1.98*j,-258.6,.171,.79)


def _garden_light(b,x,y,h):
    # Slim vertical diffusers visible in the official dusk elevation.
    b.box((x,y,-.008),(.326,.306,.318),'yb_honed_dk')
    b.box((x,y,.137),(.238,.212,.026),'yb_frame')
    b.box((x,y,h*.5),(.146,.135,h),'silver')
    for side in (-1,1):
        b.box((x,y+side*.068,h*.56),(.096,.018,.79*h),'white')
    b.box((x,y,h+.022),(.17,.159,.046),'yb_frame')


def _brace(b,x,y,z,scale):
    rng=Random(round(x*131)+round(y*977))
    start=rng.uniform(0.,tau)
    tie_h=rng.uniform(1.86,2.14)*scale
    for k in range(3):
        angle=start+k*tau/3+rng.uniform(-.22,.22)
        u,v=cos(angle),sin(angle)
        radius=rng.uniform(.98,1.24)*scale
        top_h=tie_h+rng.uniform(.10,.26)*scale
        b.rod((x+radius*u,y+radius*v,z-.035),(x+.143*u,y+.143*v,z+top_h),
              rng.uniform(.036,.045)*scale,'yb_stake',6,rng.uniform(.027,.034)*scale)
    b.cylinder((x,y,z+tie_h),.19*scale,.132,'yb_belt',9)


# Yibin News 171 and 252 show tiered pruning nearest the entrance and
# broader trees beyond. Stations count outwards on each side. Tie, first
# branch, last branch and spread are estimates in nursery metres, before
# applying the original plant scale. Zero tiers means an open crown.
COURT_TREES = {
    -1: (1.01, 1.23, 3.70, .69, 6), 1: (1.09, 1.34, 3.54, .71, 5),
    -2: (1.19, 1.45, 2.83, 1.03, 0), 2: (1.31, 1.64, 2.89, .95, 0),
    -3: (1.26, 1.56, 2.65, 1.14, 0), 3: (1.13, 1.39, 2.97, .99, 0),
}


def _court_brace(b, tree, station):
    """Seat three stakes in the planter and bind them at the stem ring."""
    x,y,z=tree.location
    tie=z+COURT_TREES[station][0]*tree.scale.z
    radius=.091*max(tree.scale.xy)
    rng=Random(8712+station)
    start=rng.uniform(0.,tau)
    for j in range(3):
        a=start+j*tau/3+rng.uniform(-.18,.18)
        u,v=cos(a),sin(a)
        foot=rng.uniform(.86,1.08)
        b.rod((x+u*foot,y+v*foot,z-.044),
              (x+u*radius,y+v*radius,tie+.031),
              rng.uniform(.032,.041),'yb_stake',9,.027)
    b.cylinder((x,y,tie),radius,.094,'yb_belt',16)


def _landing(b,y):
    """Two conventional broad risers, a landing and a runout back to grade.

    The continuous side paths stay at grade. Relative step heights are
    inferred. Do not cut a pit or apply a displacement to the base survey.
    """
    for j in range(2):
        w=9.13
        h=(j+1)*.108
        n=10 if b.lod<2 else 1
        for i in range(n):
            b.box((1.8+w*((i+.5)/n-.5),y+.458*j,h/2-.008),
                  (w/n-.005,.457,h+.016),'yb_honed')
        b.box((1.8,y+.458*j-.199,h+.001),(w,.037,.004),'yb_honed_dk')
    b.box((1.8,y+1.462,.094),(9.13,1.55,.244),'yb_honed')
    b.box((1.8,y+2.196,.217),(9.13,.058,.005),'yb_coping')
    start=y+2.237
    end=start+3.246
    verts=[(x,t,z) for (t,h) in [(start,.216),(end,-.004)] for
           x,z in [(-2.765,-.042),(6.365,-.042),(6.365,h),(-2.765,h)]]
    b.mesh(verts,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)],'yb_pearl')


def _avenue(b,nursery):
    rng=Random(1471)
    for y in (-207.6,-186.9,-166.2):
        _landing(b,y)
    for side in (-1,1):
        # The 2022 and later ground-level photos show three heights. A line
        # of supported slim trees, a shoulder of trimmed bushes, and beds.
        center=1.8+side*25.17
        for j in range(11):
            y=-215.21+6.49*j
            x=center+rng.uniform(-.22,.22)
            scale=rng.uniform(.966,1.122)
            nursery.plant('ginkgo',x,y,-.128,scale,scale*1.12,variant=j%3)
            _brace(b,x,y,-.124,scale)
        for j in range(6):
            _garden_light(b,1.8+side*26.246,-214.1+12.532*j,3.74)
            _garden_light(b,1.8+side*6.02,-206.172+11.052*j,1.045)
        for j in range(5):
            # Cloud-pruned small trees break up the long strip of lawn
            # between the axial route and the existing serpentine flowerbed.
            x=1.8+side*(12.03+rng.uniform(-.63,.49))
            y=-213.036+j*13.41
            # The first group sits on the paved apron around the seal.
            # Give the three root fans a shared raised bed. Its soil is
            # 112 mm above paving, the remaining stations are on lawn.
            if not j:
                _bed(b,x-side*.121,y-.397,4.39,2.067,.114)
            nursery.plant('topiary',x,y,-.13 if j else .100,rng.uniform(1.,1.42),1.22,variant=j%2)
            nursery.plant('shrub',x+side*1.31,y-.795,-.132 if j else .100,1.16,variant=1)
            nursery.plant('shrub',x-side*1.552,y-.447,-.136 if j else .100,1.04)
        # Long low terracotta planters and side shrubs seen from the road.
        # Keep the surveyed tree row at y=-223 behind these copings.
        x=1.8+side*20.72
        _bed(b,x,-224.834,12.327,1.39,.547,brick=True)
        nursery.row('hedge',x,-224.846,.542,11.96,.69)
        for j in range(4):
            nursery.plant('shrub',x+side*(j*2.807-4.124),-224.79,.534,
                          rng.uniform(.776,1.03),variant=j%2)
        # Only the first two shrubs fall inside the 17 m paved circle.
        _bed(b,1.8+side*15.392,-218.834,2.385,2.04,.114)
        for j in range(6):
            x=1.8+side*(14.782+1.22*j)
            nursery.plant('shrub',x,-218.834+rng.uniform(-.47,.47),.100 if j<2 else -.147,
                          rng.uniform(.77,1.366),variant=j%2)
        for j in range(9):
            y=-137.18+j*8.86
            # Keep trunks within the grass strip between the serpentine
            # walks. Avoid the transverse path at y=-71.
            if abs(y+71)<4.6:
                continue
            x=1+side*(32+3.5*sin(y*.078)-3.17)
            nursery.plant('ginkgo',x,y,-.132,rng.uniform(.851,1.01),1.102,variant=j%3)
            nursery.plant('shrub',x+.61,y+2.11,-.133,1.372)
            _brace(b,x,y,-.127,.952)
        # Filled-in corners at the meeting of the lawns and plinth. Do not
        # place shrubs in the hard-surfaced strip reserved for the camera.
        for x,y in [(25.1,-81.2),(24.26,-76.66),(24.71,-64.61)]:
            nursery.plant('topiary',side*x,y,-.134,1.319,1.168,variant=1)
    for j in range(3):
        _band(b,1.8,-142.15+(j-1)*1.35,45.39,1)


def _library_steps(b,nursery):
    # Existing platform x ±7.60. A narrow stone margin, expansion seams and
    # a socket with a brass cleat give the pole a legible physical footing.
    b.cylinder((0,-46,.462),.489,.076,'yb_honed_dk',24,.451)
    b.cylinder((0,-46,.514),.378,.028,'silver',24)
    for j in range(8):
        b.cylinder((.331*cos(j*pi/4),-46+.331*sin(j*pi/4),.537),.026,.018,'steel',6)
    b.rod((.146,-46,.888),(.254,-46,.978),.024,'yb_brass')
    b.rod((.237,-46,.864),(.237,-46,1.124),.018,'yb_brass')
    for side in (-1,1):
        # A pair of front-court beds bracketing the flag. Their lower double
        # ribbons and sculpted trees follow the daytime forecourt photograph.
        x=side*16.427
        _bed(b,x,-46.173,15.827,4.229,.128)
        nursery.row('purplehedge',x,-46.746,.117,15.456,.768,variants=4)
        nursery.row('hedge',x,-47.726,.121,15.361,.602,variants=4)
        for j in range(3):
            u=side*(10.583+j*5.883)
            tree=nursery.plant('topiary',u,-45.363,.117,1.414,1.37,variant=j%2)
            if b.lod<2:
                station=side*(j+1)
                tree['court_topiary']=station
                _court_brace(b,tree,station)
            else:
                _brace(b,u,-45.363,.129,.864)
            nursery.plant('shrub',u-1.172,-45.31,.117,.931)
            nursery.plant('shrub',u+1.074,-45.638,.117,.72)
        # Two taller plantings on the open flank beyond the library entrance.
        x=side*32.41
        _bed(b,x,-39.0,6.85,3.362,.153)
        nursery.plant('ginkgo',x,-39.0,.142,.826,.938,variant=2)
        nursery.row('hedge',x,-39.884,.151,6.416)
        for i in range(3):
            xx=side*(31.5+i*7.8)
            yy=-26.8+8.4*i
            if side>0:
                shade=nursery.plant('camphor',xx,yy,-.125,1.042,1.1)
                if b.lod<2:
                    shade['court_shade']=i+1
                for j in range(4):
                    nursery.plant('shrub',xx+1.692*cos(j*1.657),yy+1.71*sin(j*1.657),-.13,1.22)
        for y in (-48.37,-43.6):
            _band(b,side*16.71,y,17.589,1)
        # The 30 low hedge sections per side in site.json run from 15 to
        # 62.56 m. Bed the existing stems just above paving, clear of the lamps.
        _bed(b,side*38.78,-57.8,50.0,1.20,.061)
        for j in range(3):
            _garden_light(b,side*(26.23+13.9*j),-57.013,1.15)
        _band(b,side*26.771,-54.128,52.363,2)
    for y in (-49.637,-42.64,-51.886):
        _band(b,0.,y,52.51,1)
    for i in range(4):
        depth=5.55-i*.61
        w=15.2-i*.67
        top=.19+.105*i+.053-.134
        # The top step is continuous, so the ordinary paving joints run
        # around the pole rather than across its anchor.
        for j in range(-5,6):
            if j:
                y=-46-depth/2
                b.box((j*1.076,y+(.154 if i<3 else depth*.5),top+.001),
                      (.012,.306 if i<3 else depth,.0027),'yb_honed_dk')
        b.box((0,-46-depth*.5+.056,top+.002),(w-.078,.074,.003),'yb_coping')


def _drape_flag():
    """Drape the existing axial flag in a light breeze.

    Preserve the original hoist and star coordinates. Re-evaluate the basis
    and flutter key from the same cloth coordinates so the printed pattern remains
    attached at every frame. This runs after yibin_environment.axis().
    """
    obj=bpy.context.scene.objects.get('升旗台 · 旗面')
    if not obj or obj.type!='MESH' or obj.get('yb_draped'):
        return
    mesh=obj.data
    keys=mesh.shape_keys.key_blocks if mesh.shape_keys else None
    # Each positive/negative pair spans a continuous travelling wave.
    # The pole edge remains fixed. Stars use the same cloth coordinates.
    train=[]
    if keys:
        for n in range(2):
            for sign in (-1,1):
                key=obj.shape_key_add(name='风纹 %d %s'%(n+1,'+' if sign>0 else '-'),from_mix=False)
                key.slider_min=0.
                key.slider_max=1.
                phase='frame*0.219+0.48*sin(frame*0.093)'
                key.driver_add('value').driver.expression='max(0,%d*%s(%s))'%(sign,'sin' if not n else 'cos',phase)
                train.append((key,n,sign))
    for i,v in enumerate(mesh.vertices):
        x,y,z=v.co
        t=(x-.1)/2.88
        q=(18.55-z-.35*t*t+.064*sin(12*t)*t)/1.92
        dz=y+46.-sin(10*t+1.1*q)*(.075+.18*t)
        # The lower hem gathers below the fly. The confined folds preserve
        # an unobstructed attachment to the pole, even at the gust extreme.
        px=.1+2.295*t-.948*t*t+.042*t*sin(6*t+q)
        # Pleats are small at the hoist and loosen near the free edge.
        crease=.022*sin(26*t-2.4*q)+.012*sin(42*t+3.12*q)
        py=-46+.367*t+.151*t*sin(11*t+.867*q)+dz+t*crease
        pz=18.55-q*1.92-(.855+1.303*t)*t+.071*t*sin(10*t+q)
        v.co=(px,py,pz)
        if keys:
            keys[0].data[i].co=v.co
            keys[1].data[i].co=(px+.364*t,py+.213*t*sin(10*t+.74*q),pz+.273*t)
            for key,n,sign in train:
                w=9.67*t-1.24*q+.32*sin(5*t-q)
                scale=sign*t*(.59+.41*t)
                if n==0:
                    key.data[i].co=(px-.098*scale*sin(w),py+.207*scale*cos(w),pz-.092*scale*sin(w))
                else:
                    key.data[i].co=(px+.098*scale*cos(w),py+.207*scale*sin(w),pz+.092*scale*cos(w))
    mesh.update()
    obj['yb_draped']=True


def build(owner):
    """Attach site-specific objects to the existing library parent once."""
    if not owner.parent or owner.parent.get('source_id')!='1280204336':
        return
    _drape_flag()
    kit=Kit('主轴 · 花钵、树池与铺地',owner.collection,owner.lod,owner.parent,owner.uv)
    _palette(kit)
    nursery=Nursery(kit)
    _entry(kit,nursery)
    _avenue(kit,nursery)
    _library_steps(kit,nursery)
    kit.flush()
    owner.objects.extend(kit.objects)
