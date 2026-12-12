"""Recover the five turns and optionally test just the local geometry.

python tools/check_yibin_lake_walk.py
blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/check_yibin_lake_walk.py -- --geometry
"""
import json
from math import cos, dist, radians, sin
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
import yibin_lake_walk as walk


# Paired rail peaks, image origin at upper left. Omit the two cropped
# southern elbows on frame 37. B's lower peak in 67 is on the frame edge.
READINGS = {
    'Y12': [(188,472,184,483), (201,486,194,498), (247,467,241,479),
            (260,484,254,495), (305,465,298,477)],
    'Y22/37': [(620.5,683,621,701), (654.5,700.5,654,719), (702.5,668,703,684)],
    'Y22/67': [(463,684,457,702), (484,703,478,719), (543,670,540,687),
               (572,688,569,706), (626,658,624,674)],
}
# Campus xyz, Y12 ij and relative weight. The printed title is excluded
# when taking the optical centre of the inset (790 x 524).
CONTROL = np.array([
    (-8.4,-2.8,17.84,105,190,1), (-7.8,33.2,17.84,173,205,.8),
    (-23.2,33.5,17.84,205,189,1), (-53.7,34.1,17.84,266,169,.3),
    (-80,59.5,17.84,372,154,1), (-109.4,29,17.84,338,127,1),
    (-107.5,92.7,16.84,476,156,1), (-109.4,158.9,16.84,656,175,1),
    (-107.5,92.7,1.84,476,194,.4), (-80,59.5,.14,372,205,.95),
    (-21.44,64.3,-.66,304,276,1), (-90.2,99,-.95,460,216,.8),
    (-89.8,110,-.95,494,221,.8), (-166,14,.6,392,129,.55),
])


def y12(x, y, z, yaw, tilt, focal):
    c,s = cos(radians(yaw)),sin(radians(yaw))
    u,v = cos(radians(tilt)),sin(radians(tilt))
    return (395,262), focal, np.array([x,y,z]), np.array([[s,-c,0],[v*c,v*s,-u],[u*c,u*s,v]])


def y22(focal, centre, axes):
    # Transform docs/yibin/north-terrace.md from auditorium to survey coordinates.
    c,s = cos(radians(91.7)),sin(radians(91.7))
    chart = np.array([[c,s,0],[s,-c,0],[0,0,1]])
    eye = (np.array(centre)+[0,21,.134])@chart+[-129.425,125.187,0]
    return (640,360), focal, eye, axes@chart


def project(camera, xyz):
    origin, f, eye, axes = camera
    uvw = (xyz-eye)@axes.T
    return origin+f*uvw[:,:2]/uvw[:,2:]


def recover(camera, ij, z):
    origin, f, eye, axes = camera
    rays = np.column_stack(((ij-origin)/f, np.ones(len(ij))))@axes
    return (eye + rays*((z-eye[2])/rays[:,2:]))[:,:2]


def measurements():
    solution = (92.54722,161.08758,83.33929,207.73559,-29.24351,531.87732)
    if '--fit' in sys.argv:
        from scipy.optimize import least_squares

        def residual(p):
            return ((project(y12(*p), CONTROL[:,:3])-CONTROL[:,3:5])*CONTROL[:,5:]).ravel()

        solution = least_squares(residual, (155,172,80,211,-20,500),
                                 bounds=((-20,57,40,165,-50,300),(310,300,210,256,0,1200))).x
        print('Y12 fit', solution)
    cameras = {
        'Y12': y12(*solution),
        'Y22/37': y22(854.897, [-3.443,238.167,82.858], [
            [.982412,-.185026,-.025159], [.043281,.356701,-.933216], [-.181643,-.915713,-.358435]]),
        'Y22/67': y22(911.523, [18.126,250.412,86.805], [
            [.962966,-.267970,-.029794], [.067468,.346478,-.935629], [-.261044,-.898969,-.351726]]),
    }
    residuals = project(cameras['Y12'], CONTROL[:,:3])-CONTROL[:,3:5]
    print('Y12 control RMS (px)', round(np.mean((residuals**2).sum(axis=1))**.5, 2))
    z = .134+walk.HEIGHT
    views, offsets = [], []
    for name, camera in cameras.items():
        pixels = np.array(READINGS[name]).reshape(-1,2)
        points = recover(camera,pixels,z).reshape(-1,2,2)
        mid = points.mean(axis=1)
        views.append(mid[-3:])
        if len(mid) == 5:
            offsets.append(mid[:2]-mid[2])
        print(name, 'rail centres (m)\n', mid.round(2))
        print('RMS to model (m)', round(np.mean(((mid-walk.BENDS[-len(mid):])**2).sum(axis=1))**.5, 2))
    shared = np.mean(views,axis=0)
    fitted = np.vstack((shared[0]+np.mean(offsets,axis=0), shared))
    print('A–E (m)\n', fitted.round(2))
    assert np.max(np.linalg.norm(fitted-walk.BENDS,axis=1)) < .35
    print('Y12 path samples (m)\n', recover(cameras['Y12'],np.array([[155,486],[146,453],[334,517]]),.134).round(2))
    print('Lengths over timber and overall (m)', *[
        round(sum(map(dist,path,path[1:])),2) for path in (walk.PATH[walk.FIRST:walk.LAST+1],walk.PATH)])


