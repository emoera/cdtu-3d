"""Physical light rig, glass, optics and aerial perspective for CDTU, Blender 5.2+."""
from pathlib import Path
from math import atan2, cos, hypot, radians, sin, tan
import bpy
from lookdev import Graph, _sun, SUN

ASSETS=Path(__file__).resolve().parents[1]/'assets/realism'

# Direction of the brightest texel in the 4096 x 2048 Kloofendal panorama.
_SKY_AZIMUTH = radians(-34.2334)
_SKY_ELEVATION = radians(47.8564)
_AIR_START, _AIR_DEPTH = 5., 2350.
_AIR_DECAY, _AIR_STRENGTH = 1.23, .27
_AIR_COLOUR = (.405,.575,.87,1.)


def _solar_stretch(direction):
    """Change tan(elevation) in the sampling direction, leaving azimuth fixed."""
    if direction.z <= 0:
        return 0.
    return tan(_SKY_ELEVATION)*hypot(direction.x,direction.y)/direction.z - 1.


def _clear_sky(g, direction, sun):
    # Move only the sunward part of the radiance map. A tilted sphere
    # would move the horizon and bring the lower hemisphere into view.
    xy=g.vec('MULTIPLY',direction,(1.,1.,0.),-2010,600)
    bearing=g.vec('NORMALIZE',xy,(0.,0.,0.),-1810,600)
    axis=(cos(_SKY_AZIMUTH),sin(_SKY_AZIMUTH),0.)
    dot=g.vec('DOT_PRODUCT',bearing,axis,-1610,600)
    weight=g.remap(dot,0.,cos(radians(12)),0.,1.,-1410,600,'向阳天空')
    weight.node.interpolation_type='SMOOTHERSTEP'
    z=g.vec('DOT_PRODUCT',direction,(0.,0.,1.),-2010,100)
    rise=g.op('MAXIMUM',z,0.,-1800,100)
    dz=g.op('MULTIPLY',rise,_solar_stretch(sun),-1590,100)
    dz.node.name='YB solar elevation'
    dz.node.label='晴空环日仰角'
    offset=g.op('MULTIPLY',dz,weight,-1360,100)
    shift=g.vec('SCALE',(0.,0.,1.),offset,-1160,100)
    return g.vec('ADD',direction,shift,-910,240)


def daylight(scene,hour=10.1):
    """Use a continuous 360-degree radiance field, plus the direct component."""
    world=scene.world
    world.node_tree.nodes.clear()
    g=Graph(world.node_tree)
    tc=g.node('TexCoord',-2480,280,'天球方向')
    heading=g.node('VectorRotate',-2250,240,'依本地日照方位旋转')
    heading.name='YB solar azimuth'
    heading.rotation_type='Z_AXIS'
    g.set(heading.inputs[0],tc.outputs['Generated'])
    direction=_sun(hour)
    heading.inputs['Angle'].default_value=_SKY_AZIMUTH-atan2(direction.y,direction.x)
    sky=g.node('TexEnvironment',-670,240,'Kloofendal 48d Partly Cloudy Pure Sky · Poly Haven CC0')
    sky.image=bpy.data.images.load(str(ASSETS/'kloofendal_48d_partly_cloudy_puresky_4k.hdr'),check_existing=True)
    sky.interpolation='Linear'
    g.set(sky.inputs['Vector'],_clear_sky(g,heading.outputs[0],direction))
    light=g.node('Background',100,240,'漫射与云隙光')
    # Remove the solar disc from the diffuse integral. The directional lamp
    # supplies its energy and sharp shadows without drawing a second sun.
    cap=g.node('VectorMath',-350,300,'天光亮度上限')
    cap.operation='MINIMUM'
    g.set(cap.inputs[1],(6.,6.,6.))
    g.set(cap.inputs[0],sky.outputs[0])
    g.set(light.inputs[0],cap.outputs[0])
    ray=g.node('LightPath',-665,-60,'相机与环境光路')
    glint=g.op('MULTIPLY',ray.outputs['Is Glossy Ray'],.21,-428,-140)
    step=g.op('MULTIPLY',ray.outputs['Is Camera Ray'],.83,-428,10)
    gain=g.op('ADD',step,glint,-240,-26)
    power=g.op('ADD',.675,gain,-86,-92)
    g.set(light.inputs[1],power)
    out=g.node('OutputWorld',390,240)
    g.set(out.inputs[0],light.outputs[0])
    sun=scene.objects[SUN]
    sun.data.energy=4.95
    sun.data.angle=radians(.96)
    sun.data.color=(1.,.923,.82)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - High Contrast'
    scene.view_settings.exposure=.285
    if hasattr(scene,'cycles'):
        scene.cycles.transparent_max_bounces=32
        scene.cycles.use_light_tree=True


