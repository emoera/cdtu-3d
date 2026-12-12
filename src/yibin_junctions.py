"""Shared, level pavement through the University Road junctions."""
import hashlib
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _patch():
    path = Path(__file__).resolve().parents[1] / 'data/yibin/survey/junctions.json'
    return json.loads(path.read_text(encoding='utf8'))


def _amend(faces, edit):
    remove = set(edit['remove'])
    if max(remove, default=-1) >= len(faces) or signature(faces, edit['remove']) != edit['sha256']:
        raise ValueError('Road data changed. Run tools/prepare_yibin_junctions.py')
    return [face for i, face in enumerate(faces) if i not in remove] + edit['insert']


def signature(faces, indices):
    """Catch stale indices after regenerating either of the two source meshes."""
    payload = json.dumps([faces[i] for i in indices], separators=(',', ':'))
    return hashlib.sha256(payload.encode()).hexdigest()


def clearances(axes):
    """Leave shared nodes clear of paint on the more distant through roads."""
    connections = defaultdict(list)
    for way, kind, width, path in axes:
        if kind not in ('footway', 'path'):
            for i, (x, y) in enumerate(path):
                legs = 1 if i in (0, len(path)-1) else 2
                connections[x, y].append((way, kind, width, legs))
    gaps = defaultdict(list)
    for (x, y), ways in connections.items():
        degree = sum(legs for _, _, _, legs in ways)
        for way, kind, _, _ in ways:
            # Two consecutive sections of the same divided highway merely
            # change OSM way ID. The stripe pattern continues across them.
            other = [w for i, k, w, _ in ways if i != way and (degree > 2 or k != kind)]
            if other:
                gaps[way].append((x, y, max(other)/2 + 3.2))
    return gaps


def district(data):
    """Retire the temporary ramps for rendering and for the tyre sampler."""
    for key in ('roads', 'walks'):
        data[key] = _amend(data[key], _patch()['surfaces'][key])
    data['transitions'] = []
    return data


def apply(plan):
    """Join the replacement triangles to the original perimeter vertices."""
    if plan.get('_junctions'):
        return
    for item in plan['surfaces']:
        edit = _patch()['surfaces'].get(item['label'])
        if not edit:
            continue
        triangles = [[item['v'][i] for i in tri] for tri in item['f']]
        rebuild(item, _amend(triangles, edit))
    plan['markings'] = _amend(plan['markings'], _patch()['markings'])
    plan['_junctions'] = True


def rebuild(item, triangles):
    """Re-index a triangle layer and reconstruct the closed side walls."""
    vertices = {}
    faces = []
    # Internal edges occur in opposite directions and have no side wall.
    edges = {}
    for tri in triangles:
        face = [vertices.setdefault(tuple(p), len(vertices)) for p in tri]
        faces.append(face)
        for i, j in zip(face, face[1:] + face[:1]):
            if (j, i) in edges:
                del edges[j, i]
            else:
                edges[i, j] = None
    # The surface format uses closed, clockwise exterior rings. Retain
    # that convention for both the wall builder and plan exporters.
    following = {j: i for i, j in edges}
    assert len(following) == len(edges)
    rings = []
    while following:
        ring = list(following.popitem())
        while ring[-1] != ring[0]:
            ring.append(following.pop(ring[-1]))
        rings.append(ring)
    item.update(v=list(vertices), f=faces, rings=rings)
