"""Build a metric Blender asset library and GLBs of the three Y46 specimens.

blender -b --factory-startup -t 2 --python-exit-code 1 \
     -P tools/yibin_furniture_study.py -- build/y46 --render

Studio objects live outside the asset collection. No camera or lighting rig
is exported to GLB. Each individual asset has its own floor-level origin.
"""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from campuskit import Kit
import yibin_furniture as furniture

NAMES = ('双人课桌与复位座椅', '梯形移动课桌', '升降课桌椅')
DETAIL = ('桌高 770 mm，桌面总宽、复位构造及座椅间距推定',
          '桌宽 1160 / 600 mm，高 750 mm，进深及脚轮推定',
          '桌面 600 × 400 mm，桌高选 730 mm，座高选 400 mm')


def assemble(scene):
    units = scene.unit_settings
    units.system = 'METRIC'
    units.scale_length = 1
    units.length_unit = 'MILLIMETERS'
    scene['project'] = '成都工业学院宜宾校区 · N5100012025000696'
    scene['reference'] = 'Y46 · 采购需求第 17–18 页 · 招标文件第 26–27 页'
    scene['scope'] = '规格重建。配色、配件及教学楼内的具体位置未经现场核实。'
    collection = bpy.data.collections.new('Y46 · 采购家具样件')
    scene.collection.children.link(collection)
    models = []
    for code, label, detail, x in zip(furniture.KINDS, NAMES, DETAIL, (1.52, .02, -1.36)):
        kit = Kit(code + ' · ' + label, collection)
        furniture.build(kit, code)
        obj = kit.flush()
        furniture.smooth(obj.data)
        assert obj.data.validate() is False
        obj['specification'] = detail
        obj['evidence'] = scene['reference']
        obj['quantity_source'] = '校区采购总量不代表单个房间配置'
        obj.location.x = x
        obj.asset_mark()
        obj.asset_data.description = detail + '。详见 docs/yibin/fitout-sources.md'
        obj.asset_data.tags.new('宜宾')
        obj.asset_data.tags.new(code)
        models.append(obj)
    bpy.context.view_layer.update()
    return models


def export(folder, name, items):
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in items)
    bpy.context.view_layer.objects.active = items[0]
    out = folder / (name+'.glb')
    status = bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB',
        use_selection=True, export_yup=True, export_texcoords=True,
        export_normals=True, export_extras=True, export_animations=False,
        export_cameras=False, export_lights=False, export_materials='EXPORT')
    assert 'FINISHED' in status and out.stat().st_size


def studio(scene, width, samples):
    rig = bpy.data.collections.new('样件摄影 · 独立灯光与地台')
    scene.collection.children.link(rig)
    scene.world = bpy.data.worlds.new('漫反射棚')
    scene.world.color = (.31, .35, .41)
    if bpy.app.version >= (5,0,0):
        bg = next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
        bg.inputs[0].default_value = (.32,.35,.41,1.)
    target = Vector((.14, .08, .325))

    def place(data, position):
        obj = bpy.data.objects.new(data.name, data)
        rig.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (target-Vector(position)).to_track_quat('-Z','Y').to_euler()
        return obj

    kit = Kit('地台', rig)
    kit.define('灰白细砂地面','#cdcecc',.69)
    kit.box((0,0,-.021),(120,120,.04),'灰白细砂地面')
    kit.flush()
    for name, pos, width_m, energy, tint in (
        ('主柔光', (3.2,1.6,4.6),3.6,370,(1,.925,.817)),
        ('边光', (-2.2,-2.6,3.84),2.6,445,(.844,.918,1)),
        ('补光', (-3,2.1,2.4),2.7,98,(1.,.97,.924))):
        data = bpy.data.lights.new(name,'AREA')
        data.size, data.energy, data.color = width_m, energy, tint
        place(data, pos)
    camera = bpy.data.cameras.new('教学家具 · 对照')
    camera.lens = 57.
    scene.camera = place(camera,(2.12,7.1,3.56))
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    # Some Linux builds of Blender compile Cycles without OpenImageDenoise.
    import _cycles
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = width, round(width*7/16)
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .18
    scene.render.filepath = '//Yibin-Y46.png'


def main(args):
    folder = args.out.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = '宜宾 · 教室家具研究'
    items = assemble(sc)
    if not args.skip_glb:
        for obj, code in zip(items,furniture.KINDS):
            original = obj.location.copy()
            obj.location = (0.,0.,0.)
            bpy.context.view_layer.update()
            export(folder, code, [obj])
            obj.location = original
        bpy.context.view_layer.update()
        export(folder, 'Yibin-Y46', items)
    # In the review view show the two distinct seat positions in profile.
    # Individual GLBs always retain the CAD orientation described in Y46.
    items[0].rotation_euler.z = -1.97
    items[0].location = (1.22, .21, 0.)
    items[1].rotation_euler.z = .17
    items[2].rotation_euler.z = .37
    studio(sc, args.width, args.samples)
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = args.threads
    for obj in sc.objects:
        obj.select_set(False)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            region = area.spaces.active.region_3d
            region.view_perspective = 'CAMERA'
            region.view_camera_zoom = 9.
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
    assert all(i.packed_file for i in bpy.data.images if i.name.startswith('yb_furn'))
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Yibin-Y46.blend'), compress=True)
    if args.render:
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--render', action='store_true')
    parser.add_argument('--skip-glb', action='store_true')
    parser.add_argument('--width', type=int, default=2400)
    parser.add_argument('--samples', type=int, default=28)
    parser.add_argument('--threads', type=int, default=2)
    main(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
