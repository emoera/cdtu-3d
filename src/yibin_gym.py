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

# Two identifiable mobile nets in the 2022 film. Keep the mounting
# positions separate from the later four-row arrangement.
STUDY_CENTRES = ((-17.108, 0.848), (-8.041, 0.848))
STUDY_HALF_WIDTH = 3.72  # 9.067 m spacing less the 1.62 m timber strip
Y32_EYE = (-5.053, -5.073, 0.396)
Y32_AIM = (-23.078, 10.8395, 7.2485)
Y32_LENS = 17.91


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
        if b.lod == 2:
            if name == "wall":
                colour = "bf8e60"
            elif name == "inset":
                colour, met = "8399a5", 0.17
            elif name == "display":
                colour = "27303e"
            elif name in ("jade", "sea", "paint", "ramp"):
                rough = 0.67
        m = b.define("s01_" + name, "#" + colour, rough, met)
        if b.lod == 2 and name != "exit":
            continue
        if name == "wall":
            _oak(m)
        p = m.node_tree.nodes.get("Principled BSDF")
        if name == "exit":
            p.inputs["Emission Color"].default_value = m.diffuse_color
            p.inputs["Emission Strength"].default_value = 0.72 if b.lod == 2 else 1.25
        elif name == "inset":
            p.inputs["Emission Color"].default_value = (0.539, 0.632, 0.697, 1.0)
            p.inputs["Emission Strength"].default_value = 0.055
        elif name == "glass":
            p.inputs["Transmission Weight"].default_value = 0.88
            p.inputs["IOR"].default_value = 1.51
        elif name in ("jade", "sea", "paint", "ramp"):
            from yibin_gym_floor import finish

            finish(m, name)


def glazing(b):
    """Two-sided refracting envelope. Keep shadows transmissive in Cycles."""
    if b.lod == 2:
        return "glass_ys_hall"
    # Two successive refracting faces. A roughness of .06 smears
    # the entire tree crown outside the rear doors at the Y32 distance.
    mat = b.define("s01_unit", "#dfe9ec", 0.013, 0.015)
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
SCREEN = (0, 8.97, 8.32, 4.72)
LIGHTS = (3.3, 6.7, 10.67, 13.5, 15.4, 18.3, 20.3)


