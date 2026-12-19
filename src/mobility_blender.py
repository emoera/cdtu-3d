"""Install a fleet once per scene. Use linked meshes and ordinary editable keys."""
from math import radians
import json

import bpy
import numpy as np

import campuskit as kit
import mobility
import mobility_scooter as scooter
import yibin_saloons as auto
from yibin_vehicles import Finish, _finish

CARS = (
    auto._ROAD[0],
    Finish(auto.COMPACT, '7b9da9', '435a65', electric=True),
    Finish(auto.CROSSOVER, '333d4a', '374650'),
    auto._ROAD[2],
    Finish(auto.LIFTBACK, '25495a', '32424b', electric=True),
    Finish(auto.TOURER, 'dddbd1', '5d6b74'),
    Finish(auto.COMPACT, '892e36', '4b646b'),
    auto._ROAD[1],
    Finish(auto.CROSSOVER, 'e1e1d9', '465d64', electric=True),
)


def _driver(b, car):
    # Align the shoulders with the left seat and both forearms with the rim.
    x = .219 * car.width
    y, z = car.header + .32, car.belt
    near = b.lod < 2
    coat = b.define('commute_jacket', '#506171', .88)
    cuff = b.define('commute_cuff', '#344354', .9)
    hair = b.define('commute_hair', '#2d2826', .87)
    skin = b.define('commute_skin', '#996f59', .76)
    scooter._loft(b, coat, [
        (z-.046, x, y+.01, .16, .096), (z+.089, x, y, .181, .112),
        (z+.155, x, y, .188, .092), (z+.185, x, y-.008, .088, .072),
        (z+.211, x, y-.013, .071, .065), (z+.263, x, y-.016, .051, .05)],
        12 if near else 8, .87, bands={3: cuff, 4: skin})
    if near:
        trousers = b.define('commute_trousers', '#323845', .82)
        scooter._loft(b, coat, [
            (z-.213, x, y-.009, .148, .104), (z-.113, x, y+.006, .159, .096),
            (z-.04, x, y+.009, .161, .096)], 12, .87)
        for s in (-1, 1):
            scooter._tube(b, trousers, [
                (x+s*.079, y+.025, z-.211, .081),
                (x+s*.083, y-.134, z-.219, .077),
                (x+s*.093, y-.356, z-.186, .064),
                (x+s*.091, y-.407, z-.201, .061),
                (x+s*.087, y-.497, z-.362, .048)], 8)
    # Seat-mounted shoulder belt follows the fabric down to the opposite hip.
    scooter._tube(b, 'black', [
        (x+.119, y+.128, z+.164, .023, .003),
        (x+.12, y+.019, z+.183, .023, .003),
        (x+.109, y-.061, z+.185, .023, .003),
        (x+.067, y-.101, z+.15, .024, .003),
        (x-.013, y-.117, z+.092, .025, .003),
        (x-.122, y-.093, z-.005, .024, .003)], 4, axis=(1, 0, -.5))
    # A sloping hairline, a tapered chin and a smooth anonymous profile.
    head = [(.217, -.061, .04, .051, 0), (.243, -.043, .069, .081, 0),
            (.285, -.028, .083, .101, .012), (.32, -.021, .087, .105, .039),
            (.361, -.017, .09, .105, .022), (.4, -.011, .069, .08, .004),
            (.417, -.008, .036, .044, 0)]
    rings = [[(x+u*w, y+dy+v*d, z+h-v*drop) for u, v in scooter._oval(12 if near else 8, 1.)]
             for h, dy, w, d, drop in head]
    scooter._surface(b, rings, skin, bands={3: hair, 4: hair, 5: hair})

    # Tilt the entire wheel towards the windscreen. Construct the rim,
    # spokes, hands and fingers in the same inclined coordinate system.
    def point(u, v, back=0.):
        return x+u, y-.394-.38*v+.925*back, z+.094+.925*v+.38*back

    r = .156
    rim = [[point(u*(r+.016*a), v*(r+.016*a), .016*d)
            for a, d in scooter._oval(6 if near else 4, 1.)]
           for u, v in scooter._oval(18 if near else 12, 1.)]
    scooter._surface(b, rim, 'black', loop=True)
    hub = point(0, 0)
    b.rod((x, car.cowl+.428, z+.033), hub, .038, 'black', n=6)
    b.rod(point(0, 0, -.029), point(0, 0, .026), .061, 'black', n=8, r2=.067)
    for u, v in ((r, 0), (-r, 0), (0, -r)):
        b.rod(hub, point(u, v), .028, 'black', n=4, r2=.015)

    for s in (-1, 1):
        # Position along the rim, then out from it and back towards the palm.
        def grip(t, out, back):
            return point(s*(.88*(r+out)-.475*t), .475*(r+out)+.88*t, back)

        scooter._tube(b, coat, [
            (x+s*.142, y+.021, z+.125, .06, .057),
            (x+s*.184, y-.052, z+.113, .064, .068),
            (x+s*.206, y-.173, z+.058, .053, .051),
            (x+s*.197, y-.218, z+.059, .05, .047),
            (x+s*.165, y-.324, z+.121, .042, .039),
            (x+s*.158, y-.355, z+.136, .034, .032)],
            10 if near else 6, folds=(2, 4), bands={4: cuff})
        scooter._tube(b, skin, [
            (x+s*.159, y-.341, z+.131, .025, .022),
            (*grip(-.008, .012, .033), .026, .039),
            (*grip(0, .019, .003), .021, .043),
            (*grip(0, .008, -.02), .014, .034)],
            10 if near else 6)
        b.rod(grip(.018, .004, .026), grip(.027, -.022, .009),
              .014, skin, n=5, r2=.009)
        if near:
            for i in range(4):
                t = (i-1.5)*.018
                scooter._tube(b, skin, [
                    (*grip(t, .022, -.009), .01), (*grip(t, .004, -.023), .01),
                    (*grip(t, -.014, -.016), .008)], 4, axis=(0, 0, 1))


