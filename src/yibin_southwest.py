"""Distant district west of University Road. Coordinates are in survey metres.

Only this module and its prepared OSM subset are needed inside Blender. The
school grounds, woods and roads are geometry in the same frame as the campus.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np


@lru_cache(maxsize=1)
def _data():
    path = Path(__file__).resolve().parents[1] / 'data/yibin/survey/southwest.json'
    return json.loads(path.read_text(encoding='utf8'))


def _ease(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _sample(grid, x, y):
    """Barycentric sampling on the same SW–NE diagonal as the terrain."""
    scale = (len(grid) - 1) / 6000.0
    u, v = (x + 3000.0) * scale, (y + 3000.0) * scale
    i, j = np.minimum(u.astype(int), len(grid) - 2), np.minimum(v.astype(int), len(grid) - 2)
    a, b = u - i, v - j
    return (
        grid[j, i] * (1.0 - np.maximum(a, b))
        + grid[j + 1, i + 1] * np.minimum(a, b)
        + grid[j, i + 1] * np.maximum(0.0, a - b)
        + grid[j + 1, i] * np.maximum(0.0, b - a)
    )


def terrace(heights, forest, soil, slope):
    """Replace the pre-construction hills inside the two OSM university plots.

    The new 30 m design grid retains the old road grade along University
    Road. The intervening 10 m points lie in the corresponding 30 m triangle,
    so the same pavement vertices can be used in all three editions.
    """
    row, col, profile, weight = np.asarray(_data()['formation']).T
    j, i = row.astype(int), col.astype(int)
    mix = np.zeros((201, 201))
    res = (len(heights) - 1) // 200
    coarse = heights[::res, ::res]
    delta = np.zeros_like(mix)
    mix[j, i] = weight
    delta[j, i] = weight * (profile - coarse[j, i])
    y, x = np.mgrid[: res * (j.max() + 1), : res * (i.max() + 1)]
    step = 30.0 / res
    w = _sample(mix, x * step - 3000, y * step - 3000)
    correction = _sample(delta, x * step - 3000, y * step - 3000)
    datum = _sample(coarse, x * step - 3000, y * step - 3000)
    heights[y, x] += correction + w * (datum - heights[y, x])
    # Leave wooded slopes intact outside the earthworks. Inside the plots
    # infer gardens and grass verges instead of old WorldCover bare earth.
    garden = _ease((w - 0.16) / 0.72)
    patch = np.sin(0.069 * step * x - 0.044 * step * y) * np.cos(0.037 * step * x + 0.056 * step * y)
    forest[y, x] *= 1 - garden
    soil[y, x] += garden * (0.222 + 0.143 * patch - soil[y, x])
    slope[y, x] += garden * (0.439 + 0.065 * patch - slope[y, x])


def _ridge(forest, heights, terrain_object):
    """Open, irregular stand tops at the 2–4 km edge of the original canopy."""
    rng = np.random.default_rng(685190061)
    x, y = np.meshgrid(np.arange(-2998.0, -1260.0, 7.85), np.arange(-2998.0, -1040.0, 7.85))
    x += rng.uniform(-1.88, 1.88, x.shape)
    y += rng.uniform(-1.88, 1.88, y.shape)
    radius = np.hypot(x, y)
    w = _ease((radius - 1820.0) / 347.0)
    w *= _ease((-x - 1290.0) / 212.0) * _ease((-y - 1100.0) / 198.0)
    cover = _sample(forest, x, y)
    low = _sample(heights, x, y)
    vigour = (np.sin(0.054 * x + 0.091 * y) + np.cos(0.114 * x - 0.062 * y)) * 0.13
    tip = rng.normal(0, 1, x.shape)
    density = _ease((cover - 0.19 + 0.079 * tip) * 1.88) * w
    depth = density * np.clip(7.8 + 3.8 * vigour + 2.94 * tip, 2.0, 16.0)
    high = low + depth - 1.48
    seen = depth > 1.48
    active = seen[:-1, :-1] | seen[1:, :-1] | seen[:-1, 1:] | seen[1:, 1:]
    a = np.flatnonzero(active) + np.nonzero(active)[0]
    b, c = a + 1, a + len(x[0])
    # Vary the diagonal so the peaks do not reproduce the regular DSM grid.
    diagonal = rng.random(len(a)) < 0.5
    f = np.vstack(
        (
            np.stack((a, b, np.where(diagonal, c + 1, c)), axis=1),
            np.stack((np.where(diagonal, a, b), c + 1, c), axis=1),
        )
    )
    keep, idx = np.unique(f, return_inverse=True)
    verts = np.stack([field.ravel()[keep] for field in (x, y, high)], axis=1)
    tint = np.clip(0.442 + vigour + 0.127 * tip, 0.11, 0.92)
    light = np.clip(0.115 + 0.0451 * depth + 0.083 * tip, 0.09, 0.85)
    rgba = np.stack(
        [field.ravel()[keep] for field in (0.76 + 0.19 * density, tint, light, np.ones_like(high))],
        axis=1,
    )
    terrain_object('西南山林 · 林冠与山脊', verts, idx.reshape(-1, 3), rgba)


def _trees(heights, terrain_object):
    """Small, offset crowns and trunks on the surveyed road and garden margins."""
    rng = np.random.default_rng(1280162885)
    x, y = np.asarray(_data()['trees']).T
    z = _sample(heights, x, y)
    n = len(x)
    az = rng.uniform(0.0, 6.283, (n, 1))
    phi = az + np.arange(4) * np.pi / 2
    h = rng.uniform(5.4, 11.7, n)
    w = h[:, None] * rng.uniform(0.29, 0.48, (n, 1)) * rng.uniform(0.84, 1.18, (n, 4))
    center = np.column_stack((x, y, z))
    # Trunk base, trunk top, widest ring, crown shoulder and an off-axis apex.
    parts = []
    for angle, level, width in (
        (phi, -0.045, 0.027 * h[:, None]),
        (phi, 0.52, 0.012 * h[:, None]),
        (phi, 0.54, w),
        (phi + 0.68, 0.84, w * 0.75),
    ):
        ring = np.stack(
            (
                np.cos(angle) * width,
                np.sin(angle) * width,
                np.broadcast_to(h[:, None] * level, phi.shape),
            ),
            axis=-1,
        )
        if level > 0.53:
            ring[:, :, 2] += rng.uniform(-0.74, 0.74, phi.shape)
        parts.append(ring)
    tip = np.column_stack((rng.uniform(-0.78, 0.78, (n, 2)), h))
    verts = np.concatenate((*parts, tip[:, None, :]), axis=1) + center[:, None, :]
    triangles = []
    for i in range(4):
        j = (i + 1) % 4
        for a in (0, 4, 8):
            triangles.extend(((a + i, a + j, a + 4 + j), (a + i, a + 4 + j, a + 4 + i)))
        triangles.append((12 + i, 12 + j, 16))
    faces = np.arange(n)[:, None, None] * 17 + np.asarray(triangles)[None, :, :]
    color = np.ones((n, 17, 4))
    color[:, :, 0] = 0.94
    color[:, :, 1] = np.clip(rng.uniform(0.15, 0.84, (n, 1)) + rng.normal(0, 0.09, (n, 17)), 0.07, 0.96)
    color[:, :8, :3] = (0.14, 0.51, 0.09)
    color[:, 8:12, 2] = 0.26
    color[:, 12:16, 2] = 0.61
    color[:, 16, 2] = 0.82
    tree = terrain_object('大学路 · 西南街树与庭园树', verts, faces, color)
    tree['source'] = 'OSM setbacks and campuses, inferred trees. See docs/yibin/outskirts.md'
    tree['stand_count'] = n


def _air():
    """Match the mountain material's existing outer-valley atmospheric loss."""
    import bpy

    from lookdev import Graph

    for m in bpy.data.materials:
        if not m.name.startswith('sw_') or not m.node_tree:
            continue
        p = next(node for node in m.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        distance = g.node('CameraData', -1080, 580).outputs['View Distance']
        far = g.remap(distance, 2110.0, 3860.0, 0.0, 0.69, -820, 580, '远山大气散射')
        far.node.interpolation_type = 'SMOOTHERSTEP'
        g.set(p.inputs['Base Color'], g.mix(m.diffuse_color, (0.0, 0.0, 0.0, 1.0), far, -520, 520))
        g.set(p.inputs['Emission Strength'], far)
        g.set(p.inputs['Emission Color'], (0.137, 0.228, 0.349, 1.0))
        if hasattr(m, 'cycles'):
            m.cycles.emission_sampling = 'NONE'


def build(col, level, heights, forest, terrain_object):
    from campuskit import Kit
    from yibin_sw_schools import build as schools

    d = _data()

    def ground(x, y):
        return float(_sample(heights, np.asarray(x), np.asarray(y)))

    def surface(vertices, faces, mat, offset):
        x, y = np.asarray(vertices).T
        z = _sample(heights, x, y)
        b.mesh(np.column_stack((x, y, z + offset)), faces, mat)

    b = Kit('大学路 · 西南道路与运动场', col, lod=level, uv=False)
    for name, tint in (
        ('lane', '#575754'),
        ('curb', '#98938b'),
        ('track', '#925347'),
        ('pool', '#264041'),
        ('turf', '#47613c'),
        ('court', '#577066'),
    ):
        b.define('sw_' + name, tint, 0.38 if name == 'pool' else 0.87)
    surface(*d['road'], 'sw_lane', 0.162)
    if level != 2:
        surface(*d['path'], 'sw_curb', 0.197)
    for _, _, ring, faces, *island in d['water']:
        surface(ring + [p for loop in island for p in loop], faces, 'sw_pool', 0.067)
    for ident, kind, ring, faces in d['fields']:
        if kind == 'running':
            surface(ring, faces, 'sw_track', 0.122)
            # Only the western Xihua track lacks a separately mapped pitch.
            if ident == 1280162885:
                points = np.asarray(ring)
                center = points.mean(axis=0)
                surface(center + 0.803 * (points - center), faces, 'sw_turf', 0.148)
        elif kind == 'soccer':
            surface(ring, faces, 'sw_turf', 0.148)
        else:
            surface(ring, faces, 'sw_court', 0.101)
    obj = b.flush()
    obj['source'] = d['osm']
    schools(col, level, d['blocks'], ground)
    if level != 2:
        _air()
        _trees(heights, terrain_object)
        _ridge(forest, heights, terrain_object)
