"""Check Yibin's forest in a film or detailed scene, without rendering.

blender -b -t 1 --python-exit-code 1 -P tools/verify_yibin_canopy.py -- path/to/CDTU-Yibin.blend
Omit the path to build a fresh film-quality site in a background process.
"""
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_outskirts as outskirts
import yibin_southwest as southwest
from yibin_ridge_wood import excluded


def occupation(plan):
    """Project the mapped footprints into XY independently of the planting mask."""
    vertices, faces = [], []

    def add(points, indices):
        offset = len(vertices)
        vertices.extend((x, y, 0.) for x, y in points)
        faces.extend(tuple(offset + i for i in face) for face in indices)

    data = outskirts._model()
    for key in ('streams', 'roads', 'walks', 'yards'):
        for triangle in data[key]:
            add(triangle, [(0, 1, 2)])
    for _, _, ring, _ in data['blocks']:
        add(ring, [range(len(ring))])
    add(plan['outline'], [range(len(plan['outline']))])
    west = southwest._data()
    for key in ('road', 'path'):
        add(*west[key])
    for key in ('fields', 'blocks', 'water'):
        for _, _, ring, triangles, *islands in west[key]:
            add(ring + [p for loop in islands for p in loop], triangles)
    print('Mapped polygons', len(faces))
    return BVHTree.FromPolygons(vertices, faces)


def anchors(label):
    obj = bpy.data.objects[label]
    points = np.empty((obj['stand_count'], 3), 'f')
    obj.data.attributes['position'].data.foreach_get('vector', points.ravel())
    assert np.isfinite(points).all()
    assert not any(excluded(x, y) for x, y, _ in points.tolist()), label
    return points


def check(plan):
    terrain = bpy.data.objects['宜宾 · 远山与地形 GLO-30']
    actual = np.empty((601, 601, 3), 'f')
    terrain.data.vertices.foreach_get('co', actual.ravel())
    expected = np.asarray(plan['relief']['z'], dtype='f').astype(float)
    southwest.terrace(expected, np.ones_like(expected), np.ones_like(expected), np.ones_like(expected))
    error = np.max(abs(actual[::3, ::3, 2] - (expected - .112)))
    print('DSM controls', expected.size, 'maximum error (m)', error)
    assert error < .00005

    valley = anchors('山麓 · 乔木与林缘幼树')
    label = '山林 · 林冠与林缘灌丛'
    hill = anchors(label)
    data = bpy.data.objects[label].data
    ids = np.empty(len(hill), 'i')
    scale = np.empty_like(hill)
    data.attributes['YB_species'].data.foreach_get('value', ids)
    data.attributes['YB_stature'].data.foreach_get('vector', scale.ravel())
    assert np.isfinite(scale).all() and np.min(scale) > 0
    stock = bpy.data.collections['宜宾 · 山林树种'].objects
    assert len(stock) == 24 and set(ids) == set(range(len(stock)))
    for seed in stock:
        mesh = seed.data
        assert seed.visible_shadow and not mesh.validate()
        assert all(poly.area > 1.e-9 for poly in mesh.polygons)
        assert not any(node.type in ('TEX_IMAGE', 'BSDF_TRANSPARENT')
                       for mat in mesh.materials for node in mat.node_tree.nodes)
    print('Valley', len(valley), 'trees', (ids < 20).sum(), 'scrub', (ids >= 20).sum(),
          'unique triangles', sum(len(o.data.loop_triangles) for o in stock))

    support = BVHTree.FromObject(terrain, bpy.context.evaluated_depsgraph_get())
    mask = occupation(plan)
    centres = KDTree(len(hill))
    maximum = 0.
    for i, (x, y, z) in enumerate(hill.tolist()):
        hit = support.ray_cast((x, y, z + 1), (0, 0, -1), 3)[0]
        assert hit is not None, (x, y, z)
        burial = (.24 if ids[i] < 20 else .28) * float(scale[i, 2])
        maximum = max(maximum, abs(hit.z - z - burial))
        assert mask.ray_cast((x, y, 1.), (0, 0, -1), 3)[0] is None, (x, y)
        centres.insert((x, y, 0.), i)
    centres.balance()
    spacing = min(centres.find_n((x, y, 0.), 2)[1][2] for x, y, _ in hill.tolist())
    print('Maximum root residual (m)', maximum, 'minimum spacing (m)', spacing)
    assert maximum < .0001 and spacing > .54


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    site = outskirts.prepare(json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8')))
    if args:
        bpy.ops.wm.open_mainfile(filepath=str(Path(args[0]).resolve()), load_ui=False, use_scripts=False)
    else:
        import campuskit
        import yibin_environment

        bpy.ops.wm.read_factory_settings(use_empty=True)
        campuskit.base_palette()
        yibin_environment.surfaces(site, bpy.context.scene.collection, 1)
    bpy.context.view_layer.update()
    check(site)
