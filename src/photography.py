"""Physical light rig, glass, optics and aerial perspective for CDTU, Blender 5.2+."""
from pathlib import Path
from math import atan2, radians, sin, cos
import bpy
from lookdev import Graph, _sun, SUN

ASSETS=Path(__file__).resolve().parents[1]/'assets/realism'


def daylight(scene,hour=10.1):
    """Use a continuous 360-degree radiance field, plus the direct component."""
    world=scene.world
    world.node_tree.nodes.clear()
    g=Graph(world.node_tree)
    tc=g.node('TexCoord',-1160,280,'天球方向')
    heading=g.node('VectorRotate',-910,240,'依本地日照方位旋转')
    heading.rotation_type='Z_AXIS'
    g.set(heading.inputs[0],tc.outputs['Generated'])
    direction=_sun(hour)
    heading.inputs['Angle'].default_value=radians(-37.178)-atan2(direction.y,direction.x)
    sky=g.node('TexEnvironment',-670,240,'Farm Field Pure Sky · Poly Haven CC0')
    sky.image=bpy.data.images.load(str(ASSETS/'farm_field_puresky_4k.hdr'),check_existing=True)
    sky.interpolation='Linear'
    g.set(sky.inputs['Vector'],heading.outputs[0])
    light=g.node('Background',100,240,'漫射与云隙光')
    g.set(light.inputs[0],sky.outputs[0])
    # The diffuse integral of this soft sky is 1.368. Match incident skylight
    # independently of the camera's much brighter, forward-scattered veil.
    ray=g.node('LightPath',-665,-60,'相机与环境光路')
    glint=g.op('MULTIPLY',ray.outputs['Is Glossy Ray'],.21,-428,-140)
    step=g.op('MULTIPLY',ray.outputs['Is Camera Ray'],.83,-428,10)
    gain=g.op('ADD',step,glint,-240,-26)
    power=g.op('ADD',.292,gain,-86,-92)
    g.set(light.inputs[1],power)
    out=g.node('OutputWorld',390,240)
    g.set(out.inputs[0],light.outputs[0])
    sun=scene.objects[SUN]
    sun.data.energy=3.57
    sun.data.angle=radians(2.35)
    sun.data.color=(1.,.923,.82)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.22
    if hasattr(scene,'cycles'):
        scene.cycles.transparent_max_bounces=32
        scene.cycles.use_light_tree=True


def glass(m):
    """A thin, coated insulating unit. Interiors are modelled behind a single opening."""
    tr=m.node_tree
    tr.nodes.clear()
    g=Graph(tr)
    pane=int(m.name[len('glass_room')])
    trans=(.78,.665,.545,.43,.31)[pane]
    coords=g.node('NewGeometry',-1600,40,'玻璃位置').outputs['Position']
    slow=g.noise(coords,.37,2.1,-1400,40,'玻璃面轻微波曲')
    normal=g.bump(slow,.28,.028,-1140,20,'玻璃微扰')
    fres=g.node('Fresnel',-880,280,'掠射角反射')
    g.set(fres.inputs['Normal'],normal)
    g.set(fres.inputs['IOR'],1.52)
    fact=g.remap(fres.outputs[0],.042,1.,1.-trans,1.,-640,300)
    diffuse=g.node('BsdfTransparent',-450,0,'窗后实景透射')
    diffuse.inputs[0].default_value=(.73,.90,.89,1.)
    gloss=g.node('BsdfAnisotropic',-434,-215,'冷色镀膜反射')
    g.set(gloss.inputs['Color'],(.32+.032*pane,.46+.034*pane,.52+.038*pane,1.))
    g.set(gloss.inputs['Roughness'],.038+.010*pane)
    g.set(gloss.inputs['Normal'],normal)
    mix=g.node('MixShader',-96,40,'中空玻璃')
    g.set(mix.inputs[0],fact)
    g.set(mix.inputs[1],diffuse.outputs[0]);g.set(mix.inputs[2],gloss.outputs[0])
    out=g.node('OutputMaterial',180,40)
    g.set(out.inputs[0],mix.outputs[0])
    if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'


