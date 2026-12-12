"""S01 · Upper sports hall. Local +X looks from the seats to the media wall.

The posts, paired slits and internal windows are visible in Y32 and Y50.
The room section, live floor level, stage equipment and court deployment
are working estimates. The volume behind the timber lining is unsurveyed.
"""

REAR = -29.5
WALL = 10.44
FLOOR = 5.10
LOW = 19.75
HIGH = 22.062
RADIUS = 0.45


def inner(z):
    """Match the inside face of the splayed 1.19 + 0.29 m curtain wall."""
    return 25.5 - 1.48 - 0.126 * (22.6 - z)


def _oak(mat):
    from lookdev import Graph

    p = mat.node_tree.nodes.get("Principled BSDF")
    if p.inputs["Base Color"].is_linked:
        return
    g = Graph(mat.node_tree)
    tc = g.node("TexCoord", -1450, 120, "按米展开")
    uv = tc.outputs["UV"]
    tile = g.node("TexBrick", -1170, 680, "穿孔木饰面 · 横缝")
    tile.offset = 0.5
    tile.offset_frequency = 2
    color = tuple(mat.diffuse_color)
    for name, value in (
        ("Vector", uv),
        ("Color1", color),
        ("Color2", tuple(c * 0.88 for c in color[:3]) + (1.0,)),
        ("Mortar", tuple(c * 0.29 for c in color[:3]) + (1.0,)),
        ("Scale", 1.0),
        ("Mortar Size", 0.0016),
        ("Mortar Smooth", 0.32),
        ("Brick Width", 2.36),
        ("Row Height", 0.175),
    ):
        g.set(tile.inputs[name], value)
    scale = g.vec("MULTIPLY", uv, (1.64, 28.0, 1.0), -1190, -42)
    veneer = g.noise(scale, 4.2, 3.5, -942, -26, "横向纤维")
    weave = g.remap(veneer, 0.2, 0.72, 0.79, 1.21, -711, 158)
    g.set(p.inputs["Base Color"], g.mix(tile.outputs[0], weave, 1.0, -367, 328, "MULTIPLY"))
    g.set(p.inputs["Roughness"], g.remap(veneer, 0.21, 0.77, 0.37, 0.65, -409, -73))
    seams = g.op("MULTIPLY", tile.outputs[1], -0.61, -665, -206)
    depth = g.op("ADD", seams, veneer, -451, -305)
    g.set(p.inputs["Normal"], g.bump(depth, 0.28, 0.00125, -210, -334, "面板浅缝"))


def palette(b):
    for name, colour, rough, met in (
        ("wall", "bf9362", 0.50, 0.0),
        ("shadow", "312e2d", 0.68, 0.0),
        ("door", "806344", 0.45, 0.0),
        ("pale", "e1e1d9", 0.52, 0.0),
        ("rubber", "1a1d23", 0.60, 0.0),
        ("frame", "383c3e", 0.33, 0.64),
        ("display", "151922", 0.25, 0.23),
        ("inset", "283137", 0.27, 0.36),
        ("glass", "dbe7eb", 0.084, 0.02),
        ("ramp", "b2a690", 0.50, 0.0),
        ("jade", "0f7561", 0.48, 0.0),
        ("sea", "156565", 0.47, 0.0),
        ("paint", "e7e7dc", 0.39, 0.0),
        ("net", "41302a", 0.84, 0.0),
        ("post", "e6b42d", 0.38, 0.21),
        ("exit", "249262", 0.43, 0.0),
        ("trim", "abada9", 0.29, 0.64),
        ("lens", "d5d9da", 0.25, 0.21),
    ):
        m = b.define("s01_" + name, "#" + colour, rough, met)
        if b.lod == 2:
            continue
        if name == "wall":
            _oak(m)
        p = m.node_tree.nodes.get("Principled BSDF")
        if name == "exit":
            p.inputs["Emission Color"].default_value = m.diffuse_color
            p.inputs["Emission Strength"].default_value = 1.25
        elif name == "inset":
            p.inputs["Emission Color"].default_value = (0.539, 0.632, 0.697, 1.0)
            p.inputs["Emission Strength"].default_value = 0.055
        elif name == "glass":
            p.inputs["Transmission Weight"].default_value = 0.88
            p.inputs["IOR"].default_value = 1.51
        elif name in ("jade", "sea", "paint"):
            if p.inputs["Roughness"].is_linked:
                continue
            from lookdev import Graph

            g = Graph(m.node_tree)
            uv = g.node("TexCoord", -1460, 20, "地胶米制坐标").outputs["Object"]
            v = g.noise(uv, 1.13, 5.1, -1190, 100, "场地磨耗")
            micro = g.noise(uv, 195.0, 2.0, -1180, -258, "压纹")
            g.set(p.inputs["Roughness"], g.remap(v, 0.21, 0.78, 0.41, 0.66, -646, 40))
            g.set(p.inputs["Normal"], g.bump(micro, 0.22, 0.00048, -439, -274, "胶面"))
            tint = g.remap(v, 0.23, 0.77, 0.85, 1.12, -856, 248)
            g.set(p.inputs["Base Color"], g.mix(tuple(m.diffuse_color), tint, 1.0, -517, 395, "MULTIPLY"))


