"""Probe the assembled training wings at all three detail levels.

    blender -b -t 1 --python-exit-code 1 -P tools/verify_yibin_training.py

Only the three temporary meshes created here are removed. No saved scene
or source drawing is needed. Coordinates below are in the common plan frame.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import yibin_training
import yibin_training_fitout as finish
from yibin_training_site import WINGS

WINDOWS = json.loads((ROOT / 'data/yibin/survey/training.json').read_text(encoding='utf-8'))['windows']
NORMAL = {'E': (1, 0, 0), 'W': (-1, 0, 0), 'N': (0, 1, 0), 'S': (0, -1, 0)}
PLANES = {'S06_E': 133., 'S06_W': 95., 'S06_N': 72.1, 'S06_S': -1.5,
          'S07_W': 25., 'S07_N': 19.4, 'S07_S': -4.6}


def check(lod):
    vertices, faces, materials = [], [], []
    for zone in ('S06', 'S07', 'S07C'):
        x, y = WINGS[zone][:2]
        b = campuskit.Kit(zone, lod=lod, uv=lod < 2)
        yibin_training.build(b, zone)
        finish.build(b, zone)
        obj = b.flush()
        mesh = obj.data
        assert not mesh.validate(verbose=True)
        assert not b.uv or mesh.uv_layers.active
        assert min(p.area for p in mesh.polygons) > 1e-6
        base = len(vertices)
        vertices.extend((v.co.x+x, v.co.y+y, v.co.z) for v in mesh.vertices)
        names = [m.name for m in mesh.materials]
        for p in mesh.polygons:
            faces.append(tuple(i+base for i in p.vertices))
            materials.append(names[p.material_index])
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    tree = BVHTree.FromPolygons(vertices, faces)

    def ray(origin, delta, length):
        p, n, i, _ = tree.ray_cast(origin, delta, length)
        return p, n, None if i is None else materials[i]

    def level(x, y, start, height, material):
        p, _, m = ray((x, y, start), (0, 0, -1), 40.)
        assert p and abs(p.z-height) < .015 and m == material, (lod, x, y, start, p, m)

    def clear(origin, direction, length):
        p, _, m = ray(origin, direction, length)
        assert p is None, (lod, origin, direction, p, m)

    # Both edges of every scheduled opening must be unobstructed with glass
    # facing out. A plain box behind a pane also fails the inward depth test.
    count = shaded = 0
    for k, schedule in enumerate(WINDOWS):
        for key, windows in schedule.items():
            side = key[-1]
            normal = Vector(NORMAL[side])
            plane = PLANES[key]
            z = yibin_training.LEVELS[k]+2.04
            expected = {
                'S06_N': 71.55, 'S06_E': 132.35, 'S06_W': 96.2, 'S07_W': 26.05,
                'S06_S': -.25 if not k else -.75, 'S07_N': 18.75,
                'S07_S': -3.2 if not k else -.75,
            }[key]
            for u, width, blind in windows:
                height = (4.3, 2.7, 2.7, 2.7, 3.3)[k]
                if not k and width == .6:
                    height = 2.5
                if not k and key == 'S06_W' and u == 54.713:
                    height = 2.7
                for sign in (-1, 1):
                    a = u+sign*width*.43
                    eye = (a, plane, z) if side in 'NS' else (plane, a, z)
                    p, n, index, _ = tree.ray_cast(eye, -normal, 5.)
                    mat = materials[index] if index is not None else None
                    assert mat and mat.startswith('glass_room') and n.dot(normal) > .999, (
                        lod, key, u, eye, mat, p, n)
                    corners = [vertices[i] for i in faces[index]]
                    along = [pt[0 if side in 'NS' else 1] for pt in corners]
                    heights = [pt[2] for pt in corners]
                    assert abs(max(along)-min(along)-width) < .001, (key, u, width)
                    assert abs(max(heights)-min(heights)-height) < .001, (key, u, height)
                    assert abs(p.y-expected if side in 'NS' else p.x-expected) < .004, (key, p)
                    clear(p-normal*.005, -normal, .13)
                    if blind and lod < 2:
                        origin = p-normal*.005
                        origin.z = max(heights)-.086
                        _, _, fabric = ray(origin, -normal, .19)
                        assert fabric in ('training_pvc', 'training_shade', 'steel'), (key, u, fabric)
                count += 1
                shaded += blind
    assert (count, shaded) == (328, 273), (count, shaded)

    # S06 has two separate light wells, only the longer southern one covered.
    level(113.5, 43., 28., 5.9, 'training_deck')
    level(114.7, 49., 28., 10.2, 'concrete')
    p, n, m = ray((112.3, 20.9, 28.), (0, 0, -1), 6.)
    assert m == 'glass_room3' and n.z > .96 and p.z > 23.8, (m, n, p)
    clear((112.3, 20.9, 23.), (0, 0, -1), 22.5)
    level(130.4, 44.7, 28., 14.5, 'training_deck')
    level(114.1, 35., 28., 23.4, 'cdtuf_roof')
    level(55., 8., 28., 23.4, 'cdtuf_roof')
    level(19.5, 7., 28., 5.9, 'paving')
    level(15.8, 8., 28., 3.8, 'paving')
    level(15.8, 2.8, 28., 1.7, 'paving')

    # The roof walk, double-height hall, entrance and two party lines.
    level(88.5, 6.25, 28., 18.8, 'training_deck')
    level(88.5, 6.25, 18.4, 10.2, 'concrete')
    clear((88.5, -2., 1.65), (0, 1, 0), 11.)
    for z in (1.5, 7.5):
        clear((79., 7.75, z), (1, 0, 0), 19.)
    for x in (80.54, 80.56, 96.59, 96.61):
        level(x, 7.75, 1.6, 0., 'concrete')
    plies={mat:BVHTree.FromPolygons(vertices,[face for face,tag in zip(faces,materials)
                                               if mat==tag]) for mat,_ in finish.LAYERS} if lod<2 else {}
    # Every Y48 hatch is visible on the floor, at the same elevation as
    # the clear aisle. Sample layer thicknesses from within the previous ply.
    area=0.
    for a,b,spans in finish.COATS:
        for c,d in spans:
            area+=(b-a)*(d-c)
            x,y=(a+b)/2,(c+d)/2
            level(x,y,1.,0.,'training_epoxy')
            if lod<2:
                z=0.
                for mat,thickness in reversed(finish.LAYERS):
                    p,_,_,_=plies[mat].ray_cast((x,y,z-thickness/2),(0,0,1),thickness)
                    assert p and abs(p.z-z)<.00001,(mat,z,p)
                    z-=thickness
    assert abs(area-913.247)<.07,area
    for x in (107.65,121.):
        level(x,35.,1.62,0.,'concrete')
        clear((x,15.,1.65),(0,1,0),30.)
    for x,y in [(91.85,47.2),(29.3,22.3)]:
        level(x,y,7.,5.58,'cdtuf_roof')
        clear((x,y,1.65),(0,0,1),3.5)
    print('training', lod, len(faces), 'faces,', count, 'windows,', shaded,
          'shaded openings and open courts checked')


if __name__ == '__main__':
    for detail in (2, 1, 0):
        check(detail)
