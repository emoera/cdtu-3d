"""Review three independent five-second walks in the assembled Yibin model.

    blender -b -t 2 --python-exit-code 1 -P tools/yibin_room_track.py -- \
        --check-only --out /tmp/rooms --save-copy /tmp/rooms/walks.blend
    blender -b -P tools/yibin_room_track.py -- --view library --metal \
        --width 1152 --samples 32 --start 49 --end 72 --out /tmp/rooms

Each room gets a separate 120-frame scene at 24 fps, a track.json audit and
optionally <view>/<view>-####.png. The default render covers the middle second.
All 120 frames are checked even when rendering only part of the walk.
Use --view both for the original activity and Tongbo pair.
"""
import argparse
import json
import sys
from math import atan2, cos, degrees, hypot, pi, sin, tau
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yibin_inside import ROOT, atrium_focus, camera_pose, check_roof_light, configure, meter

FPS = 24
FRAMES = 5 * FPS
VIEWS = ('activity', 'tongbo', 'library')


def walk(item, wing):
    """Travel between the two standing views, panning independently of position."""
    first, target, _, _ = camera_pose(item, False)
    last, window, _, _ = camera_pose(item, True)
    start, finish = Vector(first), Vector(last)
    a, b = Vector(target) - start, Vector(window) - finish
    sideways = Vector((finish.y - start.y, start.x - finish.x, 0)).normalized()
    # Both wings are rotated about Z. Keeping the local yaw unwrapped avoids
    # a 360-degree jump when crossing the world-space +/- pi boundary.
    heading = wing.matrix_world.to_euler().z
    for frame in range(1, FRAMES + 1):
        u = (frame - 1) / (FRAMES - 1)
        t = .8 * u + .2 * u * u * (3 - 2 * u)
        # Small residual of a stabilized walking rig, fading at both stills.
        phase = tau * .73 * (frame - 1) / FPS
        envelope = sin(pi * u)**2
        point = start.lerp(finish, t) + sideways * (.007 * envelope * sin(phase))
        point.z += .003 * envelope * sin(2 * phase + .4)
        yaw = (1 - t) * atan2(-a.x, a.y) + t * atan2(-b.x, b.y)
        pitch = (1 - t) * atan2(a.z, hypot(a.x, a.y)) + t * atan2(b.z, hypot(b.x, b.y))
        yield frame, wing.matrix_world @ point, (pi / 2 + pitch, 0., heading + yaw)


def install(source, item, args, folder):
    scene = source.copy()
    scene.name = '室内漫游 · ' + item['name']
    bpy.context.window.scene = scene
    wing = scene.objects[item['name']]
    if not wing.parent or wing.parent.get('source_id') != item['id']:
        raise ValueError('Wrong building in saved campus: ' + item['name'])
    scene.timeline_markers.clear()
    scene.frame_start, scene.frame_end, scene.frame_step = 1, FRAMES, 1
    scene.render.fps, scene.render.fps_base = FPS, 1.
    configure(scene, args)
    scene.render.use_sequencer = False
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .5
    scene.render.motion_blur_position = 'CENTER'
    scene.render.filepath = str(folder / (item['kind'] + '-####.png'))
    meter(scene, item['kind'], args.exposure)
    pull = item['kind'] == 'library' and args.exposure is None
    if pull and scene.animation_data and scene.animation_data.action:
        scene.animation_data.action = scene.animation_data.action.copy()
    # The packed compositor's Render Layers node explicitly names the movie
    # scene. Rebind a private copy so it cannot render the aerial camera.
    if source.compositing_node_group:
        tree = source.compositing_node_group.copy()
        scene.compositing_node_group = tree
        for node in tree.nodes:
            if node.type == 'R_LAYERS':
                node.scene = scene
        from photography import sheltered_surfaces
        sheltered_surfaces(scene, atrium=item['kind']=='library')
        scene.render.use_compositing = True

    lens = bpy.data.cameras.new(scene.name)
    lens.sensor_fit, lens.sensor_width = 'HORIZONTAL', 36.
    lens.lens = camera_pose(item, False)[2]
    lens.clip_start, lens.clip_end = .025, 8500.
    lens.dof.use_dof = True
    lens.dof.focus_distance = 3.25 if item['kind'] == 'tongbo' else 4.65
    lens.dof.aperture_fstop, lens.dof.aperture_blades = 3.2, 9
    cam = bpy.data.objects.new(scene.name, lens)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for frame, location, rotation in walk(item, wing):
        if item['kind']=='library':
            lens.dof.focus_distance = atrium_focus((frame-1)/(FRAMES-1))
            lens.keyframe_insert(data_path='dof.focus_distance', frame=frame)
        if pull:
            meter(scene, item['kind'], None, (frame-1)/(FRAMES-1))
            scene.keyframe_insert(data_path='view_settings.exposure', frame=frame)
        cam.location, cam.rotation_euler = location, rotation
        cam.keyframe_insert(data_path='location', frame=frame)
        cam.keyframe_insert(data_path='rotation_euler', frame=frame)
    # Bake subframe motion for a centred 180-degree shutter.
    animation = cam.animation_data
    curves = animation.action.layers[0].strips[0].channelbag(animation.action_slot).fcurves
    for curve in curves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    scene.frame_set(1)
    return scene, wing


