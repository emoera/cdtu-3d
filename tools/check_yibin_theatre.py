"""Compare the Yibin auditorium with Y03-007 and the contractor's stage view.

blender -b -t 2 --factory-startup -P tools/check_yibin_theatre.py -- --out build/theatre --render
"""
from pathlib import Path
import argparse
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'tools'))
from verify_yibin_theatre_view import T181
import campuskit
import yibin_seating as seats
import yibin_theatre as hall

def check_sightlines(scene):
    """R35-007 pixels where upholstery and a service strip pierced the trim."""
    eye,target,lens,sx,sy=T181
    forward=(Vector(target)-Vector(eye)).normalized()
    right=forward.cross(Vector((0.,0.,1.))).normalized()
    up=right.cross(forward)
    deps=bpy.context.evaluated_depsgraph_get()
    width=3840
    height=round(width*1133/1700)
    points={
        'theatre_oyster': [(3156,894),(3200,870),(3260,838),(3340,788),(3500,690)],
        'yb_seat_beech': [(2440,2388),(2638,2318),(2903,2467)],
    }
    for expected,spots in points.items():
        for x,y in spots:
            for v in range(y-3,y+5):
                a=x/width+sx-.5
                b=(height/2-v)/width+sy
                direction=(forward+(right*a+up*b)*(36/lens)).normalized()
                found,_,_,face,obj,_=scene.ray_cast(deps,Vector(eye),direction)
                assert found and face>=0,(x,v)
                actual=obj.material_slots[obj.data.polygons[face].material_index].name
                assert actual==expected,(x,v,expected,actual)
        print('Y03 007 surface',expected,len(spots)*8,'rays OK',flush=True)

def check_fittings(objects,lod):
    """Inspect the shared arm and each distinct rear pocket in local metres."""
    arm,={obj.data for obj in objects if '扶手' in obj.name}
    chairs={obj.data for obj in objects if '座椅' in obj.name}
    assert len(chairs)==(1 if lod==2 else len(seats.VELOUR))
    for mesh in (arm,*chairs):
        bm=bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),mesh.name
        finally:
            bm.free()
    if lod==2:
        return

    hull=BVHTree.FromPolygons([v.co for v in arm.vertices],[p.vertices[:] for p in arm.polygons])
    # Probe at 10 mm intervals across the former straight-segment joins.
    # Require a bowed profile without a sudden change of slope on either lip.
    for y in (-.030,0.,.030):
        x=[hull.ray_cast((.35,y,.29+i*.01),(-1.,0.,0.))[0].x for i in range(31)]
        assert x[15]-(x[0]+x[-1])/2>.008,(y,x)
        assert max(abs(a-2*b+c) for a,b,c in zip(x,x[1:],x[2:]))<.0006,(y,x)
    left,slot,right=[hull.ray_cast((x,0.,.72),(0.,0.,-1.))[0].z for x in (.190,.206,.222)]
    assert .001<min(left,right)-slot<.004

    bows,rims=set(),set()
    for mesh in chairs:
        verts=[v.co[:] for v in mesh.vertices]
        def faces(mat):
            return [p for p in mesh.polygons if mesh.materials[p.material_index].name==mat]
        def tree(group):
            return BVHTree.FromPolygons(verts,[p.vertices[:] for p in group])
        shell=[p for p in faces(seats.BEECH) if p.center.x<0.]
        outer=tree(p for p in shell if p.normal.x<0.)
        inner=tree(p for p in shell if p.normal.x>0.)
        wire,bracket,cup=[tree(faces(mat)) for mat in (seats.WIRE,seats.COVER,seats.MOULDING)]
        # The two mounts must bite into the backing without emerging on
        # the upholstered side. The cup is only attached to its bracket.
        for mount in (wire,bracket):
            assert mount.overlap(outer) and not mount.overlap(inner),mesh.name
        assert bracket.overlap(cup) and not wire.overlap(cup),mesh.name
        bows.add(round(min(p.center.x for p in faces(seats.WIRE)
                           if abs(p.center.y)<.03 and .32<p.center.z<.38),4))
        rims.add(round(max(p.center.z for p in faces(seats.MOULDING)),4))
    assert len(bows)==len(rims)==len(chairs)
    print('Y03 007 arm profile, cap recess and',len(chairs),'pocket and cup mounts OK',flush=True)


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
    check_fittings(objects[4:],lod)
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
    if lod==0:
        check_sightlines(sc)
    return sc

def optics(scene):
    """Physical lights feed the glare threshold. No screen-space placement."""
    if not hasattr(scene,'compositing_node_group'):
        return
    tree=bpy.data.node_groups.new('礼堂 · 光圈与溢光','CompositorNodeTree')
    scene.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    prev=tree.nodes.new('CompositorNodeRLayers')
    for i,(kind,brightness,threshold) in enumerate((('Streaks',.013,28.),('Fog Glow',.175,2.8))):
        node=tree.nodes.new('CompositorNodeGlare')
        node.location=(300*(i+1),0.)
        node.inputs['Type'].default_value=kind
        node.inputs['Quality'].default_value='High'
        node.inputs['Threshold'].default_value=threshold
        node.inputs['Strength'].default_value=brightness
        node.inputs['Size'].default_value=.165
        if i==0:
            for name,value in (('Streaks',12),('Streaks Angle',.146),('Iterations',3),
                               ('Color Modulation',.018),('Fade',.905)):
                node.inputs[name].default_value=value
        tree.links.new(prev.outputs[0],node.inputs[0])
        prev=node
    out=tree.nodes.new('NodeGroupOutput')
    out.location=(920,0)
    tree.links.new(prev.outputs[0],out.inputs[0])
    scene.render.use_compositing=True


def cameras(sc,args):
    optics(sc)
    sc.world=bpy.data.worlds.new('室内')
    sc.world.color=(.03,.03,.03)
    sc.render.engine='CYCLES'
    sc.cycles.samples=args.samples
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=6
    sc.cycles.diffuse_bounces=4
    sc.render.resolution_x=args.width
    sc.render.resolution_y=round(args.width*1133/1700)
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=args.threads
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=args.exposure
    sc.render.image_settings.file_format='PNG'
    for name,eye,target,lens in (
        ('seating',*T181[:3]),
        ('stage',(-5.55,-1.89,4.71),(10.5,5.71,5.52),18.)):
        if args.angle and args.angle!=name:
            continue
        cam=bpy.data.cameras.new(name)
        cam.lens=lens
        if name=='seating':
            cam.shift_x,cam.shift_y=T181[3:]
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
    parser.add_argument('--angle',choices=('seating','stage'))
    parser.add_argument('--lod',choices=(0,1,2),type=int)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    args.out=args.out.resolve()
    args.out.mkdir(exist_ok=True,parents=True)
    for lod in ((2,1,0) if args.lod is None else (args.lod,)):
        scene=check(lod)
    if args.render or args.save:
        cameras(scene,args)
