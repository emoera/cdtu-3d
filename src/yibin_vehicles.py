"""Small cars, crossovers and vans for University Road. Metres, local -Y forward.

These are typical proportions for the Chinese market, not surveyed vehicles.
Each finish shares one mesh between its trips. Campus saloons keep their
original colour assignments and contact points on the ring road.
"""

from math import cos, pi, sin
from typing import NamedTuple

from props import _ring, _rodline, _shell


class Body(NamedTuple):
    length: float
    width: float
    height: float
    wheelbase: float
    radius: float
    belt: float
    # Cabin profile in longitudinal metres, from cowl to rear glass sill.
    cowl: float
    header: float
    roof_end: float
    sill: float


MINI = Body(3.22, 1.54, 1.60, 2.12, 0.272, 0.91, -1.09, -0.59, 1.21, 1.46)
HATCH = Body(3.96, 1.72, 1.53, 2.54, 0.306, 0.88, -1.20, -0.44, 1.34, 1.78)
SEDAN = Body(4.78, 1.85, 1.46, 2.83, 0.333, 0.91, -1.36, -0.48, 0.86, 1.81)
SUV = Body(4.60, 1.88, 1.69, 2.72, 0.355, 1.01, -1.27, -0.54, 1.63, 2.07)
MPV = Body(5.05, 1.91, 1.82, 3.03, 0.342, 0.99, -1.84, -0.91, 2.05, 2.41)
VAN = Body(4.53, 1.69, 1.94, 2.90, 0.313, 1.05, -1.78, -1.32, 1.98, 2.17)


class Finish(NamedTuple):
    body: Body
    colour: str
    glass: str
    roof: str = ""
    electric: bool = False


# Contrasting roofs and panoramic glass break up the roof silhouettes in
# overhead views. Blue and green plates distinguish petrol cars and EVs.
FLEET = {
    "薄荷微型": Finish(MINI, "86bdb3", "273b40", "253539", True),
    "杏色微型": Finish(MINI, "e8d6b8", "374548", "685545", True),
    "红两厢": Finish(HATCH, "ad3035", "243443", "271f22"),
    "浅蓝两厢": Finish(HATCH, "83a7bb", "22323a", electric=True),
    "白两厢": Finish(HATCH, "ecece5", "2c444d"),
    "石墨轿车": Finish(SEDAN, "3a424f", "1c2b39"),
    "银灰轿车": Finish(SEDAN, "afb5b9", "32444a"),
    "珍珠轿车": Finish(SEDAN, "eeeade", "1e313a", electric=True),
    "藏蓝轿车": Finish(SEDAN, "1f3658", "243448", electric=True),
    "酒红轿车": Finish(SEDAN, "73242e", "292c33"),
    "墨绿越野": Finish(SUV, "315252", "1b2932", "22282e"),
    "钛灰越野": Finish(SUV, "777a7e", "273540"),
    "白越野": Finish(SUV, "e2e3e3", "162b37", "27313c", True),
    "深蓝越野": Finish(SUV, "285879", "213341"),
    "香槟商务": Finish(MPV, "b9a68c", "2a3339"),
    "黑商务": Finish(MPV, "20242b", "15232c"),
    "雾银微面": Finish(VAN, "b8bbb7", "34474a"),
}


def _finish(b, colour, rough, metal, coat=0.0):
    m = b.define("宜宾车漆 · " + colour, "#" + colour, rough, metal)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.12
    return m


def _pane(b, colour, rough):
    """One thin pane. Combine both air/glass reflections, 2F/(1+F)."""
    from lookdev import Graph

    m = b.define('yb_autoglass_' + colour, '#' + colour, rough)
    tree = m.node_tree
    if any(n.type == 'FRESNEL' for n in tree.nodes):
        return m
    tree.nodes.clear()
    g = Graph(tree)
    f = g.node('Fresnel', -860, 180)
    f.inputs['IOR'].default_value = 1.51
    double = g.op('MULTIPLY', f.outputs[0], 2., -650, 270)
    denom = g.op('ADD', f.outputs[0], 1., -650, 35)
    fraction = g.op('DIVIDE', double, denom, -450, 190)
    through = g.node('BsdfTransparent', -425, -35)
    through.inputs[0].default_value = m.diffuse_color
    spec = g.node('BsdfAnisotropic', -425, -215)
    spec.inputs['Roughness'].default_value = rough
    mix = g.node('MixShader', -150, 80)
    g.set(mix.inputs[0], fraction)
    g.set(mix.inputs[1], through.outputs[0])
    g.set(mix.inputs[2], spec.outputs[0])
    g.set(g.node('OutputMaterial', 80, 80).inputs[0], mix.outputs[0])
    return m


