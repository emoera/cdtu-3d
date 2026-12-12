"""Test the Yibin seal and gate planting in Blender without rendering.

Run in a fresh process with bpy, from the project root:
    python3 tools/verify_yibin_parterre.py
"""
from collections import Counter
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from campuskit import Kit, base_palette
import yibin_camera as axis
import yibin_environment
import yibin_foliage
import yibin_landmarks
import yibin_landscape
import yibin_life
from yibin_rootbeds import DOWN, _ground


def support(obj):
    tree = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
    world = obj.matrix_world
    local = world.inverted()

    def cast(point):
        hit, _, face, _ = tree.ray_cast(local @ point, DOWN)
        if hit is None:
            return -1., ''
        return (world @ hit).z, obj.data.materials[obj.data.polygons[face].material_index].name
    return cast


def check():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection
    base_palette()
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf8'))
    ground, tops, _ = _ground(plan)
    badge = Kit('校园生活 · 校徽花池', col, lod=1, uv=False)
    yibin_life._palette(badge)
    yibin_life._badge(badge)
    rim = badge.flush()
    rim.location, rim.rotation_euler.z = axis.ORIGIN, axis.YAW
    avenue = Kit('主轴', col, lod=1)
    yibin_landmarks._palette(avenue)
    yibin_landscape._palette(avenue)
    yibin_landscape._avenue(avenue, yibin_landscape.Nursery(avenue))
    apron = avenue.flush()
    for obj in avenue.objects:
        obj.parent = rim
        obj.location.z += .134
    gate = Kit('入口花池', col, lod=1)
    yibin_landmarks._hedge(gate, 0., -3.01, 14.55, 4.08)
    for sign in (-1, 1):
        yibin_landmarks._hedge(gate, sign*33.7, -6.73, 8.1, 3.5, sign)
    sign_bed = gate.flush()
    bpy.context.view_layer.update()
    local = rim.matrix_world.inverted()

    # The film pass replaces these two nursery meshes at the survey poses.
    dummy = bpy.data.meshes.new('placeholder')
    for i, (kind, x, y, z, angle, size, *_) in enumerate(yibin_environment._group_planting(plan)):
        u, v, _ = local @ Vector((x, y, z))
        if kind not in {'goldbed', 'topiary'} or not (-235 < v < -206 and -30 < u < 31):
            continue
        obj = bpy.data.objects.new(f'{kind} · {i:04d}', dummy)
        col.objects.link(obj)
        obj.location = (x, y, z)
        obj.rotation_euler.z = radians(angle)
        obj.scale = (size,)*3
    bpy.context.view_layer.update()
    counts = yibin_foliage.apply(scene)['parterre']
    assert counts['patches'] == 144 and counts['prototypes'] == 14, counts
    bpy.context.view_layer.update()

    beds = (support(apron), support(scene.objects['校徽 · 两翼树池与花槽']))
    entrance = support(sign_bed)
    checked = Counter()
    samples = {}
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        if 'flowers' in mesh:
            kind = 'gate' if obj.name.startswith('校门 · ') else 'seal'
        elif obj.name.startswith(('中轴 · 灌木', '中轴 · 造型树')) and -225 < obj.location.y < -212:
            kind = 'avenue'
        elif obj.name.startswith('topiary · '):
            kind = 'well'
        else:
            continue
        if mesh not in samples:
            assert not mesh.validate(), mesh.name
            xyz = np.empty((len(mesh.vertices), 3), 'f')
            mesh.vertices.foreach_get('co', xyz.ravel())
            assert np.isfinite(xyz).all()
            if 'flowers' in mesh:
                assert mesh.color_attributes.get(yibin_foliage.COLOUR)
                assert all(p.use_smooth and p.area > 1.e-10 for p in mesh.polygons)
            samples[mesh] = np.unique(xyz[xyz[:, 2] < .01], axis=0)
        roots = samples[mesh]
        assert len(roots)
        for v in roots:
            q = obj.matrix_world @ Vector(v)
            origin = Vector((q.x, q.y, 1.))
            if kind == 'gate':
                origin.z = .15
                height, cover = entrance(origin)
            else:
                surface = tops[ground.ray_cast(origin, DOWN)[2]]
                # Keep the high ray so that a raised kerb or slab still fails.
                # An inclined brace can cross the ray well above the crown's
                # root. Only in that case probe the entire 4 cm root zone
                # again. A brace inside the zone still fails the same test.
                origin.z = q.z + .34
                height, cover = max((surface['z'], surface['mat']), *(bed(origin) for bed in beds))
                if cover == 'yb_stake' and height - q.z > .04:
                    origin.z = q.z + .04
                    height, cover = max((surface['z'], surface['mat']), *(bed(origin) for bed in beds))
            assert cover in {'grass', 'soil'} and 0. < height-q.z < .04, (
                obj.name, local @ q, cover, height, q.z)
        checked[kind] += 1
    assert checked == {'seal': 206, 'well': 20, 'avenue': 26, 'gate': 105}, checked
    print('Verified plants', dict(checked), 'distinct meshes', len(samples), counts)


if __name__ == '__main__':
    check()
