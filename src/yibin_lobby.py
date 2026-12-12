"""Close finishes in the student activity centre, local facade coordinates.

The dark polished floor, pale stone, metal casings and red call points follow
TJAD set Y03 (10, 12, 13, 17). Joint pitch, hardware sizes, finishes, wear
and personal objects are interpretations. All dimensions are in metres.
"""
from itertools import pairwise
from math import cos, pi, sin
from random import Random


def _glazing(b, name, floor, grade=None):
    """Thin, air-backed glazing on the lobby cut-out and interior partitions.

    The existing sheets are single surfaces without a second exit face.
    Schlick reflectance on both sides avoids total internal reflection from
    the back of a sheet. Keep the other campus glass grades untouched.
    """
    exterior = grade is None
    lake = name == 'room_lobby_pane'
    m = b.define(name, '#69818b' if exterior else '#869699', .022)
    tree = getattr(m, 'node_tree', None)
    if not tree or not any(n.type == 'BSDF_PRINCIPLED' for n in tree.nodes):
        return
    from lookdev import Graph
    tree.nodes.clear()
    g = Graph(tree)
    coords = g.node('TexCoord', -1980, 40, '玻璃局部坐标').outputs['Object']
    wave = g.noise(coords, .53, 1.25, -1690, 210, '钢化玻璃平整度')
    normal = g.bump(wave, .26, .0045, -1410, 259, '玻璃反射起伏')
    geom = g.node('NewGeometry', -1450, 683)
    dot = g.vec('DOT_PRODUCT', normal, geom.outputs['Incoming'], -1170, 578)
    grazing = g.remap(g.op('ABSOLUTE', dot, 0., -972, 552), 0., 1., 1., 0., -785, 552)
    edge = g.op('POWER', grazing, 5., -554, 540)
    if lake:
        # The frit sits behind a single, nearly neutral low-iron face.
        base, finish = .205, .036
        tint, coat = (.925, .971, .961, 1.), (.955, .98, .981, 1.)
    elif exterior:
        base, finish = .145, .018
        tint, coat = (.727, .867, .875, 1.), (.68, .807, .87, 1.)
    else:
        base, finish = (.092, .114, .145)[grade], .022
        tint, coat = (.899, .956, .949, 1.), (.89, .945, .944, 1.)
    factor = g.remap(edge, 0., 1., base, 1., -342, 483, '薄玻璃双面反射')
    # Small variations from the squeegee remain on the sheltered face.
    height = g.node('SeparateXYZ', -1684, -285)
    g.set(height.inputs[0], coords)
    dust = g.remap(height.outputs['Z'], floor+.16, floor+.94, .036, .007, -1353, -335)
    drag = g.vec('MULTIPLY', coords, (1., 1., 5.3), -1359, -112)
    wipe = g.noise(drag, 7.9, 2., -1113, -137, '清洁水迹')
    residue = g.remap(wipe, .54, .725, 0., 1., -858, -134)
    rough = g.op('ADD', finish, g.op('MULTIPLY', residue, dust, -606, -183), -400, -192)
    through = g.node('BsdfTransparent', -121, 166, '透射')
    g.set(through.inputs[0], tint)
    reflected = g.node('BsdfAnisotropic', -121, -110, '镀膜反射')
    g.set(reflected.inputs['Color'], coat)
    g.set(reflected.inputs['Roughness'], rough)
    g.set(reflected.inputs['Normal'], normal)
    transmitted = through.outputs[0]
    if lake:
        # Y03 024 shows about 100 rows across the 10.23 m height. The size
        # of the dots changes in broad bands. Pitch, fade and coating are
        # estimates. Keep one metric XZ grid through the cut and its returns.
        u, z = height.outputs['X'], height.outputs['Z']
        x = g.op('PINGPONG', u, .05, -1380, -738)
        y = g.op('PINGPONG', z, .05, -1380, -962)
        xx = g.op('MULTIPLY', x, x, -1165, -738)
        yy = g.op('MULTIPLY', y, y, -1165, -962)
        radius2 = g.op('ADD', xx, yy, -948, -784)
        phase = g.op('ADD', u, 5., -1380, -1220)
        phase = g.op('MULTIPLY', phase, .159, -1165, -1220)
        crest = g.op('COSINE', phase, 0., -948, -1220)
        drift = g.op('MULTIPLY', crest, .97, -735, -1220)
        level = g.op('SUBTRACT', z, floor, -948, -1438)
        rise = g.op('ADD', level, drift, -512, -1220)
        band = g.op('PINGPONG', rise, 2.56, -278, -1220)
        size2 = g.remap(band, .18, 2.4, .026**2, .015**2, -34, -1220, '变径点釉')
        size2.node.interpolation_type = 'SMOOTHSTEP'
        # A denser band follows the head of the glass in both 024 and 027.
        head = g.remap(level, 7.92, 8.88, 0., .031**2, -34, -1580, '檐口密点')
        size2 = g.op('MAXIMUM', size2, head, 198, -1230)
        # Soften the edge in squared distance, preserving the mean area of
        # each dot. Place the frit beneath the continuous outer reflection.
        q = g.op('DIVIDE', radius2, size2, 429, -829)
        frit = g.remap(q, .08, 1.92, .70, 0., 657, -837, '陶瓷釉点')
        frit.node.interpolation_type = 'SMOOTHSTEP'
        print_layer = g.node('BsdfDiffuse', 657, -516, '浅色陶瓷釉')
        g.set(print_layer.inputs['Color'], (.738, .831, .812, 1.))
        layer = g.node('MixShader', 892, -350, '釉面覆盖率')
        g.set(layer.inputs[0], frit)
        g.set(layer.inputs[1], transmitted)
        g.set(layer.inputs[2], print_layer.outputs[0])
        transmitted = layer.outputs[0]
    end = 1130 if lake else 157
    mix = g.node('MixShader', end, 312)
    g.set(mix.inputs[0], factor)
    g.set(mix.inputs[1], transmitted)
    g.set(mix.inputs[2], reflected.outputs[0])
    g.set(g.node('OutputMaterial', end+237, 312).inputs[0], mix.outputs[0])
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'DITHERED'


