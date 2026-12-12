"""Illustrative campus parking for Yibin stills and film. Metres, local -Y forward."""

from itertools import pairwise
from math import cos, pi, radians, sin
from random import Random

from props import _loft, _rodline, _shell
from yibin_saloons import COMPACT, CROSSOVER, LIFTBACK, TOURER, install_road, saloon_mesh
from yibin_vehicles import FLEET, HATCH, MINI, MPV, SEDAN, SUV, VAN, Body, _pane, _wheels

# Keep the original bay classes for the seeded draw. Changing the styling
# of a parked car must not reshuffle all the colours farther down the row.
FASTBACK = Body(4.56, 1.81, 1.50, 2.71, .328, .919, -1.45, -.58, .67, 1.92)
_BAYS = {
    name: FASTBACK if f.body is SEDAN and f.electric else f.body
    for name, f in FLEET.items() if f.body is not VAN
}
_PROFILES = {
    '酒红轿车': COMPACT, '藏蓝轿车': LIFTBACK, '石墨轿车': TOURER,
    '深蓝越野': CROSSOVER,
    '浅蓝两厢': Body(3.87, 1.72, 1.617, 2.51, .302, .938, -1.34, -.662, 1.436, 1.81),
}
MODELS = {name: FLEET[name]._replace(body=_PROFILES.get(name, bay))
          for name, bay in _BAYS.items()}


def fleet(items):
    """Draw in bay order, leaving bumper clearance at each planned scale."""
    rng = Random(114)
    recent = []
    for i, (kind, x, y, z, yaw, scale, *_) in enumerate(items):
        if kind != 'car' or z < .13:
            continue
        fits = [name for name, bay in _BAYS.items()
                if bay.length * scale < 4.98 and bay.height * scale > 1.375
                and bay.width * scale > 1.51]
        distinct = [n for n in fits if not recent or _BAYS[n] is not _BAYS[recent[-1]]]
        choices = [n for n in distinct if n not in recent[-6:]]
        name = rng.choice(choices or distinct or fits)
        recent.append(name)
        yield i, name


def _paint(b, colour, rough, metal):
    m = b.define('yb_parked_' + colour, '#' + colour, rough, metal)
    shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Coat Weight'].default_value = .74
    shader.inputs['Coat Roughness'].default_value = rough * .56
    return m


def _chassis(b, car, paint):
    w, d, z = car.width / 2, car.length / 2, car.belt
    a, r = car.wheelbase / 2, car.radius
    # Rounded bumper corners, a shallow crown on the bonnet and a shoulder
    # crease independent of the raised lower lip over each wheel.
    sections = [(-d, .554*w, .285, z-.206), (-d+.029, .762*w, .242, z-.164),
                (-d+.077, .892*w, .213, z-.132), (-d+.165, .967*w, .193, z-.114)]
    for axle in (-a, a):
        for i in range(11):
            t = pi*i/10
            y = axle - (r+.056)*cos(t)
            floor = .174 if i in (0, 10) else r + (r+.042)*sin(t)
            sections.append((y, w, floor, z+.025*y + min(0., y-car.cowl)*.112))
    sections.extend([(d-.178, .984*w, .201, z+.054), (d-.085, .94*w, .218, z+.044),
                     (d-.025, .82*w, .252, z+.018), (d, .61*w, .30, z-.074)])
    rings = []
    for y, width, floor, top in sections:
        half = [(-.833*width, y, floor), (-.956*width, y, floor+.023),
                (-.992*width, y, floor+.16*(top-floor)),
                (-width, y, top-.075), (-.973*width, y, top-.037),
                (-.888*width, y, top-.014), (-.57*width, y, top)]
        rings.append(half + [(-x, y, h) for x, y, h in reversed(half)])
    _loft(b, rings, paint)
    b.box((0, 0, .36), (1.36*w, 2*d-.245, .405), 'rubber')
    for s in (-1, 1):
        b.box((s*.967*w, 0, .213), (.049, 2*(a-r-.072), .068),
              'black' if car in (SUV, MPV) else paint)
    _wheels(b, car)


