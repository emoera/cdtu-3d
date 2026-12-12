"""Small linked aquatic plants for the Yibin Web export, in metres.

Keep the planting points, bearings and scales of yibin_environment. Only the
shoots inside each existing root disk change. The tips, rolled blades, petioles
and racemes are independent of the camera and use one opaque glTF material.
"""
from contextlib import contextmanager
from math import cos, floor, sin, sqrt, tau
from random import Random

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from campuskit import linear

UP = Vector((0, 0, 1))
COLOUR = 'Botany.Shore'
LEAVES = ('#476739', '#57813c', '#537438', '#739448', '#899e4a')
REEDS = ('#566a31', '#73843d', '#859444', '#98a55a', '#ab985a')


def _ray(angle):
    return Vector((cos(angle), sin(angle), 0))


def _veins(paint, image):
    """A shared opaque base-colour map. The primary veins run lengthwise
    on either side of the midrib, fanning out with the leaf cross section.
    """
    w,h = image.size
    v,u = np.indices((h,w),dtype='f')
    x = ((u+.5)/w-.5)*2
    y = (v+.5)/h
    run = x*(1+.71*(y-.38)**2)+.034*np.sin(8*y+x)*x
    axis = np.exp(-(x/.035)**2)
    ribs = (.5+.5*np.cos(run*5*tau))**7
    grain = np.random.default_rng(9529).normal(0.,.027,x.shape)
    green = (.76+.29*axis+.094*ribs+.025*np.cos(run*18*tau)
             +.052*np.cos(x*15+y*5)+grain)
    rgba = np.stack((green+.14*axis,green,green*.96,np.ones_like(green)),axis=-1)
    image.pixels.foreach_set(np.clip(rgba,0.,1.).astype('f').ravel())
    image.file_format = 'PNG'
    image.pack()
    paint.use_nodes = True
    graph = paint.node_tree
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.image = image
    dye = graph.nodes.new('ShaderNodeVertexColor')
    dye.layer_name = COLOUR
    mix = graph.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.
    graph.links.new(tex.outputs['Color'],mix.inputs[6])
    graph.links.new(dye.outputs['Color'],mix.inputs[7])
    bsdf = next(n for n in graph.nodes if n.type=='BSDF_PRINCIPLED')
    graph.links.new(mix.outputs[2],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .62


class _Clump:
    def __init__(self):
        self.points = []
        self.faces = []
        self.colours = []
        self.roots = []
        self.uvs = []

    def point(self, p, tint, light, uv=(.5,.5)):
        self.points.append(p)
        self.uvs.append(uv)
        self.colours.extend(channel*light for channel in tint[:3])
        self.colours.append(1.)
        return len(self.points)-1

    def leaf(self, rng, root, d, h, age, drift, broad):
        """A rolled, keeled blade. Close the bottom of the keel into a stem
        on pickerelweed, opening it at the shoulders of the leaf.
        """
        side = UP.cross(d)
        reach = h*(rng.uniform(.09,.28)+.49*age)
        arch = age**2*rng.uniform(.29,.58)
        twist = rng.uniform(-1.17,1.17)
        if broad:
            width = h*rng.uniform(.054,.094)
            tint = linear(rng.choice(LEAVES[:4] if age<.74 else LEAVES[2:]))
            # Height along the stem, half-breadth, fold as a fraction of width.
            profile = ((0,.15,1.5),(.49,.10,1.5),(.54,.74,.37),(.62,1.,.26),
                       (.75,.94,.19),(.86,.67,.16),(.95,.32,.11))
        else:
            width = h*rng.uniform(.017,.033)
            tint = linear(rng.choice(REEDS[:3] if age<.77 else REEDS[1:]))
            profile = ((0,.64,0),(.38,1.,0),(.66,.76,0),(.86,.41,0))
        for i,(t,w,fold) in enumerate(profile):
            p = root + drift*t + d*(reach*t*(.18+.82*t)) + UP*(h*(t-arch*t**4))
            tangent = drift + d*(reach*(.18+1.64*t)) + UP*(h*(1-4*arch*t**3))
            normal = tangent.cross(side).normalized()
            angle = twist*t**1.5
            across = (side*cos(angle)+normal*sin(angle))*width*w
            rib = (normal*cos(angle)-side*sin(angle))*width*w*fold
            light = (.41+t*.97)*rng.uniform(.94,1.06)
            v = .02+.96*(max(0.,t-.49)/.51 if broad else t)
            # Pull the two lower lobes slightly back around the petiole.
            if broad and i==2:
                p -= tangent*.032
                rib += tangent*.032
            radius = .48*sqrt(w)
            a = self.point(p-across, tint, light*.84, (.5-radius,v))
            if broad:
                self.point(p+rib, tint, light*1.3, (.5,v))
            b = self.point(p+across, tint, light, (.5+radius,v))
            if i:
                n = b-a+1
                self.faces.extend((v-n,v+1-n,v+1,v) for v in range(a,b))
                if broad and i==1:
                    self.faces.append((b-n,a-n,a,b))
        tip = self.point(root+drift+d*reach+UP*(h*(1-arch)), tint, 1.37, (.5,.98))
        self.faces.extend((v,v+1,tip) for v in range(a,b))

    def spike(self, rng, root, h, drift):
        """A continuous stem, with violet florets rooted on the upper axis."""
        top = root+drift+_ray(rng.random()*tau)*.076+UP*h
        stalk = (UP+_ray(rng.random()*tau)*.17)*rng.uniform(.112,.168)
        stem = linear('#779042')
        purple = linear('#6c5d9b')
        for i,(p,r,tint,f) in enumerate(((root,.011,stem,.32),(top,.006,stem,1.),
                                         (top+stalk,.003,purple,1.55))):
            start = len(self.points)
            for j in range(4):
                self.point(p+_ray(j*tau/4)*r,tint,f)
                if i:
                    a,b = start+j,start+(j+1)%4
                    self.faces.append((a-4,b-4,b,a))
        phase = rng.random()*tau
        for j in range(21):
            t = (j+.5)/21
            node = top+stalk*t
            ray = _ray(phase+j*2.4)
            size = rng.uniform(.027,.044)*(1-.6*t*t)
            side = UP.cross(ray)*(.57*size)
            lip = node+(ray*(.82-.21*t)+UP*(.22+.69*t*t))*size
            tint = linear('#b6a1d6' if t>.8 else rng.choice(('#9185cf','#7969be')))
            # The back of each floret joins the spike. A folded lip,
            # two spreading wings and the pale throat face outwards.
            a = self.point(node,purple,.67)
            self.point(lip-ray*(size*.17),linear('#edd594'),.95)
            for k in range(6):
                angle = k*tau/6
                edge = lip+side*sin(angle)+UP*(size*(.19+.50*cos(angle)))
                self.point(edge+ray*(.12*size*cos(3*angle)),tint,1.22+.19*cos(angle))
                u,v = a+2+k,a+2+(k+1)%6
                self.faces.extend(((a,u,v),(a+1,v,u)))

    def fan(self, broad, sector):
        """A smaller, outward-leaning fan for the gaps between boulders.
        Even its outside root stays inside the original 0.78 / 0.42 m disk.
        """
        rng = Random(17371+sector)
        yaw = (sector%8)*tau/8
        d = _ray(yaw)
        side = UP.cross(d)
        if sector>=8:
            # An upright seedling for tight gaps at the edge of a root disk.
            root = d*(.73 if broad else .36)
            self.roots.append(root)
            for j in (-1,0,1):
                self.leaf(rng,root,_ray(yaw+.48*j),.52 if broad else .25,.1,d*.052,broad)
            return
        radius = .51 if broad else .25
        offsets = (-.135,.135) if broad else (-.082,.082)
        for i,offset in enumerate(offsets):
            root = d*(radius+rng.uniform(-.058,0.))+side*offset
            self.roots.append(root)
            height = rng.uniform(.76,1.04) if broad else rng.uniform(.37,.64)
            for j in range(6):
                ray = _ray(yaw+(j-2.5)*.67+rng.uniform(-.15,.15))
                h = height*rng.uniform(.65,1.11)
                self.leaf(rng,root+ray*.018,ray,h,rng.uniform(.08,.91),d*.05,broad)
            if broad and not i and sector%2:
                self.spike(rng,root,height*1.14,d*.09)

    def grow(self, broad, variant):
        if variant>=4:
            return self.fan(broad,variant-4)
        rng = Random((75161 if broad else 71191)+variant)
        drift = _ray(rng.random()*tau)*rng.uniform(.014,.088)
        count = (2,3,4,5)[variant]
        spread = (.185 if broad else .115)*rng.uniform(.88,1.06)
        phase = rng.random()*tau
        for i in range(count):
            root = _ray(phase+2.4*i+rng.uniform(-.22,.22))*(spread*sqrt(i+.13))
            self.roots.append(root)
            height = rng.uniform(.73,1.13) if broad else rng.uniform(.39,.71)
            yaw = rng.random()*tau
            for j in range(rng.randint(4,5) if broad else rng.randint(5,7)):
                d = _ray(yaw+j*2.4+rng.uniform(-.27,.27))
                age = rng.random()
                start = root+d*(.008+.029*age)
                h = height*rng.uniform(.81,1.06)*(1-.14*age)
                self.leaf(rng,start,d,h,age,drift,broad)
            if broad and i in ((),(1,),(),(0,3))[variant]:
                self.spike(rng,root,height*1.02,drift)

    def mesh(self, name, material):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        mesh.materials.append(material)
        mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons))
        dye = mesh.color_attributes.new(name=COLOUR,type='BYTE_COLOR',domain='POINT')
        dye.data.foreach_set('color',self.colours)
        layer = mesh.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',[x for loop in mesh.loops for x in self.uvs[loop.vertex_index]])
        mesh.update()
        self.triangles = [tuple(f.vertices) for f in mesh.loop_triangles]
        return mesh