def _stone_cut(g, pos):
    """Each disconnected slab comes from a different cut through the rock."""
    island = g.node('NewGeometry', -2770, 1210).outputs['Random Per Island']
    offset = g.vec('SCALE', (7.3, 2.8, 5.4), island, -2520, 1110)
    return g.vec('ADD', pos, offset, -2260, 910)


def _polish(g, p, pos, cut, worn, aisle_y):
    """Slight milling undulations under a clear polish, with traffic above."""
    # The footprint of the mop can cross a grout joint. Use hall coordinates
    # here, unlike the broad waviness of the individual ground stone faces.
    xyz = g.node('SeparateXYZ', -1960, -1070)
    g.set(xyz.inputs[0], pos)
    delta = g.op('SUBTRACT', xyz.outputs['Y'], aisle_y, -1690, -1050)
    span = g.op('ABSOLUTE', delta, 0., -1470, -1050)
    passers = g.remap(span, .51, 1.88, 1., .12, -1240, -1050, '柱列和窗台之间的过道')
    sweep = g.vec('MULTIPLY', pos, (1., 5.2, 1.), -1700, -1410)
    wipes = g.noise(sweep, 3.25, 2.1, -1440, -1420, '拖布拭痕')
    wipes.node.inputs['Distortion'].default_value = .37
    rub = g.remap(wipes, .545, .737, 0., .058, -1190, -1430)
    wear = g.op('MULTIPLY', rub, passers, -900, -1100)
    g.set(p.inputs['Roughness'], g.op('ADD', worn, wear, -276, -250))
    plane = g.noise(cut, 2.62, 1.05, -1140, -735, '板面研磨起伏')
    g.set(p.inputs['Normal'], g.bump(plane, .57, .00114, -676, -762, '抛光面'))
    g.set(p.inputs['IOR'], 1.59)


def _deposits(g, pos, grain, colour, rough, grid):
    """A broken edge of dry sediment around the feet and glazing shoe.

    Use the actual column pitch and object-space wall position. Keep the
    dirt continuous across tile boundaries and out of the walking lane.
    """
    pitch, y = grid
    axes = g.node('SeparateXYZ',-3030,2666)
    g.set(axes.inputs[0],pos)
    dy = g.op('SUBTRACT',axes.outputs['Y'],y,-2750,2570)
    if pitch:
        dx = g.op('PINGPONG',axes.outputs['X'],pitch/2,-2750,2810)
        x2 = g.op('MULTIPLY',dx,dx,-2490,2840)
        y2 = g.op('MULTIPLY',dy,dy,-2490,2610)
        dist = g.op('SQRT',g.op('ADD',x2,y2,-2220,2690),0.,-2000,2690)
        dist = g.op('SUBTRACT',dist,.26,-1750,2690)
        tint = (.145,.119,.087,1.)
    else:
        dist = g.op('ABSOLUTE',dy,0.,-1740,2680)
        tint = (.107,.088,.066,1.)
    sweep = g.noise(pos,13.71,3.4,-2600,2220,'擦拭不及处')
    edge = g.remap(sweep,.26,.68,-.045,.042,-2190,2190)
    residue = g.op('ADD',dist,edge,-1450,2650)
    border = g.remap(residue,.012,.159 if pitch else .396,1.,0.,-1180,2650,'沉尘边沿')
    grains = g.mix(sweep,grain,.55,-1590,2120)
    density = g.remap(grains,.374,.665,.036,.61,-1290,2180)
    film = g.op('MULTIPLY',density,border,-900,2480)
    soil = g.mix(colour,tint,film,-527,1960)
    haze = g.op('MULTIPLY',film,.794,-655,2280)
    return soil,g.op('ADD',rough,haze,-310,2090)