def _cabin(b, f, paint):
    car = f.body
    w, z, h = car.width/2, car.belt, car.height
    c, p, q, v = car.cowl, car.header, car.roof_end, car.sill
    t = w * (.865 if car in (MINI, MPV) else .80)
    m = (p+q)/2
    roof = _paint(b, f.roof, .253, .23) if f.roof else paint
    front = _pane(b, 'e2f1ee', .054) if f.electric else _pane(b, 'e2e9ef', .083)
    dark = _pane(b, '78909b', .073) if f.roof or car is MPV else _pane(b, 'a7b8ba', .094)
    skylight = _pane(b, '57636c', .059) if car is SUV and f.electric else roof

    # Cross sections from scuttle through header to tailgate. The outside
    # columns of this continuous skin are the painted pillars and roof rails.
    rows = [
        (c, .91*w, z+.025*c-.009, .111),
        (c+.47*(p-c), .5*(.91*w+t), .5*(h+z)-.017, .090),
        (p, t, h-.080, .064),
        (p+.147, t, h-.030, .020),
        (m, t, h, 0.),
        (q-.14, t, h-.024, -.006),
        (q, t, h-.072, -.033),
        (q+.48*(v-q), .5*(.90*w+t), .5*(h+z)+.041, -.054),
        (v, .90*w, z+.025*v-.006, -.082),
    ]
    columns = (-1., -.9, -.80, -.51, 0., .51, .80, .90, 1.)
    # Share vertices across strips, so the sky reflection runs smoothly
    # across curved windscreens as the camera moves.
    vertices = [(width*u, y+sweep*u*u, height-.045*u*u)
                for y, width, height, sweep in rows for u in columns]
    faces, materials = [], []
    for j, pane in enumerate((front, front, roof, skylight, skylight, roof, dark, dark)):
        for k in range(8):
            a = 9*j+k
            faces.append((a, a+1, a+10, a+9))
            materials.append(roof if k in (0, 7) or k in (1, 6) and j in (3, 4) else pane)
    b.mesh(vertices, faces, roof)
    b.indices[-len(faces):] = [b.slots.setdefault(mat, len(b.slots)) for mat in materials]
    for side in (-1, 1):
        top = [(side*u, y+sweep, height-.045) for y, u, height, sweep in rows]
        bottom = [(side*.918*w, y, z+.025*y-.063) for _, y, _ in top]
        for j in range(8):
            quad = [bottom[j], bottom[j+1], top[j+1], top[j]]
            b.face(quad[::side], front if j < 4 else paint if j == 7 else dark)
        _rodline(b, top, .034, roof)
        _rodline(b, [(x, y, h+.048) for x, y, h in bottom], .014, 'black')
        for y in ([m+.17] if car is MINI else [m-.11, q-.15]):
            b.rod((side*.92*w, y, z+.025*y-.026), (side*t, y+.028, h-.042), .048, 'black')
            b.box((side*.994*w, y-.14, z+.025*y-.121), (.03, .155, .035), paint)
        if car is SUV:
            x = side*t*.87
            _rodline(b, [(x, p+.11, h-.088), (x, p+.27, h+.028),
                         (x, q-.17, h+.028), (x, q-.075, h-.075)], .023, 'silver')
        b.rod((side*w*.87, c+.35, z+.02), (side*w*1.05, c+.35, z+.088), .035, 'black')
        b.sphere((side*w*1.05, c+.35, z+.099), (.098, .076, .062), paint, n=10, rings=5)
        b.sphere((side*w*1.05, c+.404, z+.095), (.09, .027, .051), 'steel', n=8, rings=4)

    # Dark instrument panel and shelf below the glass. Headrests and seat
    # backs occlude light through the front screen and the far side windows.
    _shell(b, [(c+.14, .79*w, .81*w, z-.11, z+.014),
               (p, .86*w, .88*w, z-.09, z+.044),
               (q, .86*w, .88*w, z-.08, z+.06),
               (v-.123, .79*w, .81*w, z-.08, z+.063)], 'black')
    fabric = b.define('yb_parked_linen', '#595149', .79) if f.electric else 'black'
    for y in (p+.49, q-.25):
        for side in (-1, 1):
            x = .453*w*side
            b.sphere((x, y, z+.065), (.228, .096, .187), fabric, n=10, rings=6)
            b.sphere((x, y+.052, z+.268), (.136, .067, .076), fabric, n=8, rings=5)


