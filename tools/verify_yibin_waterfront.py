"""Local stair and landing regression test, complementary to verify_yibin_shore.py.

    blender -b -t 1 --factory-startup --python-exit-code 1 -P tools/verify_yibin_waterfront.py
"""
import json
from math import radians
from pathlib import Path
import sys

import bpy  # Register mathutils when running with the standalone bpy package.
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from campuskit import Kit, base_palette
from yibin_facades import _palette, _water_stairs, _Wall
from yibin_shore import stair_returns
from yibin_waterfront import CURB, CURB_WIDTH, SEATS, SEAT_HEIGHT, tread


def check(plan, lod):
    stage = next(p for p in plan['buildings'] if p['kind']=='activity')
    w,d,_ = stage['size']
    stair = Kit(lod=lod)
    _palette(stair)
    _water_stairs(_Wall(stair,w,d/2))
    mesh = BVHTree.FromPolygons(stair.v,stair.f)
    names = list(stair.slots)
    probes = 0

    def cast(start, direction=(0,0,-1)):
        nonlocal probes
        hit,n,face,_ = mesh.ray_cast(start,direction)
        assert hit is not None, ('missing surface',lod,start)
        probes += 1
        return hit,n,names[stair.indices[face]]

    # Free route and all six boards at both ends of every seat. A frontal
    # probe below each overhang must hit its timber apron before the riser.
    assert sorted(SEATS)==[3,6,8,12,16]
    for i in range(18):
        t,z = tread(i)
        y = -d/2-t
        for x in (-28.6,-27.8,-10.2):
            hit,n,_ = cast((x,y,4))
            assert abs(hit.z-z)<.01 and n.z>.99, ('route',lod,i,hit)
        if i in SEATS:
            x,width = SEATS[i]
            for u in (x-width*.493,x+width*.493):
                for board in range(-2,4):
                    hit,n,mat = cast((u,y-board*.14,4))
                    assert mat=='quay_teak' and abs(hit.z-z-SEAT_HEIGHT)<.001 and n.z>.99
                hit,n,mat = cast((u,y-.8,z-.082),(0,1,0))
                assert mat=='quay_end' and n.y<-.99, ('apron',lod,i,hit)
    for u in (-30.4,-7.35):
        # Probe the exposed flange, the adjacent slab and the post cap.
        flange,_,_ = cast((u+.16,-41.1,-.90))
        foot,_,_ = cast((u+.20,-41.1,-.90))
        tip,_,_ = cast((u,-41.1,4))
        assert abs(flange.z-foot.z-.048)<.001 and 3.09<tip.z-foot.z<3.13, (lod,foot,tip)

    # Use the real site coordinates to catch changes to the bank or cut.
    x,y,yaw = stage['pose']
    local = (Matrix.Translation((x,y,.134)) @ Matrix.Rotation(radians(yaw),4,'Z')).inverted()
    base = next(p for p in plan['surfaces'] if p['mat']=='concrete' and p['z']==-1.1)
    corners = [local @ Vector((a,b,base['z'])) for a,b in base['v']]
    assert sum(v<-40 for _,v,_ in corners)==2
    for u,v,_ in corners:
        if v>-40:
            continue
        hit,n,_ = cast((u,v,4))
        assert abs(hit.z+.988)<.001 and n.z>.99, ('corner',lod,u,v)
        for z in (-1.06,-1.36,-1.54,-1.68):
            hit,n,_ = cast((u,-46,z),(0,1,0))
            assert hit.y<v and n.y<-.6, ('exposed plinth',lod,u,v,hit)
    bank = Kit()
    stair_returns(bank,plan)
    returns = BVHTree.FromPolygons([local @ Vector(v) for v in bank.v],bank.f)
    for side in (-1,1):
        u = CURB+CURB_WIDTH*.5+side*.073
        for v in (37.15,38.365,39.58,40.53):
            assert returns.ray_cast((u,-v,4),(0,0,-1))[0] is None, ('buried post',u,v)
    obj = stair.flush()
    data = obj.data
    assert not data.validate() and all(face.area>1e-10 for face in data.polygons)
    print('Waterfront LOD',lod,probes,'rays and 8 post clearances,',len(data.loop_triangles),'triangles')
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)


if __name__=='__main__':
    base_palette()
    plan = json.loads((ROOT/'data/yibin/site.json').read_text())
    for lod in range(3):
        check(plan,lod)
