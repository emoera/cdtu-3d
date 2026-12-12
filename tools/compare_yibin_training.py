r"""Render one side of the Y48 comparison in Blender 5.2.

To inspect the same view in context, pass --assembled FILE for a full campus.
Use a fresh process per checkout so the plan and Python modules always match.
For the pre-Y48 view, ../old below is a checkout of df4f79c.

    blender -b --factory-startup -t 1 --python-exit-code 1 \
        -P tools/compare_yibin_training.py -- --source ../old build/training-before.png
    blender -b --factory-startup -t 1 --python-exit-code 1 \
        -P tools/compare_yibin_training.py -- --source . build/training-after.png
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Raised and pulled back slightly from web/viewer.js's training view.
# Both checkouts use this exact frame in campus coordinates (east, north, up).
EYE = (-146.37, -105.94, 89.6)
TARGET = (-312.79, -177.52, 6.87)
LENS = 41.
SUN = (.245, .921, .982)
IDS = {'S06', 'S07', 'S07C', 'S08'}


def buildings(source, scene):
    sys.path.insert(0, str(source / 'src'))
    import campuskit as kit
    import photography
    import yibin_facades
    import yibin_roofs

    plan = json.loads((source / 'data/yibin/site.json').read_text(encoding='utf-8'))
    kit.base_palette()
    built = set()
    for index, part in enumerate(plan['buildings']):
        zone = part['id']
        if zone not in IDS:
            # yibin_roofs needs the original indices to place fans, and all
            # neighbour envelopes for clearance. Skip their geometry only.
            part['kind'] = 'skip'
            continue
        built.add(zone)
        x, y, yaw = part['pose']
        root = bpy.data.objects.new(zone, None)
        scene.collection.objects.link(root)
        root.location = (x, y, .134)
        root.rotation_euler.z = math.radians(yaw)
        b = kit.Kit(part['name'], lod=0, parent=root)
        if part['kind'] == 'training':
            import yibin_training
            import yibin_training_fitout
            import yibin_training_hall

            if zone == 'S08':
                yibin_training_hall.build(b)
            else:
                yibin_training.build(b, zone)
                yibin_training_fitout.build(b, zone)
        else:
            # The earlier lab and gym envelopes have separate footings.
            w, d, h = part['size']
            yibin_facades.build(b, part['kind'], w, d, h, part['floors'], seed=100 + index,
                                entrance=part['entry'], courtyard=part['court'])
            b.flush()
            b.box((0, 0, -.105), (w - .6, d - .6, .204), 'concrete')
        b.flush()
        print(zone, part['kind'], x, y, yaw, flush=True)
    if built not in (IDS, IDS - {'S07C'}):
        raise ValueError(f'Missing Y48 buildings in {source}')
    yibin_roofs.build(plan, scene.collection, 0)
    for mat in bpy.data.materials:
        if mat.name.startswith('glass_room'):
            photography.glass(mat)
    base = kit.Kit('Studio')
    base.define('matte', '#969b9e', rough=.92)
    base.box((-315., -172., -.04), (1500., 1500., .21), 'matte')
    base.flush()


def studio(scene):
    scene.world = bpy.data.worlds.new('Sky')
    background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    background.inputs['Color'].default_value = (.61, .79, 1., 1.)
    background.inputs['Strength'].default_value = .53
    sun = bpy.data.lights.new('Daylight', 'SUN')
    sun.energy, sun.angle = 4.15, .069
    sun.color = (1., .902, .772)
    light = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(light)
    light.rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .19


def camera_at_site(scene):
    lens = bpy.data.cameras.new('Y48')
    lens.clip_end = 8500.
    lens.sensor_width = 36.
    lens.lens = LENS
    camera = bpy.data.objects.new(lens.name, lens)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = EYE
    camera.rotation_euler = (Vector(TARGET) - Vector(EYE)).to_track_quat('-Z', 'Y').to_euler()


def render(source, output, width, samples, assembled=None, threads=1, frame=451):
    if assembled:
        bpy.ops.wm.open_mainfile(filepath=str(assembled.resolve()), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        if not any(o.get('source_id') == 'S07C' for o in scene.objects):
            raise ValueError('Expected a complete Yibin campus including the Y48 link.')
        scene.frame_set(frame)
        scene.render.use_motion_blur = False
        scene.render.use_border = False
        scene.cycles.device = 'CPU'
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        buildings(source, scene)
        studio(scene)
    camera_at_site(scene)
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode, scene.render.threads = 'FIXED', threads
    scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.adaptive_min_samples = 4
    scene.cycles.adaptive_threshold = .04
    scene.cycles.transparent_max_bounces = 32 if assembled else 12
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--assembled', type=Path)
    parser.add_argument('--frame', type=int, default=451, help='Campus lighting and plant motion')
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--width', type=int, default=1440)
    parser.add_argument('--samples', type=int, default=8)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    if args.width < 16 or args.width % 16 or args.samples < 1:
        parser.error('Width must be a positive multiple of 16 and samples must be positive.')
    if args.threads < 1 or not 1 <= args.frame <= 1440:
        parser.error('Choose a positive thread count and a frame in 1..1440.')
    render(args.source.resolve(), args.output.resolve(), args.width, args.samples,
           args.assembled, args.threads, args.frame)
