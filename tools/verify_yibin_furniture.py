"""Build, measure and inspect the three independent teaching furniture sets.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_furniture.py
"""
from collections import defaultdict
from pathlib import Path
import sys
from time import perf_counter

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from campuskit import Kit
import yibin_furniture as furniture


def near(value, target, tolerance=.00015):
    assert abs(value-target) <= tolerance, (value, target, tolerance)


class Inspection:
    def __init__(self, mesh, expected):
        assert not mesh.validate(verbose=True)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        try:
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            assert all(f.calc_area() > 1e-10 for f in bm.faces)
        finally:
            bm.free()
        points = [v.co[:] for v in mesh.vertices]
        tris = [p.vertices[:] for p in mesh.loop_triangles]
        self.triangles = len(tris)
        assert self.triangles <= 50000
        self.tree = BVHTree.FromPolygons(points, tris, all_triangles=True)
        near(min(p[2] for p in points), 0)

        # Distinguish each closed piece, then group contacting pieces into
        # furniture items. The pins and washers must belong to their frame.
        parents = list(range(len(points)))

        def root(a):
            while parents[a] != a:
                parents[a] = parents[parents[a]]
                a = parents[a]
            return a

        def join(a, b):
            a, b = root(a), root(b)
            parents[max(a, b)] = min(a, b)

        for edge in mesh.edges:
            join(*edge.vertices)
        self.pieces = defaultdict(list)
        for i, p in enumerate(points):
            self.pieces[root(i)].append(p)
        self.parts = [root(t[0]) for t in tris]
        contacts = BVHTree.FromPolygons(points, tris, all_triangles=True, epsilon=.00004)
        for i, j in contacts.overlap(contacts):
            a, b = self.parts[i], self.parts[j]
            if a == b:
                assert set(tris[i]).intersection(tris[j]), ('self-intersection', a)
            else:
                join(a, b)
        bodies = {root(i) for i in self.pieces}
        assert len(bodies) == expected, ('unexpected detached pieces', len(bodies), expected)
        for body in bodies:
            near(min(p[2] for i, group in self.pieces.items() if root(i) == body for p in group), 0)

    def measure(self, start, direction, sizes, tolerance=.00015):
        hit, normal, index, _ = self.tree.ray_cast(start, direction)
        assert hit is not None and normal.dot(direction) < 0, (start, direction)
        piece = self.pieces[self.parts[index]]
        for values, target in zip(zip(*piece), sizes):
            if target is not None:
                near(max(values)-min(values), target, tolerance)
        return hit

    def clear(self, p, direction, distance):
        hit = self.tree.ray_cast(p, direction, distance)[0]
        assert hit is None, ('obstructed', p, direction, hit)

    def top(self, w, d, t, height):
        hit = self.measure((0, 0, 1), (0, 0, -1), (w, d, t))
        near(hit.z, height)
        for a in (-1, 1):
            for i, size in enumerate((w, d)):
                if i == 0 and w == 1.16:
                    continue  # the trapezoid is measured along both edges below
                start = (a, 0, height-.009) if i == 0 else (0, .35*a, height-.009)
                p = self.measure(start, (-a, 0, 0) if i == 0 else (0, -a, 0), ())
                near(p[i], a*size/2)


def double(c):
    c.top(1.120, .400, .020, .770)
    # Open seat, clear space left by the tipped seat and both back boards.
    p = c.measure((-.280, .416, .80), (0, 0, -1), (.430, .380, None))
    near(p.z, .430, .0005)
    bottom = c.measure((-.280, .416, .34), (0, 0, 1), ())
    near(p.z-bottom.z, .012)
    c.clear((.280, .25, .425), (0, 1, 0), .20)
    c.measure((.280, .30, .60), (0, 1, 0), (.430, None, None))
    for x in (-.280, .280):
        h = c.measure((x, 1, .810), (0, -1, 0), (.460, None, .460))
        k = c.measure((x, .60, .810), (0, 1, 0), ())
        near(h.y-k.y, .010)
        for dx in (-.185, 0, .185):
            c.clear((x+dx, .435, .53), (0, -1, 0), .55)


def mobile(c):
    c.top(1.160, .500, .025, .750)
    for sign in (-1, 1):
        for y, width in ((-.24995, .600), (.24995, 1.160)):
            p = c.measure((sign, y, .7375), (-sign, 0, 0), ())
            near(sign*p.x, width/2, .001)
        for y, x in ((-.185, .258), (.175, .456)):
            near(c.measure((sign, y, .4), (-sign, 0, 0), ()).x, sign*(x+.025))
    for x in (-.220, 0, .220):
        c.clear((x, .32, .64), (0, -1, 0), .64)


def adjustable(c):
    c.top(.600, .400, .020, .730)
    pen = c.measure((0, -.152, 1), (0, 0, -1), ())
    near(pen.z, .722)
    p = c.measure((0, .418, .9), (0, 0, -1), (.400, .360, .018))
    near(p.z, .400)
    h = c.measure((0, 1, .661), (0, -1, 0), (.400, None, .170))
    k = c.measure((0, .45, .661), (0, 1, 0), ())
    near(h.y-k.y, .018)
    # Empty 450 x 300 x 150 mm drawer prism, reachable from the seated side.
    for x in (-.225, 0, .225):
        for z in (.554, .630, .704):
            c.clear((x, .20, z), (0, -1, 0), .350)
    for x in (-.175, 0, .175):
        c.clear((x, .40, .475), (0, -1, 0), .54)


def main():
    for kind, check, count in zip(furniture.KINDS, (double, mobile, adjustable), (3, 1, 2)):
        start = perf_counter()
        b = Kit(kind)
        furniture.build(b, kind)
        obj = b.flush()
        mesh = obj.data
        try:
            furniture.smooth(mesh)
            build_time = perf_counter()-start
            audit = Inspection(mesh, count)
            check(audit)
            print(f'{kind} · {audit.triangles:,} triangles · grounded items {count} · '
                  f'dimensions and clearances passed · build {build_time:.2f}s', flush=True)
        finally:
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)


if __name__ == '__main__':
    main()
