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
from yibin_waterfront import (
    CURB, CURB_WIDTH, END, HIGH, LAMPS, LANDING, LEFT, LOW, LOWER_START, LOWER_STEPS,
    MAIN_END, MAIN_STEPS, POSTS, RISE, SEATS, SEAT_HEIGHT, START, STEPS, grade,
    post_x, right, seat_centre, tread,
)


def check_planting(stair, local, lod):
    """Probe root contact and isolate the hedge from the lamps at frame 1171."""
    from mathutils import Euler
    from yibin_camera import pose

    names = list(stair.slots)
    plants, stone, ground, stems = [], [], [], []
    for face,slot in zip(stair.f,stair.indices):
        mat = names[slot]
        if mat=='quay_stem' or mat.startswith('quay_leaf'):
            plants.append(face)
            if mat=='quay_stem':
                stems.append(face)
        elif mat in ('stone','quay_granite','quay_damp'):
            stone.append(face)
        elif mat in ('grass','soil'):
            ground.append(face)
    foliage = BVHTree.FromPolygons(stair.v,plants)
    walls = BVHTree.FromPolygons(stair.v,stone)
    surface = BVHTree.FromPolygons(stair.v,ground)
    assert not foliage.overlap(walls), ('shoot through curb or wall',lod)
    # The bank return begins at -5.208. The grass grows on its stair side.
    assert max(stair.v[i][0] for p in plants for i in p)<-5.208
    # Each cane is three tapering rods with five faces each. The first
    # triangular cap should sit just inside the planting soil or turf.
    assert len(stems)%15==0
    for face in stems[::15]:
        assert len(face)==3
        x,y,z = sum((Vector(stair.v[i]) for i in face),Vector())/3.
        top,_,_,_ = surface.ray_cast((x,y,4.),(0,0,-1))
        assert top and 0.<top.z-z<.2, ('ungrounded cane',lod,x,y,z,top)

    # A clear patch of the hedge, omitting the fringe and the two lamps.
    # Single rays through 4K pixel centres, no lighting or denoising.
    pos,angle,lens = pose(1171)
    origin = local @ Vector(pos)
    axes = local.to_3x3() @ Euler(angle).to_matrix()
    profile = []
    for u in range(1225,1350):
        covered = 0
        for v in range(1293,1407):
            ray = axes @ Vector(((u+.5-1920)*36/3840,(1080-v-.5)*36/3840,-lens))
            covered += foliage.ray_cast(origin,ray)[0] is not None
        profile.append(covered/114)
    average = sum(profile)/len(profile)
    assert average>.87 and min(profile)>.55, ('column gaps',lod,average,min(profile))
    print('Hedge LOD',lod,len(stems)//15,'canes including the return, cover',
          f'{average:.2%}, thinnest column {min(profile):.2%}')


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
    assert (MAIN_STEPS,LOWER_STEPS,STEPS)==(27,4,31)
    assert sorted(SEATS)==[1,5,11,17,23]
    for t,width,centre in ((START,20.10,-17.60),(MAIN_END,12.34,-21.48)):
        assert abs(right(t)-LEFT-width)<.001
        assert abs((right(t)+LEFT)*.5-centre)<.001
    assert min(x-width*.5-LEFT for x,width in SEATS.values())>1.4
    assert LOWER_START-MAIN_END > 1.5
    for i in range(STEPS):
        t,z = tread(i)
        # Compare actual slab tops against a full independent interpolation.
        assert abs(z-(1.70-2.69*(i+1)/31)) < 1e-6
        y = -d/2-t
        # Use the flat field of the last slab, away from its bevelled joint.
        for x in (-27.1,-26.6,right(t)-.55):
            hit,n,_ = cast((x,y,4))
            assert abs(hit.z-z)<.01 and n.z>.99, ('route',lod,i,hit)
        if i in SEATS:
            x,width = SEATS[i]
            cy = -d/2-seat_centre(i)
            for u in (x-width*.493,x+width*.493):
                for board in range(6):
                    hit,n,mat = cast((u,cy-(board-2.5)*.14,4))
                    assert mat=='quay_teak' and abs(hit.z-z-SEAT_HEIGHT)<.001 and n.z>.99
                hit,n,mat = cast((u,cy-.68,z-RISE-.023),(0,1,0))
                assert mat=='quay_end' and n.y<-.99, ('apron',lod,i,hit)
    # The landing fills the entire width below the last planter, including
    # the strip that would otherwise expose the concrete slab at the left.
    for t,expected in [(3.85,HIGH),(END+.15,LOW)]+[
            (MAIN_END+(LOWER_START-MAIN_END)*(i+.5)/7,LANDING) for i in range(7)]:
        for u in (-30.17,-28.66,-23.17,-19.45,right(t)-.23):
            hit,n,_ = cast((u,-d/2-t,4))
            assert abs(hit.z-expected)<.01 and n.z>.99, ('landing',lod,u,t,hit)
    for side in (-1,1):
        for t in POSTS:
            u = post_x(t,side)
            hit,n,mat = cast((u,-d/2-t,4))
            assert mat=='silver' and 1.188<hit.z-grade(t)<1.231, ('rail',lod,u,t,hit)
            # Cast under the footplate and off-centre along the coping.
            for offset in (-.097,.097):
                cap,_,_ = cast((u+offset,-d/2-t,grade(t)+.214))
                assert abs(cap.z-grade(t)-.167)<.002, ('coping',lod,u,t,cap)
    # The upper landing still connects to both the door and the right
    # terrace. Its inner rail follows the slope of the main flight in plan.
    for u,t in ((-24.6,3.85),(-6.1,4.45),(-6.1,9.5)):
        hit,n,_ = cast((u,-d/2-t,4))
        assert abs(hit.z-HIGH)<.005 and n.z>.99, ('upper landing',lod,u,t,hit)
    for t in (4.5,6.,8.,9.4):
        rail,_,mat = cast((right(t)+.641,-d/2-t,4))
        assert mat=='silver' and rail.z>HIGH+1.08, ('terrace rail',lod,t,rail)
    # The lower paving extends into the recess under the upper terrace.
    for u in (-10.5,-9.5,-8.,-6.):
        for t in (12.21,13.,14.):
            inside = (u,-d/2-t,0.)
            floor,_,_ = cast(inside)
            soffit,_,_ = cast(inside,(0,0,1))
            upper,_,_ = cast((u,-d/2-t,4.))
            assert abs(floor.z-LOW)<.005 and abs(upper.z-HIGH)<.005, (lod,inside,floor,upper)
            assert soffit.z-floor.z>2.25, ('low soffit',lod,inside)
    assert len(LAMPS)==2 and 1 < LAMPS[1]-right(END) < 2
    for u in LAMPS:
        # Probe the exposed flange, the adjacent slab and the post cap.
        flange,_,_ = cast((u+.16,-41.1,-.90))
        foot,_,_ = cast((u+.20,-41.1,-.90))
        tip,_,_ = cast((u,-41.1,4))
        assert abs(flange.z-foot.z-.048)<.001 and 3.09<tip.z-foot.z<3.13, (lod,foot,tip)

    # Use the real site coordinates to catch changes to the bank or cut.
    x,y,yaw = stage['pose']
    local = (Matrix.Translation((x,y,.134)) @ Matrix.Rotation(radians(yaw),4,'Z')).inverted()
    if lod<2:
        check_planting(stair,local,lod)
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
        for v in (d/2+t for t in POSTS):
            assert returns.ray_cast((u,-v,4),(0,0,-1))[0] is None, ('buried post',u,v)
    obj = stair.flush()
    data = obj.data
    assert not data.validate() and all(face.area>1e-10 for face in data.polygons)
    print('Waterfront LOD',lod,probes,'rays and',2*len(POSTS),'post clearances,',len(data.loop_triangles),'triangles')
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)


if __name__=='__main__':
    base_palette()
    plan = json.loads((ROOT/'data/yibin/site.json').read_text())
    for lod in range(3):
        check(plan,lod)
