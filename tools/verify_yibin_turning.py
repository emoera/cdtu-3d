"""Check walk topology and road wear. For three kerb levels use Blender with --rays."""
from collections import Counter
from itertools import pairwise
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import yibin_junctions  # noqa: E402
import yibin_parking  # noqa: E402
import yibin_turning as turning  # noqa: E402


def check_walk(plan):
    walk = next(it for it in plan['surfaces'] if it['label'] == '石材广场及步道')
    count = len(walk['f'])
    turning.mend_walk(plan)
    turning.mend_walk(plan)
    assert len(walk['f']) == count+1
    a, tip, b = np.asarray(walk['v'])[walk['f'][-1]]
    area = np.linalg.det([tip-a, b-a])/2.
    assert .286 < area < .288

    # The two former walls should now be internal edges, each with two
    # opposite half-edges. The remaining boundary must match every wall.
    edges = Counter(e for f in walk['f'] for e in pairwise(f+f[:1]))
    assert max(edges.values()) == 1
    boundary = edges - Counter((j, i) for i, j in edges)
    assert all(r[0] == r[-1] for r in walk['rings'])
    assert boundary == Counter((j, i) for r in walk['rings'] for i, j in pairwise(r))
    print(f'Walk infill {area:.6f} m², {len(boundary)} exterior edges')


def check_returns(plan):
    road, walk, kerb = [next(it for it in plan['surfaces'] if it['label'] == name)
                        for name in ('车行路', '石材广场及步道', '路缘石')]

    def boundary(item):
        v = list(map(tuple, item['v']))
        return {(v[i], v[j]) for ring in item['rings'] for i, j in pairwise(ring)}

    def outline():
        # Shared road/walk edges cancel. Every grass edge must survive.
        pairs = boundary(road) | boundary(walk)
        return pairs - {(b, a) for a, b in pairs}

    def area(item):
        tri = np.array(item['v'])[item['f']]
        areas = np.linalg.det(tri[:, 1:] - tri[:, :1])/2.
        assert np.all(areas > 0.)
        return areas.sum()

    before = outline()
    a, b = area(road), area(walk)
    turning.round_returns(plan)
    turning.round_returns(plan)
    assert before == outline()
    change = area(road)-a
    assert 5.6 < change < 5.7 and abs(change-b+area(walk)) < 1.e-8
    assert area(kerb) > 0.
    asphalt, stone = boundary(road), boundary(kerb)
    shared = boundary(walk) & stone
    for front, back in plan['_zhonghong_returns']:
        assert all((y, x) in asphalt and (x, y) in shared
                   for x, y in pairwise(front))
        assert all((y, x) in stone for x, y in pairwise(back))
        width = np.array(back[1:-1])-front[1:-1]
        assert np.allclose(np.linalg.norm(width, axis=1), .19)
        # Tangent at both ends. All chords turn the same way.
        d = np.diff(front, axis=0)
        assert abs(width[0]@d[0]) < 1.e-8 and abs(width[-1]@d[-1]) < 1.e-8
        assert np.all(np.linalg.det(np.stack((d[:-1], d[1:]), axis=1)) < 0.)
    print(f'Rounded kerbs, {change:.6f} m² transferred within the existing paving')
    if '--rays' in sys.argv:
        check_levels(plan, (road, walk, kerb))


def check_levels(plan, items):
    """Run with Blender or its Python package and --rays for all three levels."""
    import bpy
    from campuskit import Kit, base_palette, material
    from mathutils.bvhtree import BVHTree
    base_palette()
    material('kerb', '#bbb6ac', .86, 0)
    for level in (2, 1, 0):
        trees = []
        for item in items:
            b = Kit(item['label'], lod=level)
            if level < 2 and item['label'] == '路缘石':
                item = turning.stones(plan, item, b)
            b.mesh([(x, y, item['z']) for x, y in item['v']], item['f'], item['mat'])
            obj = b.flush()
            mesh = obj.data
            assert not mesh.validate()
            trees.append(BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],
                                              [p.vertices[:] for p in mesh.polygons]))
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)

        # Sample both sides 1 mm from the toe and heel, plus the top.
        count = 0
        for front, back in plan['_zhonghong_returns']:
            for a, b in pairwise(zip(front, back)):
                for toe, heel in np.linspace(a, b, 15)[1:-1]:
                    n = (heel-toe)/np.linalg.norm(heel-toe)
                    for p, z in ((toe-.001*n, .074), (toe+.001*n, .162),
                                 (toe+.095*n, .162), (heel-.001*n, .162),
                                 (heel+.001*n, .134)):
                        hits = (tree.ray_cast((*p, 2.), (0., 0., -1.))[0] for tree in trees)
                        height = max(q.z for q in hits if q is not None)
                        if level < 2 and z == .162:
                            assert .139 < height <= .162001  # bevels and joints
                        else:
                            assert abs(height-z) < .000001
                        count += 1
        print(f'Level {level}, {count} return probes passed')


def check_wear(plan):
    pixels = turning.wear(plan)
    assert np.all((0. <= pixels) & (pixels <= 1.))
    assert np.all(pixels[:, :, :2] <= pixels[:, :, 2:3])
    south, node, east, west = turning._axes()

    # Sample the straight portions before the merge and the end fade.
    # Continuous dark lines have little variation along the strongest band.
    for name, end, half in [('south', south, 4.), ('east', east, 4.), ('west', west, 3.)]:
        along = (end-node)/np.linalg.norm(end-node)
        across = np.array([-along[1], along[0]])
        s = np.linspace(9., 25., 161)
        t = np.linspace(-half+.5, half-.5, 141)
        offset = s[None, :, None]*along + t[:, None, None]*across
        i, j = np.moveaxis(((offset/turning.SPAN+.5)*turning.SIZE).astype(int), -1, 0)
        rows = pixels[j, i, 0]
        peak = rows[rows.mean(axis=1).argmax()]
        assert peak.mean() > .1 and peak.std() > .1*peak.mean()
        print(f'{name} peak mean {peak.mean():.4f}, relative spread {peak.std()/peak.mean():.4f}')


if __name__ == '__main__':
    source = ROOT/'data/yibin/site.json'
    check_walk(json.loads(source.read_bytes()))
    plan = json.loads(source.read_bytes())
    yibin_junctions.apply(plan)
    check_walk(plan)
    yibin_parking.apply(plan)
    check_returns(plan)
    check_wear(plan)
