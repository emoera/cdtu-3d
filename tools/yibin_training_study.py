"""Build the standalone Y48 group in the local drawing frame.

blender -b --factory-startup -t 1 --python-exit-code 1 \
    -P tools/yibin_training_study.py -- build/y48 [--render]
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_training as training
import yibin_training_fitout as fitout
import yibin_training_hall as hall
from campuskit import Kit
from yibin_training_site import WINGS

NAME = 'Yibin-Y48'
TITLES = {'S06': '甲创楼 · 实验翼', 'S07': '实训楼 · 横翼',
          'S07C': '实训楼 · 连廊与屋面', 'S08': '实训中心 · 大跨车间'}
COATS = {'training_screed': '02 找平层', 'training_levelling': '03 自流平层',
         'training_primer': '04 底涂', 'training_epoxy': '05 环氧面层'}
NOTES = """成都工业学院宜宾校区 · 实训楼组团 Y48

Yibin-Y48.blend 可在 Blender 中编辑。四个集合分别对应 S06 实验翼、S07 横翼、
S07C 连廊和 S08 大跨车间。移动整翼请在大纲视图选中对应的空物体。
隐藏“屋面”可从上方查看内部。S06 首层另分四层地坪，隐藏面层可逐层查看。
小键盘 0 切换正交相机，7 切换至图面俯视。按 F12 可用预设日光渲染。

原点在图纸左下方的局部基准点，单位为米。图右为 +X，图上为 +Y，向上为 +Z。
首层完成面为 Z = 0。部分挑出构件和底板坐标为负。未施加校区旋转或平移。
Yibin-Y48.glb 只含建筑及其构件，使用标准 glTF 坐标 (X, Z, −Y)，Y 轴向上。

