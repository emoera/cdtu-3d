"""Y03 auditorium measurements. Run with NumPy, or check the three LODs with
blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_auditorium.py -- --mesh
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src')]
from register_yibin_lake import Camera, CONTROLS, CX, HORIZON, fit, rms
from yibin_auditorium import profile
from yibin_lake_section import SILL

# 027, four corners of the front rail. Exclude the partly occluded ends
# when comparing the topmost visible edge in each column.
U = np.array([652, 889, 954, 1112])
V = np.array([196, 193, 165, 164])
COLS = np.arange(660, 1101, 5)
POSTS = np.array([632, 679, 738, 797, 855, 915, 974, 1033, 1093, 1105])
SCREEN_T = -10.63  # 005, from the glass line to the screen.
# Corresponding mullions, near glass top and base, far glass top, high rail.
OBLIQUE = (
    ('012', [270, 302, 346, 395, 451, 516, 590, 677, 780, 803],
     (815, 159, 431), (262, 347), [(729, 174), (1004, 78)]),
    ('028', [773, 857, 950, 1032, 1104, 1168, 1225, 1277, 1324, 1333],
     (757, 278, 491), (1333, 409), [(1088, 332), (1225, 365)]),
)


def oblique(label, posts, near, far, rail):
    """Recover each level camera from the curtain wall alone."""
    x = fit(CONTROLS, 930).right(POSTS, 0)
    q = np.array(posts)-CX
    # q = (a*x+b)/(c*x+1) on the glazing plane. The measured vertical
    # scale resolves the focal length and yaw, which are otherwise coupled.
    a, b, c = np.linalg.lstsq(np.column_stack((x, np.ones_like(x), -x*q)), q, rcond=None)[0]
    un, top, base = near
    uf, other = far
    xn = (un-CX-b)/(a-c*(un-CX))
    cosine = a*10.36/((1+c*xn)*(base-top))
    yaw = np.sign(c)*np.arccos(cosine)
    focal = a*np.tan(yaw)/c
    depth, offset = focal*cosine/a, b*cosine/a
    eye = Camera(-cosine*offset-np.sin(yaw)*depth, cosine*depth-np.sin(yaw)*offset,
                 yaw, focal)
    scale = eye.scale(eye.right(np.array([un, uf]), 0), 0)
    z = 16.58-(other-top)/(scale[0]-scale[1])
    horizon = top+scale[0]*(16.58-z)
    u, v = np.array(rail).T
    rx = eye.right(u, SCREEN_T)
    rz = z+(horizon-v)/eye.scale(rx, SCREEN_T)
    print(label, f'f={focal:.0f} px, post RMS={rms(eye.project(x, 0)-posts):.2f} px,',
          'rail x,z (m)', np.column_stack((rx, rz)).round(2))


def roof_edges(obj, offset):
    mesh = obj.data
    assert not mesh.validate() and mesh.uv_layers.active
    xyz = np.empty(3*len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get('co', xyz)
    xyz = xyz.reshape(-1, 3)
    xyz[:, 2] += offset
    edges = np.empty(2*len(mesh.edges), dtype=np.int32)
    mesh.edges.foreach_get('vertices', edges)
    pairs = edges.reshape(-1, 2)
    return xyz[pairs[xyz[pairs, 2].max(axis=1) > 14]].astype(float)


def check_profile(edges, w, d, h):
    x, y, z = np.moveaxis(edges, 2, 0)
    t = -d/2-y
    front, _, line = profile(w, d)
    assert abs(z.max()-(h+SILL+line[-1][1])) < .001
    # Both sets of rounded inputs come from yibin_lake_camera.camera.
    for focal, right, out, aim in ((930, 4.10, 94.26, -.08), (770, 2.70, 77.89, -.10)):
        eye = Camera(right, out, np.arctan((aim-right)/out), focal)
        u = eye.project(x, t)
        v = HORIZON-eye.scale(x, t)*(z-1.28)
        rows = []
        for col in COLS:
            take = (u[:, 0]-col)*(u[:, 1]-col) < 0
            p, q = u[take].T
            a, b = v[take].T
            rows.append(np.min(a+(b-a)*(col-p)/(q-p)))
        error = rows-np.interp(COLS, U, V)
        dx = eye.project(np.array(line)[:, 0], -d/2-front)-U
        print(f'f={focal} px, horizontal RMS={rms(dx):.2f}, vertical RMS={rms(error):.2f}, '
              f'max |vertical|={np.abs(error).max():.2f} px')
        assert rms(dx) < 5 and rms(error) < (1.5 if focal == 930 else 4)


def check_mesh():
    import bpy
    import campuskit
    import verify_yibin_facades
    import yibin_facades
    import yibin_roofs

    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    item = next(s for s in plan['buildings'] if s['kind'] == 'activity')
    campuskit.base_palette()
    for lod in range(3):
        group = bpy.data.collections.new('Y03 roof test')
        kit = campuskit.Kit('Y03', group, lod=lod)
        yibin_facades.build(kit, 'activity', *item['size'], item['floors'])
        obj = kit.flush()
        probes = verify_yibin_facades.check_geometry(obj, item, lod)
        print('LOD', lod, 'room probes', probes)
        edges = [roof_edges(obj, 0)]
        yibin_roofs.build({'buildings': [item]}, group, lod)
        for detail in group.objects:
            if detail == obj:
                continue
            assert abs(detail.location.z-.134-item['size'][2]-SILL) < .001
            edges.append(roof_edges(detail, detail.location.z-.134))
        assert len(edges) == (1 if lod == 2 else 2)
        check_profile(np.concatenate(edges), *item['size'])
        for obj in list(group.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.collections.remove(group)


if __name__ == '__main__':
    lake = fit(CONTROLS, 930)
    print('027 rail x,z (m)', np.column_stack((lake.right(U, SCREEN_T),
                                              1.28+lake.above_eye(U, V, SCREEN_T))).round(2))
    for record in OBLIQUE:
        oblique(*record)
    if '--mesh' in sys.argv:
        check_mesh()