def _riprap(scene, water):
    """Use the actual boulders and gravel in survey coordinates."""
    vertices,faces = [],[]
    for name in ('博翠湖 · 岸石','校园生活 · 岸石与水草'):
        obj = scene.objects.get(name)
        if obj is None:
            continue
        mesh = obj.data
        rock = {i for i,m in enumerate(mesh.materials)
                if m.name in ('sandstone','life_wet','life_lichen','life_river')}
        start = len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in mesh.vertices)
        for f in mesh.loop_triangles:
            if f.material_index in rock:
                indices = tuple(start+i for i in f.vertices)
                if any(vertices[i].z>water for i in indices):
                    faces.append(indices)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True) if faces else None


def _choose(obj, stock, occupied, riprap):
    """Prefer a compact fan when shoots of adjacent plants would coincide."""
    x,y = obj.location.xy
    nearby = [p for i in range(floor(x)-1,floor(x)+2)
              for j in range(floor(y)-1,floor(y)+2) for p in occupied.get((i,j),())]
    # Different bearings can put two fans face to face even if their centres
    # are well apart. Compare the rosettes themselves in the survey plane.
    rng = Random(round(x*18347+y*29983))

    def score(item):
        mesh, plant = item
        centres = [(obj.matrix_world@root).xy for root in plant.roots]
        overlap = sum(max(0,1-(p-q).length_squared/.044) for p in centres for q in nearby)
        bonus = 0. if len(centres)==1 else 1.+.08*len(centres)
        return rng.random()+bonus-overlap,mesh,plant,centres

    # Test potential leaf and spike intersections in order of preference.
    # A root outside the rock alone does not guarantee that a curling tip
    # won't pierce it. Keep the least obstructed fan at fully buried sites.
    cost = float('inf')
    for _,mesh,plant,centres in sorted(map(score,stock),key=lambda row:-row[0]):
        hits = 0
        if riprap:
            points = [obj.matrix_world@p for p in plant.points]
            hits = len(riprap.overlap(BVHTree.FromPolygons(points,plant.triangles,all_triangles=True)))
        if hits<cost:
            best,roots,cost = mesh,centres,hits
        if not hits:
            break
    for p in roots:
        occupied.setdefault((floor(p.x),floor(p.y)),[]).append(p)
    return best