def _body(b, finish):
    from car_marks import plate
    car = finish.body
    # The fictitious SIM series includes an I, excluded on real plates.
    city = 'Q' if bpy.context.scene.get('campus') == 'yibin' else 'A'
    digits = str(CARS.index(finish)+1).zfill(3 if finish.electric else 2)
    sample = '川' + city + 'SIM' + digits
    trim = b.define('yb_car_trim', '#15181a', .374)
    axles = (-car.wheelbase*.5, car.wheelbase*.5)
    if b.lod < 2:
        from car_detail import coachwork, lacquer
        paint = lacquer(b, finish.colour)
        coachwork(b, finish, axles, paint, trim, car in (auto.TOURER, auto.CROSSOVER))
        if car in (auto.CROSSOVER, auto.LIFTBACK):
            auto._underbody(b, car, axles, car.width-.218, trim, steer=True)
        for end, h in ((-1, .441), (1, .577)):
            mount = car.length/2-(.026 if end > 0 else .022 if finish.electric else .013)
            plate(b, end, mount, h, finish.electric, sample, trim)
    else:
        paint = _finish(b, finish.colour, .223, .31 if finish.electric else .42, .88)
        auto._body(b, finish, axles, car.width-.218, paint, trim, fixed_wheels=False)
        auto._lamps(b, finish, trim, False, sample=sample)
    auto._glasshouse(b, finish, paint, trim, moving=True)
    _driver(b, car)


def _wheel(b, side, radius, electric=False):
    from car_detail import wheel
    return wheel(b, side, radius, electric)


def _prepare(parent, kind, variant, web):
    bike = kind == 'bike'
    f = None if bike else CARS[variant]
    r = scooter.RADIUS if bike else f.body.radius
    track = 0 if bike else f.body.width - .218
    axles = [scooter.FRONT_Y, scooter.REAR_Y] if bike else [-f.body.wheelbase/2, f.body.wheelbase/2]
    lod = 2 if web else 0
    meshes = {}
    label = f"{kind}_{variant}"
    b = kit.Kit(label, parent, lod, uv=False)
    if bike:
        scooter.body(b, variant)
    else:
        _body(b, f)
    def finish(builder):
        template = builder.flush()
        mesh = template.data
        if not bike:
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=radians(43))
            mesh.update()
        bpy.data.objects.remove(template, do_unlink=True)
        return mesh
    meshes['body'] = finish(b)
    if not bike and not web:
        from car_cabin import film_glass
        film_glass(meshes['body'], bpy.context.scene)
    for key in ('front', 'rear') if bike else ('left', 'right'):
        b = kit.Kit(label+'_'+key, parent, lod, uv=False)
        if bike:
            scooter.wheel(b, front=key=='front')
        else:
            _wheel(b, 1 if key=='left' else -1, r, f.electric)
        meshes[key] = finish(b)
    spec = dict(radius=r, axles=axles, track=track, length=1.702 if bike else f.body.length,
                width=.824 if bike else f.body.width, height=1.74 if bike else f.body.height)
    return spec, meshes


