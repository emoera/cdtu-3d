"""Yibin library interior details from two views of the atrium.

The overhead views in 7314646841587502363 at 03:08.5 and BV1YM4y1E7S6 at
01:46.5 register the white inlays against the four plinths. Neither gives
absolute dimensions or identifies the fittings. All dimensions are in the
library's local metres. No film images are used as textures.
"""
from math import cos, sin, tau

from yibin_atrium import GROUND, _block, _polar, _sweep


# Rows towards the entrance. The second view disambiguates the roof
# reflection near U. C sits at column 0, row 8, with the desk behind it.
# A few positions under the stands and in the stair shadow are estimates.
_INLAYS = {
    -7: (-3,),
    -6: (1, 5),
    -5: (-5,),
    -4: (-4, -2, 2, 5),
    -3: (-7, 0),
    -2: (-4, 1, 2, 6, 9),
    -1: (-3, -1, 4),
    0: (-4, 0, 2, 3, 6, 8, 11),
    1: (-6, -3, -1, 1, 4),
    2: (-2, -1, 0, 1, 2, 3, 7, 11),
    3: (-7, -6, -4, -2, -1, 0, 1, 2, 4, 5, 7),
    4: (-4, -1, 1, 3),
    5: (-2, -1, 2, 7, 8),
    6: (-5, -3, 0, 1, 3, 4, 6),
    7: (-2, 3, 5),
    8: (-4, -2),
    9: (4,),
    10: (-3, 1, 6),
    12: (0,),
    13: (4,),
}


def pavement(b, left, right, front, back, floor):
    """Two and a half tiles between adjacent letters, at the original datum."""
    # Merge adjacent tiles of a single colour on the Web. Extend the grey
    # field into the foreground for the film. Both use the same inlays.
    light = b.lod == 2
    count, offset = (13, 5) if light else (22, 1)
    pitch = .62
    r = count*pitch
    y0, y1 = (offset-.5)*pitch-r, (offset-.5)*pitch+r
    for a,c,p,q in ((left,right,front,y0), (left,right,y1,back),
                    (left,-r,y0,y1), (r,right,y0,y1)):
        _block(b,a,c,p,q,.19,floor,'lib_grey')
    # Fill the beds up to 3 mm below the polish. Retain 4 mm recessed
    # joints, including at the shoulders of the stair and under the feet.
    if not light:
        _block(b,-r,r,y0,y1,.19,floor-.003,'lib_grey')
    for j in range(offset-count,offset+count):
        y = (j-.5)*pitch
        row = _INLAYS.get(10-j,())
        i = -count
        while i<count:
            white = i+3 in row
            mat = 'lib_white' if white else 'lib_grey'
            end = i+1
            x = i*pitch
            if light:
                while end<count and (end+3 in row)==white:
                    end += 1
                u = end*pitch
                b.face([(x,y,floor),(u,y,floor),(u,y+pitch,floor),(x,y+pitch,floor)],mat)
            else:
                _block(b,x+.002,x+pitch-.002,y+.002,y+pitch-.002,floor-.003,floor,mat)
            i = end


def _marble(m):
    """Grey marble with pale inclusions across treads, risers and landings."""
    from lookdev import Graph
    p = m.node_tree.nodes.get('Principled BSDF')
    if m.get('lib_veins'):
        return
    m['lib_veins'] = True
    g = Graph(m.node_tree)
    original = p.inputs['Base Color'].links[0].from_socket
    pos = g.node('TexCoord',-2410,2560,'踏步石材').outputs['Object']
    from yibin_lobby import _stone_cut
    cut = g.vec('MULTIPLY',_stone_cut(g,pos),(1.32,1.75,2.03),-2120,2650)
    warp = g.noise(cut,1.94,4.,-1900,2580,'脉石扭曲')
    drift = g.vec('SCALE',(.57,.82,.42),warp,-1660,2710)
    point = g.vec('ADD',cut,drift,-1430,2700)
    cells = g.node('TexVoronoi',-1180,2750,'大理石碎纹')
    cells.feature = 'DISTANCE_TO_EDGE'
    g.set(cells.inputs['Vector'],point)
    g.set(cells.inputs['Scale'],1.95)
    grain = g.noise(cut,3.21,2.73,-1259,3225,'脉石疏密')
    vein = g.remap(grain,.31,.713,.12,.83,-919,3190)
    line = g.remap(cells.outputs['Distance'],.0,.106,1.,.0,-923,2700)
    seam = g.op('MULTIPLY',line,vein,-691,2910)
    tint = g.mix((.78,.81,.86,1.),(.245,.247,.253,1.),warp,-906,2350)
    layer = g.mix(original,tint,seam,-530,2500)
    g.set(p.inputs['Base Color'],layer)