def media_wall(b):
    x = WALL
    f = FLOOR

    def box(y, z, w, h, d, depth, mat):
        b.box((x - d - depth * 0.5, y, f + z), (depth, w, h), "s01_" + mat)

    # Open the eight reveals in the splayed wood wall itself. For the
    # unmapped rooms beyond, restrict the fit-out to the depth visible
    # through each window. All distances are measured along the wall.
    windows = [(0, 4.436, 10.81, 2.17), (0, 13.46, 11.32, 1.21)]
    for side in (-1, 1):
        windows.extend((side * 11.58, z, 4.22, h) for z, h in ((4.84, 1.24), (8.28, 1.58), (13.41, 1.25)))
    doors = [(s * y, 1.14, w, 2.28) for s in (-1, 1) for y, w in ((12.72, 2.34), (8.56, 1.08))]
    openings = windows + doors
    levels = sorted({0.0, HIGH - f} | {z + sign * h * 0.5 for y, z, w, h in openings for sign in (-1, 1)})
    for low, high in zip(levels, levels[1:]):
        if high - low < 0.0001:
            continue
        span = inner(f + low) + 0.11
        flare = inner(f + high) - inner(f + low)
        cuts = [
            (y - w * 0.5, y + w * 0.5)
            for y, z, w, h in openings
            if z - h * 0.5 < (low + high) * 0.5 < z + h * 0.5
        ]
        start = -span
        for end, after in sorted(cuts) + [(span, span)]:
            yl = start - flare if start == -span else start
            yr = end + flare if end == span else end
            verts = [
                (x + d, y, f + v)
                for d in (0.18, 0.39)
                for y, v in ((start, low), (end, low), (yr, high), (yl, high))
            ]
            faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            if b.lod == 2:
                # Window and door heads already close the horizontal cuts.
                # Avoid double internal faces that flicker at shallow angles.
                faces = [faces[i] for i in (0, 1, 3, 5)]
            b.mesh(verts, faces, "s01_wall")
            start = after
    light = b.define("s01_lit", "#fff6df", 0.36)
    p = light.node_tree.nodes.get("Principled BSDF")
    p.inputs["Emission Color"].default_value = (1.0, 0.9, 0.698, 1.0)
    p.inputs["Emission Strength"].default_value = 0.65 if b.lod == 2 else 1.65

    corners = ((-1, -1), (-1, 1), (1, 1), (1, -1))
    for y, z, w, h in windows:
        for sign in (-1, 1):
            box(y + sign * w * 0.5, z, 0.089, h + 0.105, -0.373, 0.251, "frame")
            box(y, z + sign * h * 0.5, w, 0.068, -0.364, 0.211, "frame")
            if b.lod == 2:
                continue
            box(y + sign * (w * 0.5 - 0.021), z, 0.049, h, -1.745, 1.36, "shadow")
            box(y, z + sign * h * 0.5, w, 0.063, -1.745, 1.36, "pale")
        count = max(2, round(w / 1.4))
        if b.lod == 2:
            # Keep the panes 70 mm behind the face of the wood. No
            # transparency sorting or room-sized backing boxes in glTF.
            b.face(
                [(x + 0.25, y + a * w / 2, f + z + c * h / 2) for a, c in corners],
                "s01_lit" if y == 0 and z > 11 else "s01_inset",
            )
            # U-shaped mullions. The glass and perimeter hide the other faces.
            profile = ((0.25, -0.02), (0.195, -0.02), (0.195, 0.02), (0.25, 0.02))
            for i in range(1, count):
                u = y + w * (i / count - 0.5)
                verts = [(x + d, u + a, f + z + c * h / 2) for d, a in profile for c in (-1, 1)]
                b.mesh(verts, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], "s01_frame")
            continue
        box(y, z - h * 0.5, w + 0.12, 0.045, -0.435, 0.367, "trim")
        # Y58a / Y50: three viewpoints show unequal subdivisions left and
        # right of the screen. Looking down +X, image right is local -Y.
        # Only the two middle openings have sufficient contrast to measure.
        if z == 8.28:
            # Nominal axes set just behind the glass. Allow the ~0.26 m
            # reveal and the resulting shift against the outer aperture.
            marks = (0.33, 0.562, 0.794) if y > 0 else (0.17, 0.366, 0.562, 0.758)
            edges = [y - w * 0.5, *(y + w * (0.5 - t) for t in reversed(marks)), y + w * 0.5]
        else:
            edges = [y - w * 0.5 + w * i / count for i in range(count + 1)]
        for i, (start, end) in enumerate(zip(edges, edges[1:])):
            u = (start + end) / 2
            span = end - start
            box(u, z, span - 0.028, h - 0.024, -0.264, 0.014, "glass")
            if i:
                box(start, z, 0.04, h, -0.319, 0.124, "frame")
            if y == 0 and z > 11:
                box(u, z + 0.33, 0.73, 0.043, -1.21, 0.267, "lit")
            elif z > 6.0:
                # Recessed structure and an interrupted dark header.
                box(u, z + h * 0.5 - 0.128, span - 0.057, 0.24, -1.416, 0.103, "shadow")
                box(u + span * 0.19, z, 0.092, h, -1.547, 0.11, "trim")
        upper = not y and z > 11
        box(y, z, w + 0.12, h + 0.05, -1.799, 0.06, "lit" if upper else "inset")
        if upper:
            for k in (-4.61, -3.52, -2.98, -1.7, -0.88, 0.08, 1.34, 1.9, 3.51, 4.22):
                box(k, z - h * 0.5 + 0.146, 0.426, 0.214, -0.838, 0.058, "shadow")
                box(k, z - h * 0.5 + 0.035, 0.031, 0.062, -0.822, 0.051, "trim")

    box(*SCREEN, -0.24, 0.37, "rubber")
    box(0, 8.97, 8.16, 4.56, 0.127, 0.022, "display")
    jamb = "frame" if b.lod == 2 else "door"
    for s in (-1, 1):
        for y, w in ((s * 12.72, 2.34), (s * 8.56, 1.08)):
            box(y, 1.137, w + 0.028, 2.274, -0.402, 0.124, "shadow")
            for side in (-1, 1):
                box(y + side * w * 0.5, 1.147, 0.069, 2.294, -0.39, 0.256, jamb)
                if b.lod < 2:
                    box(y + side * (w * 0.5 - 0.039), 1.14, 0.022, 2.28, -0.292, 0.117, "frame")
            box(y, 2.298, w + 0.101, 0.088, -0.39, 0.256, jamb)
            n = 2 if w > 1.5 else 1
            for i in range(n):
                a = y - w * 0.5 + w * (i + 0.5) / n
                width = w / n
                box(a, 1.135, width - 0.045, 2.243, -0.29, 0.055, "door")
                handle = a + (0.5 * width - 0.14) * (1 - 2 * i)
                if b.lod == 2:
                    b.box((x + 0.2025, handle, f + 1.05), (0.065, 0.028, 0.324), "silver")
                else:
                    box(a, 0.076, width - 0.097, 0.117, -0.236, 0.006, "trim")
                    for dz in (-0.14, 0.14):
                        b.rod(
                            (x + 0.233, handle, f + 1.05 + dz),
                            (x + 0.168, handle, f + 1.05 + dz),
                            0.013,
                            "s01_trim",
                        )
                    b.cylinder((x + 0.17, handle, f + 1.05), 0.014, 0.324, "s01_trim")
                    for h in (0.25, 1.17, 1.99):
                        b.cylinder(
                            (x + 0.222, a + (0.5 * width - 0.03) * (2 * i - 1), f + h),
                            0.012,
                            0.091,
                            "s01_trim",
                        )
            if w > 1.5:
                box(y, 2.61, 0.506, 0.203, -0.191, 0.052, "frame")
                box(y, 2.61, 0.476, 0.174, -0.14, 0.013, "exit")
                if b.lod < 2:
                    # Inferred pictogram. The text is unreadable in Y50.
                    box(y + 0.05, 2.612, 0.062, 0.107, -0.128, 0.006, "pale")
                    for u in (-0.075, 0.104):
                        box(y + u, 2.612, 0.04, 0.011, -0.128, 0.006, "pale")
                    for u, v, a, c in (
                        (-0.12, 0.0, -0.078, 0.037),
                        (-0.12, 0.0, -0.078, -0.037),
                        (-0.019, 0.033, -0.037, -0.006),
                        (-0.037, -0.006, -0.071, -0.046),
                        (-0.03, -0.006, 0.004, -0.046),
                        (-0.034, 0.028, -0.068, 0.015),
                    ):
                        b.rod(
                            (x + 0.123, y + u, f + 2.61 + v),
                            (x + 0.123, y + a, f + 2.61 + c),
                            0.007,
                            "s01_pale",
                        )
                    b.rod(
                        (x + 0.12, y - 0.015, f + 2.665),
                        (x + 0.128, y - 0.015, f + 2.665),
                        0.012,
                        "s01_pale",
                        12,
                    )
        box(s * 13.65, 7.14, 0.4, 0.72, -0.2, 0.56, "rubber")
        if b.lod < 2:
            box(s * 13.65, 7.14, 0.334, 0.626, 0.363, 0.021, "frame")
            for z in (6.76, 8.16):
                box(s * 14.42, z, 0.16, 0.19, -0.205, 0.32, "pale")
    if b.lod == 2:
        box(0, 11.81, 42.32, 0.094, 0.463, 0.094, "frame")
        # Fold the nose of each lamp housing to meet its tilted lens.
        profile = ((0.461, 11.452), (0.461, 11.714), (0.758, 11.714), (0.952, 11.57), (0.812, 11.386))
        faces = [tuple(range(5)), tuple(reversed(range(5, 10)))]
        faces.extend((j, j + 5, (j + 1) % 5 + 5, (j + 1) % 5) for j in (0, 2, 3, 4))
        for sign in (-1, 1):
            for offset in LIGHTS:
                y = offset * sign
                box(y, 11.78, 0.31, 0.132, -0.215, 0.995, "frame")
                verts = [(x - d, y + a, f + v) for a in (-0.17, 0.17) for d, v in profile]
                b.mesh(verts, faces, "s01_rubber")
                b.face(
                    [(x - 0.886 - 0.07 * v, y + 0.114 * u, f + 11.478 + 0.092 * v) for u, v in corners],
                    "s01_lit",
                )
    else:
        b.rod((x - 0.51, -21.16, f + 11.81), (x - 0.51, 21.16, f + 11.81), 0.047, "s01_frame", 12)
        for s in (-1, 1):
            for y in (s * a for a in LIGHTS):
                box(y, 11.92, 0.063, 0.073, -0.215, 0.738, "frame")
                box(y, 11.78, 0.31, 0.132, 0.31, 0.47, "frame")
                b.box((x - 0.634, y, f + 11.583), (0.346, 0.34, 0.261), "s01_rubber")
                b.rod((x - 0.789, y, f + 11.552), (x - 0.879, y, f + 11.485), 0.141, "s01_frame", 16, 0.124)
                b.rod((x - 0.877, y, f + 11.487), (x - 0.89, y, f + 11.478), 0.114, "s01_lens", 16)

    return windows, doors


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
    lintel = FLOOR + 7.695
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


