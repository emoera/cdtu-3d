"""Check the assembled Bocui retaining wall with the ordinary Blender builder.

    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/check_yibin_coping.py
"""
from collections import Counter
from copy import deepcopy
from itertools import pairwise
import json
from math import ceil, degrees
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from campuskit import material
from yibin_environment import _surface
from yibin_shore import Bank


def stations(plan):
    """The original shore has more arc samples than the extruded web rim."""
    for ring in Bank(plan).rings:
        for x, y, a, c, length, nx, ny in ring:
            n = ceil(length/.02)
            for i in range(n):
                d = length*(i+.5)/n
                u, v = x+a*d, y+c*d
                if -87. <= u <= -64. and 79. <= v <= 87.:
                    yield u, v, nx, ny


def check_web(mesh, item):
    """Compare every top triangle and original side quad, including winding."""
    top = [(*p, item['z']) for p in item['v']]
    expected = [tuple(top[i] for i in f) for f in item['f']]
    for ring in item['rings']:
        for i, j in pairwise(ring):
            if i != j:
                expected.append(((*item['v'][i], item['bottom']), (*item['v'][j], item['bottom']),
                                 top[j], top[i]))
    assert len(mesh.polygons) == len(expected)
    for face, want in zip(mesh.polygons, expected):
        assert tuple(mesh.vertices[i].co[:] for i in face.vertices) == tuple(Vector(p)[:] for p in want)
    assert [m.name for m in mesh.materials] == ['sandstone']


def check(plan, item, probes, level):
    mesh = _surface(plan, item, bpy.context.scene.collection, level).data
    if level == 2:
        check_web(mesh, item)
    assert not mesh.validate(), 'Invalid masonry mesh'
    points = [v.co[:] for v in mesh.vertices]
    triangles = [f.vertices[:] for f in mesh.loop_triangles]
    # The original extrusion is open underneath. All other edges need two
    # incident faces, including where an individual block ends at a joint.
    uses = Counter()
    for face in mesh.polygons:
        assert face.area > 1e-8
        for i, j in pairwise((*face.vertices, face.vertices[0])):
            edge = (points[i], points[j])
            if max(p[2] for p in edge) > item['bottom']+.0001:
                uses[tuple(sorted(edge))] += 1
    assert set(uses.values()) == {2}, 'Open edge or overlapping courses'
    wall = BVHTree.FromPolygons(points, triangles, all_triangles=True)
    previous = None
    turn, gaps = 0., 0
    for u, v, nx, ny in probes:
        for r in (-.245, -.125, -.012):
            hit = wall.ray_cast((u+nx*r, v+ny*r, 1.), (0., 0., -1.))[0]
            assert hit is not None and item['z']-.0081 <= hit.z <= item['z']+.0001, (u, v, r)
            gaps += hit.z < item['z']-.006
        if level < 2:
            for r in (-.305, .05):
                assert wall.ray_cast((u+nx*r, v+ny*r, 1.), (0., 0., -1.))[0] is None
        # Follow the wall itself just below the reveal. Check the largest
        # normal jump across adjacent stations, including both tangencies.
        _, normal, _, distance = wall.ray_cast((u+.5*nx, v+.5*ny, -.18), (-nx, -ny, 0.), 1.)
        assert normal is not None
        if level < 2:
            assert abs(.47-distance) < .006 and normal.x*nx+normal.y*ny > .98
        if previous is not None:
            turn = max(turn, degrees(normal.angle(previous)))
        previous = normal
    if level < 2:
        assert gaps and turn < (1.8, 2.7)[level], (level, gaps, turn)
    print(f'LOD {level}, {len(triangles)} triangles, {len(probes)*3} vertical rays, '
          f'maximum wall normal change {turn:.2f}°')


if __name__ == '__main__':
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf8'))
    item = next(s for s in plan['surfaces'] if s['label'] == '滨岸')
    before = deepcopy(item)
    probes = list(stations(plan))
    assert len(probes) > 1200
    material('sandstone', '#a69b80', .86)
    for level in (2, 1, 0):
        check(plan, item, probes, level)
        assert item == before, 'Changed the shared shore surface'
