"""Fractional cloud cover projected onto the valley in the same world metres."""
import bpy
from lookdev import Graph, SUN


def canopy(scene):
    # Non-uniform transmittance on the direct leg of the solar path. A single
    # optical sheet at a fixed elevation sketches the lower edge of cumulus.
    mesh=bpy.data.meshes.new('云底 · 透射场')
    mesh.from_pydata([(x,y,1480.) for x,y in ((-8500,-8500),(8500,-8500),(8500,8500),(-8500,8500))],[],[(0,1,2,3)])
    obj=bpy.data.objects.new('云底 · 仅计算光源衰减',mesh)
    scene.collection.objects.link(obj)
    obj.display_type='WIRE'
    obj.visible_camera=obj.visible_glossy=obj.visible_transmission=False
    obj.visible_diffuse=obj.visible_volume_scatter=False
    mat=bpy.data.materials.new('辐照度 · 山谷云隙')
    mesh.materials.append(mat)
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    g=Graph(nt)
    pos=g.node('NewGeometry',-1090,0,'世界坐标').outputs['Position']
    uv=g.vec('MULTIPLY',pos,(.72,1.42,1.),-875,0)
    n=g.noise(uv,.0033,3.35,-645,50,'积云厚度')
    k=g.remap(n,.355,.621,1.,.31,-376,96,'太阳光通过率')
    k.node.interpolation_type='SMOOTHERSTEP'
    # Homogeneous early light along University Road, with a deeper
    # late-afternoon contrast across the valley.
    if scene.objects[SUN].animation_data:
        for i,minimum in enumerate((.57,.78,.46,.33,.33,.45,.31,.52)):
            for f in (1+180*i,180+180*i):
                k.node.inputs[4].default_value=minimum
                k.node.inputs[4].keyframe_insert('default_value',frame=f)
    surface=g.node('BsdfTransparent',-74,130,'云下局部光强')
    g.set(surface.inputs[0],k)
    g.set(g.node('OutputMaterial',190,130).inputs[0],surface.outputs[0])


def foliage(scene):
    # Dry and young foliage change hue and translucency independently of
    # the places where a shared mesh was planted.
    mat=bpy.data.materials.get('Botany.sprigs')
    if not mat:return
    nt=mat.node_tree
    g=Graph(nt)
    shader=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    idx=g.node('ObjectInfo',-1620,570,'植株变异').outputs['Random']
    shift=g.mix((.58,.81,.79,1.),(1.09,1.04,.91,1.),idx,-1390,570)
    position=g.node('NewGeometry',-1660,780,'林下位置').outputs['Position']
    patch=g.noise(position,.058,3.2,-1450,850,'新梢')
    variety=g.remap(patch,.33,.67,0.,1.,-1210,875)
    field=g.mix((.50,.83,.80,1.),(1.09,1.035,.94,1.),variety,-950,830)
    tint=g.mix(shift,field,.85,-700,770,mode='MULTIPLY')
    base=g.mix(nt.nodes['sprigs'].outputs['Color'],tint,.94,-440,620,mode='MULTIPLY')
    hsv=g.node('HueSaturation',-260,580,'林下漫射')
    g.set(hsv.inputs['Color'],base)
    g.set(hsv.inputs['Hue'],.516)
    g.set(hsv.inputs['Saturation'],.84)
    g.set(hsv.inputs['Value'],.836)
    base=hsv.outputs[0]
    alpha=g.remap(nt.nodes['sprigs'].outputs['Alpha'],.15,.78,0.,1.,-300,-200)
    g.set(shader.inputs['Alpha'],alpha)
    g.set(shader.inputs['Specular IOR Level'],.125)
    g.set(shader.inputs['Roughness'],.78)
    g.set(shader.inputs['Base Color'],base)
    g.set(shader.inputs['Emission Color'],base)
    shader.inputs['Emission Strength'].default_value=.047


