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
from yibin_sports import _Frame

# Both main teaching courts and the activity centre have their own finishes.
# The glass library lantern and its condenser plinths are handled separately.
FINISH = {'library','waterside','teaching','office','lab','canteen','dorm','bridge','apartment'}
SHADES = ('#88867e','#8c8a82','#908e86','#94928a','#98968e','#9c9a92')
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
    coarse = create('TexNoise',-1120,493,'灰尘和防水层老化')
    coarse.inputs['Scale'].default_value = 1.36 if wall else .091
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
    field.inputs[0].default_value = .24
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
    for elem,tone in ((ramp.elements[0],(.18,.165,.136)),(ramp.elements[1],(1.212,1.192,1.17)),
                      (ramp.elements.new(.383),(.621,.586,.524)),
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
                            ('duct','#acaeac',.46),('ivory','#ccc8bc',.014)]:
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


def _flats(b, rng, w, d, hole, kind):
    # z=0 is the upper face of the structural slab. The cover has less
    # than 20 mm of relief and sits below the existing equipment plinths.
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
    tone = 4 if kind == 'library' else rng.randint(1,4)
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
                b.box((x,y,.008),(sx-.029,sy-.029,.02),mat)
                _sheet(b,x, y+sy*.5-.009,sx,.056,.011,'yroof_edge')
                _sheet(b,x+sx*.5-.009, y,.056,sy-.064,.011,'yroof_edge')
                if rng.random() < .112:
                    width = min(sx*.56,rng.uniform(.59,1.63))
                    depth = min(sy*.48,rng.uniform(.36,.89))
                    _sheet(b,x+rng.uniform(-.57,.57),y+rng.uniform(-.41,.41),
                           width,depth,.024,'yroof_waterproof')
                if b.lod == 0 and kind != 'dorm':
                    b.box((x+sx*.5-.009,y,.019),(.017,sy-.04,.018),'yroof_zinc')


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
    _flats(b,rng,w-.57,d-.57,None,'library')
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

def build(plan,col,lod):
    """Append Yibin roof finishes in the same metric frame as tools/build.py."""
    if lod<2:
        # A-wing sheets already exist in yibin_rooms.roof_services.
        # Weather in place to avoid any duplicate horizontal surface.
        for i in range(5):
            m = bpy.data.materials.get('room_membrane'+str(i))
            if m is not None:
                _patina(m)
    for part in plan['buildings']:
        kind = part['kind']
        main = kind in ('pengbo','tongbo') and lod<2
        if not main and kind not in FINISH:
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
        if main:
            _main_plant(deck,w,d,hole,kind=='pengbo',blocked)
        elif kind == 'library':
            _library(deck,w,d,blocked,rng)
        else:
            # The short wings use a lower 9 mm lap at the three equal-height
            # junctions. Cover the whole slab without coplanar overlap.
            lower = (kind,w,d) in (('waterside',36.,15.4),
                                    ('dorm',22.,25.),('dorm',15.5,20.))
            _flats(_Frame(deck,z=-.009 if lower else 0.),rng,w,d,hole,kind)
        if lod < 2 and kind not in ('bridge','library'):
            if not main:
                _perimeter(deck,w,d,hole,kind,blocked)
            _existing_core(deck,w,d,hole,blocked)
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
        if lod<2:
            _west_service(deck,part)
        o = box.flush()
        if o is not None:
            x,y,a = part['pose']
            finish = {'bridge': .165, 'library': -.79}.get(kind,.04)
            o.location = (x,y,.134+h+finish)
            o.rotation_euler.z = radians(a)
