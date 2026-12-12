"""Walkable Yibin library, in the local frame of yibin_landmarks.

The 2024 entrance video shows the lower stair and the storey index. The
2021 upward view leaves the upper rings uninterrupted. The return stair in
the outer aisle is a layout assumption. See docs/yibin/atrium.md.
"""
from itertools import pairwise
from math import ceil, cos, sin, tau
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


def _sweep(b, sections, mat, loop=True):
    """Stitch matching radial cross sections, sharing vertices at each bend."""
    n = len(sections[0])
    count = len(sections)
    faces = []
    for i in range(count if loop else count-1):
        a,c = i*n, (i+1)%count*n
        for j in range(n):
            k = (j+1)%n
            faces.append((a+j,c+j,c+k,a+k))
    if not loop:
        faces.extend((tuple(range(n)),tuple(reversed(range(n*(count-1),n*count)))))
    b.mesh([v for row in sections for v in row],faces,mat)


def _ring(b, r, outer, low, top, mat, n, gap=None):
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
    _sweep(b,sections,mat,gap is None)


def skylight(b,w,d,h):
    """Pierced slab, open drum, shallow dome and two densities of rafters."""
    r = skylight_radius(w,d)
    n = 40 if b.lod<2 else 24
    _ring(b,r-.19,(w/2-.17,d/2-.17),h-1.09,h-.79,'yb_shadow',n)
    _ring(b,r-.19,RADIUS+.16,h-1.22,h-1.09,'yb_ivory',n)
    _ring(b,r-.19,r+.37,h-.79,h+.03,'yb_sand',n)
    _ring(b,r-.21,r+.23,h+.03,h+.15,'yb_frame',n)
    if b.lod<2:
        from yibin_lobby import _glazing
        _glazing(b,'yb_glasscap',h)
        glass = 'yb_glasscap'
    else:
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
            if b.lod<2:
                if j or i%4==0:
                    b.rod(point(i,j),point(i,j+1),.067,'silver',6)
                if j:
                    b.rod(point(i,j),point(i+1,j),.051,'steel',6)
        if b.lod==2 and i%2==0:
            b.rod(point(i,0),point(i,3),.065,'silver',4)
            b.rod(point(i,3),point(i,5),.065,'silver',4)
        if i%2==0:
            a = tau*i/n
            b.box(_polar(a,r-.186,h-.39),(.063,.72,.237),'yb_frame',a)
    b.cylinder((0,0,h+.16+rise),.36,.15,'silver',12)


def _palette(b):
    emission = {'lib_halo':.61,'lib_line':2.75,'lib_cove':.64}
    for name,colour,rough in (
        ('lib_honey','#edbd70',.46), ('lib_maple','#c8935e',.43),
        ('lib_ash','#dcb78d',.42), ('lib_pearl','#f4efdf',.29),
        ('lib_fabric','#414f55',.8), ('lib_blue','#103779',.4),
        ('lib_halo','#fff6e8',.37), ('lib_line','#fff4d9',.28),
        ('lib_cove','#ffd7ab',.38), ('lib_bronze','#997046',.29),
    ):
        m = b.define(name,colour,rough)
        if name in emission:
            p = m.node_tree.nodes.get('Principled BSDF')
            p.inputs['Emission Color'].default_value = m.diffuse_color
            p.inputs['Emission Strength'].default_value = emission[name]
    for name,colour,rough in (('lib_grey','#949497',.186),
                              ('lib_white','#eceef0',.17),
                              ('lib_step','#888382',.27),
                              ('lib_taupe','#b4a693',.29),
                              ('lib_fawn','#b9ad9d',.28)):
        if b.lod<2:
            from yibin_lobby import _mineral
            _mineral(b,name,colour,rough,aisle_y=0)
        else:
            b.define(name,colour,rough)
    if b.lod<2:
        from yibin_lobby import _glazing
        _glazing(b,'room_lobby_door_library',GROUND)


