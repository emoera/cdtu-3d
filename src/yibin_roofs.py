"""Secondary roof finishes for Yibin. Dimensions in metres relative to each slab.

Y21 (1700px version) shows grouped silver exhausts left of the axis,
a long low duct across the link, and a row of dark fronts below a white
enclosure on the right. Y12 supports the small poles at Zaoqing's front.
Y20 shows slender braced poles on Zhonghong's cornice.

No service drawings or close photographs are available for the individual
vents, stair hatches, damp courses, gutters, roof drains or pipe routes.
Their dimensions and weathering are inferred. The rear residence and
library units follow the existing model, without adding a new storey.
The air intakes, number of outlets and their function are illustrative.
"""
from math import ceil, cos, pi, radians, sin
from random import Random

import bpy
from campuskit import Kit
from yibin_lake_section import SILL as ACTIVITY_SILL
from yibin_sports import _Frame

# Both main teaching courts and the activity centre have their own finishes.
# The glass library lantern and its condenser plinths are handled separately.
FINISH = {'library','waterside','teaching','office','lab','canteen','dorm','bridge','apartment'}
# Each family represents one continuous pour or waterproofing campaign.
# A wing only draws from the three nearest shades in its assigned family.
SHADES = ('#70726f','#757670','#797a74', '#827e70','#888477','#8d887a',
          '#969384','#9c988b','#a29d90', '#a5a08f','#ada897','#b5b1a2')
_BATCH = {'library':10, 'lab':4, 'waterside':7, 'office':4, 'apartment':7,
          'teaching':4, 'canteen':1, 'bridge':4, 'dorm':7}
# Distinguish the brighter rear buildings and the service bridges in the
# overhead reference. Differences are relative, not measured reflectances.
_RECOAT = {'S03':10, 'S04':7, 'S05':4, 'S07':7, 'S09':4, 'S10':4, 'S11':10,
           'S13':7, 'S14':4, 'S16':7, '1280199187':4, '1280199188':4,
           '1280199191':7, '1280204337':7, '1280204340':4}
COLORS = tuple('yroof_field'+str(i) for i in range(len(SHADES)))


def _patina(m,wall=False):
    """Weather a supported surface. All inputs are physical mesh coordinates."""
    tree = m.node_tree
    p = next((node for node in tree.nodes if node.type=='BSDF_PRINCIPLED'),None)
    if not p or p.inputs['Base Color'].is_linked:
        return
    def create(kind,x,y,name):
        node = tree.nodes.new('ShaderNode'+kind)
        node.location = (x,y)
        node.label = name
        return node
    link = tree.links.new
    coord = create('NewGeometry',-1620,420,'校园米制坐标')
    xyz = coord.outputs['Position']
    if wall:
        stretch = create('VectorMath',-1390,395,'檐下挂水')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (3.7,3.7,.36)
        link(xyz,stretch.inputs[0])
        xyz = stretch.outputs[0]
    elif m.name in COLORS:
        # Elongate runoff and dust in the local fall direction. Scaling
        # whole material batches, not individual tiles, keeps marks continuous
        # across joints and avoids repeating a circular noise motif on each wing.
        axis = ((.63,1.74,1.),(1.26,.71,1.),(1.03,.42,1.),(.51,1.26,1.))
        stretch = create('VectorMath',-1390,395,'坡向顺水冲刷')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = axis[COLORS.index(m.name)//3]
        coord = create('TexCoord',-1640,100,'屋面本地米制坐标')
        link(coord.outputs['Object'],stretch.inputs[0])
        xyz = stretch.outputs[0]
    coarse = create('TexNoise',-1120,493,'灰尘和防水层老化')
    coarse.inputs['Scale'].default_value = 1.36 if wall else .126
    coarse.inputs['Detail'].default_value = 4.4
    coarse.inputs['Roughness'].default_value = .641
    link(xyz,coarse.inputs['Vector'])
    fine = create('TexNoise',-1120,136,'细部冲刷')
    fine.inputs['Scale'].default_value = 4.13 if wall else 1.23
    fine.inputs['Detail'].default_value = 3.6
    link(xyz,fine.inputs['Vector'])
    # Rain shadow and damp edges follow the actual parapet, plant bases
    # and pipework. Avoid painted shadow polygons or view-dependent decals.
    ao = create('AmbientOcclusion',-1110,-192,'墙根潮湿带')
    ao.inputs['Distance'].default_value = 1.21 if wall else 2.16
    ao.samples = 3
    field = create('MixRGB',-844,413,'表面风化')
    field.inputs[0].default_value = .24 if wall else .434
    link(coarse.outputs['Fac'],field.inputs[1])
    link(fine.outputs['Fac'],field.inputs[2])
    stain = create('MixRGB',-619,431,'墙根与设备基座沉积')
    stain.blend_type = 'MULTIPLY'
    stain.inputs[0].default_value = .78
    link(field.outputs[0],stain.inputs[1])
    link(ao.outputs['AO'],stain.inputs[2])
    pigment = create('ValToRGB',-356,452,'渗水 · 泛白')
    base = m.diffuse_color[:3]
    ramp = pigment.color_ramp
    ramp.elements[0].position = .17
    ramp.elements[1].position = .734
    for elem,tone in ((ramp.elements[0],(.18,.165,.136)),(ramp.elements[1],(1.144,1.121,1.09)),
                      (ramp.elements.new(.383),(.714,.674,.615)),
                      (ramp.elements.new(.552),(1.01,.981,.949))):
        elem.color = tuple(c*t for c,t in zip(base,tone))+(1.,)
    link(stain.outputs[0],pigment.inputs[0])
    link(pigment.outputs[0],p.inputs['Base Color'])
    rough = create('MapRange',-415,102,'潮湿度与粗糙度')
    rough.inputs['From Min'].default_value = .19
    rough.inputs['From Max'].default_value = .59
    rough.inputs['To Min'].default_value = .488
    rough.inputs['To Max'].default_value = .907
    link(stain.outputs[0],rough.inputs[0])
    link(rough.outputs[0],p.inputs['Roughness'])
    bump = create('Bump',-372,-177,'基层细纹')
    bump.inputs['Strength'].default_value = .22
    bump.inputs['Distance'].default_value = .019 if wall else .033
    link(fine.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])