def _stone_faces(m, wall=False, white=False):
    """Horizontal bedding on wall courses, clouded cuts and matte floor joints."""
    from lookdev import Graph
    if m.get('lib_cut'):
        return
    m['lib_cut'] = True
    p = m.node_tree.nodes.get('Principled BSDF')
    g = Graph(m.node_tree)
    original = p.inputs['Base Color'].links[0].from_socket
    pos = g.node('TexCoord',-3103,2377,'磨光石材').outputs['Object']
    island = g.node('NewGeometry',-3090,2912,'分块石材').outputs['Random Per Island']
    offset = g.vec('SCALE',(7.4,4.1,8.6),island,-2863,2767)
    cut = g.vec('ADD',pos,offset,-2651,2492)
    if wall:
        plane = g.vec('MULTIPLY',cut,(.83,.85,8.1),-2399,2545)
        band = g.noise(plane,1.84,3.4,-2134,2545,'横切层理')
        light = g.remap(band,.191,.77,.811,1.22,-1870,2545)
        tint = g.mix(m.diffuse_color,light,1.,-1620,2545,'MULTIPLY')
        face = g.mix(original,tint,.58,-1246,2545)
    else:
        cloud = g.noise(cut,3.9,4.5,-2340,2492,'灰石云斑')
        veils = g.remap(cloud,.259,.739,.96 if white else .71,1.04 if white else 1.28,-2102,2489)
        batch = g.remap(island,0.,1.,.98 if white else .915,1.02 if white else 1.086,-2329,2930,'单砖色差')
        value = g.op('MULTIPLY',veils,batch,-1818,2557)
        face = g.mix(original,value,.93,-1524,2516,'MULTIPLY')
        axes = g.node('SeparateXYZ',-2260,2059)
        g.set(axes.inputs[0],pos)
        # The polished layer ends 3 mm above the bedding. A rough joint
        # interrupts the reflected image even at a shallow viewing angle.
        joint = g.remap(axes.outputs['Z'],GROUND-.003,GROUND-.0006,1.,0.,-1836,2111)
        face = g.mix(face,(.026,.031,.036,1.),joint,-1148,2380)
        dry = g.op('MULTIPLY',joint,.81,-1320,1955)
        rough = p.inputs['Roughness'].links[0].from_socket
        # Keep tool marks continuous inside a single cut. Vary the degree
        # of polish by tile, independently of its mineral colour. A worn
        # passage runs past the stands and across the foot of the stair.
        grade = g.op('FRACT',g.op('MULTIPLY',island,13.57,-2677,3265),0.,-2461,3265)
        factor = g.remap(grade,0.,1.,.66 if white else .48,1.26 if white else 1.46,
                         -2170,3265,'分砖研磨')
        polish = g.op('MULTIPLY',rough,factor,-946,1859)
        aisle = g.op('ABSOLUTE',g.op('ADD',axes.outputs['Y'],3.17,-1822,1602),0.,-1551,1602)
        worn = g.remap(aisle,.49,2.62,.029,.0,-1326,1537,'主通道磨耗')
        polish = g.op('ADD',polish,worn,-693,1605)
        g.set(p.inputs['Roughness'],g.op('MAXIMUM',polish,dry,-472,1764))
    g.set(p.inputs['Base Color'],face)


