#!/usr/bin/env python3
"""Rebuild Pidu planting in memory, check it against the survey and an optional web GLB."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import pidu_axis_planting as axis
import pidu_canopy
import pidu_gate as gate
import pidu_ground_detail as g


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def plan():
    site = read(g.DATA / 'site.json')
    dressing = read(g.DATA / 'dressing.json')
    site['props'] = dressing['props']
    site['surfaces'].extend(dressing['extra'])
    site['markings'].extend(dressing['marks'])
    return site


def check_footprints(site, patches, trees):
    """Check actual reserved discs, expanded slightly to circumscribe each circle."""
    xy = np.array([[q.x, q.y] for q in patches])
    radius = np.array([q.r for q in patches])
    z = np.array([q.z for q in patches])
    centres = sh.points(xy)
    discs = sh.buffer(centres, radius*1.002, quad_segs=16)
    layers = {}
    for item in site['surfaces']:
        triangles = np.asarray(item['v'])[item['f']]
        surface = sh.union_all(sh.polygons(triangles))
        key = item['mat'] if item['z'] != .195 else 'raised'
        layers[key] = surface
        sh.prepare(surface)
    boundary = sh.Polygon(site['outline'])
    sh.prepare(boundary)
    if not sh.covers(boundary, discs).all():
        raise ValueError('Outside campus')
    for key in ('water', 'soil', 'sandstone', 'asphalt', 'kerb', 'paving'):
        bad = sh.intersects(layers[key], discs)
        if bad.any():
            raise ValueError(f'{patches[bad.argmax()]} on {key}')
    if not sh.covers(layers['grass'], discs).all():
        raise ValueError('Grass support missing')
    if not np.isin(z, [0., .195]).all():
        raise ValueError('Unknown lawn height')
    if sh.intersects(layers['raised'], discs[z == 0]).any() or not sh.covers(
            layers['raised'], discs[z == .195]).all():
        raise ValueError('Straddles two grass levels')
    forbidden = [sh.Polygon(ring) if len(ring) > 2 else sh.LineString(ring)
                 for ring, _ in g.reserves(site)]
    for k, x, y, _, _, scale, *_ in site['props']:
        if k in g.FURNITURE:
            forbidden.append(sh.Point(x, y).buffer(g.FURNITURE[k]*scale))
    tree = sh.STRtree(forbidden)
    ids, _ = tree.query(discs, predicate='intersects')
    if len(ids):
        raise ValueError(f'Overlaps protected footprint: {patches[ids[0]]}')
    footings = Counter((t.x, t.y, t.z) for t in trees if t.z in (0., .195))
    roots = Counter((q.x, q.y, q.z) for q in patches if q.kind == 'roots')
    if roots != footings:
        raise ValueError('Missing or detached soil under a mature lawn tree')
    print(f'{len(patches)} planting patches, including {(z > 0).sum()} on raised lawns')
    return discs


def check_traffic(site, discs):
    from plan_pidu_mobility import crossings, sweep

    lanes = read(g.DATA / 'mobility.json')['routes']
    stripes = sh.union_all(crossings(site['markings']))
    start, end = site['axis']['canal_start'], site['axis']['canal_end']
    beds = [sh.Polygon(g.rectangle(*site['origin'], site['yaw'], 1.715, high-low,
                                   side*7.5025, (low+high)/2))
            for low, high in axis.beds(start, end) for side in (-1, 1)]
    if len(beds) != 10 or sh.intersects(discs, sh.union_all(beds)).any():
        raise ValueError('Canal planting overlaps a lawn')
    tree = sh.STRtree([*discs, *beds])
    for r in lanes:
        swept = sweep(r, .074, stripes)
        _, y = tree.query_nearest(swept, all_matches=False, return_distance=True)
        print(f', planting clearance {y[0]:.3f} m')
        if y[0] < .20:
            raise ValueError(f"Plantings too near {r['id']}")


def check_hall(site, layers):
    """The short southeast facade must have a continuous route to the road."""
    hall = next(b for b in site['buildings'] if b['id'] == '770603785')
    depth = hall['size'][1] / 2

    def strip(u, width, lo, hi, rear=False):
        v = (depth+(lo+hi)/2) * (1 if rear else -1)
        return sh.Polygon(g.rectangle(*hall['pose'], width, hi-lo, u, v))

    paving = layers['paving', .134]
    kerb = layers['kerb', .145]
    road = layers['asphalt', .074]
    paved = sh.union_all([paving, kerb, road])
    if not paving.covers(strip(0., 14.9, 12.35, 30.60)) or not paved.covers(
            strip(0., 14.9, 12.35, 31.25)) or not road.covers(strip(0., 14.9, 31.20, 31.25)):
        raise ValueError('Gap between the Changhong steps, the forecourt and the road')
    if not paving.covers(strip(0., 20.9, 2.10, 11.45, True)) or not paved.covers(
            strip(0., 20.9, 2.10, 12.0, True)) or not road.covers(strip(0., 20.9, 11.70, 12.0, True)):
        raise ValueError('Gap between the northwest steps and the parking apron')
    for side in (-1, 1):
        if not paving.covers(strip(side*8.35, 1.35, 1.9, 13.4)):
            raise ValueError('Missing side walk at Changhong')
        for offset, distance in ((11.8, 7.5), (13.5, 18.)):
            root = strip(side*offset, 1.5, distance-.75, distance+.75)
            if paved.intersects(root) or not layers['grass', 0.].covers(root):
                raise ValueError('Tree belt paved over at Changhong')
    clear = strip(0., 14.9, 0., 30.60).union(strip(0., 20.9, 0., 11.45, True))
    for kind, x, y, *_ in site['props']:
        if clear.intersects(sh.Point(x, y)):
            raise ValueError(f'{kind} in the Changhong stair or entrance')
    print('Changhong: 14.9 m front and 20.9 m rear clear to kerb, side walks and tree belts checked')


def check_roads(site):
    """Verify generated markings against the final surveyed road polygons."""
    layers = {}
    for item in site['surfaces']:
        poly = sh.union_all(sh.polygons(np.asarray(item['v'])[item['f']]))
        layers[item['mat'], item['z']] = poly
    check_hall(site, layers)
    asphalt = layers['asphalt', .074]
    sh.prepare(asphalt)
    for kind, x, y, z, heading, *_ in site['props']:
        if kind != 'treepit':
            continue
        height = max(h for (_, h), shape in layers.items() if shape.covers(sh.Point(x,y)))
        pit = sh.Polygon(g.rectangle(x, y, heading, 1.625, 1.625))
        if abs(height-z) > .001 or asphalt.intersects(pit):
            raise ValueError(f'Unsupported tree pit at {x}, {y}')

    groups = {'zebra': [], 'shoulder': [], 'dashes': [], 'covers': []}
    approach = sh.Polygon(g.rectangle(*site['origin'], site['yaw'], 11., 24.,
                                      v=site['axis']['gate_y']-14.))
    for x, y, w, h, a, mat, z in site['markings']:
        footprint = sh.Polygon(g.rectangle(x,y,a,w,h))
        if footprint.intersects(approach):
            raise ValueError('Paint in front of the name wall')
        if mat == 'pd_access_cover':
            groups['covers'].append(sh.Point(x,y).buffer(w*.5))
        elif mat == 'roadpaint' and h in (.095, .13):
            groups['shoulder' if h == .095 else 'dashes'].append(footprint)
        elif mat == 'roadpaint' and (w,h) in ((.42,3.2),(2.8,.38)):
            groups['zebra'].append(footprint)
    previous = sh.Polygon()
    for name, items in groups.items():
        if not items or not sh.covers(asphalt, items).all():
            raise ValueError(f'Missing or unsupported {name}')
        if sh.intersects(previous, items).any():
            raise ValueError(f'Road marking overlap at {name}')
        previous = sh.union_all([previous, *items])
    print('Road details:', {key: len(items) for key, items in groups.items()})


def check_gate(lod):
    mesh = gate.geometry(lod)
    xyz, colours, faces = mesh.arrays()
    x, y, z = xyz.T
    dist = np.hypot(np.maximum(0., np.abs(x)-gate.HALF), y-gate.CENTRE)
    if dist.max() > .806 or z.min() > gate.EARTH or z.max() > .635:
        raise ValueError('Gate hedge exceeds its planter or hides wall fixtures')
    if not np.isfinite(xyz).all() or not np.isfinite(colours).all():
        raise ValueError('Invalid gate foliage')
    a, b, c = xyz[faces].transpose(1, 0, 2)
    if np.any(np.linalg.norm(np.cross(b-a, c-a), axis=1) < 1.e-9):
        raise ValueError('Degenerate gate foliage')
    if lod == 2 and len(faces) > 4000:
        raise ValueError('Gate planting web budget exceeded')
    print(f'Gate LOD {lod}: {len(faces)} triangles, crown ≤ {z.max():.3f} m')
    return len(faces)


def check_mesh(patches, lod):
    """Validate geometry and every triangle against its own accepted patch."""
    vertices = triangles = 0
    height = 0.
    for start in range(0, len(patches), 256):
        batch = patches[start:start+256]
        m, offsets = g.Mesh(), [0]
        for q in batch:
            g.emit(m, q, lod)
            offsets.append(len(m.xyz)//3)
        xyz, rgba, faces = m.arrays()
        if not np.isfinite(xyz).all() or not np.isfinite(rgba).all() or not len(faces):
            raise ValueError('Missing or invalid vertices')
        if faces.min() < 0 or faces.max() >= len(xyz):
            raise ValueError('Invalid triangle indices')
        owner = np.repeat(np.arange(len(batch)), np.diff(offsets))
        if (np.ptp(owner[faces], axis=1) != 0).any():
            raise ValueError('Face spanning unrelated plantings')
        centres = np.asarray([q[1:4] for q in batch])
        delta = xyz - centres[owner]
        r = np.array([q.r for q in batch])
        if np.any(np.linalg.norm(delta[:, :2], axis=1) > r[owner]+.0001):
            raise ValueError('Plant overhang outside its clearance disc')
        base = np.minimum.reduceat(delta[:, 2], offsets[:-1])
        if np.any(base < -.02) or np.any(base > .009):
            raise ValueError('Floating or buried root')
        a, b, c = xyz[faces].transpose(1, 0, 2)
        if np.any(np.linalg.norm(np.cross(b-a, c-a), axis=1) < 1.e-8):
            raise ValueError('Degenerate mesh')
        height = max(height, delta[:, 2].max())
        vertices += len(xyz)
        triangles += len(faces)
    if lod == 2 and triangles > 30000:
        raise ValueError('Web geometry budget exceeded')
    print(f'LOD {lod}: {dict(Counter(q.kind for q in patches))}, {vertices} vertices, '
          f'{triangles} triangles, height ≤ {height:.3f} m')
    return vertices, triangles


def check_axis(site, lod):
    """Check the full extent of each strip after shoot and leaf generation."""
    start, end = site['axis']['canal_start'], site['axis']['canal_end']
    lamps, jets = axis.fixtures(start, end)
    signs = [lamp+3.6 for lamp in lamps[::2]]
    for crossing in axis.crossings(start, end):
        for group, radius in ((lamps, .09), (jets, .09), (signs, .18)):
            gap = min(abs(v-crossing) for v in group)-radius
            if gap < 1.18+.31:
                raise ValueError(f'Fixture encroaches on canal crossing at {crossing}')
    mesh = axis.geometry(start, end, lod)
    xyz, rgba, faces = mesh.arrays()
    x, y, z = xyz.T
    if not np.isfinite(xyz).all() or not np.isfinite(rgba).all():
        raise ValueError('Invalid canal planting')
    if np.abs(x).min() < 6.645 or np.abs(x).max() > 8.36:
        raise ValueError('Overhang at canal lamps or outer stone kerb')
    if z.min() < .17 or z.max() > 1.12:
        raise ValueError('Invalid hedge height')
    section = np.full(len(x), -1)
    for i, (lo, hi) in enumerate(axis.beds(start, end)):
        for side in (-1, 1):
            select = (y >= lo) & (y <= hi) & (x*side > 0)
            if not select.any() or z[select].min() > axis.SOIL or z[select].max() < .57:
                raise ValueError('Missing, floating or stunted hedge')
            section[select] = 2*i+(side > 0)
    if section.min() < 0 or np.ptp(section[faces], axis=1).any():
        raise ValueError('Foliage obstructs a stepping-stone crossing')
    for batch in np.array_split(faces, 20):
        a, b, c = xyz[batch].transpose(1, 0, 2)
        if np.any(np.linalg.norm(np.cross(b-a, c-a), axis=1) < 1.e-9):
            raise ValueError('Degenerate leaf geometry')
    if lod == 2 and len(faces) > 20000:
        raise ValueError('Web canal planting budget exceeded')
    print(f'Canal LOD {lod}: {mesh.counts["leaves"]} leaves, {len(faces)} triangles')
    return len(faces)


def inspect_scene(path, discs, patches, expected):
    import check_glb

    doc, _ = check_glb.parse(path.read_bytes())
    for name, triangles in expected.items():
        batch = [m for m in doc['meshes'] if m.get('name') == name]
        if len(batch) != 1 or len(batch[0]['primitives']) != 1:
            raise ValueError(f'Expected one mesh with one primitive for {name}')
        prim = batch[0]['primitives'][0]
        if doc['materials'][prim['material']]['name'] != g.MATERIAL:
            raise ValueError('Missing plant material')
        if 'COLOR_0' not in prim['attributes'] or doc['accessors'][prim['indices']]['count'] != triangles*3:
            raise ValueError(f'Check vertex colours and LOD 2 geometry of {name}')
    from plan_pidu_mobility import scene_meshes
    # Exclude existing plant geometry. The new beds are deliberately under
    # these trees. Include all solid buildings, gate, bridge and sports meshes.
    plants = set(g.TREES) | {'grass', 'reed', 'lotus', 'bamboo', 'shrub', 'hedge', 'purplehedge'}
    shapes = sh.STRtree(discs)
    seen = 0
    hedge_top, name_base = None, None
    for name, matrix, bounds, parts in scene_meshes(path):
        for vertices, _, mat in parts:
            if mat == 'pd_gate_leaf_gold':
                name_base = (vertices @ matrix[2, :3]+matrix[2, 3]).min()
            if name == gate.NAME:
                hedge_top = (vertices @ matrix[2, :3]+matrix[2, 3]).max()
        if name.split(' · ')[0] in plants or name.startswith(g.NAME):
            continue
        extent = bounds @ matrix[:, :3].T + matrix[:, 3]
        if extent[:, 2].min() > 1.35 or extent[:, 2].max() < .011:
            continue
        if not len(shapes.query(sh.box(*extent[:, :2].min(0), *extent[:, :2].max(0)))):
            continue
        for v, i, mat in parts:
            if mat == 'grass':
                continue
            tri = (v @ matrix[:, :3].T + matrix[:, 3])[i]
            tri = tri[(tri[:, :, 2].min(1) < 1.35) & (tri[:, :, 2].max(1) > .011)]
            if not len(tri):
                continue
            seen += len(tri)
            outlines = sh.convex_hull(sh.multipoints(tri[:, :, :2]))
            _, ids = shapes.query(outlines, predicate='intersects')
            if len(ids):
                raise ValueError(f'Conflict at {name} / {mat}: {patches[ids[0]]}')
    if hedge_top is None or name_base is None or name_base-hedge_top < .24:
        raise ValueError('Gate foliage or wordmark needs review')
    print(f'Gate name vertical clearance {name_base-hedge_top:.3f} m')
    print(f'{seen} nearby solid GLB triangles checked')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path)
    args = parser.parse_args()
    site = plan()
    check_roads(site)
    trees = pidu_canopy.layout(site)
    high = list(g.layout(site, 0, trees))
    discs = check_footprints(site, high, trees)
    check_traffic(site, discs)
    previous = set()
    for lod in (2, 1, 0):
        patches = list(g.layout(site, lod, trees)) if lod else high
        if not previous.issubset(patches):
            raise ValueError('Positions changed between detail levels')
        previous = set(patches)
        _, faces = check_mesh(patches, lod)
        canal_faces = check_axis(site, lod)
        gate_faces = check_gate(lod)
        if lod == 2:
            expected = {g.NAME: faces, axis.NAME: canal_faces, gate.NAME: gate_faces}
    if args.glb:
        inspect_scene(args.glb, discs, high, expected)


if __name__ == '__main__':
    main()