def glass(m):
    """A thin, coated insulating unit. Interiors are modelled behind a single opening."""
    tr=m.node_tree
    tr.nodes.clear()
    g=Graph(tr)
    corner=m.name.startswith('yb_cornercoat')
    pane=2+int(m.name[-1]) if corner else int(m.name[len('glass_room')])
    trans=(.885,.76,.65,.54,.425)[pane]
    if corner:trans*=.47
    coords=g.node('NewGeometry',-1600,40,'玻璃位置').outputs['Position']
    slow=g.noise(coords,.37,2.1,-1400,40,'玻璃面轻微波曲')
    if corner:
        # Large heat-treated panes bow gently within the mullion grid.
        # Each batch has a different low-iron tint and reflection spread.
        slow=g.noise(coords,.684,1.18,-1510,-410,'热弯残差')
    normal=g.bump(slow,.33 if corner else .28,.036 if corner else .028,-1140,20,'玻璃微扰')
    fres=g.node('Fresnel',-880,280,'掠射角反射')
    g.set(fres.inputs['Normal'],normal)
    g.set(fres.inputs['IOR'],1.52)
    fact=g.remap(fres.outputs[0],.042,1.,1.-trans,1.,-640,300)
    diffuse=g.node('BsdfTransparent',-450,0,'窗后实景透射')
    diffuse.inputs[0].default_value=(.73,.90,.89,1.)
    gloss=g.node('BsdfAnisotropic',-434,-215,'冷色镀膜反射')
    g.set(gloss.inputs['Color'],(.19+.055*pane,.26+.066*pane,.29+.074*pane,1.))
    g.set(gloss.inputs['Roughness'],.038+.010*pane)
    if corner:
        g.set(gloss.inputs['Color'],((.407,.587,.646,1.),(.465,.62,.698,1.),(.528,.681,.778,1.))[pane-2])
        g.set(gloss.inputs['Roughness'],(.046,.034,.028)[pane-2])
        diffuse.inputs[0].default_value=(.32,.55,.586,1.)
    # Rain films interrupt the reflected skyline over many panes. Long,
    # draining streaks vary independently of the low-frequency bow. The
    # colour of a transmitted ray stays tied to the body tint of this pane.
    runoff=g.vec('MULTIPLY',coords,(1.,1.,.091),-1720,-890)
    stream=g.noise(runoff,2.68,3.3,-1480,-886,'雨痕')
    dust=g.noise(coords,.225,3.42,-1480,-1150,'清洗后残留')
    trail=g.op('MULTIPLY',stream,dust,-1245,-885)
    dirt=g.remap(trail,.253,.477,0.,1.,-1012,-880)
    dirt.node.interpolation_type='SMOOTHERSTEP'
    rough=gloss.inputs['Roughness'].default_value
    g.set(gloss.inputs['Roughness'],g.remap(dirt,0.,1.,rough*.71,rough+.112,-774,-904))
    coat=tuple(gloss.inputs['Color'].default_value)
    g.set(gloss.inputs['Color'],g.mix(coat,(.72,.77,.79,1.),dirt,-735,-1150,'MULTIPLY'))
    # Dust adds a diffuse lobe, visible even across unlit classrooms.
    veil=g.node('BsdfDiffuse',-288,-725,'玻璃落尘')
    g.set(veil.inputs[0],(.166,.151,.116,1.))
    frac=g.remap(dirt,0.,1.,.002,.051,-521,-934)
    layer=g.node('MixShader',-65,-306,'污染覆盖率')
    g.set(layer.inputs[0],frac)
    g.set(layer.inputs[1],gloss.outputs[0]);g.set(layer.inputs[2],veil.outputs[0])
    g.set(gloss.inputs['Normal'],normal)
    mix=g.node('MixShader',-96,40,'中空玻璃')
    g.set(mix.inputs[0],fact)
    g.set(mix.inputs[1],diffuse.outputs[0]);g.set(mix.inputs[2],layer.outputs[0])
    out=g.node('OutputMaterial',180,40)
    g.set(out.inputs[0],mix.outputs[0])
    if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'


