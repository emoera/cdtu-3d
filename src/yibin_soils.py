"""Procedural soil and edge wear from the actual meshed ground plan.

The packed map contains distances and density, never photography. It is
projected by world metre on every relevant material, including reflections.
"""
import math
import numpy as np

N=2048
CELL=.5


def weights(plan):
    """Red = tree pits, green = rooting density, blue = kerb drainage."""
    out=np.zeros((N,N,4),np.float32)
    out[:,:,3]=1
    roots={'sapling':.86,'camphor':1.13,'ginkgo':1.02,'willow':1.26,
           'plum':1.0,'bamboo':1.,'hedge':.72,'shrub':.75,'topiary':.71,'shore_tree':.82}
    for kind,x,y,z,a,s,*_ in plan['props']:
        if kind not in roots or abs(z)>.45:continue
        r=s*roots[kind]
        u=N/2+x/CELL
        v=N/2+y/CELL
        m=math.ceil(4.25*r/CELL)+1
        i,j=int(u),int(v)
        if min(i,j,N-1-i,N-1-j)<m:continue
        q=out[j-m:j+m+1,i-m:i+m+1]
        dx=np.arange(i-m,i+m+1)+.5-u
        dy=np.arange(j-m,j+m+1)[:,None]+.5-v
        angle=math.radians(a)
        c,t=math.cos(angle),math.sin(angle)
        along=(c*dx+t*dy)*(CELL/r)
        across=(c*dy-t*dx)*(CELL/r)
        if kind=='hedge':
            # botany.Plant.hedge places stems in a row along local X.
            # Round the ends, letting turf return between planting trays.
            end=np.maximum(np.abs(along)-.91,0.)
            d=end**2+1.66*across**2
            pit=.54*np.exp(-3.6*d)
            shade=.73*np.exp(-.87*d)
        elif kind in ('bamboo','shrub'):
            # Culms and shrub stems occupy only the centre of each crown.
            # A soft core keeps sub-texel tufts from cutting discs in the lawn.
            d=(along+.11)**2+1.5*(across-.07)**2
            pit=.53*np.exp(-2.42*d)
            shade=.72*np.exp(-.46*((along-.16)**2+1.31*across**2))
        else:
            # At 0.5 m/texel the map can express thinning turf, but not the
            # soil at a trunk. That contact is on the actual mounded mesh.
            wear=(along-.21)**2+1.96*across**2
            pit=.27*np.clip(1.-wear,0,1)
            shade=.49*np.exp(-.24*((along+.24)**2+1.42*across**2))
        np.maximum(q[:,:,0],pit,out=q[:,:,0])
        q[:,:,1]+=shade
    # Compute only outside edges, not the internal triangulation seams.
    from collections import Counter
    for surf in plan['surfaces']:
        if surf['mat'] not in ('paving','asphalt','sandstone'):continue
        edges=Counter(tuple(sorted((e,f))) for face in surf['f'] for e,f in zip(face,face[1:]+face[:1]))
        v=np.asarray(surf['v'],float)/CELL+N/2-.5
        for (a,b),count in edges.items():
            if count!=1:continue
            dx,dy=v[b]-v[a]
            length=math.hypot(dx,dy)
            if length<1e-5:continue
            count=math.ceil(length/36)
            for k in range(count):
                x0,y0=v[a]+(v[b]-v[a])*k/count
                x1,y1=v[a]+(v[b]-v[a])*(k+1)/count
                i=max(0,int(min(x0,x1))-7)
                j=max(0,int(min(y0,y1))-7)
                i1=min(N,int(max(x0,x1))+9)
                j1=min(N,int(max(y0,y1))+9)
                if i>=i1 or j>=j1:continue
                X=np.arange(i,i1)-x0
                Y=np.arange(j,j1)[:,None]-y0
                t=np.clip((X*dx+Y*dy)/length**2,0,1/count)
                dist=np.sqrt((X-t*dx)**2+(Y-t*dy)**2)
                q=out[j:j1,i:i1,2]
                np.maximum(q,np.exp(-.73*dist),out=q)
    out[:,:,1]=1-np.exp(-out[:,:,1]*1.08)
    assert np.isfinite(out).all() and out.min()>=0 and out.max()<=1
    return out


