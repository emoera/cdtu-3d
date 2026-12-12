"""Check lake planting, riprap and stair props without loading a .blend.

    blender -b -t 2 --factory-startup --python-exit-code 1 -P tools/verify_yibin_shore.py
"""
from collections import Counter
import json
from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bpy  # Initialize mathutils when used with the standalone bpy package.
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from campuskit import Kit
import yibin_facades as facades
from yibin_environment import _group_planting, _shore_stones
from yibin_life import _stairs, _wateredge
from yibin_shore import Bank, stair_returns
from yibin_camera import pose
from yibin_waterfront import (BAG_SEAT, CURB, END, HIGH, LANDING, LOWER_START,
                              MAIN_END, SEAT_HEIGHT, SEATS, START, STEPS, tread)


def elevation(mesh, x, y):
    hit = mesh.ray_cast((x, y, 3), (0, 0, -1))[0]
    assert hit is not None, ('missing support', x, y)
    return hit.z


def check_seats(plan, lod):
    w,d,_ = next(p['size'] for p in plan['buildings'] if p['kind']=='activity')
    stair = Kit(lod=lod)
    facades._water_stairs(facades._Wall(stair,w,d/2))
    seats = BVHTree.FromPolygons(stair.v,stair.f)
    class Props(Kit):
        caps = 0

        def cylinder(self, center, radius, depth, mat, **kwargs):
            if mat == 'life_mint':
                self.caps += 1
            super().cylinder(center,radius,depth,mat,**kwargs)

    props = Props(lod=lod)
    _stairs(props)
    # Bag shell, bottle base and notebook must touch the real slats.
    assert props.caps == 1
    for name in ('life_bag','glass_light','life_flax'):
        vertices = [props.v[i] for face,k in zip(props.f,props.indices)
                    if k == props.slots[name] for i in face]
        x,y,z = min(vertices,key=lambda p:p[2])
        cx,width = SEATS[BAG_SEAT]
        assert all(abs(v[0]-cx)<width*.5 for v in vertices), (lod,name,'overhang')
        assert abs(z-tread(BAG_SEAT)[1]-SEAT_HEIGHT) < .011, (lod,name,z)
        assert abs(elevation(seats,x,y)-z) < .011, (lod,name,x,y,z)


def check_stair_cut(plan):
    """Test the original leak and the corresponding view across the pit."""
    stage = next(p for p in plan['buildings'] if p['kind']=='activity')
    x,y,yaw = stage['pose']
    w,d,_ = stage['size']
    stair = Kit(lod=1)
    facades._water_stairs(facades._Wall(stair,w,d/2))
    local = Matrix.Translation((x,y,.134)) @ Matrix.Rotation(radians(yaw),4,'Z')
    site = Kit()
    site.mesh([local @ Vector(v) for v in stair.v],stair.f,'stone')
    for patch in plan['surfaces']:
        if patch['mat'] not in ('sandstone','grass','water','concrete','paving'):
            continue
        top = [(u,v,patch['z']) for u,v in patch['v']]
        site.mesh(top,patch['f'],patch['mat'])
        for ring in patch['rings']:
            for i,j in zip(ring,ring[1:]):
                site.face([top[i],top[j],(*patch['v'][j],patch['bottom']),
                           (*patch['v'][i],patch['bottom'])],patch['mat'])
    stair_returns(site,plan)
    mesh = BVHTree.FromPolygons(site.v,site.f)
    # Inspect the fitted geometry in situ, including the lawn and paving
    # which still occupy the shallow part of the old stair excavation.
    rows = [(START-.13,HIGH),*(tread(i) for i in range(STEPS)),
            ((MAIN_END+LOWER_START)*.5,LANDING)]
    for t,z in rows:
        for u in (-28.6,-27.8):
            p = local @ Vector((u,-d/2-t,3.))
            assert abs(elevation(mesh,p.x,p.y)-.134-z)<.01, ('site',u,t,z)
    # Vertical holes near either coping would show the original concrete
    # plinth at -1.10 or the lake at -1.58. Sample the full width up to the deck.
    for i in range(53):
        t = 12.+(END-12.)*(i+.5)/53
        for j in range(127):
            u = CURB+(25.6*(j+.5)/127)
            p = local @ Vector((u,-d/2-t,3.))
            assert elevation(mesh,p.x,p.y)>-1., ('uncovered plinth',u,t)
    print('Site stair route',2*len(rows),'probes and',53*127,'plinth checks')
    pos,angle,lens = pose(1171)
    mirror = local @ Matrix.Translation((-36,0,0)) @ Matrix.Diagonal((-1,1,1,1)) @ local.inverted()
    for view in (Matrix.Identity(4),mirror):
        origin = view @ Vector(pos)
        axes = view.to_3x3() @ Euler(angle).to_matrix()
        for i in range(976,1009):
            for j in range(524,548):
                ray = axes @ Vector(((i+.5-720)/40,(405-j-.5)/40,-lens))
                hit = mesh.ray_cast(origin,ray.normalized(),90)[0]
                assert hit is not None, ('open stair cut',tuple(origin),i,j)
    print('Stair cut, two views',2*33*24,'rays')


def check_shore(plan):
    def surface(name):
        s = next(s for s in plan['surfaces'] if s['mat'] == name)
        return BVHTree.FromPolygons([(x,y,s['z']) for x,y in s['v']],s['f'])

    check_stair_cut(plan)
    water, dry = surface('water'), surface('grass')
    shelf = Kit()
    bank = Bank(plan)
    bank.shelf(shelf)
    ledge = BVHTree.FromPolygons(shelf.v,shelf.f)
    radii = {'lanceleaf':.33,'reed':.42,'rushes':.78,'sward':1.04}
    counts = Counter()
    for k,x,y,z,_,s,*_ in _group_planting(plan, detailed=True):
        if k not in radii:
            continue
        counts[k] += 1
        for j in range(32):
            u,v = x+s*radii[k]*cos(j*tau/32), y+s*radii[k]*sin(j*tau/32)
            if k == 'sward':
                assert z <= elevation(dry,u,v)
            else:
                assert z <= elevation(ledge,u,v) < elevation(water,u,v)
    assert all(counts[k] for k in radii)
    print('Root disks', dict(counts))

    class Edge(Kit):
        def mesh(self, vertices, faces, mat):
            if mat in ('life_rush','life_rush2','life_tip','life_reed'):
                for i in range(0,len(vertices),(7,5,3)[self.lod]):
                    for x,y,z in vertices[i:i+2]:
                        assert z <= elevation(ledge if z < -1 else dry,x,y) < z+.06
                    counts['blades'] += 1
            elif mat in ('life_river','life_lichen','sandstone') or (
                    mat == 'life_wet' and len(faces[0]) == 3):
                x,y,z = vertices[0]
                assert z <= elevation(ledge,x,y) < vertices[-1][2]
                # Each directed edge occurs once, with an opposite mate.
                edges = {(u,v) for face in faces for u,v in zip(face,face[1:]+face[:1])}
                assert len(edges) == sum(map(len,faces))
                assert all((v,u) in edges for u,v in edges)
                counts['stones'] += 1

    for lod in (0,1,2):
        edge = Edge(lod=lod)
        _wateredge(edge,plan)
        _shore_stones(edge,bank)
        check_seats(plan,lod)
    assert counts['stones'] > 3 and counts['blades']
    print('All detail levels', dict(counts))


if __name__ == '__main__':
    check_shore(json.loads((ROOT/'data/yibin/site.json').read_text()))