def _metal(b, name, colour, rough, metal):
    """Vary the finish across folded sections and along a polished length."""
    from lookdev import Graph
    m = b.define(name,colour,rough,metal)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Roughness'].is_linked:
        return
    g = Graph(m.node_tree)
    pos = g.node('TexCoord',-1620,343,'包边局部坐标').outputs['Object']
    cut = g.node('NewGeometry',-1340,733,'分段金属').outputs['Random Per Island']
    rolled = g.vec('MULTIPLY',pos,(1.,1.,4.7),-1360,343)
    polish = g.noise(rolled,2.35,2.3,-1112,346,'抛光深浅')
    detail = g.remap(polish,.28,.74,rough-.089,rough+.076,-818,343)
    oxide = g.remap(cut,0.,1.,.88,1.16,-814,734,'分段氧化')
    g.set(p.inputs['Roughness'],g.op('MULTIPLY',detail,oxide,-529,447))


def _outlet(b, a, c, r, h, n, blades):
    """A recessed liner with tilted blades, a folded rim and a cross stay."""
    from yibin_books import _band
    def strip(profile,mat,start=a,stop=c,count=n):
        _sweep(b,[[_polar(start+(stop-start)*j/count,r+x,h+z) for x,z in profile]
                  for j in range(count+1)],mat,False)
    _band(b,a,c,r-.086,r+.086,h+.039,h+.051,'lib_reveal',n)
    for side in (-1,1):
        u = r+side*.081
        _band(b,a,c,u-.005,u+.005,h-.009,h+.039,'lib_shadow',n)
        profile = [(side*x,z) for x,z in (
            (.073,-.011),(.093,-.011),(.096,-.008),(.096,0.),(.073,0.))]
        strip(profile if side>0 else profile[::-1],'lib_brush')
    # A dark return along each cut in the liner. The short flanges seat
    # against the ceiling either side of the opening.
    for phi,sign in ((a,1),(c,-1)):
        u,v = sorted((phi,phi+sign*.011/r))
        _band(b,u,v,r-.076,r+.076,h-.009,h+.039,'lib_shadow')
        u,v = sorted((phi-sign*.009/r,phi+sign*.011/r))
        _band(b,u,v,r-.073,r+.073,h-.011,h,'lib_brush')
    for i in range(blades):
        d = -.065+.13*(i+.5)/blades
        strip(((d-.012,.003),(d-.004,.003),(d+.011,.035),(d+.005,.035)),
              'lib_louvre',a+.011/r,c-.011/r)
    centre = (a+c)/2
    _band(b,centre-.007/r,centre+.007/r,r-.076,r+.076,h-.005,h+.003,'lib_brush')


