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
    strength=fac.links[0].from_node.inputs[1]
    for shot,k in enumerate((.153,.123,.226,.235,.245,.194,.26,.159)):
        for f in (1+shot*180,180+shot*180):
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
    clear=next(n for n in nt.nodes if n.type=='TEX_ENVIRONMENT')
    overcast=g.node('TexEnvironment',-663,580,'Farm Field Pure Sky · Poly Haven CC0')
    overcast.image=bpy.data.images.load(str(ASSETS/'farm_field_puresky_4k.hdr'),check_existing=True)
    g.set(overcast.inputs[0],clear.inputs[0].links[0].from_socket)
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


def rootbeds(plan,col,level):
    """Leaf litter, exposed soil, root flares and tufts in actual terrain."""
    if level==2:return
    from math import cos,sin,tau,hypot
    from random import Random
    from campuskit import Kit,material
    from botany import TREES
    b=Kit('林下 · 树穴 腐殖土与落叶',col,lod=level)
    palette=[material('泥土与枯落物 %02d'%i,colour,.95,0) for i,colour in enumerate(
        ['#3a3024','#49382b','#4a4630','#585638','#5a593d','#49542d','#747032','#788749','#775536','#936e39'])]
    rnd=Random(2314)
    g=rnd.uniform
    for k,x,y,z,a,scale,lod,seed in plan['props']:
        if k not in TREES or z<-.045 or z>.015 or hypot(x-111,y-2)>515:continue
        radius=g(.49,1.13)*scale
        sides=11
        vec=[(cos(a+tau*i/sides),sin(a+tau*i/sides)) for i in range(sides)]
        rings=[]
        for t,h in ((.38,.031),(.72,.017),(1.18,-.003)):
            r=[radius*t*g(.84,1.17) for _ in vec]
            rings.append([(x+i*d,y+j*d,h*g(.66,1.19)) for (i,j),d in zip(vec,r)])
        origin=(x,y,.04)
        for i in range(sides):
            b.face([origin,rings[0][i-1],rings[0][i]],rnd.choice(palette[:3]))
            for j in range(2):
                p,q=rings[j:j+2]
                b.face([p[i-1],q[i-1],q[i],p[i]],rnd.choice(palette[1+2*j:4+2*j]))
        for _ in range(14 if level else 27):
            t=g(0,tau);d=radius*g(.32,1.52)
            u=x+cos(t)*d;v=y+sin(t)*d
            w=g(.024,.064)
            if rnd.random()<.24:
                b.face([(u-w,v,.027),(u,v-w,.028),(u+w,v,.033),(u,v+w,.029)],rnd.choice(palette[-3:]))
                continue
            for _ in range(3):
                a=g(0,tau);i=cos(a)*w;j=sin(a)*w
                b.face([(u-j*.44,v+i*.44,-.004),(u+j*.4,v-i*.4,.001),(u+i*2,v+j*2,g(.052,.235))],rnd.choice(palette[4:8]))
    b.flush()


def aeration():
    """Gravity waves from the three aerators, in lake coordinates and seconds."""
    from math import tau,sqrt
    from yibin_camera import world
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
    from math import cos,sin
    for node in list(mat.node_tree.nodes):
        if node.label not in ('横风波纹','交叉小波'):continue
        v=node.inputs['Vector']
        drift=(.105,-.72,0.) if node.label=='横风波纹' else (-.51,-.375,0.)
        travel=g.vec('SCALE',drift,t,-2350,1015 if drift[0]>0 else -80)
        pos=g.vec('ADD',v.links[0].from_socket,travel,-1925,940 if drift[0]>0 else -80)
        g.set(v,pos)
    # A narrow spectrum with mild angular and phase spreading. Keep slopes
    # small so Fresnel loss and glints respond to the actual view angle.
    ripple=None
    for j,(a,w,amp) in enumerate(((1.275,.72,.71),(1.73,.412,.52),
                  (1.51,.287,.41),(2.135,.215,.26),(.47,.172,.136),(.05,.122,.08))):
        y=-2560-j*400
        k=tau/w
        dot=g.vec('DOT_PRODUCT',origin,(k*cos(a),k*sin(a),0.),-2110,y)
        speed=g.op('MULTIPLY',t,sqrt(k*9.81),-2090,y-141)
        angle=g.op('SUBTRACT',dot,speed,-1880,y)
        wave=g.op('SINE',angle,0,-1680,y)
        weight=g.op('MULTIPLY',wave,amp,-1460,y)
        ripple=weight if ripple is None else g.op('ADD',ripple,weight,-1230,y)
    crest=g.bump(ripple,.69,.0046,-795,-2710,'斜风毛细波与重力波')
    g.set(crest.node.inputs['Normal'],shader.inputs['Normal'].links[0].from_socket)
    g.set(shader.inputs['Normal'],crest)
    phase=g.noise(origin,.61,3.2,-2050,-1510,'打散落水环',.0031)
    error=g.op('MULTIPLY',phase,.165,-1830,-1550)
    dist=None
    for j,xy in enumerate([(45,116),(49,163),(65,197)]):
        distance=g.node('VectorMath',-1990,-990-164*j,'至喷头距离')
        distance.operation='DISTANCE'
        g.set(distance.inputs[0],origin);g.set(distance.inputs[1],world((*xy,-1.58)))
        d=distance.outputs['Value']
        dist=d if dist is None else g.op('MINIMUM',dist,d,-1720,-960-170*j)
    radius=g.op('ADD',dist,error,-1560,-1220)
    fade=g.remap(radius,3.,12.4,1.,0.,-1370,-920,'涟漪衰减')
    fade.node.interpolation_type='SMOOTHERSTEP'
    result=None
    for i,wavelength in enumerate((.44,.76)):
        k=tau/wavelength
        angle=g.op('MULTIPLY',radius,k,-1360,-1230-i*378)
        offset=g.op('MULTIPLY',t,sqrt(k*9.81),-1360,-1415-i*378)
        w=g.op('SUBTRACT',angle,offset,-1140,-1310-i*378)
        s=g.op('SINE',w,0,-963,-1310-i*378)
        result=s if result is None else g.op('ADD',result,s,-770,-1395)
    amp=g.op('MULTIPLY',fade,result,-528,-1239)
    normal=g.bump(amp,.79,.012,-292,-1132,'落水扰动与扩散')
    g.set(normal.node.inputs['Normal'],shader.inputs['Normal'].links[0].from_socket)
    g.set(shader.inputs['Normal'],normal);g.set(shader.inputs['Coat Normal'],normal)
