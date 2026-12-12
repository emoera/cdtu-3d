"""Metric, batched object builder for the Chengdu campus model. Blender 4.3+."""
from math import pi, sin, cos
import bpy
from mathutils import Vector
import os

BASE={
    'plaster':'#d8d4c7','concrete':'#aaa9a0','stone':'#afa99e','brick':'#955749',
    'darkbrick':'#605853','tile':'#56575b','glass':'#53737d','glass_dark':'#2f4149',
    'glass_light':'#93aaab','frame':'#434848','silver':'#a7aaac','steel':'#6d7778',
    'wood':'#996749','black':'#282b2d','white':'#eeede4','red':'#ad342e','gold':'#c79949',
    'sign':'#80251f','light':'#ffe5b3','rubber':'#272525','asphalt':'#575957',
    'paving':'#bdb8ae','grass':'#748458','soil':'#796247','water':'#3e6969'
}
def linear(c):
    if not isinstance(c,str): return tuple(c)[:3]+(1.,)
    c=c.lstrip('#')
    if len(c)==3:c=''.join(ch*2 for ch in c)
    rgb=[int(c[i:i+2],16)/255 for i in [0,2,4]]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb)+(1.,)
def material(name,base,rough=.62,metal=0):
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    p=next(node for node in m.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
    rgba=linear(base)
    m.diffuse_color=rgba
    for k,v in [('Base Color',rgba),('Roughness',rough),('Metallic',metal)]:p.inputs[k].default_value=v
    if name.startswith('glass'):
        p.inputs['Roughness'].default_value=.135
        p.inputs['Metallic'].default_value=.36
        p.inputs['Coat Weight'].default_value=.46
        p.inputs['IOR'].default_value=1.51
    if name=='light':
        p.inputs['Emission Color'].default_value=rgba
        p.inputs['Emission Strength'].default_value=.42
    return m
def base_palette():
    for name,hex_ in BASE.items():
        metal={'steel':.76,'gold':.74,'silver':.81,'frame':.48}.get(name,0.)
        material(name,hex_,.14 if name=='water' else .34 if metal else .74,metal)
def font():
    for f in bpy.data.fonts:
        if f.name=='CDTU CJK':return f
    for p in (os.getenv('CDTU_FONT',''),os.path.join(os.path.dirname(__file__),'..','assets','fonts','CampusNotice.otf'),'/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','/System/Library/Fonts/PingFang.ttc','C:/Windows/Fonts/msyh.ttc'):
        if p and os.path.isfile(p):
            f=bpy.data.fonts.load(p)
            f.name='CDTU CJK'
            return f
    return bpy.data.fonts.get('Bfont')

def planar_uv(mesh):
    """Planar UVs in metres on each of the three principal planes."""
    import numpy as np
    count=len(mesh.loops)
    if not count:return
    verts=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',verts)
    inds=np.empty(count,'i')
    mesh.loops.foreach_get('vertex_index',inds)
    verts=verts.reshape(-1,3)[inds]
    normals=np.empty(len(mesh.polygons)*3,'f')
    mesh.polygons.foreach_get('normal',normals)
    size=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('loop_total',size)
    axes=np.repeat(np.abs(normals.reshape(-1,3)).argmax(axis=1),size)
    uv=np.stack((np.where(axes==0,verts[:,1],verts[:,0]),np.where(axes==2,verts[:,1],verts[:,2])),axis=-1)
    layer=mesh.uv_layers.get('UVMap') or mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',uv.ravel())

class Kit:
    def __init__(self,name='Part',collection=None,lod=0,parent=None,uv=True):
        self.name=name
        self.collection=collection if collection is not None else bpy.context.scene.collection
        self.parent=parent
        self.lod=lod
        self.uv=uv
        self.objects=[]
        self._clear()
    def _clear(self):
        self.v=[];self.f=[];self.indices=[];self.slots={};self.print_uv={}
    def define(self,name,hexcolor,rough=.62,metal=0):
        return material(name,hexcolor,rough,metal)
    def mat(self,name):
        if not isinstance(name,str):return name
        m=bpy.data.materials.get(name)
        if not m:
            if name in BASE:base_palette();m=bpy.data.materials.get(name)
            elif name.startswith('#'):m=material(name,name)
            else:raise KeyError('Missing material '+name)
        return m
    def link(self,obj):
        if obj.name not in self.collection.objects:self.collection.objects.link(obj)
        if self.parent is not None:obj.parent=self.parent
        self.objects.append(obj)
        return obj
    def mesh(self,verts,faces,mat):
        start=len(self.v)
        self.v.extend(tuple(p) for p in verts)
        i=self.slots.setdefault(mat,len(self.slots))
        for f in faces:
            self.f.append(tuple(start+j for j in f))
            self.indices.append(i)
    def face(self,verts,mat):
        self.mesh(verts,[range(len(verts))],mat)
    def box(self,center,size,mat,rot=0):
        x,y,z=center; a,b,c=[abs(v)*.5 for v in size]
        s,t=sin(rot),cos(rot)
        v=[(x+u*t-v*s,y+u*s+v*t,z+w) for w in (-c,c) for u,v in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        self.mesh(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def cylinder(self,center,radius,depth,mat,n=12,r2=None):
        x,y,z=center
        self.rod((x,y,z-depth/2),(x,y,z+depth/2),radius,mat,n,r2)
    def rod(self,p0,p1,radius,mat,n=8,r2=None):
        p,q=Vector(p0),Vector(p1)
        d=(q-p).normalized()
        if not d.length_squared:return
        u=d.orthogonal().normalized()
        v=d.cross(u)
        n=max(3,int(n))
        rings=[u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
        verts=[p+radius*t for t in rings]
        faces=[tuple(reversed(range(n)))]
        if r2==0:
            verts.append(q)
            faces.extend((i,(i+1)%n,n) for i in range(n))
        else:
            verts.extend(q+(radius if r2 is None else r2)*t for t in rings)
            faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
            faces.append(tuple(range(n,n*2)))
        self.mesh(verts,faces,mat)
    def sphere(self,center,radii,mat,n=12,rings=6):
        x,y,z=center
        a,b,c=(radii,radii,radii) if isinstance(radii,(float,int)) else radii
        verts=[(x,y,z-c)]
        faces=[]
        for j in range(1,rings):
            v=pi*(j/rings-.5)
            for i in range(n):
                u=2*pi*i/n
                verts.append((x+a*cos(u)*cos(v),y+b*sin(u)*cos(v),z+c*sin(v)))
                last=(j-1)*n+1; k=last+i; m=last+(i+1)%n
                faces.append((0,m,k) if j==1 else (k-n,m-n,m,k))
                if j==rings-1:faces.append((k,m,last+n))
        verts.append((x,y,z+c))
        self.mesh(verts,faces,mat)
    def text(self,body,loc,size,mat,rot=0,depth=.015):
        t=bpy.data.curves.new(str(body)[:40],type='FONT')
        t.body=str(body);t.size=size;t.align_x='CENTER';t.align_y='CENTER'
        t.extrude=depth*.5;t.resolution_u=4;t.font=font()
        t.materials.append(self.mat(mat))
        o=bpy.data.objects.new(str(body)[:40],t);o.location=loc;o.rotation_euler=(pi/2,0,rot)
        return self.link(o)
    def flush(self):
        if not self.f:return None
        m=bpy.data.meshes.new(self.name)
        m.from_pydata(self.v,[],self.f)
        for mat in self.slots:m.materials.append(self.mat(mat))
        m.polygons.foreach_set('material_index',self.indices)
        soft={i for i,mat in enumerate(m.materials) if mat.get('soft_fabric')}
        if soft:m.polygons.foreach_set('use_smooth',[i in soft for i in self.indices])
        m.update()
        if not self.lod and any(mat.name.startswith('room_bag_') for mat in m.materials):
            # On both close interior wings preserve structural corners,
            # but join the side normals of connected tubes, bottles, fans
            # and fittings. Per-material smoothing cannot distinguish a
            # barrel from the flat end cap of the same steel part.
            import numpy as np
            m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
            m.set_sharp_from_angle(angle=46*pi/180)
            m.update()
        if self.uv:planar_uv(m)
        if self.print_uv:
            layer=m.uv_layers.get('UVMap') or m.uv_layers.new(name='UVMap')
            for poly,coords in self.print_uv.items():
                for j,uv in zip(m.polygons[poly].loop_indices,coords):
                    layer.data[j].uv=uv
        o=self.link(bpy.data.objects.new(self.name,m))
        self._clear()
        return o
