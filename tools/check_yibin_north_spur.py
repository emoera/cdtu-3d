"""Offline geometry check. Run with Blender's Python or a Python with bpy.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/check_yibin_north_spur.py
Builds only local road elements, in memory. No network, renders or file writes.
"""
import json
import sys
from collections import Counter
from math import dist
from pathlib import Path

import bpy  # noqa: F401  Register mathutils in the standalone bpy wheel.
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_camera as camera
import yibin_north_spur as spur
import yibin_outskirts as outskirts
import yibin_ridge as ridge
import yibin_turning as turning
from campuskit import Kit, base_palette, material
from yibin_southwest import _sample

DOWN = (0., 0., -1.)


def local_terrain(grid):
    # The 30 m samples on this flat apron are below the 3 m terrain-grain
    # threshold. Use the same 10 m diagonal split at the western seam.
    src = np.arange(201)
    fine = np.arange(601)/3
    z = np.array(grid, dtype='f')
    for _ in range(2):
        z = np.array([np.interp(fine, src, row) for row in z.T])
    x, y = np.floor(spur.centreline()[0]/10 + 300).astype(int).T
    assert all(z[y+j, x+i].max() < 3. for i in range(-1, 3) for j in range(-1, 3))
    return z - .112


def check(lod):
    plan = outskirts.prepare(json.loads((ROOT/'data/yibin/site.json').read_text()))
    turning.round_returns(plan)
    old = {tuple(p[1:3]) for p in plan['props']}
    spur.reshape(plan)
    layers = {}
    for item in plan['surfaces']:
        if item['z'] in (0, .074, .134, .162):
            layers[item['mat']] = BVHTree.FromPolygons(
                [(*p, item['z']) for p in item['v']], item['f'], all_triangles=True)
    z = local_terrain(plan['relief']['z'])

    def ground(x, y):
        return float(_sample(z, np.array([x]), np.array([y]))[0])

    def trail(_, points, faces, colour):
        keep = (points[:, 0] > -390) & (points[:, 1] < 270)
        layers['hill'] = BVHTree.FromPolygons(points, faces[keep[faces].all(axis=1)], all_triangles=True)
        return {}

    ridge._footpaths(z, np.zeros(z.shape + (4,)), trail, lod)
    b = Kit('北侧道路核查', lod=lod)
    plants = []
    spur.build(b, ground, lambda k, x, y, *_: plants.append((x, y)), plan['props'])
    road = BVHTree.FromPolygons(b.v, b.f)
    tags = [list(b.slots)[i] for i in b.indices]
    obj = b.flush()
    assert not obj.data.validate() and min(p.area for p in obj.data.polygons) > 1.e-6

    def height(layer, p):
        hit = layers[layer].ray_cast((*p, 1.), DOWN)[0]
        return hit.z if hit else -100.

    # Survey endpoint lies on the main asphalt. The gap opens into the
    # unpaved track, with no curb across it and no extra highway beyond.
    assert height('asphalt', spur.NODE) > .07
    assert height('asphalt', spur._point(.6, 0.)) < 0.
    for v in np.linspace(-9.85, 5.25, 151):
        xy = spur._point(-1.5, v)
        assert height('asphalt', xy) > .07 and height('paving', xy) < 0.
    path, joint = spur.centreline()
    for kind, x, y, *_ in plan['props']:
        if (x, y) not in old:
            if kind == 'lamp':
                assert height('paving', (x, y)) > .13
            else:
                assert height('paving', (x, y)) < 0.
                plants.append((x, y))
    clearance = min(np.linalg.norm(path - p, axis=1).min() for p in plants)
    assert clearance > 4.

    stations = np.r_[0., np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    seam = stations[np.linalg.norm(path-joint, axis=1).argmin()]
    grid = np.linspace(.01, stations[-1]-.05, 1800)
    xy = np.column_stack([np.interp(grid, stations, v) for v in path.T])
    step = np.gradient(xy, axis=0)
    normal = step[:, ::-1]*(-1., 1.) / np.linalg.norm(step, axis=1)[:, None]
    counts = Counter()
    for t, p, n in zip(grid, xy, normal):
        for r in (-1., -.5, 0., .5, 1.):
            pt = p + n*r*(.35 if t > 350. else 1.)
            hit, _, index, _ = road.ray_cast((*pt, 2.), DOWN)
            assert hit is not None and hit.z > -.2
            hill = height('hill', pt)
            tag = 'hill' if hill > hit.z else tags[index]
            assert max(hit.z, hill) > max(ground(*pt), height('grass', pt))
            assert height('paving', pt) < 0. and height('kerb', pt) < 0.
            if t < seam:
                assert tag in ('trail_gravel', 'trail_rut')
            elif t < 350.:
                assert tag == 'trail_slab'
            else:
                assert tag in ('trail_slab', 'hill')
            counts[tag] += 1
    assert counts['hill'] and counts['trail_slab']
    print('LOD', lod, 'Vertical rays', sum(counts.values()), dict(counts),
          'Minimum moved stem distance', round(clearance, 2), 'm')


if __name__ == '__main__':
    base_palette()
    for name in ('yo_sky', 'yo_alloy', 'yo_trackearth'):
        material(name, '#808080')
    origin, rotation, lens = camera.pose(91)
    q = Euler(rotation).to_matrix().inverted() @ (Vector((*spur.NODE, .074))-Vector(origin))
    pixel = (round(1920 - 3840*lens*q.x/q.z/36), round(1080 + 3840*lens*q.y/q.z/36))
    print('Frame 91', pixel)
    assert dist(pixel, (3479, 1003)) < 2
    for level in (1, 0):
        check(level)