def _palette(b):
    for name,color in zip(COLORS,SHADES):
        m = b.define(name,color,.77)
        if b.lod<2:
            _patina(m)
    for key,color,metal in [('zinc','#a4a6a4',.52),('bitumen','#51514a',.03),
                            ('edge','#686760',.11),('waterproof','#726f67',.05),
                            ('hood','#c0beb1',.23),('pipe','#b7b6af',.43),
                            ('tin','#939895',.39),('base','#8c857b',.018),
                            ('grille','#434a4b',.27),('screed','#b4aea1',.015),
                            ('duct','#acaeac',.46),('ivory','#ccc8bc',.014),
                            ('apron','#e7e2d4',.28),('sky','#435358',.51),
                            ('rib','#726f59',.21),('cap','#bfbdac',.39)]:
        m = b.define('yroof_'+key,color,.675-.34*metal,metal)
        if b.lod<2 and key in ('base','ivory','screed','waterproof'):
            _patina(m,wall=key in ('base','ivory'))

def _blocked(plan, part):
    # Avoid the adjoining wing where rectangular survey envelopes overlap.
    x,y,a = part['pose']
    w,d,h = part['size']
    c,s = cos(radians(a)), sin(radians(a))
    obstructions = []
    for neighbor in plan['buildings']:
        if neighbor is part:
            continue
        u,v,r = neighbor['pose']
        width, depth, height = neighbor['size']
        if height+1.25 < h or (x-u)**2+(y-v)**2 > ((w+d+width+depth)/2+2)**2:
            continue
        du, dv = u-x, v-y
        yaw = radians(r-a)
        obstructions.append((c*du+s*dv,c*dv-s*du,cos(yaw),sin(yaw),width/2,depth/2))
    def blocked(px,py,margin):
        for ox,oy,t,k,dx,dy in obstructions:
            u, v = px-ox, py-oy
            if abs(t*u+k*v) < dx+margin and abs(t*v-k*u) < dy+margin:
                return True
        return False
    return blocked


def _sheet(b, x, y, w, d, z, mat):
    b.face([(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),
            (x+w/2,y+d/2,z),(x-w/2,y+d/2,z)], mat)


def _flats(b, rng, w, d, hole, kind, ident=None):
    # z=0 is the upper face of the structural slab. The cover has less
    # than 20 mm of field relief and sits below the existing equipment plinths.
    wx, dy = w/2-.269, d/2-.269
    if hole:
        xh, yh = hole[0]/2+.295, hole[1]/2+.295
        strips = [(-wx,wx,-dy,-yh), (-wx,wx,yh,dy),
                  (-wx,-xh,-yh,yh), (xh,wx,-yh,yh)]
    else:
        strips = [(-wx,wx,-dy,dy)]
    # Restrict a building to a narrow range from one batch of material.
    # Low-frequency weathering then spans multiple sheets without creating
    # a checkerboard effect when tilted away from the flight camera.
    tone = _RECOAT.get(ident, _BATCH[kind])
    for lo,hi,a,c in strips:
        spacing = 6.4 if b.lod == 2 else rng.uniform(3.85,5.29)
        cols = max(1,round((hi-lo)/spacing))
        rows = max(1,round((c-a)/(spacing*.858)))
        sx,sy = (hi-lo)/cols,(c-a)/rows
        for i in range(cols):
            x = lo+(i+.5)*sx
            for j in range(rows):
                y = a+(j+.5)*sy
                mat = COLORS[tone + rng.choice((-1,0,0,0,1))]
                # Laps sit over an asphalt underlay. Adjacent panels are
                # separated by a shallow reveal with a darker strip below.
                if b.lod == 2:
                    _sheet(b,x,y,sx-.029,sy-.029,.018,mat)
                    continue
                b.box((x,y,.008),(sx-.038,sy-.038,.02),mat)
                _sheet(b,x, y+sy*.5-.009,sx,.056,.011,'yroof_edge')
                _sheet(b,x+sx*.5-.009, y,.056,sy-.064,.011,'yroof_edge')
                if rng.random() < .112:
                    width = min(sx*.56,rng.uniform(.59,1.63))
                    depth = min(sy*.48,rng.uniform(.36,.89))
                    _sheet(b,x+rng.uniform(-.57,.57),y+rng.uniform(-.41,.41),
                           width,depth,.024,'yroof_waterproof')
                if b.lod == 0 and kind != 'dorm':
                    b.box((x+sx*.5-.009,y,.019),(.017,sy-.04,.018),'yroof_zinc')
        if b.lod < 2:
            # Wider, filled movement joints at 9–15 m intervals. Leave short
            # breaks in the longitudinal cover strip at each transverse joint.
            across = 2 if kind in ('waterside','office') else 3
            span = 3 if kind in ('apartment','canteen') else 2
            for j in range(span,rows,span):
                b.box(((lo+hi)*.5,a+j*sy,.019),(hi-lo-.083,.113,.028),'yroof_edge')
            for i in range(across,cols,across):
                for j in range(0,rows,span):
                    step = min(rows-j,span)
                    b.box((lo+i*sx,a+(j+.5*step)*sy,.024),
                          (.097,step*sy-.124,.037),'yroof_rib')