def nearby_meshes(scene, midpoint):
    """Broad phase for each walk. The full standing volume fits inside 2.2 m."""
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.evaluated_get(graph)
        inv = mesh.matrix_world.inverted_safe()
        local = inv @ midpoint
        radius = 2.2 * max(inv.to_scale())
        bounds = mesh.bound_box
        if (all(a - radius <= x <= b + radius for a, x, b in zip(bounds[0], local, bounds[6]))
                and mesh.closest_point_on_mesh(local, distance=radius)[0]):
            yield obj


def landmarks(wing, item, start, aim, level):
    if item['kind'] == 'library':
        # Opposite sides of the 3F and 4F fascias remain in frame throughout
        # the tilt from the entrance display to the skylight.
        from yibin_atrium import PITCH, RADIUS, levels
        floors = levels(item['size'][2])
        # Aim into the faces, away from shared edges at the radial divisions.
        # Both halves and whole multiples of PITCH are now panel edges
        # in the denser mesh. Keep the probe inside the same physical panel.
        a, b = 69.375 * PITCH, 25.375 * PITCH
        r = RADIUS - .04
        near = Vector((r*cos(a), r*sin(a), floors[2]-.55))
        far = Vector((r*cos(b), r*sin(b), floors[3]-.55))
        return (near, far), ('lib_honey', 'lib_honey')
    # Track a bottle and a distant surface (board or stair rail). Their
    # relative screen motion tests depth as well as the camera projection.
    if item['kind'] == 'tongbo':
        bottle = Vector((5.129, -28.481, level + .87))
        background = 'room_chalk'
    else:
        from yibin_lake_section import GLASS_CENTRE
        bottle = Vector((GLASS_CENTRE-1.497, -18.67, level + .315))
        background = 'glass_room0'
    # The flask's finish can vary with the detailed model. Identify its
    # barrel by its 37 mm radius, then follow the same material throughout.
    hit, point, _, face = wing.ray_cast(start, bottle - Vector(start))
    if not hit or abs((point - bottle).length - .037) > .004:
        raise ValueError('Missing foreground bottle')
    surfaces = (wing.data.materials[wing.data.polygons[face].material_index].name, background)
    hit, far, _, _ = wing.ray_cast(start, Vector(aim) - Vector(start))
    if not hit:
        raise ValueError('Missing first-view landmark')
    return (bottle, far), surfaces


