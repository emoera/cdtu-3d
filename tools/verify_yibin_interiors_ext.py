"""Blender verification & Cycles interior audit for Yibin extended interiors.

Usage:
    blender -b --factory-startup --python-exit-code 1 -P tools/verify_yibin_interiors_ext.py
    blender -b --factory-startup --python-exit-code 1 -P tools/verify_yibin_interiors_ext.py -- --render
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import campuskit
import yibin_atrium
import yibin_facades
import yibin_interiors_ext as ext
import yibin_landmarks


def _setup_lighting(sc):
    """Bright architectural daylight + warm interior bounce for Cycles interior inspection."""
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 16
    if hasattr(sc.render, 'compositor_device'):
        sc.render.compositor_device = 'CPU'
    sc.render.resolution_x = 1024
    sc.render.resolution_y = 640
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.35

    world = bpy.data.worlds.new('InteriorAuditWorld')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.72, 0.80, 0.90, 1.0)
    bg.inputs[1].default_value = 1.15

    sun_data = bpy.data.lights.new('AuditSun', type='SUN')
    sun_data.energy = 3.6
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new('AuditSun', sun_data)
    sc.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))


def _place_camera(sc, name, eye, target, lens=24.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = Vector(eye)
    direction = Vector(target) - Vector(eye)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam_obj
    return cam_obj


def _add_fill_light(sc, loc, energy=350.0, size=3.5, color=(1.0, 0.94, 0.84)):
    ld = bpy.data.lights.new('FillArea', type='AREA')
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new('FillArea', ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (0.0, 0.0, 0.0)
    return lo


def verify_all_lods(plan):
    print('=== Yibin Extended Interiors Verification across LOD 0, 1, 2 ===')
    s05 = next(b for b in plan['buildings'] if b['id'] == 'S05')
    yuebin = next(b for b in plan['buildings'] if b['id'] == '1280199191')
    rotunda = next(b for b in plan['buildings'] if b['id'] == 'S15')
    lab = next(b for b in plan['buildings'] if b['kind'] == 'lab')
    dorm = next(b for b in plan['buildings'] if b['id'] == 'S03')
    lib = next(b for b in plan['buildings'] if b['kind'] == 'library')

    totals = {k: [] for k in ('s05', 'yuebin', 'rotunda', 'lab', 'dorm', 'library_stacks')}
    for lod in (0, 1, 2):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        campuskit.base_palette()
        col = bpy.context.scene.collection

        # 1. S05 Phase-2 Canteen full wing + interior
        k = campuskit.Kit('S05', col, lod=lod, uv=lod < 2)
        yibin_facades.build(k, 'canteen', *s05['size'], s05['floors'], seed=105,
                            entrance=s05['entry'], courtyard=s05['court'])
        o = k.flush()
        assert o and not o.data.validate(verbose=True)
        totals['s05'].append(len(o.data.loop_triangles))

        # 2. Yuebin Hall full wing + double-height lobby & offices
        k = campuskit.Kit('Yuebin', col, lod=lod, uv=lod < 2)
        yibin_facades.build(k, 'office', *yuebin['size'], yuebin['floors'], seed=191,
                            entrance=yuebin['entry'], courtyard=yuebin['court'])
        o = k.flush()
        assert o and not o.data.validate(verbose=True)
        totals['yuebin'].append(len(o.data.loop_triangles))

        # 3. Pengbing Rotunda full wing + sunlit circular atrium
        k = campuskit.Kit('Rotunda', col, lod=lod, uv=lod < 2)
        yibin_facades.build(k, 'rotunda', *rotunda['size'], rotunda['floors'], seed=115,
                            entrance=rotunda['entry'], courtyard=rotunda['court'])
        o = k.flush()
        assert o and not o.data.validate(verbose=True)
        totals['rotunda'].append(len(o.data.loop_triangles))

        # 4. Lab wing + classroom/engineering workbenches & exterior trim
        k = campuskit.Kit('Lab', col, lod=lod, uv=lod < 2)
        yibin_facades.build(k, 'lab', *lab['size'], lab['floors'], seed=120,
                            entrance=lab['entry'], courtyard=lab['court'])
        o = k.flush()
        assert o and not o.data.validate(verbose=True)
        totals['lab'].append(len(o.data.loop_triangles))

        # 5. Dorm wing + ground foyer & upper loft-bed/desk rooms
        k = campuskit.Kit('Dorm', col, lod=lod, uv=lod < 2)
        yibin_facades.build(k, 'dorm', *dorm['size'], dorm['floors'], seed=103,
                            entrance=dorm['entry'], courtyard=dorm['court'])
        o = k.flush()
        assert o and not o.data.validate(verbose=True)
        totals['dorm'].append(len(o.data.loop_triangles))

        # 6. Library upper reading stacks & study lamps
        k = campuskit.Kit('LibStacks', col, lod=lod, uv=lod < 2)
        floors = yibin_atrium.levels(lib['size'][2])
        ext.build_library_upper_stacks(k, *lib['size'][:2], floors)
        o = k.flush()
        if lod < 2:
            assert o and not o.data.validate(verbose=True)
            totals['library_stacks'].append(len(o.data.loop_triangles))
        else:
            totals['library_stacks'].append(0)

    for key, counts in totals.items():
        print(f'  {key:15s}: LOD 0={counts[0]:>7,}  LOD 1={counts[1]:>7,}  LOD 2={counts[2]:>7,} tris')
        assert counts[0] > counts[1] >= counts[2], (key, counts)
    print('ALL YIBIN EXTENDED INTERIORS MESH CHECKS PASSED.')


def render_audits(plan, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    s05 = next(b for b in plan['buildings'] if b['id'] == 'S05')
    yuebin = next(b for b in plan['buildings'] if b['id'] == '1280199191')
    rotunda = next(b for b in plan['buildings'] if b['id'] == 'S15')
    lab = next(b for b in plan['buildings'] if b['kind'] == 'lab')
    lib = next(b for b in plan['buildings'] if b['kind'] == 'library')

    shots = [
        ('01_s05_canteen_interior.png', 's05', (-14.5, -16.5, 2.45), (3.5, 6.5, 2.35), 22.0,
         [(0., -4., 8.6, 1600., 6.0), (-16., -4., 4.1, 700., 4.0), (16., -4., 4.1, 700., 4.0)]),
        ('02_yuebin_lobby.png', 'yuebin', (-3.4, -19.2, 2.15), (0.8, -11.4, 2.55), 22.0,
         [(0., -14.5, 7.2, 1100., 4.5), (-3.5, -15.5, 4.5, 450., 2.5)]),
        ('03_rotunda_atrium.png', 'rotunda', (-5.4, -5.2, 1.85), (1.4, 2.6, 2.85), 20.0,
         [(0., 0., 6.2, 1400., 4.2), (0., -2.5, 3.2, 350., 2.5)]),
        ('04_teaching_lab_interior.png', 'lab', (-2.4, -1.0, 5.65), (1.2, -3.2, 5.05), 24.0,
         [(0., -1.8, 7.4, 650., 3.2)]),
        ('05_library_upper_stacks.png', 'library', (-18.5, -18.0, 12.1), (-1.5, -21.2, 11.4), 24.0,
         [(-10., -20.5, 13.8, 900., 4.0), (2., -20.5, 13.8, 700., 4.0)]),
        ('06_activity_foyer.png', 'activity', (-14.5, -15.5, 3.65), (7.5, -14.0, 3.45), 22.0,
         [(-4., -14.2, 5.1, 1400., 4.5), (11., -14.2, 5.1, 1200., 4.5)]),
        ('07_zhixing_study_laundry.png', 'dorm_study', (-22.0, -11.8, 1.85), (-11.0, -10.4, 1.05), 24.0,
         [(-16.0, -11.2, 3.5, 950., 4.2), (-9.0, -11.2, 3.5, 650., 3.5)]),
    ]

    for filename, kind, eye, target, lens, fills in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        campuskit.base_palette()
        _setup_lighting(sc)
        col = sc.collection
        if kind == 's05':
            k = campuskit.Kit('S05', col, lod=0, uv=True)
            yibin_facades.build(k, 'canteen', *s05['size'], s05['floors'], seed=105,
                                entrance=s05['entry'], courtyard=s05['court'])
            k.flush()
        elif kind == 'yuebin':
            k = campuskit.Kit('Yuebin', col, lod=0, uv=True)
            yibin_facades.build(k, 'office', *yuebin['size'], yuebin['floors'], seed=191,
                                entrance=yuebin['entry'], courtyard=yuebin['court'])
            k.flush()
        elif kind == 'rotunda':
            k = campuskit.Kit('Rotunda', col, lod=0, uv=True)
            yibin_facades.build(k, 'rotunda', *rotunda['size'], rotunda['floors'], seed=115,
                                entrance=rotunda['entry'], courtyard=rotunda['court'])
            k.flush()
        elif kind == 'lab':
            k = campuskit.Kit('LabShowcase', col, lod=0, uv=True)
            # Standalone single-bay lab interior showcase directly framing workbenches & smartboard.
            w_l, d_l, h_l = 32.0, 18.0, 12.0
            pitch_l = h_l / 3
            sides = yibin_facades._sides(k, w_l, d_l)
            ext.palette(k)
            # Floor, ceiling & side enclosure for crisp interior studio shot.
            k.box((0., 0., pitch_l + .04), (w_l, d_l, .08), 'ybi_floor_tile')
            k.box((0., 0., pitch_l * 2. - .04), (w_l, d_l, .08), 'ybi_wall_warm')
            ext.build_teaching_lab_ext(k, sides, 'lab', w_l, d_l, h_l, 3, pitch_l, None, 120)
            k.flush()
            # Re-aim camera into local front-side bay (y near -d_l/2 + 1.55 = -7.45).
            eye = (-5.8, -6.2, pitch_l + 1.95)
            target = (0.4, -7.8, pitch_l + 1.25)
            fills = [(-1.5, -7.2, pitch_l + 3.4, 900., 3.8), (3.5, -7.2, pitch_l + 3.4, 700., 3.5)]
        elif kind == 'library':
            k = campuskit.Kit('Library', col, lod=0, uv=True)
            yibin_landmarks.library(k, *lib['size'], lib['floors'])
            k.flush()
            floors = yibin_atrium.levels(lib['size'][2])
            z3 = floors[2]
            eye = (-14.5, -13.6, z3 + 1.85)
            target = (2.5, -18.2, z3 + 1.15)
            fills = [(-8., -16.5, z3 + 3.4, 1100., 4.0), (4., -16.5, z3 + 3.4, 1100., 4.0)]
        elif kind == 'activity':
            act = next(b for b in plan['buildings'] if b['kind'] == 'activity')
            k = campuskit.Kit('Activity', col, lod=0, uv=True)
            yibin_facades.build(k, 'activity', *act['size'], act['floors'], seed=140,
                                entrance=act['entry'], courtyard=act['court'])
            k.flush()
        elif kind == 'dorm_study':
            k = campuskit.Kit('ZhixingStudyShowcase', col, lod=0, uv=True)
            w_d, d_d, h_d = 77.0, 26.5, 24.8
            pitch_d = h_d / 6
            sides = yibin_facades._sides(k, w_d, d_d)
            ext.palette(k)
            k.box((0., -d_d * .5 + 2.4, pitch_d - .04), (w_d - 4.0, 4.6, .08), 'ybi_wall_warm')
            ext.build_residential_foyer_and_rooms(k, sides, 'dorm', w_d, d_d, h_d, 6, pitch_d, 112, False)
            k.flush()

        for fx, fy, fz, fe, fs in fills:
            _add_fill_light(sc, (fx, fy, fz), energy=fe, size=fs)
        _place_camera(sc, 'AuditCam', eye, target, lens=lens)
        sc.render.filepath = str(out_dir / filename)
        bpy.ops.render.render(write_still=True)
        print('RENDERED:', out_dir / filename, flush=True)


if __name__ == '__main__':
    pa = argparse.ArgumentParser()
    pa.add_argument('--render', action='store_true')
    pa.add_argument('--out', type=Path, default=ROOT / 'outputs/yibin/audit_interiors')
    opts = pa.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    verify_all_lods(plan)
    if opts.render:
        render_audits(plan, opts.out.resolve())
