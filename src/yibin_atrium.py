"""Walkable Yibin library, in the local frame of yibin_landmarks.

The 2024 entrance video shows the lower stair and the storey index. The
2021 upward view leaves the upper rings uninterrupted. The return stair in
the outer aisle is a layout assumption. See docs/yibin/atrium.md.
"""
from itertools import pairwise
from math import ceil, cos, pi, sin, tau
from random import Random

GROUND = .21
RADIUS = 10.4
RIM = 13.8
WALL = 19.8
# The stair opening is the same sector at all three radial resolutions.
EXIT = (48, 52)
PITCH = tau/160
SHAFT = (14.6, 18.2, -3.9, 3.4)


def levels(h):
    # Carry over the podium and the horizontal slots of the existing shell.
    u = h/60.5
    return (GROUND, 7.5*u+.16, 17.5*u, 25*u, 32.5*u, 41.5*u, 50*u)


def skylight_radius(w, d):
    return min(w, d)*.168


def _polar(a, r, z):
    return r*cos(a), r*sin(a), z


def _block(b, x0, x1, y0, y1, lo, hi, mat):
    b.box(((x0+x1)/2,(y0+y1)/2,(lo+hi)/2),(x1-x0,y1-y0,hi-lo),mat)


def _sweep(b, sections, mat, loop=True, omit=()):
    """Stitch matching radial cross sections, sharing vertices at each bend."""
    n = len(sections[0])
    count = len(sections)
    faces = []
    for i in range(count if loop else count-1):
        a,c = i*n, (i+1)%count*n
        for j in range(n):
            if j in omit:
                continue
            k = (j+1)%n
            faces.append((a+j,c+j,c+k,a+k))
    if not loop:
        faces.extend((tuple(range(n)),tuple(reversed(range(n*(count-1),n*count)))))
    b.mesh([v for row in sections for v in row],faces,mat)


def _ring(b, r, outer, low, top, mat, n, gap=None, *, omit=()):
    # A square perimeter around a circular opening. Multiples of eight
    # guarantee real vertices at all four corners.
    if gap:
        start, end = gap
        angles = (tau*i/n for i in range(end,start+n+1))
    else:
        angles = (tau*i/n for i in range(n))
    sections = []
    for a in angles:
        if isinstance(outer,tuple):
            x,y = outer
            # Stretch only the outer edge so a rectangular roof has sharp corners.
            f = 1/max(abs(cos(a)),abs(sin(a)))
            p,q = x*cos(a)*f,y*sin(a)*f
        else:
            p,q = outer*cos(a),outer*sin(a)
        sections.append((_polar(a,r,low),(p,q,low),(p,q,top),_polar(a,r,top)))
    _sweep(b,sections,mat,gap is None,omit)


def _rib_start(i):
    # Y30 and Y54 upwards views: ten full bars, ten more after
    # the first hoop and the remaining twenty after the second.
    return 0 if i%4==0 else 1 if i%2==0 else 2


def _light_ribs(b, i, point, r):
    """Thin metal strips below the glazing, viewed from either side."""
    a = tau*i/40
    w = (.0485 if i%4==0 else .036 if i%2==0 else .0305)
    dx,dy = -sin(a)*w,cos(a)*w
    def end(j, side):
        x,y,z = point(i,j)
        return (x+side*dx,y+side*dy,z-.055)
    for j in range(_rib_start(i),5):
        b.face([end(j,-1),end(j,1),end(j+1,1),end(j+1,-1)],'yb_fins')
    for j in range(1,5):
        t,z = r*j/5,point(i,j)[2]-.079
        b.face([_polar(tau*k/40,t+e,z) for e,k in
                ((-.048,i),(-.048,i+1),(.048,i+1),(.048,i))],'yb_fins')


def skylight(b,w,d,h):
    """Pierced slab, open drum, shallow dome and three densities of rafters."""
    r = skylight_radius(w,d)
    # Keep each pane flat and the rafters on the pane joints. Only the
    # drum and circular rails need extra samples between those joints.
    n = 40
    ring_n = (160,80,24)[b.lod]
    # The inner drum, sand-coloured kerb and metal cap touch in
    # horizontal planes. Drop only their buried faces on the Web.
    light = b.lod==2
    _ring(b,r-.19,(w/2-.17,d/2-.17),h-1.09,h-.79,'yb_shadow',ring_n)
    _ring(b,r-.19,RADIUS+.16,h-1.22,h-1.09,'yb_ivory',ring_n,omit=(2,) if light else ())
    _ring(b,r-.19,r+.37,h-.79,h+.03,'yb_sand',ring_n,omit=(0,) if light else ())
    _ring(b,r-(.19 if light else .21),r+.23,h+.03,h+.15,'yb_frame',ring_n,
          omit=(0,) if light else ())
    if b.lod<2:
        from yibin_atrium_detail import drum, lantern_glass
        glass = lantern_glass(b,h)
        drum(b,r,h)
    else:
        from yibin_atrium_detail import web_drum
        web_drum(b,r,h)
        # The alpha is also honoured in a direct Blender preview of LOD 2.
        # The GLB compactor recognises the glass_room0 prefix.
        glass = 'glass_room0_library'
        pane = b.define(glass,'#8aa8af',.135,.36)
        pane.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .22
        pane.diffuse_color = (*pane.diffuse_color[:3],.22)
    rise = r*.15
    def point(i,j):
        f = j/5
        return _polar(tau*i/n,r*f,h+.15+rise*(1-f*f))

    for i in range(n):
        for j in range(5):
            pane = [point(i,j),point(i+1,j+1),point(i,j+1)]
            if j:
                pane.insert(1,point(i+1,j))
            b.face(pane,glass)
        if light:
            _light_ribs(b,i,point,r)
    crown = h+.15+rise
    b.cylinder((0,0,crown+.01),.36,.15,'silver',12)
    if b.lod==2:
        return
    from yibin_landmarks import _ramp
    # The ten primary rafters carry through the inner ring to the boss.
    # Minor bars stop at the first or second ring. Keep the glass on a single
    # optical interface and model thickness at the edges and clamps.
    b.cylinder((0,0,crown-.173),.302,.219,'yb_fins',n=20)
    b.cylinder((0,0,crown-.29),.353,.044,'silver',n=20)
    _ring(b,r-.211,r-.19,h-1.08,h+.03,'yb_ivory',ring_n)
    for j in range(1,5):
        radius = r*j/5
        z = point(0,j)[2]
        _ring(b,radius-.044,radius+.044,z-.173,z+.019,'yb_fins',ring_n)
        _ring(b,radius-.056,radius+.056,z-.199,z-.173,'silver',ring_n)
    for i in range(n):
        a = tau*i/n
        major = i%4==0
        width,depth = (.117,.268) if major else (.075 if i%2==0 else .059,.153)
        for j in range(_rib_start(i),5):
            # Miter to the horizontal rings and stop behind the central boss.
            inner,outer = r*j/5,r*(j+1)/5
            low,high = point(i,j)[2],point(i,j+1)[2]
            def offset(t,lo=low,hi=high,start=inner,angle=a):
                return _polar(angle,t,lo+(hi-lo)*(t-start)*5/r+.018)
            left = offset(inner+.045 if j else .294)
            right = offset(outer-.045 if j<4 else r-.19)
            _ramp(b,(*left[:2],left[2]-.026),(*right[:2],right[2]-.026),
                  width,depth-.026,'yb_fins')
            _ramp(b,left,right,width+.028,.026,'silver')
            if j:
                # A splice plate below the joint meets the ring and rafter web.
                z = low-(.267 if major else .195)
                b.box(_polar(a,inner,z),(.242,.153,.025),'steel',a)
                if major and not b.lod:
                    for dr in (-.092,.092):
                        b.cylinder(_polar(a,inner+dr,z-.018),.018,.023,'silver',n=6)
        if i%2==0:
            # Paired bearing plates above the uppermost reveal.
            b.box(_polar(a,r-.239,h-.111),(.071,.306,.461),'silver',a)
            b.box(_polar(a,r-.32,h-.137),(.184,.258,.047),'steel',a)


