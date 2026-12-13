"""Build the independent Y64 study. Blender 4.3+ or bpy.

blender -b --factory-startup --python-exit-code 1 -P tools/yibin_forum_study.py \
    -- build/Y64 --render all --width 1080 --samples 32
"""
import argparse
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from campuskit import Kit
import yibin_forum as hall
import yibin_forum_rows as rows
import yibin_forum_sign

# Position, yaw from +Y towards +X, elevation, roll of the right axis,
# focal length on a 36 mm sensor, principal shifts, reference dimensions.
# The robot camera follows the pinhole part of tools/fit_yibin_forum.py.
# A rectilinear Blender camera deliberately omits the small radial term.
VIEWS = {
    'robot': ((-8.91265, -11.60802, 2.38839), (.93488766, -.00565316, .01409765),
              21.11357, (-.000578, -.036438), (4719, 3047)),
    'front': ((.146, -11.3, 2.17), (0., 0., .009), 27.66, (0., 0.), (640, 427)),
    'aisle': ((-9.50, -11.34, 1.97), (1.0115, -.0676, -.045), 17.68, (0., -.0402), (640, 414)),
    'april': ((.124024,-13.416229,2.276920),(-.019791,-.019333,-.000174),
              22.926105,(0.,0.), (4080,2296)),
    'press': ((-6.764261,-1.510507,1.306194),(2.676690,.046027,-.022471),
              21.453067,(0.,0.),(4080,2296)),
    'reverse': ((3.97, -2.59, 1.61), (-2.59, .028, 0.), 14.6, (0., 0.), (16, 9)),
}


def assemble(scene):
    scene.name = 'Y64 · 学术报告厅比对样间'
    scene.unit_settings.system = 'METRIC'
    scene['reference'] = 'Y64 · 宜宾融媒 · https://pc.yibinrm.cn/cms/a/141874437/content'
    scene['comparison'] = 'Y57 · https://yb.cdtu.edu.cn/info/1237/8269.htm · Y57c · https://yb.cdtu.edu.cn/info/1240/7273.htm'
    scene['reverse'] = 'Y37 · https://www.bilibili.com/video/BV17U411Z7G8/ · 仅参照弧形台沿、后区和座椅'
    scene['Y66'] = '宜宾融媒 · 2026 年 4 月图书馆报告厅 · https://pc.yibinrm.cn/cms/a/131017363/content'
    scene['scope'] = 'Y64 与 Y66 图书馆报告厅的屏框、墙缝和灯具位置相符。房号、楼层待核。未落位。独立于 Y56 讲堂和 Y49 大礼堂。'
    scene['estimate'] = '假定舞台侧门高 2.10 米。弧顶、地台、排距、后墙和灯光为图像估计，不能据此确定实际尺寸或座位数。'
    scene['cameras'] = 'robot 为 Y64 直线投影，front 按 Y57c 主屏对齐，aisle 估计 Y57 侧后构图，reverse 为自选舞台回看，april 与 press 分别按 Y66a 和 Y66b 估算。'
    scene['labels'] = '排数、边座及座号为模型索引。后部装饰、两翼和侧门依对称和可见轮廓推估。'
    scene['media'] = '屏幕关闭。无人物、活动内容、校徽、视频或实拍贴图。'
    room = bpy.data.collections.new('Y64 · 学术报告厅')
    scene.collection.children.link(room)
    hall.finishes()

    def part(name, fn, radius=0., *args):
        kit = Kit(name, room)
        fn(kit, *args)
        obj = kit.flush()
        mesh = obj.data
        assert not mesh.validate(), name
        mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=.72)
        if radius:
            bevel = obj.modifiers.new('圆角', 'BEVEL')
            bevel.width = radius
            bevel.segments = 2
            bevel.harden_normals = True

    part('背景墙与吸声侧墙', hall.walls)
    part('后区墙板与回廊门', hall.gallery, .001)
    part('后墙双层立体字', yibin_forum_sign.build)
    part('舞台与弧形台沿', hall.deck, .001)
    part('浅金台口', hall.proscenium, .001)
    part('前后平顶及回风口', hall.ceiling)
    for i in range(len(hall.COVES)):
        part('弧形吊顶与灯带 %d' % (i+1), hall.cove, 0., i)
    part('关闭的主屏和侧屏', hall.displays, .0015)
    part('吊挂线阵列与侧音箱', hall.arrays, .002)
    part('主席台桌椅', hall.conference, .016)
    part('讲台', hall.lectern, .004)
    scene['seating'] = rows.build_rows(room)
    bpy.context.view_layer.update()
    return room


