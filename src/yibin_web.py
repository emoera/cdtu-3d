"""Yibin-only, reversible detail pass for the 30 m web terrain and static GLB.

Keep geometry on the same survey grid as the film. Build the front
clerestories and recessed curtain walls in building-local coordinates.
Hillside stems use the DSM triangle underneath them.
"""
from contextlib import contextmanager
import json
from math import cos, floor, sin, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np

from campuskit import Kit
import yibin_facades
import yibin_landmarks
import yibin_ridge
import yibin_ridge_wood
import yibin_web_reeds

DATA = Path(__file__).resolve().parents[1] / 'data/yibin'
TERRAIN = '宜宾 · 远山与地形 GLO-30'


class LibraryKit(Kit):
    """Recessed front glazing, atrium mullions and daylight at the openings."""

    def __init__(self, name, collection, depth):
        super().__init__(name, collection, lod=2, uv=False)
        self.front = -depth/2
        self.runs = []
        self.define('yb_reveal','#4d5250',.75)
        self.define('yb_blind','#a9a894',.81)

    def face(self, verts, mat):
        # Harvest the actual stone courses from _tiles, including the clipped
        # end tiles and stagger. No duplicate table of window positions.
        if (mat in yibin_landmarks._FACE and self.runs and len(verts)==4
                and all(abs(v[1]-self.front)<1e-5 for v in verts)):
            x0,_,lo = verts[0]
            x1,_,hi = verts[2]
            if x1>x0 and hi>lo:
                self.runs[-1]['rows'].setdefault((lo,hi),[]).append((x0,x1))
                return super().box(((x0+x1)/2,self.front+.123,(lo+hi)/2),
                                   (x1-x0,.246,hi-lo),mat)
        return super().face(verts,mat)

    def clerestories(self):
        """Detail the voids left between the original alternating stone panels."""
        rng = Random(72186)
        y = self.front
        count = 0
        for run in self.runs:
            for (lo,hi),tiles in run['rows'].items():
                mid_z = (lo+hi)*.5
                tiles.sort()
                starts = [run['left']]+[x1 for _,x1 in tiles]
                stops = [x0 for x0,_ in tiles]+[run['right']]
                for left,right in zip(starts,stops):
                    w = right-left
                    if w<.072:
                        continue
                    count += 1
                    x = (left+right)/2
                    # Stone returns above and below, a recessed mullion and
                    # a pair of slightly non-coplanar sealed glazing units.
                    super().box((x,y+.225,lo+.016),(w,.518,.045),'yb_fins')
                    super().box((x,y+.342,hi-.021),(w,.293,.056),'yb_frame')
                    super().box((x,y+.405,mid_z),(.052,.164,hi-lo),'yb_frame')
                    for u in (left,right):
                        super().box((u,y+.349,mid_z),(.042,.248,hi-lo),'yb_edge')
                    for p,q in ((left,x),(x,right)):
                        pane = 'glass_room'+str(rng.choice((0,1,1,2,2,3,3,4)))
                        d = y+.462+rng.uniform(-.012,.012)
                        super().face([(p,d,lo),(q,d,lo),(q,y+.462,hi),(p,y+.462,hi)],pane)
                    if rng.random()<.22:
                        drop = rng.uniform(.22,.93)*(hi-lo)
                        super().box((x,y+.65,hi-drop/2),(w,.035,drop),
                                    rng.choice(('yb_drape','yb_blackout','yb_blind')))
        if not count:
            raise ValueError('Missing library front window courses')
        print('CDTU | library facade openings',count,flush=True)

    def _slot(self, center, size):
        """The pair of horizontal stone slots and the entrance below them."""
        x,y,z = center
        w,_,h = size
        n = max(1,round(w/1.42))
        dx = w/n
        super().box((x,y+.215,z),(w,.056,h),'yb_reveal')
        rng = Random(round(z*100))
        for i in range(n):
            a = x-w*.5+dx*i
            b = a+dx
            super().box((a,y-.06,z),(.086,.182,h),'yb_frame')
            bottom,top = z-h/2,z+h/2
            v = y-.058+rng.uniform(-.008,.008)
            super().face([(a,v,bottom),(b,v,bottom),(b,y-.06,top),(a,y-.06,top)],
                         'glass_room'+str(rng.randrange(4)))
            if z>h and rng.random()<.31:
                drop = rng.uniform(.3,.79)*h
                super().box((a+.5*dx,y+.084,top-drop/2),(dx-.08,.027,drop),'yb_drape')
        super().box((x,y-.076,z+.21*h),(w,.112,.082),'yb_fins')

    def box(self, center, size, mat, rot=0):
        w, d, h = size
        x, y, z = center
        if abs(rot)<1e-6:
            if mat=='glass_yb_blue' and abs(d-.10)<1e-5 and abs(y-self.front-.29)<1e-5:
                self.runs.append({'left':x-w/2,'right':x+w/2,'rows':{}})
                return super().box((x,y+.745,z),size,'yb_reveal')
            if (mat=='yb_lime' and abs(d-.231)<1e-5 and self.runs
                    and abs(y-self.front-.109)<1e-5):
                run = self.runs[-1]
                if abs(x-w/2-run['left'])<1e-5:
                    run['left'] = x+w/2
                if abs(x+w/2-run['right'])<1e-5:
                    run['right'] = x-w/2
            if mat=='glass_yb_blue' and abs(d-.12)<1e-5 and 0<y-self.front<2.3:
                return self._slot(center,size)
        if mat != 'glass_yb_lake' or h < 7 or abs(d-.12) > 1e-5:
            return super().box(center, size, mat, rot)
        # Use the same outside face as the replaced solid. Each window
        # has its own offset in depth and lean up to 7 mm at the sill.
        c, s = cos(rot), sin(rot)

        def pt(u, v, a):
            return x+u*c-v*s, y+u*s+v*c, z+a

        def box(u, v, a, width, depth, height, material):
            super(LibraryKit, self).box(pt(u, v, a), (width, depth, height), material, rot)

        rng = Random(round(131*x+893*y))
        for i, tint in enumerate(('#65818a','#6c8a8b','#597980','#55727d')):
            self.define('yb_atrium'+str(i), tint, .16, .26)
        n, m = round(w/1.5), round(h/3.9)
        dx, dz = w/n, h/m
        # The original web core is ~1.4 m behind the envelope here.
        # Keep all furnishings within this reveal so they cannot protrude
        # into the interior core or adjacent perpendicular facade.
        box(0, .86, 0, w, .065, h, 'yb_reveal')
        for i in range(n+1):
            u = dx*i-w/2
            box(u,-.06,0,.118 if i%4 else .157,.221,h,'yb_frame')
            if i%4==0:
                box(u,.43,0,.13,.75,h,'yb_shadow')
        for j in range(m):
            bottom = dz*j-h/2
            box(0,.38,bottom+.089,w,.91,.178,'yb_frame')
            box(0,-.065,bottom+.774*dz,w,.146,.083,'yb_frame')
            for i in range(n):
                a = dx*i-w/2
                v = rng.uniform(-.066,-.053)
                q = v+rng.uniform(-.007,.007)
                self.face([pt(a,q,bottom),pt(a+dx,q,bottom),
                           pt(a+dx,v,bottom+dz),pt(a,v,bottom+dz)],
                          'yb_atrium'+str(rng.randrange(4)))
                if rng.random()<.23:
                    drop=dz*rng.uniform(.24,.79)
                    box(a+dx/2,.27,bottom+dz-drop/2,dx-.076,.034,drop,'yb_blind')
                elif i%3==1:
                    box(a+dx/2,.5,bottom+.91,dx*.87,.43,.07,'yb_brown')