def _upstand(b, length, blocked, drain, inner=False):
    # Canted waterproofing fillet, counter-flashing and recessed drain.
    # Frame +Y points into the roof. All sizes follow the same elevation.
    count = max(1,ceil(length/3.75))
    span = length/count
    pitch = .389 if inner else .201
    for j in range(count):
        x = (j+.5-count*.5)*span
        if blocked(*b.xyz((x,.24,0.))[:2],span*.54):
            continue
        lip = [(pitch,.026),(pitch,.31),(pitch+.095,.31),
               (pitch+.203,.074),(pitch+.372,.059),(pitch+.372,.015)]
        verts = [(x+u,y,z) for u in (-span*.5+.003,span*.5-.003) for y,z in lip]
        n = len(lip)
        sides = [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
        b.mesh(verts,sides+[tuple(range(n)),tuple(reversed(range(n,n*2)))],
               'yroof_waterproof')
        b.box((x,pitch+.054,.312),(span-.007,.138,.041),'yroof_zinc')
        if drain and j in (0,count-1):
            y = pitch+.65
            b.box((x,y,.046),(.63,.412,.061),'yroof_bitumen')
            for k in range(-3,4):
                b.box((x+.08*k,y,.088),(.038,.411,.032),'yroof_zinc')


def _perimeter(b,w,d,hole,kind,blocked):
    # Dormitory eaves already have a channel along the two long sides.
    for i in range(4):
        a = i*pi/2
        length, depth = (w,d) if i%2==0 else (d,w)
        f = _Frame(b, sin(a)*depth/2,-cos(a)*depth/2,angle=a)
        _upstand(f,length-.833,blocked,kind!='dorm' or i%2==1)
        if hole:
            l,t = (hole[0],hole[1]) if i%2==0 else (hole[1],hole[0])
            inner = _Frame(b,sin(a)*t/2,-cos(a)*t/2,angle=a+pi)
            _upstand(inner,l+.475,blocked,True,True)


def _pipes(b,w,d,hole):
    # Tie into the already modelled service bank and roof stair enclosure.
    # The trunk remains on the solid rear strip, clear of courtyard and door.
    margin = min((w-hole[0])/2,(d-hole[1])/2) if hole else min(w,d)*.47
    if margin < 6.4:
        return
    width = min(6.3,w*.3)
    x0, x1 = -.25*w+width*.5, .20*w
    sy = d*.5-margin*.5-1.
    y = sy-.91
    hy = d*.5-(margin*.49 if hole else d*.26)
    for side in (-1,1):
        start, end = x0+.957+side*.098, x1-side*.098
        lane = y+side*.098
        z = .224
        path = [(x0-.012,hy+side*.098,z),(start,hy+side*.098,z),
                (start,lane,z),(end,lane,z),(end,sy,z)]
        for a,c in zip(path,path[1:]):
            b.rod(a,c,.064,'yroof_pipe',n=7)
        for cx,cy,_ in path[1:-1]:
            b.cylinder((cx,cy,z),.082,.16,'yroof_zinc',n=8)
    n = ceil((x1-x0-.92)/2.96)
    for j in range(n+1):
        x = x0+.96+(x1-x0-.96)*j/n
        b.box((x,y,.087),(.2,.52,.169),'concrete')
        b.box((x,y,.278),(.093,.339,.047),'yroof_zinc')
    # Thin metal flashing at the foot of the stair enclosure.
    depth = min(4.2,margin-.84)
    for side in (-1,1):
        b.box((x0-width/2+side*(width/2+.056),hy,.11),
              (.124,depth+.091,.216),'yroof_edge')


def _vent_row(b,w,d,hole,ident,blocked):
    # Y21 and the overhead view only support broad placement of these
    # low units. Avoid implying a particular mechanical system or brand.
    margin = (d-hole[1])/2 if hole else d/2
    n = 5 if ident=='1280199186' else 3
    origin = -.28*w if n==3 else .19*w
    y = -d*.5+.32*margin
    x0 = origin-(n-1)*.97
    if any(blocked(x0+i*1.94,y,1.65) for i in range(n)):
        return
    for i in range(n):
        x = x0+i*1.94
        h = .903 if i%3 else .799
        b.box((x,y,.119),(1.41,1.69,.211),'concrete')
        b.box((x,y,.22+h/2),(1.216,1.435,h),'yroof_hood')
        b.box((x,y-.72,h/2+.208),(1.056,.061,h-.168),'yroof_bitumen')
        for j in range(5):
            b.box((x,y-.762,.376+j*(h-.3)/4),(1.081,.079,.038),'yroof_zinc')
        b.cylinder((x,y,h+.246),.453,.068,'frame',n=14)
        for j in range(-3,4):
            b.box((x+j*.109,y,h+.299),(.041,.849-.037*j*j,.024),'yroof_zinc')
        b.box((x,y+.823,.324),(.368,.478,.315),'yroof_edge')
    b.box((origin,y+1.024,.311),(n*1.935,.325,.264),'yroof_zinc')
    for s in (-1,1):
        b.box((origin+s*(n-.55)*.965,y+1.024,.108),(.203,.443,.184),'concrete')


def _mast(b,x,y,h,blocked):
    # Y20 has a sparse line of short, braced poles on the lake side.
    if blocked(x,y,1.52):
        return
    b.box((x,y,.163),(.514,.54,.309),'concrete')
    b.cylinder((x,y,h*.5),.061,h,'yroof_pipe',n=8,r2=.024)
    for side in (-1,1):
        b.rod((x,y,h*.58),(x+.69*side,y,.104),.031,'yroof_zinc',n=5)
        b.box((x+.69*side,y,.071),(.211,.271,.129),'yroof_edge')
    b.box((x,y,h-.22),(.161,.136,.296),'frame')


def _library(b,w,d,blocked,rng):
    """Tie the two existing condenser banks together behind the glass cap."""
    # The actual library deck is 0.79 m below its parapet. The low cap
    # has a drum radius of 0.168*min(w,d)+0.37, clear of both risers.
    from yibin_atrium import skylight_radius
    # The structural slab fills the four corners around the round drum.
    _flats(b,rng,w-.57,d-.57,(2*skylight_radius(w,d),)*2,'library')
    if b.lod == 2:
        return
    _perimeter(b,w-.57,d-.57,None,'library',blocked)
    for s in (-1,1):
        x = (w*.34-4.61)*s
        start = -d*.235
        for dy in (-.145,.145):
            px = x+dy
            b.rod((px,start,.317),(px,-start,.317),.102,'yroof_pipe')
            for sy in (start,0.,-start):
                b.rod((px,sy+s*dy,.317),(s*(w*.34-3.01),sy+s*dy,.317),
                      .078,'yroof_pipe')
                b.cylinder((px,sy+s*dy,.317),.117,.24,'yroof_zinc',n=8)
        for j in range(11):
            y = start*(1-j/5)
            b.box((x,y,.113),(.717,.245,.211),'concrete')
            b.box((x,y,.423),(.536,.116,.041),'yroof_zinc')



def _louvers(b,x,y,z,w,h):
    """A small recessed air intake with an aluminium hood."""
    b.box((x,y,z),(w,.09,h),'yroof_grille')
    for side in (-1,1):
        b.box((x+side*w*.5,y-.038,z),(.085,.15,h+.08),'yroof_screed')
    b.box((x,y-.113,z+h*.5),(w+.18,.345,.077),'yroof_tin')
    for i in range(7):
        b.box((x,y-.071,z+(i-3)*h/7),(w-.042,.12,h*.042),'steel')


def _rainhead(b,x,y,top):
    """Square hopper into a wall-mounted pipe ending above a strainer."""
    b.box((x,y,top-.133),(.354,.276,.264),'yroof_tin')
    b.box((x,y,top+.017),(.407,.319,.059),'yroof_edge')
    b.cylinder((x,y,(top-.059)*.5),.077,top-.298,'yroof_pipe',n=10)
    for z in (.382,top-.416):
        b.cylinder((x,y,z),.093,.071,'yroof_tin',n=10)
        b.box((x,y-.094,z),(.128,.204,.062),'yroof_edge')
    b.rod((x,y,.136),(x,y+.302,.105),.077,'yroof_pipe',n=8)
    b.box((x,y+.31,.043),(.508,.472,.052),'yroof_bitumen')
    for i in range(-2,3):
        b.box((x+i*.081,y+.3,.071),(.04,.425,.018),'yroof_tin')


def _finish_core(b,w,d,high):
    # The original access room from yibin_facades._roof is retained.
    # Leave the south-facing door and the side pipe penetration clear.
    b.box((0,0,.194),(w+.11,d+.11,.354),'yroof_base')
    for side in (-1,1):
        b.box((side*(w/2+.008),0,(high+.29)*.5),
              (.019,d+.021,high-.362),'yroof_ivory')
        b.box((0,side*(d/2+.009),(high+.29)*.5),
              (w+.012,.022,high-.362),'yroof_ivory')
    b.box((0,0,high+.088),(w+.092,d+.086,.032),'yroof_screed')
    b.box((0,d*.5+.115,high-.088),(w+.08,.164,.158),'yroof_tin')
    _rainhead(b,w*.5-.438,d*.5+.168,high-.046)
    f = _Frame(b,0,0,angle=pi)
    _louvers(f,.144*w,-d/2-.046,.56*high,min(w*.45,2.12),.437*high)
    b.box((0,-d/2-.105,.389),(1.572,.251,.098),'yroof_screed')
    b.box((0,-d/2-.201,.216),(1.758,.514,.26),'yroof_base')
    b.box((0,-d/2-.051,.239),(1.285,.068,.287),'frame')
    b.box((.423,-d/2-.102,.944),(.056,.077,.316),'yroof_tin')


def _existing_core(b,w,d,hole,blocked):
    margin = min((w-hole[0])/2,(d-hole[1])/2) if hole else min(w,d)*.47
    if margin<3.25 or min(w,d)<10:
        return
    width,depth = min(6.3,w*.3),min(4.2,margin-.84)
    x,y = -.25*w,d*.5-(margin*.49 if hole else d*.26)
    if y+depth*.5+.73>d*.5-.3 or blocked(x,y,.5*width+.58):
        return
    _finish_core(_Frame(b,x,y),width,depth,1.82)


def _duct(b,length,z=.524):
    # Seamed galvanised duct on sleepers, with paired offsets curving down
    # to a waterproof curb at each end. The pitch is in real metres.
    b.box((0,0,z),(length,.694,.438),'yroof_duct')
    n = max(2,round(length/2.34))
    for j in range(n+1):
        u = (j/n-.5)*length
        b.box((u,0,z),(.061,.752,.479),'yroof_tin')
        b.box((u,0,(z-.18)*.5),(.238,1.029,z-.205),'yroof_base')
    for s in (-1,1):
        x = s*(length*.5+.263)
        b.box((x,0,z*.5+.089),(.558,.695,z+.251),'yroof_duct')
        b.box((x,0,.105),(.806,.93,.187),'yroof_edge')
        b.box((x,0,.185),(.653,.747,.071),'yroof_tin')


def _flue(b,x,y,h,wide=False):
    """Paired metal uprights, with a capped or turned outlet and flashings."""
    r = .291 if wide else .197
    b.box((x,y,.137),(.983,.982,.249),'yroof_base')
    b.cylinder((x,y,.318),r+.109,.21,'yroof_bitumen',n=10,r2=r+.033)
    b.cylinder((x,y,h*.5+.113),r,h-.258,'yroof_duct',n=12)
    for z in (.49,h-.316):
        b.cylinder((x,y,z),r+.041,.071,'yroof_tin',n=12)
    b.cylinder((x,y,h+.073),r*.94,.204,'yroof_grille',n=12)
    b.cylinder((x,y,h+.238),r+.121,.141,'yroof_tin',n=12,r2=r*.762)


def _main_plant(b,w,d,hole,right,blocked):
    """Y21 distinguishes the long light service run on Zaoqing A from
    Pengbing A's row of six dark vents and the low box behind it. Neither
    exact dimensions nor technical function can be recovered from the image.
    Keep the original fans in yibin_rooms and the entire court open.
    """
    _pipes(b,w,d,hole)
    if right:
        # The bank on the east-facing front is a single low service unit.
        g = _Frame(b,.222*w,-d*.5+3.246)
        g.box((0,0,.151),(12.418,2.362,.284),'yroof_base')
        g.box((0,0,.946),(12.059,1.993,1.341),'yroof_tin')
        g.box((0,0,1.631),(12.214,2.124,.151),'yroof_screed')
        for i in range(6):
            x = (i-2.5)*1.974
            _louvers(g,x,-1.029,.933,1.609,1.087)
            g.box((x,.05,1.739),(1.622,1.792,.089),'yroof_tin')
        # Small white enclosure, behind the front bank in the aerial view.
        p = _Frame(b,.24*w,-d*.5+10.19)
        p.box((0,0,1.091),(6.62,4.218,2.155),'yroof_ivory')
        p.box((0,0,2.143),(6.865,4.451,.174),'yroof_tin')
        p.box((0,-2.143,.953),(1.285,.072,1.814),'frame')
        _finish_core(p,6.62,4.218,2.143)
        _duct(_Frame(b,.24*w+1.653,-d*.5+6.136,angle=.5*pi),2.429,.64)
        _flue(b,.24*w-4.792,-d*.5+8.65,1.901,True)
        _flue(b,.24*w-5.98,-d*.5+8.65,1.402)
        _duct(_Frame(b,.5*w-3.12,4.154,angle=pi*.5),13.133)
    else:
        # The low ridge on the right and the louvred uprights on the left
        # are both visible in Y21. The glazed stair core stays unobstructed.
        for side in (-1,1):
            px = side*(hole[0]*.5+1.775)
            _duct(_Frame(b,px,-1.19,angle=pi*.5),hole[1]-1.865,.861)
        _duct(_Frame(b,14.693,-d*.5+4.796),8.21,.622)
        for x,y,h in [(18.26,-d*.5+3.15,1.842),(19.569,-d*.5+3.15,1.4),
                      (-13.67,-10.83,1.979),(-13.67,-8.71,1.613)]:
            _flue(b,x,y,h)
        _mast(b,w*.5-2.91,-d*.5+2.026,2.35,blocked)


def _west_service(b,part):
    # Two upright banks and the duct on the link are visible on the left
    # of Y21. Do not assume the other bridges support similar equipment.
    w,d,h = part['size']
    if part['kind']=='bridge' and w==32. and d==13.7:
        _duct(_Frame(b,.12,-2.337),24.21,.827)
        for i in range(3):
            _flue(b,8.611+i*1.361,-3.522,1.802+i*.168,i==0)
    elif part['kind']=='teaching' and part['id']=='1280204338':
        _duct(_Frame(b,3.,-d*.5+3.97),16.47,.778)
        _duct(_Frame(b,13.,-4.634,angle=pi*.5),14.518,.685)
        for x,n in ((-15.817,2),(13.261,3)):
            for i in range(n):
                _flue(b,x+i*1.32,-d*.5+2.102,1.839+.265*(i%2),i==0)
        _flue(b,11.735,-d*.5+5.45,2.12,True)
    elif part['kind']=='canteen' and part['id']=='1280199186':
        _duct(_Frame(b,28.28,-2.58,angle=pi*.5),31.221,.833)
        for k in range(5):
            _flue(b,26.405,-9.8+2.163*k,1.721+.193*(k%3),True)

def _span_roof(b,w,d):
    """S08. Four pale north-south roof bays visible in the overhead view.
    The skin is folded sheet over the original large-span slab. Keep the
    ridge below the existing parapet so the exterior elevation is intact.
    """
    pitch = (w-1.54)/4
    run = d-1.64
    half = (pitch-.402)*.5
    for i in range(4):
        x = (i-1.5)*pitch
        for s in (-1,1):
            side = _Frame(b,x,0,angle=pi if s<0 else 0)
            verts = [(u,v,.646-.49*u/half+t)
                     for t in (-.036,0.) for u,v in
                     ((0,-run/2),(half,-run/2),(half,run/2),(0,run/2))]
            side.mesh(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                             (2,3,7,6),(3,0,4,7)],'yroof_apron')
            # Fold the two end returns down to the roof.
            for end in (-1,1):
                v = end*run/2
                face = [(0,v,.053),(half,v,.053),(half,v,.156),(0,v,.646)]
                side.face(face if end<0 else face[::-1],'yroof_cap')
            for j in range(1,12):
                t = j/11.
                side.box((half*t,0,.66-.49*t),(.044,run,.063),'yroof_cap')
        b.box((x,0,.665),(.236,run+.22,.053),'yroof_apron')
    for i in range(-2,3):
        x = pitch*i
        b.box((x,0,.118),(.398,run+.27,.109),'yroof_rib')
        for s in (-1,1):
            b.box((x+s*.176,0,.168),(.055,run+.27,.158),'yroof_tin')
            b.box((x,s*run*.487,.184),(.235,.526,.039),'yroof_grille')


