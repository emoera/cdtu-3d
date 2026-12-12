"""Check the Y23 wall clock in isolation, optionally save three Cycles views.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_clock.py
Append -- /tmp/clock23 to render. Only the detailed LOD0 classroom has this wall.
"""
from math import asin, cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from campuskit import Kit, base_palette
from yibin_facades import _Wall
from yibin_hours import HOURS, digits
import yibin_classroom as fittings
import yibin_rooms as rooms


DEPTH = 6.47-.35
BOARD = .643*DEPTH
CENTER = Vector((-.585*BOARD, -.17725, 2.785))
ANGLES = (-65, 0, 65)


def wall(lod):
    b = Kit('Clock test', lod=lod)
    f = _Wall(b, DEPTH, 0.)
    rooms.palette(b)
    rooms._laminates(b)
    if lod:
        # Also exercise the component with a simplified Kit. The production
        # LOD1 assembly skips the detailed fittings entirely.
        fittings._display(f, CENTER.x, 0., CENTER.z)
    else:
        rooms._study_finishes(b)
        rooms._media_wall(f, 0., 0., 0., BOARD, DEPTH)
        fittings.front(f, 0., 0., 0., DEPTH, BOARD)
        f.sheet(0., .074, 2., DEPTH-.03, 3.94, 'room_wash')
        f.box(0., .107, 3.017, BOARD+.352, .068, .047, 'silver')
    obj = b.flush()
    assert not obj.data.validate(verbose=True)
    return obj


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs


def inspect(mesh):
    mats = mesh.materials
    points = [v.co.copy() for v in mesh.vertices]
    tree = BVHTree.FromPolygons(points, [p.vertices[:] for p in mesh.polygons])

    def bounds(name):
        pts = [points[k] for p in mesh.polygons if mats[p.material_index].name==name
               for k in p.vertices]
        return Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))

    lo, hi = bounds('room_clock_alloy')
    assert ((hi-lo)-Vector((.516, .069, .193))).length < 1e-5
    assert abs((hi.x+lo.x)/2-CENTER.x) < 1e-5
    assert bsdf(mats['room_clock_alloy'])['Metallic'].default_value > .75
    if mats.get('room_marker'):
        cabinets = [p for p in mesh.polygons if mats[p.material_index].name=='room_ceiling'
                    and p.normal.y < -.999 and abs(p.area-.261*.317) < 1e-6]
        assert len(cabinets)==2
        left, right = sorted(cabinets, key=lambda p: p.center.x)
        assert abs(left.center.x+right.center.x) < 1e-5
        clearance = lo.x-max(points[i].x for i in left.vertices)
        assert .044 < clearance < .045
        print(f'Clock to speaker clearance {1000*clearance:.2f} mm')
    lo, hi = bounds('room_clock_lens')
    assert abs(hi.y-lo.y-.004) < 1e-5
    optics = bsdf(mats['room_clock_lens'])
    r,g,b,_ = optics['Base Color'].default_value
    assert 0 < b < g < r < 1 and optics['Transmission Weight'].default_value==1.
    ior = optics['IOR'].default_value
    assert abs(ior-1.49) < 1e-5

    # Trace the perimeter as well as the centre of every emitter through
    # both parallel surfaces, including the lateral shift from refraction.
    paths = 0
    for poly in mesh.polygons:
        if not mats[poly.material_index].get('timed_segment'):
            continue
        assert poly.normal.y < -.999 and abs(poly.center.y-hi.y-.00375) < 1e-5
        _, _, i, gap = tree.ray_cast(poly.center+Vector((0,.00002,0)), (0,1,0))
        assert mats[mesh.polygons[i].material_index].name=='room_clock_mask' and 0 < gap < .001
        for angle in ANGLES:
            a = radians(angle)
            t = asin(sin(a)/ior)
            air, acrylic = (Vector((sin(x),-cos(x),0)) for x in (a,t))
            for pt in [poly.center, *(points[k] for k in poly.vertices)]:
                for direction, surface in ((air,hi.y),(acrylic,lo.y)):
                    pt, _, i, _ = tree.ray_cast(pt+direction*.00002, direction)
                    assert pt and abs(pt.y-surface) < 1e-5, (angle, i, pt)
                    assert mats[mesh.polygons[i].material_index].name=='room_clock_lens'
                assert tree.ray_cast(pt+air*.00002, air, .35)[0] is None, (angle, pt)
                paths += 1
    assert paths
    print(f'{len(mesh.loop_triangles)} triangles, {paths} unobstructed paths through 4 mm PMMA')


def timing(scene, mesh):
    # Decode the face positions as a conventional seven-segment bit mask.
    # This does not depend on the order or names of the shared materials.
    masks = (63,6,91,79,102,109,125,7,127,111)
    offsets = (-.166, -.065, .065, .166)
    layout = ((0,2),(1,1),(1,-1),(0,-2),(-1,-1),(-1,1),(0,0))
    bars, dots = {}, []
    for p in mesh.polygons:
        mat = mesh.materials[p.material_index]
        if not mat.get('timed_segment'):
            continue
        shader = bsdf(mat)
        r,g,b,_ = shader['Emission Color'].default_value
        assert r > .8 and max(g,b) < .02
        strength = shader['Emission Strength']
        x,_,z = p.center-CENTER
        if abs(x) < .01:
            dots.append(strength)
        else:
            j = min(range(4), key=lambda i: abs(x-offsets[i]))
            bit = layout.index((round((x-offsets[j])/.031), round(z/.026)))
            assert (j,bit) not in bars
            bars[j,bit] = strength
    assert len(bars)==28 and len(dots)==2
    for take, hour in enumerate(HOURS):
        expected = [masks[int(c)] for c in digits(hour)]
        for frame in range(180*take+1, 180*take+181):
            scene.frame_set(frame)
            actual = [0]*4
            for (j,bit), strength in bars.items():
                value = strength.default_value
                assert value==0 or .8 < value < .85, (frame, value)
                if value:
                    actual[j] |= 1<<bit
            assert actual==expected and all(d.default_value>.8 for d in dots), (frame, actual)
    print('Checked every frame of', ' '.join(digits(h) for h in HOURS))


def render(scene, folder):
    import _cycles
    folder.mkdir(parents=True, exist_ok=True)
    scene.world = bpy.data.worlds.new('Diffuse room light')
    if bpy.app.version < (5,0):
        scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.065,.065,.07,1.)
    camera = bpy.data.cameras.new('Clock')
    camera.type = 'ORTHO'
    scene.camera = bpy.data.objects.new('Clock',camera)
    scene.collection.objects.link(scene.camera)
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = getattr(_cycles, 'with_openimagedenoise', True)
    scene.cycles.max_bounces = 5
    scene.cycles.transmission_bounces = 3
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 2.25
    scene.render.resolution_percentage = 100
    scene.render.resolution_y = 208
    scene.frame_set(1)
    for angle in ANGLES:
        a = radians(angle)
        camera.ortho_scale = .38 if angle else .65
        scene.render.resolution_x = round(800*camera.ortho_scale)
        scene.camera.location = CENTER + Vector((sin(a),-cos(a),0))*2
        scene.camera.rotation_euler = (CENTER-scene.camera.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = str(folder/f'clock-{angle:+d}.png')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base_palette()
    scene = bpy.context.scene
    sample = wall(1)
    inspect(sample.data)
    bpy.data.objects.remove(sample, do_unlink=True)
    detail = wall(0)
    inspect(detail.data)
    timing(scene, detail.data)
    if '--' in sys.argv:
        render(scene, Path(sys.argv[sys.argv.index('--')+1]).resolve())
