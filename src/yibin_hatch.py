"""Y44 image 4. Paired stainless posts, continuous pass rail and glazing beads.

Tube sections, brushing, service staging and the contents of the prep zone
are estimates. There is no transcription of the illegible maroon notice.
"""

from math import cos, pi, sin
from random import Random

POST = "room_dine_hatch_post"
RAIL = "room_dine_hatch_rail"
GASKET = "room_dine_hatch_seal"
LOW, HIGH = 1.286, 1.377
HEAD = 2.184


def finish(b, axis=None):
    """Grain follows each stock profile. Assembled steel is not one polished sheet."""
    rolled = axis is None
    name = "room_dine_turned" if rolled else POST if axis == 2 else RAIL
    metal = b.define(name, "#b9b9b4" if rolled else "#bdbdb9", 0.235, 0.924)
    if not getattr(metal, "node_tree", None) or metal.get("yb_hatch"):
        return
    from lookdev import Graph

    metal["yb_hatch"] = True
    metal["soft_fabric"] = True
    g = Graph(metal.node_tree)
    p = next(n for n in metal.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    xyz = g.node("TexCoord", -2280, 560, "型材米制坐标").outputs["Object"]
    geometry = g.node("NewGeometry", -2280, 1190)
    island = geometry.outputs["Random Per Island"]
    # Temper the contrast at oblique angles; most fine hairlines are
    # smaller than the image pixel footprint even at UHD resolution.
    if rolled:
        scope = (14.0, 14.0, 1690.0)
        scale = (1.0, 1.0, 3.4)
        lo, hi = 0.148, 0.329
    elif axis == 2:
        scope = (2180.0, 2180.0, 14.0)
        scale = (4.0, 4.0, 1.0)
        lo, hi = 0.204, 0.268
    else:
        scope = (14.0, 2180.0, 2180.0)
        scale = (1.0, 4.0, 4.0)
        lo, hi = 0.221, 0.297
    wire = g.vec("MULTIPLY", xyz, scope, -1950, 611)
    lines = g.noise(wire, 1.0, 1.6, -1640, 661, "细磨纹")
    fibre = g.vec("MULTIPLY", xyz, scale, -1950, 173)
    mottled = g.noise(fibre, 3.7, 2.1, -1640, 150, "擦拭斑")
    grade = g.mix(mottled, lines, 0.39, -1350, 445)
    tint = g.remap(grade, 0.26, 0.74, 0.946, 1.013, -1045, 701, "钝化")
    g.set(
        p.inputs["Base Color"],
        g.mix(metal.diffuse_color, tint, 1.0, -698, 735, "MULTIPLY"),
    )
    polish = g.remap(island, 0.0, 1.0, lo, hi, -1260, 1020, "单件抛光")
    wear = g.remap(grade, 0.27, 0.72, -0.034, 0.044, -1030, 434, "擦痕")
    rough = g.op("ADD", polish, wear, -722, 417)
    g.set(p.inputs["Roughness"], rough)
    # Millimetric waviness in spun sheet spreads specular reflections
    # across real radii, without painting a highlight into the material.
    dent = g.noise(xyz, 13.7 if rolled else 5.2, 1.75, -1640, -365, "缓起伏")
    wave = g.bump(
        dent, 0.49 if rolled else 0.22, 0.00096 if rolled else 0.00048, -1080, -338
    )
    normal = g.bump(lines, 0.15, 0.000008, -696, -23, "拉丝")
    g.set(normal.node.inputs["Normal"], wave)
    g.set(p.inputs["Normal"], normal)
    if rolled:
        return
    tangent = g.node("VectorTransform", -947, -751, "型材走向")
    tangent.vector_type, tangent.convert_from, tangent.convert_to = (
        "VECTOR",
        "OBJECT",
        "WORLD",
    )
    tangent.inputs["Vector"].default_value = (0, 0, 1) if axis == 2 else (1, 0, 0)
    g.set(p.inputs["Tangent"], tangent.outputs[0])
    g.set(p.inputs.get("Anisotropic") or p.inputs["Anisotropic IOR Level"], 0.36)


def palette(b):
    finish(b, 2)
    finish(b, 0)
    b.define(GASKET, "#44413e", 0.57)


def _tube(r, x, y, z, w, depth, h, radius, material):
    """Closed stock. Short end loops keep interpolated cap normals off the sides."""
    post = material == POST
    a, b, length = (w / 2, depth / 2, h) if post else (depth / 2, h / 2, w)
    sections = 1 if r.lod else 3
    loop = []
    for quadrant, (sa, sb) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(sections + 1):
            t = (quadrant + j / sections) * pi / 2
            loop.append(
                (
                    sa * (a - radius) + radius * cos(t),
                    sb * (b - radius) + radius * sin(t),
                )
            )
    # Short straight tangents isolate each flat facet from the soft corners.
    # Control points also prevent the bezel from acquiring a broad bulge
    # as the viewer moves along it. Keep the 0.22 mm control run physical.
    arc = loop
    loop = []
    for i, (u, v) in enumerate(arc):
        nq = i % (sections + 1)
        if not nq:
            p, q = arc[i - 1]
        elif nq == sections:
            p, q = arc[(i + 1) % len(arc)]
        else:
            loop.append((u, v))
            continue
        k = 0.00022 / max(abs(p - u), abs(q - v))
        support = (u + (p - u) * k, v + (q - v) * k)
        loop.extend((support, (u, v)) if not nq else ((u, v), support))
    n = len(loop)
    points = []
    for t in (0.0, 0.00022, length - 0.00022, length):
        along = t - length / 2
        for u, v in loop:
            points.append(
                (x + u, y + v, z + along) if post else (x + along, y + u, z + v)
            )
    faces = [tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))]
    for j in range(3):
        for k in range(n):
            q = j * n + k
            u = j * n + (k + 1) % n
            faces.append((q, u, u + n, q + n))
    r.mesh(points, faces, material)