def _mineral(b,name,colour,rough,aisle_y=None,grid=None):
    m=b.define(name,colour,rough)
    if not getattr(m,'node_tree',None):
        return
    p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if p is None or p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g=Graph(m.node_tree)
    polished=aisle_y is not None
    pos=g.node('TexCoord',-2770,240,'局部米制坐标').outputs['Object']
    cut=_stone_cut(g,pos) if polished else pos
    patch=g.noise(cut,2.65,3.4,-1730,620,'天然色差')
    wave=g.noise(pos,17.,2.7,-1730,214,'清洁痕')
    grain=g.noise(cut,176.,2.,-1730,-201,'细骨料')
    skew=g.vec('MULTIPLY',pos,(1.,5.,1.),-1710,-684)
    drag=g.noise(skew,11.3,4.1,-1430,-692,'表面磨痕')
    if polished:
        # Small flecks cluster in the lighter parts of the ground rather
        # than reading as a uniform layer of noise over the reflection.
        mineral=g.noise(cut,44.,2.4,-1720,1240,'斑晶')
        flecks=g.mix(mineral,grain,.32,-1490,1240)
        pockets=g.remap(patch,.31,.67,.15,.86,-1450,1570,'矿物分布')
        light=g.remap(flecks,.56,.709,1.,1.82,-1230,1270)
        matrix=g.remap(grain,.31,.72,.805,1.137,-1410,159)
        q=g.mix(matrix,light,pockets,-982,1206,'MULTIPLY')
    else:
        q=g.remap(grain,.36,.73,.63,1.37,-1410,180)
    r=g.remap(patch,.17,.74,.79,1.13,-1410,491)
    a=g.mix(m.diffuse_color,q,.91,-1100,482,'MULTIPLY')
    a=g.mix(a,r,.76,-850,482,'MULTIPLY')
    ao=g.node('AmbientOcclusion',-1150,801,'柱脚沉尘')
    ao.inputs['Distance'].default_value=.187
    ao.samples=3
    contact=g.remap(ao.outputs['AO'],.33,1.,.47,1.,-805,810)
    base=g.mix(a,contact,.79,-495,560,'MULTIPLY')
    grit=g.mix(wave,drag,.33,-1040,-394)
    marks=g.remap(grit,.54,.71,0.,.022 if polished else .082,-795,-410)
    dry=g.remap(patch,.27,.68,.84*rough,1.13*rough,-1030,-121)
    worn=g.op('ADD',dry,marks,-560,-95)
    if grid:
        base,worn=_deposits(g,pos,grain,base,worn,grid)
    g.set(p.inputs['Base Color'],base)
    if polished:
        _polish(g,p,pos,cut,worn,aisle_y)
        return
    g.set(p.inputs['Roughness'],worn)
    long=g.bump(patch,.24,.0015,-809,-672,'平整度公差')
    bump=g.bump(grain,.17,.000072,-551,-646,'细磨纹理')
    g.set(bump.node.inputs['Normal'],long)
    g.set(p.inputs['Normal'],bump)
    g.set(p.inputs['Coat Normal'],long)
    g.set(p.inputs['Coat Roughness'],g.op('MULTIPLY',worn,.78,-366,-339))
    g.set(p.inputs['Coat Weight'],.105)
    g.set(p.inputs['Subsurface Weight'],.034)
    g.set(p.inputs['Subsurface Scale'],.0025)


def _column_paint(b, floor):
    """Keep the scanned plaster from yibin_rooms and add the roller coat.

    The room_column and room_skirt finishes are specific to this hall.
    Use the Kit palette so an interior review gets its own material copies.
    """
    m = b.define('room_column', '#dcdcd9', .752)
    if not getattr(m, 'node_tree', None) or m.get('lobby_finish'):
        return
    from lookdev import Graph
    m['lobby_finish'] = True
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    base = p.inputs['Base Color']
    old = base.links[0].from_socket if base.is_linked else m.diffuse_color
    pos = g.node('TexCoord', -2330, 1440, '圆柱米制坐标').outputs['Object']
    height = g.node('SeparateXYZ', -2070, 1813)
    g.set(height.inputs[0], pos)
    # The softened edge follows the slight unevenness of the wiped surface.
    low = g.remap(height.outputs['Z'], floor+.166, floor+.61, 1., 0., -1800, 1851)
    drag = g.vec('MULTIPLY', pos, (1., 1., .235), -2060, 1456)
    roller = g.noise(drag, 13., 3., -1802, 1420, '滚涂交叠')
    stipple = g.noise(pos, 92., 2.8, -1796, 1050, '漆面橘皮纹')
    trace = g.vec('MULTIPLY', pos, (1., 1., 8.7), -2040, 2220)
    scuff = g.noise(trace, 8.9, 2.7, -1788, 2230, '低处擦碰')
    edge = g.remap(scuff, .477, .71, .017, .38, -1480, 2160)
    dirt = g.op('MULTIPLY', low, edge, -1199, 1820)
    shade = g.remap(roller, .26, .754, .902, 1.066, -1420, 1460)
    grain = g.remap(stipple, .26, .767, .858, 1.088, -1420, 1100)
    coat = g.op('MULTIPLY', shade, grain, -1130, 1240)
    paint = g.mix(old, coat, .857, -808, 1162, 'MULTIPLY')
    g.set(base, g.mix(paint, (.077, .058, .043, 1.), dirt, -488, 1483))
    g.set(p.inputs['Roughness'], g.remap(roller, .14, .822, .455, .774, -810, 833))
    skim = g.bump(roller, .34, .00168, -1210, 709, '找平层')
    tooth = g.bump(stipple, .48, .00047, -823, 557, '漆膜颗粒')
    g.set(tooth.node.inputs['Normal'], skim)
    g.set(p.inputs['Normal'], tooth)