def setup(scene, args):
    lights = bpy.data.collections.new('Y64 · 照明与相机')
    scene.collection.children.link(lights)
    scene.world = bpy.data.worlds.new('Y64 · 室外暗场')
    scene.world.color = (.04, .04, .04)

    def link(data, pos):
        obj = bpy.data.objects.new(data.name, data)
        lights.objects.link(obj)
        obj.location = pos
        return obj

    def lamp(name, pos, aim, watts, size, color=(.91, .96, 1.), cone=None):
        data = bpy.data.lights.new(name, 'SPOT' if cone else 'AREA')
        data.energy, data.color = watts, color
        if cone:
            data.shadow_soft_size = size
            data.spot_size = cone
            data.spot_blend = .7
        else:
            data.shape = 'RECTANGLE'
            data.size, data.size_y = size
        obj = link(data, pos)
        obj.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        obj.visible_glossy = False

    # The lowest cap of each downlight is a circular n-gon. Derive
    # optical centres in world space after bending the ceiling ribbons.
    sources = []
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        mats = [k for k, m in enumerate(obj.data.materials) if m.name == hall.LIGHT]
        if not mats:
            continue
        for f in obj.data.polygons:
            if f.material_index in mats and len(f.vertices) > 20 and f.normal.z < -.8:
                sources.append(obj.matrix_world @ f.center)
    assert len(sources) > 30, len(sources)
    for x, y, z in sources:
        power = 51. if y > -2. else 42.
        lamp('筒灯配光', (x, y, z-.032), (x, y, 0.), power, .048, (.85,.94,1.), 1.47)
    for x in (-8.21, -6.51, 5.40, 8.02):
        lamp('后墙洗墙灯', (x, -13.80, 4.036), (x, -14.56, 2.68),
             93., .036, (1., .82, .54), 1.76)
    for i in range(6):
        d = 3.68+i*1.81
        width = (10.4, 15.4, 17.6, 17.6, 17.6, 17.6)[i]
        lamp('观众席面光', (0., -d, 3.975), (0., -d, 0.), 42., (width, .98))
        lamp('顶面反射光', (0., -d, 3.19), (0., -d, 5.), 58., (width, 1.52), (.35, .84, 1.))
    lamp('主席台照明', (0., -1.5, 3.41), (0., -.86, 0.), 114., (12.84, 1.52))
    lamp('台口散光', (0., -5.92, 3.41), (0., -3.5, 4.28), 58., (12.8, .35), (.59, .94, 1.))
    for d in (9., 11.87, 14.22):
        lamp('后区补光', (0., -d, 3.31), (0., -d+3.36, .85), 116., (17., .93), (.84, .98, 1.))
    for s in (-1, 1):
        for d in (3.87, 7.25, 11.92):
            x = hall.HALF*s
            lamp('侧墙洗墙灯', (x-s*.47, -d, 4.038), (x, -d, 2.96),
                 123., .038, (1., .89, .68), 1.29)
        for x in (2.4, 5.9):
            y = -hall.arc(x, *hall.BROW)
            lamp('台口洗墙灯', (s*x, y-1.16, 4.133), (s*x, y, 3.47),
                 42., .041, (1., .907, .716), 1.56)
    shots = {}
    for key, (position, angles, lens, shift, size) in VIEWS.items():
        yaw, pitch, roll = angles
        right = Vector((cos(yaw), -sin(yaw), 0.))
        front = Vector((sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), sin(pitch)))
        up = right.cross(front)
        cam = bpy.data.cameras.new('Y64 · '+key)
        cam.sensor_fit = 'HORIZONTAL'
        cam.sensor_width = 36.
        cam.lens = lens
        cam.shift_x, cam.shift_y = shift
        cam.clip_start = .018
        obj = shots[key] = link(cam, position)
        obj.rotation_euler = Matrix((cos(roll)*right+sin(roll)*up, cos(roll)*up-sin(roll)*right,
                                     -front)).transposed().to_euler()
        obj['format'] = f'{size[0]} × {size[1]}'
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
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.65
    bpy.context.view_layer.update()
    return shots


def view(scene, shots, name, width):
    w, h = VIEWS[name][-1]
    scene.camera = shots[name]
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width*h/w)
    scene.render.filepath = '//Y64-'+name+'.png'


def main(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assemble(scene)
    shots = setup(scene, args)
    view(scene, shots, 'robot', args.width)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Y64.blend'), compress=True)
    if args.render:
        for name in shots if args.render == 'all' else (args.render,):
            view(scene, shots, name, args.width)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--render', choices=(*VIEWS, 'all'))
    parser.add_argument('--width', type=int, default=900)
    parser.add_argument('--samples', type=int, default=24)
    parser.add_argument('--threads', type=int, default=1)
    main(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