def _hall_caps(b,w,d):
    from yibin_auditorium import decks
    # Apply the finishes to the two solid roofs inside the open metal screen.
    for (lo,hi,near,far,z),mat in zip(decks(w,d),(3,1)):
        span = hi-lo-.16
        run = far-near-.16
        x = (lo+hi)*.5
        y = (near+far)*.5
        b.box((x,y,z+.009),(span,run,.021),COLORS[mat])
        n = round(span/1.213)
        for i in range(1,n):
            b.box((x+span*(i/n-.5),y,z+.043),(.054,run,.088),'yroof_tin')
        for s in (-1,1):
            b.box((x+s*(span*.5-.132),y,z+.112),(.208,run,.211),'yroof_edge')
            b.box((x,y+s*(run*.5-.096),z+.107),(span,.19,.192),'yroof_tin')
    for x in (-w*.414,w*.443):
        _duct(_Frame(b,x,1,z=.0595,angle=pi/2),d*.466,.653)


def _screen(b,length,height,finish='yroof_tin'):
    """Open-backed sloping service louvres with a gap below the blades."""
    steps = max(2,ceil(length/1.84))
    for i in range(steps+1):
        x = length*(i/steps-.5)
        b.box((x,0,.106),(.343,.389,.207),'yroof_base')
        b.box((x,0,height*.5),(.108,.126,height),'yroof_grille')
    for i in range(9):
        z = .249+(height-.331)*i/8
        b.box((0,.083,z),(length+.152,.133,.087),finish)
    b.box((0,.032,height),(length+.19,.254,.071),finish)