def optics(scene):
    """Per-pixel lens effects. Mist uses the actual antialiased camera distance."""
    if not hasattr(scene,'compositing_node_group'):return
    sc=scene
    sc.view_layers[0].use_pass_mist=True
    world=sc.world
    world.mist_settings.start=5.
    world.mist_settings.depth=2350.
    world.mist_settings.falloff='LINEAR'
    tree=bpy.data.node_groups.new('宜宾 · 镜头与空气透视','CompositorNodeTree')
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
    neg=calc('MULTIPLY',render.outputs['Mist'],-1.23,-1080,-175)
    falloff=calc('POWER',2.7182818,neg,-868,-162)
    depth=calc('SUBTRACT',1.,falloff,-650,-130)
    density=calc('MULTIPLY',depth,.48,-424,-96)
    scatter=node('ShaderNodeMix','远处空气散射',-160,280)
    scatter.data_type='RGBA';scatter.clamp_factor=True
    def slot(s,key):return next(t for t in s if t.identifier==key)
    link(density,slot(scatter.inputs,'Factor_Float'))
    link(render.outputs['Image'],slot(scatter.inputs,'A_Color'))
    link((.57,.70,.87,1.),slot(scatter.inputs,'B_Color'))
    sat=node('CompositorNodeHueSat','日光色彩',101,272)
    link(slot(scatter.outputs,'Result_Color'),sat.inputs['Image'])
    sat.inputs['Saturation'].default_value=.93
    bloom=node('CompositorNodeGlare','高光微溢',332,272)
    bloom.inputs['Type'].default_value='Fog Glow'
    bloom.inputs['Quality'].default_value='High'
    bloom.inputs['Threshold'].default_value=1.42
    bloom.inputs['Strength'].default_value=.065
    bloom.inputs['Size'].default_value=.23
    link(sat.outputs[0],bloom.inputs[0])
    lens=node('CompositorNodeLensdist','镜头边缘',575,272)
    link(bloom.outputs[0],lens.inputs[0])
    lens.inputs['Distortion'].default_value=.0028
    lens.inputs['Dispersion'].default_value=.00056
    lens.inputs['Fit'].default_value=True
    out=node('NodeGroupOutput','底片输出',805,272)
    link(lens.outputs[0],out.inputs[0])
    sc.render.use_compositing=True
    cam=sc.camera.data
    cam.dof.use_dof=True
    cam.dof.aperture_fstop=7.1
    cam.dof.aperture_blades=9
    for i,(a,b) in enumerate([(810,730),(485,418),(35,29),(27,16),(90,71),(132,108),(108,85),(249,342)]):
        for frame,dist in ((1+i*180,a),(180+i*180,b)):
            cam.dof.focus_distance=dist
            cam.dof.keyframe_insert('focus_distance',frame=frame)


def apply(scene,quality='final',hour=10.1):
    daylight(scene,hour)
    for m in bpy.data.materials:
        if m.name.startswith('glass_room'):glass(m)
        elif m.name in _SCANS:scans(m)
    optics(scene)
    scene['lighting']='Farm Field Pure Sky / Poly Haven / CC0, sun in local AEQD coordinates'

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
    'yb_lime': ('concrete_wall_009',1.805,2.45,.19,.32),
    'yb_ivory': ('concrete_wall_009',1.805,2.48,.17,.29)
}


def scans(m):
    key,metres,boost,strength,bump=_SCANS[m.name]
    tree=m.node_tree
    g=Graph(tree)
    p=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    def incoming(s):
        return s.links[0].from_socket if s.is_linked else s.default_value[:]
    uv=g.node('TexCoord',-2400,-1350,'米制展开').outputs['UV']
    coord=g.vec('SCALE',uv,1/metres,-2170,-1350)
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
    colour=g.mix(base,tint,strength,-260,1130,label='扫描颜色与基层')
    g.set(p.inputs['Base Color'],colour)
    roughness=g.remap(rough,.45,1.,.32,.88,-1260,-1410)
    g.set(p.inputs['Roughness'],roughness)
    normal=g.node('NormalMap',-1320,-1850,'实物表面起伏')
    normal.space='TANGENT'
    g.set(normal.inputs['Strength'],bump);g.set(normal.inputs['Color'],norm)
    target=p.inputs['Normal']
    if target.is_linked and target.links[0].from_node.type=='BUMP' and key!='concrete_tiles_02':
        target=target.links[0].from_node.inputs['Normal']
    g.set(target,normal.outputs['Normal'])
