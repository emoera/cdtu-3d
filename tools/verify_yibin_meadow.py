"""Check a detailed or film scene with blender -b FILE -P tools/verify_yibin_meadow.py."""
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_east_bank as bank
import yibin_meadow as meadow
import yibin_outskirts as outskirts
from yibin_southwest import _sample


def _positions(mesh):
    points = np.empty((len(mesh.vertices), 3), 'f')
    mesh.vertices.foreach_get('co', points.ravel())
    return points.astype(float)


def _samples(lines):
    edges = np.asarray(lines)
    return np.linspace(edges[:, 0], edges[:, 1], 151).reshape(-1, 2)


def check():
    bpy.context.view_layer.update()
    terrain = bpy.data.objects[meadow.TERRAIN].data
    obj = bpy.data.objects[meadow.FIELD]
    shell = obj.data
    for mesh in (terrain, shell):
        triangles = np.empty((len(mesh.polygons), 3), 'i')
        mesh.loops.foreach_get('vertex_index', triangles.ravel())
        slots = np.empty(len(triangles), 'i')
        mesh.polygons.foreach_get('material_index', slots)
        alpha = meadow._cover(mesh)[:, 3]
        assert np.array_equal(slots == 1, (alpha[triangles] < 1.).any(axis=1))
        assert mesh.materials[1] == terrain.materials[1] != terrain.materials[0]
    site = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    rim = _samples(meadow.lawn_rim(site))
    alpha = meadow._cover(terrain)[:, 3].reshape(601, 601)
    assert _sample(alpha, *rim.T).max() == 0.

    # All exposed margins should meet the same DSM triangles as the shell.
    ground = _positions(terrain)[:, 2].reshape(601, 601)
    x, y, z = _positions(shell).T
    base = _sample(ground, x, y)
    ends = np.empty((len(shell.edges), 2), 'i')
    shell.edges.foreach_get('vertices', ends.ravel())
    indices = np.empty(len(shell.loops), 'i')
    shell.loops.foreach_get('edge_index', indices)
    counts = np.bincount(indices, minlength=len(shell.edges))
    assert counts.min() == 1 and counts.max() == 2
    burial = np.min((base-z)[ends[counts == 1]])
    assert burial > .05, burial
    surface = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())

    def top(x, y):
        hit = surface.ray_cast((x, y, 10.), (0., 0., -1.), 100.)[0]
        assert hit is not None, (x, y)
        return hit.z

    lines = [(a, b) for line in outskirts._model()['waterlines']
             for a, b in zip(line, line[1:]) if bank.meadow_bank(a, b)]
    water = [top(x, y) - outskirts._grade(y) + .043 for x, y in _samples(lines)]
    assert min(water) > 0., min(water)
    tips = [bank.DISTURBANCE[0], bank.DISTURBANCE[-1], bank.TRACKS[0][-1],
            bank.TRACKS[1][-1], bank.TRACKS[2][0], bank.TRACKS[2][-1], bank.TRACKS[3][0]]
    for a, b in np.asarray(tips):
        assert top(a, b) < _sample(ground, a, b) - .05, (a, b)
    print('Setback samples', len(rim), 'minimum edge burial (m)', burial,
          'bank samples', len(water), 'minimum bank above water (m)', min(water))


if __name__ == '__main__':
    check()