def _bank_screen(b,w,d,hole,kind,blocked,sides=True):
    # Align to the existing, uncovered fan cells built by yibin_facades.
    # Leave access on the inward (+/- Y) side, never seal the exhaust.
    margin = min((w-hole[0])*.5,(d-hole[1])*.5) if hole else min(w,d)*.47
    count = min(9 if kind=='canteen' else 6,max(1,int(.14*w)))
    length = count*1.33+.66
    x,y = .20*w, d*.5-margin*.53
    if y+1.38>d*.5-.6 or any(blocked(x+u,y,1.809) for u in (-length*.5,0,length*.5)):
        return
    _screen(_Frame(b,x,y+1.135),length,1.617)
    if sides:
        for s in (-1,1):
            _screen(_Frame(b,x+s*length*.5,y-.014,angle=-s*pi*.5),
                    2.143,1.601,'yroof_cap')


def _flashing_walk(b,length,width=.93):
    """Kerbs, non-slip pavers and service covers between two risers."""
    count = max(3,round(length/1.24))
    step = length/count
    b.box((0,0,.042),(length,width+.157,.053),'yroof_waterproof')
    for i in range(count):
        x = step*(i+.5-count*.5)
        b.box((x,0,.089),(step-.038,width,.057),
              'yroof_screed' if i%7 else 'yroof_tin')
    for s in (-1,1):
        b.box((0,s*(width+.097)*.5,.084),(length+.038,.062,.127),'yroof_edge')


def _light(b,length,width,height):
    """Raised ventilating monitor. Dark glazing stands on a metal curb."""
    b.box((0,0,.113),(length+.435,width+.413,.196),'yroof_base')
    b.box((0,0,height*.5+.089),(length+.062,width+.065,height),'yroof_grille')
    b.box((0,0,height+.113),(length,width,.079),'yroof_sky')
    divisions = max(3,round(length/1.517))
    for i in range(divisions+1):
        b.box((length*(i/divisions-.5),0,height+.158),
              (.073,width+.174,.099),'yroof_tin')
    for s in (-1,1):
        b.box((0,s*width*.5,height+.146),(length+.095,.113,.103),'yroof_zinc')
        _louvers(b,s*length*.292,-width*.5-.059,
                 height*.5+.103,length*.228,height*.563)