def _kick_marks(g, xyz, floor, lines, colour, shine, normal):
    """Broken arcs from shoes and the mop edge on the lower steel wrap."""
    h = g.node('SeparateXYZ', -1970, 2450)
    g.set(h.inputs[0], xyz)
    # The lower storey shares this finish. Isolate the main lobby floor.
    dz = g.op('SUBTRACT', h.outputs['Z'], floor, -1730, 2450)
    gap = g.op('ABSOLUTE', dz, 0., -1510, 2460)
    low = g.remap(gap, .049, .119, 1., 0., -1260, 2420)
    drag = g.vec('MULTIPLY', xyz, (1., 1., 6.7), -1660, 1950)
    rub = g.noise(drag, 13.7, 1.35, -1420, 1920, '护脚擦碰')
    rub.node.inputs['Distortion'].default_value = .35
    fleck = g.mix(rub, lines, .115, -1120, 1930)
    arcs = g.remap(fleck, .551, .672, 0., .78, -866, 1890)
    scuffs = g.op('MULTIPLY', low, arcs, -581, 1765)
    bead = g.remap(gap,.031,.071,1.,0.,-1220,2840,'踢脚线下缘')
    spots = g.remap(rub,.324,.716,.033,.537,-919,2790)
    dust = g.op('MULTIPLY',bead,spots,-649,2590)
    wear = g.op('MAXIMUM',dust,scuffs,-386,2050)
    steel = g.mix(colour, (.103, .089, .078, 1.), wear, -275, 1321)
    matt = g.op('ADD', shine, g.op('MULTIPLY', wear, .337, -499, 935), -256, 817)
    relief = g.bump(wear, .46, .00021, -321, 532, '细微擦痕')
    g.set(relief.node.inputs['Normal'], normal)
    return steel, matt, relief


def _brushed(b, name, colour, rough, metal, floor=None, slope=0.):
    """Horizontal brushing on sheet steel, axial along the sloping handrail."""
    m = b.define(name, colour, rough, metal)
    if not getattr(m, 'node_tree', None) or m.get('lobby_finish'):
        return
    from lookdev import Graph
    m['lobby_finish'] = True
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    xyz = g.node('TexCoord', -1936, 1010, '拉丝钢板').outputs['Object']
    if slope:
        # Local object Y increases towards the bottom of the return flight.
        up = g.vec('DOT_PRODUCT', xyz, (0., slope, 1.), -2150, 581)
        axial = g.vec('SCALE', (0., 0., 42.), up, -1870, 581)
        along = g.vec('ADD', xyz, axial, -1647, 754)
    else:
        along = g.vec('MULTIPLY', xyz, (1., 1., 42.), -1678, 988)
    lines = g.noise(along, 14.3, 1.7, -1432, 1018, '水平磨纹')
    patina = g.noise(xyz, 8.2, 2.7, -1432, 1480, '钝化层')
    grade = g.mix(lines, patina, .414, -1152, 1049)
    grain = g.remap(grade, .276, .713, .789, 1.12, -925, 1430)
    tint = g.mix(m.diffuse_color, grain, .86, -610, 1260, 'MULTIPLY')
    shine = g.remap(grade, .26, .74, rough-.082, rough+.12, -742, 858)
    normal = g.bump(lines, .22, .000032, -770, 505, '细磨丝')
    if slope:
        geom = g.node('NewGeometry', -1578, 2248)
        top = g.vec('DOT_PRODUCT', geom.outputs['Normal'], (0., 0., 1.), -1305, 2188)
        touch = g.remap(top, .16, .80, 0., 1., -1044, 2188, '扶手上缘')
        polish = g.remap(patina, .32, .67, .017, .095, -1085, 1667, '握持抛光')
        buff = g.op('MULTIPLY', touch, polish, -821, 1813)
        shine = g.op('SUBTRACT', shine, buff, -419, 896)
    elif floor is not None:
        tint, shine, normal = _kick_marks(g, xyz, floor, lines, tint, shine, normal)
    else:
        island = g.node('NewGeometry', -1400, 2090).outputs['Random Per Island']
        grade = g.remap(island, 0., 1., .847, 1.102, -1050, 2002, '五金批次')
        tint = g.mix(tint, grade, 1., -316, 1353, 'MULTIPLY')
    g.set(p.inputs['Base Color'], tint)
    g.set(p.inputs['Roughness'], shine)
    g.set(p.inputs['Metallic'], metal)
    g.set(p.inputs['Normal'], normal)


def downlight(f, x, y, high):
    """One half of the paired, recessed spots in the black ceiling grid."""
    if f.lod:
        f.box(x, y, high-.514, .071, .074, .012, 'room_spot')
        return
    # The opaque lip extends 6 mm below the diffuser. Offset the brushed
    # reflector edge to catch light without exposing the sides of the lamp.
    f.box(x, y, high-.514, .076, .076, .013, 'room_spot')
    for s in (-1, 1):
        f.box(x+s*.050, y, high-.516, .029, .129, .021, 'room_rail')
        f.box(x, y+s*.050, high-.516, .071, .029, .021, 'room_rail')
        f.box(x+s*.035, y, high-.522, .003, .071, .006, 'room_lobby_alloy')
        f.box(x, y+s*.035, high-.522, .067, .003, .006, 'room_lobby_alloy')