def check(scene, wing, item):
    """Probe the evaluated camera, floor, body space and two fixed depth planes."""
    start, aim, _, level = camera_pose(item, False)
    end = camera_pose(item, True)[0]
    world = wing.matrix_world.copy()
    inv = world.inverted()
    centre = Vector(start).lerp(Vector(end), .5)
    centre.z = level + .95
    nearby = list(nearby_meshes(scene, world @ centre))
    if wing not in nearby:
        raise RuntimeError('No room geometry in the walking corridor')
    targets, surfaces = landmarks(wing, item, start, aim, level)
    atrium = item['kind'] == 'library'
    cam = scene.camera
    # Enclose the entire near plane, including the corners of the 16 mm view.
    near_radius = cam.data.clip_start * max(
        v.length / abs(v.z) for v in cam.data.view_frame(scene=scene))
    records = []
    steps, turns = [], []
    previous = previous_direction = None
    for frame, expected, angles in walk(item, wing):
        scene.frame_set(frame)
        eye = cam.matrix_world.translation.copy()
        pos = inv @ eye
        where = f'{item["name"]} frame {frame}'
        rotation_error = max(abs(a - b) for a, b in zip(cam.rotation_euler, angles))
        if (eye - expected).length > .0001 or rotation_error > .00001:
            raise ValueError(f'{where}: camera bake mismatch')
        direction = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
        if previous is not None:
            steps.append((eye - previous).length * FPS)
            turns.append(degrees(direction.angle(previous_direction)) * FPS)
        previous = eye
        previous_direction = direction
        # Probe the floor at both feet and the centre. Mortar is 6 mm below
        # the granite. A vertical stack of overlapping spheres protects the
        # camera and body, including the back of the operator in the aisle.
        for dx, dy in ((0., 0.), (.18, 0.), (-.18, 0.), (0., .18), (0., -.18)):
            hit, floor, _, face = wing.ray_cast(pos + Vector((dx, dy, 0)), (0, 0, -1), distance=1.7)
            if atrium and hit:
                # Only the 4 mm tile joints expose the stone 20 mm below.
                mat = wing.data.materials[wing.data.polygons[face].material_index].name
                if (mat == 'yb_sand' and abs(floor.z - (level - .02)) < .001
                        and min(abs(v - round(v/.8)*.8) for v in floor.xy) < .0021):
                    continue
                if mat not in ('lib_grey', 'lib_white'):
                    raise ValueError(f'{where}: unexpected floor {mat}')
            if not hit or abs(floor.z - level) > .009:
                raise ValueError(f'{where}: no standing surface at {dx}, {dy}')
        clearance = 10.
        for obj in nearby:
            inverse = obj.matrix_world.inverted()
            for i in range(12):
                probe = world @ Vector((pos.x, pos.y, level + .34 + .12 * i))
                ok, point, _, _ = obj.closest_point_on_mesh(inverse @ probe)
                if not ok or (obj.matrix_world @ point - probe).length < .30:
                    raise ValueError(f'{where}: collision with {obj.name}')
            ok, point, _, _ = obj.closest_point_on_mesh(inverse @ eye)
            if ok:
                clearance = min(clearance, (obj.matrix_world @ point - eye).length)
        if clearance <= near_radius:
            raise ValueError(f'{where}: obstructed near clip plane')
        uv = []
        for target, material in zip(targets, surfaces):
            hit, point, _, face = wing.ray_cast(pos, target - pos)
            if (not hit or (point - target).length > .05
                    or wing.data.materials[wing.data.polygons[face].material_index].name != material):
                raise ValueError(f'{where}: obscured {material}')
            x, y, depth = world_to_camera_view(scene, cam, world @ target)
            if not (cam.data.clip_start < depth < cam.data.clip_end
                    and .03 < x < .97 and .03 < y < .97):
                raise ValueError(f'{where}: {material} out of frame')
            uv.append((x, y))
        records.append({'frame': frame, 'focus_m': scene.camera.data.dof.focus_distance,
                        'exposure_ev': scene.view_settings.exposure,
                        'eye_m': tuple(eye), 'clearance_m': clearance,
                        'near_uv': uv[0], 'far_uv': uv[1]})
    parallax = abs((records[-1]['near_uv'][0] - records[-1]['far_uv'][0])
                   - (records[0]['near_uv'][0] - records[0]['far_uv'][0]))
    # The atrium tilt covers 69 degrees in five seconds. Check the final
    # optical axis reaches real glazing through every gallery opening.
    if atrium:
        hit, point, _, face = wing.ray_cast(pos, inv.to_3x3() @ direction)
        if (not hit or point.z <= item['size'][2]
                or wing.data.materials[wing.data.polygons[face].material_index].name != 'yb_glasscap'):
            raise ValueError('Library skylight missing from the final view')
    turn_limit = 16 if atrium else 12
    if min(steps) < .3 or max(steps) > .75 or max(turns) > turn_limit or parallax < .03:
        raise ValueError((item['name'], min(steps), max(steps), max(turns), parallax))
    scene.frame_set(1)
    return {
        'room': item['name'], 'fps': FPS, 'frames': FRAMES, 'distance_m': sum(steps) / FPS,
        'max_speed_m_s': max(steps), 'max_turn_deg_s': max(turns),
        'min_eye_clearance_m': min(r['clearance_m'] for r in records),
        'near_plane_radius_m': near_radius,
        'relative_shift_width': parallax, 'surfaces': surfaces, 'samples': records,
    }


