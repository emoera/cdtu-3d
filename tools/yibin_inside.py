"""Fixed interior reviews at standing height in the actual Yibin meshes.

    blender -b -t 2 --python-exit-code 1 -P tools/yibin_inside.py -- /tmp/inside

    blender -b -P tools/yibin_inside.py -- /tmp/inside --assembled build/r10/CDTU-Yibin-movie.blend --angle both

Use --view canteen --angle both for the serving counter and the seating area
in the illustrative first-phase refectory. The photos do not locate these rooms.
Use --view library --angle both for the library hall and the view up through
the roof lantern. The default pair of rooms remains compatible with previous
campus builds. Use --metal for Apple Silicon. The assembled review preserves the complete
campus and temporarily replaces only the tested wing mesh with its latest
local build. --saved-wing keeps the original movie mesh and lighting.
Only PNG files are written. No scene is saved.

With --check-only, run clearance and surface probes on the selected --view
without rendering. Without --assembled, the script inspects each isolated
wing with the project's sky, glass and local daylight orientation. Neither
mode uses cutaway walls or hidden camera lights.
"""
import argparse
from contextlib import contextmanager
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import campuskit
import lookdev
import photography
import yibin_facades


def check_roof_light(scene, obj, item):
    """Test the *assembled* roof, including the separate waterproofing mesh.

    Replacing the shell inside an old campus leaves its roof finish intact.
    A ray against obj alone would pass even if that finish covered the dome.
    These points clear the metal rafters on all detailed library meshes.
    """
    if item['kind'] != 'library':
        return
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    height = item['size'][2]
    for x, y in ((-2.039, -2.13), (2.039, -2.13), (3.6, -1.022)):
        origin = obj.matrix_world @ Vector((x, y, 1.81))
        hit, point, _, face, surface, _ = scene.ray_cast(
            deps, origin, (0., 0., 1.), distance=height+4.)
        if not hit:
            raise ValueError(f'No library roof over {(x, y)}')
        material = surface.data.materials[surface.data.polygons[face].material_index]
        local_z = (obj.matrix_world.inverted() @ point).z
        if (surface != obj or local_z < height-.2 or
                not material.get('inside_source', material.name).startswith('yb_glasscap')):
            raise ValueError(f'Library lantern blocked at {(x, y)} by {surface.name} '
                             f'({material.name}, z={local_z:.3f}). Rebuild the entire campus '
                             'including its independent roof finishes.')
    print('Library lantern clear at three assembled-scene probes', flush=True)