def _veneer(m, grain):
    """Clear coat on curved honey panels and the wood display beside the stairs."""
    from lookdev import Graph
    from yibin_rooms import _scan
    p = m.node_tree.nodes.get('Principled BSDF')
    if not p or p.inputs['Base Color'].is_linked:
        return
    g = Graph(m.node_tree)
    pos = g.node('TexCoord',-2010,410,'弧面木饰板').outputs['Object']
    # Each disconnected leaf is cut from a different part of the same
    # veneer sheet. Keep the grain continuous across its bent facets.
    cut = g.node('NewGeometry',-2220,855,'分板取样').outputs['Random Per Island']
    offset = g.vec('SCALE',(3.17,5.9,2.68),cut,-1960,827)
    origin = g.vec('ADD',pos,offset,-1640,532)
    stock = g.vec('MULTIPLY',origin,(.79,.79,.49),-1390,489)
    oak = _scan(g,'white_oak_veneer_diff_1k.jpg',stock,510,box=True)
    if oak is None:
        fiber = g.vec('MULTIPLY',stock,(16.,16.,.48),-1150,230)
        oak = g.noise(fiber,7.2,2.5,-930,330,'细木纹')
    tint = g.remap(cut,0.,1.,.87,1.11,-1070,841,'木皮色差')
    detail = g.remap(oak,.104,.36,.59,1.39,-870,478)
    variation = g.op('MULTIPLY',detail,tint,-668,548)
    tone = g.mix(m.diffuse_color,variation,grain,-461,478,'MULTIPLY')
    # A rag leaves broader marks than the grain in the underlying veneer.
    polish = g.noise(stock,3.85,3.3,-1030,104,'清漆抛光')
    contact = g.node('AmbientOcclusion',-950,-198,'包边和凹槽积尘')
    contact.samples = 3
    contact.inputs['Distance'].default_value = .105
    g.set(p.inputs['Base Color'],g.mix(tone,contact.outputs['AO'],.48,-206,428,'MULTIPLY'))
    g.set(p.inputs['Normal'],g.bump(oak,.21,.00022,-404,-62))
    g.set(p.inputs['Roughness'],g.remap(polish,.24,.77,.284,.461,-620,137))
    g.set(p.inputs['Coat Weight'],.21)
    g.set(p.inputs['Coat Roughness'],.25)


def _palette(b):
    emission = {'lib_halo':.029,'lib_line':1.85,'lib_cove':.51,
                'lib_recess':.35, 'lib_warm':.44}
    web = b.lod==2
    for name,colour,rough in (
        ('lib_honey','#efc57e' if web else '#b69848',.46), ('lib_maple','#c8935e',.43),
        ('lib_ash','#dcb78d' if web else '#efd18b',.42), ('lib_pearl','#f4efdf',.29),
        ('lib_fabric','#414f55',.8), ('lib_blue','#103779',.4),
        ('lib_halo','#fff6e8',.37), ('lib_line','#fff4d9',.28),
        ('lib_cove','#ffd7ab',.38), ('lib_bronze','#997046',.29),
        ('lib_beech','#cbad87' if web else '#bd8a58',.36),
        ('lib_inlay','#9c805d' if web else '#855d3a',.35),
        ('lib_recess','#ffe1b5',.35), ('lib_warm','#ffdfbd',.37),
        ('lib_plaster','#b8babf',.79), ('lib_shadow','#696562',.64),
    ):
        m = b.define(name,colour,rough)
        if name in emission:
            p = m.node_tree.nodes.get('Principled BSDF')
            p.inputs['Emission Color'].default_value = m.diffuse_color
            p.inputs['Emission Strength'].default_value = emission[name]
    # Polished stone reflects the plinths in both Y30 and Y33.
    for name,colour,rough in (('lib_grey','#59636b' if web else '#4b5863',.225 if web else .109),
                              ('lib_white','#deebef',.225 if web else .112),
                              ('lib_step','#77716e',.211),
                              ('lib_taupe','#c3b8a7',.223),
                              ('lib_fawn','#cbc1b5',.218)):
        if b.lod<2:
            from yibin_lobby import _mineral
            _mineral(b,name,colour,rough,aisle_y=0)
        else:
            b.define(name,colour,rough)
    if b.lod<2:
        from yibin_lobby import _glazing
        _glazing(b,'room_lobby_door_library',GROUND)
        b.define('lib_guard','#e4e8e8',.215,.66)
        from yibin_atrium_detail import finishes
        finishes(b)
        for mat,amount in (('lib_honey',.58),('lib_ash',.53),
                           ('lib_beech',.71),('lib_inlay',.72)):
            _veneer(b.mat(mat),amount)


def _hall(b,w,d,floors,roof):
    """Finish the entrance approach and the ground-floor curtain wall returns."""
    g,z = floors[:2]
    from yibin_atrium_detail import foot, pavement
    x1,y1 = w/2-.57,d/2-.57
    y0 = -d/2+1.11
    pavement(b,-WALL,x1,y0,y1,g)
    # The upper galleries meet the opaque backs of the existing furnished
    # window bays. First-floor glazing looks directly into the reading lounge.
    _block(b,-WALL-.24,-WALL,y0,y1,g,roof,'yb_marble')
    _block(b,WALL,WALL+.24,-WALL,WALL,z,roof,'yb_marble')
    for sign in (-1,1):
        y = sign*(WALL+.12)
        _block(b,-WALL,WALL+.24,y-.12,y+.12,z,roof,'yb_marble')
    for a,c,p,q in ((-WALL,x1,y0,-WALL),(-WALL,x1,WALL,y1),(WALL,x1,-WALL,WALL)):
        _block(b,a,c,p,q,z-.89,z-.17,'lib_pearl')
    _block(b,-WALL,-5,y0-.1,y0+.14,g,z-.89,'yb_marble')
    _block(b,-5.24,-5,-d/2,y0,g,z-.89,'yb_marble')
    # Return around the last furnished west bay instead of exposing its back.
    _block(b,-17.95,-17.75,y0+.14,-23.73,g,z-.89,'yb_marble')
    _block(b,-WALL,-17.75,-23.73,-23.56,g,z-.89,'yb_marble')
    # Open portal from the turnstiles into the central reading hall.
    for a,c in ((-WALL,-5.4),(7.4,16.2)):
        _block(b,a,c,-14.38,-13.93,g,z-.89,'yb_strata')
    for x in (-5.36,7.36):
        _block(b,x-.09,x+.09,-14.4,-13.91,g,z-.89,'silver')
    _block(b,-5.45,7.45,-14.39,-13.94,z-1.5,z-.89,'yb_marble')
    _block(b,-5.43,7.43,-14.40,-13.93,z-1.53,z-1.5,'lib_line')
    from yibin_library_hall import column
    for x in (-14.4,14.4):
        for y in (-8.,8.):
            column(b,x,y,.77,g,z-.89,'yb_strata')
            if b.lod<2:
                foot(b,x,y,.77,g)
    for y in (-22.,-11.,0.,11.,22.):
        column(b,23.5,y,.69,g,z-.89,'yb_marble')
        if b.lod<2:
            foot(b,23.5,y,.69,g)
    if b.lod<2:
        from yibin_library_foyer import entrance_bay
        entrance_bay(b,g,z-.89)
        for x in (-13.,-6.,0.,6.,13.,21.):
            for y in (-25.,-20.,-16.,15.,19.,24.):
                b.box((x,y,z-.92),(2.45,.096,.061),'lib_line')