def _tower_plant(b,w,d,high,ident):
    """Cap the cores at the back of the residential slabs with distinct
    service aprons. Keep the existing stair door and AC openings clear.
    """
    y = -.269*d
    if high:
        # Stair silhouettes already rise five metres above the slab.
        # A lower hood, access grilles and short flues flank their landings.
        for s in (-1,1):
            x = s*.197*w
            g = _Frame(b,x,d*.5-1.181)
            g.box((0,0,1.992),(w*.149,.872,3.953),'yroof_ivory')
            g.box((0,-.122,4.019),(w*.154,1.059,.153),'yroof_tin')
            _louvers(g,s*2.,-.477,2.81,2.33,1.246)
            g.box((-s*1.617,-.464,1.205),(1.517,.105,2.371),'yroof_edge')
            g.box((-s*1.617,-.701,2.398),(1.868,.671,.157),'yroof_tin')
        _duct(_Frame(b,0,0),.602*w,.697)
        _light(_Frame(b,(-.09 if ident=='S11' else .09)*w,y),
               5.063,2.255,1.265)
        _flashing_walk(_Frame(b,-.212*w,-1.148),.371*w,.637)
        for s in (-1,1):
            for j in range(2 if s==1 else 3):
                _flue(b,s*(w*.5-2.62-j*1.687),y,1.684+.463*(j%2),j!=1)
        # Rooftop domestic stainless water tank on steel I-beam cradle + elevator
        # machine room penthouse with louver vents and service safety rail.
        tx = (.28 if ident=='S11' else -.28)*w
        b.box((tx,y+.65,.12),(4.8,3.2,.24),'yroof_base')
        b.box((tx,y+.65,1.42),(4.2,2.6,2.36),'yroof_tin')
        b.box((tx,y+.65,2.64),(4.35,2.75,.11),'yroof_cap')
        for k in range(-2,3):
            b.box((tx+k*.82,y-.66,1.42),(.045,.06,2.30),'yroof_zinc')
        # Elevated elevator machine room penthouse beside central duct.
        mx = (-.04 if ident=='S11' else .04)*w
        b.box((mx,d*.20,1.72),(6.4,4.8,3.44),'yroof_ivory')
        b.box((mx,d*.20,3.48),(6.65,5.05,.16),'yroof_screed')
        _louvers(_Frame(b,mx,d*.20),0,-2.42,2.15,3.2,.95)
        b.box((mx,d*.20-2.46,1.08),(1.28,.08,2.16),'frame')
    else:
        _bank_screen(b,w,d,None,'apartment',lambda *args:False)
        _duct(_Frame(b,-6.55,y),13.812,.711)
        _light(_Frame(b,8.82,y+.314),7.644,3.616,1.417)
        for j in range(3):
            _flue(b,-17.738+j*1.347,-.17,1.791-.228*(j%2),True)
        # S10 rooftop water-tank cabinet and elevator-machine penthouse.
        b.box((-9.8,d*.18,.12),(4.4,3.0,.24),'yroof_base')
        b.box((-9.8,d*.18,1.32),(3.8,2.4,2.16),'yroof_tin')
        b.box((-9.8,d*.18,2.44),(3.96,2.56,.10),'yroof_cap')
        b.box((1.2,d*.18,1.58),(5.8,4.4,3.16),'yroof_ivory')
        b.box((1.2,d*.18,3.20),(6.05,4.65,.15),'yroof_screed')
        _louvers(_Frame(b,1.2,d*.18),0,-2.22,1.98,2.8,.86)


def _north_fan(b,top):
    """Zhonghong north court. Y22 shows low pale metalwork against a
    darker base. The coil face, return folds and split covers are inferred.
    The cabinet starts at .29 m, the fan rim .0295 m above its top.
    """
    # Sleeper, waterproof curb and pressed rail under the existing chassis.
    b.box((0,-.085,.048),(1.213,1.628,.087),'yroof_waterproof')
    b.box((0,-.078,.104),(1.147,1.531,.094),'yroof_base')
    b.box((0,0,.327),(1.052,1.124,.068),'yroof_grille')
    b.box((0,0,top-.021),(1.036,1.119,.062),'yroof_hood')
    # Finned intake on the return. Keep the top discharge open.
    lo,hi = .408,top-.116
    z,h = (lo+hi)*.5,hi-lo
    b.box((-.507,0,z),(.045,.887,h),'yroof_grille')
    for j in range(6):
        b.box((-.533,0,z+h*((j+.5)/6-.5)),(.042,.845,.028),'yroof_tin')
    for s in (-1,1):
        b.box((-.521,s*.449,z),(.062,.046,h+.029),'yroof_hood')
    # Two removable service panels along the pipe side.
    for x in (-.224,.224):
        b.box((x,-.542,z),(.425,.029,h+.026),'yroof_duct')
        b.box((x-.134,-.566,z+.211*h),(.086,.027,.042),'yroof_grille')


def _service_side(b):
    """A lower louvred cabinet against the west side of the stair riser.
    The original door and vent face away from this connection.
    """
    # Seat the access step and the cabinet on the same deck as the fans.
    b.box((0,-2.454,.096),(1.798,.665,.184),'yroof_base')
    b.box((-4.954,0,.046),(3.874,3.819,.086),'yroof_waterproof')
    b.box((-4.932,0,.227),(3.663,3.59,.066),'yroof_tin')
    b.box((-4.906,0,.127),(3.624,3.543,.229),'yroof_base')
    b.box((-4.941,0,.778),(3.527,3.33,1.186),'yroof_edge')
    b.box((-4.942,0,1.409),(3.732,3.512,.146),'yroof_cap')
    _louvers(_Frame(b,-4.919,0,angle=pi),0,-1.697,.826,2.716,.821)
    _louvers(_Frame(b,-4.919,0,angle=-.5*pi),0,-1.827,.826,2.47,.821)
    for j in range(3):
        x = -5.854+j*.932
        b.box((x,0,1.49),(.066,3.508,.091),'yroof_tin')
    # Folded standing seams and edge trim on the existing core cap.
    b.box((0,0,1.927),(6.588,4.509,.067),'yroof_tin')
    for i in range(-2,3):
        b.box((1.105*i,0,1.977),(.041,4.478,.045),'yroof_zinc')
    for s in (-1,1):
        b.box((s*3.277,0,1.928),(.067,4.536,.142),'yroof_edge')
        b.box((0,s*2.246,1.928),(6.542,.07,.142),'yroof_edge')
    b.box((-.887,-.35,2.038),(3.065,1.13,.237),'yroof_grille')
    b.box((-.887,-.35,2.197),(3.219,1.222,.087),'yroof_hood')