def main(args):
    path = args.assembled.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    source = bpy.context.scene
    if source.get('campus') != 'yibin' or source.frame_end != 1440 or len(source.timeline_markers) != 8:
        raise ValueError('Expected the packed eight-shot Yibin campus')
    plan = json.loads((ROOT / 'data/yibin/site.json').read_text(encoding='utf-8'))
    scenes = []
    views = {'all': VIEWS, 'both': ('activity', 'tongbo')}.get(args.view, (args.view,))
    for view in views:
        item = next(b for b in plan['buildings'] if b['kind'] == view)
        folder = args.out.resolve() / view
        folder.mkdir(parents=True, exist_ok=True)
        scene, wing = install(source, item, args, folder)
        check_roof_light(scene, wing, item)
        report = check(scene, wing, item)
        if view == 'library':
            stops = [s['focus_m'] for s in report['samples']]
            if (abs(stops[0]-4.65)>.001 or abs(stops[-1]-36.)>.001
                    or any(not 0 <= (1./a - 1./b) < .0035 for a,b in zip(stops,stops[1:]))):
                raise ValueError('Discontinuity in library focus')
        exposures = [s['exposure_ev'] for s in report['samples']]
        if view == 'library' and args.exposure is None:
            if (abs(exposures[0]-4.76) > 1e-4 or abs(exposures[-1]-1.86) > 1e-4
                    or any(not 0 <= a-b < .05 for a,b in zip(exposures,exposures[1:]))):
                raise ValueError('Exposure pull did not follow the active camera')
        elif max(exposures)-min(exposures) > 1e-4:
            raise ValueError('Locked exposure changed during a walk')
        (folder / 'track.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        print({k: v for k, v in report.items() if k != 'samples'}, flush=True)
        scenes.append(scene)
    bpy.context.window.scene = source
    if args.save_copy:
        args.save_copy.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_copy.resolve()), copy=True, compress=True)
    if not args.check_only:
        for scene in scenes:
            bpy.context.window.scene = scene
            scene.frame_start, scene.frame_end = args.start, args.end
            bpy.ops.render.render(animation=True, scene=scene.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembled', type=Path, default=ROOT/'build/detail17/CDTU-Yibin.blend')
    parser.add_argument('--out', type=Path, default=ROOT/'build/room-track')
    parser.add_argument('--view', choices=(*VIEWS, 'both', 'all'), default='all')
    parser.add_argument('--width', type=int, default=1024)
    parser.add_argument('--samples', type=int, default=24)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--exposure', type=float, help='lock exposure in stops')
    parser.add_argument('--start', type=int, default=49)
    parser.add_argument('--end', type=int, default=72)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--save-copy', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    if not 1 <= args.start <= args.end <= FRAMES:
        parser.error(f'expected 1 <= start <= end <= {FRAMES}')
    if args.width < 16 or min(args.samples, args.threads) < 1:
        parser.error('expected width >= 16 and positive samples and threads')
    if args.save_copy and (args.save_copy.suffix.lower() != '.blend'
                           or (args.save_copy.exists() and args.save_copy.samefile(args.assembled))):
        parser.error('--save-copy must be a different .blend file')
    main(args)
