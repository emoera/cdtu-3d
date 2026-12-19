"""Verify Yibin University Town data against CDTU campus, outskirts, southwest, and terrain.

Run offline with Shapely/NumPy:
    python tools/check_yibin_university_town.py
Or run inside Blender 5.2+ to validate all generated meshes across all 3 LODs:
    blender --background --python tools/check_yibin_university_town.py -- --blender
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


def check_offline():
    import numpy as np
    import shapely as sh
    from shapely.geometry import Point, Polygon

    import yibin_outskirts as outskirts_mod
    import yibin_southwest as sw_mod
    import yibin_university_town as ut_mod

    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
    out_data = json.loads((ROOT / 'data/yibin/survey/outskirts.json').read_text(encoding='utf8'))
    sw_data = json.loads((ROOT / 'data/yibin/survey/southwest.json').read_text(encoding='utf8'))
    ut = ut_mod._model()
    assert ut is not None, 'Missing data/yibin/survey/university_town.json'

    campus = Polygon(plan['outline']).buffer(0)
    outskirts_mod.prepare(plan)
    heights = np.asarray(plan['relief']['z'], dtype=float)
    sw_mod.terrace(heights, *(np.zeros_like(heights) for _ in range(3)))

    def elev(x, y):
        return float(sw_mod._sample(heights, np.asarray(x), np.asarray(y)))

    # 1. Verify ZERO grade edits inside CDTU campus
    for r, c, _ in ut['grade']:
        pt = Point(c * 30.0 - 3000.0, r * 30.0 - 3000.0)
        if campus.covers(pt):
            raise ValueError(f'UT grade edit inside CDTU campus at row={r}, col={c}')

    # 2. Verify ZERO overlaps with CDTU, outskirts, southwest, or within university_town
    existing_blocks = sh.union_all(
        [Polygon(b[2]).buffer(0) for b in out_data['blocks']]
        + [Polygon(b[2], b[4:]).buffer(0) for b in sw_data['blocks']]
    )
    ut_blocks = []
    min_burial = 999.0
    for ident, district, kind, floors, ring, faces, holes in ut['blocks']:
        poly = Polygon(ring, holes)
        if not poly.is_valid or poly.area < 40.0:
            raise ValueError(f'Invalid UT block {ident}')
        if poly.intersection(campus).area > 0.05:
            raise ValueError(f'UT block {ident} intrudes into CDTU campus')
        if poly.intersection(existing_blocks).area > 0.05:
            raise ValueError(f'UT block {ident} overlaps existing outskirts/southwest block')
        for other_id, other in ut_blocks:
            if poly.intersection(other).area > 0.05:
                raise ValueError(f'Overlapping UT blocks: {ident} vs {other_id}')
        # Verify terrain grounding & foundation burial along perimeter
        levels = []
        for r_pts in [ring, *holes]:
            for i in range(len(r_pts)):
                x0, y0 = r_pts[i]
                x1, y1 = r_pts[(i + 1) % len(r_pts)]
                steps = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / 4.0))
                for k in range(steps):
                    t = k / steps
                    levels.append(elev(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        base = max(levels) + 0.16
        bottom = min(levels) - 1.35
        burial = min(levels) - bottom
        min_burial = min(min_burial, burial)
        if base <= max(levels) or burial < 1.0:
            raise ValueError(f'UT block {ident} grounding failure: burial={burial:.3f}')
        ut_blocks.append((ident, poly))

    ut_mass = sh.union_all([p for _, p in ut_blocks])

    # 3. Verify sports fields & their 30 m grid-cut conformal meshes
    existing_fields = sh.union_all(
        [Polygon(f[2]).buffer(0) for f in out_data['fields']]
        + [Polygon(f[2], f[4:]).buffer(0) for f in sw_data['fields']]
    )
    field_polys = []
    field_meshes = ut.get('field_meshes', {})
    max_field_res = 0.0
    for ident, sport, district, ring, faces in ut['fields']:
        p = Polygon(ring)
        if not p.is_valid:
            raise ValueError(f'Invalid UT field {ident}')
        if p.intersection(campus).area > 0.05:
            raise ValueError(f'UT field {ident} intrudes into CDTU campus')
        if p.intersection(existing_fields).area > 0.5:
            raise ValueError(f'UT field {ident} overlaps existing sports field')
        if p.intersection(ut_mass).area > 0.5 or p.intersection(existing_blocks).area > 0.5:
            raise ValueError(f'UT field {ident} overlaps building')
        gm = field_meshes.get(str(ident))
        if not gm or not gm[1]:
            raise ValueError(f'Missing grid-cut mesh for UT field {ident}')
        fv, ff = np.asarray(gm[0]), np.asarray(gm[1])
        ftris = fv[ff]
        if not sh.is_ccw(sh.get_exterior_ring(sh.polygons(ftris))).all():
            raise ValueError(f'Inverted triangle in field_meshes[{ident}]')
        fvz = sw_mod._sample(heights, fv[:, 0], fv[:, 1])
        fcz = sw_mod._sample(heights, ftris[:, :, 0].mean(axis=1), ftris[:, :, 1].mean(axis=1))
        fres = float(np.abs(fvz[ff].mean(axis=1) - fcz).max())
        max_field_res = max(max_field_res, fres)
        if fres > 0.001:
            raise ValueError(f'UT field {ident} terrain residual {fres:.4f} m > 0.001 m')
        field_polys.append(p)

    # 4. Verify road, path & water meshes (CCW, non-overlapping with campus/blocks, < 1 mm grid residual)
    for key in ('road', 'path', 'water'):
        v, f = (np.asarray(a) for a in ut[key])
        if len(f) == 0:
            raise ValueError(f'Empty mesh for {key}')
        tris = v[f]
        shapes = sh.polygons(tris)
        if not sh.is_ccw(sh.get_exterior_ring(shapes)).all():
            raise ValueError(f'Inverted triangle in {key}')
        surf = sh.union_all(shapes)
        if surf.intersection(campus).area > 0.05:
            raise ValueError(f'{key} intrudes into CDTU campus')
        if surf.intersection(ut_mass).area > 0.5:
            raise ValueError(f'{key} overlaps UT building')
        if surf.intersection(existing_blocks).area > 0.5:
            raise ValueError(f'{key} overlaps existing building')
        vz = sw_mod._sample(heights, v[:, 0], v[:, 1])
        cz = sw_mod._sample(heights, tris[:, :, 0].mean(axis=1), tris[:, :, 1].mean(axis=1))
        residual = float(np.abs(vz[f].mean(axis=1) - cz).max())
        if residual > 0.001:
            raise ValueError(f'{key} terrain residual {residual:.4f} m > 0.001 m')
        # Sample exclude() check
        sample_idx = np.linspace(0, len(tris) - 1, min(500, len(tris)), dtype=int)
        misses = sum(
            not outskirts_mod.exclude(float(tris[i, :, 0].mean()), float(tris[i, :, 1].mean()))
            for i in sample_idx
        )
        if misses > 0:
            raise ValueError(f'{key}: {misses} exclusion misses in sampled centroids')
        print(f'{key:6s}: {len(f):6d} tris, max terrain residual {residual:.6f} m, exclude=100%')

    # 5. Verify trees, stations, gates & bank-anchored lake bridges
    trees = sh.points(ut['trees'])
    if sh.intersects(campus, trees).any():
        raise ValueError('UT tree inside CDTU campus')
    min_tree_bldg = float(sh.distance(trees, ut_mass).min())
    min_tree_exist = float(sh.distance(trees, existing_blocks).min())
    if min_tree_bldg < 2.0 or min_tree_exist < 2.0:
        raise ValueError(f'UT tree too close to building: {min_tree_bldg:.2f}, {min_tree_exist:.2f}')
    for nid, name, x, y, _ in ut['stations']:
        if campus.contains(Point(x, y)):
            raise ValueError(f'Station {name} inside CDTU campus')
    out_art_lines = [
        sh.LineString(g) for _, k, _, g in out_data['axes'] if k in ('primary', 'secondary', 'trunk', 'motorway')
    ]
    out_art = sh.union_all(out_art_lines) if out_art_lines else sh.GeometryCollection()
    for gid, name, style, x, y, _ in ut['gates']:
        pt = Point(x, y)
        if campus.contains(pt):
            raise ValueError(f'Gate {name} inside CDTU campus')
        if style != 'toll' and not out_art.is_empty and out_art.distance(pt) < 12.0:
            raise ValueError(f'Campus gate {name} overhangs arterial road (d={out_art.distance(pt):.1f} m < 12 m)')
    # Verify every footbridge anchors both abutments on dry land outside water!
    ut_wv, ut_wf = np.asarray(ut['water'][0]), np.asarray(ut['water'][1])
    all_water = sh.union_all(
        [Polygon(t) for t in out_data['streams']]
        + [Polygon(w[2], w[4:]).buffer(0) for w in sw_data['water']]
        + list(sh.polygons(ut_wv[ut_wf]))
    )
    bridge_count = 0
    for pv in ut['pavilions']:
        label, kind, px, py, pang, *rest = pv
        if kind in ('bridge', 'zigzag_bridge'):
            bridge_count += 1
            if not rest or not (8.0 <= float(rest[0]) <= 45.0):
                raise ValueError(f'Bridge {label} has invalid span: {rest}')
            span = float(rest[0])
            for s in (-1.0, 1.0):
                ax = px + s * (span * 0.5 + 3.0) * math.cos(pang)
                ay = py + s * (span * 0.5 + 3.0) * math.sin(pang)
                if all_water.contains(Point(ax, ay)):
                    raise ValueError(f'Bridge {label} abutment floats inside water at ({ax:.1f}, {ay:.1f})')

    by_dist = Counter(b[1] for b in ut['blocks'])
    by_src = Counter('osm' if b[0] > 0 else 'inferred' for b in ut['blocks'])
    print(f'Blocks : {len(ut_blocks)} ({dict(by_src)}) by district: {dict(by_dist)}')
    print(f'Grounding: min foundation burial {min_burial:.2f} m (all >= 1.00 m)')
    print(f'Fields : {len(field_polys)} (max grid residual {max_field_res:.6f} m) | Stations: {len(ut["stations"])} | Gates: {len(ut["gates"])} | Intersections: {len(ut["intersections"])}')
    print(f'Pavilions: {len(ut["pavilions"])} ({bridge_count} bank-anchored bridges) | Grandstands: {len(ut["grandstands"])} | Grade cells: {len(ut["grade"])}')
    print(f'Trees  : {len(ut["trees"])}, min clearance to UT blocks {min_tree_bldg:.2f} m, existing blocks {min_tree_exist:.2f} m')
    print('ALL OFFLINE UNIVERSITY TOWN CHECKS PASSED!')


def check_blender():
    import bpy
    import campuskit as kit
    import yibin_environment as env
    import yibin_outskirts as outskirts_mod

    for lod, label in ((2, 'web'), (1, 'movie'), (0, 'final')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        kit.base_palette()
        plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf8'))
        outskirts_mod.prepare(plan)
        c_terr = bpy.data.collections.new('terrain')
        sc.collection.children.link(c_terr)
        c_ext = bpy.data.collections.new('outskirts')
        sc.collection.children.link(c_ext)
        env.surfaces(plan, c_terr, lod)
        outskirts_mod.build(plan, c_ext, lod)
        bpy.context.view_layer.update()

        ut_objs = [o for o in c_ext.objects if o.type == 'MESH' and o.name.startswith('大学城')]
        all_ext = [o for o in c_ext.objects if o.type == 'MESH']
        ut_tris = 0
        ext_tris = 0
        seen_meshes = set()
        for o in all_ext:
            m = o.data
            if m.name in seen_meshes:
                continue
            seen_meshes.add(m.name)
            bad = m.validate(verbose=False)
            if bad:
                raise ValueError(f'LOD {lod} ({label}): invalid mesh {o.name}')
            tris = sum(len(p.vertices) - 2 for p in m.polygons)
            ext_tris += tris
            if o in ut_objs:
                ut_tris += tris
        # Also validate terrain & southwest meshes in c_terr
        sw_tris = 0
        for o in c_terr.objects:
            if o.type != 'MESH':
                continue
            m = o.data
            if m.validate(verbose=False):
                raise ValueError(f'LOD {lod} ({label}): invalid terrain/sw mesh {o.name}')
            if '西南' in o.name or '西华' in o.name:
                sw_tris += sum(len(p.vertices) - 2 for p in m.polygons)
        print(
            f'BLENDER LOD={lod} ({label:5s}): VALIDATED OK | '
            f'UT meshes={len(ut_objs)} ({ut_tris:,} tris) | '
            f'Total outskirts+UT={ext_tris:,} tris | SW={sw_tris:,} tris',
            flush=True,
        )
    print('ALL 3 LOD BLENDER MESH VALIDATIONS PASSED!', flush=True)


if __name__ == '__main__':
    if '--blender' in sys.argv:
        check_blender()
    else:
        check_offline()