def _soffit(b, level, z, n):
    """Returned lip, set-back lens and painted underside, Y30 at 00:28.5.

    The closing metal sections and lamp modules are estimates. The reveal
    opens down and in. Leave the room side of the slab clear for the stacks.
    """
    r = RADIUS
    low = z-.89
    plaster = 'lib_soffit'+str((level+1)%3)
    _ring(b,r-.003,r+.011,low-.031,z-.754,'lib_shadow',n)
    _ring(b,r-.038,r+.023,z-.786,z-.756,'lib_beech',n)
    _ring(b,r+.019,r+.115,low-.043,low,'lib_shadow',n)
    from yibin_atrium_detail import soffit_panels
    soffit_panels(b,level,r,low,n,plaster)
    _ring(b,r+.764,r+.777,low-.057,low,'lib_shadow',n)
    # Adjacent lenses share a clip. Interpolate estimated fitting tolerances
    # between supports, leaving the beam and the plaster datum alone.
    rng = Random(6217+level)
    clips = [(rng.uniform(-.0025,.0025),rng.uniform(-.001,.001)) for _ in range(40)]
    trim = []
    steps = n//40
    profile = ((.134,-.018),(.209,-.018),(.213,-.009),(.213,-.002),(.13,-.002),(.13,-.009))
    for k,(dr,dz) in enumerate(clips):
        a = k*tau/40
        end_r,end_z = clips[(k+1)%40]
        # A short run on one driver shares the same light output.
        if k%3==0:
            lens = 'lib_warm' if rng.random()<.25 else 'lib_recess'
        sag = rng.uniform(.0005,.002)
        sections = []
        for j in range(steps+1):
            t = j/steps
            phi = a+j*tau/n
            radius = r+dr+(end_r-dr)*t
            height = low+dz+(end_z-dz)*t
            if j<steps:
                trim.append([_polar(phi,radius+x,height+h) for x,h in (
                    (.104,-.049),(.129,-.049),(.134,-.044),
                    (.134,-.039),(.113,-.039),(.104,-.044))])
            # Independent saw cuts leave 1–3 mm either side of the 10 mm web.
            if j==0 or j==steps:
                phi += (1 if j==0 else -1)*rng.uniform(.006,.008)/(radius+.1715)
            height -= 4*t*(1-t)*sag
            sections.append([_polar(phi,radius+x,height+h) for x,h in profile])
        _sweep(b,sections,lens,False)
        # The retaining flange laps both ends and bears against the lens.
        depth = .018-dz
        b.box(_polar(a,r+.1715+dr,low-depth/2),(.088,.010,depth),'lib_shadow',a)
        centre = r+.1715+dr
        width = .064 if k%5==level%5 else .027
        b.box(_polar(a,centre,low-depth-.002),(.092,width,.004),'lib_brush',a)
        # The fixing on the recessed side supports the folded extrusion.
        b.box(_polar(a,r+.061,low-.046),(.086,width+.012,.006),'lib_brush',a)
        if not b.lod:
            b.cylinder(_polar(a,r+.055,low-.051),.006,.004,'lib_reveal',6)
        # The longer clips at each splice have a second fixing. Fold the
        # end up behind the outer lip so the slot has a visible back wall.
        b.box(_polar(a,centre+.045,low-.0315),(.006,width,.028),'lib_reveal',a)
        b.box(_polar(a,centre+.049,low-.047),(.014,width,.004),'lib_brush',a)
        if not b.lod and width>.06:
            for side in (-1,1):
                x,y,z = _polar(a,centre,low-depth-.007)
                b.cylinder((x-.019*side*sin(a),y+.019*side*cos(a),z),
                           .006,.006,'steel',6)
    _sweep(b,trim,'lib_brush')
    # Recess the second return behind the diffuser. Only its chamfer and
    # a fine dark line are visible from near the centre of the atrium.
    profile = ((.213,-.071),(.235,-.071),(.235,0.),(.219,0.),
               (.219,-.051),(.21,-.051),(.21,-.068))
    _sweep(b,[[_polar(i*tau/n,r+x,low+h) for x,h in profile]
              for i in range(n)],'lib_brush')


