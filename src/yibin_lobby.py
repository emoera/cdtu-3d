"""Close finishes in the student activity centre, local facade coordinates.

The dark polished floor, pale stone, metal casings and red call points follow
TJAD set Y03 (10, 12, 13, 17). Joint pitch, hardware sizes, finishes, wear
and personal objects are interpretations. All dimensions are in metres.
"""
from math import cos, sin, pi
from random import Random


def _glazing(b, name, floor, grade=None):
    """Thin, air-backed glazing on the lobby cut-out and interior partitions.

    The existing sheets are single surfaces without a second exit face.
    Schlick reflectance on both sides avoids total internal reflection from
    the back of a sheet. Keep the other campus glass grades untouched.
    """
    exterior = grade is None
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
    base = .145 if exterior else (.092, .114, .145)[grade]
    factor = g.remap(edge, 0., 1., base, 1., -342, 483, '薄玻璃双面反射')
    # Small variations from the squeegee remain on the sheltered face.
    height = g.node('SeparateXYZ', -1684, -285)
    g.set(height.inputs[0], coords)
    dust = g.remap(height.outputs['Z'], floor+.16, floor+.94, .036, .007, -1353, -335)
    drag = g.vec('MULTIPLY', coords, (1., 1., 5.3), -1359, -112)
    wipe = g.noise(drag, 7.9, 2., -1113, -137, '清洁水迹')
    residue = g.remap(wipe, .54, .725, 0., 1., -858, -134)
    rough = g.op('ADD', .018 if exterior else .022,
                 g.op('MULTIPLY', residue, dust, -606, -183), -400, -192)
    through = g.node('BsdfTransparent', -121, 166, '透射')
    g.set(through.inputs[0], (.727, .867, .875, 1.) if exterior else (.899, .956, .949, 1.))
    reflected = g.node('BsdfAnisotropic', -121, -110, '镀膜反射')
    g.set(reflected.inputs['Color'], (.68, .807, .87, 1.) if exterior else (.89, .945, .944, 1.))
    g.set(reflected.inputs['Roughness'], rough)
    g.set(reflected.inputs['Normal'], normal)
    mix = g.node('MixShader', 157, 312)
    g.set(mix.inputs[0], factor)
    g.set(mix.inputs[1], through.outputs[0])
    g.set(mix.inputs[2], reflected.outputs[0])
    g.set(g.node('OutputMaterial', 394, 312).inputs[0], mix.outputs[0])
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'DITHERED'


def _mineral(b,name,colour,rough,polished=False):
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
    marks=g.remap(grit,.54,.71,0.,.022 if polished else .082,-795,-410)
    dry=g.remap(patch,.27,.68,.84*rough,1.13*rough,-1030,-121)
    worn=g.op('ADD',dry,marks,-560,-95)
    g.set(p.inputs['Roughness'],worn)
    # The granular pattern is below a single polished surface. A second
    # rough coating, or displacing each grain, scatters the lamp reflections.
    if polished:
        plane=g.noise(pos,3.1,1.2,-1190,-743,'抛光板面细微起伏')
        g.set(p.inputs['Normal'],g.bump(plane,.23,.00057,-733,-730))
        g.set(p.inputs['IOR'],1.59)
        return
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
    edge = g.remap(scuff, .51, .744, .012, .28, -1480, 2160)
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


