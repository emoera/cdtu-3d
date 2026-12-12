"""Check every road surface against the underlying DEM and measure bridge joints.

Use Blender 5.2+ with -- path/to/CDTU-Yibin.blend. Does not change the file.
"""
from pathlib import Path
import bpy,json,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get()
def tree(name):
    o=bpy.data.objects[name]
    return BVHTree.FromObject(o,graph)
land=tree('宜宾 · 远山与地形 GLO-30')
def elevation(mesh,point):
    hit,*_=mesh.ray_cast(Vector((point[0],point[1],700.)),Vector((0,0,-1)))
    return hit.z if hit is not None else -1000.
sc=bpy.context.scene
road=tree('车行路')
path=tree('石材广场及步道')
status={}
for name in ['车行路','石材广场及步道']:
    m=bpy.data.objects[name].data
    m.calc_loop_triangles()
    highest=-1000;bad=0;points=0
    for triangle in m.loop_triangles:
        if triangle.normal.z<.99:continue
        a,b,c=[m.vertices[i].co for i in triangle.vertices]
        n=math.ceil(max((a-b).length,(b-c).length,(c-a).length)/3.)
        n=max(1,n)
        for j in range(n+1):
            for k in range(n-j+1):
                pt=a+(b-a)*(j/n)+(c-a)*(k/n)
                h=elevation(land,pt)
                highest=max(h,highest)
                points+=1
                if h>pt.z:bad+=1
    status[name]=dict(samples=points,bad=bad,highest=highest)
    assert bad==0,status
o=bpy.data.objects['博翠湖 · 双池拱桥']
bvh=tree(o.name)
length=max(v.co.x for v in o.data.vertices)
joints=[]
for sign in [-1,1]:
    approach=o.matrix_world @ Vector((sign*(length+.05),0,0))
    outside=max(elevation(road,approach),elevation(path,approach),0.)
    inside=elevation(bvh,(sign*(length-.05),0))
    joints.append(dict(road=outside,deck=inside,delta=abs(inside-outside)))
status['bridge']=joints
print(json.dumps(status,ensure_ascii=False))
p.with_suffix('.verges.json').write_text(json.dumps(status,indent=2,ensure_ascii=False)+'\n')