def rails(r, y, width):
    for lo, hi in ((LOW, HIGH), (HEAD, 2.265)):
        _tube(r, 0, y - 0.015, (lo + hi) / 2, width, 0.106, hi - lo, 0.0021, RAIL)


def post(r, x, y):
    # Pairs sit immediately behind the joint in the guard.
    if not r.lod:
        r.box(x, y - 0.011, 0.95525, 0.104, 0.093, 0.0025, GASKET)
    for lo, hi in (((0.954 if r.lod else 0.9565), LOW), (HIGH, HEAD)):
        mid = (lo + hi) / 2
        for s in (-1, 1):
            _tube(
                r, x + s * 0.0255, y - 0.011, mid, 0.048, 0.088, hi - lo, 0.0019, POST
            )
        r.box(x, y - 0.010, mid, 0.003, 0.078, hi - lo, GASKET)


def guards(r, x, y, step):
    mid = (HEAD + HIGH) / 2
    height = HEAD - HIGH
    _tube(r, x, y - 0.006, mid, 0.033, 0.042, height, 0.00155, POST)
    for s in (-1, 1):
        a = 0.0165
        b = step / 2 - 0.0495
        if not r.lod:
            # Set each pressure strip into its own span between the uprights.
            centre = x + s * (a + b) / 2
            r.box(centre, y - 0.033, HIGH + 0.002, b - a, 0.021, 0.004, GASKET)
            r.box(
                centre, y - 0.040, HIGH + 0.0055, b - a, 0.016, 0.003, "room_dine_trim"
            )
            for dist in (a + 0.0025, b - 0.0025):
                r.box(x + dist * s, y - 0.001, mid, 0.005, 0.016, height, GASKET)
            a, b = a + 0.005, b - 0.005
        r.pane(x + s * (a + b) / 2, y, HIGH, b - a, HEAD, "room_dine_guard")


def _yaw(r, fn, x, y, *args, angle):
    """Turn the whole assembly around its footprint, including UV-mapped fronts."""
    base = len(r.b.v)
    fn(r, x, y, *args)
    c, s = cos(angle), sin(angle)
    for j in range(base, len(r.b.v)):
        a, b, h = r.b.v[j]
        u, v = a - x, b - (y + r.front)
        r.b.v[j] = (x + c * u - s * v, y + r.front + s * u + c * v, h)


def arrange(r, index, x, y, step, terminal, bowl, tray):
    # Six readers. Slight offsets leave the active pass open. Four stacks
    # of bowls and twelve trays are distributed between service and return.
    rng = Random(4404 + index)
    u = x + step * 0.5
    if index % 2 == 0:
        dx, dy, angle = (
            (0.421, -0.305, -0.13),
            (0.27, -0.34, 0.082),
            (0.495, -0.259, 0.102),
            (0.245, -0.247, 0.012),
            (0.284, -0.311, -0.09),
            (0.33, -0.271, 0.05),
        )[(index + 6) // 2]
        _yaw(r, terminal, x + dx, y + dy, angle=angle)
    if r.lod:
        return
    stacks = {
        -5: (0.384, 0.256, 2),
        -1: (0.194, 0.227, 3),
        3: (-0.21, 0.262, 4),
        -4: (-0.120, -0.246, 1),
        0: (0.054, -0.282, 1),
        4: (0.037, -0.195, 1),
    }
    if index in stacks:
        dx, dy, count = stacks[index]
        angle = rng.uniform(-0.139, 0.139)
        for k in range(count):
            _yaw(r, tray, u + dx, y + dy, 0.954 + 0.014 * k, angle=angle)
    crockery = {
        -3: (-0.28, 0.246, 2),
        0: (0.547, 0.141, 5),
        1: (-0.32, 0.294, 3),
        4: (0.354, 0.104, 6),
    }
    if index in crockery:
        dx, dy, count = crockery[index]
        bowl(r, u + dx, y + dy, 0.954, stack=count)


def prep(r, x, index, pail):
    # Pots clear the shelf uprights. Never ration the gap by scaling a pot.
    rng = Random(5144 + index)
    count = (2, 1, 3, 2, 3, 1, 2, 1, 2, 3, 2, 2)[index + 6]
    if count == 1:
        offsets = (rng.uniform(-0.39, 0.39),)
    elif count == 2:
        offsets = (rng.uniform(-0.69, -0.175), rng.uniform(0.27, 0.685))
    else:
        offsets = (
            rng.uniform(-0.675, -0.56),
            rng.uniform(-0.059, 0.059),
            rng.uniform(0.53, 0.64),
        )
    for dx in offsets:
        pail(r, x + dx, rng.uniform(16.71, 16.974), 0.91 + 0.043 / 2)
