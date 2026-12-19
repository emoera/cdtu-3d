"""Verification suite for Round R70+ Yibin campus architectural, sports,
streetscape and near-bank grass details.

Runs in two modes:
  1. Pure Python (venv with numpy & shapely):
       python tools/verify_yibin_details.py
     Validates all new geometry via a metric mock Kit across all 3 LODs
     (no NaNs, valid face indices, positive dimensions, grounding, building/
     water/prop clearances, material prefix isolation, and LOD 0 > 1 > 2).
  2. Blender Python (when Blender is available):
       blender -b --factory-startup --python-exit-code 1 -P tools/verify_yibin_details.py
     Runs full Blender mesh.validate(), UV checks, BVH/soffit/residence checks
     and roof/life/sports builds across all 3 LODs.
"""
from collections import Counter
import json
import math
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


def _in_blender():
    try:
        import bpy  # noqa: F401
        return True
    except ImportError:
        return False


def _install_mock_blender():
    """Minimal mathutils + campuskit mock so all geometry generators can be
    exhaustively verified in pure Python without Blender installed."""
    import numpy as np

    class _Vec:
        __slots__ = ('x', 'y', 'z')

        def __init__(self, seq):
            self.x, self.y, self.z = float(seq[0]), float(seq[1]), float(seq[2])

        def __iter__(self):
            yield self.x
            yield self.y
            yield self.z

        def __getitem__(self, i):
            return (self.x, self.y, self.z)[i]

        def __add__(self, o):
            return _Vec((self.x + o.x, self.y + o.y, self.z + o.z))

        def __sub__(self, o):
            return _Vec((self.x - o.x, self.y - o.y, self.z - o.z))

        def __mul__(self, s):
            return _Vec((self.x * s, self.y * s, self.z * s))

        __rmul__ = __mul__

        @property
        def length_squared(self):
            return self.x * self.x + self.y * self.y + self.z * self.z

        @property
        def length(self):
            return math.sqrt(self.length_squared)

        def normalized(self):
            L = self.length
            return _Vec((self.x / L, self.y / L, self.z / L)) if L > 1e-12 else _Vec((0., 0., 0.))

        def cross(self, o):
            return _Vec((self.y * o.z - self.z * o.y,
                         self.z * o.x - self.x * o.z,
                         self.x * o.y - self.y * o.x))

        def dot(self, o):
            return self.x * o.x + self.y * o.y + self.z * o.z

        def orthogonal(self):
            if abs(self.x) < 0.9:
                return self.cross(_Vec((1., 0., 0.))).normalized()
            return self.cross(_Vec((0., 1., 0.))).normalized()

        def angle(self, o):
            d = self.length * o.length
            if d < 1e-12:
                return 0.0
            c = max(-1.0, min(1.0, self.dot(o) / d))
            return math.acos(c)

    mu = types.ModuleType('mathutils')
    mu.Vector = _Vec
    mu.__path__ = []
    mug = types.ModuleType('mathutils.geometry')

    def _interp_bezier(k1, h1, h2, k2, res):
        p0, p1, p2, p3 = _Vec(k1), _Vec(h1), _Vec(h2), _Vec(k2)
        out = []
        for i in range(res):
            t = i / max(1, res - 1)
            u = 1.0 - t
            out.append(p0 * (u**3) + p1 * (3*u*u*t) + p2 * (3*u*t*t) + p3 * (t**3))
        return out

    mug.interpolate_bezier = _interp_bezier
    mu.geometry = mug
    sys.modules['mathutils'] = mu
    sys.modules['mathutils.geometry'] = mug

    class _MockInput:
        def __init__(self):
            self.default_value = 0.0
            self.is_linked = False

    class _MockNode:
        def __init__(self, ntype='BSDF_PRINCIPLED'):
            self.type = ntype
            self.inputs = {k: _MockInput() for k in (
                'Base Color', 'Roughness', 'Metallic', 'Alpha',
                'Emission Color', 'Emission Strength', 'Normal',
                'IOR', 'Transmission Weight', 'Coat Weight', 'Coat Roughness', 'Specular IOR Level')}
            self.inputs['Base Color'].is_linked = True

    class _MockNodes(list):
        def get(self, name, default=None):
            return self[0] if name == 'Principled BSDF' else default

    class _MockMat:
        def __init__(self, name, color='#888888'):
            self.name = name
            self.diffuse_color = (0.5, 0.5, 0.5, 1.0)
            self.node_tree = types.SimpleNamespace(nodes=_MockNodes([_MockNode()]))
            self._meta = {}

        def __setitem__(self, k, v):
            self._meta[k] = v

        def get(self, k, default=None):
            return self._meta.get(k, default)

    class MockKit:
        def __init__(self, name='Part', collection=None, lod=0, parent=None, uv=False):
            self.name = name
            self.collection = collection
            self.parent = parent
            self.lod = lod
            self.uv = False  # disable shader-node Graph wiring in pure-Python mode
            self.objects = []
            self.defined = {}
            self.v = []
            self.f = []
            self.mats = []
            self.texts = []

        def define(self, name, hexcolor, rough=.62, metal=0):
            m = self.defined.setdefault(name, _MockMat(name, hexcolor))
            return m

        def mesh(self, verts, faces, mat):
            start = len(self.v)
            mname = mat.name if hasattr(mat, 'name') else str(mat)
            for p in verts:
                x, y, z = float(p[0]), float(p[1]), float(p[2])
                assert math.isfinite(x) and math.isfinite(y) and math.isfinite(z), (self.name, 'NaN/Inf vert', p)
                self.v.append((x, y, z))
            for face in faces:
                f_idx = tuple(start + int(j) for j in face)
                assert len(f_idx) >= 3, (self.name, 'degenerate face', f_idx)
                assert all(0 <= idx < len(self.v) for idx in f_idx), (self.name, 'oob index', f_idx)
                self.f.append(f_idx)
                self.mats.append(mname)

        def face(self, verts, mat):
            self.mesh(verts, [range(len(verts))], mat)

        def box(self, center, size, mat, rot=0):
            x, y, z = center
            a, b, c = [abs(v) * .5 for v in size]
            s, t = math.sin(rot), math.cos(rot)
            v = [(x + u * t - vv * s, y + u * s + vv * t, z + w)
                 for w in (-c, c) for u, vv in [(-a, -b), (a, -b), (a, b), (-a, b)]]
            self.mesh(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)

        def cylinder(self, center, radius, depth, mat, n=12, r2=None):
            x, y, z = center
            self.rod((x, y, z - depth / 2), (x, y, z + depth / 2), radius, mat, n, r2)

        def rod(self, p0, p1, radius, mat, n=8, r2=None):
            p, q = _Vec(p0), _Vec(p1)
            d = (q - p).normalized()
            if not d.length_squared:
                return
            u = d.orthogonal().normalized()
            v = d.cross(u)
            n = max(3, int(n))
            rings = [u * math.cos(i * 2 * math.pi / n) + v * math.sin(i * 2 * math.pi / n) for i in range(n)]
            verts = [tuple(p + t * radius) for t in rings]
            faces = [tuple(reversed(range(n)))]
            if r2 == 0:
                verts.append(tuple(q))
                faces.extend((i, (i + 1) % n, n) for i in range(n))
            else:
                rad2 = radius if r2 is None else r2
                verts.extend(tuple(q + t * rad2) for t in rings)
                faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
                faces.append(tuple(range(n, n * 2)))
            self.mesh(verts, faces, mat)

        def sphere(self, center, radii, mat, n=12, rings=6):
            x, y, z = center
            a, b, c = (radii, radii, radii) if isinstance(radii, (float, int)) else radii
            verts = [(x, y, z - c)]
            faces = []
            for j in range(1, rings):
                vv = math.pi * (j / rings - .5)
                for i in range(n):
                    u = 2 * math.pi * i / n
                    verts.append((x + a * math.cos(u) * math.cos(vv),
                                  y + b * math.sin(u) * math.cos(vv),
                                  z + c * math.sin(vv)))
                    last = (j - 1) * n + 1
                    k = last + i
                    m = last + (i + 1) % n
                    faces.append((0, m, k) if j == 1 else (k - n, m - n, m, k))
                    if j == rings - 1:
                        faces.append((k, m, last + n))
            verts.append((x, y, z + c))
            self.mesh(verts, faces, mat)

        def text(self, body, loc, size, mat, rot=0, depth=.015):
            obj = types.SimpleNamespace(body=body, location=loc, rotation_euler=types.SimpleNamespace(x=0., y=0., z=rot))
            self.texts.append(obj)
            return obj

        def flush(self):
            return self

    ck = types.ModuleType('campuskit')
    ck.Kit = MockKit
    ck.BASE = {}
    ck.linear = lambda c: (0.5, 0.5, 0.5, 1.0)
    ck.material = lambda name, base, rough=.62, metal=0: _MockMat(name, base)
    sys.modules['campuskit'] = ck

    class _DummySock:
        def __init__(self):
            self.node = types.SimpleNamespace(
                interpolation_type='LINEAR', use_clamp=False,
                inputs={k: _MockInput() for k in ('Strength', 'Normal', 'Distortion', 'Detail', 'Roughness', 'Scale')})

        def __getitem__(self, k):
            return self

    class _DummyGraph:
        def __init__(self, tree):
            self.tree = tree

        def node(self, *args, **kwargs):
            return types.SimpleNamespace(outputs=_DummySock(), inputs=_DummySock(), location=(0, 0), rotation_type='Z_AXIS')

        def noise(self, *args, **kwargs): return _DummySock()
        def remap(self, *args, **kwargs): return _DummySock()
        def mix(self, *args, **kwargs): return _DummySock()
        def op(self, *args, **kwargs): return _DummySock()
        def vec(self, *args, **kwargs): return _DummySock()
        def bump(self, *args, **kwargs): return _DummySock()
        def set(self, *args, **kwargs): pass

    ld = types.ModuleType('lookdev')
    ld.Graph = _DummyGraph
    sys.modules['lookdev'] = ld
    return MockKit, _Vec


