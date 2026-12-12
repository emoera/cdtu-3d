"""Render or inspect a repeatable, unfaked Y03-027 comparison view.

blender -b --python-exit-code 1 -P tools/yibin_lake_camera.py -- build/lake
Use --assembled FILE for a complete campus. The default isolated fixture is
for comparing proportions. It contains no other buildings, terrain or water.
With --assembled, add --calm to compare the light breeze in Y03-027.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import campuskit
import lookdev
import photography
import yibin_facades


def calm_lake(sc):
    """Switch off all three pumps in this comparison scene, for every view."""
    from yibin_fountain import AERATORS

    heads=[o for o in sc.objects if o.name.startswith('博翠湖 · 曝气水花')]
    if len(heads)!=len(AERATORS):
        raise ValueError(f'Expected {len(AERATORS)} lake aerators, found {len(heads)}')
    for obj in heads:
        # Each animated mesh also carries the two rigid cylinders. Select
        # them by material so the original mesh and shape keys stay intact.
        mesh=obj.data
        body={i for i,m in enumerate(mesh.materials) if m.name in {'steel','black'}}
        keep={v for p in mesh.polygons if p.material_index in body for v in p.vertices}
        if len(body)!=2 or not keep or len(keep)==len(mesh.vertices):
            raise ValueError(f'Cannot separate the nozzle and jets on {obj.name}')
        group=obj.vertex_groups.new(name='曝气机 · 机身与喷头')
        group.add(sorted(keep),1.,'REPLACE')
        mask=obj.modifiers.new('停泵','MASK')
        mask.vertex_group=group.name
    spray=('博翠湖 · 飞行水滴','博翠湖 · 入水与回溅','博翠湖 · 喷淋扰动')
    packets=[o for o in sc.objects if o.name.startswith(spray)]
    for obj in packets:
        obj.hide_viewport=obj.hide_render=True

    # Bypass the local landing bands, spray shelter and foam created by
    # yibin_weather_light.aeration. Keep the original tint, refraction and
    # time-varying, world-space wind spectrum on both reflective layers.
    tree=bpy.data.materials['water'].node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    nodes={n.label:n for n in tree.nodes if n.label}
    tint=nodes['曝气白沫'].inputs[1].links[0].from_socket
    tree.links.new(tint,shader.inputs['Base Color'])
    for name,value in [('Roughness',.026),('Coat Roughness',.031),('Coat Weight',.44)]:
        socket=shader.inputs[name]
        for link in socket.links:
            tree.links.remove(link)
        socket.default_value=value
    # Estimated bump distances in metres for the light breeze in 027.
    nodes['水波法线'].inputs['Distance'].default_value=.0026
    wind=nodes['斜风毛细波与重力波']
    wind.inputs['Distance'].default_value=.00016
    for name in ('Normal','Coat Normal'):
        tree.links.new(wind.outputs['Normal'],shader.inputs[name])
    print('Calm lake',len(heads),'heads retained,',len(packets),'spray objects off',flush=True)


def fixture(item,args):
    if args.assembled:
        bpy.ops.wm.open_mainfile(filepath=str(args.assembled.resolve()), load_ui=False,
                                 use_scripts=False)
        sc=bpy.context.scene
        sc.frame_set(1171)
        if args.calm:
            calm_lake(sc)
        return sc,sc.objects[item['name']]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.world=bpy.data.worlds.new('Daylight')
    if bpy.app.version < (5,0,0):
        sc.world.use_nodes=True
    campuskit.base_palette()
    b=campuskit.Kit(item['name'],lod=args.lod)
    yibin_facades.build(b,'activity',*item['size'],item['floors'])
    obj=b.flush()
    x,y,angle=item['pose']
    obj.location=(x,y,.134)
    obj.rotation_euler.z=math.radians(angle)
    lookdev.apply(sc,'final',10.1)
    photography.daylight(sc,10.1)
    for m in bpy.data.materials:
        if m.name.startswith('glass_room'):
            photography.glass(m)
    return sc,obj


def camera(sc,obj,depth,water):
    """Horizontal lens shift is zero. Both fits use the same 1700×662 crop."""
    from bpy_extras.object_utils import world_to_camera_view
    lens,x,t,target=(770,2.70,77.89,-.10) if water else (930,4.10,94.26,-.08)
    bpy.context.view_layer.update()
    m=obj.matrix_world
    def point(u,out,z):
        return m@Vector((u,-depth*.5-out,z))
    eye=point(x,t,1.28)
    direction=point(target,0.,1.28)-eye
    data=bpy.data.cameras.new('Y03 027')
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36
    data.lens=lens*36/1700
    data.shift_y=(362-331)/1700
    data.clip_start=.05
    data.clip_end=8500
    cam=bpy.data.objects.new('临湖立面 · 测量复核',data)
    sc.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    sc.camera=cam
    bpy.context.view_layer.update()
    print('Camera',tuple(round(p,3) for p in eye),'lens',data.lens,'mm',flush=True)
    for u,out,z in [(-24.85,-2.08,1.7),(1.12,-2.08,1.7),(11.65,1.89,11.78),
                    (0,0,6.35),(0,0,16.58)]:
        pos=world_to_camera_view(sc,cam,point(u,out,z))
        print('Project',(u,out,z),'to',round(pos.x*1700,2),round((1-pos.y)*662,2),flush=True)
    dgraph=bpy.context.evaluated_depsgraph_get()
    hit,pos,_,_,block,_=sc.ray_cast(dgraph,eye,direction.normalized(),distance=10.)
    if hit:
        print('Near foreground object',block.name,(pos-eye).length,flush=True)


def main(args):
    plan=json.loads((ROOT/'data/yibin/site.json').read_text())
    item=next(v for v in plan['buildings'] if v['kind']=='activity')
    sc,obj=fixture(item,args)
    r=sc.render
    r.engine='CYCLES'
    r.resolution_x,r.resolution_y=1700,662
    r.resolution_percentage=100
    r.pixel_aspect_x=r.pixel_aspect_y=1.
    r.use_border=False
    r.use_motion_blur=False
    camera(sc,obj,item['size'][1],args.water)
    r.threads_mode='FIXED'
    r.threads=args.threads
    sc.cycles.samples=args.samples
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.cycles.transparent_max_bounces=32
    args.out.mkdir(parents=True,exist_ok=True)
    r.filepath=str(args.out.resolve()/('water.png' if args.water else 'bank.png'))
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()/'Y03-027.blend'),copy=True)
    if not args.check_only:
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    ap.add_argument('--assembled',type=Path)
    ap.add_argument('--save',action='store_true')
    ap.add_argument('--water',action='store_true')
    ap.add_argument('--calm',action='store_true',
                    help='Stop the three aerators and keep light wind ripples on the assembled lake')
    ap.add_argument('--check-only',action='store_true')
    ap.add_argument('--threads',type=int,default=2)
    ap.add_argument('--samples',type=int,default=16)
    ap.add_argument('--lod',type=int,choices=[0,1,2],default=1)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.calm and not args.assembled:
        ap.error('--calm requires --assembled FILE')
    main(args)