def _plate(f,x,y,z,w,d,m,thick=.012,bevel=.0018,tilt=(0.,0.),ease=0.):
    """Single rebated slab. z is the finished walking surface."""
    points=[]
    # Polishing rolls off by a few hundredths of a millimetre before
    # the chamfer. Keep the narrow lip distinct from the field of the tile.
    profile=[(0.,-thick),(0.,-bevel),(bevel,-ease)]
    if ease:
        profile.append((bevel+.011,0.))
    for inset,height in profile:
        for i,j in ((-1,1),(1,1),(1,-1),(-1,-1)):
            dx,dy=i*(w*.5-inset),j*(d*.5-inset)
            points.append(f.pt(x+dx,y+dy,z+height+dx*tilt[0]+dy*tilt[1]))
    top=len(points)-4
    faces=[(3,2,1,0),tuple(range(top,top+4))]
    faces.extend((k+i,k+(i+1)%4,k+(i+1)%4+4,k+i+4) for k in range(0,top,4) for i in range(4))
    f.b.mesh(points,faces,m)


def _grit(f,rng,x,y,z):
    """Occasional chips of tracked-in grit resting in the wiped margins."""
    r = rng.uniform(.0009,.0037)
    a = rng.random()*2*pi
    shape = ((-.71,-.46,-.10),(1.,-.22,-.10),(.49,.49,-.10),
             (-.84,.32,-.10),(-.05,.03,.35))
    vertices = [f.pt(x+r*(u*cos(a)-v*sin(a)),y+r*(u*sin(a)+v*cos(a)),z+r*h)
                for u,v,h in shape]
    mat = rng.choice(('room_base','room_course','room_lobby_caulk','room_grout'))
    f.b.mesh(vertices,[(0,1,2,3),(1,0,4),(2,1,4),(3,2,4),(0,3,4)],mat)


