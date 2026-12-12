"""Recheck Yibin context against the supplied site, without Blender or a network."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import yibin_outskirts as context  # noqa: E402


def check():
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    data = context._model()
    campus = Polygon(plan['outline'])
    context.prepare(plan)
    grid = plan['relief']['z']
    for i, j, _ in data['grade']:
        if campus.covers(Point(j*30-3000, i*30-3000)):
            raise ValueError(f'Grade edit inside campus at row {i}, column {j}')

    def reject_overlap(one, other, label):
        if one.intersection(other).area > .05:
            raise ValueError(f'Overlapping footprints: {label}')

    outlines = []
    for ident, kind, coords, _ in data['blocks']:
        block = Polygon(coords)
        if not block.is_valid:
            raise ValueError(f'Invalid block {ident}')
        reject_overlap(block, campus, f'campus vs {ident}')
        for other in outlines:
            reject_overlap(block, other, f'building vs {ident}')
        outlines.append(block)
    mass = sh.union_all(outlines)
    trees = sh.points(data['trees'])
    if sh.intersects(campus, trees).any() or sh.intersects(mass, trees).any():
        raise ValueError('Street tree inside campus or facade')
    internal = sh.union_all([Polygon([s['v'][i] for i in tri])
                             for s in plan['surfaces'] if s['mat'] in ('asphalt','paving','kerb')
                             for tri in s['f']])
    if sh.intersects(internal, trees).any():
        raise ValueError('Street tree on pre-existing pavement')

    for key in ('roads','walks','streams','yards'):
        triangles = [Polygon(q) for q in data[key]]
        surface = sh.union_all(triangles)
        reject_overlap(surface, campus, f'campus vs {key}')
        if key != 'yards':
            reject_overlap(surface, mass, f'building vs {key}')
            misses = sum(not context.exclude(*q.centroid.coords[0]) for q in triangles)
            if misses:
                raise ValueError(f'{misses} tree-exclusion misses in {key}')
        if any(not q.exterior.is_ccw or q.area <= 0 for q in triangles):
            raise ValueError(f'Inverted or empty triangle in {key}')
        error = max(abs(context._grade(y) - context._dsm(grid, x, y))
                    for triangle in data[key] for x, y in triangle)
        if error > .001:
            raise ValueError(f'{key}: terrain/profile mismatch of {error:.4f} m')
        print(f'{key}: {len(triangles)} triangles, maximum profile residual {error:.6f} m')

    print('Blocks', dict(Counter(kind for _, kind, _, _ in data['blocks'])))
    print('Exterior network', len(data['axes']), 'centre lines,', len(trees), 'street trees')


if __name__ == '__main__':
    check()
