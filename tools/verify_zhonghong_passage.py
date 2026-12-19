"""Check the Issue #4 arcade against the actual envelope in all detail levels.

blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/verify_zhonghong_passage.py
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import yibin_facades
import yibin_zhonghong as zh


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campuskit.base_palette()
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    i, wing = next((i, p) for i, p in enumerate(plan['buildings'])
                   if (p['kind'], *p['size'][:2]) == zh.LAKE)
    k = campuskit.Kit('仲弘楼 · A 区', lod=level)
    args = (k, wing['kind'], *wing['size'], wing['floors'])
    yibin_facades.build(*args, seed=100+i, entrance=wing['entry'], courtyard=wing['court'])
    zh.build(*args)
    mesh = k.flush()
    mesh.data.update()
    # Material-independent rays include clear glazing and small service pipes.
    # Scan a 4.6 m wide strip, leaving the side columns and their plinths clear.
    n = 0
    for direction in (-1., 1.):
        for col in range(93):
            x = 16.70 + col*.05
            for height in (.22, .34, .55, .95, 1.32, 1.77, 2.10, 2.32):
                hit, p, _, face = mesh.ray_cast((x, -8*direction, height),
                                                (0., direction, 0.), distance=16.)
                if hit:
                    material = mesh.data.materials[mesh.data.polygons[face].material_index]
                    raise AssertionError((level, 'arcade', tuple(p), material.name))
                n += 1
    for x in (16.70, 18.10, 19.46, 20.70, 21.30):
        for y in (-5., 0., 5.):
            ok, p, _, _ = mesh.ray_cast((x,y,2.32), (0.,0.,1.), distance=3.)
            assert ok and 3.45 < p.z < 4.60, (level,'missing soffit',x,y,p)
    letter = {o.data.body: o for o in k.objects if o.type == 'FONT'}
    assert set('仲弘楼A区') <= set(letter)
    assert letter['仲'].location.x > letter['弘'].location.x > letter['楼'].location.x
    for ch in '仲弘楼':
        o = letter[ch]
        glyph = o.to_mesh()
        try:
            assert len(glyph.vertices) > 10 and o.location.y > 7.65, ch
        finally:
            o.to_mesh_clear()
    print(f'LOD {level}: {n} clear through-rays, 15 soffit probes, 3 name glyphs')


if __name__ == '__main__':
    for lod in (2,1,0):
        check(lod)