@contextmanager
def _perforated(scene, plan):
    """Bake the film's pitched metal sheet into a tiny reusable RGBA tile."""
    plate = bpy.data.materials.get('lake_screen')
    if not plate:
        yield
        return
    from campuskit import planar_uv
    n = 128
    image = bpy.data.images.new('Zhonghong.punch',width=n,height=n,alpha=True)
    paint = plate.copy()
    paint.name = 'lake_screen.Web'
    originals = []
    try:
        # Same metric coordinates and stagger as yibin_rooms._lake_palette.
        y,x = (np.indices((n,n),dtype='f')+.5)/n
        d2 = ((x+y)%1-.5)**2 + ((x-y)%1-.5)**2
        rgba = np.ones((n,n,4),dtype='f')
        rgba[:,:,3] = np.clip((d2-.036)/.032,0.,1.)
        image.alpha_mode = 'STRAIGHT'
        image.pixels.foreach_set(rgba.ravel())
        image.file_format = 'PNG'
        image.pack()
        paint.surface_render_method = 'BLENDED'
        graph = paint.node_tree
        tex = graph.nodes.new('ShaderNodeTexImage')
        tex.image = image
        bsdf = next(n for n in graph.nodes if n.type=='BSDF_PRINCIPLED')
        graph.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
        graph.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
        for b in plan['buildings']:
            if b['kind']!='waterside':
                continue
            obj = scene.objects.get(b['name'])
            if obj is None or not obj.parent or obj.parent.get('source_id')!=b['id']:
                raise ValueError('Missing Yibin wing '+b['name'])
            slot = obj.data.materials.find(plate.name)
            if slot<0:
                continue
            mesh = obj.data.copy()
            originals.append((obj,obj.data,mesh))
            obj.data = mesh
            mesh.materials[slot] = paint
            planar_uv(mesh)
            layer = mesh.uv_layers['UVMap'].data
            uv = np.empty(2*len(layer),dtype='f')
            layer.foreach_get('uv',uv)
            layer.foreach_set('uv',uv*17)
        bpy.context.view_layer.update()
        yield
    finally:
        for obj,old,new in originals:
            obj.data = old
            bpy.data.meshes.remove(new)
        bpy.data.materials.remove(paint)
        bpy.data.images.remove(image)


