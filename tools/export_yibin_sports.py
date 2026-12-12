"""Portable S01 and S02 components, each in its own metric frame."""
import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import web_export
import yibin_sports as sports


def component(site, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    group = bpy.data.collections.new(site)
    bpy.context.scene.collection.children.link(group)
    campuskit.base_palette()
    b = campuskit.Kit(site, group, lod=2, uv=False)
    sports._paint(b)
    {'S01': sports._hall, 'S02': sports._tent}[site](sports._Frame(b))
    obj = b.flush()
    assert not obj.data.validate(verbose=True)
    if site == 'S01':
        glass = bpy.data.materials['glass_ys_hall']
        pane = glass.node_tree.nodes.get('Principled BSDF')
        pane.inputs['Alpha'].default_value = .36
        glass.surface_render_method = 'BLENDED'
    dest = out / f'CDTU-Yibin-{site}.glb'
    web_export.export(dest)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, default=ROOT / 'build/gym')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for site in ('S01', 'S02'):
        component(site, args.out.resolve())