def _keys(obj, frames, channels):
    """Non-cyclic editable curves. Remove keys on constant velocity stretches."""
    if len(frames) == 1:
        for (name, i), a in channels.items():
            getattr(obj, name)[i] = float(a[0])
        return
    obj.animation_data_create()
    action = bpy.data.actions.new('Drive · ' + obj.name)
    obj.animation_data.action = action
    linear = bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    for (name, index), a in channels.items():
        if np.ptp(a) < 1.e-7:
            getattr(obj, name)[index] = float(a[0])
            continue
        if hasattr(action, 'fcurve_ensure_for_datablock'):
            curve = action.fcurve_ensure_for_datablock(obj, name, index=index)
        else:
            curve = action.fcurves.new(name, index=index)
        rate = np.diff(a)/np.diff(frames)
        keep = np.r_[True, abs(np.diff(rate)) > 4.e-7, True]
        pts = np.column_stack([frames[keep], a[keep]]).astype('f')
        curve.keyframe_points.add(len(pts))
        curve.keyframe_points.foreach_set('co', pts.ravel())
        curve.keyframe_points.foreach_set('interpolation', np.full(len(pts), linear, 'i'))
        curve.update()


def _object(collection, name, mesh=None, parent=None):
    obj = bpy.data.objects.new(name, mesh)
    if not mesh:
        obj.empty_display_size = .18
    collection.objects.link(obj)
    obj.parent = parent
    return obj


def _trip(root, col, frames, shot, spec, meshes):
    """Steer the front axle, roll each tyre at its own arc length and bank riders."""
    r, axles, track = spec['radius'], spec['axles'], spec['track']
    k, v = shot['bend'], shot['speed']
    a = np.clip(shot['accel'], -2.4, 1.8)
    root.rotation_mode = 'YXZ'
    channels = {('location', i): shot['xyz'][:, i] for i in range(3)}
    channels['rotation_euler', 2] = shot['yaw']
    channels['rotation_euler', 0] = shot['slope']
    body = _object(col, root.name+'_body', meshes['body'], root)
    # This slight suspension movement only affects the shell, never the tyres.
    bank = -k*v*v*.010 if track else np.arctan(k*v*v/9.81)
    pitch = -.0045*a if track else np.zeros(len(v))
    if len(frames) > 1:
        for signal in (bank, pitch):
            signal[:] = np.convolve(np.pad(signal, (2,2), mode='edge'),
                                    [.08,.23,.38,.23,.08], mode='valid')
    # A two-wheeler banks around the road contact line as a rigid assembly.
    # Tilting the fairing alone would pull the fork off the front wheel.
    if not track:
        channels['rotation_euler', 1] = bank
    _keys(root, frames, channels)
    if track:
        _keys(body, frames, {('rotation_euler', 0): pitch, ('rotation_euler', 1): bank})
    for axle, y in enumerate(axles):
        for side in ((1, -1) if track else (0,)):
            x = side * track / 2
            key = ('left' if side == 1 else 'right') if track else ('front' if not axle else 'rear')
            name = ('F' if not axle else 'R') + {0:'C', 1:'L', -1:'R'}[side]
            wheel = _object(col, root.name+'_'+name, meshes[key], root)
            wheel.rotation_mode = 'XYZ'
            wheel.location = (x, y, r)
            turn = np.arctan2((axles[1]-axles[0])*k, 1.-k*x) if not axle else 0*k
            scale = (1.-x*k)/np.cos(turn)
            spin = np.r_[0., np.cumsum(np.diff(shot['s'])*.5*(scale[:-1]+scale[1:])/r)]
            _keys(wheel, frames, {('rotation_euler', 0): spin, ('rotation_euler', 2): turn})


def install(scene, campus, web):
    plan = mobility.network(campus)
    top = bpy.data.collections.new('11 · 路面交通（模拟）')
    scene.collection.children.link(top)
    frames = np.array([1.]) if web else np.arange(scene.frame_start, scene.frame_end + 1)
    seconds = (frames-frames[0]) * scene.render.fps_base / scene.render.fps
    models, specs = {}, {}
    total = 0
    for j, lane in enumerate(plan['lanes']):
        local = bpy.data.collections.new(lane['name'])
        top.children.link(local)
        kind = lane['kind']
        lane['actors'] = []
        for i, phase in enumerate(lane['phases']):
            variant = (i*5 + j*2) % (4 if kind == 'bike' else len(CARS))
            model = f'{kind}_{variant}'
            if model not in models:
                specs[model], models[model] = _prepare(local, kind, variant, web)
            key = f'Trip_{j:02}_{i:02}'
            lane['actors'].append({'name':key, 'model':model})
            root = _object(local, key)
            root['route'] = lane['id']
            root['start_s'] = phase
            root['model'] = model
            shot = mobility.sample(lane, seconds + phase)
            _trip(root, local, frames, shot, specs[model], models[model])
            total += 1
    plan['specs'] = specs
    bpy.context.view_layer.update()
    if not web:
        txt = bpy.data.texts.new('路面交通 · 路径与停让.json')
        txt.write(json.dumps(plan, ensure_ascii=False, separators=(',', ':')))
    print('Mobility:', campus, len(plan['lanes']), 'lanes', total, 'vehicles', len(models), 'models')
    return plan