def glazing(material):
    """Set core glTF alpha and reflectance so non-WebGL viewers work too."""
    name=material.get('name','')
    if name=='lake_screen.Web':
        material.update(name='lake_screen',alphaMode='BLEND',doubleSided=True)
        pbr = material['pbrMetallicRoughness']
        if 'baseColorTexture' not in pbr:
            raise ValueError('Missing perforated metal texture')
        pbr['baseColorFactor'] = list(bpy.data.materials['lake_screen'].diffuse_color)
        return
    if not name.startswith(('yb_atrium','yb_cornercoat')):
        return
    index=int(name[-1])
    material.update(alphaMode='BLEND',doubleSided=True)
    pbr=material.setdefault('pbrMetallicRoughness',{})
    colours=[(.103,.192,.209),(.144,.245,.258),(.065,.121,.161),(.084,.147,.205)]
    alpha=(.37,.44,.31,.48) if name.startswith('yb_atrium') else (.27,.32,.23)
    pbr.update(baseColorFactor=[*colours[index],alpha[index]],metallicFactor=.31,
               roughnessFactor=.135+.011*index)


def _stands(scene, terrain, plan, extra):
    """Sample lowland and cleared ground using the same exclusions as film."""
    # Indexed rows here are south to north as in the DSM. Only read the
    # actual 30 m web mesh, including the road-grade corrections of this build.
    mesh=terrain.data
    xyz=np.empty((201*201,3), dtype='f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    grid=xyz[:,2].reshape(201,201)
    mask=np.asarray([[v=='1' for v in row] for row in plan['relief']['mask']])
    cover=json.loads((DATA/'survey/landcover.json').read_text(encoding='utf-8'))
    land=np.asarray([list(row) for row in cover['rows']])
    if land.shape != (601,601) or mask.shape != (201,201):
        raise ValueError('Unexpected Yibin site grid')
    rk=Random(480009)
    # Web/film share the Botany branch atlas. Reuse existing trees rather
    # than embedding new cutouts or exporting a second vegetation library.
    types={}
    for obj in scene.objects:
        if obj.type=='MESH' and obj.name.startswith(('camphor · ','plum · ','ginkgo · ')):
            types.setdefault(obj.name.split(' · ')[0],obj.data)
    species=[types[k] for k in ('camphor','ginkgo','plum') if k in types]
    if not species:
        raise ValueError('Missing web tree assets')
    # The stratified seed grid preserves small forest clearings. Group the
    # species in 90 m cells to keep the Three.js instancing cost low.
    anchors=[]
    for x0 in range(-1160,1160,10):
        for y0 in range(-1160,1160,10):
            x=x0+rk.uniform(.7,9.3)
            y=y0+rk.uniform(.7,9.3)
            u,v=x/30+100,y/30+100
            i,j=floor(u),floor(v)
            if mask[j:j+2,i:i+2].any():
                continue
            k,l=round(u*3),round(v*3)
            landclass=land[l,k]
            if landclass in ('4','5','6','8'):
                continue
            a,b=u-i,v-j
            z=(grid[j,i]*(1-max(a,b))+grid[j+1,i+1]*min(a,b)
               +grid[j,i+1]*max(a-b,0)+grid[j+1,i]*max(b-a,0))
            if z>88:
                continue
            # Hold back upper slopes and leave the cultivated shelves open.
            if yibin_ridge_wood.excluded(x,y):
                continue
            anchors.append((x,y,z,landclass=='1',rk.random()))
    if not anchors:
        raise ValueError('Empty Yibin woodland mask')
    x,y,z,forest,coin=np.asarray(anchors).T
    ca,sa=yibin_ridge.CA,yibin_ridge.SA
    cross,uphill=(x-111)*ca+(y-1.7)*sa,(y-1.7)*ca-(x-111)*sa
    benches=yibin_ridge.openings(cross,uphill,forest,np.zeros_like(x),np.ones_like(x))
    shade=yibin_ridge_wood.lowland(x,y,z)
    vigour=.5+.25*np.cos(.045*x-.06*y)+.25*np.sin(.084*y+.067*x)
    rate=(.13+.77*forest)*(.12+.86*shade)*(.22+vigour)
    eligible=(coin<rate)&(benches<.31)
    indices=np.flatnonzero(eligible)
    # Limit to ~0.65M instanced triangles. The meshes remain individually
    # editable and the export contains no copies of their vertex buffers.
    if len(indices)>1420:
        indices=rk.sample(list(indices),1420)
    for h in indices:
        i,j=floor(x[h]/90),floor(y[h]/90)
        slot=abs(i*571+j*997)%10
        kind=(0 if slot<7 else 1 if slot<9 else 2)%len(species)
        obj=bpy.data.objects.new('山麓 · 林缘',species[kind])
        extra.objects.link(obj)
        size=rk.uniform(.71,1.49)*(.82+.38*forest[h])
        obj.location=(x[h],y[h],z[h]-.13)
        obj.rotation_euler=(rk.uniform(-.07,.07),rk.uniform(-.07,.07),rk.random()*tau)
        obj.scale=(size*rk.uniform(.81,1.24),size*rk.uniform(.84,1.25),size)
    print('CDTU | web stems',len(indices),'from',len(anchors),'eligible samples',flush=True)


@contextmanager
def details(scene):
    terrain=scene.objects.get(TERRAIN)
    if scene.get('campus')!='yibin' or terrain is None or len(terrain.data.vertices)!=201*201:
        yield
        return
    plan=json.loads((DATA/'site.json').read_text(encoding='utf-8'))
    extra=bpy.data.collections.new('宜宾 · 网页低地植被')
    scene.collection.children.link(extra)
    originals=[]
    try:
        for i,b in enumerate(plan['buildings']):
            if b['kind']!='library' and b['id']!='1280199191':
                continue
            obj=scene.objects.get(b['name'])
            if not obj or not obj.parent or obj.parent.get('source_id')!=b['id']:
                raise ValueError('Missing Yibin wing '+b['name'])
            if b['kind']=='library':
                kit=LibraryKit(b['name']+' · Web',extra,b['size'][1])
                yibin_landmarks.library(kit,*b['size'],b['floors'])
                kit.clerestories()
            else:
                # The corner needs furnished depth behind the front sheet.
                # Reuse only this six-storey block from the movie LOD.
                kit=Kit(b['name']+' · Web',extra,1,uv=False)
                yibin_facades.build(kit,b['kind'],*b['size'],b['floors'],seed=i+100,
                                    entrance=b['entry'],courtyard=b['court'])
            replacement=kit.flush()
            data=replacement.data
            originals.append((obj,obj.data,data))
            obj.data=data
            bpy.data.objects.remove(replacement,do_unlink=True)
        _stands(scene,terrain,plan,extra)
        bpy.context.view_layer.update()
        with yibin_web_reeds.planting(scene,plan), _perforated(scene,plan):
            yield
    finally:
        for obj,old,new in originals:
            obj.data=old
            if not new.users:
                bpy.data.meshes.remove(new)
        bpy.data.batch_remove(ids=tuple(extra.objects))
        bpy.data.collections.remove(extra)