def install(scene):
    canopy(scene)
    aeration(scene)
    foliage(scene)
    for mat in bpy.data.materials:
        if mat.name not in {'room_led0','room_led1','room_spot'}:continue
        # Avoid clipping subpixel luminaires in the daytime exterior.
        shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Emission Strength'].default_value=3.6 if mat.name=='room_spot' else 1.27
    scene.objects[SUN].data.energy=7.05
    sky=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    sky.inputs[1].links[0].from_node.inputs[0].default_value=.705
    scene.view_settings.exposure=.425
    if scene.objects[SUN].animation_data:
        soft_light(scene,sky)
    # Distinct atmospheric conditions for early and late flights.
    tree=getattr(scene, 'compositing_node_group', None)
    if tree is None:return
    mix=next(n for n in tree.nodes if n.label=='远处空气散射')
    fac=next(s for s in mix.inputs if s.identifier=='Factor_Float')
    strengths=[fac.links[0].from_node.inputs[1]]
    mountain=bpy.data.materials.get('mountain')
    if mountain and mountain.node_tree:
        reflected=mountain.node_tree.nodes.get('YB reflected air strength')
        if reflected:
            strengths.append(reflected.inputs[1])
    for shot,k in enumerate((.153,.123,.226,.235,.245,.194,.26,.159)):
        for f in (1+shot*180,180+shot*180):
            for strength in strengths:
                strength.default_value=k
                strength.keyframe_insert(data_path='default_value',frame=f)
    sat=next(n for n in tree.nodes if n.label=='日光色彩')
    if scene.objects[SUN].animation_data:
        for i in range(8):
            for f in (1+i*180,180+i*180):
                sat.inputs['Saturation'].default_value=.94 if i in {3,4,6} else .962 if i in {0,1,7} else 1.035
                sat.inputs['Saturation'].keyframe_insert(data_path='default_value',frame=f)
    else:
        sat.inputs['Saturation'].default_value=1.06


def soft_light(scene,bg):
    from photography import ASSETS
    # A second full irradiance map supplies diffuse light, specular highlights,
    # sky and water reflections together. Changes take place at integer cuts.
    nt=scene.world.node_tree
    g=Graph(nt)
    overcast=g.node('TexEnvironment',-663,580,'Farm Field Pure Sky · Poly Haven CC0')
    overcast.image=bpy.data.images.load(str(ASSETS/'farm_field_puresky_4k.hdr'),check_existing=True)
    # The solar elevation correction belongs to the clear HDRI only.
    g.set(overcast.inputs[0],nt.nodes['YB solar azimuth'].outputs[0])
    mix=g.node('MixRGB',-124,437,'晴空与层云')
    g.set(mix.inputs[1],bg.inputs[0].links[0].from_socket)
    g.set(mix.inputs[2],overcast.outputs[0])
    g.set(bg.inputs[0],mix.outputs[0])
    sun=scene.objects[SUN].data
    for i in range(8):
        cloudy=i in {3,4,6}
        for frame in (1+i*180,180+i*180):
            mix.inputs[0].default_value=1. if cloudy else 0.
            mix.inputs[0].keyframe_insert('default_value',frame=frame)
            sun.energy=.49 if cloudy else 7.05
            sun.keyframe_insert('energy',frame=frame)
            sun.angle=.18 if cloudy else .01676
            sun.keyframe_insert('angle',frame=frame)


def rootbeds(plan, col, level):
    from yibin_rootbeds import build
    build(plan, col, level)