def glazing(b):
    """Two-sided refracting envelope. Keep shadows transmissive in Cycles."""
    if b.lod == 2:
        return "glass_ys_hall"
    mat = b.define("s01_unit", "#dfe9ec", 0.06, 0.015)
    tree = mat.node_tree
    p = tree.nodes.get("Principled BSDF")
    if "S01 light" in tree.nodes:
        return mat.name
    p.inputs["IOR"].default_value = 1.51
    p.inputs["Transmission Weight"].default_value = 0.976
    p.inputs["Coat Weight"].default_value = 0.19
    from lookdev import Graph

    g = Graph(tree)
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    out.location = (770, 0)
    ray = g.node("LightPath", -137, 479)
    ray.name = "S01 light"
    clear = g.node("BsdfTransparent", 152, -220)
    clear.inputs[0].default_value = (0.816, 0.872, 0.90, 1.0)
    mix = g.node("MixShader", 488, 182, "窗间透光")
    g.set(mix.inputs[0], ray.outputs["Is Shadow Ray"])
    g.set(mix.inputs[1], p.outputs[0])
    g.set(mix.inputs[2], clear.outputs[0])
    g.set(out.inputs[0], mix.outputs[0])
    return mat.name


# Opening centres above the court. Fit to Y50/4 with 8 m screen datum.
LIGHTS = (3.3, 6.7, 10.67, 13.5, 15.4, 18.3, 20.3)


