"""Phase II dining aisle. Local metres, +Y points to the stalls.

Douyin 7376246896517483839 at 01:00.8–01:03.5 and 01:07.5–01:12.5
shows the slats, dark framed hatches, angled screens, orange chairs and
red mat. Bay spacing, joinery, payment hardware, dishware and finishes
are estimates. The screens reuse the project's illustrated dining atlas.
"""
from math import cos, pi, sin, tau
from random import Random

FRAME = 'ybi_menu_board'
SEAL = 'ybi_s05_noslip'
INOX = 'ybi_s05_inox'
ABS = 'ybi_s05_abs'
GUARD = 'ybi_s05_guard'
EDGE = 'ybi_s05_polished_edge'
STONE = 'ybi_s05_quartz'
WHITE = 'ybi_s05_white'
TUBE = 'ybi_s05_tube'
OAK = 'ybi_s05_honey'
GLOW = 'ybi_s05_strip'
PLATES = 'ybi_s05_menu'
LCD = 'ybi_s05_lcd'
SILL = .954
LOW = 1.30
HEAD = 2.32


def _finish(mat, key, rough, scale, height):
    """Metre-scale wiping, variation between parts and fine local texture."""
    if mat.get('fitout_finish'):
        return
    from lookdev import Graph
    mat['fitout_finish'] = True
    g = Graph(mat.node_tree)
    p = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    xyz = g.node('TexCoord', -1680, 200, '局部米制坐标').outputs['Object']
    island = g.node('NewGeometry', -1690, 655).outputs['Random Per Island']
    wire = g.vec('MULTIPLY', xyz, scale, -1450, 235)
    grain = g.noise(wire, 1., 2.4, -1200, 270, '表面细纹')
    wipe = g.noise(xyz, 8., 2.5, -1200, -87, '磨光与清洁痕迹')
    marks = g.mix(grain, wipe, .65, -937, -50)
    lo, hi = (.91, 1.055) if key == OAK else (.97, 1.024)
    shift = g.remap(island, 0., 1., lo, hi, -955, 627, '单件色差')
    if key == STONE:
        pigment = g.remap(grain, .545, .72, 1., .56, -936, 302, '石英砂')
    elif key == OAK:
        pigment = g.remap(grain, .25, .73, .72, 1.12, -936, 302, '贴面纹理')
    else:
        pigment = g.remap(marks, .26, .74, .965, 1.023, -680, -68)
    tone = g.op('MULTIPLY', shift, pigment, -446, 484)
    g.set(p.inputs['Base Color'], g.mix(mat.diffuse_color, tone, 1., -205, 425, 'MULTIPLY'))
    g.set(p.inputs['Roughness'], g.remap(marks, .265, .741, *rough, -444, 130, '抛光变化'))
    g.set(p.inputs['Normal'], g.bump(grain, .17, height, -208, -202))
    if key not in (INOX, TUBE, 'ybi_s05_mat'):
        p.inputs['Coat Weight'].default_value = .175
        p.inputs['Coat Roughness'].default_value = rough[0]


