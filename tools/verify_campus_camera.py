"""Check the edit in Python or sample the actual, animated campus in Blender.

    python tools/verify_campus_camera.py
    blender -b CDTU-Pidu.blend -t 1 --python-exit-code 1 \
        -P tools/verify_campus_camera.py -- --campus pidu --step 12
"""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import campus_cinema as cine

# Subject anchors are in the same building coordinates as the shot. They
# are separate from the optical axis, e.g. the clock sits above centre.
_SEAL = (0, -29.05, 19.73)
_CLOCK = (0, -21.26, 42.08)
_SUBJECTS = {
    ('yibin', 1): (_SEAL, '图书馆'),
    ('yibin', 241): ((2, -271.45, 1.43), '大学路校门'),
    ('yibin', 337): (_SEAL, '图书馆'),
    ('yibin', 601): ((0, 29, 20.7), '图书馆'),
    ('pidu', 1): ((0, -232.35, 2.19), '中信大道主校门|成都工業學院'),
    ('pidu', 109): (_CLOCK, '图书馆'),
    ('pidu', 325): ((0., -19.485, 8.45), '长虹会堂'),
    ('pidu', 433): ((0, 16.1, 6.04), '长虹会堂'),
    ('pidu', 541): (_CLOCK, '图书馆'),
}


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _unit(a, b):
    d = math.dist(a, b)
    _require(d > .25, 'Aim too close to camera')
    return tuple((y-x)/d for x, y in zip(a, b))


def motion(campus):
    """Every frame, excluding the jump between two different shots."""
    previous = 0
    for shot in cine.shots(campus):
        _require(shot.start == previous+1 and shot.end > shot.start, shot.name)
        previous = shot.end
        vmax = wmax = 0.
        for f in range(shot.start, shot.end+1):
            eye, target, lens = cine.pose(campus, f)
            exposure, lights = cine.lighting(campus, f)
            values = (*eye, *target, lens, exposure, *(v for lamp in lights for v in lamp))
            _require(all(map(math.isfinite, values)) and lens == shot.lens, f)
            direction = _unit(eye, target)
            _require(abs(direction[2]) < .999, f'Vertical singularity at {f}')
            if f > shot.start:
                vmax = max(vmax, math.dist(last, eye)*cine.FPS)
                angle = 2*math.asin(min(1., math.dist(axis, direction)/2))
                wmax = max(wmax, math.degrees(angle)*cine.FPS)
                mid = cine.pose(campus, f-.5)[0]
                _require(math.dist(mid, last) < .6, f'Subframe jump at {f}')
            last, axis = eye, direction
        _require(vmax < 25 and wmax < 24, f'{shot.name} excessive motion')
        print(f'{campus} {shot.start:3d}–{shot.end:3d} {shot.name} '
              f'{shot.lens:g} mm  peak {vmax:.2f} m/s  {wmax:.2f} deg/s', flush=True)
    _require(previous == 720 and cine.FPS == 24, 'Wrong length or frame rate')


