"""Check the actual S05 shell, roof, arcade and occupied routes in Blender.

    blender -b -t 2 --factory-startup --python-exit-code 1 -P tools/verify_canteen_envelope.py

Append -- --render /path/to/checks for Cycles views of the isolated building.
No saved scene or external map service is required.
"""
import argparse
import json
from math import cos, dist, isfinite, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tools')]
import campuskit
import yibin_canteen_envelope as hall
import yibin_facades
import yibin_roofs

UP, DOWN = (0,0,1), (0,0,-1)


def ground(plan, part):
    """Keep the actual pavement and lawn in the same frame as the Kit."""
    x,y,az = part['pose']
    c,s = cos(radians(az)), sin(radians(az))
    def local(u,v):
        return ((u-x)*c+(v-y)*s, -(u-x)*s+(v-y)*c)
    b = campuskit.Kit('S05 surroundings', lod=2, uv=False)
    b.define('kerb','#ada49c')
    b.define('sandstone','#b2a891')
    for surf in plan['surfaces']:
        b.mesh([(*local(*p),surf['z']-.134) for p in surf['v']],surf['f'],surf['mat'])
    return b.flush(),local


def index(obj):
    mesh = obj.data
    assert not mesh.validate(verbose=True), obj.name
    assert all(isfinite(v) and v>0 for v in obj.dimensions), obj.name
    pts = [v.co[:] for v in mesh.vertices]
    return BVHTree.FromPolygons(pts,[p.vertices[:] for p in mesh.polygons])


def hit(tree, source, direction=DOWN, limit=20.):
    p,_,_,_ = tree.ray_cast(source,direction,limit)
    assert p is not None, ('missing surface',source,direction,limit)
    return p


def walk(tree):
    for x in (-1.,0.,1.):
        for z in (.29,1.65,2.59):
            p = tree.ray_cast((x,-27.5,z),(0,1,0),22.)[0]
            assert p is None, ('blocked main approach',p)
    for x in (-3.45,0.,3.45):
        for k in range(26):
            y = -4.6+(k+.5)*8.4/26
            z = .10+(k+1)*4.6/26
            assert abs(hit(tree,(x,y,z+.09)).z-z)<.002, ('tread',x,k)
            assert not tree.ray_cast((x,y,z+.09),UP,2.12)[0], ('headroom',x,k)
    for x,y,z in ((0.,-22.96,.10),(-6.1,-14.6,.10),(-6.1,-14.6,4.70),
                  (0.,4.6,4.70),(0.,6.4,4.70)):
        assert abs(hit(tree,(x,y,z+1.3)).z-z)<.002, ('floor',x,y,z)
        assert not tree.ray_cast((x,y,z+.02),UP,2.17)[0], ('landing',x,y,z)


def arcade(shell, site):
    # Walking strip is 3.30 m across, between X=-47.30 and -44.00.
    for x in (-47.20,-46.50,-45.40,-44.14):
        for y in (-21.,-.2,14.,21.):
            assert abs(hit(site,(x,y,.42)).z)<.002, ('missing paving',x,y)
        for z in (.16,1.64,2.77,3.24):
            p = shell.ray_cast((x,-23.93,z),(0,1,0),47.86)[0]
            assert p is None, ('obstructed colonnade',x,z,p)
    for y in hall.POSTS:
        x = hall.POST_X
        for dx in (-.415,.415):
            for dy in (-.415,.415):
                assert abs(hit(site,(x+dx,y+dy,.42)).z+.134)<.002, ('footing site',x,y)
        foot = hit(shell,(x,y,-.26),UP,.18)
        assert -.18 < foot.z <= -.134, ('floating base',foot)
        for z in (.30,2.0,3.94):
            pos = hit(shell,(x+1.,y,z),(-1,0,0),1.)
            assert abs(pos.x-x-.29)<.04, ('missing support',pos)
        for xx in (-50.01,-47.14,-44.26,-43.47):
            assert abs(hit(shell,(xx,y,3.55),UP,1.).z-3.99)<.002, ('beam',xx,y)