def _stair_canopy(b):
    """Light maintenance canopy on posts over the back of a roof stair."""
    for x in (-3.672,3.672):
        for y in (1.109,3.624):
            b.box((x,y,.109),(.327,.327,.205),'yroof_edge')
            b.box((x,y,1.172),(.129,.119,2.319),'yroof_tin')
        b.box((x,2.363,2.323),(.152,3.196,.166),'yroof_grille')
    for y in (1.112,3.622):
        b.box((0,y,2.424),(7.849,.142,.174),'yroof_tin')
    b.box((0,2.36,2.528),(8.113,3.264,.061),'yroof_cap')
    for j in range(-5,6):
        b.box((j*.699,2.36,2.575),(.046,3.264,.055),'yroof_tin')
    b.box((0,4.037,2.469),(8.204,.157,.159),'yroof_rib')
    _rainhead(b,-3.676,4.045,2.391)


def _individual(b,part,blocked):
    """Low details limited to the distinct patterns of each wing.
    Heights, sheet pitches and hardware remain indicative. No part of a
    courtyard, entrance or roof light is replaced or masked.
    """
    kind, ident, hole = part['kind'],part['id'],part['court']
    w,d,h = part['size']
    if kind=='apartment':
        _tower_plant(b,w,d,part['floors']>=14,ident)
    elif kind=='office' and hole:
        _stair_canopy(_Frame(b,-.25*w,d*.5-.49*min((w-hole[0])/2,(d-hole[1])/2)))
        # Yuebin: shadow gap and raised service route around the inner well.
        _bank_screen(b,w,d,hole,kind,blocked)
        _flashing_walk(_Frame(b,0,-10.039),22.465,1.27)
        for s in (-1,1):
            _flashing_walk(_Frame(b,s*10.516,-.744,angle=pi*.5),16.937)
        _duct(_Frame(b,-16.038,-3.928,angle=pi*.5),18.25,.558)
        for i in range(3):
            _flue(b,-16.02+i*1.538,-16.192,1.87-i*.173,i==0)
        # The two shorter exhausts and narrow service sill on the back.
        _duct(_Frame(b,4.334,-16.339),11.392,.786)
        for i in range(2):
            _flue(b,12.087+i*1.456,-16.026,1.528+.298*i,True)
        # Additional louvered HVAC equipment enclosure screen & access rail on Yuebin.
        _screen(_Frame(b,-13.5,-13.2),7.2,1.82,'yroof_tin')
        _screen(_Frame(b,8.2,-13.6),9.4,1.68,'yroof_cap')
    elif kind=='waterside':
        if hole:
            _service_side(_Frame(b,-.25*w,d*.5-.49*min((w-hole[0])/2,(d-hole[1])/2)))
            _duct(_Frame(b,-14.257,-4.493,angle=.5*pi),15.203,.602)
            _flashing_walk(_Frame(b,3.016,-11.28),18.548)
        elif '湖侧' in part['name']:
            _duct(_Frame(b,-.346*w,-1.029),5.048,.561)
            _bank_screen(b,w,d,None,kind,blocked,False)
        elif '南端' in part['name']:
            _flashing_walk(_Frame(b,1.584,-1.537),13.37,.789)
    elif kind=='canteen' and hole:
        _bank_screen(b,w,d,hole,kind,blocked,False)
        # The central rectangle in the overview cannot distinguish a
        # skylight from an open court at this scale. Keep the court open.
        for i in range(3):
            x = -31.22+3.129*i
            _duct(_Frame(b,x,.998,angle=.5*pi),24.909,.879)
            _flue(b,x,-14.353,2.19-.16*i,True)
        _light(_Frame(b,-13.61,-21.173),8.26,3.793,1.186)
        _duct(_Frame(b,1.63,27.461),29.284,.768)
        # Commercial kitchen electrostatic exhaust plenums & grease risers.
        for sx in (-19.5,-8.5,10.5):
            b.box((sx,22.8,.12),(4.4,2.8,.24),'yroof_base')
            b.box((sx,22.8,1.15),(3.9,2.3,1.86),'yroof_duct')
            _louvers(_Frame(b,sx,22.8),0,-1.18,1.15,3.1,1.18)
            _flue(b,sx+1.3,23.9,2.85,True)
    elif ident=='S06':
        _light(_Frame(b,8.345,.021),16.933,6.183,.623)
        _light(_Frame(b,-11.419,.04),9.271,5.358,.503)
        _light(_Frame(b,-10.979,11.568),10.516,2.796,.964)
        _duct(_Frame(b,-11.12,-8.985,angle=pi*.5),8.045,.611)
    elif kind=='library':
        # Light service lanes beside the six existing condenser pads.
        for s in (-1,1):
            _flashing_walk(_Frame(b,22.761*s,0,angle=pi*.5),38.692,.847)
            if b.lod==1:
                # The close variant already has guards in yibin_landmarks.
                # The top edge of the existing fan is 1.475 above this deck.
                for y in (-d*.235,0,d*.235):
                    for u in (-1.4,1.4):
                        for v in (-3.05,0,3.05):
                            x,t = s*w*.34+u,y+v
                            for k in range(3):
                                b.box((x,t,1.488),(1.853,.049,.047),'yroof_tin',k*pi/3)
                            b.cylinder((x,t,1.509),.199,.073,'yroof_cap',n=8)
        # The oblique overhead image shows an interrupted dark apron and a
        # larger pale field toward the entry. Leave room for a service route.
        _duct(_Frame(b,-.983,22.436),22.534,.556)
        _light(_Frame(b,-6.592,19.994),7.504,2.252,.957)
        _light(_Frame(b,2.337,19.671),6.842,2.925,.894)
        _duct(_Frame(b,-5.611,-23.173),16.459,.725)
        for i in range(2):
            _light(_Frame(b,-10.871+i*6.651,-20.479),5.774,2.326,.869)
        for i in range(3):
            _flue(b,6.738+i*1.508,20.655,1.511+(i==2)*.316,True)
    elif kind=='lab' and hole:
        _bank_screen(b,w,d,hole,kind,blocked,False)
        _flashing_walk(_Frame(b,0,-12.936),22.712)
        for x in (-18.12,18.12):
            _duct(_Frame(b,x,0,angle=pi*.5),15.993,.722)
    elif kind=='dorm' and w>45 and ident in ('S04','S16','1280199187','1280199188'):
        # Existing domestic vents at the edges and central trunk are retained.
        if not blocked(-.111*w,-.264*d,9.372):
            _flashing_walk(_Frame(b,-.111*w,-.264*d),.301*w,.748)
        if not blocked(-.436*w,.012*d,2.69):
            _light(_Frame(b,-.436*w,.012*d,angle=.5*pi),4.256,2.39,1.396)