def _wheels(b, car):
    r = car.radius
    for side in (-1, 1):
        x = side * (car.width / 2 - 0.109)
        for y in (-car.wheelbase / 2, car.wheelbase / 2):
            # Multiples of four put a tread sample exactly on the contact plane.
            _ring(b, (x, y, r), r * 0.79, r * 0.21, "rubber", 20, 8, thickness=0.102)
            hub = x + side * 0.09, y, r
            b.rod((x - side * 0.09, y, r), hub, 0.65 * r, "frame", n=16)
            _ring(b, hub, 0.592 * r, 0.017, "silver", 16, 4)
            spokes = 6 if car in (VAN, SUV) else 5
            for j in range(spokes):
                angle = 2 * pi * j / spokes
                edge = hub[0], y + 0.58 * r * cos(angle), r + 0.58 * r * sin(angle)
                b.rod(hub, edge, 0.033, "silver", n=5, r2=0.019)


def _coachwork(b, f):
    car = f.body
    w, d, h = car.width / 2, car.length / 2, car.height
    a, r, z = car.wheelbase / 2, car.radius, car.belt
    c, p, q, v = car.cowl, car.header, car.roof_end, car.sill
    paint = _finish(b, f.colour, 0.29 if car is VAN else 0.235, 0.22 if f.electric else 0.43, 0.48)
    glass = _finish(b, f.glass, 0.112, 0.39, 0.65)
    roof = _finish(b, f.roof, 0.22, 0.38, 0.45) if f.roof else paint
    # Rounded nose, raised haunches and open wheel arches over the black floor.
    lower = [
        (-d, 0.86 * w, 0.82 * w, 0.24, z - 0.23),
        (-d + 0.10, 0.96 * w, 0.93 * w, 0.18, z - 0.14),
    ]
    for axle in (-a, a):
        for i in range(9):
            angle = i * pi / 8
            y = axle - (r + 0.058) * cos(angle)
            bottom = 0.177 if i in (0, 8) else r + (r + 0.041) * sin(angle)
            lower.append((y, w, 0.985 * w, bottom, z + 0.036 * y + min(0, y - c) * 0.093))
    lower.extend(
        [
            (d - 0.09, 0.963 * w, 0.95 * w, 0.196, z + 0.047),
            (d, 0.91 * w, 0.91 * w, 0.24, z - 0.025),
        ]
    )
    _shell(b, lower, paint)
    _shell(
        b,
        [
            (-d + 0.13, 0.71 * w, 0.71 * w, 0.22, z - 0.22),
            (-a, 0.71 * w, 0.72 * w, 0.15, z - 0.17),
            (a, 0.71 * w, 0.72 * w, 0.15, z - 0.12),
            (d - 0.13, 0.72 * w, 0.72 * w, 0.23, z - 0.12),
        ],
        "rubber",
    )
    # A steeper rear opening and much longer roof distinguish vans from SUVs.
    t = w * (0.893 if car in (VAN, MPV, MINI) else 0.79)
    m = (p + q) / 2
    _shell(
        b,
        [
            (c, 0.9 * w, 0.87 * w, z - 0.09, z - 0.02),
            (p, 0.94 * w, t, z - 0.08, h - 0.085),
            (m, 0.96 * w, t, z - 0.07, h - 0.025),
            (q, 0.95 * w, t, z - 0.044, h - 0.078),
            (v, 0.91 * w, 0.88 * w, z - 0.03, z + 0.08),
        ],
        glass,
    )
    _shell(
        b,
        [
            (p - 0.06, t, 0.9 * t, h - 0.148, h - 0.08),
            (p + 0.065, 1.02 * t, 0.93 * t, h - 0.077, h - 0.025),
            (m, t, 0.96 * t, h - 0.065, h),
            (q - 0.04, t, 0.93 * t, h - 0.085, h - 0.021),
            (q + 0.06, t, 0.92 * t, h - 0.142, h - 0.069),
        ],
        roof,
    )
    if car is SUV and f.electric:
        _shell(
            b,
            [
                (p + 0.18, 0.82 * t, 0.80 * t, h - 0.049, h - 0.009),
                (m, 0.84 * t, 0.82 * t, h - 0.03, h + 0.006),
                (q - 0.16, 0.82 * t, 0.80 * t, h - 0.05, h - 0.005),
            ],
            glass,
        )
    for s in (-1, 1):
        _rodline(
            b,
            [
                (s * w * 0.88, c, z - 0.028),
                (s * t, p, h - 0.115),
                (s * t, m, h - 0.052),
                (s * t, q, h - 0.103),
                (s * w * 0.88, v, z + 0.066),
            ],
            0.044,
            paint,
        )
        for u in [0.37] if car is MINI else [0.01, q - 0.51]:
            b.rod((s * w * 0.947, u, z + 0.012), (s * t, u + 0.048, h - 0.091), 0.053, "black")
            b.box((s * w * 0.988, u - 0.13, z - 0.103), (0.032, 0.15, 0.03), "silver")
        if car is SUV:
            _rodline(
                b,
                [
                    (s * t * 0.83, p + 0.14, h - 0.057),
                    (s * t * 0.83, p + 0.27, h + 0.022),
                    (s * t * 0.83, q - 0.18, h + 0.022),
                    (s * t * 0.83, q - 0.08, h - 0.049),
                ],
                0.024,
                "silver",
            )
        if car is VAN:
            b.box((s * 0.969 * w, 0.89, z - 0.102), (0.031, 1.37, 0.047), "steel")
        b.box((s * 0.993 * w, 0, 0.216), (0.03, 2 * (a - r - 0.07), 0.064), "black")
        b.rod(
            (s * w * 0.87, c + 0.29, z + 0.046), (s * w * 1.07, c + 0.29, z + 0.10), 0.027, "black"
        )
        b.sphere((s * w * 1.076, c + 0.29, z + 0.116), (0.098, 0.069, 0.063), paint, n=10, rings=5)
    _wheels(b, car)