模型供外观研究，各翼名称为暂称。层高、屋面构造、门窗细部、雨篷及色泽含推定。
部分内部构造用于展示空间关系，未完整建模设施和设备，不可作为施工或竣工依据。
"""


class WingKit(Kit):
    """Keep each primitive intact and batch by construction layer within one wing."""

    def __init__(self, zone, collection, root):
        super().__init__(zone, collection, parent=root)
        self.layers = {}
        self.fitout = False

    def layer(self, verts, mat):
        if mat in COATS:
            return COATS[mat]
        bottom = min(p[2] for p in verts)
        top = max(p[2] for p in verts)
        if mat == 'concrete' and top <= .0001:
            return '01 底板'
        if self.fitout:
            # Each covered walk projects beyond the wing's own wall line.
            if self.name == 'S07' or max(p[0] for p in verts) < 96.1 - self.parent.location.x:
                return '15 连廊雨篷'
            return '14 首层隔墙与门柱'
        if self.name == 'S08':
            # Purlins span the full column grid. Keep them with the trusses
            # when hiding the roof sheeting to inspect the workshop below.
            if mat == 'hall_trim':
                span = max(p[0] for p in verts) - min(p[0] for p in verts)
                if abs(span - (hall.X[-1] - hall.X[0])) < .001:
                    return '12 桁架与灯带'
            if bottom >= hall.EAVE - .3 and mat.startswith('hall_'):
                return '13 屋面'
            if mat in ('hall_trim', 'steel', 'room_spot') and bottom > 8:
                return '12 桁架与灯带'
        else:
            roof = training.LEVELS[WINGS[self.name][-1]]
            if bottom >= roof - .001 or (bottom >= roof - .25 and
                                         mat in ('cdtuf_roof', 'training_deck')):
                return '13 屋面'
        if mat.startswith('glass'):
            return '09 玻璃'
        if mat in ('training_shade', 'training_pvc'):
            return '10 卷帘'
        if mat in ('frame', 'steel', 'silver', 'cdtuf_zinc', 'hall_shutter'):
            return '11 金属构件'
        if mat in ('concrete', 'paving', 'training_deck', 'cdtuf_roof', 'training_seam'):
            return '06 楼板与露台'
        if mat == 'room_column':
            return '07 梁柱'
        return '08 墙体与饰面'

    def mesh(self, verts, faces, mat):
        label = self.layer(verts, mat)
        if label not in self.layers:
            self.layers[label] = Kit(self.name + ' · ' + label, self.collection, parent=self.parent)
        self.layers[label].mesh(verts, faces, mat)

    def flush(self):
        return [self.layers[key].flush() for key in sorted(self.layers)]


def assemble(scene):
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.unit_settings.length_unit = 'METERS'
    scene.name = '宜宾 · 实训楼组团 Y48'
    scene['scope'] = '外观复建，层高、构造与色泽含推定'
    scene['axes'] = '图右 +X，图上 +Y，首层完成面 Z = 0 m'
    group = bpy.data.collections.new('Y48 · 实训楼组团')
    scene.collection.children.link(group)
    wings = {}
    for zone, (x, y, _, _, _, n) in WINGS.items():
        title = zone + ' · ' + TITLES[zone]
        collection = bpy.data.collections.new(title)
        group.children.link(collection)
        root = bpy.data.objects.new(title, None)
        collection.objects.link(root)
        root.location = (x, y, 0)
        root['zone'], root['storeys'] = zone, n
        b = WingKit(zone, collection, root)
        if zone == 'S08':
            hall.build(b)
        else:
            assert (x, y) == training.ORIGINS[zone]
            training.build(b, zone)
            b.fitout = True
            fitout.build(b, zone)
        parts = b.flush()
        assert {'01 底板', '13 屋面'} <= b.layers.keys()
        if zone == 'S06':
            assert set(COATS.values()) <= b.layers.keys()
        for obj in parts:
            assert not obj.data.validate(verbose=True)
            assert obj.data.uv_layers.active and min(f.area for f in obj.data.polygons) > 0
        wings[zone] = (root, parts)
    bpy.context.view_layer.update()
    return wings


def materials(wings):
    # The campus shaders can reference local tile and concrete scans. Keep the
    # standalone pair portable, using the same Principled factors in both files.
    for mat in {m for _, parts in wings.values() for obj in parts for m in obj.data.materials}:
        nodes = mat.node_tree.nodes
        for node in list(nodes):
            if node.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
                nodes.remove(node)
        bsdf = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
        if mat.name.startswith('glass_room'):
            bsdf.inputs['Alpha'].default_value = .28 + .10 * int(mat.name[-1])
            mat.surface_render_method = 'BLENDED'
    bpy.data.orphans_purge(do_recursive=True)


def export(path, wings):
    for root, parts in wings.values():
        root.select_set(True)
        for obj in parts:
            obj.select_set(True)
    bpy.context.view_layer.objects.active = wings['S06'][0]
    status = bpy.ops.export_scene.gltf(
        filepath=str(path), export_format='GLB', use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_extras=True,
        export_animations=False, export_cameras=False, export_lights=False,
        export_materials='EXPORT')
    assert 'FINISHED' in status and path.stat().st_size
    bpy.ops.object.select_all(action='DESELECT')


def studio(scene, wings):
    rig = bpy.data.collections.new('查看 · 正交相机与日光')
    scene.collection.children.link(rig)
    scene.world = bpy.data.worlds.new('柔光')
    if bpy.app.version < (5, 0, 0):
        scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.66, .70, .75, 1.)
    sun = bpy.data.lights.new('日光', 'SUN')
    sun.angle, sun.energy = .12, 2.65
    light = bpy.data.objects.new(sun.name, sun)
    rig.objects.link(light)
    light.location = (12, -40, 95)
    light.rotation_euler = Vector((.82, 1, -1.5)).to_track_quat('-Z', 'Y').to_euler()

    data = bpy.data.cameras.new('四翼全览')
    data.type = 'ORTHO'
    camera = bpy.data.objects.new(data.name, data)
    rig.objects.link(camera)
    scene.camera = camera
    rotation = Vector((.68, 1., -.80)).to_track_quat('-Z', 'Y')
    view = rotation.inverted()
    projected = [view @ (obj.matrix_world @ Vector(p)) for _, parts in wings.values()
                 for obj in parts for p in obj.bound_box]
    extent = [max(a)-min(a) for a in zip(*projected)]
    target = rotation @ Vector([(max(a)+min(a))/2 for a in zip(*projected)])
    camera.location = target + rotation @ Vector((0, 0, 250))
    camera.rotation_euler = rotation.to_euler()
    data.ortho_scale = 1.08 * max(extent[0], extent[1]*1.5)
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1000
    scene.render.resolution_percentage = 100
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 1
    scene.cycles.samples = 24
    import _cycles
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.filepath = '//' + NAME + '.png'
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            region = space.region_3d
            region.view_location = target
            region.view_distance = data.ortho_scale * .76
            region.view_rotation = rotation
            region.view_perspective = 'CAMERA'
            region.view_camera_zoom = 13.


def main(folder, render):
    folder.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    wings = assemble(scene)
    materials(wings)
    export(folder / (NAME + '.glb'), wings)
    studio(scene, wings)
    bpy.data.texts.new('Y48 · 使用说明').write(NOTES)
    bpy.context.preferences.filepaths.save_version = 0
    status = bpy.ops.wm.save_as_mainfile(filepath=str(folder / (NAME + '.blend')), compress=True)
    assert 'FINISHED' in status
    (folder / 'README.txt').write_text(NOTES, encoding='utf-8')
    stats = {k: {'name': TITLES[k], 'origin_m': [round(c, 3) for c in root.location],
                 'meshes': len(parts), 'triangles': sum(len(o.data.loop_triangles) for o in parts)}
             for k, (root, parts) in wings.items()}
    summary = {'blender': bpy.app.version_string, 'axes': scene['axes'], 'wings': stats,
               'triangles': sum(v['triangles'] for v in stats.values())}
    print(summary)
    (folder / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n',
                                         encoding='utf-8')
    if render:
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--render', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    main(args.out.resolve(), args.render)