def _brushed(b, name, colour, rough, metal):
    """Horizontal brushing on the curved toe guards and door kick plates."""
    m = b.define(name, colour, rough, metal)
    if not getattr(m, 'node_tree', None) or m.get('lobby_finish'):
        return
    from lookdev import Graph
    m['lobby_finish'] = True
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    xyz = g.node('TexCoord', -1936, 1010, '拉丝钢板').outputs['Object']
    along = g.vec('MULTIPLY', xyz, (1., 1., 42.), -1678, 988)
    lines = g.noise(along, 14.3, 1.7, -1432, 1018, '水平磨纹')
    patina = g.noise(xyz, 8.2, 2.7, -1432, 1480, '钝化层')
    grade = g.mix(lines, patina, .414, -1152, 1049)
    grain = g.remap(grade, .276, .713, .789, 1.12, -925, 1430)
    g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, grain, .86, -572, 1082, 'MULTIPLY'))
    g.set(p.inputs['Roughness'], g.remap(grade, .26, .74, rough-.082, rough+.12, -742, 858))
    g.set(p.inputs['Metallic'], metal)
    g.set(p.inputs['Normal'], g.bump(lines, .22, .000032, -770, 605, '细磨丝'))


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
    _glazing(f.b,'room_lobby_pane',floor)
    for i in range(3):
        _glazing(f.b,'room_lobby_door'+str(i),floor,i)
    _column_paint(f.b, floor)
    _brushed(f.b,'room_skirt','#a6a6a4',.277,.81)
    _brushed(f.b,'room_lobby_alloy','#a7abae',.221,.874)
    spot=f.b.define('room_spot','#f9eee0',.32)
    if getattr(spot,'node_tree',None):
        lamp=next(n for n in spot.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        lamp.inputs['Emission Strength'].default_value=7.8
    finishes=[('#3e3d3e',.033),('#41403f',.041),('#39383a',.029),
              ('#444243',.052),('#403e3d',.037),('#393837',.046)]
    for i,(colour,rough) in enumerate(finishes):
        _mineral(f.b,'room_lobby_granite'+str(i),colour,rough,True)
    _mineral(f.b,'room_lobby_sill','#bcbab3',.235)
    _mineral(f.b,'room_lobby_edge','#a09d95',.305)
    f.b.define('room_lobby_caulk','#454445',.802)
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
            _plate(f,x,y,floor+.0015,pitch-.0027,deep-.0027,'room_lobby_granite'+str(t),
                   bevel=.00125,tilt=rng.uniform(-.00032,.00032))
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


def _collars(f,width,back,floor):
    """Folded toe trim. Align its outer bead with the actual slab surface."""
    for j in range(1,8):
        x=width*(j/8-.5)
        y=-back*.708
        for sign in (-1,1):
            # Lapped halves with a narrow rubber seam. Move each set of
            # fasteners a few mm along the curve, away from the factory joint.
            dy=.012 + .004*sin(4.23*j)
            f.box(x+sign*.247,y,floor+.091,.003,.004,.121,'room_gasket')
            f.box(x+sign*.247,y+dy,floor+.091,.0025,.019,.121,'room_lobby_alloy')
            for dz in (.049,.128):
                _fastener(f,x+sign*.248,y+dy,floor+dz,sign)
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
        def seam(dr, out):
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
        for a,b in zip(path,path[1:]):
            stroke(a,b)
    f.line((u+.048,y+.086,h+.028),(u+.048,y+.092,h+.028),.009,'room_wash',10)


def fittings(f,width,back,floor,deck,left,low):
    """Glass shoe fixings and the transition onto the returned flight."""
    _collars(f,width,back,floor)
    if not f.lod:
        _curtain_wall_joints(f,width,floor,left,low)
    for sign in (-1,1):
        x=left+sign*.955
        for k in range(1,6):
            t=k/6
            y=-2.407-3.983*t
            z=low+(floor-low)*t
            if z-.463>floor:
                f.box(x+sign*.002,y,z-.197,.005,.009,.525,'room_grout')
            f.line((x,y,z-.041),(x+sign*.008,y,z-.041),.016,'room_lobby_alloy',10)
            _fastener(f,x+sign*.008,y,z-.041,sign)
        for dz,mat in ((-.387,'room_grout'),(-.435,'room_lobby_alloy')):
            f.line((x,-2.407,low+dz),(x,-6.39,floor+dz),.007,mat,6)
        u=left+sign*.894
        for j in range(0,16,2):
            y=-2.407-3.982*(j+.5)/16
            # The post stands on a level tread, half a riser below the
            # interpolated stringer height at this point.
            z=low-(low-floor)*(j+1)/16+.028
            f.box(u,y,z+.008,.089,.096,.017,'room_lobby_alloy')
            f.box(u,y,z+.039,.062,.058,.049,'room_skirt')
            for dz in (.297,.868):
                f.box(u,y+.039,z+dz,.036,.057,.042,'room_gasket')
                for side in (-1,1):
                    f.box(u+side*.018,y+.039,z+dz,.007,.056,.048,'room_lobby_alloy')
                    _fastener(f,u+side*.021,y+.049,z+dz,side)
        # A separate base channel and cap run continuously next to the glass.
        for dz,r,mat in ((.095,.016,'room_rail'),(1.054,.011,'room_lobby_alloy')):
            f.line((u,-2.407,low+dz),(u,-6.39,floor+dz),r,mat,9)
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
    # Light exposed joint between the flat landing and the enclosure panel.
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