def _fringe(source, riprap):
    """Arc the isolated sedges in the mixed shore mesh at their existing
    root centres, omitting blades that would emerge through a boulder.
    """
    slots = {i for i,m in enumerate(source.materials)
             if m.name in ('life_rush','life_rush2','life_tip','life_reed')}
    mesh = source.copy()
    strip = ((0,1,3,2),(2,3,5,4),(4,5,6))
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        for face in list(bm.faces):
            slot = face.material_index
            if slot not in slots or len(face.verts)!=3:
                continue
            # LOD 2 _tuft emits (left root, right root, tip).
            if any(len(vertex.link_faces)!=1 for vertex in face.verts):
                continue
            left,right,tip = face.verts
            root = (left.co+right.co)*.5
            width = (right.co-left.co)*.24
            reach = tip.co-root
            points = []
            for t,w in ((0,.76),(.38,1.),(.74,.65)):
                p = root+reach*(t*t)+UP*(reach.z*t*(1-t)*1.34)
                points.extend((p-width*w,p+width*w))
            points.append(tip.co.copy())
            for v in (left,right,tip):
                bm.verts.remove(v)
            if riprap and riprap.overlap(BVHTree.FromPolygons(points,strip)):
                continue
            verts = [bm.verts.new(p) for p in points]
            for indices in strip:
                bend = bm.faces.new([verts[i] for i in indices])
                bend.material_index = slot
                bend.smooth = True
        bm.to_mesh(mesh)
    finally:
        bm.free()
    return mesh


@contextmanager
def planting(scene, plan):
    paint = bpy.data.materials.new(COLOUR)
    image = bpy.data.images.new('Shore.Veins',width=128,height=128,alpha=False)
    stock = {}
    originals = []
    occupied = {}
    fringe = None
    try:
        _veins(paint,image)
        water = next(s['z'] for s in plan['surfaces'] if s['mat']=='water')
        riprap = _riprap(scene,water)
        edge = scene.objects.get('校园生活 · 岸石与水草')
        if edge:
            fringe = _fringe(edge.data,riprap)
            originals.append((edge,edge.data))
            edge.data = fringe
        for obj in scene.objects:
            if obj.type!='MESH' or not obj.name.startswith(('reed · ','rushes · ')):
                continue
            kind = obj.name.split(' · ')[0]
            if kind not in stock:
                stock[kind] = []
                for i in range(20):
                    clump = _Clump()
                    clump.grow(kind=='rushes',i)
                    mesh = clump.mesh(kind+'.Web.'+str(i),paint)
                    stock[kind].append((mesh,clump))
            originals.append((obj,obj.data))
            obj.data = _choose(obj,stock[kind],occupied,riprap)
        bpy.context.view_layer.update()
        yield
    finally:
        for obj,old in originals:
            obj.data = old
        for items in stock.values():
            for mesh,_ in items:
                bpy.data.meshes.remove(mesh)
        if fringe is not None:
            bpy.data.meshes.remove(fringe)
        bpy.data.materials.remove(paint)
        bpy.data.images.remove(image)