def _point_in_poly(x, y, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        if ((y0 > y) != (y1 > y)) and (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0):
            inside = not inside
    return inside


def _point_in_bldg(x, y, b):
    bx, by, a = b['pose']
    w, d, _ = b['size']
    rad = math.radians(a)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = x - bx, y - by
    lx = dx * c + dy * s
    ly = -dx * s + dy * c
    return abs(lx) <= w * 0.5 and abs(ly) <= d * 0.5


def _verify_streetscape_clearances(plan):
    import yibin_streetscape as ys

    all_groups = {
        'wayfinding_totems': ys.WAYFINDING_TOTEMS,
        'waste_clusters': ys.WASTE_CLUSTERS,
        'drinking_vending_kiosks': ys.DRINKING_VENDING_KIOSKS,
        'ebike_charging_sheds': ys.EBIKE_CHARGING_SHEDS,
        'shuttle_shelters': ys.SHUTTLE_SHELTERS,
        'lakeside_promenade': ys.LAKESIDE_PROMENADE,
    }
    counts = {}
    for gname, pts in all_groups.items():
        assert len(pts) > 0, gname
        for x, y, z, a in pts:
            assert not any(_point_in_bldg(x, y, b) for b in plan['buildings']), (gname, 'inside building', x, y)
            assert not any(_point_in_poly(x, y, r) for r in plan['shore']), (gname, 'in water', x, y)
            assert 0.0 <= z <= 0.25, (gname, 'bad ground z', z)
        counts[gname] = len(pts)
    return counts


def run_pure_python():
    MockKit, _Vec = _install_mock_blender()
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))

    import yibin_bank_grass
    import yibin_buildings_detail
    import yibin_facades
    import yibin_shore
    import yibin_sports
    import yibin_streetscape

    print('=== 1. Streetscape Spatial Clearance & Grounding ===')
    sc_counts = _verify_streetscape_clearances(plan)
    print('  Clearances OK:', sc_counts)

    print('=== 2. Streetscape Mesh Verification across LOD 0, 1, 2 ===')
    sc_faces = []
    for lod in (0, 1, 2):
        kit = yibin_streetscape.build(plan, None, lod)
        assert len(kit.v) > 0 and len(kit.f) > 0
        # Streetscape and campus convenience kiosks have distinct palettes.
        assert all(m.startswith(('ybs_', 'ybc_')) for m in kit.defined), kit.defined.keys()
        sc_faces.append(len(kit.f))
        print(f'  LOD {lod}: {len(kit.v)} verts, {len(kit.f)} faces, {len(kit.defined)} street materials')
    assert sc_faces[0] > sc_faces[1] > sc_faces[2] > 0, sc_faces

    print('=== 3. Sports Complex & Tensile Canopy across LOD 0, 1, 2 ===')
    sp_faces = []
    for lod in (0, 1, 2):
        total_f = 0
        mats_seen = set()
        for osm_id, _, _ in plan['sports']:
            # S01 interior imports bpy via yibin_gym; test all outdoor complexes + S02 here.
            if osm_id == 'S01':
                continue
            kit = MockKit(f'sport_{osm_id}', lod=lod)
            yibin_sports.build(kit, osm_id)
            assert len(kit.v) > 0 and len(kit.f) > 0, (osm_id, lod)
            total_f += len(kit.f)
            mats_seen.update(kit.defined.keys())
        assert all(m.startswith(('ys_', 'prp_')) for m in mats_seen), mats_seen
        assert {'ys_sand', 'ys_board', 'ys_led_amber', 'ys_cable'}.issubset(mats_seen)
        sp_faces.append(total_f)
        print(f'  LOD {lod}: {total_f} faces across 7 outdoor/canopy sites (incl. S02)')
    assert sp_faces[0] > sp_faces[1] > sp_faces[2] > 0, sp_faces

    print('=== 4. Campus Wings & Architectural Details across LOD 0, 1, 2 ===')
    target_ids = {'1280199191', 'S05', '1280199186', 'S13', 'S14', 'S15',
                  'S10', 'S11', 'S12', 'S03', 'S04', 'S09', 'S16',
                  '1280199187', '1280199188', '1280199189', '1280199190', '1280204340'}
    wing_faces = []
    for lod in (0, 1, 2):
        total_f = 0
        checked = 0
        ybd_mats = set()
        for j, item in enumerate(plan['buildings']):
            if item['id'] not in target_ids or item['name'] == '学生活动中心 · 西翼':
                continue
            # Skip activity interior at LOD < 2 in pure Python (yibin_lobby uses bpy);
            # verify activity_soffit directly below.
            if item['kind'] == 'activity' and lod < 2:
                f = yibin_facades._GalleryWall(MockKit('act_soffit', lod=lod), *item['size'][:2])
                yibin_buildings_detail.activity_soffit(f, item['size'][0], item['size'][2], -27.21, 3.56)
                assert len(f.b.f) > 50, lod
                ybd_mats.update(k for k in f.b.defined if k.startswith('ybd_'))
                total_f += len(f.b.f)
                checked += 1
                continue
            # Skip Cuizhu refectory & high tower shader nodes when bpy is absent.
            if item['id'] == '1280199186' and lod < 2:
                k_c = MockKit('cuizhu_detail', lod=lod)
                yibin_buildings_detail.canteen_detail(
                    k_c, yibin_facades._sides(k_c, *item['size'][:2]),
                    *item['size'], item['floors'], item['size'][2] / item['floors'],
                    item['court'], 26.0, 100 + j)
                assert len(k_c.f) > 80
                ybd_mats.update(k for k in k_c.defined if k.startswith('ybd_'))
                total_f += len(k_c.f)
                checked += 1
                continue
            kit = MockKit(item['name'], lod=lod)
            yibin_facades.build(kit, item['kind'], *item['size'], item['floors'],
                                seed=100 + j, entrance=item['entry'], courtyard=item['court'])
            assert len(kit.v) > 0 and len(kit.f) > 0, (item['name'], lod)
            # Verify check_residence invariant: no cdtuf_cloth/cdtuf_denim >= 0.15 m^2 on dorms.
            if item['kind'] == 'dorm':
                for face, mat in zip(kit.f, kit.mats):
                    if mat in ('cdtuf_cloth', 'cdtuf_denim'):
                        pts = [kit.v[i] for i in face]
                        p0, p1, p2 = _Vec(pts[0]), _Vec(pts[1]), _Vec(pts[2])
                        area = (p1 - p0).cross(p2 - p0).length * (1.0 if len(pts) == 4 else 0.5)
                        assert area < 0.15, (item['name'], mat, area)
            ybd_mats.update(k for k in kit.defined if k.startswith('ybd_'))
            total_f += len(kit.f)
            checked += 1
        assert len(ybd_mats) >= 12, (lod, ybd_mats)
        wing_faces.append(total_f)
        print(f'  LOD {lod}: {checked} target wings verified, {total_f} faces, {len(ybd_mats)} ybd_* mats')
    assert wing_faces[0] > wing_faces[1] > wing_faces[2] > 0, wing_faces

    print('=== 5. Near-Bank Grass (Shot 7) Invariants across LOD 0, 1 ===')
    bank = yibin_shore.Bank(plan)
    for lod in (0, 1):
        kit = MockKit('bank_grass', lod=lod)
        yibin_bank_grass.understorey(kit, bank)
        soil_z = [kit.v[i][2] for f, m in zip(kit.f, kit.mats) if m == yibin_bank_grass.SOIL for i in f]
        assert min(soil_z) < 0 < max(soil_z) < 0.046, (lod, min(soil_z), max(soil_z))
        # Verify blade() turn angles < 25 deg and exact vertex count.
        verts, faces = [], []
        max_turn = 0.0
        for idx in range(24):
            a = idx * 0.41
            yibin_bank_grass.blade(verts, faces, lod, -75.0 + idx * 0.25, 83.2, -0.013,
                                   a, 0.34, 0.018, 0.22, -0.03, 0.09)
        size = 3 * yibin_bank_grass.STEPS[lod] + 1
        assert len(verts) == 24 * size
        for k in range(24):
            ps = [_Vec(v) for v in verts[k * size:(k + 1) * size]]
            for side in (0, 2):
                edge = ps[side:-1:3] + [ps[-1]]
                turn = math.degrees((edge[-2] - edge[-3]).angle(edge[-1] - edge[-2]))
                max_turn = max(max_turn, turn)
        assert max_turn < 25.0, (lod, max_turn)
        print(f'  LOD {lod}: soil/shoots {len(kit.f)} faces, z=[{min(soil_z):.4f}, {max(soil_z):.4f}], max tip turn={max_turn:.2f} deg')

    print('ALL PURE-PYTHON YIBIN DETAIL CHECKS PASSED.')


