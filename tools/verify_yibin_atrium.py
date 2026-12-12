"""Exercise the Yibin library interior and the separately generated roof finish.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_atrium.py
"""
import sys
from itertools import pairwise
from math import ceil, cos, sin, tau
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import yibin_atrium as atrium
import yibin_landmarks
import yibin_roofs
from campuskit import Kit
from yibin_web import LibraryKit


def raycaster(mesh):
    tree = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],
                               [f.vertices[:] for f in mesh.polygons])

    def cast(origin, direction, distance=100):
        point, normal, index, _ = tree.ray_cast(origin, direction, distance)
        if point is None:
            return None, None, None
        return point, normal, mesh.materials[mesh.polygons[index].material_index]
    return cast


def check_paths(cast, floors):
    def clear(p, direction, distance):
        hit,_,m = cast(p,direction,distance)
        assert hit is None, ('obstruction',p,hit,m.name)

    def footing(x,y,z):
        hit,n,m = cast((x,y,z+.17),(0,0,-1),.19)
        assert hit and abs(hit.z-z)<.002 and n.z>.99, ('missing tread',x,y,z,hit,m)
        clear((x,y,z+.02),(0,0,1),2.06)

    # Direct walk between both the door jambs and the two central turnstiles.
    for x in (2.6,3.,3.4):
        for z in (.32,1.04,1.72,2.24):
            clear((x,-31.8,z),(0,1,0),26)
    for y in (-27.3,-17.1,-11.39,-5.31):
        footing(3.,y,floors[0])

    # Sample each lower tread and the two rest platforms from both sides.
    rises = 0
    for i in range(42):
        a = (89.5-i)*tau/160
        if i<10 or 14<=i<24 or 28<=i<38:
            rises += 1
        z = floors[0]+rises*(floors[1]-floors[0])/30
        for r in (8.12,9.79):
            footing(r*cos(a),r*sin(a),z)
    for j in (49,50,51):
        a = j*tau/160
        for height in (.08,.9,2.02):
            clear((8.9*cos(a),8.9*sin(a),floors[1]+height),(cos(a),sin(a),0),3.18)

    for z in floors[1:]:
        for j in range(64):
            a = tau*j/64
            footing(11.6*cos(a),11.6*sin(a),z)
        # Cross from the ring to the outer stair and the shared landing.
        for height in (.11,1.,2.):
            clear((10.71,-4.9,z+height),(1,0,0),7.2)
    for z,h in pairwise(floors[1:]):
        n = ceil((h-z)/.344)
        run,rise = 5.62/n,(h-z)/(2*n)
        for i in range(n):
            footing(15.5,-3.9+(i+.5)*run,z+(i+1)*rise)
            footing(17.3,1.72-(i+.5)*run,(z+h)/2+(i+1)*rise)
        for x in (15.5,16.4,17.3):
            footing(x,2.54,(z+h)/2)


def check_sky(cast,finish,lod):
    # Sample each pane from inside, avoiding ribs and the metal centre boss.
    n = 40
    # Probe between the hoops at every potential radial joint. Both
    # Web and detailed views should show the same progression of ribs.
    for j,expected in enumerate((10,20,40,40,40)):
        count=0
        r=atrium.skylight_radius(54,58)*(j+.5)/5
        for i in range(n):
            a=tau*i/n
            hit,_,mat=cast((r*cos(a),r*sin(a),39.1),(0,0,1))
            assert hit and hit.z>40.2, (j,i,hit)
            if mat.name in ('yb_fins','silver'):
                count+=1
            else:
                assert mat.name in ('glass_room0_library','yb_glasscap'), (j,i,mat.name)
        assert count==expected,(j,count,expected)
    for i in range(n):
        a = tau*(i+.5)/n
        for r in (1.21,2.56,4.53,6.3,8.33):
            x,y = cos(a)*r,sin(a)*r
            p,_,m = cast((x,y,6.7 if r>7.7 else 1.74),(0,0,1))
            assert p and p.z>40.25, ('covered void',p,m)
            if lod==2:
                assert m.name=='glass_room0_library' and m.diffuse_color[3]<.3
            else:
                assert m.name=='yb_glasscap'
                assert any(node.type=='BSDF_TRANSPARENT' for node in m.node_tree.nodes)
            hit,_,mat = finish((x,y,-1),(0,0,1))
            assert hit is None, ('membrane over skylight',hit,mat)
        # Retain the structural deck in the corners of the membrane cut-out.
        p,_,_ = cast((10.38*cos(a),10.38*sin(a),45),(0,0,-1))
        assert p and p.z>39.3, ('roof leak',p)


def check(lod,web=False):
    col = bpy.data.collections.new('馆内复核')
    bpy.context.scene.collection.children.link(col)
    part = {'id':'1280204336','name':'图书馆','kind':'library','court':False,
            'pose':(0,0,0),'size':(54,58,40.2)}
    try:
        b = LibraryKit('Web',col,58) if web else Kit('图书馆',col,lod=lod)
        yibin_landmarks.library(b,*part['size'])
        if web:
            b.clerestories()
        mesh = b.flush().data
        assert not mesh.validate(verbose=True)
        triangles = len(mesh.loop_triangles)
        if lod==2 and not web:
            assert triangles<40000, ('unexpected Web interior cost',triangles)
        yibin_roofs.build({'buildings':[part]},col,lod)
        finish = next(o.data for o in col.objects if o.name.startswith('屋面 · 图书馆'))
        cast = raycaster(mesh)
        check_paths(cast,atrium.levels(part['size'][2]))
        check_sky(cast,raycaster(finish),lod)
        print(f'Library {"Web rebuild" if web else f"LOD {lod}"} · {triangles:,} triangles · '
              'entry, 7 storeys, 6 galleries, stairs and skylight clear',flush=True)
    finally:
        meshes = {o.data for o in col.objects if o.type=='MESH'}
        bpy.data.batch_remove(ids=tuple(col.objects))
        bpy.data.collections.remove(col)
        for m in meshes:
            if m.users==0:
                bpy.data.meshes.remove(m)


if __name__=='__main__':
    for level in (2,1,0):
        check(level)
    check(2,web=True)
