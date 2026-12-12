"""Render native-resolution frames in Blender and encode a checked delivery.

Usage: blender -b campus.blend -P tools/film.py -- --out output --engine eevee
Use the same scene revision for every frame in a target directory.
"""
import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import render_yibin


def configure_shutter(sc, shutter):
    r = sc.render
    r.use_motion_blur = bool(shutter)
    r.motion_blur_shutter = shutter
    if shutter:
        r.motion_blur_position = 'CENTER'


def render_sequence(sc, shutter):
    """Keep centered exposures inside each 180-frame camera move."""
    # Cycles can latch the shutter for an entire animation render. Render the
    # first and last frames separately, then skip them via use_overwrite=False.
    if shutter:
        assert not sc.render.use_overwrite
        configure_shutter(sc, 0.)
        try:
            sc.frame_step = 180
            for first in (1, 180):
                sc.frame_start = first
                bpy.ops.render.render(animation=True)
        finally:
            sc.frame_start = sc.frame_step = 1
            configure_shutter(sc, shutter)
    bpy.ops.render.render(animation=True)


def run():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--engine',choices=('eevee','cycles'),default='eevee')
    p.add_argument('--samples',type=int,default=6)
    p.add_argument('--metal',action='store_true')
    p.add_argument('--test',default='')
    p.add_argument('--test-width',type=int,default=3840)
    p.add_argument('--shutter',type=float,default=0.0)
    p.add_argument('--rays',action='store_true')
    p.add_argument('--skip-encode',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    sc=bpy.context.scene;args.out=args.out.resolve()
    frames=args.out/'frames';frames.mkdir(parents=True,exist_ok=True)
    args.width=args.test_width if args.test else 3840;args.denoise=True;args.quality='movie'
    args.engine='CYCLES' if args.engine=='cycles' else ('BLENDER_EEVEE' if bpy.app.version>=(5,0,0) else 'BLENDER_EEVEE_NEXT')
    render_yibin.configure(sc,args)
    r=sc.render;r.fps=24;r.fps_base=1
    sc.frame_start=1;sc.frame_end=1440;sc.frame_step=1
    if not (0<=args.shutter<=1):p.error('Invalid shutter')
    configure_shutter(sc, args.shutter)
    if args.metal:
        r.compositor_device='GPU'
    if sc.name.startswith('CDTU') and 'lighting' in sc:
        sc.cycles.sample_clamp_direct=3.8
        sc.cycles.use_adaptive_sampling=False
        sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        r.filter_size=1.25
    if args.engine!='CYCLES':
        s=sc.eevee
        s.use_raytracing=args.rays
        if args.rays:
            opts=s.ray_tracing_options
            opts.resolution_scale='4'
            opts.screen_trace_quality=.37
            opts.trace_max_roughness=.42
            if hasattr(opts,'use_denoise'):opts.use_denoise=True
            if hasattr(opts,'denoise_temporal'):opts.denoise_temporal=False
        if hasattr(s,'use_fast_gi'):s.use_fast_gi=True
        if hasattr(s,'fast_gi_quality'):s.fast_gi_quality=.35
        if hasattr(s,'fast_gi_distance'):s.fast_gi_distance=2.5
        if hasattr(s,'fast_gi_ray_count'):s.fast_gi_ray_count=2
    assert sc.camera is not None
    if args.test:
        for frame in args.test.split(','):
            configure_shutter(sc, 0. if int(frame) % 180 in (0, 1) else args.shutter)
            args.render=frame
            render_yibin.render(sc,args)
        return
    r.image_settings.file_format='JPEG';r.image_settings.quality=97
    r.use_file_extension=True;r.use_placeholder=False;r.use_overwrite=False
    prefix='PD' if sc.get('campus')=='pidu' else 'YB'
    r.filepath=str(frames/(prefix+'-####'))
    conf={'scene':bpy.path.basename(bpy.data.filepath),'engine':args.engine,'samples':args.samples,
          'rays':args.rays,**({'shutter':args.shutter,'shutter_cut_guard':True} if args.shutter else {}),'width':3840,'height':2160,'fps':24,'frames':1440}
    confpath=args.out/'render.json'
    if confpath.exists() and json.loads(confpath.read_text())!=conf:raise ValueError('Different settings; use a new directory.')
    confpath.write_text(json.dumps(conf,indent=2))
    def filename(i):return frames/(prefix+'-%04d.jpg'%i)
    def intact(file):
        if not file.is_file() or file.stat().st_size<1024:return False
        with file.open('rb') as f:
            if f.read(2)!=b'\xff\xd8':return False
            f.seek(-2,2)
            return f.read()==b'\xff\xd9'
    for i in range(1,1441):
        f=filename(i)
        if f.exists() and not intact(f):f.rename(f.with_suffix('.incomplete-'+str(int(time.time()))))
    if any(not filename(i).exists() for i in range(1,1441)):
        render_sequence(sc, args.shutter)
    if not all(intact(filename(f)) for f in range(1,1441)):raise RuntimeError('Sequence incomplete')
    if not args.skip_encode:
        subprocess.run([sys.executable if 'blender' not in Path(sys.executable).name.lower() else shutil.which('python3'),str(Path(__file__).with_name('encode.py')),str(args.out)],check=True)
    print('CDTU | completed 1440 frames',flush=True)
if __name__=='__main__':run()
