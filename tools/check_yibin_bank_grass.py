"""Check the planted south return with Blender Python. No saved scene needed."""
from collections import Counter
import json
from math import degrees
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from campuskit import Kit, material
from yibin_bank_grass import BLADES, SOIL, STEPS
from yibin_environment import _surface
from yibin_life import _wateredge


def retaining_wall(plan, lod):
    material('sandstone', '#a69b80', .86)
    surface = next(item for item in plan['surfaces'] if item['mat']=='sandstone')
    wall = _surface(plan, surface, bpy.context.scene.collection, lod).data
    return BVHTree.FromPolygons([v.co for v in wall.vertices],
                                [tuple(f.vertices) for f in wall.loop_triangles], all_triangles=True)


def check(plan, lod):
    counts = Counter()
    turns, tips = [], []
    lawn = next(s for s in plan['surfaces'] if s['mat']=='grass' and s['z']==0)
    ground = BVHTree.FromPolygons([(*p, 0.) for p in lawn['v']], lawn['f'])

    planting = Kit(lod=lod, uv=False)

    class Local(Kit):
        def mesh(self, vertices, faces, mat):
            if mat == SOIL:
                self.bed = BVHTree.FromPolygons(vertices, faces)
                counts['soil'] += len(faces)
                assert min(z for x,y,z in vertices) < 0 < max(z for x,y,z in vertices) < .046
                for face in faces:
                    a,b,c,d = (Vector(vertices[i]) for i in face)
                    assert (b-a).cross(c-a).z > 0 and (c-a).cross(d-a).z > 0
            elif mat in BLADES.values():
                young = len(vertices) == 7
                size = 7 if young else 3*STEPS[lod]+1
                assert len(vertices) % size == 0
                for i in range(0, len(vertices), size):
                    counts['shoots' if young else 'sedges'] += 1
                    ps = [Vector(v) for v in vertices[i:i+size]]
                    for x,y,z in ps[:2 if young else 3]:
                        assert -.02 < z < 0 and ground.ray_cast((x,y,.1), (0,0,-1))[0]
                    tips.append(ps[-1])
                    if not young:
                        for side in (0,2):
                            edge = ps[side:-1:3]+[ps[-1]]
                            turns.append(degrees((edge[-2]-edge[-3]).angle(edge[-1]-edge[-2])))
            else:
                return
            planting.mesh(vertices, faces, mat)

    bank = Local(lod=lod)
    _wateredge(bank, plan)
    if lod == 2:
        assert not planting.f
        print('Web has no extra bank planting')
        return
    assert all(counts[k] > 0 for k in ('sedges', 'shoots', 'soil'))
    for x,y,z in tips:
        fill = bank.bed.ray_cast((x,y,1.), (0,0,-1))[0]
        assert z > 0 and (not fill or z > fill.z), ('buried tip', x,y,z)
    assert max(turns) < 25
    hull = BVHTree.FromPolygons(planting.v, planting.f)
    assert not hull.overlap(retaining_wall(plan, lod))
    mesh = planting.flush().data
    assert not mesh.validate() and min(f.area for f in mesh.polygons) > 1e-9
    # The soil and each leaf are disks. Splitting a leaf along the rib
    # adds a second disk even when the disconnected edges still coincide.
    assert len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons) == len(tips)+1
    print('LOD', lod, dict(counts), 'triangles', len(mesh.loop_triangles),
          'tip turns (p95, max)', np.percentile(turns, [95,100]).round(2), 'wall clear')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf8'))
    for lod in (0,1,2):
        check(plan, lod)
