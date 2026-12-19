"""Load a packed .blend in another process, validate its resources and keyframes."""
from pathlib import Path
import sys, json, hashlib
from collections import Counter
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
file=Path(sys.argv[sys.argv.index('--')+1]).resolve()
before=hashlib.sha256(file.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
scene=bpy.context.scene
campus=scene.get('campus','yibin')
if campus=='pidu':
    from pidu_camera import SHOTS, pose, END
else:
    from functools import partial
    from yibin_camera import SHOTS, pose, END, library_cuts
    pose=partial(pose,cuts=library_cuts(scene))
assert scene.camera and scene.camera.animation_data
assert (scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base)==(1,END,24,1.)
assert len(scene.timeline_markers)==len(SHOTS)
assert (scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage)==(3840,2160,100)
traffic = bpy.data.texts.get('路面交通 · 路径与停让.json')
assert len(scene.collection.children)==10+bool(traffic)
if traffic:
    collection=scene.collection.children['11 · 路面交通（模拟）']
    lanes=json.loads(traffic.as_string())['lanes']
    assert len(collection.children)==len(lanes)
    for lane in lanes:
        for actor in lane['actors']:
            obj=collection.all_objects.get(actor['name'])
            assert obj and obj.animation_data and obj.animation_data.action
# Blender 4 uses a vertex domain where Blender 5 has editable PointClouds.
stands=set()
for obj in scene.objects:
    if not obj.get('stand_count') or (obj.type=='MESH' and obj.data.polygons):
        continue
    points=obj.data.points if obj.type=='POINTCLOUD' else obj.data.vertices
    assert len(points)==obj['stand_count']>0
    assert any(mod.type=='NODES' and mod.node_group and
               any(node.bl_idname=='GeometryNodeInstanceOnPoints' for node in mod.node_group.nodes)
               for mod in obj.modifiers), obj.name
    stands.add(obj.data)
for mesh in bpy.data.meshes:
    assert mesh.vertices and (mesh.polygons or mesh in stands), mesh.name
assert any(t.as_string().strip()==(root/'data'/campus/'inventory.csv').read_text().strip() for t in bpy.data.texts)
for i in bpy.data.images:
    if i.source=='FILE':assert i.packed_file and min(i.size)>0, i.name
for f in bpy.data.fonts:
    if f.filepath!='<builtin>':assert f.packed_file, f.name
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.animation_data:
        for c in m.node_tree.animation_data.drivers:assert c.driver.is_valid, m.name
missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
assert not missing,missing
maximum=0
for i in range(0,END,180):
    for frame in (i+1,i+91,i+180):
        scene.frame_set(frame)
        camera=scene.camera
        point,rot,lens=pose(frame)
        maximum=max(maximum,max(abs(a-b) for a,b in zip(point,camera.location)))
        assert abs(camera.data.lens-lens)<1e-4
assert maximum<.002,maximum
q={'sha256':before,'version':bpy.app.version_string,'objects':dict(Counter(o.type for o in scene.objects)),
   'unique_meshes':len(bpy.data.meshes),'camera_samples':24,'worst_camera_error_m':maximum,
   'collections':[c.name for c in scene.collection.children],'frames':END,'fps':24,
   'packed_images':[i.name for i in bpy.data.images if i.packed_file],
   'packed_fonts':[f.name for f in bpy.data.fonts if f.packed_file], 'missing_files':missing}
assert hashlib.sha256(file.read_bytes()).hexdigest()==before
print(json.dumps(q,indent=2,ensure_ascii=False))
file.with_suffix('.check.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n')