def scene_check(campus, step):
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    _require(abs(scene.render.fps/scene.render.fps_base-cine.FPS) < .0001,
             'Incorrect time base for vehicle animation')
    problems = []
    up = Vector((0, 0, 1))
    for shot in cine.shots(campus):
        first, last = shot.start, shot.end
        frames = sorted(set(range(first, last+1, step)) | {last, (first+last)//2})
        depths, widths, margins, actor_path = [], [], [], []
        rays = 0
        for f in frames:
            scene.frame_set(f)
            graph = bpy.context.evaluated_depsgraph_get()
            a, b, lens = cine.pose(campus, f)
            eye, aim = Vector(a), Vector(b)
            axis = (aim-eye).normalized()
            right = axis.cross(up).normalized()
            top = right.cross(axis)
            tag = f'{campus} {shot.name} {f}'

            def cast(start, direction, distance):
                nonlocal rays
                rays += 1
                hit, point, _, _, obj, _ = scene.ray_cast(
                    graph, start, direction.normalized(), distance=distance)
                if hit:
                    return obj.name.replace(' ', ''), (point-start).length
                return '', distance

            def project(point):
                v = point-eye
                depth = v.dot(axis)
                _require(depth > 0, f'{tag} subject behind camera')
                return (.5 + lens*v.dot(right)/(36*depth),
                        .5 - lens*v.dot(top)/(20.25*depth))

            # Check the moving camera between samples, including four parallel
            # feelers at 16 cm. Do not test straight through a hard cut.
            if f > first:
                travel = eye-prev
                for offset in (Vector(), .16*right, -.16*right, .16*top, -.16*top):
                    name, _ = cast(prev+offset, travel, travel.length)
                    if name:
                        problems.append(f'{tag} travel blocked by {name}')
                        break
            prev = eye

            # Independent of the selected landmark, cover centre and four
            # corners up to one metre ahead for branches, lintels and glass.
            for u, v in ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                direction = axis + right*(u*18/lens) + top*(v*10.125/lens)
                name, distance = cast(eye, direction, 1.0)
                if name:
                    problems.append(f'{tag} foreground {name} at {distance:.2f} m')
                    break

            if shot.actor:
                actor = scene.objects[shot.actor]
                pt = actor.matrix_world.translation.copy()
                actor_path.append(pt)
                target, expected = pt+.75*up, shot.actor
                body = scene.objects[shot.actor+'_body']
                corners = [project(body.matrix_world @ Vector(p)) for p in body.bound_box]
                xs, ys = zip(*corners)
                widths.append(max(xs)-min(xs))
                if (min(*xs, *ys) < 0 or max(*xs, *ys) > 1
                        or not .32 <= widths[-1] <= .85):
                    problems.append(f'{tag} car box {min(xs):.2f}..{max(xs):.2f}, '
                                    f'{min(ys):.2f}..{max(ys):.2f}')
            elif (campus, first) in _SUBJECTS:
                anchor, expected = _SUBJECTS[campus, first]
                target = Vector(cine._world(shot.basis, anchor))
            else:
                # In the atrium the view tilts continuously from the first
                # storey to the skylight. All galleries are one library mesh.
                target, expected = aim, '图书馆'
            x, y = project(target)
            margins.append(min(x, 1-x, y, 1-y))
            if margins[-1] < .025:
                problems.append(f'{tag} landmark at ({x:.3f}, {y:.3f})')
            name, distance = cast(eye, target-eye, 1500)
            depths.append(distance)
            if not any(name.startswith(prefix) for prefix in expected.split('|')):
                problems.append(f'{tag} expected {expected}, saw {name} at {distance:.2f} m')

            if (campus, first) == ('pidu', 325):
                # The rightmost character can disappear into the camphor
                # canopy while both the central letter and doorway stay clear.
                for xx in (-4.21, -2.85, -.95, .95, 2.85):
                    for zz in (8.01, 8.85):
                        p = Vector(cine._world(shot.basis, (xx, -19.485, zz)))
                        name, distance = cast(eye, p-eye, 100)
                        if not name.startswith(expected):
                            problems.append(f'{tag} lettering obstructed by {name}')

        report = (f'{campus} {first:3d}  samples={len(frames)}  rays={rays}  '
                  f'min subject margin={min(margins):.1%}  depth={min(depths):.2f}'
                  f'..{max(depths):.2f} m')
        if widths:
            travelled = sum((q-p).length for p, q in zip(actor_path, actor_path[1:]))
            if travelled < 15:
                problems.append(f'{shot.actor} moved only {travelled:.2f} m')
            report += (f'  {shot.actor} {travelled:.2f} m  '
                       f'body box width={min(widths):.1%}..{max(widths):.1%}')
        print(report, flush=True)
    _require(not problems, '\n'.join(problems))


def main():
    blender = 'bpy' in sys.modules
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campus', choices=cine.CAMPUSES, required=blender)
    parser.add_argument('--step', type=int, default=12, choices=range(1, 25))
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    for campus in ((args.campus,) if args.campus else cine.CAMPUSES):
        motion(campus)
        if blender:
            scene_check(campus, args.step)
    print('PASS', 'motion and scene' if blender else 'motion only')


if __name__ == '__main__':
    main()
