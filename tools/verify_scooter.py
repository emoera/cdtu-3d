"""Check the seated pose, clearances, rolling parts and both geometry budgets.

blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/verify_scooter.py
"""
from math import hypot, radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import campuskit
import mobility_scooter as scooter


class Probe(campuskit.Kit):
    """Keep part boundaries while testing the same batched geometry as the film."""

    def __init__(self, name, lod):
        super().__init__(name, lod=lod, uv=False)
        self.parts = []

    def mesh(self, verts, faces, mat):
        self.parts.append((slice(len(self.v), len(self.v)+len(verts)), faces))
        super().mesh(verts, faces, mat)

    def contacts(self):
        centres, trees = [], []
        for span, faces in self.parts:
            pts = self.v[span]
            centres.append(Vector(tuple(.5*(min(a)+max(a)) for a in zip(*pts))))
            # Signed volume per closed part catches an inside-out fender
            # even when its neighbours make the whole assembly positive.
            local = [Vector(p)-centres[-1] for p in pts]
            volume6 = sum(local[f[0]].dot(local[j].cross(local[k])) for f in faces
                          for j, k in zip(f[1:], f[2:]))
            assert volume6 > 0., (self.name, 'inverted winding', centres[-1])
            trees.append(BVHTree.FromPolygons(pts, faces, epsilon=1e-6))
        # A connected chain of contacts must reach each part of this mesh,
        # including the indicators, footboard, gloves, luggage and helmet visor.
        pending = set(range(1, len(trees)))
        queue = [0]
        while queue:
            source = trees[queue.pop()]
            found = {j for j in pending if source.overlap(trees[j])}
            pending -= found
            queue.extend(found)
        assert not pending, (self.name, 'detached parts', [centres[i] for i in pending])

        def part(x, y, z):
            point = Vector((x, y, z))
            i = min(range(len(centres)), key=lambda j: (centres[j]-point).length)
            assert (centres[i]-point).length < .02, (self.name, point, centres[i])
            return trees[i]

        if self.name == 'body':
            deck = part(0, -.069, .207)
            saddle = part(0, .389, .71)
            assert saddle.overlap(part(0, .208, .839)), 'seat contact'
            for s in (-1, 1):
                assert deck.overlap(part(s*.128, -.093, .271)), ('sole contact', s)
                grip = part(s*.269, -.386, 1.018)
                assert grip.overlap(part(s*.268, -.365, 1.026)), ('glove contact', s)

    def checked(self):
        self.contacts()
        mesh = self.flush().data
        assert not mesh.validate(), self.name
        assert any(f.use_smooth for f in mesh.polygons), self.name
        mesh.calc_loop_triangles()
        assert min(f.area for f in mesh.loop_triangles) > 1.e-10, self.name
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), self.name
        bm.free()
        return mesh


def rolling(body, tree, wheel, y, turns):
    """At each steering angle only the axle is allowed to meet the hub."""
    origin = Vector((0, y, scooter.RADIUS))
    verts = [v.co for v in wheel.vertices]
    faces = [tuple(f.vertices) for f in wheel.polygons]
    assert abs(max(hypot(v.y, v.z) for v in verts) - scooter.RADIUS) < 1.e-6
    assert abs(min(v.z for v in verts) + scooter.RADIUS) < 1.e-6
    for turn in turns:
        for roll in (0, 13, 45, 71):
            rot = Matrix.Rotation(radians(turn), 3, 'Z') @ Matrix.Rotation(radians(roll), 3, 'X')
            pose = [origin + rot @ p for p in verts]
            assert -1.e-6 <= min(v.z for v in pose) < .003
            contacts = tree.overlap(BVHTree.FromPolygons(pose, faces))
            assert contacts, ('missing axle', y, turn, roll)
            for i, _ in contacts:
                for j in body.polygons[i].vertices:
                    v = body.vertices[j].co - origin
                    assert hypot(v.y, v.z) < .02, ('wheel interference', y, turn, roll, v)
    return [origin + v for v in verts]


def verify(lod, variant):
    b = Probe('body', lod)
    scooter.body(b, variant)
    body = b.checked()
    points = [v.co for v in body.vertices]
    tree = BVHTree.FromPolygons(points, [tuple(f.vertices) for f in body.polygons])
    total = len(body.loop_triangles)
    for front, y in ((True, scooter.FRONT_Y), (False, scooter.REAR_Y)):
        b = Probe('front' if front else 'rear', lod)
        scooter.wheel(b, front=front)
        wheel = b.checked()
        total += len(wheel.loop_triangles)
        turns = (-14, -7, 0, 7, 14) if front else (0,)
        points += rolling(body, tree, wheel, y, turns)
    assert total <= (4500 if lod == 2 else 18000), (lod, variant, total)
    x, y, z = zip(*points)
    assert max(map(abs, x)) <= .445 and max(map(abs, y)) <= .995
    assert abs(min(z)) < 1.e-6 and 1.6 <= max(z) <= 2
    print(f'OK LOD {lod}, variant {variant}, {total} triangles, '
          f'{max(y)-min(y):.3f} × {max(x)-min(x):.3f} × {max(z):.3f} m')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campuskit.base_palette()
    for level in (0, 1, 2):
        for style in range(4):
            verify(level, style)