def soffit_panels(b, level, r, low, n, plaster):
    """Two courses of curved panels with staggered joints and real air slots.

    The vent pattern and fitting clearances are inferred. Each panel cut
    follows the local radius, including the outside edge of every opening.
    """
    from random import Random
    from yibin_books import _band
    rng = Random(1329+level)
    count = (12,10,12,8,12,10)[level-2]
    bays = {(20*i//count+level*3)%20 for i in range(count)}
    pitch = tau/20

    def sheet(a,c,u,v,h,n):
        profile = ((u,h),(v,h),(v,low),(u,low))
        if not b.lod:
            profile = ((u+.003,h),(v-.003,h),(v,h+.003),(v,low),
                       (u,low),(u,h+.003))
        _sweep(b,[[_polar(a+(c-a)*j/n,r+x,z) for x,z in profile]
                  for j in range(n+1)],plaster,False)

    for outer,(u,v) in enumerate(((.235,.763),(.778,1.61))):
        joints = [rng.uniform(.003,.0065)/r for _ in range(20)]
        shift = ((level%3)-1)*pitch/4*outer
        for k,d in enumerate(joints):
            angle = pitch*k+shift
            a,c = angle+d,angle+pitch-joints[(k+1)%20]
            h = low-.068+rng.uniform(-.0015,.0015)
            # A dark spline sits behind each transverse joint.
            _band(b,angle-d,angle+d,r+u,r+v,h+rng.uniform(.006,.014),low,
                  'lib_shadow' if k%4 else 'lib_reveal')
            if not outer or k not in bays:
                sheet(a,c,u,v,h,n//20)
                continue
            radius = r+1.36
            centre = (a+c)/2+rng.choice((-.22,0.,.22))/radius
            half = rng.choice((.345,.39,.45))/radius
            start,stop = centre-half,centre+half
            steps = round((stop-start)*n/tau)
            sheet(a,start,u,v,h,round((start-a)*n/tau))
            sheet(start,stop,u,1.274,h,steps)
            sheet(start,stop,1.446,v,h,steps)
            sheet(stop,c,u,v,h,round((c-stop)*n/tau))
            _outlet(b,start,stop,radius,h,steps,4 if level%3 else 3)


def finishes(b):
    """Different upper and lower faces for a single structural slab."""
    from yibin_lobby import _mineral
    from lookdev import Graph
    _marble(b.mat('lib_step'))
    _metal(b,'lib_brush','#c7c6c1',.215,.75)
    _metal(b,'lib_trim','#bf996b',.25,.71)
    b.define('lib_louvre','#819095',.44,.26)
    _stone_faces(b.mat('lib_grey'))
    _stone_faces(b.mat('lib_white'),white=True)
    for name in ('lib_taupe','lib_fawn'):
        _stone_faces(b.mat(name),wall=True)
    b.define('lib_reveal','#333c42',.37,.56)
    _mineral(b,'lib_gallery','#978e83',.125,aisle_y=0.)
    for i,colour in enumerate(('#dce0e1','#d1d7d8','#d9dcdf')):
        m = b.define('lib_soffit'+str(i),colour,.41)
        p = m.node_tree.nodes.get('Principled BSDF')
        if p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        pos = g.node('TexCoord',-1360,270,'吊顶面层').outputs['Object']
        roller = g.noise(pos,3.6,2.2,-1100,270,'辊涂起伏')
        eggshell = g.noise(pos,82.,2.,-1100,-180,'缎面清漆')
        tone = g.remap(roller,.22,.73,.942,1.04,-791,344)
        g.set(p.inputs['Base Color'],g.mix(m.diffuse_color,tone,.84,-470,356,'MULTIPLY'))
        g.set(p.inputs['Roughness'],g.remap(roller,.18,.73,.34,.49,-714,73))
        g.set(p.inputs['Normal'],g.bump(eggshell,.13,.000064,-665,-209))


def lantern_glass(b, h):
    """Single transmission event from inside the opal daylight roof.

    Keep the existing coated exterior for views over the campus. From below,
    integrate the low normal-incidence reflection loss into the transmittance
    of the diffusing film. This avoids alternating opaque and sky samples
    across frames and retains actual sky colour, shadows and cast sunlight.
    """
    from lookdev import Graph
    from yibin_lobby import _glazing
    name = 'yb_glasscap'
    _glazing(b,name,h)
    m = b.mat(name)
    if m.get('lib_lantern'):
        return name
    m['lib_lantern'] = True
    g = Graph(m.node_tree)
    output = next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    coated = output.inputs['Surface'].links[0].from_socket
    incoming = g.node('NewGeometry',-826,1176,'采光顶内外侧')
    dot = g.vec('DOT_PRODUCT',incoming.outputs['Incoming'],(0.,0.,1.),-549,1180)
    inside = g.op('LESS_THAN',dot,0.,-216,1190)
    pos = g.node('TexCoord',-1486,-1130,'夹层局部坐标').outputs['Object']
    frost = g.noise(pos,1.35,3.8,-1248,-1130,'漫透膜')
    haze = g.remap(frost,.18,.76,.936,1.,-980,-1100)
    tint = g.mix((.737,.847,.877,1.),haze,1.,-726,-1040,'MULTIPLY')
    film = g.node('BsdfTransparent',-175,-790,'室内透光')
    g.set(film.inputs['Color'],tint)
    surface = g.node('MixShader',452,436,'外侧反射与内侧透射')
    g.set(surface.inputs[0],inside)
    g.set(surface.inputs[1],coated)
    g.set(surface.inputs[2],film.outputs[0])
    output.location = (704,436)
    g.set(output.inputs['Surface'],surface.outputs[0])
    return name


def _louvred(i):
    return i%10 in (1,2,3)


def web_drum(b, r, h):
    """Six inside faces per opening, no second glazing layer on the Web."""
    half = .415/(r+.02)
    pitch = tau/20
    def panel(a,c,top,bottom,mat):
        b.face([_polar(t,r-.117+.31*down,h-1.22-down)
                for t,down in ((a,top),(c,top),(c,bottom),(a,bottom))],mat)
    for i in range(20):
        lo,hi = i*pitch-half,i*pitch+half
        panel(hi,lo+pitch,0.,3.04,'yb_marble')
        panel(lo,hi,0.,.222,'yb_marble')
        panel(lo,hi,.222,1.062,'yb_frame' if _louvred(i) else 'glass_yb_pale')
        panel(lo,hi,1.062,3.04,'yb_marble')
        panel(lo,hi,3.04,3.214,'yb_fins')
        panel(hi,lo+pitch,3.04,3.214,'yb_fins')


def drum(b, r, h):
    """White returned collar, recessed square lights and exterior-air louvres.

    At 02:58.5 and 03:00.5 three adjacent dark panels interrupt the glazing.
    Assume an opposite bank out of frame. Keep the roof deck and overlying
    membrane intact and put the borrowed-light openings below the deck.
    """
    b.define('lib_drum','#e6f0f3',.57)
    b.define('lib_reveal','#333c42',.37,.56)
    b.define('lib_louvre','#819095',.44,.26)
    b.define('lib_silvered','#ecf3f8',.208,.89)
    z = h-1.22
    pitch = tau/20
    half = .415/(r+.02)
    count = 8 if not b.lod else 4
    inner = r-.19
    # A short splay around the square lights and a shallower return into
    # the lower shadow line. Distances below the ceiling are positive.
    def point(a, down, depth):
        dr = .43*min(1.19,down) + .225*max(0.,down-1.19)
        return _polar(a,inner+dr+depth,z-down)

    def band(angles, top, bottom, face, rear, mat, loop=False):
        sections = [tuple(point(a,d,v) for d,v in (
            (bottom,face),(bottom,rear),(top,rear),(top,face))) for a in angles]
        _sweep(b,sections,mat,loop)

    cuts = []
    for i in range(20):
        a = pitch*i
        # Each pier continues from one jamb to the next, with no polygon
        # across the opening. Reuse its angles above and below the window.
        lo,hi = a-half,a+half
        wall = [hi+(pitch-2*half)*j/count for j in range(count+1)]
        cuts.extend((lo,a,*wall[:-1]))
        band(wall,.222,1.062,0.,.153,'lib_drum')
        # Four dark jamb returns, followed by a narrow silver glazing bead.
        w = .039/r
        for t in (lo,hi-w):
            band((t,t+w),.222,1.062,.002,.153,'lib_reveal')
        centre = (lo+w,a,hi-w)
        band(centre,.222,.267,.002,.153,'lib_reveal')
        band(centre,1.017,1.062,.002,.153,'lib_reveal')
        if _louvred(i):
            band(centre,.267,1.017,.139,.153,'lib_reveal')
            # Individual sloping vanes backed by the dark air box.
            for j in range(9):
                top = .268+j*.083
                sections = [tuple(point(t,top+d,v) for d,v in (
                    (.077,.020),(.077,.042),(.000,.135),(.000,.113))) for t in centre]
                _sweep(b,sections,'lib_louvre',False)
        else:
            # The backing picks up the skylight like frosted silvered glass.
            band(centre,.267,1.017,.064,.079,'lib_silvered')
            for t in (lo+w,hi-w-.009/r):
                band((t,t+.009/r),.267,1.017,.052,.064,'silver')
    band(cuts,0.,.222,0.,.153,'lib_drum',True)
    band(cuts,1.062,1.19,0.,.153,'lib_drum',True)
    band(cuts,1.19,3.04,0.,.153,'lib_drum',True)
    band(cuts,3.04,3.073,-.022,.164,'lib_reveal',True)
    band(cuts,3.073,3.195,-.025,.194,'lib_louvre',True)
    band(cuts,3.195,3.214,-.045,.216,'silver',True)


def gallery_fittings(b, level, z, radius):
    """Projecting pale fittings along the fascia and open oak bays, 03:04.5."""
    from yibin_books import _band
    # The fittings are visible against the veneer. Their use is unclear.
    # Offset the brackets slightly between floors and leave the exit clear.
    start = (.13,.09,.11,.09,.12,.13)[level-2]
    for j in range(10):
        a = (j+start)*tau/10
        if level==2 and 48 <= a*160/tau <= 52:
            continue
        def pt(r,h):
            return _polar(a,radius-r,z+h)
        b.rod(pt(.039,.633),pt(.066,.633),.065,'lib_pearl',10,.053)
        b.rod(pt(.066,.633),pt(.146,.614),.026,'lib_guard',8)
        b.rod(pt(.133,.617),pt(.211,.559),.041,'lib_pearl',10,.048)
        b.rod(pt(.211,.559),pt(.215,.556),.032,'lib_shadow',8)
    # The original second-floor face-out displays stay in their own bays.
    # Several floors above have open, empty cells. Use only the visible
    # runs, avoiding the east return, west stacks and corner reading areas.
    runs = {3: ((29,62),(78,118),(128,147)),
            4: ((29,62),(78,118)),
            5: ((32,62),(78,112))}
    for left,right in runs.get(level,()):
        lo,hi = left*tau/360,right*tau/360
        n = round((hi-lo)*13.4/.91)
        division = (hi-lo)/n
        thin = .015/13.4
        count = 8 if level==3 else 7
        height = .098+count*.427
        _band(b,lo,hi,13.703,13.757,z,z+height,'lib_inlay',n)
        _band(b,lo,hi,13.41,13.703,z,z+.068,'yb_stacks',n)
        _band(b,lo,hi,13.307,13.703,z+.068,z+.098,'lib_beech',n,.003)
        _band(b,lo,hi,13.301,13.757,z+height,z+height+.039,'lib_beech',n,.003)
        for i in range(n+1):
            mid = lo+division*i
            _band(b,max(lo,mid-thin),min(hi,mid+thin),13.31,13.703,
                  z+.098,z+height,'lib_beech',bevel=.002)
            if i==n:
                break
            for j in range(1,count):
                top = z+.098+j*.427
                _band(b,mid+thin,mid+division-thin,13.317,13.703,top-.024,top,
                      'lib_beech',bevel=.002)


def foot(b, x, y, width, floor):
    """Fine metal separation between the grey stone shoe and first course."""
    r = width/2
    for sign in (-1,1):
        for z0,z1,side,depth,mat in (
                (.0,.008,r-.008,.013,'lib_reveal'),
                (.138,.143,r-.003,.018,'steel')):
            p = side-depth/2
            z = floor+(z0+z1)/2
            b.box((x+sign*p,y,z),(depth,2*side,z1-z0),mat)
            b.box((x,y+sign*p,z),(2*(side-depth),depth,z1-z0),mat)


def _seating(b, floor):
    """Opposed blue-grey seats, cream inclined backs and a central planter."""
    from random import Random
    from yibin_library_hall import _blade, _planter
    from lookdev import Graph
    x,y = 14.04,4.63
    for name,colour in (('lib_wool','#466779'),('lib_canvas','#dad2bd')):
        m = b.define(name,colour,.81)
        p = m.node_tree.nodes.get('Principled BSDF')
        if not p.inputs['Normal'].is_linked:
            g = Graph(m.node_tree)
            cloth = g.node('TexCoord',-930,193,'布艺坐垫').outputs['Object']
            nap = g.noise(cloth,279.,1.7,-673,123,'混织纱线')
            g.set(p.inputs['Normal'],g.bump(nap,.24,.00034,-413,93))
            g.set(p.inputs['Sheen Weight'],.16)

    def pad(cx, side, width, profile, mat):
        # Sections are in distance from centre and height. End panels
        # contract at the seams to roll the cushion over its piping.
        sections = []
        for at,shrink in ((width/2,.966),(width/2-.021,1.),
                          (-width/2+.021,1.),(-width/2,.966)):
            sections.append([(cx+side*at,y+side*(.30+(u-.30)*shrink),
                              floor+.403+(h-.403)*shrink) for u,h in profile])
        _sweep(b,sections,mat,False)

    for offset in (-1.065,1.065):
        u = x+offset
        for side in (-1,1):
            b.box((u,y+side*.432,floor+.236),(1.509,.653,.065),'lib_reveal')
            for leg in (-1,1):
                for d,t in ((.151,.103),(.702,.766)):
                    end = (u+leg*.738,y+side*t,floor+.01)
                    b.cylinder((end[0],end[1],floor+.005),.032,.01,'yb_rubber',10)
                    b.rod(end,(u+leg*.654,y+side*d,floor+.215),.019,'lib_guard',9,.026)
            pad(u,side,1.663,((.105,.269),(.749,.269),(.838,.348),(.861,.415),
                               (.855,.443),(.831,.459),(.317,.436),(.103,.4)),
                'lib_wool')
            pad(u,side,1.626,((.063,.394),(.103,.4),(.317,.436),(.212,.779),(.191,.797),
                               (.054,.797),(.036,.776)), 'lib_canvas')
            for s in (-1,1):
                pad(u+s*.8635,side,.064,((.09,.303),(.726,.303),(.794,.436),
                    (.772,.472),(.229,.524),(.109,.483)), 'lib_canvas')

    _planter(b,x,y,floor)
    rng = Random(2103)
    z = floor+.517
    b.rod((x,y,z),(x-.026,y,z+.986),.024,'yb_stacks',9,.014)
    for i in range(14):
        a = i*2.4
        reach = rng.uniform(.108,.251)
        t = .512+.433*i/14
        tip = x+reach*cos(a),y+reach*sin(a),z+t+.152
        b.rod((x-.026*t,y,z+t),tip,.007,'lib_vine',5,.004)
        for turn in (-.51,.39):
            _blade(b,rng,tip,a+turn,rng.uniform(.216,.319),rng.uniform(.07,.59))


def _wall_notices(b, floor):
    """Blue-headed insert, alarm point and small equipment on the east wall."""
    x,y = 15.413,13.796
    z = floor+1.968
    b.box((x,y,z),(1.034,.012,.748),'steel')
    b.box((x,y-.013,z),(.997,.014,.715),'lib_pearl')
    b.box((x,y-.021,z+.299),(.997,.003,.117),'lib_blue')
    # Only tonal divisions can be resolved. No text is transcribed.
    for j in range(5):
        b.box((x,y-.0206,z+.148-.087*j),(.83,.001,.005),'lib_shadow')
    x = 17.259
    b.box((x,13.768,floor+1.123),(.24,.068,.204),'lib_pearl')
    b.box((x,13.724,floor+1.123),(.189,.02,.144),'red')
    b.box((x,13.711,floor+1.123),(.116,.006,.078),'lib_ceramic')
    b.box((x,13.765,floor+1.423),(.284,.074,.116),'lib_pearl')
    for t in (-.093,0.,.093):
        b.box((x+t,13.721,floor+1.423),(.055,.015,.061),'silver')
    b.box((18.526,13.755,floor+.341),(.426,.094,.176),'lib_reveal')
    b.box((18.526,13.701,floor+.341),(.386,.014,.143),'yb_diode')


def _terminal(b, floor):
    """Freestanding portrait screen and a low two-shelf cart by the desk."""
    x,y = -2.98,11.164
    b.box((x,y,floor+.013),(.619,.386,.026),'yb_rubber')
    b.box((x,y,floor+.044),(.633,.394,.036),'lib_guard')
    b.box((x,y+.043,floor+.851),(.229,.104,1.578),'lib_bezel')
    z = floor+1.513
    b.box((x,y-.067,z),(.536,.116,.982),'lib_enamel')
    b.box((x,y-.13,z),(.489,.01,.911),'lib_ceramic')
    # Reuse the blue colour field of the two screens at the entrance.
    b.print_uv[len(b.f)] = ((0,0),(1,0),(1,1),(0,1))
    b.face([(x+u,y-.136,z+v) for u,v in (
        (-.244,-.455),(.244,-.455),(.244,.061),(-.244,.061))],'lib_display')
    b.box((x,y-.136,z+.351),(.396,.002,.05),'lib_blue')
    b.box((x,y-.136,z+.16),(.403,.002,.024),'lib_ochre_ink')
    x,y = -2.051,11.061
    for s in (-1,1):
        u = x+s*.332
        for j in (-1,1):
            v = y+j*.166
            b.rod((u-.018,v,floor+.047),(u+.018,v,floor+.047),.047,'yb_rubber',12)
            b.cylinder((u,v,floor+.464),.014,.75,'steel',8)
        b.rod((u,y-.169,floor+.837),(u,y+.169,floor+.837),.017,'lib_guard',8)
    for high in (.157,.491):
        b.box((x,y,floor+high),(.707,.386,.031),'lib_guard')
        b.box((x,y+.176,floor+high+.079),(.706,.024,.127),'steel')
    for j in range(3):
        b.box((x-.117+j*.052,y-.037,floor+.523+j*.034),
              (.309,.216,.034),('yb_book3','lib_pearl','yb_book1')[j],.104*j)


def hall_items(b, floor):
    """Keep the working desk, entrances, photograph rails and the main aisle."""
    _seating(b,floor)
    _terminal(b,floor)
    _wall_notices(b,floor)
    _notice_board(b,floor)
    _wall_returns(b,floor)


def _notice_board(b, floor):
    """Wheeled board at the end of the west display, visible at 01:42.5."""
    from random import Random
    x,y = -15.14,12.485
    for side in (-1,1):
        u = x+side*1.048
        b.box((u,y,floor+1.124),(.034,.058,2.026),'lib_guard')
        b.box((u,y,floor+.098),(.044,.526,.026),'steel')
        for sign in (-1,1):
            v = y+sign*.213
            b.rod((u-.018,v,floor+.044),(u+.018,v,floor+.044),.044,'yb_rubber',12)
    b.box((x,y,floor+1.451),(2.062,.047,1.372),'lib_guard')
    b.box((x,y-.028,floor+1.451),(2.016,.009,1.331),'lib_pearl')
    b.box((x,y-.034,floor+1.738),(1.983,.003,.024),'lib_blue')
    # Blocks of miniature prints. Use only the colour families of the
    # exhibition and leave the illegible captions unlettered.
    rng = Random(1425)
    inks = ('lib_ink','lib_ochre_ink','lib_fabric','lib_shadow','yb_book3')
    for i in range(12):
        for j in range(4):
            u,z = x+(i-5.5)*.159, floor+1.176+j*.151
            b.box((u,y-.0335,z),(.151,.002,.119),rng.choice(inks))
            if not b.lod:
                b.box((u,y-.035,z-.027),(.139,.001,.053),rng.choice(inks))
    for u in (-.88,.88):
        b.box((x+u,y-.035,floor+1.966),(.17,.005,.174),'lib_ink')


def _wall_returns(b, floor):
    """Shallow stone returns beside the desk and skirting along the west wall."""
    # Keep the full width of both openings at x = ±(3.45 .. 5.2).
    for x in (-5.564,5.564):
        _block(b,x-.321,x+.321,13.45,13.756,floor,floor+.124,'yb_edge')
        _block(b,x-.295,x+.295,13.482,13.802,floor+.124,4.25,'lib_shadow')
        for j in range(5):
            lo = max(floor+.124,floor+j*.808)
            hi = floor+(j+1)*.808
            _block(b,x-.321,x+.321,13.444,13.482,lo+.002,hi-.002,'lib_pier')
            for side in (-1,1):
                u = x+side*.308
                _block(b,u-.013,u+.013,13.482,13.802,lo+.002,hi-.002,'lib_pier')
    y0,y1 = -13.93,13.8
    _block(b,-19.8,-19.751,y0,y1,floor,floor+.124,'yb_edge')
    step = (y1-y0)/18
    for i in range(18):
        y = y0+(i+.5)*step
        for j in range(5):
            lo = max(floor+.124,floor+j*.808)
            hi = floor+(j+1)*.808
            b.box((-19.78,y,(lo+hi)/2),(.04,step-.004,hi-lo-.004),'lib_pier')