def pane_mask(layer, pidu=False):
    """First-surface coverage for the mist pass. Never used for colour."""
    name='PD glazing' if pidu else 'YB glazing'
    if not layer.aovs.get(name):
        mask=layer.aovs.add()
        mask.name=name
        mask.type='VALUE'
    for m in bpy.data.materials:
        if not m.node_tree or not m.name.startswith(('glass','room_lobby_pane','room_lobby_door',
                                                     'yb_cornercoat','yb_glasscap','lake_screen',
                                                     'pd_glass','pd_city_win','pd_lib_glass',
                                                     'pd_clear_glass','pd_changhong_glass',
                                                     'pd_teal_glass','pdi_glass')):
            continue
        nt=m.node_tree
        if any(n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name==name for n in nt.nodes):
            continue
        write=nt.nodes.new('ShaderNodeOutputAOV')
        write.aov_name=name
        write.label='幕墙表面覆盖率'
        write.location=(680,-680)
        write.inputs['Value'].default_value=1.
    return name


def sheltered_surfaces(sc, *, atrium=False):
    """Keep outdoor aerosol off short indoor rays without flattening the view.

    The Cycles Mist pass also contains the effects of stochastic transparency.
    Even a dark frame a few metres from the lens can receive a bright outlier.
    Write the coverage of the sheltered surfaces themselves, at each sample.
    Exterior glazing and the water beyond are intentionally left out.
    """
    layer=sc.view_layers[0]
    name='YB shelter'
    if atrium and not layer.aovs.get(name):
        # At the library entrance the rear curtain wall is 35–37 m away.
        # Outdoor mist should start beyond the enclosed air, even for the
        # door frames and ceiling trims shared with exterior buildings.
        # Only the world datablock is local. Its packed HDRIs stay shared.
        sc.world=sc.world.copy()
        sc.world.mist_settings.start=40.

    if not layer.aovs.get(name):
        mask=layer.aovs.add()
        mask.name=name
        mask.type='VALUE'
    # Transoms, tabletops and monitor casings are shared with other wings.
    interior_trim = ('yb_frame','yb_fins','yb_stacks','yb_rubber','yb_screen','silver')
    for m in bpy.data.materials:
        if not m.name.startswith(('room_', 'lib_', *interior_trim)) or m.name.startswith('room_lobby_pane'):
            continue
        nt=m.node_tree
        if not nt or any(n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name==name for n in nt.nodes):
            continue
        distance=nt.nodes.new('ShaderNodeCameraData')
        distance.location=(-66,-1010)
        falloff=nt.nodes.new('ShaderNodeMapRange')
        falloff.location=(128,-1010)
        falloff.label='室内近距空气'
        falloff.clamp=True
        # The far panes in the double-height lobby occupy the same samples
        # as dark mullions. Keep this response independent of scene order.
        within = (39.,54.) if m.name.startswith(('lib_', 'room_lobby_door_library', *interior_trim)) else (18.,38.)
        for socket,val in zip(list(falloff.inputs)[1:5],(*within,1.,0.)):
            socket.default_value=val
        nt.links.new(distance.outputs['View Distance'],falloff.inputs[0])
        write=nt.nodes.new('ShaderNodeOutputAOV')
        write.aov_name=name
        write.label='室内近距表面'
        write.location=(359,-1010)
        nt.links.new(falloff.outputs[0],write.inputs['Value'])
    # Keep the original strength socket and any curves on its input.
    tree=sc.compositing_node_group
    src=next(n for n in tree.nodes if n.type=='R_LAYERS')
    mix=next(n for n in tree.nodes if n.label=='远处空气散射')
    fac=next(s for s in mix.inputs if s.identifier=='Factor_Float')
    density=fac.links[0].from_node
    if density.inputs[0].links[0].from_node.label in ('室内外空气','中庭边缘空气散射'):return
    strength=density.inputs[0]
    invert=tree.nodes.new('ShaderNodeMath')
    invert.label='非室内表面'
    invert.location=(-646,-1107)
    invert.operation='SUBTRACT'
    invert.inputs[0].default_value=1.
    invert.use_clamp=True
    tree.links.new(src.outputs[name],invert.inputs[1])
    gate=tree.nodes.new('ShaderNodeMath')
    gate.label='室内外空气'
    gate.location=(-445,-1104)
    gate.operation='MULTIPLY'
    tree.links.new(strength.links[0].from_socket,gate.inputs[0])
    tree.links.new(invert.outputs[0],gate.inputs[1])
    factor=gate.outputs[0]
    if atrium:
        # The short depth of field puts opaque frame edges and distant rays
        # in the same pixel. Filter their air contribution in screen space,
        # using radiance as a guide. Never blur the colour or the reflection.
        air=tree.nodes.new('CompositorNodeBilateralblur')
        air.label='中庭边缘空气散射'
        air.location=(-220,-1104)
        air.inputs['Size'].default_value=4
        air.inputs['Threshold'].default_value=.015
        tree.links.new(factor,air.inputs['Image'])
        tree.links.new(src.outputs['Image'],air.inputs['Determinator'])
        factor=air.outputs[0]
    tree.links.new(factor,strength)


