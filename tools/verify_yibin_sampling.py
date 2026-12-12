"""Compare in-memory nursery poses with a reference site.json.

    git show c2f43db:data/yibin/site.json > /tmp/baseline.json
    blender -b --python-exit-code 1 -P tools/verify_yibin_sampling.py -- /tmp/baseline.json

The new training site is excluded. All other source anchors, cluster members,
their angles and scales, and the ordinals used to choose crowns must match.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from yibin_environment import _group_planting


def outside(plan, detailed):
    gaps = {}
    plants = _group_planting(plan, detailed=detailed, offsets=gaps)
    result = {}
    prior = 0
    for i, item in enumerate(plants):
        prior += gaps.get(i, 0)
        if not (-425 < item[1] < -231 and -296 < item[2] < -96):
            result[i + prior] = item
    return result


def check(reference):
    current = ROOT/'data/yibin/site.json'
    assert current.read_bytes() != reference.read_bytes(), 'Supply the pre-Y48 site, not the current site'
    for detailed in (False, True):
        a, b = (outside(json.loads(f.read_bytes()), detailed) for f in (reference, current))
        changed = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
        if changed:
            k = min(changed)
            raise AssertionError((len(changed), 'changed rows, first', k, a.get(k), b.get(k)))
        print('Detailed' if detailed else 'Web', len(a), 'poses and ordinals unchanged')


if __name__ == '__main__':
    check(Path(sys.argv[-1]))