def media_wall(b):
    x = WALL
    f = FLOOR

    def box(y, z, w, h, d, depth, mat):
        b.box((x - d - depth * 0.5, y, f + z), (depth, w, h), "s01_" + mat)

    # The screen, recesses and reveal profiles are separate from the
    # backing wall. No printed facsimiles of the event photographs.
    verts = [
        (x + d, side * (inner(z) + 0.11), z)
        for d in (0.18, 0.39)
        for z, side in ((f, -1), (f, 1), (HIGH, 1), (HIGH, -1))
    ]
    b.mesh(
        verts,
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        "s01_wall",
    )

    def window(y, z, w, h):
        box(y, z, w + 0.18, h + 0.18, -0.21, 0.24, "rubber")
        box(y, z, w, h, 0.021, 0.027, "inset")
        if b.lod == 2:
            return
        box(y, z, w - 0.024, h - 0.023, 0.049, 0.019, "glass")
        box(y, z - h * 0.5, w + 0.18, 0.061, -0.025, 0.156, "frame")
        count = max(2, round(w / 1.33))
        for i in range(1, count):
            box(y - w * 0.5 + w * i / count, z, 0.036, h, 0.065, 0.041, "frame")

    if b.lod < 2:
        light = b.define("s01_lit", "#fff6df", 0.36)
        p = light.node_tree.nodes.get("Principled BSDF")
        p.inputs["Emission Color"].default_value = (1.0, 0.90, 0.698, 1.0)
        p.inputs["Emission Strength"].default_value = 0.98
        # Upper control window, interior mullions and silhouettes of the
        # visible consoles. Leave the rooms on the far side undesignated.
        box(0, 13.46, 11.27, 1.14, 0.042, 0.011, "lit")
        for k in (-4.61, -3.52, -2.98, -1.7, -0.88, 0.08, 1.34, 1.9, 3.51, 4.22):
            box(k, 12.981, 0.426, 0.224, 0.054, 0.011, "shadow")
    window(0, 4.436, 10.81, 2.17)
    window(0, 13.46, 11.32, 1.21)
    box(0, 8.97, 8.32, 4.72, -0.24, 0.37, "rubber")
    box(0, 8.97, 8.16, 4.56, 0.127, 0.022, "display")
    for s in (-1, 1):
        for z, h in ((4.84, 1.24), (8.28, 1.58), (13.41, 1.25)):
            window(s * 11.58, z, 4.22, h)
        for y, w in ((s * 12.72, 2.34), (s * 8.56, 1.08)):
            box(y, 1.17, w + 0.136, 2.34, -0.22, 0.24, "rubber")
            for j in range(2 if w > 1.5 else 1):
                a = y + (j - 0.5) * w / 2 if w > 1.5 else y
                half = w / 2 if w > 1.5 else w
                box(a, 1.14, half - 0.025, 2.27, 0.017, 0.03, "door")
                if b.lod < 2:
                    box(a + 0.38 * (1 - 2 * j), 1, 0.045, 0.32, 0.043, 0.078, "trim")
            if w > 1.5:
                box(y, 2.61, 0.5, 0.184, -0.192, 0.23, "exit")
        box(s * 13.65, 7.14, 0.4, 0.72, -0.2, 0.56, "rubber")
        if b.lod < 2:
            box(s * 13.65, 7.14, 0.334, 0.626, 0.363, 0.021, "frame")
            for z in (6.76, 8.16):
                box(s * 14.42, z, 0.16, 0.19, -0.205, 0.32, "pale")
    if b.lod < 2:
        b.rod((x - 0.51, -21.16, f + 11.81), (x - 0.51, 21.16, f + 11.81), 0.047, "s01_frame", 12)
        for s in (-1, 1):
            for y in (s * a for a in LIGHTS):
                box(y, 11.92, 0.063, 0.073, -0.215, 0.738, "frame")
                box(y, 11.78, 0.31, 0.132, 0.31, 0.47, "frame")
                b.box((x - 0.634, y, f + 11.583), (0.346, 0.34, 0.261), "s01_rubber")
                b.rod((x - 0.789, y, f + 11.552), (x - 0.879, y, f + 11.485), 0.141, "s01_frame", 16, 0.124)
                b.rod((x - 0.877, y, f + 11.487), (x - 0.89, y, f + 11.478), 0.114, "s01_lens", 16)


def _game(b, x, y, mark):
    def flat(u, v, w, d, dz, mat):
        a, c = x + u - w / 2, x + u + w / 2
        l, r = y + v - d / 2, y + v + d / 2
        z = FLOOR + dz
        b.face([(a, l, z), (c, l, z), (c, r, z), (a, r, z)], "s01_" + mat)

    # A 13.40 by 6.10 m doubles rectangle with 40 mm lines inside
    # the perimeter. The numbers refer to the outside of the line.
    flat(0, 0, 7.16, 13.78, 0.002, mark)
    for s in (-1, 1):
        for u in (3.03, 2.57):
            flat(s * u, 0, 0.04, 13.4, 0.0032, "paint")
        for v in (6.68, 5.92, 2.0):
            flat(0, s * v, 6.02, 0.04, 0.0034, "paint")
        flat(0, s * 4.34, 0.04, 4.64, 0.0036, "paint")