def _hall(b,w,d,floors,roof):
    """Finish the entrance approach and the ground-floor curtain wall returns."""
    g,z = floors[:2]
    # A polished field with white square inlays. Structural stone beneath the
    # 4 mm joints remains visible at grazing angles.
    x1,y1 = w/2-.57,d/2-.57
    y0 = -d/2+1.11
    for a,c,p,q in ((-WALL,x1,y0,-RADIUS),(-WALL,x1,RADIUS,y1),
                    (-WALL,-RADIUS,-RADIUS,RADIUS),(RADIUS,x1,-RADIUS,RADIUS)):
        _block(b,a,c,p,q,.19,g,'lib_grey')
    rng = Random(1105)
    for i in range(-13,13):
        for j in range(-13,13):
            white = rng.random() < (.33 if abs(i)+abs(j)<15 else .16)
            x,y = i*.8,j*.8
            mat = 'lib_white' if white else 'lib_grey'
            if b.lod==2:
                b.face([(x,y,g),(x+.8,y,g),(x+.8,y+.8,g),(x,y+.8,g)],mat)
            else:
                _block(b,x+.002,x+.798,y+.002,y+.798,.19,g,mat)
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
    for x in (-14.4,14.4):
        for y in (-8.,8.):
            b.box((x,y,(g+z-.89)/2),(.77,.77,z-.89-g),'yb_strata')
    for y in (-22.,-11.,0.,11.,22.):
        b.box((23.5,y,(g+z-.89)/2),(.69,.69,z-.89-g),'yb_marble')
    if b.lod<2:
        for x in (-13.,-6.,0.,6.,13.,21.):
            for y in (-25.,-20.,-16.,15.,19.,24.):
                b.box((x,y,z-.92),(2.45,.096,.061),'lib_line')