def _guard(b,z,n,gap):
    """Curved opaque leaves with a pale head and stainless rail, Y30 00:23."""
    r = RADIUS
    # The landing ends in two half-width leaves. Keep the joint backing
    # between panels and the exit clear across its full original width.
    cuts = ([EXIT[1],*range(EXIT[1]+2,160+EXIT[0],4),160+EXIT[0]] if gap
            else range(2,163,4))
    rng = Random(7107+round(z*100))
    # Share each saw cut between adjoining leaves. Recess the backing by
    # 5 to 14 mm, and ease only the exposed arris, keeping the exit square.
    cuts_by_angle = {k%160:(rng.uniform(.0035,.007)/r,rng.uniform(.005,.014))
                     for k in cuts[:-1]}
    for lo,hi in pairwise(cuts):
        a,c = lo*PITCH,hi*PITCH
        left = gap and lo==cuts[0]
        right = gap and hi==cuts[-1]
        joint,depth = cuts_by_angle[lo%160]
        start = a if left else a+joint
        end = c if right else c-cuts_by_angle[hi%160][0]
        bevel = .004
        def section(phi,inset=0.):
            return [_polar(phi,r+u,z+h) for u,h in (
                (-.034+inset,-.72),(.11,-.72),(.11,.815),
                (-.04+inset,.815),(-.04+inset,-.714))]
        sections = [section(start,bevel)]
        sections.append(section(start+bevel/r))
        sections.extend(section(i*tau/n) for i in range(lo*n//160+1,hi*n//160))
        sections.extend((section(end-bevel/r),section(end,bevel)))
        _sweep(b,sections,'lib_honey',False)
        if not left:
            _sweep(b,[[_polar(phi,r+u,z+h) for u,h in (
                (-.04+depth,-.72),(.104,-.72),(.104,.815),(-.04+depth,.815))]
                for phi in (a-joint,a+joint)],'yb_stacks',False)

    # The upper return catches light from the lantern. The lower and upper
    # shadow lines continue around the entire ring, stopping at the opening.
    _ring(b,r-.045,r+.11,z-.755,z-.72,'lib_inlay',n,gap)
    _ring(b,r-.033,r+.106,z+.815,z+.828,'yb_stacks',n,gap)
    start,end = (gap[1],gap[0]+n+1) if gap else (0,n)
    def trim(profile,mat):
        _sweep(b,[[_polar(tau*i/n,r+u,z+h) for u,h in profile]
                  for i in range(start,end)],mat,not gap)
    trim(((-.04,.828),(.11,.828),(.11,.979),(-.059,.979)),'lib_ash')
    trim(((-.064,.979),(.12,.979),(.12,.993),(.113,1.001),
          (-.058,1.001),(-.064,.995)),'lib_beech')
    sides = 12 if not b.lod else 8
    trim([(-.009+.032*cos(j*tau/sides),1.094+.032*sin(j*tau/sides))
          for j in range(sides)],'lib_guard')
    for i in range(80):
        if gap and EXIT[0]<2*i<EXIT[1]:
            continue
        a = i*tau/80
        if gap and 2*i in EXIT:
            a += (-1 if 2*i==EXIT[0] else 1)*.052/r
        b.cylinder(_polar(a,r-.009,z+1.038),.018,.074,'lib_guard',8 if not b.lod else 6)
        if not b.lod:
            b.cylinder(_polar(a,r-.009,z+1.006),.037,.010,'lib_guard',10,.032)


def _gallery(b,level,z):
    # Eight chords per 9-degree diffuser at LOD 0 keep a 1920 px radius
    # within 0.1 px of its arc. Match the trim to the lens between joints.
    n = (320,160,40)[b.lod]
    gap = tuple(i*n//160 for i in EXIT) if level==2 else None
    # A continuous slab. Each swept section starts with its underside,
    # as does a box. Assign a separate finish without overlapping polygons.
    floor = 'lib_grey' if b.lod==2 else 'lib_gallery'
    if b.lod<2:
        name = 'lib_soffit'+str((level+1)%3)
        soffit = b.slots.setdefault(name,len(b.slots))
    start = len(b.indices)
    _ring(b,RADIUS,(RIM,RIM),z-.89,z,floor,n)
    if b.lod<2:
        b.indices[start::4] = [soffit]*n
    if b.lod==2:
        _ring(b,RADIUS-.04,RADIUS+.11,z-.755,z+.98,'lib_honey',n,gap)
    if gap:
        # Retain the fascia under the open landing, below walking level.
        _ring(b,RADIUS-.04,RADIUS+.11,z-.755,z-.003,'lib_honey',n,
              (gap[1],gap[0]+n))
    if b.lod<2:
        _guard(b,z,n,gap)
        _soffit(b,level,z,n)
        from yibin_atrium_detail import gallery_fittings
        gallery_fittings(b,level,z,RADIUS)
    # Outer strips are flush with the inner slab. Leave a physical opening
    # for the returning stair above the second floor.
    x0,x1,y0,y1 = SHAFT
    strips = [(-WALL,WALL,-WALL,-RIM),(-WALL,WALL,RIM,WALL),(-WALL,-RIM,-RIM,RIM)]
    if level==2:
        strips.append((RIM,WALL,-RIM,RIM))
    else:
        strips.extend(((RIM,WALL,-RIM,y0),(RIM,WALL,y1,RIM),
                       (RIM,x0,y0,y1),(x1,WALL,y0,y1)))
    for a,c,p,q in strips:
        _block(b,a,c,p,q,z-.89,z,floor)
        if b.lod<2:
            b.indices[-6] = soffit
    if level==2 and b.lod<2:
        for i in range(-2,3):
            for j in range(4):
                b.cylinder((i*1.11,10.89+j*.83,z-.902),.052,.026,'lib_line',8)
        for s in (-1,1):
            b.box((s*10.46,13.4,z-.905),(10.035,.061,.031),'lib_cove')


# The exposed plywood edges are inferred. A narrow dark bed below the
# overhanging cap continues around the turn towards the second-floor ring.
_STAIR_CAP = ((-.014,.958),(.134,.958),(.14,.964),(.14,1.014),
              (.13,1.024),(-.01,1.024),(-.02,1.014),(-.02,.964))
_STAIR_BED = ((.009,.935),(.111,.935),(.111,.958),(.009,.958))
_STAIR_FOOT = ((.002,-.306),(.118,-.306),(.128,-.296),(.128,-.252),
               (-.008,-.252),(-.008,-.296))


def _flare(a):
    """Splay just the lowest flight. The walk line and both landings stay put.

    About five tile widths across the first step in the overhead view at
    03:08.5. The original half-width returns at the first landing with a
    zero tangent at both ends. Use the same outline at all three LODs.
    """
    t = max(0.,min(1.,(a-80*PITCH)/(10*PITCH)))
    return .35*t*t*(3-2*t)


def _side(a,edge):
    return edge+(_flare(a) if edge>9. else -_flare(a))


# A folded metal lip sits inside the shadow line below the cap. The
# opposite cheek uses the same extrusion facing the other way.
_STAIR_LIP = ((-.012,.938),(.009,.938),(.009,.952),(-.012,.952),
              (-.014,.95),(-.014,.94))


def _fair_route(route):
    """Roll the capping and grip gently into the two horizontal landings.

    A quadratic fillet is tangent to the slope and the landing. Only the
    side and grip profiles follow it. All stone walking surfaces stay flat.
    """
    f = .57
    result = [route[0]]
    joints = {}
    for i,(a,z) in enumerate(route[1:-1],1):
        before,after = route[i-1][1],route[i+1][1]
        bend = (before==z)!=(z==after)
        if bend or i%14 in (3,7):
            joints[a] = bend
        if not bend:
            result.append((a,z))
            continue
        for t in (-f,-f/2,0.,f/2,f):
            offset = abs(t)*((before if t<0 else after)-z)
            fillet = ((after-z)-(z-before))*(f-abs(t))**2/(4*f)
            result.append((a-t*PITCH,z+offset+fillet))
    result.append(route[-1])
    return result,joints


def _stair_panels(b,edge,route,turn,joints):
    """Separate the sloped leaves from the level ones at each pitch change."""
    face = ((.007,-.252),(.113,-.252),(.12,-.245),(.12,.929),
            (.114,.935),(.006,.935),(0.,.929),(0.,-.245))

    def sweep(points,profile,mat):
        sections = [[_polar(a,_side(a,edge)+u,z+h) for u,h in profile]
                    for a,z in reversed(points)]
        if turn and points[-1]==route[-1] and profile is not face:
            # Shared 45-degree cut with the radial return across the head.
            sections[0] = [turn(edge+u,u-.12,h) for u,h in profile]
        _sweep(b,sections,mat,False)

    def inset(p,q,d):
        f = d/((_side(p[0],edge)+.06)*abs(q[0]-p[0]))
        return p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f

    def leaf(points):
        sweep(points,face,'lib_honey')
        sweep(points,_STAIR_BED,'yb_stacks')
        sweep(points,_STAIR_CAP,'lib_ash')
        sweep(points,_STAIR_FOOT,'lib_inlay')
        sweep(points,_STAIR_LIP,'lib_trim')
        sweep(points,[(.12-u,h) for u,h in reversed(_STAIR_LIP)],'lib_trim')

    cuts = [route[0]]
    for i,p in enumerate(route[1:-1],1):
        if p[0] not in joints:
            cuts.append(p)
            continue
        bend = joints[p[0]]
        d = .012 if bend else .005
        left = inset(p,route[i-1],d)
        right = inset(p,route[i+1],d)
        cuts.append(left)
        leaf(cuts)
        cuts = [right]
        # A backed shadow joint between ordinary leaves. At a change of
        # slope a metal splice takes up the mitre and laps the end grain.
        join = [left,p,right]
        top = .958 if bend else 1.02
        sweep(join,((.008,-.252),(.112,-.252),(.112,top),(.008,top)),'yb_stacks')
        sweep(join,_STAIR_FOOT,'lib_trim' if bend else 'lib_inlay')
        if bend:
            sweep(join,_STAIR_CAP,'lib_trim')
            strip = [inset(p,route[i-1],.0085),p,inset(p,route[i+1],.0085)]
            for u,v in ((-.003,.008),(.112,.123)):
                sweep(strip,((u,-.252),(v,-.252),(v,.936),(u,.936)),'lib_trim')

    cuts.append(route[-1])
    leaf(cuts)
    # Fold a short shoe over the exposed end at the foot of the stair.
    a,z = route[0]
    x,y,_ = _polar(a,_side(a,edge)+.06,z)
    b.box((x-.004*sin(a),y+.004*cos(a),z+.054),(.126,.008,.108),'lib_trim',a)
    for side in (-1,1):
        u,v,_ = _polar(a,_side(a,edge)+.06+.055*side,z)
        b.box((u-.002*sin(a),v+.002*cos(a),z+.52),(.009,.004,.824),'lib_trim',a)


def _grip(b,centres,mat='yb_brown'):
    """One continuous tube, including the change of slope at each landing."""
    from mathutils import Vector
    pts = [Vector(p) for p in centres]
    tangents = [(c-a).normalized() for a,c in pairwise(pts)]
    sections = []
    n = 20 if not b.lod else 12
    up = Vector((0,0,1))
    for i,p in enumerate(pts):
        axis = (tangents[max(0,i-1)]+tangents[min(i,len(tangents)-1)]).normalized()
        u = axis.cross(up).normalized()
        v = u.cross(axis)
        sections.append([p+.037*(u*cos(j*tau/n)+v*sin(j*tau/n)) for j in range(n)])
    _sweep(b,sections,mat,False)


def _bracket(b,edge,sign,a,z):
    """Brushed saddle, countersunk rosette and the arm below a timber grip."""
    r = _side(a,edge)+(.12 if sign>0 else 0.)
    def pt(d,h=0.):
        return _polar(a,r+sign*d,z+.802+h)
    n = 16 if not b.lod else 12
    b.rod(pt(-.003),pt(.004),.045,'lib_shadow',n)
    b.rod(pt(.004),pt(.011),.043,'lib_brush',n,.038)
    b.rod(pt(.011),pt(.068),.014,'lib_guard',8)
    b.rod(pt(.065,-.008),pt(.065,.041),.014,'lib_guard',8)
    b.rod(pt(.065,.038),pt(.065,.054),.018,'lib_brush',9,.029)
    if not b.lod:
        for h in (-.027,.027):
            b.rod(pt(.011,h),pt(.013,h),.005,'steel',8)


def _elbow(b,edge,sign,p,q):
    """Return each exposed rail into the cheek, keeping its ends snag-free."""
    a,z = p
    angle,rise = q[0]-a,q[1]-z
    u = edge+(.12 if sign>0 else 0.)
    depth = .065
    t0 = .21
    wall = _side(a+angle*t0,u)
    def mount(d):
        return _polar(a+angle*t0,wall+sign*d,z+rise*t0+.884)
    b.rod(mount(-.003),mount(.008),.044,'lib_brush',12,.042)
    points = []
    for j in range(8):
        phi = j*pi/14
        t = t0+depth*(1-cos(phi))/(wall*PITCH)
        theta = a+angle*t
        r = _side(theta,u)+sign*depth*sin(phi)
        points.append(_polar(theta,r,z+rise*t+.884))
    _grip(b,points,'lib_brush')
    # A sleeve covers the cut between the timber grip and the metal bend.
    from mathutils import Vector
    end = Vector(points[-1])
    tangent = (end-Vector(points[-2])).normalized()
    b.rod(end-.011*tangent,end+.019*tangent,.042,'lib_trim',12)
    return points[-1]


def _stair(b,z0,z1):
    """Three clockwise flights of ten risers, with two level rest platforms."""
    lo,hi = EXIT
    start = hi+38
    r,t = 7.73,RADIUS-.17
    steps = [1]*10+[0]*4+[1]*10+[0]*4+[1]*10+[0]*(hi-lo)
    path = [(start*PITCH,z0)]
    for i,up in enumerate(steps):
        a,z = path[-1]
        c = (start-i-1)*PITCH
        h = z+up*(z1-z0)/30
        path.append((c,h))
        inside,outside = r-_flare(a),t+_flare(a)
        next_inside,next_outside = r-_flare(c),t+_flare(c)
        if up:
            b.face([_polar(a,inside,z),_polar(a,inside,h),_polar(a,outside,h),_polar(a,outside,z)],'lib_step')
        outer = outside if i<38 else RADIUS
        end = next_outside if i<38 else RADIUS
        b.face([_polar(a,inside,h),_polar(c,next_inside,h),_polar(c,end,h),_polar(a,outer,h)],'lib_step')
        b.face([_polar(a,outer,z-.27),_polar(c,end,h-.27),
                _polar(c,next_inside,h-.27),_polar(a,inside,z-.27)],'yb_marble')
        if b.lod<2 and i in (10,24,38,40):
            # Transverse closing strips between the flat soffit panels.
            b.box(_polar(a,(r+outer)/2,z-.273),(outer-r-.24,.018,.006),'yb_edge',a)
        if b.lod<2 and up:
            # Stone nosing, two fine antislip grooves and a recessed riser joint.
            for offset in (.026,.042):
                b.box(_polar(a-offset/9,(r+t)/2,h+.001), (outside-inside-.26,.007,.003),'yb_edge',a)
            b.box(_polar(a,(r+t)/2,h-.021),(outside-inside-.236,.026,.04),'lib_step',a)
            b.box(_polar(a,(r+t)/2,h-.046),(outside-inside-.236,.009,.009),'yb_fins',a)
            b.box(_polar(a+.014/9,(r+t)/2,h-.009),(outside-inside-.24,.002,.011),'lib_guard',a)
            if i in (4,9,18):
                # Small pale caution inserts on the vertical riser, 02:28.5.
                # Their lettering is too small to identify in either clip.
                b.box(_polar(a+.0015/9,(r+t)/2,z+.067),(.253,.003,.074),'lib_pearl',a)
                b.box(_polar(a+.0035/9,(r+t)/2,z+.077),(.191,.001,.021),'lib_blue',a)
    # The upper landing exits sideways. Continue the inner cheek around the
    # head of the stair while leaving the outer side open to the gallery.
    angle = lo*PITCH
    def joint(radius,v,z):
        x,y,h = _polar(angle,radius,z1+z)
        return x-v*sin(angle),y+v*cos(angle),h

    for edge,route in ((r,path),(t-.12,path[:39])):
        if b.lod==2:
            profile = ((0.,-.28),(.12,-.28),(.12,1.),(0.,1.))
            _sweep(b,[[_polar(a,_side(a,edge)+u,z+h) for u,h in profile]
                      for a,z in reversed(route)],'lib_honey',False)
            continue
        smooth,joints = _fair_route(route)
        _stair_panels(b,edge,smooth,joint if edge==r else None,joints)
        sign = 1 if edge==r else -1
        radius = edge+.185 if edge==r else edge-.065
        for i in (2,6,9,12,16,20,23,26,30,34,37,40):
            if i<len(route)-1:
                _bracket(b,edge,sign,*route[i])
        rail = [_polar(a,_side(a,radius),z+.884) for a,z in smooth]
        rail[0] = _elbow(b,edge,sign,*route[:2])
        if edge==r:
            # A quarter turn instead of disconnected ends over the top step.
            rail.pop()
            for j in range(7):
                phi = j*pi/12
                rail.append(joint(radius+.1*(1-cos(phi)),.165-.1*sin(phi),.884))
            # The return rail bends into its end plate on the transverse panel.
            stop = RADIUS-.096
            for j in range(8):
                phi = j*pi/14
                rail.append(joint(stop-.065*(1-sin(phi)),.065*cos(phi),.884))
            for u in (r+.83,RADIUS-.64):
                b.rod(joint(u,-.002,.802),joint(u,.009,.802),.043,'lib_brush',12,.038)
                b.rod(joint(u,.065,.862),joint(u,.065,.802),.014,'steel',7)
                b.rod(joint(u,.065,.802),joint(u,0,.802),.014,'steel',7)
            b.rod(joint(stop,-.003,.884),joint(stop,.008,.884),.044,'lib_brush',12,.042)
        else:
            rail[-1] = _elbow(b,edge,sign,route[-1],route[-2])
        _grip(b,rail)
    if b.lod==2:
        b.box(_polar(angle,(r+RADIUS)/2,z1+.36),(RADIUS-r,.125,1.28),'lib_honey',angle)
        return

    # Return the same cap, recessed bed and lower lipping across the head.
    # Match both the height and the depth of the gallery fascia at its end.
    end = RADIUS-.04
    sections = [[joint(u,v,h) for u,h in (
        (r,-.252),(end,-.72),(end,.912),(r,.935))] for v in (-.12,0.)]
    _sweep(b,sections,'lib_honey',False)
    for profile,mat,drop in ((_STAIR_CAP,'lib_ash',.023),(_STAIR_BED,'yb_stacks',.023),
                             (_STAIR_FOOT,'lib_inlay',.468),(_STAIR_LIP,'lib_trim',.023),
                             ([(.12-u,h) for u,h in reversed(_STAIR_LIP)],'lib_trim',.023)):
        _sweep(b,[[joint(r+.12-v,-v,h) for v,h in profile],
                  [joint(end,-v,h-drop) for v,h in profile]],mat,False)
    # Fill the short gap between the outer cheek and the gallery wall
    # on the flight side, keeping the whole landing open to the aisle.
    a = hi*PITCH
    x,y,_ = _polar(a,(t+end)/2,0)
    for low,top,mat in ((-.27,.935,'lib_honey'),(.935,.958,'yb_stacks'),(.958,1.001,'lib_ash')):
        b.box((x-.06*sin(a),y+.06*cos(a),z1+(low+top)/2),(end-t,.12,top-low),mat,a)


def _returns(b,floors,roof):
    """An enclosed stair beyond the circular gallery, serving floors 2–7."""
    a,c,p,q = SHAFT
    middle = (a+c)/2
    turn = q-1.68
    for x in (a-.08,c+.08):
        _block(b,x-.08,x+.08,p,q,floors[1],roof,'yb_sand')
    _block(b,a-.16,c+.16,q,q+.16,floors[1],roof,'yb_sand')
    _block(b,middle-.023,middle+.023,p,turn,floors[1],roof,'yb_marble')
    for j,(z,h) in enumerate(pairwise(floors[1:])):
        mid = (z+h)/2
        count = ceil((h-z)/.344)
        run,rise = (turn-p)/count,(mid-z)/count
        _block(b,a,c,turn,q,mid-.19,mid,'lib_step')
        if j==0:
            _block(b,middle,c,p-.08,p,floors[1],mid-.19,'yb_marble')
        for sign,x,base in ((1,(a+middle)/2,z),(-1,(middle+c)/2,mid)):
            start = p if sign==1 else turn
            end = turn if sign==1 else p
            for i in range(count):
                y = start+sign*i*run
                top = base+(i+1)*rise
                x0,x1 = x-.90*sign,x+.90*sign
                b.face([(x0,y,top-rise),(x1,y,top-rise),(x1,y,top),(x0,y,top)],'lib_step')
                b.face([(x0,y,top),(x1,y,top),(x1,y+sign*run,top),
                        (x0,y+sign*run,top)],'lib_step')
            b.face([(x-.90,p,(z if sign==1 else h)-.19),
                    (x-.90,turn,mid-.19),(x+.90,turn,mid-.19),
                    (x+.90,p,(z if sign==1 else h)-.19)],'yb_marble')
            xrail = middle-sign*.054
            b.rod((xrail,start,base+1.02),(xrail,end,base+1.02+mid-z),.043,'steel',6)
            if b.lod<2:
                for i in range(0,count,3):
                    b.cylinder((xrail,start+sign*i*run,base+i*rise+.51),.023,1.04,'steel',6)
        b.box((middle,q-.05,mid+2.26),(1.71,.10,.098),'lib_line')
    _block(b,a,middle,p-.1,p,floors[-1],floors[-1]+1.12,'lib_honey')


def _lettering(b,labels):
    """Bake flat-cut lettering into the owner's mesh, including the Web rebuild."""
    import bpy
    from mathutils.geometry import area_tri

    from campuskit import font
    source = bpy.data.curves.new('馆内导视','FONT')
    source.font = font()
    source.resolution_u = 3 if b.lod<2 else 1
    source.align_x = 'CENTER'
    source.align_y = 'CENTER'
    obj = bpy.data.objects.new('馆内导视',source)
    try:
        for text,x,y,z,height,mat in labels:
            source.body = text
            mesh = obj.to_mesh()
            points = [v.co[:] for v in mesh.vertices]
            low = min(v for u,v,w in points)
            top = max(v for u,v,w in points)
            scale = height/(top-low)
            verts = [(x+u*scale,y,z+(v-(top+low)/2)*scale) for u,v,w in points]
            faces = [tuple(f.vertices) for f in mesh.polygons
                     if len(f.vertices)!=3 or area_tri(*(verts[i] for i in f.vertices))>2e-9]
            b.mesh(verts,faces,mat)
            obj.to_mesh_clear()
    finally:
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(source)


def _directory(b,labels):
    x,y = 8.52,-14.43
    b.box((x,y,1.65),(1.06,.10,2.15),'white')
    b.box((x,y-.068,2.54),(.94,.08,.32),'lib_blue')
    labels.append(('图书馆楼层索引',x-.083,y-.113,2.50,.071,'white'))
    lines = (('-1F','书库'),('1F','自助借还处  存包处  咨询处'),
             ('2F','电子阅览室  期刊阅览室','新书库  办公区'),
             ('3F','自然科学书库'),('4F','社会科学书库'),
             ('5F','自然科学    二线书库'),('6F','社会科学    二线书库'),
             ('7F','自然科学    二线书库'))
    for i,(number,*rows) in enumerate(lines):
        z = 2.25-i*.213
        labels.append((number,x-.405,y-.055,z,.078,'lib_blue'))
        b.box((x,y-.052,z-.105),(.968,.003,.003),'steel')
        for j,row in enumerate(rows):
            labels.append((row,x+.043,y-.055,z+.029*(len(rows)-1-2*j),.045,'yb_rubber'))


def _inset(path,width):
    """Offset the cut edge in metres, including the inside of C and U."""
    from mathutils import Vector
    # Intersect the two offset lines at each corner. Scaling about the centre
    # moves both sides of a stroke in the same direction on the inner arc.
    points = [Vector(p) for p in path]
    edges = [(v-u).normalized() for u,v in pairwise(points+[points[0]])]
    for i,p in enumerate(points):
        a,c = edges[i-1],edges[i]
        ds = width/(1+a.dot(c))
        yield p.x-(a.y+c.y)*ds,p.y+(a.x+c.x)*ds


def _raised(b,x,y,z,path,depth,mat,hole=None):
    """Cut a solid initial. D has a continuous inner edge around its counter."""
    n = len(path)
    contours = [path,hole] if hole else [path]
    verts,faces = [],[]
    # Two facets round the arris before it turns into the straight return.
    layers = [(0.,0.)] if b.lod==2 else [(0.,.005),(.0015,.0015),(.005,0.)]
    layers.append((depth,0.))
    end = (len(layers)-1)*n
    for k,contour in enumerate(contours):
        for j,(v,width) in enumerate(layers):
            edge = _inset(contour,-width if k else width) if width else contour
            start = len(verts)
            verts.extend((x+u,y+v,z+h) for u,h in edge)
            if j:
                for i in range(n):
                    a,c = start+i,start+(i+1)%n
                    side = (a-n,a,c,c-n)
                    faces.append(side[::-1] if k else side)
    if hole:
        inside = n*len(layers)
        for i in range(n):
            j = (i+1)%n
            face = i,j,j+inside,i+inside
            faces.extend((face,tuple(k+end for k in reversed(face))))
    else:
        faces[:0] = [tuple(range(n)),tuple(reversed(range(end,end+n)))]
    b.mesh(verts,faces,mat)


def _initial(b,x,y,z,letter):
    # The C and its inset opal face are visible on a similar display beside
    # the lounge in Y30 at 00:21. The T follows the upper arc in the hall.
    def arc(r,start,stop,count,u=0.,h=0.):
        n = count//2 if b.lod==2 else count*(3 if not b.lod else 2)
        return [(u+r*cos(start+(stop-start)*j/n),h+r*sin(start+(stop-start)*j/n))
                for j in range(n+1)]
    def inlay(path,hole=None):
        if b.lod==2:
            _raised(b,x,y-.269,z,path,.019,'lib_inlay')
        else:
            _raised(b,x,y-.253,z,path,.026,'lib_cog_letter',hole)
    if letter=='C':
        inlay(arc(.381,.63,tau-.63,44)+arc(.234,tau-.63,.63,36))
    elif letter=='D' and b.lod==2:
        inlay([(-.228,-.298),(-.084,-.298),(-.084,.298),(-.228,.298)])
        inlay([(-.084,-.298)]+arc(.298,-pi/2,pi/2,28,.046)+[(-.084,.298),
              (-.084,.171)]+arc(.171,pi/2,-pi/2,24,.046)+[(-.084,-.171)])
    elif letter=='D':
        def bowl(left,r):
            return [(left,-r)]+arc(r,-pi/2,pi/2,32,.046)+[(left,r)]
        inlay(bowl(-.228,.308),bowl(-.084,.173))
    elif letter=='T':
        if b.lod==2:
            head = arc(.393,.717,pi-.717,20)
        else:
            # Stop the routed corners on short flats. A bevel right up to
            # a pointed tip would cross the adjacent arc sample at LOD 0.
            head = arc(.388,.78,pi-.78,20)
            head = [(head[0][0],.258)]+head+[(head[-1][0],.258)]
        inlay(head+[(-.068,.258),(-.068,-.38),(.068,-.38),(.068,.258)])
    else:
        inlay(arc(.29,pi,tau,28,h=-.061)+[(.29,.26),(.149,.26)]+
              arc(.149,tau,pi,20,h=-.061)+[(-.149,.26),(-.29,.26)])


def _cog_finishes(b):
    """Own materials so the sign finish and lighting never change the shelves."""
    from lookdev import Graph
    for name,colour in (('lib_cog_face','#bc9063'),('lib_cog_letter','#99663d'),
                        ('lib_cog_edge','#784522')):
        _veneer(b.define(name,colour,.36),.88)
    b.define('lib_cog_trim','#b18c69',.293,.56)
    b.define('lib_cog_liner','#fff2dc',.39)
    m = b.define('lib_cog_opal','#fffaf2',.31)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Roughness'].is_linked:
        return
    # Frosted sheet: reflected skylight and diffuse transmission from the
    # inset source. The rim cuts off the light near the edge in oblique views.
    g = Graph(m.node_tree)
    pos = g.node('TexCoord',-1230,380,'面板坐标').outputs['Object']
    frost = g.noise(pos,116.,2.,-971,380,'磨砂表面')
    g.set(p.inputs['Roughness'],g.remap(frost,.21,.79,.24,.43,-682,380))
    g.set(p.inputs['Normal'],g.bump(frost,.15,.00011,-650,46))
    g.set(p.inputs['Coat Weight'],.36)
    g.set(p.inputs['Coat Roughness'],.18)
    scatter = g.node('BsdfTranslucent',-238,-615,'乳白扩散板')
    g.set(scatter.inputs['Color'],m.diffuse_color)
    mix = g.node('MixShader',183,252,'反射和透射')
    g.set(mix.inputs[0],.56)
    g.set(mix.inputs[1],p.outputs[0])
    g.set(mix.inputs[2],scatter.outputs[0])
    out = next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    out.location = (442,252)
    g.set(out.inputs['Surface'],mix.outputs[0])
    lamp = b.mat('lib_cog_liner')
    emit = lamp.node_tree.nodes.get('Principled BSDF')
    emit.inputs['Emission Color'].default_value = lamp.diffuse_color
    emit.inputs['Emission Strength'].default_value = .119


def _cog_case(b,x,y,z,teeth):
    """Recessed diffuser, rolled inner lip, routed fascia and darker returns."""
    n = len(teeth)
    def circle(r):
        return [(r*cos(i*tau/n),r*sin(i*tau/n)) for i in range(n)]
    edge = list(_inset(teeth,.006))
    # Rows run from the opal face out to the teeth, then back to the rear.
    # The front plate and its joint follow the whole outline, even in the roots.
    rows = ((-.227,circle(.405),'lib_cog_opal'),
            (-.244,circle(.405),'lib_cog_edge'),
            (-.248,circle(.410),'lib_cog_trim'),
            (-.248,circle(.417),'lib_cog_trim'),
            (-.246,circle(.420),'lib_cog_trim'),
            (-.246,edge,'lib_cog_face'),
            (-.240,teeth,'lib_cog_face'),
            (-.225,teeth,'lib_cog_face'),
            (-.223,edge,'lib_cog_edge'),
            (-.221,teeth,'lib_cog_edge'),
            (.236,teeth,'lib_cog_edge'),
            (.242,edge,'lib_cog_edge'))
    verts,faces,mats = [],[tuple(range(n))],['lib_cog_opal']
    for j,(dy,path,mat) in enumerate(rows):
        verts.extend((x+u,y+dy,z+h) for u,h in path)
        if j:
            for i in range(n):
                a,c = j*n+i,j*n+(i+1)%n
                faces.append((a-n,a,c,c-n))
                mats.append(mat)
    faces.append(tuple(reversed(range(len(verts)-n,len(verts)))))
    mats.append('lib_cog_edge')
    b.mesh(verts,faces,mats[0])
    b.indices[-len(faces):] = [b.slots.setdefault(mat,len(b.slots)) for mat in mats]
    # A low-power, slightly smaller luminous backplate sits inside the case.
    # The setback and output are estimates, not measured lamp specifications.
    b.rod((x,y-.165,z),(x,y-.158,z),.383,'lib_cog_liner',n)


def _cog_plinth(b,x,y):
    """Low stepped bases and the two feet visible in Y30 at 00:11."""
    def board(width,depth,base,top,bevel,mat):
        # Chamfer the four corners and both edges of the projecting lip.
        # The lower arris makes a short overhang above the rubber strip.
        rows = []
        for z,d in ((base,bevel),(base+bevel,0),(top-bevel,0),(top,bevel)):
            a,c = width/2-d,depth/2-d
            k = .022-d*.586
            rows.append([(x+u,y+v,GROUND+z) for u,v in (
                (-a+k,-c),(a-k,-c),(a,-c+k),(a,c-k),
                (a-k,c),(-a+k,c),(-a,c-k),(-a,-c+k))])
        # Reverse the vertical path so the cut faces point outwards.
        _sweep(b,rows[::-1],mat,False)

    b.box((x,y,GROUND+.007),(1.06,.58,.014),'yb_rubber')
    board(1.112,.633,.014,.042,.004,'lib_cog_edge')
    b.box((x,y,GROUND+.046),(1.073,.591,.008),'lib_cog_trim')
    board(1.102,.625,.050,.079,.005,'lib_cog_edge')
    for s in (-1,1):
        # Each 52 mm pad fits the 58 mm flat cut from the tooth below.
        u = x+s*.1145
        b.box((u,y,GROUND+.09),(.134,.48,.022),'lib_cog_edge')
        b.box((u,y,GROUND+.1055),(.052,.437,.009),'yb_rubber')
        for t in (-1,1):
            b.cylinder((u,y+t*.268,GROUND+.0805),.018,.003,'lib_cog_trim',12)
            b.cylinder((u,y+t*.268,GROUND+.0845),.011,.005,'steel',6)


def _cogs(b):
    """Y30 at 00:11 shows four separate light boxes on low plinths."""
    if b.lod<2:
        _cog_finishes(b)
    for j,letter in enumerate('CDTU'):
        x,y,z = (j-1.5)*1.55+.82,1.24,GROUND+.69
        teeth = []
        for i in range(12):
            offsets = ((-.38,.48),(-.21,.60),(.21,.60),(.38,.48)) if b.lod==2 else (
                (-.5,.481),(-.35,.481),(-.305,.484),(-.28,.49),(-.22,.587),
                (-.209,.595),(-.18,.6),(.18,.6),(.209,.595),(.22,.587),
                (.28,.49),(.305,.484),(.35,.481))
            for offset,r in offsets:
                a = (i+offset+.5)*tau/12
                teeth.append((cos(a)*r,sin(a)*r))
        if b.lod==2:
            _raised(b,x,y-.226,z,teeth,.452,'lib_beech')
            b.rod((x,y-.241,z),(x,y-.226,z),.432,'lib_bronze',24)
            b.rod((x,y-.25,z),(x,y-.241,z),.406,'lib_halo',24)
            _initial(b,x,y,z,letter)
            b.box((x,y,GROUND+.057),(1.09,.61,.114),'lib_maple')
            continue
        # Cut the actual chord at the bearing plane. Clamping its end
        # vertices alone leaves only 14 mm of contact over each saddle.
        outline = []
        for (u,h),(v,k) in pairwise(teeth+[teeth[0]]):
            if h>=-.58:
                outline.append((u,h))
            if (h<-.58)!=(k<-.58):
                outline.append((u+(v-u)*(-.58-h)/(k-h),-.58))
        _cog_case(b,x,y,z,outline)
        _initial(b,x,y,z,letter)
        _cog_plinth(b,x,y)


def _plants(b):
    from yibin_library_hall import plants
    from yibin_library_foyer import planter_detail
    plants(b,GROUND)
    planter_detail(b,GROUND)


def _reception(b,labels):
    """Low white service desk, sightline into the room behind and partly open doors."""
    z = GROUND
    # Retain the two aisles on either side of the counter. The central
    # return has a glazed opening rather than an opaque, painted sign.
    wall = ((-WALL,-5.2,z,4.25),(5.2,WALL,z,4.25),
            (-3.45,-2.26,z,4.25),(2.26,3.45,z,4.25),
            (-2.26,2.26,z,1.49),(-2.26,2.26,3.02,4.25))
    rng = Random(585)
    for a,c,base,top in wall:
        _block(b,a,c,13.85,14.12,base,top,'yb_shadow')
        if b.lod<2:
            count = max(1,round((c-a)/1.42))
            for i in range(count):
                x = a+(i+.5)*(c-a)/count
                for j in range(5):
                    low,high = max(base,z+j*.808),min(top,z+(j+1)*.808)
                    if high>low+.01:
                        b.box((x,13.826,(low+high)/2),((c-a)/count-.006,.048,high-low-.005),
                              rng.choice(('lib_taupe','lib_taupe','lib_fawn')))
    b.face([(-2.26,14.,1.49),(2.26,14.,1.49),(2.26,14.,3.02),(-2.26,14.,3.02)],
           'glass_room0_library' if b.lod==2 else 'room_lobby_door_library')
    for x in (-2.25,-1.14,1.14,2.25):
        b.box((x,13.951,2.255),(.047,.103,1.53),'silver')
    for h in (1.493,3.013):
        b.box((0,13.948,h),(4.53,.137,.047),'silver')
    for s in (-1,1):
        x = s*4.325
        b.box((x,13.98,3.682),(1.75,.26,1.136),'lib_taupe')
        b.box((x+s*.43,13.963,z+1.444),(.847,.074,2.888),'lib_inlay')
        if b.lod<2:
            for side in (-1,1):
                b.box((x+side*.838,13.964,1.657),(.076,.345,2.898),'yb_stacks')
            b.box((x,13.96,3.075),(1.74,.339,.078),'yb_stacks')
            b.box((x+s*.09,13.868,z+1.029),(.031,.163,.304),'silver')
            b.box((s*12.49,13.779,z+.062),(14.58,.045,.124),'yb_edge')
    _block(b,-2.94,2.94,11.69,12.33,z,z+.136,'yb_edge')
    _block(b,-3.,3.,11.66,12.36,z+.136,z+1.08,'yb_marble')
    _block(b,-3.07,3.07,11.58,12.42,z+1.08,z+1.15,'lib_pearl')
    # Separate a small desktop identifier from the borrowed-light window.
    b.box((1.52,11.852,z+1.242),(.48,.05,.184),'lib_blue')
    labels.append(('咨询处',1.52,11.824,z+1.242,.088,'white'))
    b.box((-1.85,12.13,z+1.24),(.078,.114,.179),'steel')
    b.box((-1.85,12.11,z+1.477),(.549,.054,.342),'yb_rubber',-.22)
    if b.lod==2:
        return
    b.box((-1.85,12.115,z+1.166),(.304,.218,.032),'yb_frame')
    b.box((-1.85,12.144,z+1.477),(.524,.008,.319),'yb_screen',-.22)
    _block(b,-2.997,2.997,11.642,11.66,z+1.029,z+1.05,'yb_fins')
    for x in (-1.79,-.59,.59,1.79):
        b.box((x,11.658,z+.583),(.005,.005,.891),'yb_edge')
    for i in range(3):
        b.box((-.85+.019*i,12.08,z+1.156+.013*i),(.19,.278,.012),
              ('yb_book3','white','yb_pale')[i],.131-i*.06)
    # Leaves and slim frames of the cupboards visible through the return.
    for x in (-3.11,3.11):
        b.box((x,16.04,z+1.122),(1.27,.461,2.244),'lib_beech')
        b.box((x,15.799,z+1.122),(.013,.029,2.239),'yb_stacks')
        b.box((x,15.75,z+1.116),(.177,.091,.027),'steel')


def _display_rail(b):
    """The two long photograph rails and their wood trestles in Y30, 00:11."""
    from lookdev import Graph
    # Small print emulation uses the sky, tree and roof tones of the panels.
    # No source frame or third-party imagery is embedded in the geometry.
    m = b.define('lib_print','#686f76',.27)
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if not bsdf.inputs['Base Color'].is_linked:
        g = Graph(m.node_tree)
        xyz = g.node('TexCoord',-1780,293,'展板局部坐标').outputs['Object']
        z = g.node('SeparateXYZ',-1550,631)
        g.set(z.inputs[0],xyz)
        shaped = g.vec('MULTIPLY',xyz,(.93,1.,2.36),-1520,120)
        grain = g.noise(shaped,13.2,3.5,-1170,4,'远景明暗')
        silhouette = g.noise(xyz,5.4,2.6,-1170,320,'天际线')
        sky = g.remap(g.op('ADD',z.outputs['Z'],silhouette,-940,511),2.43,2.47,0.,1.,-692,510)
        field = g.mix((.078,.11,.072,1.),(.649,.586,.482,1.),
                      g.remap(grain,.33,.71,.0,1.,-904,-42),-645,40)
        tone = g.mix(field,(.357,.559,.744,1.),sky,-401,311)
        g.set(bsdf.inputs['Base Color'],tone)
        g.set(bsdf.inputs['Coat Weight'],.23)
    for s in (-1,1):
        x = 10.11*s
        b.box((x,13.46,2.245),(7.48,.049,.035),'yb_edge')
        for j in range(8):
            u = x+(j-3.5)*.914
            b.box((u,13.439,1.963),(.898,.042,.554),'yb_frame')
            b.box((u,13.414,1.969),(.868,.01,.495),'lib_print')
        for u in (x-3.71,x+3.71):
            b.box((u,13.47,1.299),(.051,.076,2.178),'lib_maple')
            for sign in (-1,1):
                b.rod((u+sign*.184,13.47,GROUND+.02),(u,13.47,.98),.031,'lib_inlay',6)
            b.box((u,13.47,GROUND+.026),(.442,.223,.052),'yb_stacks')


def _entrance(b,labels):
    z = GROUND
    for x in (.72,2.24,3.76,5.28):
        b.box((x,-17.63,z+.454),(.32,1.58,.908),'silver')
        b.box((x,-17.63,z+.928),(.34,1.61,.046),'steel')
        b.box((x,-18.04,z+1.15),(.073,.075,.405),'yb_frame')
        b.box((x,-18.04,z+1.412),(.248,.119,.397),'yb_rubber')
        b.box((x,-18.105,z+1.428),(.201,.015,.30),'yb_screen')
        b.cylinder((x,-18.22,z+.959),.104,.018,'yb_rubber',12)
        if b.lod<2:
            for sign in (-1,1):
                b.rod((x+sign*.061,-18.245,z+.971),(x,-18.18,z+.971),.012,'yb_diode',5)
            b.box((x,-18.425,z+.79),(.177,.023,.067),'yb_diode')
    _reception(b,labels)
    # Self-service terminals with a recessed scanning shelf and card reader.
    for x in (10.43,11.53,12.63):
        b.box((x,-14.72,z+.432),(.84,.658,.864),'lib_pearl')
        b.box((x,-14.74,z+.89),(.82,.69,.058),'yb_rubber')
        b.box((x,-14.55,z+1.111),(.21,.138,.406),'yb_frame')
        b.box((x,-14.602,z+1.404),(.72,.111,.4),'yb_rubber')
        b.box((x-.045,-14.662,z+1.404),(.555,.013,.338),'yb_screen')
        b.box((x+.291,-14.662,z+1.404),(.054,.012,.12),'yb_diode')
    if b.lod<2:
        _plants(b)
        for i in range(12):
            for j in range(4):
                x,h = -8.54-.56*i,z+.29+.515*j
                b.box((x,-14.631,h),(.548,.495,.503),'lib_ash')
                b.box((x+.199,-14.891,h),(.078,.03,.16),'yb_rubber')
        _display_rail(b)
        from yibin_atrium_detail import hall_items
        hall_items(b,z)


def _lounge(b):
    # Window groups with low open bookcases, exposed timber slats and fabric.
    z = GROUND
    for y in (-7.45,1.87,18.37):
        x = 21.35
        for k in (-1,1):
            v = y+k*1.36
            b.box((x,v,z+.298),(2.37,.805,.095),'lib_maple')
            b.box((x,v,z+.432),(2.32,.758,.181),'lib_fabric')
            b.box((x,v+k*.35,z+.717),(2.31,.159,.44),'lib_fabric')
            b.box((x,v+k*.466,z+.941),(2.42,.094,.098),'lib_maple')
            for sign in (-1,1):
                u = x+1.167*sign
                for j in (-1,1):
                    b.box((u,v+j*.325,z+.321),(.081,.081,.642),'lib_maple')
                b.box((u,v,z+.66),(.095,.83,.086),'lib_maple')
            if b.lod<2:
                for i in range(7):
                    b.box((x+(i-3)*.382,v+k*.463,z+.621),(.077,.071,.59),'lib_maple')
        b.box((x,y,z+.468),(1.48,.78,.064),'lib_maple')
        for s in (-1,1):
            b.box((x+s*.64,y,z+.217),(.053,.709,.434),'yb_stacks')
        for j in range(4):
            b.box((18.74,y,z+.083+j*.32),(.425,3.5,.041),'yb_stacks')
        for i in range(5):
            b.box((18.74,y+(i-2)*.865,z+.543),(.414,.052,1.087),'yb_stacks')
            if i<4 and b.lod<2:
                for j in range(3):
                    b.box((18.74,y+(i-1.58)*.865,z+.205+j*.32),(.314,.54,.207),
                          ('yb_wall','yb_book1','yb_book2','lib_pearl')[i])


def _exhibition(b,z,ceiling):
    from yibin_books import exhibition
    exhibition(b,z,ceiling)


def _stacks(b,floors,roof,labels):
    for i,z in enumerate(floors[1:],2):
        top = floors[i]-.89 if i<len(floors) else roof
        for x in (-14.85,14.85):
            for y in (-11.,11.):
                b.box((x,y,(z+top)/2),(.58,.58,top-z),'yb_marble')
        b.box((13.,-11.12,z+1.52),(1.07,.28,3.04),'yb_marble')
        b.box((13.,-11.289,z+1.94),(.84,.061,.543),'lib_blue')
        labels.append((f'{i}F',13.,-11.325,z+1.94,.30,'white'))
        for y in (-16.2,16.2):
            for x in (-11.,-4.,4.,11.):
                b.box((x,y,top-.051),(2.44,.255,.099),'lib_line')
        if b.lod==2:
            continue
        for y in (-16.2,16.2):
            for x in (-11.,-4.,4.,11.):
                b.box((x,y,z+.745),(4.17,1.05,.067),'lib_maple')
                for sign in (-1,1):
                    b.box((x+sign*1.87,y,z+.36),(.052,.985,.72),'yb_frame')
                # build_library_upper_stacks supplies two rows of detailed
                # chairs at LOD 0. Only the film mesh needs the simpler set.
                if not b.lod:
                    continue
                for j in range(4):
                    u = x+(j-1.5)*.96
                    b.box((u,y-.931,z+.44),(.47,.473,.076),'lib_ash')
                    b.box((u,y-1.148,z+.68),(.47,.053,.449),'lib_ash')
                    for sign in (-1,1):
                        b.box((u+.192*sign,y-.932,z+.208),(.053,.427,.417),'lib_maple')
        for y in range(-9,10,3):
            x = -15.65
            for s in (-1,1):
                b.box((x+s*2.64,y,z+1.18),(.083,.627,2.36),'lib_maple')
                b.box((x+s*2.65,y-.269,z+1.187),(.098,.096,2.374),'yb_frame')
            for j in range(7):
                b.box((x,y,z+.07+j*.38),(5.32,.579,.053),'steel')
                if j<6:
                    from yibin_books import row
                    row(b,x,y,z+.0965+j*.38,i*1100+int(y)*7+j)


def build(b,w,d,h):
    """Append to the existing kit so rebuilding a Web facade never leaves twins."""
    _palette(b)
    floors = levels(h)
    roof = h-1.09
    _hall(b,w,d,floors,roof)
    for i,z in enumerate(floors[1:],2):
        _gallery(b,i,z)
    _stair(b,*floors[:2])
    _returns(b,floors,roof)
    labels = []
    _directory(b,labels)
    _cogs(b)
    _entrance(b,labels)
    _lounge(b)
    _exhibition(b,floors[1],floors[2]-.89)
    _stacks(b,floors,roof,labels)
    import yibin_interiors_ext as interiors_ext
    interiors_ext.build_library_upper_stacks(b,w,d,floors,roof_soffit=roof)
    _lettering(b,labels)
