"""Generate the independent Y56 hall with editable linked seating.

blender -b --factory-startup --python-exit-code 1 -P tools/yibin_lecture_study.py \
    -- build/Y56 --render all --width 1080 --samples 32
"""
import argparse
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from campuskit import Kit
import yibin_lecture as hall

# (origin, yaw/down/roll in radians, focal length in reference pixels, format)
VIEWS = {
    'front': ((-.077, -17.83, 3.590), (-.0258, .1583, .006), 494., (660, 440)),
    'back': ((.026, -17.70, 3.321), (.0082, .316, .011), 562., (800, 600)),
    'aisle': ((-4.22, -12.62, 2.49), (-.327, .023, -.017), 527., (553, 415)),
    'reverse': ((-5.87, -2.04, 1.586), (3.695, .022, -.004), 573., (547, 411)),
}


def assemble(scene):
    scene.name = '宜宾 · 阶梯报告厅独立样间'
    scene.unit_settings.system = 'METRIC'
    scene['reference'] = 'Y56 · 2020-11-07 · https://m.163.com/dy/article/FR0CERR40514AU89.html'
    scene['second'] = '宜宾新闻网 · http://www.ybxww.com/news/html/202011/418830.shtml · 仅核图像缓存'
    scene['comparison'] = '校方近景 https://yb.cdtu.edu.cn/info/1226/7092.htm · 侧窗和后区 https://www.bilibili.com/video/BV1zT421U72g/'
    scene['scope'] = '未落位。彭炳楼 1A001 与 1A002 有近似陈设，不能唯一认定。不拼入 1A101、图书馆报告厅或 Y03。'
    scene['estimate'] = '以座椅横距 0.56 m 假设拟合。13 排、后区、开窗、坡度及设备为示意，不表示实际容量、实测尺寸或指定型号。'
    scene['media'] = '空厅，侧屏关闭，主幕受室内光照。无人物、活动内容或原始影像。'
    scene['seats'] = '座椅形制据近景补全。绒面、木壳、座牌装配和压痕差异为示意。排号为模型索引，非实际座号。'
    room = bpy.data.collections.new('Y56 · 报告厅')
    scene.collection.children.link(room)
    hall.finishes(Kit())
    hall.tags.finish(bpy.data.materials[hall.GOLD])

    def part(name, build, collection, radius=0., args=()):
        b = Kit(name, collection)
        build(b, *args)
        obj = b.flush()
        assert not obj.data.validate(), name
        obj.data.polygons.foreach_set('use_smooth', [True]*len(obj.data.polygons))
        obj.data.set_sharp_from_angle(angle=.78)
        if radius:
            bevel = obj.modifiers.new('微倒角', 'BEVEL')
            bevel.width = radius
            bevel.segments = 2
            bevel.harden_normals = True
        return obj

    for name, build, radius in (
        ('墙板、门窗与侧屏', hall.shell, .002), ('层级与踏步', hall.tiers, .002),
        ('曲面吊顶', hall.ceiling, 0.), ('主席台与投影', hall.dais, .002),
        ('首排条桌', hall.front_tables, .003), ('白盆绿植', hall.pots, 0.),
    ):
        part(name, build, room, radius)
    shared = {}
    rng = Random(5600)
    for row in range(hall.ROWS):
        group = bpy.data.collections.new(f'Y56 · 第 {row+1:02d} 排')
        room.children.link(group)
        for key, center, count, angle in hall.blocks(row):
            variants = rng.sample(range(hall.VARIANTS), count)
            for kind, builder, n in (('座椅', hall.seat, count), ('扶手', hall.arm, count+1)):
                for i in range(n):
                    args = (variants[i],) if builder == hall.seat else ()
                    slot = (kind, args)
                    if slot not in shared:
                        obj = shared[slot] = part(kind, builder, group, args=args)
                        obj.data['part'] = kind
                    else:
                        obj = bpy.data.objects.new(kind, shared[slot].data)
                        group.objects.link(obj)
                    obj.name = f'{row+1:02d} · {key} · {kind} {i+1:02d}'
                    if builder == hall.seat:
                        hall.tags.identify(obj, row, key, i)
                    local = (i-(n-1)*.5)*hall.WIDTH
                    obj.location = (center+local*cos(angle),
                                    -hall.FIRST-row*hall.PITCH+local*sin(angle),
                                    hall.level(row))
                    obj.rotation_euler.z = angle
    bpy.context.view_layer.update()
    return room


def setup(scene, args):
    lights = bpy.data.collections.new('Y56 · 灯光与相机')
    scene.collection.children.link(lights)
    scene.world = bpy.data.worlds.new('漫射天光')
    scene.world.color = (.39, .49, .62)

    def link(data, position):
        obj = bpy.data.objects.new(data.name, data)
        lights.objects.link(obj)
        obj.location = position
        return obj

    def area(name, pos, w, h, power, color, angle=0.):
        data = bpy.data.lights.new(name, 'AREA')
        data.shape = 'RECTANGLE'
        data.energy, data.color = power, color
        data.size, data.size_y = w, h
        obj = link(data, pos)
        obj.rotation_euler.y = angle
        obj.visible_glossy = False

    for i in range(8):
        area(f'弧顶灯槽 {i+1}', (0, -5.-i*1.93, 4.42+i*.135), 12.1, .38, 291., (1., .95, .91))
    area('主席台面光', (0, -2.1, 4.405), 9.31, 1.32, 426., (1., .94, .81))
    for sign in (-1, 1):
        lamp = bpy.data.lights.new('幕墙洗墙灯', 'SPOT')
        lamp.color = (1., .86, .6)
        lamp.energy = 33.
        lamp.shadow_soft_size = .038
        lamp.spot_size = 1.36
        lamp.spot_blend = .61
        lamp.use_shadow = True
        obj = link(lamp, (sign*4.82, -.49, 4.441))
        obj.rotation_euler.x = .32
        obj.visible_glossy = False
    area('左侧低窗', (-7.08, -6.30, 1.54), 2.29, 6., 361., (.73, .88, 1.), -pi/2)
    for y in (-6.6, -14.11):
        area('帘后透光', (7.05, y, 2.92), 3.16, 6., 204., (.78, .91, 1.), pi/2)
    shots = {}
    for name, (pos, (pan, down, roll), f, size) in VIEWS.items():
        cam = bpy.data.cameras.new('Y56 · '+name)
        cam.lens = 36.*f/size[0]
        cam.clip_start = .02
        shot = shots[name] = link(cam, pos)
        shot.rotation_mode = 'YXZ'
        shot.rotation_euler = (pi/2-down, roll, pan)
        shot['format'] = f'{size[0]} × {size[1]}'
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = args.threads
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    import _cycles
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - High Contrast'
    scene.view_settings.exposure = -.71
    bpy.context.view_layer.update()
    return shots


def main(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assemble(scene)
    shots = setup(scene, args)

    def view(name):
        w, h = VIEWS[name][-1]
        scene.camera = shots[name]
        scene.render.resolution_x = args.width
        scene.render.resolution_y = round(args.width*h/w)
        scene.render.filepath = '//Y56-'+name+'.png'

    view('front')
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Y56.blend'), compress=True)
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
    parser.add_argument('--threads', type=int, default=1)
    main(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