def optics(scene):
    """Per-pixel lens effects. Mist uses the actual antialiased camera distance."""
    if not hasattr(scene,'compositing_node_group'):return
    sc=scene
    sc.view_layers[0].use_pass_mist=True
    sc.view_layers[0].pass_alpha_threshold=.01
    pidu=scene.get('campus')=='pidu'
    mask=pane_mask(sc.view_layers[0],pidu)
    # Both terrains share the same true camera-depth transfer. Pidu's layer
    # of humid air covers the full 6 km context and has no mountain horizon.
    decay, strength, colour = (2.57, .79, (.73,.845,.98,1.)) if pidu else (
        _AIR_DECAY, _AIR_STRENGTH, _AIR_COLOUR)
    air_depth=4150. if pidu else _AIR_DEPTH
    world=sc.world
    world.mist_settings.start=22. if pidu else _AIR_START
    world.mist_settings.depth=air_depth
    world.mist_settings.falloff='LINEAR'
    tree=bpy.data.node_groups.new(('郫都' if pidu else '宜宾')+' · 镜头与空气透视','CompositorNodeTree')
    sc.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    def node(typ,label,x,y):
        n=tree.nodes.new(typ);n.location=(x,y);n.label=label
        return n
    def link(v,socket):
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,socket)
        else:socket.default_value=v
    def calc(op,a,b,x,y):
        n=node('ShaderNodeMath',op,x,y);n.operation=op
        link(a,n.inputs[0]);link(b,n.inputs[1])
        return n.outputs[0]
    render=node('CompositorNodeRLayers','三维底片',-1430,300)
    # Do not add stochastic transparent coverage back to a denoised beauty pass.
    # Guide subpixel depth smoothing by the colour edges in the camera result.
    blur=node('CompositorNodeBilateralblur','玻璃反射的深度稳定',-1254,-72)
    link(render.outputs['Mist'],blur.inputs['Image'])
    link(render.outputs['Image'],blur.inputs['Determinator'])
    blur.inputs['Size'].default_value=3
    blur.inputs['Threshold'].default_value=.17
    # A leaf and a distant mountainside can have nearly the same luminance
    # but different depths. Bilateral colour guidance alone leaks mountain
    # air across the leaf silhouette. Limit correction to a 12 m optical
    # path, with the unfiltered, antialiased distance as the anchor.
    delta=calc('SUBTRACT',blur.outputs[0],render.outputs['Mist'],-1110,-458)
    delta=calc('MAXIMUM',delta,-12./air_depth,-916,-464)
    delta=calc('MINIMUM',delta,12./air_depth,-716,-461)
    held=calc('ADD',render.outputs['Mist'],delta,-1095,-703)
    # Transparent paths can end at any distance behind the pane. They
    # carry noisy coverage even after the beauty image is denoised.
    # Smooth only their *distance*, never reflections or raw image data.
    amount=calc('MULTIPLY',render.outputs[mask],3.,-1010,-939)
    amount=calc('MINIMUM',amount,1.,-831,-937)
    change=calc('SUBTRACT',blur.outputs[0],held,-652,-770)
    change=calc('MULTIPLY',change,amount,-474,-762)
    optical=calc('ADD',held,change,-277,-725)
    neg=calc('MULTIPLY',optical,-decay,-1050,-175)
    falloff=calc('POWER',2.7182818,neg,-868,-162)
    depth=calc('SUBTRACT',1.,falloff,-650,-130)
    density=calc('MULTIPLY',depth,strength,-424,-96)
    scatter=node('ShaderNodeMix','远处空气散射',-160,280)
    scatter.data_type='RGBA';scatter.clamp_factor=True
    def slot(s,key):return next(t for t in s if t.identifier==key)
    link(density,slot(scatter.inputs,'Factor_Float'))
    link(render.outputs['Image'],slot(scatter.inputs,'A_Color'))
    link(colour,slot(scatter.inputs,'B_Color'))
    sat=node('CompositorNodeHueSat','日光色彩',101,272)
    link(slot(scatter.outputs,'Result_Color'),sat.inputs['Image'])
    sat.inputs['Saturation'].default_value=.932 if pidu else 1.02
    bloom=node('CompositorNodeGlare','高光微溢',332,272)
    bloom.inputs['Type'].default_value='Fog Glow'
    bloom.inputs['Quality'].default_value='High'
    bloom.inputs['Threshold'].default_value=1.42
    bloom.inputs['Strength'].default_value=.065
    bloom.inputs['Size'].default_value=.23
    link(sat.outputs[0],bloom.inputs[0])
    lens=node('CompositorNodeLensdist','镜头边缘',575,272)
    link(bloom.outputs[0],lens.inputs[0])
    lens.inputs['Distortion'].default_value=.0
    lens.inputs['Dispersion'].default_value=.0
    lens.inputs['Fit'].default_value=True
    out=node('NodeGroupOutput','底片输出',805,272)
    link(lens.outputs[0],out.inputs[0])
    sc.render.use_compositing=True
    if pidu:return  # The Pidu edit sets focus from its own positions.
    cam=sc.camera.data
    cam.dof.use_dof=True
    cam.dof.aperture_fstop=8.0
    cam.dof.aperture_blades=9
    for i,(a,b) in enumerate([(962,781),(485,418),(35,29),(35,25),(57,50),(132,108),(87,69),(110,155)]):
        for frame,dist in ((1+i*180,a),(180+i*180,b)):
            cam.dof.focus_distance=dist
            cam.dof.keyframe_insert('focus_distance',frame=frame)