def _lamps(b, f):
    car = f.body
    w, d, z = car.width / 2, car.length / 2, car.belt
    rear = _finish(b, "a2161d", 0.16, 0.18, 0.5)
    front = _finish(b, "d5e3e8", 0.14, 0.53, 0.5)
    plate = _finish(b, "77bd83" if f.electric else "1f4c93", 0.32, 0.25)
    for s in (-1, 1):
        b.box((0, s * (d + 0.021), 0.43 if s < 0 else 0.57), (0.443, 0.025, 0.144), plate)
        if car is MINI:
            b.sphere((s * w * 0.65, -d, z - 0.29), (0.112, 0.036, 0.095), front)
        else:
            b.box(
                (s * w * 0.677, -d + 0.021, z - 0.246),
                (0.484 * w, 0.082, 0.086),
                front,
                rot=s * 0.217,
            )
        vertical = car in (VAN, MPV, HATCH)
        b.box(
            (s * w * 0.763, d - 0.004, z - 0.109),
            (0.151, 0.062, 0.294) if vertical else (0.396 * w, 0.071, 0.108),
            rear,
            rot=-s * 0.15,
        )
    if f.electric:
        b.box((0, d + 0.022, z - 0.089), (1.51 * w, 0.03, 0.037), rear)
    else:
        b.box((0, -d, 0.5), (0.865 * w, 0.035, 0.201), "black")
        b.box((0, -d - 0.021, 0.57), (0.83 * w, 0.014, 0.018), "silver")
    b.box((0, -d, 0.309), (1.26 * w, 0.025, 0.067), "frame")


def vehicle_mesh(name, collection):
    import bpy

    from campuskit import Kit

    finish = FLEET[name]
    if finish.body is SEDAN:
        from yibin_saloons import saloon_mesh

        return saloon_mesh("大学路 · " + name, finish, collection)
    b = Kit("大学路 · " + name, collection, lod=1)
    _coachwork(b, finish)
    _lamps(b, finish)
    template = b.flush()
    mesh = template.data
    bpy.data.objects.remove(template, do_unlink=True)
    return mesh
