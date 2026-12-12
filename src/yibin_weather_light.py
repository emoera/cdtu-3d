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
    foliage(scene)
    scene.objects[SUN].data.energy=7.05
    sky=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    sky.inputs[1].links[0].from_node.inputs[0].default_value=.705
    scene.view_settings.exposure=.425
    # Distinct atmospheric conditions for early and late flights.
    tree=scene.compositing_node_group
    if tree is None:return
    mix=next(n for n in tree.nodes if n.label=='远处空气散射')
    fac=next(s for s in mix.inputs if s.identifier=='Factor_Float')
    strength=fac.links[0].from_node.inputs[1]
    for shot,k in enumerate((.265,.245,.265,.235,.245,.214,.273,.29)):
        for f in (1+shot*180,180+shot*180):
            strength.default_value=k
            strength.keyframe_insert(data_path='default_value',frame=f)
    sat=next(n for n in tree.nodes if n.label=='日光色彩')
    sat.inputs['Saturation'].default_value=1.105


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