def apply(scene,quality='final',hour=10.1):
    daylight(scene,hour)
    for m in bpy.data.materials:
        if m.name.startswith(('glass_room','yb_cornercoat')):glass(m)
        elif m.name=='mountain':reflected_air(m)
        elif m.name in _SCANS:scans(m)
    if quality=='movie':
        scene.cycles.sample_clamp_direct=3.8
    optics(scene)
    if abs(hour-10.1)<.001:
        day_cycle(scene)
    scene['lighting']='Kloofendal 48d Partly Cloudy Pure Sky / Poly Haven / CC0, sun in local AEQD coordinates'

# Values in metres. Coordinates are part of editable geometry, not a camera projection.
_SCANS = {
    'asphalt': ('asphalt_04',4.04,.63,.71,.65),
    'paving': ('concrete_tiles_02',2.72,2.75,.54,.86),
    'grass': ('grass_ground',2.51,1.42,.72,.83),
    'yb_sedge': ('grass_ground',2.51,1.39,.74,.81),
    'stone': ('concrete_wall_009',1.805,1.21,.28,.48),
    'concrete': ('concrete_wall_009',1.805,1.28,.45,.58),
    'cdtuf_panel': ('concrete_wall_009',1.805,2.34,.16,.19),
    'plaster': ('concrete_wall_009',1.805,2.55,.17,.28),
    'yb_lime': ('concrete_wall_009',1.805,1.96,.23,.36),
    'yb_sand': ('concrete_wall_009',1.805,1.86,.19,.34),
    'yb_ivory': ('concrete_wall_009',1.805,2.02,.17,.30)
}