def check_interior(obj, item, lod, level):
    """Regress actual visible surfaces and clearances, in local metres."""
    w, d, h = item['size']
    count = 0

    def probe(start, direction, distance=2.):
        nonlocal count
        ok, loc, _, face = obj.ray_cast(start, direction, distance=distance)
        assert ok, (item['name'], 'miss', start)
        count += 1
        m = obj.data.materials[obj.data.polygons[face].material_index]
        return loc, m.get('inside_source',m.name)

    if item['kind']=='library':
        from yibin_atrium import levels
        # Six annular floor edges. All must be open on the hall side, and
        # the skylight must be visible through the full height of the void.
        for i,z in enumerate(levels(h)[1:],2):
            for side in (-1.,1.):
                p, mat = probe((0.,0.,z+.3),(side,0.,0.),15.)
                assert 10.1<abs(p.x)<10.6 and mat=='lib_honey', (i,p,mat)
        for x in (-2.039,2.039):
            p, mat = probe((x,-2.13,1.81),(0.,0.,1.),h+4)
            assert p.z>h-.2, ('occluded roof',p,mat)
    elif item['kind']=='canteen':
        front = -d/2+1.58
        # Clear openings in the three paired swing doors, along the centre
        # aisle, and between the last row of backs and the serving line.
        for x in (-1.92, 0., 1.92):
            for dx in (-.55, 0., .55):
                for z in (.2, 1.61, 2.06):
                    p, _ = probe((x+dx, front-.58, level+z), (0.,1.,0.), 20.)
                    assert p.y > front+14.28, ('entrance blocked', x, p)
        for y in (12.18, 12.82, 13.81):
            for z in (.15, 1.55, 2.10):
                p, _ = probe((-13., front+y, level+z), (1.,0.,0.), 29.)
                assert p.x > 13., ('queue blocked', y, p)
        for x in (-6.49, .62, 8.18):
            for z in (1.18, 1.64):
                p, mat = probe((x, front+13.71, level+z), (0.,1.,0.), 4.)
                if z<1.3:
                    assert p.y > front+15.55, ('serving slot', x, p, mat)
                else:
                    assert mat=='room_dine_guard', ('guard', x, p, mat)
            p, mat = probe((x, front+14.53, level+1.32), (0.,0.,-1.))
            assert abs(p.z-level-.954)<.003 and mat=='room_dine_quartz', ('ledge', p, mat)
        for i in (-1., 1.):
            p, mat = probe((i*4.156, front+1., level+1.35), (0.,-1.,0.))
            assert mat=='room_dine_door', ('outer glazing', p, mat)
            for j in range(5):
                y = front + 1.84 + 2.17*j
                for x in (4.76, 6.96, 10.42, 12.65):
                    for offset, high in ((0., .756), (.547, .449), (-.547, .449), (.697, .933)):
                        p, mat = probe((i*x+.413, y+offset, level+1.24), (0.,0.,-1.))
                        assert abs(p.z-level-high)<.007 and mat=='room_dine_maple', ('table', p, mat)
    elif item['kind']=='tongbo':
        # The middle bay on the fourth floor has three banks of two seats.
        # Sample off-centre to miss the joint in the writing surface.
        for j in (-1,0,1):
            y = -d/2+3.41+j*1.838
            for i in range(3 if lod else 5):
                x = 2.33+i*(1.934 if lod else .967)
                for offset,base in ((0.,.759),(.40,.454)):
                    p, mat = probe((x+offset,y+.083,level+1.23),(0.,0.,-1.))
                    assert abs(p.z-level-base)<.036, ('desk / seat',i,j,p,mat)
        p, mat = probe((1.21,-d/2+3.63,level+1.626),(-1.,0.,0.))
        assert mat=='room_chalk', ('board',p,mat)
    else:
        # Under the external flight the soffit should rise continuously,
        # with inboard guard glass visible from the lobby above the treads.
        radius = min(h*.24,w*.071)
        from yibin_lake_section import SILL, GLASS_CENTRE
        bottom = .642*h-.624*radius
        start = GLASS_CENTRE-.071*w-.706*radius+.75
        for j in range(11):
            t = (j+.37)/11
            x = start+1.217*radius*t
            z = SILL+bottom+(.672*h-bottom)*t
            p, mat = probe((x,-d/2-.93,z-1.26),(0.,0.,1.))
            assert abs(p.z-(z-.765))<.012, ('soffit',p,mat)
            p, mat = probe((x,-d/2+1.1,z+.63),(0.,-1.,0.))
            assert mat in ('glass_room0','silver','steel'), ('guard',p,mat)
    print(item['name'], count, 'interior surface checks passed', flush=True)


class InteriorKit(campuskit.Kit):
    """Give the selected wing private finishes, including its diffuser power.

    In an assembled movie file the same LED material also lights other wings.
    Never rewire those materials while building the temporary detailed mesh.
    """
    def __init__(self, name, lod):
        super().__init__(name, lod=lod)
        self.private = {}

    def define(self, name, hexcolor, rough=.62, metal=0.):
        if not name.startswith(('room_', 'lib_')):
            return super().define(name, hexcolor, rough, metal)
        if name not in self.private:
            m = super().define(name+' · interior review', hexcolor, rough, metal)
            m['inside_source'] = name
            self.private[name] = m
        return self.private[name]

    def mat(self, name):
        if isinstance(name,str) and name in self.private:
            return self.private[name]
        return super().mat(name)


def build_wing(b, item, seed):
    if item['kind']=='library':
        from yibin_landmarks import library
        library(b,*item['size'],item['floors'])
    else:
        yibin_facades.build(b, item['kind'], *item['size'], item['floors'], seed=seed,
                        entrance=item['entry'], courtyard=item['court'])
    obj = b.flush()
    assert not obj.data.validate(), item['name']
    return obj


