"""Render the two moving 30-second edits from their packed Blender projects.

blender -b CDTU-Yibin.blend -P tools/render_campuses.py -- --out plates --metal
Use --frames 1,72,144 or --frames 1:144 for a contact sheet or partial render.
Each frame is rendered from the native camera in the full 3D scene.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import campus_cinema as cine


def parse():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--width',type=int,default=3840)
    parser.add_argument('--frames',default='1:720')
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--inside',type=int,default=32)
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--gpu-denoise',action='store_true',
                        help='Use the Metal GPU for OIDN and compositing')
    parser.add_argument('--prefilter',default='ACCURATE',choices=('NONE','FAST','ACCURATE'))
    parser.add_argument('--raw',action='store_true',help='Do not run the Cycles denoiser')
    parser.add_argument('--shutter',type=float,default=.40)
    parser.add_argument('--save-edit',type=Path,help='Optional separate .blend with the 30 s camera')
    parser.add_argument('--test-only',action='store_true',help='Build the camera without rendering')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.width<160 or args.width%16 or not 0<=args.shutter<=.75 or min(args.samples,args.inside)<1:
        raise ValueError('Invalid camera / sampling options')
    if args.gpu_denoise and (not args.metal or args.raw):
        parser.error('--gpu-denoise requires --metal and a denoised render')
    return args


def sequence(spec):
    for part in spec.split(','):
        lo,sep,hi=part.partition(':')
        first=int(lo)
        last=int(hi) if sep else first
        if not 1<=first<=last<=cine.END:
            raise ValueError('Invalid frame range '+part)
        yield from range(first,last+1)


def build_camera(sc,campus):
    # Keep the original fly-through in its object, with the native, editable
    # traffic curves untouched. Do not interpolate the old sun between cuts.
    sc.frame_set(271 if campus=='yibin' else 1)
    for o in sc.objects:
        if o.type=='LIGHT' and o.data.type=='SUN':
            o.animation_data_clear()
            o.data.animation_data_clear()
    if campus=='yibin':
        sc.world.node_tree.animation_data_clear()
        # Do not let the long-form edit change air density at 180-frame
        # boundaries within this shorter cut. Keep the same extinction on
        # the forest in a reflection as on a direct view of the valley.
        optics=getattr(sc,'compositing_node_group',None)
        if optics:
            optics.animation_data_clear()
            mix=next(n for n in optics.nodes if n.label=='远处空气散射')
            fac=next(s for s in mix.inputs if s.identifier=='Factor_Float')
            fac.links[0].from_node.inputs[1].default_value=.443
            sat=next(n for n in optics.nodes if n.label=='日光色彩')
            sat.inputs['Saturation'].default_value=.974
            backdrop=bpy.data.materials.get('mountain')
            if backdrop and backdrop.node_tree:
                level=backdrop.node_tree.nodes.get('YB reflected air strength')
                if level:
                    backdrop.node_tree.animation_data_clear()
                    level.inputs[1].default_value=.443
    sc.frame_start,sc.frame_end=1,cine.END
    sc.render.fps=cine.FPS
    sc.render.fps_base=1
    sc.timeline_markers.clear()
    track=bpy.data.collections.new('12 · 双校区短片')
    sc.collection.children.link(track)
    base=sc.view_settings.exposure
    look=sc.view_settings.look
    # Separate cameras prevent any motion blur from crossing a cut.
    cameras={}
    for index,shot in enumerate(cine.shots(campus)):
        title=f'镜头 {index+1:02d} · {shot.name}'
        lens=bpy.data.cameras.new(title)
        cam=bpy.data.objects.new(title,lens)
        track.objects.link(cam)
        lens.clip_start=.058
        lens.clip_end=9000
        lens.sensor_fit='HORIZONTAL'
        lens.sensor_width=36.
        lens.lens=shot.lens
        lens.dof.use_dof=True
        lens.dof.aperture_fstop=6.3 if shot.kind=='road' else 8.
        lens.dof.aperture_blades=9
        marker=sc.timeline_markers.new(title,frame=shot.start)
        marker.camera=cam
        cams=[]
        for f in range(shot.start,shot.end+1):
            eye,target,mm=cine.pose(campus,f)
            direction=Vector(target)-Vector(eye)
            if abs(mm-shot.lens)>.001 or direction.length<.2:
                raise ValueError('Invalid camera at %d'%f)
            cam.location=eye
            cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler('XYZ',cam.rotation_euler)
            lens.dof.focus_distance=direction.length
            cam.keyframe_insert('location',frame=f)
            cam.keyframe_insert('rotation_euler',frame=f)
            lens.dof.keyframe_insert('focus_distance',frame=f)
            cameras[f]=(cam,shot)
            delta,lamps=cine.lighting(campus,f)
            sc.view_settings.exposure=base+delta
            sc.keyframe_insert(data_path='view_settings.exposure',frame=f)
            if f==shot.start:
                for j,(x,y,z,energy,dia) in enumerate(lamps):
                    data=bpy.data.lights.new(f'{title} · 补光 {j+1}',type='AREA')
                    data.shape='DISK'
                    data.size=dia
                    data.color=(1.,.929,.82)
                    data.specular_factor=.24
                    light=bpy.data.objects.new(data.name,data)
                    track.objects.link(light)
                    light.location=(x,y,z)
                    # Indirect daylight fill. Reflections must come from
                    # the real luminaires and skylight, never the softboxes.
                    if campus=='yibin':
                        data.specular_factor=0.
                        light.visible_glossy=False
                    for t,amount in [(shot.start-1,0.),(shot.start,energy),(shot.end,energy),(shot.end+1,0.)]:
                        data.energy=amount
                        data.keyframe_insert('energy',frame=t)
                    cams.append(data)
            if len(lamps)!=len(cams):
                raise ValueError('Inconsistent fixture count at frame %d'%f)
    if len(cameras)!=cine.END:
        raise ValueError('Missing footage')
    sc.frame_set(1)
    sc.camera=cameras[1][0]
    return cameras,base,look


def settings(sc,opt):
    r=sc.render
    r.resolution_x=opt.width
    r.resolution_y=opt.width*9//16
    r.resolution_percentage=100
    r.pixel_aspect_x=r.pixel_aspect_y=1.
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=15
    r.use_file_extension=True
    r.use_persistent_data=True
    r.use_motion_blur=bool(opt.shutter)
    r.motion_blur_shutter=opt.shutter
    r.motion_blur_position='CENTER'
    r.engine='CYCLES'
    sc.cycles.use_denoising=not opt.raw
    if not opt.raw:
        sc.cycles.denoising_prefilter=opt.prefilter
    if opt.gpu_denoise:
        sc.cycles.denoising_use_gpu=True
        r.compositor_device='GPU'
        r.compositor_precision='AUTO'
    sc.cycles.transparent_max_bounces=32
    sc.cycles.sample_clamp_indirect=4.5
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.032
    sc.cycles.adaptive_min_samples=min(opt.samples,5)
    sc.cycles.samples=opt.samples
    sc.cycles.use_animated_seed=False
    if opt.metal:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='METAL'
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use=dev.type=='METAL'
        if not any(dev.use for dev in prefs.devices):
            raise RuntimeError('Metal GPU unavailable')
        sc.cycles.device='GPU'
    else:
        sc.cycles.device='CPU'


def path_hash(f):
    h=hashlib.sha256()
    with open(f,'rb') as fp:
        for chunk in iter(lambda:fp.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()


def ready(filename,w):
    if not filename.exists() or filename.stat().st_size<1024:
        return False
    with filename.open('rb') as f:
        h=f.read(24)
        if not h.startswith(b'\x89PNG\r\n\x1a\n') or int.from_bytes(h[16:20],'big')!=w or int.from_bytes(h[20:24],'big')!=w*9//16:
            return False
        f.seek(-8,2)
        return f.read()==b'IEND\xaeB\x60\x82'


def main():
    opt=parse()
    sc=bpy.context.scene
    campus=sc['campus']
    output=opt.out.resolve()/campus
    output.mkdir(exist_ok=True,parents=True)
    frames=list(sequence(opt.frames))
    conf={k:v for k,v in vars(opt).items() if k not in ('out','frames','save_edit','test_only')}
    conf['blender']=bpy.app.version_string
    conf['source']=path_hash(bpy.data.filepath)
    conf['scripts']={p.name:path_hash(p) for p in (Path(__file__),Path(cine.__file__),ROOT/'src/mobility.py')}
    spec=output/'render.json'
    if spec.exists() and json.loads(spec.read_text())!=conf:
        raise ValueError('Source or settings changed, choose another output')
    spec.write_text(json.dumps(conf,indent=2)+'\n')
    cams,base,look=build_camera(sc,campus)
    settings(sc,opt)
    print('Camera edit',campus,sc.frame_end,len(sc.timeline_markers),flush=True)
    if opt.save_edit:
        if opt.save_edit.exists() or opt.save_edit.suffix.lower()!='.blend':
            raise FileExistsError('Use a new .blend path for the optional edit')
        bpy.ops.wm.save_as_mainfile(filepath=str(opt.save_edit.resolve()),compress=True,copy=True)
    if opt.test_only:
        return
    for f in frames:
        dest=output/f'{campus}-{f:04d}.png'
        if ready(dest,opt.width):
            print('Checked existing',dest.name,flush=True)
            continue
        tick=time.monotonic()
        sc.frame_set(f)
        cam,shot=cams[f]
        sc.camera=cam
        inside=shot.kind=='interior'
        sc.view_settings.look='None' if inside else look
        delta,_=cine.lighting(campus,f)
        assert abs(sc.view_settings.exposure-(base+delta))<.001
        sc.cycles.samples=opt.inside if inside else opt.samples
        sc.cycles.diffuse_bounces=4 if inside else 2
        sc.cycles.max_bounces=5 if inside else 4
        sc.cycles.transmission_bounces=4 if inside else 3
        sc.cycles.glossy_bounces=2
        temp=dest.with_name('.render-'+dest.name)
        sc.render.filepath=str(temp)
        bpy.ops.render.render(write_still=True)
        if not ready(temp,opt.width):
            raise IOError('Incomplete image '+str(temp))
        temp.replace(dest)
        print(f'PLATE {campus} {f:04d} {shot.name} {time.monotonic()-tick:.2f}s',flush=True)


if __name__=='__main__':
    main()
