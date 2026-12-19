"""Render a small set of indoor checkpoints without changing the saved project.

Run with Blender, for example
blender -b outputs/pidu/CDTU-Pidu.blend -P tools/render_interior_review.py -- --campus pidu --out outputs/check
"""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector


# In metres, Blender XYZ. Lighting is indicative, not a surveyed fixture plan.
SHOTS = {
    'pidu': [
        ('reading', (122.6747, -66.5845, 6.554), (113.2049, -70.4281, 6.214), 19,
         [(119.4, -65.7, 8.02, 390, 4), (114, -71.7, 8.02, 490, 4)]),
        ('changhong', (101.5256, 130.2793, 3.854), (112.9658, 149.8858, 5.604), 16,
         [(106, 136, 9.0, 2000, 8), (116, 144, 11, 2450, 9), (114, 149, 9, 800, 4)]),
    ],
    'yibin': [
        ('forum', (-173.18, 100.479, 1.894), (-159.641, 86.654, 4.01), 17,
         [(-171, 95, 6.63, 935, 5), (-162, 90, 6.63, 1540, 5)]),
        ('stair', (-244.6085, -.4748, 1.854), (-252.903, 13.738, 2.294), 21,
         [(-246, 2, 3.68, 420, 4), (-254, 12, 7.95, 1450, 5)]),
        ('dining', (-251.2411, -9.2074, 1.81), (-260.8221, 10.9134, 1.72), 21,
         [(-254.834, -1.6621, 3.62, 530, 6), (-266.44, 9.3516, 3.62, 740, 7)]),
    ],
}


def checkpoint(scene, args, name, eye, target, focal, fixtures):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = focal
    cam.data.clip_end = 8000
    lamps = []
    for x, y, z, energy, size in fixtures:
        light = bpy.data.lights.new('Diffuse ceiling', 'AREA')
        light.energy, light.size, light.color = energy, size, (1, .94, .865)
        light.specular_factor = .35
        lamp = bpy.data.objects.new('Ceiling', light)
        scene.collection.objects.link(lamp)
        lamp.location = (x, y, z)
        lamps.append(lamp)
    scene.render.filepath = str((args.out / f'{args.campus}-{name}.jpg').resolve())
    bpy.ops.render.render(write_still=True)
    for obj in lamps + [cam]:
        bpy.data.objects.remove(obj, do_unlink=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--campus', required=True, choices=SHOTS)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--width', type=int, default=1600)
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--only', choices=[s[0] for campus in SHOTS.values() for s in campus])
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.use_compositing = False
    sc.render.use_motion_blur = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * 9 / 16)
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 94
    sc.render.use_persistent_data = True
    sc.cycles.samples = args.samples
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.use_denoising = True
    if args.metal:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == 'METAL'
        if any(d.use for d in prefs.devices):
            sc.cycles.device = 'GPU'
    for marker in sc.timeline_markers:
        marker.camera = None
    for shot in SHOTS[args.campus]:
        if args.only is None or args.only == shot[0]:
            checkpoint(sc, args, *shot)


if __name__ == '__main__':
    main()