def _cut_stone(g, tile, uv, albedo):
    """Match the six staggered columns in concrete_tiles_02, without drawing joints.

    The scan includes mortar and an uneven reveal. The analytic cell coordinates
    only modulate the face finish, tapering away from the actual photographed joint.
    tile is the (unwrapped) repeat coordinate. uv is in metres.
    """
    xy=g.node('SeparateXYZ',-3230,-3200,'实测扫描列和行')
    g.set(xy.inputs[0],tile)
    col=g.op('ADD',g.op('MULTIPLY',xy.outputs[0],6.,-3010,-2990),.5,-2820,-2990)
    row=g.op('SUBTRACT',g.op('MULTIPLY',xy.outputs[1],3.,-3010,-3330),.30,-2820,-3330)
    band=g.op('FLOOR',col,0.,-2630,-2790)
    # FRACT handles both signs of the metre grid, including west of the origin.
    half=g.op('FRACT',g.op('MULTIPLY',band,.5,-2440,-3090),0.,-2250,-3090)
    row=g.op('SUBTRACT',row,half,-2060,-3250)
    cell=g.node('CombineXYZ',-1560,-2950,'单块石材编号')
    g.set(cell.inputs[0],band)
    g.set(cell.inputs[1],g.op('FLOOR',row,0.,-1820,-3140))
    stock=g.node('TexWhiteNoise',-1350,-3010,'板块吸水率')
    g.set(stock.inputs['Vector'],cell.outputs[0])
    shade=g.remap(stock.outputs[0],0.,1.,.72,1.20,-1110,-2980)
    def finish(q,width,y):
        f=g.op('FRACT',q,0.,-1890,y)
        inside=g.op('MINIMUM',f,g.op('SUBTRACT',1.,f,-1680,y-100),-1490,y)
        return g.remap(inside,width,width*2.5,0.,1.,-1270,y)
    fade=g.op('MINIMUM',finish(col,.034,-3590),finish(row,.017,-3890),-1030,-3540)
    surface=g.mix((1.,1.,1.,1.),shade,fade,-810,-3220,label='离缝约十五毫米渐入')
    # Dark joints, chips and pinholes come only from the recorded albedo.
    luma=g.node('RGBToBW',-1690,-4290,'扫描石面与填料')
    g.set(luma.inputs[0],albedo)
    grime=g.remap(luma.outputs[0],.025,.078,1.,0.,-1460,-4290)
    fleck=g.noise(uv,24.6,3.,-1440,-4620,'矿物点和磨损')
    pits=g.remap(fleck,.256,.466,.59,1.,-1230,-4640)
    sediment=g.remap(g.noise(uv,.72,4.,-1450,-4960,'雨后泥尘'),.28,.74,.17,.73,-1230,-4990)
    dirt=g.op('MULTIPLY',grime,sediment,-1010,-4290)
    colour=g.mix(surface,pits,.86,-557,-3510,'MULTIPLY')
    colour=g.mix(colour,(.33,.27,.22,1.),dirt,-300,-3510,'MULTIPLY','排水与积灰')
    return colour, fleck, dirt


def _lawn_scan(g, uv, coord, amplitude=.68):
    """Break up the repeating lawn scan without cuts at cell boundaries.

    The three material maps must travel together. Work in metric UV and use
    just the low octave so the small clumps retain their shape. Offset Z to
    avoid sampling a lattice plane on the flat lawn. No camera or frame input.
    """
    pos = g.vec('ADD', uv, (0., 0., 19.71), -3010, -1980)
    patch = g.node('TexNoise', -2800, -1980, '草皮疏密 · 米制缓变')
    patch.inputs['Scale'].default_value = .31
    patch.inputs['Detail'].default_value = 0.
    g.set(patch.inputs['Vector'], pos)
    shift = g.vec('SUBTRACT', patch.outputs['Color'], (.5, .5, .5), -2550, -2070)
    shift = g.vec('MULTIPLY', shift, (amplitude, amplitude, 0.), -2340, -2070)
    return g.vec('ADD', coord, shift, -2120, -1890)