def stonework(f,width,back,floor):
    """Real seams between large polished slabs, including the window bench."""
    # Object-space weathering sees the assembled coordinates including the sill.
    level=f.pt(0.,0.,floor)[2]
    _glazing(f.b,'room_lobby_pane',level)
    for i in range(3):
        _glazing(f.b,'room_lobby_door'+str(i),level,i)
    _column_paint(f.b, level)
    _brushed(f.b,'room_skirt','#a6a6a4',.277,.81,level)
    _brushed(f.b,'room_lobby_alloy','#a7abae',.221,.874)
    spot=f.b.define('room_spot','#f9eee0',.32)
    if getattr(spot,'node_tree',None):
        lamp=next(n for n in spot.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        lamp.inputs['Emission Strength'].default_value=7.8
    finishes=[('#3e3d3e',.033),('#41403f',.041),('#39383a',.029),
              ('#444243',.052),('#403e3d',.037),('#393837',.046)]
    aisle_y=f.pt(0,-(2.68+back*.708)*.5,floor)[1]
    columns=(width/8,f.pt(0,-back*.708,floor)[1])
    shoe=(0.,f.pt(0,-.124,floor)[1])
    for i,(colour,rough) in enumerate(finishes):
        _mineral(f.b,'room_lobby_granite'+str(i),colour,rough,aisle_y,columns)
    _mineral(f.b,'room_lobby_sill','#bcbab3',.235,grid=shoe)
    _mineral(f.b,'room_lobby_edge','#a09d95',.305)
    f.b.define('room_lobby_caulk','#454445',.802)
    # Carry the substrate all the way through the envelope. Retain the same
    # finished level as the rest of the lower landing and its first tread.
    f.box(0,-back*.5,floor-.136,width,back,.263,'room_lobby_caulk')
    rng=Random('Y03 internal ashlar')
    bedding=Random('Y03 mortar bed')
    debris=Random('Y03 sill and floor')
    cols=round(width/.8)
    rows=round((back-2.68)/.8)
    pitch=width/cols
    deep=(back-2.68)/rows
    for i in range(cols):
        x=-width/2+(i+.5)*pitch
        for j in range(rows):
            y=-2.68-(j+.5)*deep
            t=rng.choice((0,1,2,3,4,5,0,2,4))
            # Independent inclinations along and across each run. Opposite
            # corners stay within 1 mm of datum on these 800 mm slabs.
            slope=(rng.uniform(-.00119,.00119),bedding.uniform(-.00122,.00122))
            ease=bedding.uniform(.000021,.000063)
            _plate(f,x,y,floor+.0015,pitch-.0027,deep-.0027,'room_lobby_granite'+str(t),
                   bevel=.00125,tilt=slope,ease=0. if f.lod else ease)
            if f.lod or abs(y+back*.708)>deep*.5+.34:
                continue
            # Follow the actual pitch and tilt of this slab. Keep the
            # particles away from the eased rim and expansion joints.
            pier=round(x/(width/8))*width/8
            if abs(pier-x)>pitch*.5+.34 or abs(pier)>=width/2:
                continue
            for _ in range(4):
                angle=debris.uniform(0.,2*pi)
                for _ in range(debris.randint(4,14)):
                    a=angle+debris.gauss(0.,.117)
                    r=.262+abs(debris.gauss(0.,.027))
                    u,v=pier+r*cos(a),-back*.708+r*sin(a)
                    if abs(u-x)<pitch*.5-.02 and abs(v-y)<deep*.5-.02:
                        z=floor+.0015+(u-x)*slope[0]+(v-y)*slope[1]
                        _grit(f,debris,u,v,z)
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
        if not f.lod:
            # Concentrate particles just inside the vent slot and at
            # the glazing, with a few isolated fragments along the lip.
            for v in (-.174,-.439,-2.659):
                center=x+debris.uniform(-.38,.38)*step
                for _ in range(debris.randint(2,9)):
                    p=center+debris.uniform(-.095,.095)
                    q=v+debris.uniform(-.031,.031)
                    _grit(f,debris,p,q,floor+.206)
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


def _fastener(f, x, y, z, side, radius=.005):
    """A seated screw with a slotted head on a return or a front face."""
    if f.lod:
        return
    # side = +/-1 for a side face or 0 for the front of a wall plate.
    def point(out, u=0., v=0.):
        if side:
            return x+out*side, y+u, z+v
        return x+u, y+out, z+v
    a = 19.5*x + 74.2*y - 41.3*z
    u, v = radius*.65*cos(a), radius*.65*sin(a)
    f.line(point(-.0015), point(.0012), radius, 'room_lobby_alloy', 10)
    f.line(point(.00122, -u, -v), point(.00122, u, v), radius*.12, 'room_rail', 5)


def _button(f, x, y, z, dx, dy, radius):
    """Round fixing with a turned rim and a dark hex socket, facing out."""
    def pt(out):
        return f.pt(x+dx*out, y+dy*out, z)
    f.b.rod(pt(-.0008), pt(.001), radius, 'room_gasket', 12)
    f.b.rod(pt(.0009), pt(.0031), radius*.86, 'room_lobby_alloy', 12, radius*.71)
    f.b.rod(pt(.003), pt(.00321), radius*.284, 'room_rail', 6)


def _collars(f,width,back,floor):
    """Folded toe trim. Align its outer bead with the actual slab surface."""
    for j in range(1,8):
        x=width*(j/8-.5)
        y=-back*.708
        for sign in (-1,1):
            # Lapped halves with a narrow rubber seam. Move each set of
            # fasteners a few mm along the curve, away from the factory joint.
            dy=.013 + .002*sin(4.23*j)
            f.box(x+sign*.247,y,floor+.091,.003,.004,.121,'room_gasket')
            f.box(x+sign*.247,y+dy,floor+.091,.0025,.019,.121,'room_lobby_alloy')
            for dz in (.049,.139):
                _fastener(f,x+sign*.248,y+dy,floor+dz,sign)
        if not f.lod:
            # Seat the heads over the six rubber ferrules already modelled
            # by yibin_rooms._hall_column, including the two at the seams.
            for k in range(6):
                u,v=cos(k*pi/3),sin(k*pi/3)
                _button(f,x+.2488*u,y+.2488*v,floor+.120,u,v,.0074)
        n=96 if not f.lod else 32
        # The resilient bead runs down into the floor, even at the low end
        # of a tilted slab. Short receding frusta soften both exposed edges.
        f.b.cylinder(f.pt(x,y,floor+.006),.262,.014,'room_lobby_caulk',n,.255)
        f.b.cylinder(f.pt(x,y,floor+.025),.256,.015,'room_lobby_alloy',n,.249)
        f.b.cylinder(f.pt(x,y,floor+.158),.251,.009,'room_lobby_alloy',n,.246)


def _curtain_wall_joints(f, width, floor, left, low):
    """Anchor the lower mullions to the sill and splice the aperture cover.

    Match the eleven central uprights in yibin_facades._activity_aperture.
    The shoes end below the lowest point of the glass cut-out.
    """
    radius=(.642*floor/.31-low)/.624
    cx=left+.706*radius
    cz=low+.624*radius
    reach=radius*1.344*1.395
    uprights=[cx+reach*(j*.2-1) for j in range(11)]
    for a,b in ((-width/2,cx-reach),(cx+reach,width/2)):
        count=max(3,round((b-a)/1.382))
        uprights.extend(a+(b-a)*i/count for i in range(1,count))
    for j,x in enumerate(uprights):
        # The steel foot returns under the existing glazing bead at -0.101.
        f.box(x,-.117,floor+.211,.106,.096,.011,'room_rail')
        f.box(x,-.096,floor+.255,.075,.035,.087,'room_gasket')
        f.box(x,-.114,floor+.269,.068,.008,.052,'frame')
        f.box(x,-.085,floor+.302,.063,.009,.006,'room_rail')
        for s in (-1,1):
            f.b.cylinder(f.pt(x+s*.036,-.145,floor+.218),.006,.004,
                         'room_lobby_alloy',8)
        f.line((x,-.116,floor+.277),(x,-.121,floor+.277),.004,'steel',8)
        if j%3==1:
            f.box(x+.14,-.124,floor+.229,.028,.004,.006,'room_gasket')
    # Butt joints between curved lengths of bent metal. Use vertices of
    # the actual 256-sided trim profile, so both legs meet the same fold.
    for j in range(16):
        a=2*pi*(j*16+5)/256
        r=radius*(1+.118*cos(3*a-.553))
        def seam(dr, out, a=a, r=r):
            return cx+(r+dr)*1.395*cos(a),out,cz+(r+dr)*sin(a)
        f.line(seam(.046,-.386),seam(-.043,-.386),.0027,'room_gasket')
        f.line(seam(-.043,-.386),seam(-.056,-.368),.0027,'room_gasket')
        f.line(seam(-.056,-.368),seam(-.056,-.057),.0027,'room_rail')
        f.line(seam(.022,-.384),seam(.022,-.39),.0045,'steel',8)


def _partition_trim(f, x, y, z, bay, index):
    """Glass-to-metal gaskets, strike plates and pulls on the glazed returns."""
    pitch=(bay-.36)/5
    door=x+(-.5 if index%2 else .5)*pitch
    for i in range(5):
        u=x+(i-2)*pitch
        # Bottom trim mirrors the kick plates in yibin_rooms._partition.
        f.box(u,y+.194,z+.019,pitch-.064,.011,.019,'room_gasket')
        f.box(u,y+.197,z+.142,pitch-.058,.007,.008,'room_lobby_alloy')
        for s in (-1,1):
            f.box(u+s*(pitch*.5-.032),y+.175,z+1.538,.011,.037,2.799,'room_gasket')
    for s in (-1,1):
        u=door+s*.121
        for k in (-1,1):
            h=z+1.188+k*.247
            f.line((u,y+.134,h),(u,y+.159,h),.031,'room_gasket',12)
            f.line((u,y+.158,h),(u,y+.175,h),.028,'room_lobby_alloy',12)
            _fastener(f,u,y+.286,h,0)
        u=door+s*(pitch-.044)
        for h in (.293,2.351):
            f.box(u,y+.184,z+h,.087,.041,.129,'room_lobby_alloy')
            f.box(u,y+.205,z+h,.067,.004,.107,'room_skirt')
            f.line((u+s*.039,y+.208,z+h-.075),(u+s*.039,y+.208,z+h+.075),
                   .009,'room_lobby_alloy',9)
            for k in (-1,1):
                _fastener(f,u,y+.207,z+h+k*.039,0,.004)


def _wall_controls(f, x, y, z, index):
    """Inset back boxes, 86 mm switch, identification plate and call point."""
    alloy='room_lobby_alloy'
    for s in (-1,1):
        u=x+s*.751
        f.box(u,y+.183,z+1.229,.064,.006,2.458,alloy)
        f.box(u-s*.035,y+.188,z+1.228,.006,.019,2.456,'room_gasket')
        for h in (.216,1.254,2.283):
            _fastener(f,u,y+.186,z+h,0,.0045)
        for h in (.881,1.432):
            f.box(x+s*.091,y+.224,z+h,.046,.017,.053,alloy)
        f.box(x+s*.359,y+.217,z+.028,.694,.008,.044,'room_skirt')
    # Small removable plate with a blue insert. Do not invent a room name.
    u=x+.995
    f.box(u,y+.062,z+1.547,.212,.019,.137,alloy)
    f.box(u,y+.072,z+1.548,.201,.006,.119,'room_guide')
    f.box(u,y+.076,z+1.513,.174,.002,.019,'room_ceiling')
    for s in (-1,1):
        _fastener(f,u+s*.093,y+.075,z+1.588,0,.0037)
    # Rocker paddles, dark reveal and a locator window.
    f.box(u,y+.058,z+1.154,.086,.012,.086,'room_gasket')
    f.box(u,y+.064,z+1.154,.085,.009,.085,'room_wash')
    f.box(u,y+.069,z+1.154,.073,.002,.069,'room_skirt')
    for s in (-1,1):
        f.box(u+s*.018,y+.072,z+1.154,.034,.007,.065,'white')
        f.box(u+s*.018,y+.076,z+1.171,.009,.002,.002,'room_guide')
    if index not in (2,5):
        return
    u=x-.986
    f.box(u,y+.074,z+1.329,.121,.045,.132,'sign')
    f.box(u,y+.098,z+1.329,.114,.014,.124,'red')
    f.box(u,y+.106,z+1.334,.074,.003,.058,'room_gasket')
    f.box(u,y+.108,z+1.334,.068,.003,.051,'room_ceiling')
    f.box(u,y+.111,z+1.334,.039,.003,.026,'sign')
    f.box(u,y+.106,z+1.291,.071,.003,.011,'room_ceiling')
    for s in (-1,1):
        _fastener(f,u+s*.047,y+.105,z+1.377,0,.0031)
    # Low level egress pictogram. No lettering or external font objects.
    u=x-1.261
    h=z+.385
    f.box(u,y+.066,h,.362,.029,.151,alloy)
    f.box(u,y+.083,h,.338,.008,.127,'room_guide')
    def stroke(a,b):
        f.line((u+a[0],y+.088,h+a[1]),(u+b[0],y+.088,h+b[1]),.0047,'room_wash')
    stroke((-.136,0.),(-.043,0.))
    for s in (-1,1):
        stroke((-.136,0.),(-.104,s*.026))
        _fastener(f,u+s*.174,y+.08,h,0,.0039)
    for path in (((.027,-.046),(.027,.047),(.112,.047),(.112,-.046)),
                 ((.029,-.039),(.047,-.018),(.063,-.011),(.087,-.029),(.108,-.023)),
                 ((.062,-.014),(.051,.014),(.036,.011),(.027,-.002)),
                 ((.052,.014),(.077,.01),(.084,-.003))):
        for a,b in pairwise(path):
            stroke(a,b)
    f.line((u+.048,y+.086,h+.028),(u+.048,y+.092,h+.028),.009,'room_wash',10)


def _rail_sleeve(f, u, floor, low):
    """Round grip over the six-sided rail core, with short splice ferrules."""
    def at(t, offset=0.):
        t+=offset/3.983
        return (u,-2.407-3.983*t,low+(floor-low)*t+1.094)
    f.line(at(0.),at(1.),.0376,'room_lobby_grip',32)
    for end,direction in ((0.,-1),(1.,1)):
        f.line(at(end),at(end,direction*.002),.0374,'room_gasket',24)
        f.line(at(end,direction*.002),at(end,direction*.008),.0368,'room_lobby_alloy',24)
    for j in range(1,4):
        t=j/4
        f.line(at(t,-.019),at(t,.019),.0385,'room_gasket',24)
        f.line(at(t,-.016),at(t,.016),.0396,'room_lobby_alloy',24)


def fittings(f,width,back,floor,deck,left,low):
    """Glass shoe fixings and the transition onto the returned flight."""
    _collars(f,width,back,floor)
    if not f.lod:
        _curtain_wall_joints(f,width,floor,left,low)
        _brushed(f.b,'room_lobby_grip','#a1a29f',.29,.865,slope=(low-floor)/3.983)
    for sign in (-1,1):
        x=left+sign*.955
        if f.lod:
            for k in range(1,6):
                y=-2.407-3.983*k/6
                z=low+(floor-low)*k/6
                if z-.463>floor:
                    f.box(x+sign*.002,y,z-.197,.005,.009,.525,'room_grout')
                f.line((x,y,z-.041),(x+sign*.008,y,z-.041),.016,'room_lobby_alloy',12)
            for dz,mat in ((-.387,'room_grout'),(-.435,'room_lobby_alloy')):
                f.line((x,-2.407,low+dz),(x,-6.39,floor+dz),.007,mat,6)
        u=left+sign*.894
        if not f.lod:
            _rail_sleeve(f,u,floor,low)
        for j in range(0,16,2):
            y=-2.407-3.982*(j+.5)/16
            # The post stands on a level tread, half a riser below the
            # interpolated stringer height at this point.
            z=low-(low-floor)*(j+1)/16+.028
            f.box(u,y,z+.008,.089,.096,.017,'room_lobby_alloy')
            f.box(u,y,z+.039,.062,.058,.049,'room_skirt')
            if not f.lod:
                # A saddle bridges the square post head to the sloped tube.
                f.box(u,y,z+1.092,.048,.048,.008,'room_gasket')
                f.box(u,y,z+1.112,.053,.053,.034,'room_lobby_alloy')
                f.b.cylinder(f.pt(u,y,z+1.133),.020,.031,'room_lobby_alloy',16)
                f.box(u,y,z+.067,.053,.053,.009,'room_gasket')
                f.box(u,y,z+.091,.050,.050,.041,'room_lobby_alloy')
            else:
                for dz in (.297,.868):
                    f.box(u,y+.046,z+dz,.036,.066,.052,'room_gasket')
                    for side in (-1,1):
                        f.box(u+side*.021,y+.046,z+dz,.008,.062,.049,'room_lobby_alloy')
        # A separate base channel and cap run continuously next to the glass.
        for dz,r,mat in ((.095,.016,'room_rail'),(1.054,.011,'room_lobby_alloy')):
            f.line((u,-2.407,low+dz),(u,-6.39,floor+dz),r,mat,9)
        if f.lod:
            for i in range(1,4):
                y=-2.407-3.982*i/4
                z=low-(low-floor)*i/4
                f.box(u,y,z+.576,.011,.004,.954,'room_guide')
                f.line((u,-.009+y,z+1.088),(u,.009+y,z+1.100),.039,'room_lobby_alloy',12)
    for j in range(16):
        z=low-(low-floor)*(j+1)/16
        y=-2.407-3.982*(j+1)/16
        f.box(left,y+.014,z+.027,1.787,.025,.006,'room_guide')
        if not f.lod:
            f.box(left,y+.002,z+.018,1.753,.004,.021,'room_lobby_alloy')
            for d in (.008,.015,.022):
                f.box(left,y+d,z+.030,1.746,.0025,.002,'room_gasket')
    if f.lod:
        west=left-.916
        for j in range(1,4):
            y=-2.56+j*1.118
            f.box(west-.002,y,low-.312,.004,.009,.887,'room_grout')
        f.box(west-.003,-.324,low-.682,.009,4.462,.015,'room_lobby_alloy')
    for j in range(8):
        x=width*((j+.5)/8-.5)
        y=-back+.30
        if j in (0,2,5,7):
            _wall_controls(f,x,y,floor,j)
        elif not f.lod:
            _partition_trim(f,x,y,floor,width/8,j)
        if not f.lod:
            # Vertical joints in the ash veneer line up with the shorter
            # panels flanking the openings in the architect's photographs.
            for k in (-2,-1,1,2):
                f.box(x+k*width/40,y+.054,(floor+deck)/2,.004,.003,deck-floor,'room_base')
    # A student's things on the interior sill, firmly on the solid stone.
    # The return to the gallery passes well to the west of this bay.
    if not f.lod:
        from yibin_rooms import _PersonalItems, _study_finishes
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