def install(plan):
    import bpy
    from lookdev import Graph
    pixels=weights(plan)
    im=bpy.data.images.new('宜宾 · 根系与积水 · 0.5 m',width=N,height=N,alpha=False)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.pack()
    for name in ('grass','asphalt','paving'):
        m=bpy.data.materials.get(name)
        if m is None:continue
        g=Graph(m.node_tree)
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        socket=p.inputs['Base Color']
        base=socket.links[0].from_socket
        pos=g.node('NewGeometry',-2420,-3550,'土壤世界坐标').outputs['Position']
        uv=g.vec('SCALE',pos,1/(N*CELL),-2200,-3550)
        uv=g.vec('ADD',uv,(.5,.5,0),-1970,-3550)
        image=g.node('TexImage',-1750,-3550,'植株和路缘位置')
        image.image=im
        image.extension='CLIP'
        g.set(image.inputs[0],uv)
        comp=g.node('SeparateColor',-1440,-3550,'土壤分量')
        g.set(comp.inputs[0],image.outputs[0])
        pit,root,edge=comp.outputs[:3]
        noise=g.noise(pos,.71,4.7,-1730,-3950,'腐殖质聚集')
        variation=g.remap(noise,.29,.69,.34,1.14,-1420,-3900)
        grime=g.op('MULTIPLY',edge,variation,-1140,-3840)
        if name=='grass':
            # Grass is a mosaic of recovering shade lawns, worn and
            # water-limited patches. Texture scans alone average to a nearly
            # uniform colour in a drone footprint of 10 to 40 cm per pixel.
            # Spring mowing leaves faint bands where a reel has bent
            # the blades in opposite directions. Wet root zones and
            # rough margins disrupt those bands, as do overlapping passes.
            run=g.vec('DOT_PRODUCT',pos,(.936,-.352,0.),-2105,-4660)
            steer=g.noise(pos,.089,2.5,-2080,-4860,'修剪方向')
            drift=g.op('MULTIPLY',steer,.74,-1870,-4830)
            path=g.op('ADD',run,drift,-1660,-4740)
            phase=g.op('MULTIPLY',path,2.56,-1450,-4880)
            tilt=g.op('SINE',phase,0.,-1245,-4850)
            margin=g.op('MAXIMUM',root,edge,-1377,-5040)
            damp=g.remap(margin,.02,.92,.083,.004,-1130,-5070)
            tone=g.op('MULTIPLY',tilt,damp,-900,-4900)
            level=g.op('ADD',tone,1.,-672,-4900)
            base=g.mix(base,level,.88,380,1580,mode='MULTIPLY')
            medium=g.noise(pos,.108,4.7,-1480,-4190,'草皮更新')
            short=g.noise(pos,1.52,3.15,-1480,-4570,'新旧叶层')
            drying=g.op('MULTIPLY',medium,short,-1240,-4410)
            patch=g.remap(drying,.135,.375,.77,1.16,-1010,-4490)
            dry=g.remap(medium,.446,.704,0.,1.,-1200,-4190)
            growth=g.mix((.456,.779,.74,1.),(1.13,.928,.854,1.),dry,-965,-4170)
            varied=g.mix(growth,patch,.94,-724,-4287,mode='MULTIPLY')
            base=g.mix(base,varied,.93,472,1360,mode='MULTIPLY')
            # At aerial distances, neighbouring tufts are still legible
            # where the individual blades in the scan have averaged out.
            # Sparser growth exposes more litter within the root zone.
            tuft=g.noise(pos,3.74,2.3,-2260,-5320,'草丛疏密')
            gaps=g.remap(tuft,.351,.649,0.,1.,-2030,-5320)
            tint=g.mix((.68,.79,.84,1.),(1.32,1.21,1.08,1.),gaps,-1810,-5240)
            base=g.mix(base,tint,.91,694,1540,mode='MULTIPLY')
            litter=g.remap(gaps,0.,1.,.12,1.58,-1810,-5530)
            worn=g.op('MULTIPLY',pit,litter,-731,-5190)
            edge_loss=g.op('MULTIPLY',grime,.63,-942,-3890)
            bare=g.op('MAXIMUM',worn,edge_loss,-503,-3670)
            bare=g.op('MULTIPLY',bare,variation,-275,-3680)
            earth=g.mix((.028,.019,.009,1.),(.203,.106,.045,1.),noise,-650,-3970)
            base=g.mix(base,earth,bare,908,1500,label='踏损、树穴、残叶')
            shade=g.mix((1.,1.,1.,1.),(.31,.46,.38,1.),root,-770,-3720)
            result=g.mix(base,shade,.89,1120,1490,'MULTIPLY','林下草土遮蔽')
            if bpy.context.scene.get("Yibin look profile") in ("movie", "final"):
                import yibin_sward
                yibin_sward.plant(plan)
                result = yibin_sward.finish(g, p, pos, result, root, edge, noise, tuft)
            # Earth and cut grass have low, broad reflection lobes.
            g.set(p.inputs['Specular IOR Level'],.254)
        else:
            # Larger road repairs weather differently to individual slabs.
            # Keep the local scan normal and the cast shadows of the kerbs.
            age=g.noise(pos,.123,4.48,-1350,-4340,'干湿斑块')
            value=g.remap(age,.312,.66,.66,1.12,-1071,-4320)
            base=g.mix(base,value,.683,352,1060,mode='MULTIPLY')
            tone=(.34,.31,.24,1.) if name=='asphalt' else (.38,.427,.33,1.)
            # Fine runoff from the verge and local staining on the
            # pedestrian slabs. The mask follows real slab edges and
            # planting pits, and breaks up at the scale of the aggregate.
            stain=g.noise(pos,.297,4.32,-1450,-4850,'表层晾干')
            wet=g.remap(stain,.534,.656,0.,1.,-1210,-4860)
            streak=g.op('MULTIPLY',wet,grime,-945,-4820)
            weather=g.remap(streak,0.,.62,1.,.53,-697,-4790)
            value=g.op('MULTIPLY',weather,value,-440,-4730)
            if name=='paving':
                # A change in slab batch is legible over several metres.
                # Piece-by-piece variation is already in the scan and
                # the mortar generator, with the same 0.68 m bond.
                t=g.vec('MULTIPLY',pos,(.95,.341,0),-1870,-5200)
                weather=g.noise(t,.487,1.17,-1590,-5230,'铺装批次')
                group=g.remap(weather,.435,.617,.852,1.049,-1350,-5220)
                value=g.op('MULTIPLY',group,value,-890,-5210)
            base=g.mix(base,value,.762,490,1510,mode='MULTIPLY')
            result=g.mix(base,tone,grime,630,1280,'MULTIPLY','雨水携尘')
            if name=='asphalt':
                import yibin_turning
                result=yibin_turning.finish(plan,g,p,pos,result)
        g.set(socket,result)

    # Keep the shared lawn intact. Apply the extra humus shading only
    # to the raised ground, after the lawn scans and wear are in place.
    from yibin_rootbeds import finish
    finish()
    from yibin_meadow import finish_apron
    finish_apron()