def _lights(b, f):
    car = f.body
    w, d, z = car.width/2, car.length/2, car.belt
    rear = _paint(b, '971927', .186, .16)
    lamp = _paint(b, 'c3d0d5', .165, .61)
    plate = b.define('yb_parked_ev', '#80bd87', .35) if f.electric else b.define('yb_parked_plate', '#244d88', .36)
    for s in (-1, 1):
        b.box((0, s*(d+.010), .465 if s < 0 else .581), (.443, .027, .142), plate)
        if car is MINI:
            b.sphere((s*.64*w, -d+.011, z-.305), (.11, .043, .096), lamp, n=12)
        else:
            # Swept lenses follow the changing radius at the front corners.
            depth = .056 if f.electric else .093
            path = [(.448, -.012, -.252), (.573, -.016, -.247), (.765, .006, -.232),
                    (.895, .054, -.216), (.952, .121, -.190)]
            edge = [(s*x*w, -d+y, z+h) for x, y, h in path]
            for a, c in pairwise(edge):
                b.face([a, c, (*c[:2], c[2]+depth), (*a[:2], a[2]+depth)][::s], lamp)
        vertical = car in (MPV, HATCH)
        b.box((s*.74*w, d-.025, z-.174), (.145, .058, .299) if vertical else (.41*w, .058, .099),
              rear, rot=-s*.16)
    if f.electric:
        b.box((0, d+.007, z-.138), (1.51*w, .018, .035), rear)
    else:
        tall = car in (SUV, MPV)
        b.box((0, -d, z-.352), (.946*w, .028, .289 if tall else .21), 'black')
        for j in range(4 if tall else 2):
            b.box((0, -d-.016, z-.234-.053*j), (.887*w, .008, .015), 'silver')
    b.box((0, -d, .316), (w*(.88 if car is MINI else 1.32), .031, .096), 'frame')


def _mesh(name, collection):
    import bpy

    from campuskit import Kit

    f = MODELS[name]
    if _BAYS[name] in (SEDAN, FASTBACK, SUV, MPV) and not f.roof:
        return saloon_mesh('校园停车 · '+name, f, collection, parked=True)
    b = Kit('校园停车 · '+name, collection, lod=1)
    paint = _paint(b, f.colour, .221 if f.electric else .309 if f.body in (HATCH, MPV) else .274,
                   .14 if f.electric else .36)
    _chassis(b, f.body, paint)
    _cabin(b, f, paint)
    _lights(b, f)
    template = b.flush()
    mesh = template.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(42))
    mesh.update()
    bpy.data.objects.remove(template, do_unlink=True)
    return mesh


def install(scene, plan):
    """Install the non-Web meshes before traffic assigns routes and keyframes."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    install_road(scene, plan)
    # The original stalls were placed 6 mm above their paving. Only lower
    # an instance if all four tyres are directly over that slab. The new
    # S08 strip has its own elevation and already supports the tread.
    walk = next((s for s in plan.get('surfaces', ()) if s['label'] == '石材广场及步道'), None)
    if walk:
        paving = BVHTree.FromPolygons([(x, y, walk['z']) for x, y in walk['v']],
                                     walk['f'], all_triangles=True)
    meshes = {}
    for i, name in fleet(plan['props']):
        obj = scene.objects[f'car · {i:04d}']
        if name not in meshes:
            meshes[name] = _mesh(name, obj.users_collection[0])
        obj.data = meshes[name]
        if walk and .0001 < obj.location.z-walk['z'] < .01:
            body = MODELS[name].body
            contacts = (obj.matrix_world @ Vector((side*(body.width/2-.109),
                                                    end*body.wheelbase/2, 0.))
                        for side in (-1, 1) for end in (-1, 1))
            if all(paving.ray_cast(p, (0., 0., -1.), .01)[0] is not None for p in contacts):
                obj.location.z = walk['z']