def _fan_grilles(b,w,d,hole,kind,seed):
    """Match the original fan cells in yibin_facades._roof. Use identical
    per-wing seeds to keep even the fine guard wires seated on each cover.
    """
    margin = min((w-hole[0])/2,(d-hole[1])/2) if hole else min(w,d)*.47
    if margin<3.25 or min(w,d)<10:
        return
    count = min(9 if kind=='canteen' else 6,max(1,int(.14*w)))
    rng = Random(seed)
    for i in range(count):
        x = .20*w-1.33*(i+.5-count*.5)
        if abs(x)>w*.5-1:
            continue
        y,z = d*.5-margin*.53,.3195+rng.uniform(.77,1.25)
        if kind=='waterside' and hole:
            _north_fan(_Frame(b,x,y),z-.0295)
        # Two raised cross members and the centre cap, with finer
        # wirework on the close LOD alone.
        for k in range(2):
            b.box((x,y,z+.013),(.775,.031,.034),'yroof_tin',k*pi*.5)
        b.cylinder((x,y,z+.034),.104,.068,'yroof_cap',n=8)
        if b.lod==0:
            for k in (-4,-3,-2,-1,1,2,3,4):
                b.box((x+k*.078,y,z+.008),(.014,.742-.021*k*k,.017),'yroof_tin')


def _s05_roofs(deck, h, rng):
    """Upper plant deck and the separate two-storey return, in one Kit."""
    import yibin_canteen_envelope as hall
    main = _Frame(deck,(hall.WEST+hall.EAST)/2,(hall.FRONT+hall.BACK)/2)
    lower = _Frame(deck,z=hall.LOW-h-hall.RIM)
    _flats(main,rng,hall.EAST-hall.WEST,hall.BACK-hall.FRONT,None,'canteen','S05')
    _flats(_Frame(lower,(hall.EAST+44.)/2),rng,44.-hall.EAST,48.,None,'canteen','S05')
    hall.plant(deck)
    # Low outlets set back from the visible edge, leaving the corner fins clear.
    for x in (18.5,30.6):
        lower.box((x,14.54,.172),(5.69,3.12,.328),'yroof_base')
        lower.box((x,14.54,.586),(5.12,2.64,.556),'yroof_grille')
        lower.box((x,14.54,.917),(5.52,3.04,.118),'yroof_hood')
    if deck.lod < 2:
        _duct(_Frame(lower,24.42,11.75),15.42,.46)
        _flashing_walk(_Frame(lower,25.82,17.76),31.11)
        for y in (-23.59,23.59):
            lower.box((26.39,y,.082),(34.52,.226,.133),'yroof_zinc')
        lower.box((43.57,0,.082),(.226,47.,.133),'yroof_zinc')
        _duct(_Frame(deck,-46.95,1.35,angle=pi/2),12.1,.541)
        _flashing_walk(_Frame(deck,-22.46,-18.38),44.82)
        _louvers(deck,-26.1,-6.78,1.49,4.01,1.046)
        _louvers(deck,-37.1,-6.78,1.49,2.79,1.046)


def build(plan,col,lod):
    """Append Yibin roof finishes in the same metric frame as tools/build.py."""
    if lod<2:
        # A-wing sheets already exist in yibin_rooms.roof_services.
        # Weather in place to avoid any duplicate horizontal surface.
        for i in range(5):
            m = bpy.data.materials.get('room_membrane'+str(i))
            if m is not None:
                _patina(m)
    for j,part in enumerate(plan['buildings']):
        kind = part['kind']
        main = kind in ('pengbo','tongbo') and lod<2
        crown = kind in ('activity','gym') and lod<2
        if not main and not crown and kind not in FINISH:
            continue
        w,d,h = part['size']
        hole = part['court'] or None
        if hole is True:
            hole = min(20,w*.403),min(27,d*.424)
        box = Kit('屋面 · '+part['name'], col, lod=lod, uv=lod<2)
        _palette(box)
        deck = _Frame(box)
        rng = Random('Yibin sheet '+part['name'])
        blocked = _blocked(plan,part)
        s05 = kind == 'canteen' and part['id'] == 'S05'
        if s05:
            _s05_roofs(deck,h,rng)
        elif crown:
            if kind == 'gym':
                _span_roof(deck,w,d)
            else:
                _hall_caps(deck,w,d)
        elif main:
            _main_plant(deck,w,d,hole,kind=='pengbo',blocked)
        elif kind == 'library':
            _library(deck,w,d,blocked,rng)
        else:
            # The short wings use a lower 9 mm lap at the three equal-height
            # junctions. Cover the whole slab without coplanar overlap.
            lower = (kind,w,d) in (('waterside',36.,15.4),
                                    ('dorm',22.,25.),('dorm',15.5,20.))
            _flats(_Frame(deck,z=-.009 if lower else 0.),rng,w,d,hole,kind,part['id'])
        if lod < 2 and not s05 and not crown and kind not in ('bridge','library'):
            if not main:
                _perimeter(deck,w,d,hole,kind,blocked)
            _existing_core(deck,w,d,hole,blocked)
            _fan_grilles(deck,w,d,hole,kind,100+j)
            if kind in ('office','waterside','lab','teaching','canteen'):
                _pipes(deck,w,d,hole)
            if not main and part['id'] in ('1280199186','1280204338') and hole:
                _vent_row(deck,w,d,hole,part['id'],blocked)
            if kind == 'waterside':
                # Of the three adjoining wings, the south one has its
                # local +Y wall facing the lake. Keep the antennas sparse.
                shore = 1 if '南端' in part['name'] else -1
                for s in ((-1,1) if '湖侧' in part['name'] else (1,)):
                    _mast(deck,s*(w/2-1.69),shore*(d/2-.86),
                          rng.uniform(2.02,2.65),blocked)
        if lod<2 and not s05:
            _west_service(deck,part)
            _individual(deck,part,blocked)
        o = box.flush()
        if o is not None:
            x,y,a = part['pose']
            finish = {'bridge': .165, 'library': -.79, 'activity': ACTIVITY_SILL}.get(kind,.04)
            o.location = (x,y,.134+h+finish)
            o.rotation_euler.z = radians(a)