def sport_finishes():
    """Metric granules, areas of accumulated dirt and sun bleaching.

    Durable markings and equipment retain their original geometry, dimensions
    and cast shadows. Only the exposed playing surface is modified.
    """
    import bpy
    from lookdev import Graph
    for surface in ('sprint','sprintborder','apron','west','east','netball',
                    'key','turf1','turf2','surround','membrane','roof'):
        m=bpy.data.materials.get('ys_'+surface)
        if not m or not m.node_tree:continue
        g=Graph(m.node_tree)
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        pos=g.node('NewGeometry',-1720,860,'宜宾 · 室外运动面层').outputs['Position']
        grass=surface in ('turf1','turf2')
        canopy=surface in ('membrane','roof')
        tint=p.inputs['Base Color'].default_value[:]
        if grass:
            tint=tuple(c*k for c,k in zip(tint,(.635,.82,.954,1.)))
        elif surface=='east':
            tint=tuple(c*k for c,k in zip(tint,(.72,.78,.89,1.)))
        fade=g.noise(pos,.09,4.6,-1460,740,'曝晒和局部磨损')
        dirt=g.noise(pos,.38,3.8,-1460,415,'积尘与水垢')
        opacity=g.remap(fade,.34,.64,.015,.36 if not canopy else .185,-1200,790)
        weathered=g.mix(tint,(.32,.275,.185,1.) if grass else (.39,.387,.371,1.),
                        opacity,-934,736,label='面层褪色')
        factor=g.remap(dirt,.28,.64,.53,.995,-1000,420)
        mix=g.mix(weathered,factor,.8,-683,677,'MULTIPLY','风蚀')
        ao=g.node('AmbientOcclusion',-929,75,'围网及器械周边积尘')
        ao.samples=4
        ao.inputs['Distance'].default_value=1.1
        mix=g.mix(mix,ao.outputs['AO'],.74,-375,697,'MULTIPLY')
        g.set(p.inputs['Base Color'],mix)
        if not canopy:
            granules=g.noise(pos,28. if grass else 112.,2.8,-1200,-344,'颗粒肌理')
            rough=g.remap(granules,.24,.74,.57,.93,-712,-245)
            g.set(p.inputs['Roughness'],rough)
            g.set(p.inputs['Normal'],g.bump(granules,.56,.015 if grass else .0028,-445,-462))
