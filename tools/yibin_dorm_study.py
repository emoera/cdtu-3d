"""Generate a standalone Y38 sample in Blender, with optional stills.

blender -b --factory-startup --python-exit-code 1 -P tools/yibin_dorm_study.py \
    -- build/Y38 --render all --width 1080 --samples 32
"""
import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from campuskit import Kit
import yibin_dorm as dorm
import yibin_dorm_wash as wash
from yibin_furniture import smooth

VIEWS = {
    # 00:22.5 inset, 01:34.5 empty bunks and 01:00.5 washstand
    'aisle': ((0., -2.56, 1.41), (0., 2.6, 1.16), 19., 3/4),
    'desk': ((.515, 0., 1.58), (-1.42, 0., 1.39), 13.2, 4/3),
    'wash': ((.53, 3.05, 1.50), (-1.49, 3.82, 1.17), 24., 16/10),
}


def assemble(scene):
    scene.unit_settings.system = 'METRIC'
    scene.name = '宜宾 · 独立四人间样例'
    scene['reference'] = 'Y38 · https://www.bilibili.com/video/BV116Kq6wED6/'
    scene['comparison'] = 'Y55 · 2024 年转图同有四级抽屉梯，图示挖口与 Y38 金属拉手不同。'
    scene['scope'] = '空房陈设示意。尺寸、饰面均为推定，未确定楼栋、房号或交付型号。'
    scene['layout'] = '01:10–01:16 洗漱台与两隔间可以左右互换，本例沿用视频朝向。'
    scene['bed'] = '01:30 字幕标注 0.8 × 1.9 m，另提及 0.9 × 2.0 m 床垫。本例按前者建床板。'
    room = bpy.data.collections.new('Y38 · 四人间')
    scene.collection.children.link(room)
    dorm.finishes(Kit())

    def part(name, build, *args):
        b = dorm.RoomKit(name, room, 38+len(room.objects))
        build(b, *args)
        obj = b.flush()
        assert not obj.data.validate() and all(p.area > 1e-10 for p in obj.data.polygons)
        smooth(obj.data)
        bevel = obj.modifiers.new('边缘倒角', 'BEVEL')
        bevel.width = .0012
        bevel.segments = 2
        bevel.harden_normals = True
        return obj

    part('房间与设备', dorm.shell)
    part('盥洗阳台', wash.build)
    # The small along-wall offsets are installation estimates. Neither wall
    # nor the clear width changes when seating the two sets independently.
    for side, name, offset in ((-1, '左侧床组', .012), (1, '右侧床组', -.021)):
        row = part(name, dorm.pair, side)
        row.location = (side*1.8, offset, 0.)
        row.rotation_euler.z = side*pi/2
    bpy.context.view_layer.update()
    return room


def setup(scene, args):
    lights = bpy.data.collections.new('Y38 · 观察机位与照明')
    scene.collection.children.link(lights)
    scene.world = bpy.data.worlds.new('窗外漫射光')
    if bpy.app.version < (5, 0, 0):
        scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.67, .82, 1., 1.)
    bg.inputs[1].default_value = 2.6

    def aim(data, start, target):
        obj = bpy.data.objects.new(data.name, data)
        lights.objects.link(obj)
        obj.location = start
        obj.rotation_euler = (Vector(target)-Vector(start)).to_track_quat('-Z', 'Y').to_euler()
        return obj

    for name, pos, end, size, power, colour in (
        ('窗光', (-.38, 5.17, 2.28), (0., 0., 1.18), 2.22, 132., (.69, .83, 1.)),
        ('顶灯', (0., .26, 2.995), (0., .26, 0.), .39, 52., (1., .84, .66)),
        ('反光', (0., -1.79, 1.82), (0., -.48, 1.63), 1.53, 5., (1., .91, .79))):
        lamp = bpy.data.lights.new(name, 'AREA')
        lamp.energy, lamp.size, lamp.color = power, size, colour
        lamp.shape = 'DISK'
        aim(lamp, pos, end).visible_glossy = False
    shots = {}
    for name, (pos, end, lens, ratio) in VIEWS.items():
        cam = bpy.data.cameras.new('Y38 · '+name)
        cam.lens, cam.clip_start = lens, .02
        shots[name] = aim(cam, pos, end)
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    scene.cycles.samples = args.samples
    import _cycles
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - High Contrast'
    scene.view_settings.exposure = .1
    return shots


def main(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assemble(scene)
    shots = setup(scene, args)

    def view(name):
        scene.camera = shots[name]
        scene.render.resolution_x = args.width
        scene.render.resolution_y = round(args.width / VIEWS[name][-1])
        scene.render.filepath = '//Y38-'+name+'.png'

    view('aisle')
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Y38.blend'), compress=True)
    if args.render:
        for name in shots if args.render == 'all' else (args.render,):
            view(name)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--render', choices=(*VIEWS, 'all'))
    parser.add_argument('--width', type=int, default=900)
    parser.add_argument('--samples', type=int, default=24)
    parser.add_argument('--threads', type=int, default=2)
    main(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