def _glass(mat):
    """Polished ten millimetre sheets. Keep shadows transmissive in Cycles."""
    if mat.get('fitout_finish'):
        return
    from lookdev import Graph
    mat['fitout_finish'] = True
    g = Graph(mat.node_tree)
    p = next(n for n in g.tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Transmission Weight'].default_value = 1.
    p.inputs['IOR'].default_value = 1.51
    xyz = g.node('TexCoord', -1415, -30, '钢化玻璃').outputs['Object']
    drag = g.vec('MULTIPLY', xyz, (3.7, 1., 32.), -1193, 112)
    marks = g.noise(drag, 1.1, 2., -936, 240, '刮水器擦痕')
    g.set(p.inputs['Roughness'], g.remap(marks, .41, .69, .017, .084, -647, 250))
    wave = g.noise(xyz, 1.35, 2., -935, -218, '钢化微起伏')
    g.set(p.inputs['Normal'], g.bump(wave, .19, .00125, -451, -88))
    ray = g.node('LightPath', 12, 626)
    through = g.node('BsdfTransparent', 384, -33, '穿过窗片的照度')
    through.inputs[0].default_value = (.925, .96, .951, 1.)
    blend = g.node('MixShader', 610, 373)
    g.set(blend.inputs[0], ray.outputs['Is Shadow Ray'])
    g.set(blend.inputs[1], p.outputs[0])
    g.set(blend.inputs[2], through.outputs[0])
    out = next(n for n in g.tree.nodes if n.type == 'OUTPUT_MATERIAL')
    out.location = (881, 373)
    g.set(out.inputs[0], blend.outputs[0])


def _display(b, name, path, tint, power):
    import bpy
    mat = b.define(name, tint, .115 if name == LCD else .161)
    if mat.get('s05_atlas'):
        return
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    if not tex.image.packed_file:
        tex.image.pack()
    tex.label = '程序绘制示意图'
    tex.location = (-635, 270)
    for label in ('Base Color', 'Emission Color'):
        mat.node_tree.links.new(tex.outputs['Color'], p.inputs[label])
    p.inputs['Emission Strength'].default_value = power
    p.inputs['Coat Weight'].default_value = .44
    p.inputs['Coat Roughness'].default_value = .086
    mat['s05_atlas'] = True


def finishes(b):
    import yibin_counter as atlas
    finishes = {
        TUBE: ('#bfc3c3', .285, .68),
        'ybi_s05_seat': ('#df5e23', .31, .006),
        'ybi_s05_seat_warm': ('#da6628', .35, .0),
        WHITE: ('#edece4', .32, .016),
        'ybi_s05_column': ('#e8e7df', .56, 0.),
        'ybi_s05_channel': ('#b3b1ad', .36, .30),
        'ybi_s05_mat': ('#b33f29', .82, .0),
        SEAL: ('#363333', .75, .0),
        'ybi_s05_cardinal': ('#aa1e23', .32, .03),
        'ybi_s05_ceramic': ('#ede7da', .139, .018),
        OAK: ('#d7ae7c', .39, .025),
    }
    if b.lod < 2:
        finishes.update({
            STONE: ('#eae6da', .205, .01),
            ABS: ('#36373a', .278, .075),
            INOX: ('#c5c6c4', .225, .85),
            GUARD: ('#f8fffc', .03, .0),
            EDGE: ('#457e75', .16, .16),
        })
    mats = {name:b.define(name, *values) for name, values in finishes.items()}
    light = b.define(GLOW, '#fbfcff', .32)
    floor = b.define('ybi_floor_tile_s05', '#ded8c9', .171, .0)
    if not getattr(light, 'node_tree', None):
        return
    _display(b, PLATES, atlas.ATLAS, '#f2c497', .605)
    _display(b, LCD, atlas.ATLAS, '#407fba', 1.04)
    _display(b, 'ybi_s05_wayfinding', atlas.ATLAS.with_name('s05-stalls.png'), '#f5e9cb', .94)
    p = next(n for n in light.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value = (.988, .992, 1., 1.)
    p.inputs['Emission Strength'].default_value = 5.45
    if b.lod == 2:
        return
    _glass(mats[GUARD])
    for name, rough, scale, height in (
            (INOX, (.145,.32), (8,1020,1020), .000019),
            (ABS, (.202,.307), (461,461,461), .000067),
            (TUBE, (.182,.332), (861,861,11), .000015),
            (STONE, (.123,.284), (382,382,382), .000042),
            (OAK, (.235,.405), (3,85,108), .000104),
            (WHITE, (.215,.361), (321,321,321), .000051),
            ('ybi_s05_seat', (.209,.418), (367,367,367), .000083),
            ('ybi_s05_seat_warm', (.226,.435), (367,367,367), .000083),
            ('ybi_s05_mat', (.69,.885), (38,412,8), .0016)):
        _finish(mats[name], name, rough, scale, height)
    if floor.get('slabs'):
        return
    from lookdev import Graph
    g = Graph(floor.node_tree)
    p = next(n for n in floor.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    point = g.node('TexCoord', -1850, 210, '楼内连续地砖').outputs['Object']
    uv = g.vec('SCALE', point, 1.25, -1650, 280)
    chain = g.node('SeparateXYZ', -1380, 280)
    g.set(chain.inputs[0], uv)
    edges = []
    for i, y in enumerate((480, 320)):
        part = g.op('FRACT', chain.outputs[i], 0, -1180, y)
        edges.append(g.op('MINIMUM', part, g.op('SUBTRACT',1,part,-976,y-45),-765,y))
    dist = g.op('MINIMUM', *edges, -554, 363)
    grout = g.remap(dist,.0013,.0032,.47,1.,-335,348,'灰米色嵌缝')
    grain = g.noise(point,1.37,5,-1180,-28,'云石面')
    veins = g.remap(grain,.25,.71,.84,1.09,-765,-35)
    value = g.op('MULTIPLY',veins,grout,-77,355)
    # Contact darkening is traced against the legs themselves, so moving a
    # chair or changing LOD never leaves a painted mark on an empty tile.
    ao = g.node('AmbientOcclusion', -532, 805, '脚垫接缝遮蔽')
    ao.samples = 4
    ao.only_local = True
    ao.inputs['Distance'].default_value = .088
    contact = g.op('POWER', ao.outputs['AO'], 1.65, -270, 808)
    tone = g.op('MULTIPLY', value, contact, -25, 706)
    g.set(p.inputs['Base Color'], g.mix(floor.diffuse_color,tone,1.,127,372,'MULTIPLY'))
    g.set(p.inputs['Roughness'],g.remap(grain,.26,.73,.096,.18,-298,-137))
    g.set(p.inputs['Normal'],g.bump(grout,.205,.00074,102,62))
    p.inputs['Coat Weight'].default_value=.27
    p.inputs['Coat Roughness'].default_value=.098
    p.location=(380,390)
    next(n for n in floor.node_tree.nodes if n.type=='OUTPUT_MATERIAL').location=(704,392)
    floor['slabs'] = True


def _rounded(w, h, mid_z, r, n):
    for j, (sx, sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(n+1):
            a = (j + k/n)*pi*.5
            yield sx*(w*.5-r)+r*cos(a), mid_z+sy*(h*.5-r)+r*sin(a)


def _loft(b, loops, materials, lid=None):
    """Join counterclockwise rings and seal both ends. Keep one shared edge
    at each material break, including the inset of the terminal's screen.
    """
    n = len(loops[0])
    points = [p for ring in loops for p in ring]
    faces = [tuple(reversed(range(n)))]
    for j in range(len(loops)-1):
        for i in range(n):
            a = j*n+i
            d = j*n+(i+1)%n
            faces.append((a, d, d+n, a+n))
    faces.append(tuple(range(len(points)-n, len(points))))
    start = len(b.f)
    b.mesh(points, faces, materials[0])
    for j, mat in enumerate(materials):
        if mat != materials[0]:
            first = start+1+j*n
            b.indices[first:first+n] = [b.slots.setdefault(mat, len(b.slots))]*n
    if lid:
        b.indices[-1] = b.slots.setdefault(lid, len(b.slots))


def _rolled(b, x, y, z, width, depth, height, radius, mat):
    """Long stock along X with a radiused Y/Z section."""
    yz = list(_rounded(depth, height, z, radius, 1 if b.lod else 3))
    loops = [[(x + u, y+v, h) for v, h in yz] for u in (-width/2, width/2)]
    _loft(b, loops, [mat])


def _leg(b, at, u, v):
    """Splayed tubing with a fitted, slightly flared rubber ferrule."""
    n = (6, 5, 4)[b.lod]
    ux, vy = u*1.093, v*1.075
    # The glides bear directly on the slab. Angle the leg above the boot,
    # preserving a flat sole instead of letting a tilted end pierce the tile.
    profile = [(0., .016, ux, vy)]
    if b.lod < 2:
        profile.extend(((.024, .0144, ux, vy), (.026, .012, ux, vy)))
    profile.append((.424, .012, u, v))
    rings = [[at(a+r*cos(j*tau/n), d+r*sin(j*tau/n), h) for j in range(n)]
             for h, r, a, d in profile]
    _loft(b, rings, [SEAL]*(len(rings)-2)+[TUBE], TUBE)


def _seat(b, at, mat):
    if b.lod == 2:
        outline = ((.211,.19),(-.211,.19),(-.211,-.19),(.211,-.19))
        loops = [[at(u,v,h) for u,v in outline] for h in (.423,.457)]
    else:
        profile = ((.423,.013),(.428,.0),(.452,.0),(.457,.007))
        if b.lod:
            profile = (profile[0],profile[-1])
        loops = [[at(u,v,h) for u,v in _rounded(.423-2*d,.38-2*d,0.,.029-d,1)]
                 for h,d in profile]
    _loft(b,loops,[mat]*(len(loops)-1))


def _chair(b, x, y, z, sign, turn, shell):
    # A handle is a hole through the shell. A dark rectangle across the top
    # would be conspicuous from the other side of the table.
    n = (2,1,0)[b.lod]
    c, s = cos(turn), sin(turn)
    def at(u,v,h):
        return x + c*u-s*v, y+s*u+c*v, z+h
    def contour(w,h,mid,r):
        # Support the curvature of both long horizontal edges. The flat
        # spans on either side of the handhold should not meet in a ridge.
        for i,(u,k) in enumerate(_rounded(w,h,mid,r,n)):
            yield u,k
            if not b.lod and i in (2,8):
                yield u/3,k
                yield -u/3,k

    if n:
        edge = list(contour(.422,.375,.633,.022))
        grip = list(contour(.116,.032,.745,.012))
    else:
        edge = [(.208,.82),(-.208,.82),(-.208,.448),(.208,.448)]
        grip = [(.058,.762),(-.058,.762),(-.058,.73),(.058,.73)]
    verts, faces = [], []
    for loop, inset in ((edge,-.011),(grip,-.011),(grip,.011),(edge,.011)):
        for u, h in loop:
            v = .168 + (h-.45)*.103 - u*u*.43
            verts.append(at(u, sign*v + inset, h))
    count = len(edge)
    for k in range(4):
        lo, hi = k*count, ((k+1)%4)*count
        for i in range(count):
            j = (i+1)%count
            faces.append((lo+i,lo+j,hi+j,hi+i))
    b.mesh(verts,faces,shell)
    _seat(b,at,shell)
    for dx in (-.17,.17):
        for dy in (-.141,.141):
            _leg(b,at,dx,dy)
        if not b.lod:
            b.rod(at(dx,-.15,.415),at(dx,.15,.415),.012,TUBE,n=7)


def _tissues(b,x,y,z,angle):
    """Rounded cover on the tabletop with a folded tissue through the slot."""
    c,s = cos(angle), sin(angle)
    def at(u,v,h):
        return x+c*u-s*v, y+s*u+c*v, z+h

    shape = ((0.,.0),(.097,.0),(.102,.005)) if not b.lod else ((0.,.0),(.102,.0))
    rings = [[at(u,v,h) for u,v in _rounded(.181-2*d,.108-2*d,0.,.011-d,1)]
             for h,d in shape]
    _loft(b,rings,[OAK]*(len(rings)-1))
    b.face([at(u,v,.1024) for u,v in _rounded(.129,.026,0.,.011,1)],SEAL)
    folds = ((-.054,.0,.031),(-.036,-.006,.04),(-.012,.007,.034),
             (.014,.004,.046),(.038,-.007,.041),(.053,.0,.026))
    base = [at(u,v*.56,.1025) for u,v,h in folds]
    lifted = [at(1.11*u,v,.102+h) for u,v,h in folds]
    n = len(folds)
    b.mesh(base+lifted,[(i,i+1,n+i+1,n+i) for i in range(n-1)],WHITE)


def table(b,x,y,z,chairs,seed):
    rng=Random(seed)
    tw=.54*chairs+.22
    if not b.lod:
        loops = [[(x+u,y+v,z+h) for u,v in _rounded(tw-2*d,.72-2*d,0.,.021-d,2)]
                 for h,d in ((.728,.003),(.731,.0),(.762,.0),(.766,.004))]
        _loft(b,loops,[WHITE]*3)
    else:
        b.box((x,y,z+.747),(tw,.72,.038),WHITE)
    for i in (-1,1):
        for j in (-1,1):
            px,py = x+i*(tw*.5-.115),y+j*.266
            # A square push-in glide supports each table upright.
            bottom = .011 if b.lod < 2 else .0
            b.box((px,py,z+(.728+bottom)/2),(.045,.045,.728-bottom),TUBE)
            if bottom:
                b.box((px,py,z+bottom/2),(.047,.047,bottom),SEAL)
        if b.lod<2:
            b.box((x,y+i*.27,z+.699),(tw-.275,.031,.058),TUBE)
    if b.lod<2 and rng.random()<.44:
        tx=x+rng.uniform(-.34,.31)*tw
        ty=y+rng.uniform(-.157,.157)
        _tissues(b,tx,ty,z+.766,.031*(seed%11-5))
        if rng.random()<.48:
            b.cylinder((tx+.17,ty-.081,z+.853),.045,.174,'ybi_s05_tube',14)
            b.cylinder((tx+.17,ty-.081,z+.95),.046,.03,'ybi_s05_noslip',14)
    for sign in (-1,1):
        for j in range(chairs):
            u=x+(j-(chairs-1)*.5)*.54+rng.uniform(-.021,.021)
            v=y+sign*rng.uniform(.528,.661)
            shell='ybi_s05_seat' if rng.random()<.8 else 'ybi_s05_seat_warm'
            _chair(b,u,v,z,sign,rng.uniform(-.088,.088),shell)


def ceiling(b,level,front,back,z,edge,void):
    """Linear fittings run parallel to the counter. Preserve the stair void."""
    nch=(173,136,99)[b.lod]
    step=(back-front)/nch
    for j in range(nch):
        y=front+(j+.5)*step
        runs=((-edge,-void),(void,edge)) if level==0 and abs(y)<void+.08 else ((-edge,edge),)
        lit=j%((8,7,5)[b.lod])==2
        for x0,x1 in runs:
            x,span=(x0+x1)*.5,x1-x0
            b.box((x,y,z-.075),(span,.067 if b.lod<2 else .092,.24),'ybi_s05_channel')
            if lit:
                b.box((x,y,z-.201),(span-.018,.064,.012),'ybi_s05_strip')
    if not b.lod:
        for i in range(-10,11):
            x=i*3.95
            for y0,y1 in (((front,-void),(void,back)) if level==0 and abs(x)<void else ((front,back),)):
                b.box((x,(y0+y1)*.5,z+.049),(.075,y1-y0,.054),'ybi_steel')


def _reader(b, x, y, z):
    """Rounded stand with a recessed 37° LCD, split shell and strain relief."""
    import yibin_counter as atlas
    if b.lod == 2:
        # The sloping top, inset graphic and footprint survive mesh reduction.
        outline = ((.116,.10),(-.116,.10),(-.116,-.10),(.116,-.10))
        loops = [[(x+u,y+v,z+h+k*v) for u,v in outline]
                 for h,k in ((0.,0.),(.111,.75))]
        _loft(b,loops,[FRAME])
        b.face([(x+.091*u,y+.041*v,z+.112+.03075*v)
                for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))],LCD)
        atlas._decal(b,len(b.f)-1,atlas.LCD,((0,0),(1,0),(1,1),(0,1)))
        return
    n = 1 if b.lod else 4
    rings, materials = [], []
    # Width, depth in plan, corner radius, height at centre and slope.
    layers = [(.206,.178,.021,0.,0.,SEAL),
              (.206,.178,.021,.006,0.,SEAL),
              (.232,.200,.026,.014,0.,ABS)]
    if not b.lod:
        layers += [(.232,.200,.026,.022,0.,ABS),
                   (.229,.197,.024,.024,0.,INOX),
                   (.229,.197,.024,.026,0.,SEAL),
                   (.232,.200,.026,.028,0.,ABS)]
    layers += [(.232,.200,.026,.104,.75,ABS),
               (.226,.194,.023,.112,.75,ABS),
               (.211,.179,.017,.116,.75,ABS),
               (.193,.092,.010,.116,.75,ABS),
               (.188,.089,.007,.118,.75,INOX),
               (.182,.082,.005,.118,.75,SEAL)]
    for w,d,r,h,k,mat in layers:
        outline = list(_rounded(w,d,0.,r,n))
        rings.append([(x+u,y+v,z+h+k*v) for u,v in outline])
        materials.append(mat)
    _loft(b,rings,materials[1:],LCD)
    atlas._decal(b,len(b.f)-1,atlas.LCD,[(.5+u/w,.5+v/d) for u,v in outline])
    if b.lod:
        return
    # Status light faces the queue. Route the lead down the back of the
    # unit and into a covered cable port behind the transparent guard.
    b.rod((x+.065,y-.10,z+.018),(x+.065,y-.101,z+.018),.0037,SEAL,10)
    b.rod((x+.065,y-.101,z+.018),(x+.065,y-.102,z+.018),.00225,GLOW,10)
    # Small grille above the display, flush with the sloped moulding.
    for j in range(-3,4):
        u = x+j*.006
        b.rod((u,y+.062,z+.1625),(u,y+.06155,z+.1631),.00145,SEAL,8)
    b.rod((x,y+.098,z+.035),(x,y+.124,z+.035),.009,SEAL,10,.006)
    path = ((.124,.035),(.152,.035),(.17,.030),(.181,.019),(.182,.004))
    for (v,h),(v2,h2) in zip(path,path[1:]):
        b.rod((x,y+v,z+h),(x,y+v2,z+h2),.0042,SEAL,7)
    b.cylinder((x,y+.182,z+.003),.022,.006,INOX,12)
    b.cylinder((x,y+.182,z+.006),.009,.001,SEAL,12)


def _guard(b,x,y,z,w):
    """Six uprights, five independent panes, sill bead and two-sided clips."""
    step = (w-.46)/5
    rail = TUBE if b.lod == 2 else INOX
    for j in range(6):
        u = x+step*(j-2.5)
        b.box((u,y,z+(SILL+HEAD)/2),(.052,.072,HEAD-SILL),FRAME)
        if b.lod == 2:
            continue
        b.box((u,y-.037,z+(SILL+HEAD)/2),(.006,.002,HEAD-SILL),rail)
        b.box((u,y,z+SILL+.006),(.091,.108,.012),rail)
        b.box((u,y+.132,z+HEAD-.024),(.052,.222,.048),FRAME)
        b.box((u,y+.276,z+HEAD-.019),(.083,.075,.056),FRAME)
        if not b.lod:
            for side in (-1,1):
                b.cylinder((u+side*.036,y-.042,z+SILL+.0135),.0055,.003,SEAL,6)
    for j in range(5):
        cx = x+step*(j-2)
        width = step-.052
        if b.lod == 2:
            b.face([(cx+u*width/2,y,z+h) for u,h in (
                (-1,LOW),(1,LOW),(1,HEAD),(-1,HEAD))],'ybi_vitrine_glass')
            continue
        # Real front and rear interfaces in Cycles, a ground green edge
        # between each pair of jaws, and no continuous pane through the posts.
        q = width/2-.005
        start = len(b.f)
        b.box((cx,y,z+(LOW+HEAD)/2),(2*q,.010,HEAD-LOW-.044),GUARD)
        for face in (0,1,3,5):
            b.indices[start+face] = b.slots.setdefault(EDGE,len(b.slots))
        b.box((cx,y,z+LOW+.011),(width,.034,.022),rail)
        b.box((cx,y,z+HEAD-.011),(width,.040,.022),FRAME)
        for side in (-1,1):
            b.box((cx,y+side*.007,z+LOW+.023),(width,.004,.006),SEAL)
            if b.lod:
                continue
            for h in (LOW+.156, HEAD-.148):
                # Pressed shoulders meet the post. A resilient pad separates
                # each steel cheek from the glass surface on both sides.
                for face in (-1,1):
                    u = cx+side*(width/2-.024)
                    b.box((u,y+face*.006,z+h),(.044,.002,.049),SEAL)
                    b.box((u,y+face*.011,z+h),(.048,.008,.054),rail)
                    b.rod((u,y+face*.015,z+h),(u,y+face*.018,z+h),.006,FRAME,8)
                    b.rod((u,y+face*.018,z+h),(u,y+face*.0195,z+h),.0046,rail,6)
    if b.lod == 2:
        b.box((x,y,z+LOW+.011),(w-.408,.034,.022),rail)
        b.box((x,y+.146,z+HEAD-.010),(w-.408,.334,.026),FRAME)


def _finish_counter(b,x,y,z,w,bay):
    """Keep the existing .95 m stainless substrate and .82 m tray shelf."""
    finish = (OAK, WHITE, OAK, OAK, WHITE, OAK, OAK, WHITE)[bay]
    if b.lod == 2:
        b.box((x,y-1.819,z+.485),(w-.28,.018,.798),finish)
        b.box((x,y-1.361,z+.952),(w-.2,1.002,.004),WHITE)
    else:
        # Narrow reveals between replaceable panels with a recessed toe kick.
        b.box((x,y-1.813,z+.492),(w-.28,.006,.796),SEAL)
        pitch = (w-.28)/6
        for i in range(6):
            u = x+pitch*(i-2.5)
            b.box((u,y-1.822,z+.486),(pitch-.005,.012,.764),finish)
        for i in range(3):
            span = (w-.20)/3
            u = x+(i-1)*span
            b.box((u,y-1.35,z+.952),(span-.0016,.98,.004),STONE)
            _rolled(b,u,y-1.857,z+.919,span-.0016,.034,.070,.005,STONE)
        # Rounded bumper, folded edge and welded brackets carry the shelf.
        _rolled(b,x,y-2.017,z+.82,w-.32,.024,.034,.009,INOX)
        b.box((x,y-1.918,z+.8385),(w-.32,.183,.002),INOX)
        for j in range(6):
            u = x+(j-2.5)*(w-.46)/5
            b.box((u,y-1.834,z+.715),(.052,.012,.175),INOX)
            b.box((u,y-1.914,z+.7975),(.052,.148,.010),INOX)
            b.rod((u,y-1.84,z+.645),(u,y-1.980,z+.793),.012,INOX,6)
            if not b.lod:
                b.rod((u,y-1.84,z+.673),(u,y-1.843,z+.673),.0065,FRAME,6)
    b.box((x,y-1.827,z+.052),(w-.25,.032,.102),'ybi_diagrid_steel')


def _screen(b, x, y, z, index, tilt):
    """Back plate, pivot and illuminated tiles move with the canted display."""
    import yibin_counter as atlas
    # The arm returns to the header backing above the top of the guard.
    b.box((x,y+.381,z+.346),(.066,.69,.031),FRAME)
    # The web instance bolts directly to the back instead of the hinge.
    standoff = .032 if b.lod == 2 else .064
    b.box((x,y+standoff,z+.189),(.054,.056,.309),FRAME)
    first = len(b.v)
    b.box((x,y,z),(1.052,.042,.608),FRAME)
    if b.lod < 2:
        b.box((x,y+.033,z),(.21,.024,.144),FRAME)
        b.rod((x-.077,y+.051,z+.043),(x+.077,y+.051,z+.043),.027,INOX,10)
        b.box((x,y-.023,z-.295),(1.038,.005,.008),INOX)
        if not b.lod:
            for side in (-1,1):
                b.box((x+side*.511,y-.022,z),(.005,.003,.572),SEAL)
            b.box((x+.458,y-.024,z-.286),(.011,.003,.002),GLOW)
    for j in range(6):
        i = (index+j)%36
        cx = x+(j%3-1)*.334
        cz = z+(.5-j//3)*.285
        b.face([(cx+u*.166,y-.022,cz+v*.141)
                for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))],PLATES)
        atlas._decal(b,len(b.f)-1,((i%6)*224,(i//6)*192,224,192),
                     ((0,0),(1,0),(1,1),(0,1)))
    c,s = cos(tilt),sin(tilt)
    for i in range(first,len(b.v)):
        u,v,h = b.v[i]
        b.v[i] = u,y+c*(v-y)-s*(h-z),z+s*(v-y)+c*(h-z)


def _bowls(b,x,y,z,height,mat):
    """One hollow top bowl, stepped nested rims below, on a flat foot ring."""
    n = 12 if b.lod else 20
    profile = [(.039,0.),(.041,.007),(.067,.028)]
    for j in range(height):
        h = j*.019
        profile += [(.089,h+.059),(.089,h+.064),(.081,h+.065)]
    profile += [(.077,h+.049),(.062,h+.031),(.037,h+.014)]
    loops = [[(x+r*cos(i*tau/n), y+r*sin(i*tau/n), z+h) for i in range(n)]
             for r,h in profile]
    _loft(b,loops,[mat]*(len(loops)-1))


def _pan(b,x,y,z,w,d,h,mat):
    """Pressed serving pan, folded lip and a recessed interior."""
    profile = ((.025,0.),(.009,h-.007),(.0,h-.005),(.0,h),(.014,h),(.03,.008))
    if b.lod:
        profile = ((.017,.0),(.0,h),(.014,h),(.028,.008))
    loops = [[(x+u,y+v,z+k) for u,v in _rounded(w-2*inset,d-2*inset,0.,.017,1)]
             for inset,k in profile]
    _loft(b,loops,[mat]*(len(loops)-1))


def _notice(b, x, y, z, collection):
    """Small vinyl notices from the same generic art as the header.

    The walk shows red and white notices on the glazing. No dish prices,
    operator logos, payment codes or other undocumented text are added.
    """
    # Pixel rectangles in the 1536 x 1152 illustrated strip atlas.
    px, py, pw, ph = (1054,615,151,70) if collection else (1019,34,222,80)
    corners = ((0,0),(1,0),(1,1),(0,1))
    b.face([(x+(u-.5)*pw*.00176,y,z+(v-.5)*ph*.00176) for u,v in corners],
           'ybi_s05_wayfinding')
    b.print_uv[len(b.f)-1] = [((px+u*pw)/1536,1-(py+(1-v)*ph)/1152)
                              for u,v in corners]


def _taps(b,x,y,z):
    """Pair of bent spouts behind the pass, visible at 01:01.5."""
    for side in (-1,1):
        u = x+side*.128
        b.cylinder((u,y,z+.012),.031,.024,INOX,10)
        b.cylinder((u,y,z+.15),.013,.252,INOX,10)
        b.cylinder((u,y,z+.077),.021,.057,INOX,10)
        b.rod((u,y,z+.103),(u+side*.077,y,z+.115),.008,INOX,8)
        spine = [(u,y-.083+.083*cos(pi*j/8),z+.276+.083*sin(pi*j/8))
                 for j in range(9)]
        spine += [(u,y-.166,z+.236)]
        for p,q in zip(spine,spine[1:]):
            b.rod(p,q,.012,INOX,8)
        b.cylinder((u,y-.166,z+.237),.016,.026,SEAL,8)


def _prep(b,x,y,z,w,bay,level):
    """Leave the centre of each pass clear between the dishes and the till."""
    rng = Random(1301+bay+23*level)
    rear = y-.163
    b.box((x,rear,z+.899),(w-.20,.506,.078),INOX)
    b.box((x,rear,z+1.975),(w-.20,.506,.1),INOX)
    b.box((x,rear-.235,z+1.916),(w-.32,.028,.018),GLOW)
    if not b.lod and bay in (2,4,5,7):
        _taps(b,x+.731,y-.042,z+.938)
    for k in range(5):
        cx = x+(k-2)*(w-.64)/5
        b.box((cx,y+.072,z+1.431),((w-.64)/5-.008,.024,.986),TUBE)
        if not b.lod and (k+bay+level)%3:
            _pan(b,cx,rear,z+.938,.50,.33,.135,INOX)
            b.box((cx,rear,z+1.079),(.49,.321,.012),INOX)
            b.rod((cx-.074,rear,z+1.112),(cx+.074,rear,z+1.112),.009,SEAL,8)
            for side in (-1,1):
                b.cylinder((cx+side*.066,rear,z+1.098),.008,.03,INOX,8)
    for k in range(6):
        cx = x+(k-2.5)*1.035
        _pan(b,cx,y-1.088,z+SILL,.495,.297,.086,INOX)
    for pile in range(2+bay%3):
        u = x+1.034+pile*.229
        _bowls(b,u,y-1.405,z+SILL,rng.randint(2,6),
               ('ybi_s05_ceramic','ybi_s05_cardinal','ybi_s05_ceramic')[bay%3])
    for i in range(3+bay%4):
        _pan(b,x-.421,y-1.423,z+SILL+i*.018,.433,.279,.04,INOX)
    if bay in (0,1,3,4,5,7):
        # Red bowls and brushed utensil cups at the front of the sill.
        # Hold back from the pinched ends of the opening and the card reader.
        for i in range(1+(bay+level)%3):
            _bowls(b,x+2.744+i*.211,y-1.760,z+SILL,1+i%2,'ybi_s05_cardinal')
        for i in range(1+bay%2):
            _pan(b,x-3.051-i*.142,y-1.749,z+SILL,.114,.118,.131,INOX)
    if not b.lod:
        # Reserve the front half of the centre opening for handing out meals.
        for i in range(bay%3+1):
            _pan(b,x-1.327-.184*i,y-1.405,z+SILL,.153,.167,.14,INOX)


def decorate(b,x,y,z,w,bay,level,ceiling_z):
    """Fit out a bay without moving the shelf edge or the queue."""
    if bay in (1,3,6):
        b.box((x,y-2.902,z+.002),(w-.814,1.678,.004),SEAL)
        b.box((x,y-2.902,z+.005),(w-.861,1.623,.002),'ybi_s05_mat')
    _finish_counter(b,x,y,z,w,bay)
    _guard(b,x,y-1.66,z,w)
    _reader(b,x-w*.31,y-1.719,z+SILL)
    face_y = y-(1.661 if b.lod == 2 else 1.6655)
    _notice(b,x-2.847,face_y,z+1.516+.038*(bay%3),False)
    _notice(b,x+.348,face_y,z+1.474+.064*(bay%2),True)
    fascia = (WHITE,'ybi_s05_cardinal',OAK,WHITE)
    b.box((x,y-1.372,z+2.68),(w-.27,.024,.644),fascia[(bay+1)%4])
    height = ceiling_z-z-3.02
    for t in (-1,1):
        b.box((x+t*(w*.5-.226),y-1.236,z+3.02+height*.5),
              (.035,.044,height),'ybi_diagrid_steel')
    corners = ((-1,-1),(1,-1),(1,1),(-1,1))
    b.face([(x+u*(w-.3)*.5,y-1.388,z+2.68+v*.306) for u,v in corners],
           'ybi_s05_wayfinding')
    b.print_uv[len(b.f)-1] = [(.5+.494*u,1-(bay+.5-.467*v)/8) for u,v in corners]
    for side in ((-1,1) if bay in (0,2,4) else (1,)):
        _screen(b,x+side*w*.235,y-1.86,z+1.993,bay*5+level*2+side,
                .108+.028*((bay+side)%4))
    if b.lod == 2:
        return
    _rolled(b,x,y-1.364,z+2.33,w-.24,.068,.031,.005,INOX)
    b.box((x,y-1.316,z+2.313),(w-.38,.030,.014),GLOW)
    _prep(b,x,y,z,w,bay,level)
    top = ceiling_z-.248
    b.box((x,y-2.376,top),(w-.112,.052,.059),'ybi_diagrid_steel')
    for j in range(5):
        u = x+(j-2)*(w-.85)/5
        b.cylinder((u,y-2.376,top-.066),.023,.106,'ybi_diagrid_steel',8)
        b.rod((u,y-2.43,top-.111),(u,y-2.25,top-.217),.072,'ybi_diagrid_steel',14)
        b.rod((u,y-2.25,top-.217),(u,y-2.245,top-.220),.057,GLOW,14)
