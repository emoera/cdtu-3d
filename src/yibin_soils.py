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
           'plum':1.0,'bamboo':1.,'hedge':.72,'shrub':.75,'topiary':.71}
    for kind,x,y,z,a,s,*_ in plan['props']:
        if kind not in roots or abs(z)>.45:continue
        r=s*roots[kind]
        u=N/2+x/CELL
        v=N/2+y/CELL
        m=math.ceil(4.25*r/CELL)+1
        i,j=int(u),int(v)
        if min(i,j,N-1-i,N-1-j)<m:continue
        q=out[j-m:j+m+1,i-m:i+m+1]
        dist=(np.arange(i-m,i+m+1)+.5-u)**2+(np.arange(j-m,j+m+1)[:,None]+.5-v)**2
        d=dist*(CELL/r)**2
        np.maximum(q[:,:,0],np.clip(1.37-1.23*d,0,1),out=q[:,:,0])
        q[:,:,1]+=np.exp(-d*.21)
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
            medium=g.noise(pos,.065,3.,-1480,-4190,'草皮更新')
            dry=g.remap(medium,.488,.655,0.,1.,-1200,-4190)
            growth=g.mix((.79,.85,1.12,1.),(1.08,.895,1.05,1.),dry,-965,-4170)
            base=g.mix(base,growth,.92,472,1360,mode='MULTIPLY')
            shade=g.mix((1.,1.,1.,1.),(.31,.46,.38,1.),root,-770,-3720)
            base=g.mix(base,shade,.89,708,1350,mode='MULTIPLY')
            edge_loss=g.op('MULTIPLY',grime,.63,-942,-3890)
            bare=g.op('MAXIMUM',pit,edge_loss,-503,-3670)
            bare=g.op('MULTIPLY',bare,variation,-275,-3680)
            earth=g.mix((.028,.019,.009,1.),(.203,.106,.045,1.),noise,-650,-3970)
            result=g.mix(base,earth,bare,935,1320,label='踏损、树穴、残叶')
            # Earth and cut grass have low, broad reflection lobes.
            g.set(p.inputs['Specular IOR Level'],.254)
        else:
            tone=(.34,.31,.24,1.) if name=='asphalt' else (.38,.427,.33,1.)
            result=g.mix(base,tone,grime,630,1280,'MULTIPLY','雨水携尘')
        g.set(socket,result)