@contextmanager
def wing(args, item, seed):
    if not args.assembled:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.world = bpy.data.worlds.new('Daylight')
        if bpy.app.version < (5, 0, 0):
            sc.world.use_nodes = True
        campuskit.base_palette()
        obj = build_wing(campuskit.Kit(item['name'], lod=args.lod), item, seed)
        obj.rotation_euler.z = math.radians(item['pose'][2])
        yield obj, args.lod
        return

    sc = bpy.context.scene
    obj = sc.objects.get(item['name'])
    if not obj or obj.type!='MESH' or not obj.parent or obj.parent.get('source_id')!=item['id']:
        raise ValueError('Missing assembled Yibin wing '+item['name'])
    if args.saved_wing:
        if item['kind']=='canteen' and not any(m.name.startswith('room_dine_') for m in obj.data.materials):
            raise ValueError('This saved wing predates the dining hall or uses the Web mesh')
        detailed = any(m.name.startswith(('room_ash', 'room_dine_violet')) for m in obj.data.materials)
        yield obj, 0 if detailed else 1
        return

    # Preserve the surveyed transform, roof objects, trees, lights and the rest
    # of the campus. Only swap mesh data for this one local camera check.
    old = obj.data
    b = InteriorKit('Review '+item['name'], args.lod)
    replacement = build_wing(b, item, seed)
    obj.data = replacement.data
    bpy.data.objects.remove(replacement, do_unlink=True)
    print('Reviewing', item['name'], len(old.loop_triangles), 'saved triangles, LOD', args.lod,
          'temporary mesh', flush=True)
    try:
        yield obj, args.lod
    finally:
        temporary = obj.data
        obj.data = old
        bpy.data.meshes.remove(temporary)
        for m in b.private.values():
            if m.users==0:
                bpy.data.materials.remove(m)


def configure(sc, args):
    sc.render.engine = 'CYCLES'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = args.threads
    sc.cycles.device = 'CPU'
    if args.metal:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type=='METAL'
        if not any(d.use for d in prefs.devices):
            raise RuntimeError('No Metal device for Cycles')
        sc.cycles.device = 'GPU'
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.sample_clamp_direct = 0.
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * .625)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_compositing = False  # animated aerial shutter is for the movie camera
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = bool(args.assembled)


def atrium_focus(fraction):
    """Rack focus in dioptres from the entrance display to the roof ribs.

    The dome is roughly 40 metres above the lens. Bias the far stop towards
    the upper gallery and avoid driving the focus to infinity.
    """
    t=min(1.,max(0.,(fraction-.13)/.76))
    t=t*t*(3.-2.*t)
    return 1./((1.-t)/4.65+t/36.)


def meter(scene, kind, exposure, tilt=0.):
    """Match a standing exposure and pull it down as the roof fills the frame.

    AgX without the exterior high-contrast look keeps the undersides readable.
    Use the same stops at the ends of the walk and at the two fixed stations.
    An explicit --exposure locks the meter, including on an animated camera.
    """
    if kind == 'library':
        scene.view_settings.look = 'None'
        # Smooth operator iris pull between the two physical sight lines.
        u = min(1., max(0., (tilt-.15)/.78))
        default = 4.76 - 2.9 * u*u*(3.-2.*u)
    else:
        default = 2.25
    scene.view_settings.exposure = default if exposure is None else exposure


def camera_pose(item, window):
    _,d,h = item['size']
    if item['kind']=='library':
        from yibin_atrium import GROUND
        level=GROUND
        eye,target=((.08,-4.31,level+1.60),(.08,0.,25.)) if window else (
            (.08,-6.30,level+1.60),(.08,2.,3.4))
        lens=16
    elif item['kind']=='canteen':
        from yibin_refectory import FLOOR
        level = FLOOR
        if window:
            eye = (13.72, -21.41, level+1.60)
            target = (.12, -26.75, level+1.25)
            lens = 21
        else:
            eye = (-.91, -16.93, level+1.60)
            target = (1.89, -15.98, level+1.41)
            lens = 24
    elif item['kind']=='tongbo':
        level = 3*h/item['floors'] + .092
        if window:
            eye = (7.26, -d/2+5.79, level+1.60)
            target = (2.13, -d/2+1.24, level+1.42)
        else:
            eye = (7.26, -d/2+3.09, level+1.60)
            target = (0.12, -d/2+3.49, level+1.40)
        lens = 24
    else:
        from yibin_lake_section import SILL, GLASS_CENTRE
        level = SILL+h*.31+.0015
        if window:
            eye = (1.92, -d/2+6.22, level+1.60)
            target = (-3.94, -d/2+.21, level+2.03)
        else:
            eye = (4.13, -d/2+5.32, level+1.60)
            target = (-6.32, -d/2+4.08, level+1.89)
        eye = (eye[0]+GLASS_CENTRE,*eye[1:])
        target = (target[0]+GLASS_CENTRE,*target[1:])
        lens = 23
    return eye, target, lens, level