def scans(m):
    key,metres,boost,strength,bump=_SCANS[m.name]
    tree=m.node_tree
    g=Graph(tree)
    p=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    def incoming(s):
        return s.links[0].from_socket if s.is_linked else s.default_value[:]
    uv=g.node('TexCoord',-2400,-1350,'米制展开').outputs['UV']
    coord=g.vec('SCALE',uv,1/metres,-2170,-1350)
    if key=='grass_ground':
        coord=_lawn_scan(g,uv,coord)
    def texture(kind,y):
        im=bpy.data.images.load(str(ASSETS/f'{key}_{kind}_2k.jpg'),check_existing=True)
        if kind!='diff':im.colorspace_settings.name='Non-Color'
        node=g.node('TexImage',-1900,y,'Poly Haven · '+key+' '+kind)
        node.image=im
        g.set(node.inputs[0],coord)
        return node.outputs[0]
    albedo=texture('diff',-1080)
    rough=texture('rough',-1430)
    norm=texture('nor_gl',-1780)
    tint=g.vec('SCALE',albedo,boost,-1430,-1020)
    if key=='grass_ground':
        tint=g.vec('MULTIPLY',tint,(.61,1.29,.73),-1160,-1010)
    base=incoming(p.inputs['Base Color'])
    # Macro weathering and scanned microstructure. The two sets of brick seams
    # need a single bond. Use the survey paving at the scale of the larger pavers.
    if m.name=='paving':
        base=tuple(m.diffuse_color)
        patina=g.noise(uv,.162,5,-1290,-730,'广场排水色差')
        k=g.remap(patina,.22,.75,.66,1.12,-920,-784)
        base=g.vec('SCALE',base[:3],k,-688,-604)
        finish,grain,dirt=_cut_stone(g,coord,uv,albedo)

    colour=g.mix(base,tint,strength,-260,1130,label='扫描颜色与基层')
    # Soiling accumulates around upright edges. Vary the oxidation and
    # wetness on two different metre scales instead of repeating the scan.
    if key in ('grass_ground','concrete_tiles_02','asphalt_04'):
        breakup=g.noise(uv,.078,6,-1260,-2180,'排水与干湿差')
        field=g.remap(breakup,.25,.75,0.,1.,-1050,-2340)
        if key=='grass_ground':
            tones=g.mix((.34,.56,.44,1.),(1.47,1.15,1.08,1.),field,-770,-2420)
        else:
            tones=g.mix((.51,.53,.55,1.),(1.2,1.17,1.12,1.),field,-770,-2420)
        colour=g.mix(colour,tones,.74,-120,965,mode='MULTIPLY')
    if m.name in ('yb_lime','yb_ivory','yb_sand'):
        # Runoff follows gravity over horizontal panel joints. Object
        # coordinates keep a stain continuous around a folded corner.
        pos=g.node('TexCoord',-2080,-3540,'立面米制坐标').outputs['Object']
        z=g.node('SeparateXYZ',-1830,-3890)
        g.set(z.inputs[0],pos)
        fall=g.vec('MULTIPLY',pos,(4.32,4.58,.19),-1870,-3420)
        flow=g.noise(fall,1.77,4.1,-1650,-3420,'雨淋细纹')
        drip=g.remap(flow,.492,.728,0.,1.,-1440,-3370)
        low=g.remap(z.outputs['Z'],.17,2.41,.32,.063,-1470,-3720,'近地水溅')
        parapet=g.remap(z.outputs['Z'],33.,40.2,0.,.23,-1470,-3930,'檐口风化')
        density=g.op('ADD',low,parapet,-1220,-3660)
        intensity=g.op('MULTIPLY',density,drip,-948,-3510)
        colour=g.mix(colour,(.24,.23,.20,1.),intensity,17,712,mode='MULTIPLY')
    if m.name=='paving':
        colour=g.mix(colour,finish,1.,62,430,mode='MULTIPLY')
    elif key=='grass_ground':
        position=g.node('NewGeometry',-1600,-2800,'场地坐标').outputs['Position']
        drainage=g.noise(position,.032,6.,-1230,-2790,'地表持水量')
        wet=g.remap(drainage,.285,.69,0.,1.,-975,-2820)
        pigment=g.mix((1.38,1.05,.65,1.),(.26,.5,.4,1.),wet,-710,-2820)
        colour=g.mix(colour,pigment,.78,62,430,mode='MULTIPLY')
    ao=g.node('AmbientOcclusion',-590,-2670,'基脚与窗缘接触遮蔽')
    ao.samples=5
    ao.inputs['Distance'].default_value=1.17 if m.name in ('paving','grass','asphalt') else .58
    contact=g.remap(ao.outputs['AO'],.17,1.,.50 if m.name=='grass' else .27,1.,-345,-2436)
    colour=g.mix(colour,contact,.82,128,867,'MULTIPLY')
    g.set(p.inputs['Base Color'],colour)
    if m.name=='paving':
        roughness=g.remap(rough,.38,1.,.32,.78,-1000,-1410)
        roughness=g.op('ADD',roughness,g.op('MULTIPLY',dirt,.18,-799,-1560),-590,-1430)
    else:
        roughness=g.remap(rough,.45,1.,.32,.88,-1260,-1410)
    g.set(p.inputs['Roughness'],roughness)
    normal=g.node('NormalMap',-1320,-1850,'实物表面起伏')
    normal.space='TANGENT'
    g.set(normal.inputs['Strength'],bump);g.set(normal.inputs['Color'],norm)
    target=p.inputs['Normal']
    if target.is_linked and target.links[0].from_node.type=='BUMP' and key!='concrete_tiles_02':
        target=target.links[0].from_node.inputs['Normal']
    final_normal=normal.outputs['Normal']
    if m.name=='paving':
        pores=g.node('Bump',-760,-1850,'粒面磨耗')
        g.set(pores.inputs['Distance'],.00185)
        g.set(pores.inputs['Strength'],.48)
        g.set(pores.inputs['Normal'],final_normal)
        g.set(pores.inputs['Height'],grain)
        final_normal=pores.outputs['Normal']
    g.set(target,final_normal)


