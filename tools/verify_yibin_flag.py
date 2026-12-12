"""Check the printed five-star field and its moving silhouette in Blender."""
from pathlib import Path
import sys
from math import sin, radians

import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import campuskit
import yibin_flag
import yibin_landscape


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campuskit.base_palette()
    campuskit.material('slate','#787d7e')
    sc = bpy.context.scene
    points, faces, tags = yibin_flag._pattern(level)
    area = [0.]*5
    for face, tag in zip(faces,tags):
        a,b,c = (points[i] for i in face)
        if tag:
            assert len(tag)==1
            area[tag[0]] += abs((b-a).cross(c-a))*.5
    unit = 5*sin(radians(36))*sin(radians(18))/sin(radians(54))
    for v,k in zip(area,(9,1,1,1,1)):
        assert abs(v-k*unit)<.002, (v,k*unit)
    yibin_flag.build(dict(origin=(0.,0.),yaw=0.),sc.collection,level)
    yibin_landscape._drape_flag()
    flag=sc.objects['升旗台 · 旗面']
    assert len(flag.data.polygons) == len(tags)
    bm=bmesh.new()
    bm.from_mesh(flag.data)
    assert len(bm.verts)-len(bm.edges)+len(bm.faces)==1
    assert all(e.is_manifold or e.is_boundary for e in bm.edges)
    assert all(len(e.link_faces)==2 for e in bm.edges
               if any(f.material_index for f in e.link_faces))
    assert all(len(v.link_faces)>0 for v in bm.verts)
    bm.free()
    for frame in ((1,) if level==2 else (1,799,805,811,817,822,1440)):
        sc.frame_set(frame)
        ob=flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=ob.data
        assert all(f.area>1e-11 for f in m.polygons)
        hoist=[v.co for v in m.vertices if abs(v.co.x-.1)<1e-5]
        assert len(hoist)>=21 and max(abs(p.y+46.) for p in hoist)<1e-5
    print('Flag', level, len(tags), 'triangles, printed areas', [round(v,3) for v in area])


for lod in (2,1,0):
    check(lod)
