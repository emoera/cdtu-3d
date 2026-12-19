"""Check the actual Blender animation against the campus traffic planner.

blender -b --factory-startup -t 2 --python-exit-code 1 -P tools/verify_traffic_blend.py -- file.blend [more.blend ...]

Reads packed live-traffic scenes without running scripts or saving changes.
Checks every keyed channel at every frame, then samples the dependency graph
around route joins, stops and turns and measures tread contact with asphalt.
Use --legacy-campus only for the original flat eight-column campus clocks.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import mobility


def curves(obj):
    """Single-slot animated objects in Blender 4.3 and later layered actions."""
    animation = obj.animation_data
    if not animation or not animation.action:
        return []
    action = animation.action
    if not getattr(action, 'is_action_layered', False):
        return list(action.fcurves)
    if not animation.action_slot:
        return []
    return [curve for layer in action.layers for strip in layer.strips
            if (bag := strip.channelbag(animation.action_slot)) for curve in bag.fcurves]


def asphalt_tree(scene):
    """Use the real road triangles, including the municipal Yibin extension."""
    verts, faces = [], []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        slots = {i for i, slot in enumerate(obj.material_slots) if slot.name in ('asphalt', 'ut_asphalt')}
        if slots:
            mesh = obj.data
            start = len(verts)
            verts.extend(obj.matrix_world @ v.co for v in mesh.vertices)
            faces.extend(tuple(start+i for i in p.vertices)
                         for p in mesh.polygons if p.material_index in slots)
    assert faces, 'Missing asphalt'
    return BVHTree.FromPolygons(verts, faces)


def plan_check(scene, legacy):
    text = bpy.data.texts.get('路面交通 · 路径与停让.json')
    assert text, 'Expected a scene built with live traffic'
    embedded = json.loads(text.as_string())
    source = mobility.network(scene['campus'])
    assert embedded['campus'] == source['campus'] and embedded['version'] == source['version']
    if legacy:
        assert all(len(lane['table'][0]) == 8 for lane in embedded['lanes'])
        source['lanes'] = [lane for lane in source['lanes'] if not lane['id'].startswith('town-')]
    assert len(embedded['lanes']) == len(source['lanes'])
    for lane, original in zip(embedded['lanes'], source['lanes']):
        for key in original:
            if key in ('phases', 'table'):
                actual, expected = np.asarray(lane[key]), np.asarray(original[key])
                if key == 'table' and actual.shape[1] == 8 and expected.shape[1] == 9:
                    # Original eight-column flat-road clocks imply zero slope.
                    actual = np.column_stack((actual, np.zeros(len(actual))))
                assert actual.shape == expected.shape, (lane['id'], key, actual.shape, expected.shape)
                assert np.allclose(actual, expected, rtol=0, atol=1.e-6), (lane['id'], key)
            else:
                assert lane[key] == original[key], (lane['id'], key)
        assert len(lane['actors']) == lane['count'] == len(lane['phases'])
        # Check every lap join, including lanes with no crossing during this clip.
        lap = lane['table'][-1][1]
        seam = mobility.sample(lane, lap + np.array([-.001, 0., .001]))
        assert np.linalg.norm(seam['xyz'][-1]-seam['xyz'][0]) < .05, lane['id']
        for key, limit in [('s', .05), ('yaw', .01), ('speed', .01)]:
            assert np.ptp(seam[key]) < limit, (lane['id'], key)
    return embedded


def check_driver(mesh):
    """Check the actual batched mesh once per car model, in the cabin frame."""
    verts = [v.co for v in mesh.vertices]
    parts = defaultdict(list)
    for p in mesh.polygons:
        parts[mesh.materials[p.material_index].name].append(p)

    def tree(polys):
        assert polys, mesh.name
        return BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in polys])

    glass = [p for m in parts if m.startswith('yb_autoglass_') for p in parts[m]]
    driver = [p for m in parts if m.startswith('commute_') for p in parts[m]]
    assert not tree(driver).overlap(tree(glass)), (mesh.name, 'driver through glass')
    scalp = [verts[i] for i in {j for p in parts['commute_hair'] for j in p.vertices}]
    x = .5*(min(v.x for v in scalp)+max(v.x for v in scalp))
    y = min(v.y for v in scalp)
    roof = tree(glass + parts[mesh.materials[mesh.polygons[0].material_index].name])
    heights = [roof.ray_cast(p, (0, 0, 1), 1.)[3] for p in scalp]
    assert all(h is not None and h > .015 for h in heights), (mesh.name, 'headroom')
    rim = tree([p for p in parts['black'] if p.center.y < y-.15 and abs(p.center.x-x) < .20])
    sleeves = tree(parts['commute_jacket'] + parts['commute_cuff'])
    for side in (-1, 1):
        hand = tree([p for p in parts['commute_skin']
                     if p.center.y < y-.15 and (p.center.x-x)*side > 0])
        assert hand.overlap(rim) and hand.overlap(sleeves), (mesh.name, 'loose hand', side)
    return min(heights)


def smooth(values):
    padded = np.pad(values, 2, mode='edge')
    return np.convolve(padded, [.08, .23, .38, .23, .08], mode='valid')


def movements(name, spec, travel):
    """Predict local poses, integrating the different distances of each tyre."""
    s, k, v = travel['s'], travel['bend'], travel['speed']
    radius, track, (front, rear) = spec['radius'], spec['track'], spec['axles']
    assert radius > 0 and track >= 0 and front < 0 < rear
    bike = track == 0
    bank = smooth(np.arctan(k*v*v/9.81) if bike else -k*v*v*.010)
    pitch = smooth(-.0045*np.clip(travel['accel'], -2.4, 1.8))
    yield name, travel['xyz'], (travel['slope'], bank if bike else 0, travel['yaw'])
    yield name+'_body', (0, 0, 0), (0, 0, 0) if bike else (pitch, bank, 0)
    for tag, y in [('F', front), ('R', rear)]:
        for side, x in ([('C', 0.)] if bike else [('L', track/2), ('R', -track/2)]):
            # Unit forward travel at the rear axle centre. On a bend the
            # inner wheel covers less ground, and front tyres steer tangentially.
            along = 1-k*x
            across = k*(rear-front) if tag == 'F' else 0.
            angle = np.arctan2(across, along)
            rate = np.hypot(along, across)/radius
            delta = np.diff(s)*(rate[1:]+rate[:-1])/2
            assert delta.min() >= -1.e-4 and delta.max() < np.pi, (name, tag, side)
            yield name+'_'+tag+side, (x, y, radius), (np.r_[0., delta.cumsum()], 0, angle)


def check_curves(obj, frames, loc, rot, wheel, worst):
    """Compare unwrapped angles. A missing full wheel revolution must fail."""
    channels = {(c.data_path, c.array_index): c for c in curves(obj)}
    for path, array in [('location', loc.T), ('rotation_euler', rot.T)]:
        for axis, expected in enumerate(array):
            c = channels.pop((path, axis), None)
            if c is None:
                actual = getattr(obj, path)[axis]
            else:
                assert not c.mute and not c.modifiers, (obj.name, path)
                assert all(k.interpolation == 'LINEAR' for k in c.keyframe_points), obj.name
                actual = np.fromiter(map(c.evaluate, frames), float, count=len(frames))
            error = np.abs(actual-expected)
            # Angles remain in radians, including wheel spins above 1000
            # radians. Allow sub-millimetre differences after key reduction.
            field, tol = 'translation_m', .0005
            if path == 'rotation_euler':
                if wheel:
                    field, tol = ('spin_rad', .001) if axis == 0 else ('steer_rad', .0002)
                elif obj.parent:
                    field = 'suspension_rad'
                else:
                    field = ('slope_rad', 'bank_rad', 'yaw_rad')[axis]
            peak = float(error.max())
            worst[field] = max(worst[field], peak)
            assert peak < tol, (obj.name, path, axis, int(frames[error.argmax()]), peak)
    assert not channels, (obj.name, list(channels))


def evaluate(scene, objects, samples, poses, worst):
    """Check composed world transforms and actual lowest vertices on the road."""
    road = asphalt_tree(scene)
    vertices = {}
    gaps = []
    for i in sorted(samples):
        scene.frame_set(scene.frame_start+i)
        graph = bpy.context.evaluated_depsgraph_get()
        roots = {}
        for name, (parent, loc, rot, wheel) in poses.items():
            angles = Euler(rot[i], 'XYZ' if parent else 'YXZ')
            local = Matrix.Translation(loc[i]) @ angles.to_matrix().to_4x4()
            obj = objects[name].evaluated_get(graph)
            expected = roots[parent] @ local if parent else local
            if not parent:
                roots[name] = expected
            error = float(np.max(np.abs(np.asarray(obj.matrix_world)-np.asarray(expected))))
            worst['matrix'] = max(worst['matrix'], error)
            assert error < .001, (name, scene.frame_current, 'world matrix', error)
            if not wheel:
                continue
            key = obj.data.name
            if key not in vertices:
                vertices[key] = np.array([v.co[:] for v in obj.data.vertices])
            points = vertices[key]
            transform = np.asarray(obj.matrix_world)
            low = points[np.argmin(points @ transform[2, :3])]
            x, y, z = transform[:3, :3] @ low + transform[:3, 3]
            hit, normal, _, _ = road.ray_cast((x, y, z+.1), (0., 0., -1.), .2)
            assert hit is not None, (name, scene.frame_current, 'off asphalt', x, y, z)
            gap = float(z-hit.z)
            # The car pitches with the road, but the axle does not bank with
            # the 0.8% cross slope in the university district. Project one
            # half-track onto the actual asphalt normal to isolate this term.
            axle = roots[parent].col[0].xyz
            cross = float(loc[i, 0]*normal.dot(axle)/normal.z)
            error = abs(gap-cross)
            worst['cross_slope_m'] = max(worst['cross_slope_m'], abs(cross))
            worst['tread_residual_m'] = max(worst['tread_residual_m'], error)
            # The remaining gap is mostly the polygonal rolling surface.
            assert abs(cross) < .007 and error < .003, (name, scene.frame_current, gap, cross)
            gaps.append(gap)
    return len(gaps), [min(gaps), max(gaps)]


def verify(path, legacy=False):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    plan = plan_check(scene, legacy)
    objects = {o.name: o for o in scene.objects if o.name.startswith('Trip_')}
    frames = range(scene.frame_start, scene.frame_end+1)
    seconds = np.arange(len(frames))*scene.render.fps_base/scene.render.fps
    assert len(frames) > 1
    samples = set(np.linspace(0, len(frames)-1, 13, dtype=int).tolist())
    worst = defaultdict(float)
    poses = {}
    headroom = {}
    actors = wheels = joins = parked = 0
    for lane in plan['lanes']:
        duration = lane['table'][-1][1]
        for actor, phase in zip(lane['actors'], lane['phases']):
            name = actor['name']
            spec = plan['specs'][actor['model']]
            root = objects[name]
            assert root['model'] == actor['model'] and root['route'] == lane['id']
            assert abs(root['start_s']-phase) < .0001
            assert (spec['track'] == 0.) == (lane['kind'] == 'bike')
            if spec['track']:
                mesh = objects[name+'_body'].data
                if mesh.name not in headroom:
                    headroom[mesh.name] = check_driver(mesh)
            time = seconds+phase
            shot = mobility.sample(lane, time)
            if np.any(shot['slope']):
                samples.add(int(np.argmax(abs(shot['slope']))))
                samples.add(int(np.argmin(abs(shot['slope']))))
            assert np.max(np.abs(np.diff(shot['yaw']))) < .1, name
            assert np.max(np.linalg.norm(np.diff(shot['xyz'], axis=0), axis=1)) < 1., name
            seams = np.flatnonzero(np.diff(np.floor(time/duration)))
            for i in seams:
                samples.update(range(max(0, int(i)-1), min(len(frames), int(i)+3)))
            joins += len(seams)
            stops = np.flatnonzero(shot['speed'] == 0.)
            if len(stops):
                samples.add(int(stops[len(stops)//2]))
                parked += 1
            samples.add(int(np.argmax(np.abs(shot['bend'])*shot['speed']**2)))
            for part, xyz, euler in movements(name, spec, shot):
                obj = objects[part]
                parent = name if part != name else None
                assert obj.parent == (root if parent else None), part
                modes = ('XYZ',) if parent else ('YXZ', 'XYZ')
                assert not obj.hide_render and obj.rotation_mode in modes, part
                assert obj.type == ('MESH' if parent else 'EMPTY'), part
                assert part not in poses, part
                wheel = bool(parent and not part.endswith('_body'))
                loc = np.broadcast_to(xyz, (len(frames), 3))
                rot = np.column_stack([np.broadcast_to(a, len(frames)) for a in euler])
                check_curves(obj, frames, loc, rot, wheel, worst)
                poses[part] = (parent, loc, rot, wheel)
                wheels += int(wheel)
            actors += 1
    assert poses.keys() == objects.keys()
    count, gap = evaluate(scene, objects, samples, poses, worst)
    report = dict(file=path.name, blender=bpy.app.version_string, campus=plan['campus'],
                  legacy_campus=legacy, car_models=len(headroom), min_headroom_m=min(headroom.values()),
                  lanes=len(plan['lanes']), actors=actors, wheels=wheels, frames=len(frames),
                  route_joins=int(joins), actors_stopping=parked, evaluated_frames=len(samples),
                  tyre_samples=count, tread_gap_m=gap, max_errors=dict(worst))
    print('Traffic OK', json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--legacy-campus', action='store_true')
    parser.add_argument('files', nargs='+', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    for file in args.files:
        verify(file, args.legacy_campus)