def _net(b, x, y):
    def top(u):
        return FLOOR + 1.524 + 0.026 * (u / 3.05) ** 2

    for s in (-1, 1):
        a = x + s * 3.05
        b.box((a + 0.236 * s, y, FLOOR + 0.133), (0.512, 0.301, 0.26), "s01_post")
        b.rod((a, y, FLOOR + 0.225), (a, y, FLOOR + 1.55), 0.029, "s01_post", 12)
        if b.lod == 2:
            continue
        b.rod((a, y, FLOOR + 0.46), (a + 0.403 * s, y, FLOOR + 0.253), 0.019, "s01_post")
        for v in (-0.145, 0.145):
            b.rod(
                (a + 0.386 * s, y + v - 0.023, FLOOR + 0.067),
                (a + 0.386 * s, y + v + 0.023, FLOOR + 0.067),
                0.065,
                "s01_rubber",
                12,
            )
        b.cylinder((a, y, FLOOR + 1.555), 0.033, 0.024, "s01_trim")
    count = 5 if b.lod == 2 else 22
    for j in range(count):
        u = 6.1 * (j / count - 0.5)
        v = u + 6.1 / count
        a, c = x + u, x + v
        b.face([(a, y, top(u)), (c, y, top(v)), (c, y, top(v) - 0.038), (a, y, top(u) - 0.038)], "s01_pale")
        if b.lod < 2:
            # A thin strip at each knot, double sided in the kit.
            for row in range(1, 26):
                z = 0.032 + 0.0285 * row
                b.face(
                    [
                        (a, y, top(u) - z),
                        (c, y, top(v) - z),
                        (c, y, top(v) - z - 0.00188),
                        (a, y, top(u) - z - 0.00188),
                    ],
                    "s01_net",
                )
    if b.lod < 2:
        for j in range(220):
            u = 6.1 * j / 220 - 3.05
            z = top(u)
            b.face(
                [
                    (x + u, y, z - 0.032),
                    (x + u + 0.0017, y, z - 0.032),
                    (x + u + 0.0017, y, z - 0.75),
                    (x + u, y, z - 0.75),
                ],
                "s01_net",
            )


def court(b):
    span = inner(FLOOR)
    left = -33.5 + 0.1814 * (22.6 - FLOOR) + 0.45
    length = WALL + 0.19 - left
    mid = (WALL + 0.19 + left) * 0.5
    b.box((mid, 0, FLOOR - 0.181), (length, span * 2 + 0.18, 0.362), "s01_ramp")
    # Reflect the operating state in Y32: the retractable stands are
    # stowed, some portable nets are in place. Bounds inferred from Y50.
    for i in range(4):
        x = WALL - 4.48 - 7.745 * i
        for j in (-1, 0, 1):
            y = j * 13.87
            _game(b, x, y, "sea" if (i, j) == (1, 0) else "jade")
            if (i, j) in ((1, 1), (1, 0), (2, 0), (2, -1), (3, 0)):
                _net(b, x, y)