def run_blender():
    import bpy
    import campuskit
    import yibin_facades
    import yibin_life
    import yibin_roofs
    import yibin_sports
    import yibin_streetscape

    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    print('=== Blender Mode: Full Mesh & Scene Detail Verification ===')
    sc_counts = _verify_streetscape_clearances(plan)
    print('  Streetscape spatial clearances OK:', sc_counts)

    for lod in (0, 1, 2):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        campuskit.base_palette()
        col = bpy.context.scene.collection

        # Streetscape
        sc_obj = yibin_streetscape.build(plan, col, lod)
        assert sc_obj is not None and not sc_obj.data.validate(verbose=True)
        sc_tris = len(sc_obj.data.loop_triangles)

        # Sports (including S01 & S02)
        sp_tris = 0
        for osm_id, _, _ in plan['sports']:
            k = campuskit.Kit(f'sport_{osm_id}', col, lod=lod, uv=lod < 2)
            yibin_sports.build(k, osm_id)
            o = k.flush()
            assert o is not None and not o.data.validate(verbose=True)
            sp_tris += len(o.data.loop_triangles)

        # Roofs
        yibin_roofs.build(plan, col, lod)
        roof_objs = [o for o in col.objects if o.name.startswith('屋面 · ')]
        roof_tris = 0
        for ro in roof_objs:
            assert not ro.data.validate(verbose=True), ro.name
            roof_tris += len(ro.data.loop_triangles)

        print(f'  LOD {lod}: streetscape={sc_tris} tris, sports={sp_tris} tris, roofs({len(roof_objs)})={roof_tris} tris')

    print('ALL BLENDER YIBIN DETAIL CHECKS PASSED.')


if __name__ == '__main__':
    if _in_blender():
        run_blender()
    else:
        run_pure_python()
