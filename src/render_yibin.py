"""Reproducible Blender render and quality checks for both campuses."""
import bpy, time
def configure(sc,args):
    sc.render.engine=args.engine
    sc.render.resolution_x=args.width;sc.render.resolution_y=round(args.width*9/16)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=12
    sc.render.use_persistent_data=True
    if not args.metal and hasattr(sc.render,'compositor_device'):
        sc.render.compositor_device='CPU'
    if args.engine=='CYCLES':
        sc.cycles.use_denoising=args.denoise
        sc.cycles.samples=args.samples
        sc.cycles.max_bounces=5 if args.quality=='final' else 3
        sc.cycles.diffuse_bounces=2 if args.quality=='final' else 1
        sc.cycles.glossy_bounces=2
        sc.cycles.transmission_bounces=3
        sc.cycles.sample_clamp_indirect=5
        sc.cycles.transparent_max_bounces=32
        sc.cycles.adaptive_threshold=.045
        if args.metal:
            prefs=bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type='METAL';prefs.refresh_devices()
            for device in prefs.devices:device.use=device.type=='METAL'
            if not any(d.use for d in prefs.devices):raise RuntimeError('No Metal GPU found')
            sc.cycles.device='GPU'
        else:sc.cycles.device='CPU'
    elif hasattr(sc,'eevee'):
        sc.eevee.taa_render_samples=args.samples
def render(sc,args):
    if not args.render:return
    for f in args.render.split(','):
        frame=int(f)
        sc.frame_set(frame);t=time.monotonic()
        sc.render.filepath=str(args.out/(sc.get('campus','yibin').title()+'-%04d.png'%frame))
        bpy.ops.render.render(write_still=True)
        print('CDTU | rendered',frame,round(time.monotonic()-t,2),flush=True)
