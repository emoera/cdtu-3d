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
    aeration()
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
    tree=scene.compositing_node_group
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


def aeration():
    """Gravity waves from the three aerators, in lake coordinates and seconds."""
    from math import atan2,cos,sin,sqrt,tau
    from yibin_camera import world,YAW
    mat=bpy.data.materials.get('water')
    if not mat or not mat.node_tree:return
    g=Graph(mat.node_tree)
    shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    origin=g.node('NewGeometry',-2210,-1240,'世界坐标').outputs['Position']
    # Phase speed of a deep-water wave, omega**2=g*k. The spectrum covers
    # capillary-scale wind chop plus two 0.44 / 0.76 metre gravity-wave bands.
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
    from yibin_fountain import AERATORS,MEAN_T2,WATER,WIND,RIM,LOBES,rotation
    def centre(x,y):
        return world((x+WIND[0]*MEAN_T2,y+WIND[1]*MEAN_T2,WATER))
    dist=None
    for j,(x,y) in enumerate(AERATORS):
        distance=g.node('VectorMath',-1990,-990-164*j,'至喷头距离')
        distance.operation='DISTANCE'
        g.set(distance.inputs[0],origin);g.set(distance.inputs[1],centre(x,y))
        d=distance.outputs['Value']
        dist=d if dist is None else g.op('MINIMUM',dist,d,-1720,-960-170*j)
    # Mean landing band. Inward and outward fronts propagate from where
    # jets actually land, offset by wind and broadened by speed variance.
    landing=g.op('SUBTRACT',dist,RIM,-1590,-566)
    envelope=g.op('ABSOLUTE',landing,0,-1410,-572)
    inner=g.remap(envelope,.09,1.77,1.,0.,-1200,-542,'落点范围')
    inner.node.interpolation_type='SMOOTHERSTEP'

    # Inside the falling curtain, suppress both incoming wind normals.
    # Keep them intact outside the disturbed water at all three heads.
    sheltered=g.remap(dist,3.95,6.95,.89,0.,-1200,-1200,'喷淋区风浪衰减')
    sheltered.node.interpolation_type='SMOOTHERSTEP'
    calm=g.mix(crest,origin.node.outputs['Normal'],sheltered,-542,-2640)
    # A continuous fountain is not a single impulse. Sample asymmetric
    # groups of landings, each with independent bandwidth and lifetime.
    # Take the nearest aerator in *world* space so transmission/reflection
    # rays and an observer walking around the lake see the same crests.
    nearest=None
    for j,(x,y) in enumerate(AERATORS):
        site=centre(x,y)
        v=g.vec('SUBTRACT',origin,site,-4100,-7420-j*310)
        # Rotate back to the local head so that the jets and foam share
        # the same sources even when the head is turned in plan.
        turn=g.node('VectorRotate',-3920,-7420-j*310,'喷头局部方位')
        turn.rotation_type='Z_AXIS'
        g.set(turn.inputs[0],v)
        g.set(turn.inputs['Angle'],-YAW-rotation(y))
        d=g.vec('DOT_PRODUCT',v,v,-3900,-7690-j*310)
        valid=g.op('LESS_THAN',d,16.**2,-3700,-7420-j*310)
        vec=g.vec('SCALE',turn.outputs[0],valid,-3490,-7420-j*310)
        nearest=vec if nearest is None else g.vec('ADD',nearest,vec,-3300,-7420-j*310)
    result=impact=None
    for i,(azimuth,r0,wavelength) in enumerate(LOBES):
        y=-8440-494*i
        v=g.vec('SUBTRACT',nearest,(r0*cos(azimuth),r0*sin(azimuth),0.),-3170,y)
        d2=g.vec('DOT_PRODUCT',v,v,-2950,y)
        length=g.op('SQRT',d2,0.,-2740,y)
        patch=g.remap(length,.21,1.41,.98,0.,-2500,y+213,'落水簇')
        impact=patch if impact is None else g.op('MAXIMUM',impact,patch,-2290,y+210)
        fade=g.remap(length,.38,3.52+.52*cos(i*3.),1.,0.,-2510,y+78,'局部波衰减')
        fade.node.interpolation_type='SMOOTHERSTEP'
        # Gusts advect individual wave packets. Their phase speed varies
        # with wavelength and the strength of the source varies over time.
        phase=g.noise(origin,.69,1.86,-2810,y-179,'断续波列',.018+.002*i)
        drift=g.remap(phase,.278,.684,-.162,.165,-2520,y-194)
        moved=g.op('ADD',length,drift,-2280,y-120)
        k=tau/wavelength
        angle=g.op('MULTIPLY',moved,k,-2060,y-120)
        offset=g.op('MULTIPLY',t,sqrt(k*9.81),-2060,y-294)
        w=g.op('SUBTRACT',angle,offset,-1850,y-120)
        sine=g.op('SINE',w,0,-1670,y-120)
        group=g.remap(phase,.29,.62,.1,.97,-1680,y-320)
        a=g.op('MULTIPLY',fade,group,-1490,y+43)
        part=g.op('MULTIPLY',a,sine,-1280,y-81)
        result=part if result is None else g.op('ADD',result,part,-1070,y)
    # The ballistic impact zone stays at the jets. Foam surviving on the
    # surface drifts downwind and breaks into rafts larger than the bubbles.
    # Sample in world metres, so neighbouring heads see different patches.
    # Estimated surface drift ~.22 m/s, foam turnover ~2 s.
    heading=YAW+atan2(WIND[1],WIND[0])
    travel=g.vec('SCALE',(-.22*cos(heading),-.22*sin(heading),0.),t,-3090,-6060)
    flow=g.vec('ADD',origin,travel,-2870,-6060)
    rafts=g.noise(flow,.47,1.4,-2660,-6010,'漂移与消散',.047)
    coverage=g.remap(rafts,.458,.572,.022,1.,-2430,-6030,'连片泡沫')
    coverage.node.interpolation_type='SMOOTHERSTEP'
    curtain=g.mix(inner,impact,.865,-1980,-6230,label='落点覆盖率')
    churn=g.remap(dist,.25,3.29,.23,0.,-1990,-5950,'喷头附近扰动')
    zone=g.op('MAXIMUM',curtain,churn,-1740,-6020)
    # Residual spray continues to roughen the water where bubbles collapse.
    broken=g.remap(coverage,0.,1.,.41,1.,-1970,-5630,'泡沫消散后余波')
    rough=g.op('MULTIPLY',zone,broken,-1470,-5720)
    froth=g.noise(flow,3.08,2.4,-1870,-6470,'碎浪乳化',.014)
    bubbles=g.noise(flow,19.31,2.3,-1850,-6780,'气泡破裂',.006)
    porous=g.mix(froth,bubbles,.325,-1530,-6680)
    rms=g.remap(porous,.415,.617,.018,1.,-1290,-6310)
    foam=g.op('MULTIPLY',rms,coverage,-1100,-6360)
    cap=g.op('MULTIPLY',foam,zone,-878,-6170)
    paint=shader.inputs['Base Color']
    original=paint.links[0].from_socket if paint.is_linked else paint.default_value[:]
    g.set(paint,g.mix(original,(.56,.74,.73,1.),cap,-770,-5990,label='曝气白沫'))
    g.set(shader.inputs['Roughness'],g.remap(rough,0.,1.,.066,.32,-760,-6410))
    g.set(shader.inputs['Coat Roughness'],g.remap(rough,0.,1.,.075,.31,-760,-6610))
    g.set(shader.inputs['Coat Weight'],g.remap(rough,0.,1.,.44,.041,-760,-6810))
    scatter=g.op('MULTIPLY',rough,porous,-1130,-5720)
    local=g.bump(scatter,.91,.086,-772,-5710,'回溅扰动')
    g.set(local.node.inputs['Normal'],calm)
    live=g.remap(dist,6.,9.,1.,0.,-883,-9483)
    amp=g.op('MULTIPLY',live,result,-677,-9432)
    normal=g.bump(amp,.66,.0082,-292,-1132,'分簇落水与波列传播')
    g.set(normal.node.inputs['Normal'],local)
    g.set(shader.inputs['Normal'],normal);g.set(shader.inputs['Coat Normal'],normal)