def aeration(scene=None):
    """Gravity waves from the three aerators, in lake coordinates and seconds."""
    from math import atan2,cos,sin,sqrt,tau
    mat=bpy.data.materials.get('water')
    if not mat or not mat.node_tree:return
    g=Graph(mat.node_tree)
    shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    origin=g.node('NewGeometry',-2210,-1240,'世界坐标').outputs['Position']
    # Lake UVs are world XY on the flat surface. Animated crest UVs were
    # set at mid-flight. Project them at their *current* position instead.
    plane = g.vec('MULTIPLY', origin, (1., 1., 0.), -2700, -1130)
    for node in list(mat.node_tree.nodes):
        if node.label == '米制 UV':
            for link in list(node.outputs['UV'].links):
                g.set(link.to_socket, plane)
    # Deep-water gravity waves with omega**2=g*k, from 12.2 to 72 cm.
    t=g.node('Value',-1810,-1720,'时间，秒').outputs[0]
    t.driver_add('default_value').driver.expression='(frame-1)/24.0'
    # Disperse wind waves even outside the aerators. A change of W alone in
    # a 4-D noise field evolves slowly and leaves wave crests fixed in XY.
    # Wind shear advects the short waves while the longer waves travel with
    # their own deep-water phase speeds. All quantities in metres / seconds.
    for node in list(mat.node_tree.nodes):
        if node.label not in ('横风波纹','交叉小波'):continue
        v=node.inputs['Vector']
        drift=(.105,-.72,0.) if node.label=='横风波纹' else (-.51,-.375,0.)
        travel=g.vec('SCALE',drift,t,-2350,1015 if drift[0]>0 else -80)
        pos=g.vec('ADD',v.links[0].from_socket,travel,-1925,940 if drift[0]>0 else -80)
        g.set(v,pos)
    # Refract the wavefronts slowly across wind patches. Avoid six uniformly
    # spaced ridges extending from shore to shore. The noise is evaluated
    # in metres, so different cameras and mirror rays see the same wave.
    wind=g.node('TexNoise',-3070,-2590,'湖面风向变化')
    wind.noise_dimensions='4D'
    g.set(wind.inputs['Vector'],origin)
    g.set(wind.inputs['Scale'],.139)
    g.set(wind.inputs['Detail'],2.)
    g.set(wind.inputs['W'],g.op('MULTIPLY',t,.131,-3240,-2800))
    bend=g.vec('MULTIPLY',wind.outputs['Color'],(.52,.713,0.),-2780,-2630)
    field=g.vec('ADD',origin,bend,-2460,-2620)
    # A narrow spectrum with mild angular and phase spreading. Keep slopes
    # small so Fresnel loss and glints respond to the actual view angle.
    ripple=None
    for j,(a,w,amp) in enumerate(((1.275,.72,.71),(1.73,.412,.52),
                  (1.51,.287,.41),(2.135,.215,.26),(.47,.172,.136),(.05,.122,.08))):
        y=-2560-j*400
        k=tau/w
        dot=g.vec('DOT_PRODUCT',field,(k*cos(a),k*sin(a),0.),-2110,y)
        speed=g.op('MULTIPLY',t,sqrt(k*9.81),-2090,y-141)
        angle=g.op('SUBTRACT',dot,speed,-1880,y)
        wave=g.op('SINE',angle,0,-1680,y)
        weight=g.op('MULTIPLY',wave,amp,-1460,y)
        ripple=weight if ripple is None else g.op('ADD',ripple,weight,-1230,y)
    strength=g.remap(wind.outputs['Fac'],.29,.694,.21,1.19,-1300,-5080)
    ripple=g.op('MULTIPLY',ripple,strength,-995,-4900)
    crest=g.bump(ripple,.61,.0043,-795,-2710,'斜风毛细波与重力波')
    g.set(crest.node.inputs['Normal'],shader.inputs['Normal'].links[0].from_socket)
    scene = scene or bpy.context.scene
    heads = [o for o in scene.objects if 'landing_xy_radius' in o]
    g.set(shader.inputs['Normal'], crest)
    g.set(shader.inputs['Coat Normal'], crest)
    if not heads:
        return

    from yibin_fountain import WIND
    from yibin_impact import response

    dist, wave, (impact, spread, eddies) = response(g, plane, t, heads)
    # Within the falling spray the wind spectrum loses energy. The waves
    # from individual landings can still cross the inner pool.
    live = g.remap(dist, 4.15, 7.49, 1., 0., -1190, -1810, '喷淋范围')
    live.node.interpolation_type = 'SMOOTHERSTEP'
    sheltered = g.op('MULTIPLY', live, .52, -930, -1820)
    calm = g.mix(crest, origin.node.outputs['Normal'], sheltered, -540, -2670,
                 label='喷淋区风浪衰减')
    # Project all effects on the same physical surface. Surface froth
    # travels downwind at about 22 cm/s, finer bubbles turn over faster.
    heading = heads[0].rotation_euler.z + atan2(WIND[1], WIND[0])
    travel = g.vec('SCALE', (-.22*cos(heading), -.22*sin(heading), 0.), t, -3880, -9050)
    flow = g.vec('ADD', plane, travel, -3650, -9050)
    rafts = g.noise(flow, 1.43, 1.5, -3390, -8980, '漂移与消散', .014)
    froth = g.noise(flow, 6.54, 1.65, -3390, -9340, '碎浪乳化', .0073)
    bubbles = g.noise(flow, 18.7, 1.2, -3390, -9720, '气泡破裂', .0039)
    # A sharp core at the measured impacts gives way to sparse moving
    # flecks. A dissipating wake can still disturb a reflection after the
    # last visible bubble has burst.
    zone = g.mix(impact, spread, .46, -2930, -8910, label='落点覆盖率')
    coverage = g.remap(rafts, .31, .645, .24, 1., -2930, -9150, '连片泡沫')
    porous = g.mix(froth, bubbles, .41, -2940, -9480)
    white = g.remap(porous, .405, .578, 0., 1., -2690, -9470, '细碎泡沫')
    cap = g.op('MULTIPLY', white, coverage, -2420, -9300)
    cap = g.op('MULTIPLY', cap, zone, -2200, -9220)
    # The opaque white plume is made up of air bubbles. It interrupts
    # transmission through the ripples, even at a grazing camera angle.
    cap = g.remap(cap, .003, .47, 0., .93, -1850, -9090, '泡沫散射')
    clear = shader.inputs['Transmission Weight']
    origin_weight = clear.links[0].from_socket if clear.is_linked else clear.default_value
    g.set(clear,g.op('MULTIPLY',origin_weight,g.op('SUBTRACT',1.,cap,-1620,-9100),-1400,-9080))
    paint = shader.inputs['Base Color']
    original = paint.links[0].from_socket if paint.is_linked else paint.default_value[:]
    g.set(paint, g.mix(original, (.56, .72, .71, 1.), cap, -690, -9000, label='曝气白沫'))
    pool = g.op('MULTIPLY', live, .36, -2910, -10090)
    rough = g.op('ADD', pool, g.mix(eddies, spread, .51, -2900, -10370), -2680, -10100)
    rough = g.op('MULTIPLY', rough, live, -2460, -10100)
    texture = g.mix(rough, cap, .43, -2090, -9750)
    g.set(shader.inputs['Roughness'], g.remap(texture, 0., 1., .066, .242, -1030, -9310))
    g.set(shader.inputs['Coat Roughness'], g.remap(texture, 0., 1., .075, .219, -1030, -9570))
    g.set(shader.inputs['Coat Weight'], g.remap(texture, 0., 1., .44, .07, -1030, -9800))
    swell = g.bump(g.op('MULTIPLY', wave, live, -996, -8190),
                   .92, .079, -740, -8200, '分簇落水与波列传播')
    g.set(swell.node.inputs['Normal'], calm)
    chop = g.op('SUBTRACT', porous, .5, -2410, -10500)
    scatter = g.op('MULTIPLY', chop, rough, -2100, -10290)
    local = g.bump(scatter, .91, .062, -410, -10220, '回溅扰动')
    g.set(local.node.inputs['Normal'], swell)
    g.set(shader.inputs['Normal'], local)
    g.set(shader.inputs['Coat Normal'], local)