def build(b, *, study_2022=False):
    from yibin_gym_floor import court
    from yibin_gym_roof import build as roof
    from yibin_gym_stands import build as stands

    palette(b)
    windows, doors = media_wall(b)
    nets = court(b, study_2022=study_2022)
    sides(b)
    high_windows(b)
    roof(b, REAR, WALL, inner(HIGH - 0.83) - 0.625, LOW, HIGH)
    stands(b, REAR, FLOOR, LOW - FLOOR)
    if b.lod == 2:
        import yibin_gym_web

        yibin_gym_web.wall(b, windows, doors)
        yibin_gym_web.floor(b, nets)
        yibin_gym_web.roof(b)
    else:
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
        pool(x + 0.247, y, LOW - 0.427, x + 8.52, y, FLOOR, 0.42, 0.36, 126.0)
    for j in (-6.7, 0.0, 6.7):
        pool(WALL - 1.03, j, FLOOR + 11.11, -4.0, j, FLOOR, 0.29, 0.23, 137.0)

    # Approximate the broad sky component seen through each glazing bay.
    # Keep the small lamps and glossy daylight reflections distinct.
    for sign in (-1, 1):
        for x in (-22.0, -10.0, 2.0):
            lamp = pool(x, 20.47 * sign, 12.71, x + 1.3, 0.0, 11.46, 11.65, 12.53, 361.0)
            lamp.data.spread = 2.8
            lamp.visible_glossy = False
    for x in (-18.0, -0.32):
        lamp = pool(x, 0.0, 13.4, x, 0.0, 20.0, 15.0, 32.0, 79.0)
        lamp.data.color = (0.88, 0.875, 0.80)
        lamp.data.spread = 2.58
        lamp.visible_glossy = False