def _gallery(b,level,z):
    n = (160,80,40)[b.lod]
    gap = tuple(i*n//160 for i in EXIT) if level==2 else None
    # The structural beam also forms the dark reveal beneath the honey fascia.
    _ring(b,RADIUS,(RIM,RIM),z-.89,z,'lib_grey',n)
    _ring(b,RADIUS-.04,RADIUS+.11,z-.755,z+.98,'lib_honey',n,gap)
    if gap:
        # Retain the fascia under the open landing, below walking level.
        _ring(b,RADIUS-.04,RADIUS+.11,z-.755,z-.003,'lib_honey',n,
              (gap[1],gap[0]+n))
    if b.lod<2:
        _ring(b,RADIUS+.004,RADIUS+.068,z+1.06,z+1.12,'silver',n,gap)
        # The upward view has a narrow reveal beneath the warm panels.
        _ring(b,RADIUS+.128,RADIUS+.206,z-.898,z-.89,'lib_cove',n)
        for i in range(40):
            if gap and EXIT[0]<4*i<EXIT[1]:
                continue
            b.cylinder(_polar(tau*i/40,RADIUS+.034,z+1.021),.019,.108,'silver',6)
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
        _block(b,a,c,p,q,z-.89,z,'lib_grey')
    if level==2 and b.lod<2:
        for i in range(-2,3):
            for j in range(4):
                b.cylinder((i*1.11,10.89+j*.83,z-.902),.052,.026,'lib_line',8)
        for s in (-1,1):
            b.box((s*10.46,13.4,z-.905),(10.035,.061,.031),'lib_cove')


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
        if up:
            b.face([_polar(a,r,z),_polar(a,r,h),_polar(a,t,h),_polar(a,t,z)],'lib_step')
        outer = t if i<38 else RADIUS
        b.face([_polar(a,r,h),_polar(c,r,h),_polar(c,outer,h),_polar(a,outer,h)],'lib_step')
        b.face([_polar(a,outer,z-.27),_polar(c,outer,h-.27),
                _polar(c,r,h-.27),_polar(a,r,z-.27)],'yb_marble')
        if b.lod<2 and up:
            b.rod(_polar(a,r+.12,h),_polar(a,t-.12,h),.013,'silver',5)
    # The upper landing exits sideways. Continue the inner cheek around the
    # head of the stair while leaving the outer side open to the gallery.
    for edge,route in ((r,path),(t-.12,path[:39])):
        _sweep(b,[(_polar(a,edge,z-.28),_polar(a,edge+.12,z-.28),
                   _polar(a,edge+.12,z+1.),_polar(a,edge,z+1.))
                  for a,z in reversed(route)],'lib_honey',False)
        if b.lod<2:
            radius = edge+.185 if edge==r else edge-.065
            for i,((a,z),(c,h)) in enumerate(pairwise(route)):
                b.rod(_polar(a,radius,z+.884),_polar(c,radius,h+.884),.044,'yb_brown',7)
                if i%4==0:
                    b.rod(_polar(a,radius,z+.884),_polar(a,edge+.06,z+.85),.017,'steel',5)
    b.box(_polar(lo*PITCH,(r+RADIUS)/2,z1+.36),(RADIUS-r,.125,1.28),'lib_honey',lo*PITCH)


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


def _cogs(b,labels):
    # The four individually mounted, backlit cogwheels face the entrance.
    for j,letter in enumerate('CDTU'):
        x,y,z = (j-1.5)*1.55+.82,1.24,GROUND+.69
        teeth = []
        for i in range(12):
            for offset,r in ((-.38,.48),(-.21,.60),(.21,.60),(.38,.48)):
                a = (i+offset)*tau/12
                teeth.append((x+cos(a)*r,z+sin(a)*r))
        n = len(teeth)
        verts = [(u,y+v,h) for v in (-.226,.226) for u,h in teeth]
        faces = [tuple(range(n)),tuple(reversed(range(n,n*2)))]
        faces.extend((i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n))
        b.mesh(verts,faces,'lib_ash')
        n = 40 if b.lod<2 else 20
        b.rod((x,y-.238,z),(x,y-.226,z),.433,'lib_bronze',n)
        b.rod((x,y-.249,z),(x,y-.238,z),.408,'lib_pearl',n)
        b.box((x,y,GROUND+.057),(1.09,.61,.114),'lib_maple')
        labels.append((letter,x,y-.253,z,.69,'lib_halo'))


def _plants(b):
    rng = Random(105)
    for x,y in ((-5.76,12.85),(5.76,12.85),(-4.91,-13.11),(6.79,-13.11)):
        b.cylinder((x,y,GROUND+.25),.134,.50,'white',16,.217)
        b.cylinder((x,y,GROUND+.503),.195,.013,'soil',16)
        for j in range(4):
            u,v = x+rng.uniform(-.13,.13),y+rng.uniform(-.13,.13)
            top = GROUND+rng.uniform(1.24,1.86)
            b.rod((x,y,GROUND+.50),(u,v,top),.014,'yb_stacks',5,.005)
            for k in range(12):
                a = k*2.4+j
                h = top-k*.039
                length = rng.uniform(.19,.37)
                dx,dy = cos(a)*length,sin(a)*length
                w = rng.uniform(.13,.27)
                b.face([(u,v,h),(u+dx*.63+dy*w,v+dy*.63-dx*w,h+.064),
                        (u+dx,v+dy,h-.138),(u+dx*.63-dy*w,v+dy*.63+dx*w,h+.064)],
                       rng.choice(('yb_hardy','yb_olive','yb_hedge')))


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
    # Counter and returns. Access from both sides leads to the rear windows.
    for a,c in ((-WALL,-5.2),(-3.45,3.45),(5.2,WALL)):
        _block(b,a,c,13.85,14.12,z,4.25,'yb_shadow')
        if b.lod<2:
            n = round((c-a)/1.42)
            for i in range(n):
                x = a+(i+.5)*(c-a)/n
                for j in range(5):
                    b.box((x,13.826,z+.403+j*.807),((c-a)/n-.007,.048,.801),
                          ('lib_taupe','lib_taupe','lib_fawn')[(i+j*7)%3])
    for x in (-4.325,4.325):
        b.box((x,13.98,3.72),(1.75,.26,1.21),'yb_strata')
        b.box((x+.67,13.96,1.65),(.41,.31,2.89),'lib_maple')
    _block(b,-3.,3.,11.66,12.36,z,z+1.08,'yb_marble')
    _block(b,-3.07,3.07,11.58,12.42,z+1.08,z+1.15,'lib_pearl')
    _block(b,-2.9,2.9,13.68,13.80,z+1.32,z+2.89,'yb_edge')
    _block(b,-2.84,2.84,13.655,13.68,z+1.38,z+2.83,'yb_fins')
    labels.append(('咨询处',0,13.647,z+2.07,.36,'lib_pearl'))
    _block(b,-3.,3.,11.64,11.66,z+.03,z+.16,'yb_edge')
    for x in (-2.,2.):
        b.box((x,12.,z+1.23),(.107,.136,.21),'steel')
        b.box((x,12.,z+1.44),(.546,.067,.33),'yb_frame')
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
        for sign in (-1,1):
            x = 10.11*sign
            b.box((x,13.48,1.97),(7.52,.092,.69),'yb_frame')
            for i in range(8):
                b.box((x+(i-3.5)*.92,13.41,1.97),(.86,.061,.58),
                      ('yb_book3','yb_wall','yb_pale','yb_book2')[i%4])
            for u in (-3.71,3.71):
                b.box((x+u,13.47,1.02),(.041,.117,1.627),'lib_maple')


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
    """Curved, face-out book displays either side of the second-floor door."""
    rng = Random(1650)
    for first in (4,19):
        last = first+13
        gap = (last,first+72)
        _ring(b,13.7,13.76,z,z+3.48,'yb_stacks',72,gap)
        if b.lod<2:
            # Conceal the source behind a downstand, just in front of the books.
            _ring(b,12.89,13.21,ceiling-.026,ceiling,'lib_line',72,gap)
            _ring(b,12.81,12.89,ceiling-.227,ceiling,'yb_ivory',72,gap)
        for j in range(9 if b.lod<2 else 5):
            lo = z+.049+j*(.424 if b.lod<2 else .848)
            _ring(b,13.31,13.7,lo,lo+.031,'lib_maple',72,gap)
        for i in range(first,last+1):
            a = tau*i/72
            b.box(_polar(a,13.5,z+1.746),(.40,.044,3.49),'lib_maple',a)
            if i==last or b.lod==2:
                continue
            for j in range(8):
                for k in range(3):
                    if rng.random()<.14:
                        continue
                    angle = a+tau/72*(k+rng.uniform(.38,.62))/3
                    height = rng.uniform(.222,.317)
                    mat = rng.choice(('lib_pearl','lib_pearl','white','yb_book1','yb_book3','yb_pale'))
                    width = rng.uniform(.163,.224)
                    base = z+.08+j*.424
                    b.box(_polar(angle,13.413,base+height/2),(.064,width,height),mat,angle)
                    if b.lod==0:
                        # The lower print band and page block distinguish book
                        # fronts, spines and the cut edges from a distance.
                        ink = 'lib_pearl' if mat in ('yb_book1','yb_book3') else 'yb_book3'
                        b.box(_polar(angle,13.379,base+height*.76),(.004,width*.72,.021),ink,angle)
                        b.box(_polar(angle,13.413,base+height),(.056,width-.012,.003),'white',angle)
    b.box((0,13.51,z+1.765),(2.37,.312,3.53),'yb_marble')
    b.box((0,13.336,z+1.236),(1.31,.063,2.472),'lib_maple')
    b.box((.51,13.266,z+1.128),(.167,.134,.056),'silver')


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
                    for k in range(5):
                        b.box((x+(k-2)*1.03,y,z+.226+j*.38),(.968,.416,.256),
                              ('yb_wall','yb_book1','yb_pale','yb_book3','lib_pearl')[(k+j*i)%5])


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
    _cogs(b,labels)
    _entrance(b,labels)
    _lounge(b)
    _exhibition(b,floors[1],floors[2]-.89)
    _stacks(b,floors,roof,labels)
    _lettering(b,labels)
