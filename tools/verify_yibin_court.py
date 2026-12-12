"""Probe the southwest court, the stair and the adjoining walks in Blender.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_court.py
"""

import json
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from campuskit import Kit, base_palette
import yibin_court as court
import yibin_facades
import yibin_junctions

UP, DOWN = (0, 0, 1), (0, 0, -1)


def check_site(plan, pose):
    """Use the assembled triangles, including the University Road index edits."""
    yibin_junctions.apply(plan)
    ox, oy, a = pose
    c, s = cos(radians(a)), sin(radians(a))

    def local(x, y, z):
        return (x - ox) * c + (y - oy) * s, (y - oy) * c - (x - ox) * s, z - 0.134

    vertices, faces = [], []
    for item in plan['surfaces']:
        start = len(vertices)
        vertices.extend(local(x, y, item['z']) for x, y in item['v'])
        faces.extend(tuple(start + j for j in f) for f in item['f'])
    terrain = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    for i in range(37):
        for j in range(97):
            point = (court.WALL + i * 0.25, (j - 48) * 0.25, 0.7)
            assert terrain.ray_cast(point, DOWN, 5.0)[0] is None, ('uncut ground', point)
    for side in (-1, 1):
        for j in range(16):
            for x, y in [(-27.77, side * j), (-26.27, side * j), (-27.8 + j * 0.6, 14.3 * side)]:
                point = terrain.ray_cast((x, y, 1.0), DOWN)[0]
                assert point and abs(point.z) < 0.002, ('broken walk', x, y, point)
    tree = terrain.ray_cast((*court.TREE, 1.0), DOWN)[0]
    assert tree and abs(tree.z + 0.134) < 0.002, ('tree base outside lawn', tree)
    beds = []
    for kind, x, y, z, *_ in plan['props']:
        u, v, h = local(x, y, z)
        if court.WALL < u < court.BACK and abs(v) < court.SIDE:
            assert kind == 'bamboo', ('old ground prop', kind, u, v, h)
            beds.append((u, v, h))
    assert len(beds) == len(list(court.planting()))
    return beds


def verify(part, beds, lod):
    base_palette()
    b = Kit(part['name'], lod=lod)
    yibin_facades.build(b, part['kind'], *part['size'], part['floors'])
    mesh = b.flush().data
    assert not mesh.validate() and mesh.uv_layers.active
    tree = BVHTree.FromPolygons([v.co[:] for v in mesh.vertices], [f.vertices[:] for f in mesh.polygons])
    fig = bpy.data.objects['西翼 · 保留黄桷树']
    assert not fig.data.validate() and fig.data.uv_layers.active
    seat = tree.ray_cast((*court.TREE, 1.0), DOWN)[0]
    assert seat and fig.location.z < seat.z < fig.location.z + 0.10
    for y in (-10.47, -4.05, 0.72, 4.53, 9.98):
        p = (-22.0, y, -1.12)
        wall = tree.ray_cast(p, (-1, 0, 0))[0]
        door = tree.ray_cast(p, (1, 0, 0))[0]
        assert wall and door and abs(door.x - wall.x - 9.0) < 0.004, ('width', y, wall, door)
        assert tree.ray_cast(p, UP)[0] is None, ('blocked opening', p)
        deck = tree.ray_cast((-18.0, y, -1.0), DOWN)[0]
        assert deck and abs(deck.z - court.FLOOR) < 0.045, ('deck', y, deck)

    def tread(y, z):
        for x in (court.STAIR - 0.47, court.STAIR, court.STAIR + 0.47):
            p, n, *_ = tree.ray_cast((x, y, z + 0.14), DOWN, 0.16)
            assert p and abs(p.z - z) < 0.002 and n.z > 0.99, ('tread', x, y, z, p)
            assert tree.ray_cast((x, y, z + 0.015), UP, 2.1)[0] is None, ('headroom', x, y, z)

    y, z = court.START, court.FLOOR
    tread(y - 0.42, z)
    for level in (court.MID, court.TOP):
        for _ in range(court.FLIGHT):
            z += -court.FLOOR / (2 * court.FLIGHT)
            tread(y + court.GOING / 2, z)
            y += court.GOING
        tread(y + level / 2, z)
        y += level
    assert abs(y - court.SIDE) < 0.001 and abs(z) < 0.001
    tread(y + 0.15, z)
    for x, y, z in beds:
        ground = tree.ray_cast((x, y, z - 0.012), UP, 0.024)[0]
        assert ground, ('unseated bamboo', x, y, z)
    print(
        f'LOD {lod} | 9m opening, two flights, {len(beds)} bamboo clumps, '
        f'{len(mesh.loop_triangles)} wing triangles'
    )


def main():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    part = next(p for p in plan['buildings'] if p['id'] == '1280204340' and p['kind'] == 'office')
    beds = check_site(plan, part['pose'])
    for lod in range(3):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        verify(part, beds, lod)


if __name__ == '__main__':
    main()
