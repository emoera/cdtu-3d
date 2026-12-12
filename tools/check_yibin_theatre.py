"""Compare the Yibin auditorium with Y03-007 and the contractor's stage view.

blender -b -t 2 --factory-startup -P tools/check_yibin_theatre.py -- --out build/theatre --render
"""
from pathlib import Path
import argparse
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import campuskit
import yibin_theatre as hall

def check(lod):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    group=bpy.data.collections.new('学生活动中心 · 礼堂')
    sc.collection.children.link(group)
    campuskit.base_palette()
    objects=hall.build(None,group,lod)
    bpy.context.view_layer.update()
    stocks={o.data for o in objects}
    for mesh in stocks:
        assert not mesh.validate(verbose=True),mesh.name
        assert min(p.area for p in mesh.polygons)>1e-10,mesh.name
    assert sum('座椅' in obj.name for obj in objects)==hall.PLAN['fixed_seats']==921
    assert sum('扶手' in obj.name for obj in objects)==921+3*23
    floor=objects[0].data
    hull=BVHTree.FromPolygons([v.co for v in floor.vertices],[p.vertices[:] for p in floor.polygons])
    probes=0
    for obj,item in zip(objects[4:],hall.layout(),strict=True):
        i,block,kind,x,y,z,angle=item
        for dx in (-.29,0.,.29):
            pos=obj.matrix_world@Vector((dx,0.,.16))
            hit=hull.ray_cast(pos,(0.,0.,-1.),.28)[0]
            assert hit and abs(hit.z-z)<1e-4,(obj.name,x,y,z,hit)
            probes+=1
    print('Y03 002',lod,len(stocks),'meshes',sum(len(m.loop_triangles) for m in stocks),
          'unique triangles',sum(len(o.data.loop_triangles) for o in objects),'placed triangles',probes,'floor probes',flush=True)
    return sc

def cameras(sc,args):
    sc.world=bpy.data.worlds.new('室内')
    sc.world.color=(.03,.03,.03)
    sc.render.engine='CYCLES'
    sc.cycles.samples=args.samples
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=6
    sc.cycles.diffuse_bounces=4
    sc.render.resolution_x=args.width
    sc.render.resolution_y=int(args.width*.664)
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=args.threads
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=args.exposure
    sc.render.image_settings.file_format='PNG'
    for name,eye,target,lens in (
        ('seating',(-9.61,-2.024,6.087),(-2.9,18.1,6.32),19.2),
        ('stage',(-5.55,-1.89,4.71),(10.5,5.71,5.52),18.)):
        cam=bpy.data.cameras.new(name)
        cam.lens=lens
        obj=bpy.data.objects.new(name,cam)
        sc.collection.objects.link(obj)
        obj.location=eye
        obj.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        sc.camera=obj
        sc.render.filepath=str(args.out/(name+'.png'))
        if args.render:
            bpy.ops.render.render(write_still=True)
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'CDTU-Yibin-Theatre.blend'),compress=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'build/theatre')
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--samples',type=int,default=12)
    parser.add_argument('--width',type=int,default=1224)
    parser.add_argument('--exposure',type=float,default=0.)
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--lod',choices=(0,1,2),type=int)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    args.out=args.out.resolve()
    args.out.mkdir(exist_ok=True,parents=True)
    for lod in ((2,1,0) if args.lod is None else (args.lod,)):
        scene=check(lod)
    if args.render or args.save:
        cameras(scene,args)