def review(args, item, obj, lod, window):
    sc = bpy.context.scene
    kind = item['kind']
    eye, target, lens, level = camera_pose(item, window)
    bpy.context.view_layer.update()
    hit, point, _, face = obj.ray_cast(eye, (0.,0.,-1.), distance=2.)
    assert hit and abs(eye[2]-point.z-1.60)<.002, (kind, eye, point)
    surface = obj.data.materials[obj.data.polygons[face].material_index].name
    origin = obj.matrix_world @ Vector(eye)
    aim = obj.matrix_world @ Vector(target)
    print(kind, len(obj.data.loop_triangles), 'triangles', 'eye', eye, 'target', target,
          'standing on', surface, 'world', tuple(origin), flush=True)
    if args.check_only:
        check_interior(obj, item, lod, level)
        return
    previous = sc.camera
    cam = bpy.data.cameras.new(kind)
    co = bpy.data.objects.new('Interior review', cam)
    sc.collection.objects.link(co)
    co.location = origin
    co.rotation_euler = (aim-origin).to_track_quat('-Z','Y').to_euler()
    sc.camera = co
    cam.lens = lens
    cam.clip_start,cam.clip_end = .025,8500
    if not args.assembled:
        lookdev.apply(sc, 'final', 10.1)
        photography.daylight(sc, 10.1)
        for m in bpy.data.materials:
            if m.name.startswith('glass_room'):
                photography.glass(m)
    # A 36 mm camera on a 23/24 mm lens, metered inside. Give distant
    # objects the same air path as the exterior. Do not reuse the animated
    # film's camera velocities on an independent still.
    prior_tree=getattr(sc,'compositing_node_group',None)
    prior_world=sc.world
    if args.assembled and hasattr(sc,'compositing_node_group'):
        photography.optics(sc)
        photography.sheltered_surfaces(sc, atrium=kind=='library')
        cam.animation_data_clear()
        sc.render.use_compositing=True
    cam.dof.use_dof=True
    cam.dof.focus_distance=3.25 if kind=='tongbo' else 4.65
    if kind=='library':
        cam.dof.focus_distance=atrium_focus(float(window))
    if kind=='canteen' and not window:
        cam.dof.focus_distance=1.46
        cam.dof.aperture_fstop=5.6
    else:
        cam.dof.aperture_fstop=3.2
    cam.dof.aperture_blades=9
    meter(sc, kind, args.exposure, float(window))
    suffix = '-skylight' if kind=='library' else '-window'
    filename = kind+(suffix if window else '')+'.png'
    sc.render.filepath = str(args.out.resolve() / filename)
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        if args.assembled and hasattr(sc,'compositing_node_group'):
            new_tree=sc.compositing_node_group
            sc.compositing_node_group=prior_tree
            sc.render.use_compositing=False
            bpy.data.node_groups.remove(new_tree)
            if sc.world != prior_world:
                temporary=sc.world
                sc.world=prior_world
                if not temporary.users:
                    bpy.data.worlds.remove(temporary)
        sc.camera = previous
        bpy.data.objects.remove(co,do_unlink=True)
        bpy.data.cameras.remove(cam)


def main(args):
    args.out = args.out.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    plan = json.loads((ROOT/'data/yibin/site.json').read_text(encoding='utf-8'))
    if args.assembled:
        path = args.assembled.resolve()
        if Path(bpy.data.filepath).resolve()!=path:
            bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        sc = bpy.context.scene
        if sc.get('campus')!='yibin':
            raise ValueError('Expected the Yibin campus scene')
        if args.frame is not None:
            sc.frame_set(args.frame)
        print('Campus',path,'frame',sc.frame_current,len(sc.objects),'objects',flush=True)
    for i, item in enumerate(plan['buildings']):
        if args.view=='canteen':
            if item['id']!='1280199186':
                continue
        elif item['kind'] not in ((args.view,) if args.view else ('tongbo','activity')):
            continue
        with wing(args,item,100+i) as (obj,lod):
            check_roof_light(bpy.context.scene, obj, item)
            configure(bpy.context.scene,args)
            for window in ((False,True) if args.angle=='both' else (args.angle=='window',)):
                review(args,item,obj,lod,window)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('--assembled', type=Path, nargs='?',
                        const=ROOT/'build/r10/CDTU-Yibin-movie.blend',
                        help='use a saved campus, defaulting to the R10 movie file')
    parser.add_argument('--saved-wing',action='store_true',help='use the untouched mesh in --assembled')
    parser.add_argument('--frame',type=int,help='optional campus lighting and animation frame')
    parser.add_argument('--angle',choices=('original','window','both'),default='original')
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--samples',type=int,default=24)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--width',type=int,default=1024)
    parser.add_argument('--lod',type=int,choices=(0,1),default=0)
    parser.add_argument('--view',choices=('tongbo','activity','library','canteen'))
    parser.add_argument('--exposure',type=float,help='lock exposure in stops')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if args.saved_wing and not args.assembled:
        parser.error('--saved-wing requires --assembled')
    main(args)