def sides(b):
    # Interior mullions fill the offset between the outer gold blades
    # and the inner glass. White inclined columns meet the edge beams.
    low, high = FLOOR, 21.16
    for sign in (-1, 1):
        for k in range(-19, 7):
            x = 1.531 * k
            if x >= WALL:
                continue
            corners = [
                (x + u, sign * (inner(z) - d), z)
                for d in (-0.017, 0.172)
                for u, z in ((-0.082, low), (0.082, low), (0.082, high), (-0.082, high))
            ]
            b.mesh(
                corners,
                [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
                "s01_frame",
            )
        for z in (5.61, 9.43, 13.29, 17.26, 20.84):
            b.box(
                ((WALL + REAR) * 0.5, sign * (inner(z) - 0.05), z + 0.052),
                (WALL - REAR + 0.41, 0.13, 0.105),
                "s01_frame",
            )
        for j in range(5):
            x = REAR + (WALL - REAR) * j / 4
            c = min(WALL - RADIUS - 0.24, max(REAR + 0.81, x))
            z = HIGH - 0.83
            b.rod(
                (c, sign * (inner(FLOOR) - 0.831), FLOOR - 0.07),
                (c, sign * (inner(z) - 0.821), z),
                RADIUS,
                "s01_pale",
                12 if b.lod == 2 else 48,
            )
        b.box(
            ((WALL + REAR) * 0.5, sign * (inner(FLOOR) - 0.194), FLOOR + 0.119),
            (WALL - REAR, 0.126, 0.238),
            "s01_frame",
        )


def high_windows(b):
    # The white returns cut off the paired slot windows above the trim.
    # Leave the external vertical slots in place. The lining is inside.
    lo = FLOOR + 11.025
    hi = HIGH - 0.1

    def x(z):
        return -33.5 + 4.1 * (22.6 - z) / 22.6 + 0.631

    vs = [
        (x(z) + dx, y, z)
        for dx in (0.0, 0.27)
        for z, y in ((lo, -22.21), (lo, 22.21), (hi, 22.21), (hi, -22.21))
    ]
    b.mesh(
        vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "s01_pale"
    )
    lintel = FLOOR + 8.935
    b.box((x(lo) + 0.17, 0, lo - 0.05), (0.39, 44.42, 0.118), "s01_pale")
    for j in range(-6, 7):
        w = 0.42 if abs(j) == 6 else 1.07
        y = j * 3.63
        b.box((x(lintel) + 0.062, y, lintel - 0.036), (0.26, w, 0.08), "s01_frame")
        if b.lod < 2:
            for sign in (-1, 1):
                q = y + sign * w * 0.5
                b.rod((x(lo), q, lo), (x(lintel), q, lintel), 0.037, "s01_trim")
    # Upper truss returns to either side of the rear windows.
    for s in (-1, 1):
        b.rod(
            (REAR + 0.27, s * 20.1, FLOOR + 3.2),
            (REAR - 0.79, s * 18.35, LOW + 0.27),
            0.32,
            "s01_pale",
            12 if b.lod == 2 else 40,
        )


def build(b):
    from yibin_gym_roof import build as roof
    from yibin_gym_stands import build as stands

    palette(b)
    media_wall(b)
    court(b)
    sides(b)
    high_windows(b)
    roof(b, REAR, WALL, inner(HIGH - 0.83) - 0.625, LOW, HIGH)
    stands(b, REAR, FLOOR, LOW - FLOOR)
    if b.lod < 2:
        _lights(b)


def _lights(b):
    import bpy
    from mathutils import Vector

    def pool(x, y, z, tx, ty, tz, w, h, watts):
        data = bpy.data.lights.new("S01 · 场内投光", "AREA")
        data.shape = "RECTANGLE"
        data.size = w
        data.size_y = h
        data.energy = watts
        data.color = (0.83, 0.927, 1.0)
        data.spread = 1.89
        lamp = b.b.link(bpy.data.objects.new(data.name, data))
        lamp.location = b.xyz((x, y, z))
        target = Vector(b.xyz((tx, ty, tz)))
        lamp.rotation_euler = (target - lamp.location).to_track_quat("-Z", "Y").to_euler()
        return lamp

    x = REAR + 6 * (WALL - REAR) / 32
    for i in (1, 4, 8, 11, 14):
        y = (i - 7.5) * (inner(HIGH - 0.83) - 0.625) / 8
        pool(x + 0.247, y, LOW - 0.427, x + 8.52, y, FLOOR, 0.42, 0.36, 405.0)
    for j in (-6.7, 0.0, 6.7):
        pool(WALL - 1.03, j, FLOOR + 11.11, -4.0, j, FLOOR, 0.29, 0.23, 275.0)

    # Approximate the broad sky component seen through each glazing bay.
    # Keep the small lamps and glossy daylight reflections distinct.
    for sign in (-1, 1):
        for x in (-22.0, -10.0, 2.0):
            lamp = pool(x, 20.47 * sign, 12.71, x + 1.3, 0.0, 11.46, 11.65, 12.53, 578.0)
            lamp.data.spread = 2.8
            lamp.visible_glossy = False
    for x in (-18.0, -0.32):
        lamp = pool(x, 0.0, 13.4, x, 0.0, 20.0, 15.0, 32.0, 94.0)
        lamp.data.color = (0.88, 0.875, 0.80)
        lamp.data.spread = 2.58
        lamp.visible_glossy = False
