"""Fixed interior reviews at standing height in the actual Yibin meshes.

    blender -b -t 2 --python-exit-code 1 -P tools/yibin_inside.py -- /tmp/inside

The optional --view switch renders just one wing. Uses the project's sky and
glass, local daylight orientation and an indoor exposure. No cutaway walls,
hidden camera lights, other buildings or landscaping. Does not save a .blend.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import lookdev
import photography
import yibin_facades


def render(args, item, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 4
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * .625)
    sc.render.resolution_percentage = 100
    sc.world = bpy.data.worlds.new('Daylight')
    sc.world.use_nodes = True
    campuskit.base_palette()
    b = campuskit.Kit(item['name'], lod=args.lod)
    kind = item['kind']
    w, d, h = item['size']
    yibin_facades.build(b, kind, w, d, h, item['floors'], seed=seed,
                        entrance=item['entry'], courtyard=item['court'])
    obj = b.flush()
    assert not obj.data.validate(), item['name']
    turn = Matrix.Rotation(math.radians(item['pose'][2]), 3, 'Z')
    obj.rotation_euler = turn.to_euler()
    if kind == 'tongbo':
        level = 3*h/item['floors'] + .092
        eye = (7.26, -d/2+3.09, level+1.60)
        target = (0.12, -d/2+3.49, level+1.40)
        lens = 24
    else:
        level = h*.31+.0015
        eye = (4.13, -d/2+5.32, level+1.60)
        target = (-6.32, -d/2+4.08, level+1.89)
        lens = 23
    cam = bpy.data.cameras.new(kind)
    co = bpy.data.objects.new('Eye', cam)
    sc.collection.objects.link(co)
    co.location = turn @ Vector(eye)
    co.rotation_euler = (turn @ Vector(target)-co.location).to_track_quat('-Z','Y').to_euler()
    sc.camera = co
    cam.lens = lens
    cam.clip_start = .025
    lookdev.apply(sc, 'final', 10.1)
    photography.daylight(sc, 10.1)
    for m in bpy.data.materials:
        if m.name.startswith('glass_room'):
            photography.glass(m)
    sc.view_settings.exposure = args.exposure
    sc.render.filepath = str(args.out.resolve() / (kind+'.png'))
    print(kind, len(obj.data.loop_triangles), 'triangles', 'eye', eye, 'target', target, flush=True)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--width', type=int, default=960)
    parser.add_argument('--lod', type=int, choices=(0,1), default=0)
    parser.add_argument('--view', choices=('tongbo', 'activity'))
    parser.add_argument('--exposure', type=float, default=2.0)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    args.out.mkdir(parents=True, exist_ok=True)
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    for i, item in enumerate(plan['buildings']):
        if item['kind'] in ('tongbo','activity') and (not args.view or args.view==item['kind']):
            render(args, item, 100+i)