def elevations(shell, plant):
    # Include the two nearly hidden strips at the southwest and northeast edges.
    for i in range(125):
        x = -52.97+i*61.94/124
        for j in range(93):
            y = -22.97+j*45.94/92
            z = hit(shell,(x,y,15.)).z
            assert 13.835 < z < 14.13, ('main roof',x,y,z)
    for i in range(68):
        x = 9.18+i*34.43/67
        for j in range(92):
            y = -23.60+j*47.20/91
            z = hit(shell,(x,y,15.)).z
            if x<9.52 and y>22.58 and z>9.5:
                assert abs(z-10.015)<.002, ('delivery riser cap',x,y,z)
                assert abs(hit(shell,(x,y,9.14),UP).z-9.2)<.002, ('below riser',x,y)
                continue
            assert 9.45 < z < 9.50, ('lower deck',x,y,z)
    for x in (-30.,-4.,16.,39.):
        for y in (-21.,-12.,0.,7.,13.):
            assert abs(hit(shell,(x,y,9.14),UP,.3).z-9.2)<.002, ('2F lid',x,y)
    for x in (-41.,-29.,-21.,-11.):
        p = hit(shell,(x,-25.61,.23),UP)
        assert abs(p.z-4.39)<.003, ('projecting bay',p)
    for k in range(5):
        x = -6.95+15.54*k/4
        p = hit(shell,(x,-27.,11.23),(0,1,0))
        assert abs(p.y+22.973)<.005, ('pier',k,p)
        if k<4:
            p = hit(shell,(x+1.1,-27.,11.23),(0,1,0))
            assert abs(p.y+21.123)<.005, ('reveal',k,p)
    for k in range(16):
        y = -22.74+32.50*k/15
        p = hit(shell,(11.,y,11.25),(-1,0,0))
        assert abs(p.x-8.984)<.005, ('return fin',k,p)
    for k in range(7):
        y = 10.53+1.79*k
        p = hit(shell,(11.,y,11.25),(-1,0,0))
        assert 8.70<p.x<8.75, ('louvre blade',k,p)
    # The roof object uses the main slab's upper face as its local zero.
    for x in (-27.87,-20.22,-10.65):
        for y in (5.90,8.0,10.1):
            assert .318 < hit(plant,(x,y,.68)).z < .37, ('slot',x,y)
    for (x,y),(u,v) in zip(hall.SCREEN,hall.SCREEN[1:]+hall.SCREEN[:1]):
        # The rail ends meet exactly at the post axis. Probe its interior
        # independently of the corner to avoid hitting a triangle edge.
        assert hit(plant,(x,y,3.3)).z>2.78, ('post',x,y)
        assert abs(hit(plant,((x+u)/2,(y+v)/2,3.3)).z-2.826)<.006, ('rail',x,y)
    gap = [plant.ray_cast((-50.75,-22.,.21+i*.023),(0,1,0),1.)[0] is None for i in range(106)]
    assert 30<sum(gap)<100, ('solid/missing screen',sum(gap))
    for x in (10.,21.,38.):
        z = hit(plant,(x,-6.48,1.)).z+13.84
        assert 9.45 < z < 9.52, ('upper plant over low return',x,z)


def audit(out, plan, local):
    """Simple local daylight, using only nearby props for scale and clearance."""
    import botany
    import props
    from verify_yibin_interiors_ext import _setup_lighting, _place_camera
    sc = bpy.context.scene
    _setup_lighting(sc)
    # Debian builds of Blender may omit OpenImageDenoise.
    sc.cycles.use_denoising = False
    sc.render.resolution_x,sc.render.resolution_y = 1184,666
    for ob in sc.objects:
        if ob.type=='LIGHT':
            ob.rotation_euler = Vector((-.35,.68,-.76)).to_track_quat('-Z','Y').to_euler()
    for kind,u,v,z,angle,size,level,seed in plan['props']:
        x,y = local(u,v)
        if not (-68<x<61 and -37<y<58):
            continue
        if kind not in ('rack','bike','scooter','camphor','bamboo','shrub','sapling','ginkgo','notice','bin'):
            continue
        obj = campuskit.Kit(kind,lod=max(level,1))
        (botany if kind in botany.KINDS else props).build(obj,kind,seed)
        obj.flush()
        for o in obj.objects:
            o.location = (x,y,z-.134)
            o.rotation_euler.z = radians(angle-46.5)
            o.scale = (size,)*3
    out.mkdir(parents=True,exist_ok=True)
    for name,eye,target,lens in (
            ('lake',(38,-94,26),(-19,-5,8),47),('roof',(14,-102,91),(-8,0,8),39),
            ('arcade',(-90,-69,15),(-28,-7,7),45),('detail',(14,-48,30),(-25,-9,12),42)):
        _place_camera(sc,name,eye,target,lens)
        sc.render.filepath = str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)


def verify(plan, j, part, lod, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    campuskit.base_palette()
    sc = bpy.context.scene
    b = campuskit.Kit(part['name'], lod=lod, uv=lod<2)
    yibin_facades.build(b,part['kind'],*part['size'],part['floors'],
                        seed=j+100,entrance=part['entry'],courtyard=part['court'])
    shell = b.flush()
    yibin_roofs.build({'buildings':[part]},sc.collection,lod)
    roof = next(o for o in sc.objects if o.name.startswith('屋面'))
    assert dist(roof.location,(*part['pose'][:2],13.974))<.0001
    assert abs(roof.rotation_euler.z-radians(46.50))<.0001
    roof.location,roof.rotation_euler.z = (0,0,13.84),0.
    pavement,local = ground(plan,part)
    bpy.context.view_layer.update()
    st, rt = index(shell),index(roof)
    walk(st)
    arcade(st,index(pavement))
    elevations(st,rt)
    tris = [len(o.data.loop_triangles) for o in (shell,roof)]
    print(f'S05 LOD {lod}: {tris[0]} facade + {tris[1]} roof, all probes passed',flush=True)
    if out and not lod:
        b.box((0,0,-.105),(87.4,47.4,.204),'concrete')
        b.flush()
        audit(out,plan,local)
    return sum(tris)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--render',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    j,part = next((j,p) for j,p in enumerate(plan['buildings']) if p['id']=='S05')
    counts = [verify(plan,j,part,lod,args.render) for lod in (2,1,0)]
    assert 0<counts[0]<counts[1]<counts[2],counts


if __name__=='__main__':
    main()