def geometry():
    import bpy
    from mathutils.bvhtree import BVHTree
    from campuskit import Kit, base_palette
    from yibin_environment import _group_planting, _shore_stones
    from yibin_life import _wateredge
    from yibin_shore import Bank
    from botany import KINDS, TREES

    plan = json.loads((ROOT/'data/yibin/site.json').read_text())
    base_palette()
    collection = bpy.context.scene.collection
    # Test the current paving, the retaining-wall faces and the other platforms.
    obstacles = Kit()
    for s in plan['surfaces']:
        if s['mat'] in ('water','soil','grass'):
            continue
        top = [(x,y,s['z']) for x,y in s['v']]
        obstacles.mesh(top,s['f'],s['mat'])
        if s['bottom'] is not None:
            for ring in s['rings']:
                for i,j in zip(ring,ring[1:]):
                    if i != j:
                        obstacles.face([top[i],top[j],(*s['v'][j],s['bottom']),(*s['v'][i],s['bottom'])],s['mat'])
    solid = BVHTree.FromPolygons(obstacles.v,obstacles.f)
    for end,step in ((0,1),(-1,-2)):
        for d in (-1.2,0,1.2):
            edge = walk._point(end,d)
            inside = walk._point(step,d)
            p = walk._mix(edge,inside,-.004)
            hit = solid.ray_cast((*p,1.),(0,0,-1.))[0]
            assert hit and abs(hit.z-.134) < .001, ('paving', p)
    # Include real seed draws, retaining only meshes within reach of the walk.
    class Local(Kit):
        def mesh(self, vertices, faces, mat):
            x,y,_ = vertices[0]
            if 28<x<66 and 49<y<149:
                super().mesh(vertices, faces, mat)

    for lod in (2,1,0):
        blocked = [p for p in _group_planting(plan,detailed=lod<2)
                   if p[0] in KINDS and walk.contains(p[1],p[2],1.10*p[5])]
        assert not any(p[0] in TREES for p in blocked)
        objects = walk.build(plan,collection,lod)
        built = Kit()
        count = 0
        for obj in objects:
            m = obj.data
            assert not m.validate(verbose=True) and min(f.area for f in m.polygons) > 1e-9
            count += len(m.loop_triangles)
            built.mesh([v.co for v in m.vertices],[p.vertices[:] for p in m.polygons],'stone')
        if lod == 2:
            assert count < 5000 and len(objects) == 2
            assert {m.name for m in objects[0].data.materials} == {'walk_plank','paving'}
            assert 'walk_cap' in objects[1].data.materials
        mesh = BVHTree.FromPolygons(built.v,built.f)
        assert not mesh.overlap(solid), 'platform or wall'
        bank = Local(lod=lod)
        _wateredge(bank,plan)
        _shore_stones(bank,Bank(plan))
        assert bank.f and not mesh.overlap(BVHTree.FromPolygons(bank.v,bank.f)), 'plant or rock'
        probes = 0
        for i in range(len(walk.PATH)-1):
            for d in (-1.,-.5,0.,.5,1.):
                a,c = walk._point(i,d),walk._point(i+1,d)
                for j in range(121):
                    p = walk._mix(a,c,(j+.5)/121)
                    hit = mesh.ray_cast((*p,2.),(0,0,-1.))[0]
                    assert hit and .09 < hit.z <= .1341, ('route',p)
                    probes += 1
        print('LOD',lod,'triangles',count,'route probes',probes,'reserved plant anchors',len(blocked))


if __name__ == '__main__':
    measurements()
    if '--geometry' in sys.argv:
        geometry()