def day_cycle(scene):
    # Step between measured sun directions only at editorial cuts. This prevents
    # twenty minutes of shadow travel in a seven-second take.
    sun=scene.objects[SUN]
    nodes=scene.world.node_tree.nodes
    heading=nodes['YB solar azimuth']
    stretch=nodes['YB solar elevation'].inputs[1]
    from yibin_hours import HOURS
    for i,hour in enumerate(HOURS):
        d=_sun(hour)
        for frame in (1+i*180,180+i*180):
            sun.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
            sun.keyframe_insert('rotation_euler',frame=frame)
            sun.data.color=(1.,.92-.075*abs(hour-13.02)/4,.87-.215*abs(hour-13.02)/4)
            sun.data.keyframe_insert('color',frame=frame)
            heading.inputs['Angle'].default_value=_SKY_AZIMUTH-atan2(d.y,d.x)
            heading.inputs['Angle'].keyframe_insert('default_value',frame=frame)
            stretch.default_value=_solar_stretch(d)
            stretch.keyframe_insert('default_value',frame=frame)


def reflected_air(m):
    """Match the primary compositor haze on reflected mountain rays."""
    if m.name != 'mountain' or not m.node_tree:
        return
    tree=m.node_tree
    if tree.nodes.get('YB reflected mountain air'):
        return
    g=Graph(tree)
    ray=g.node('LightPath',-1140,-1690,'反射光程')
    path=g.remap(ray.outputs['Ray Length'],_AIR_START,_AIR_START+_AIR_DEPTH,
                 0.,1.,-915,-1580,'反射段空气距离')
    distance=g.op('MULTIPLY',path,-_AIR_DECAY,-675,-1580)
    k=g.op('POWER',2.7182818,distance,-465,-1580)
    k=g.op('SUBTRACT',1.,k,-255,-1580)
    k=g.op('MULTIPLY',k,_AIR_STRENGTH,-45,-1580)
    k.node.name='YB reflected air strength'
    # Glossy includes transmission through textured glazing in Cycles.
    # Keep this extra air path on reflections only. Otherwise a refracted
    # view puts a veil over the terrain but leaves its tree crowns clear.
    reflected=g.op('MULTIPLY',ray.outputs['Is Glossy Ray'],
                   ray.outputs['Is Reflection Ray'],-45,-1770)
    k=g.op('MULTIPLY',k,reflected,182,-1580)
    emit=g.node('Emission',371,-810,'远山散射')
    g.set(emit.inputs[0],_AIR_COLOUR)
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    mix=g.node('MixShader',680,132,'玻璃与湖面反射的山色')
    mix.name='YB reflected mountain air'
    g.set(mix.inputs[0],k)
    g.set(mix.inputs[1],out.inputs[0].links[0].from_socket)
    g.set(mix.inputs[2],emit.outputs[0])
    g.set(out.inputs[0],mix.outputs[0])
    out.location=(930,132)
    if hasattr(m,'cycles'):
        m.cycles.emission_sampling='NONE'
