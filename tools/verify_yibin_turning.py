"""Check the Zhonghong footway and metric road wear with CPython and NumPy."""
from collections import Counter
from itertools import pairwise
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import yibin_junctions
import yibin_turning as turning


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
    check_wear(plan)
