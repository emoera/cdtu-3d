"""S01 sports hall · rolled badminton mats and portable, weighted net posts."""

from math import cos, sin, tau

from yibin_gym import FLOOR, WALL, STUDY_CENTRES, STUDY_HALF_WIDTH, inner


def _scuff(g, xyz, angle, y):
    """Sparse rubber rubs in two directions, measured in object metres."""
    along = g.vec("DOT_PRODUCT", xyz, (cos(angle), sin(angle), 0), -2470, y)
    across = g.vec("DOT_PRODUCT", xyz, (-sin(angle), cos(angle), 0), -2470, y - 251)
    axes = g.node("CombineXYZ", -2260, y)
    g.set(axes.inputs[0], along)
    g.set(axes.inputs[1], across)
    vec = g.vec("MULTIPLY", axes.outputs[0], (2.4, 10.2, 1), -2060, y)
    mark = g.node("TexVoronoi", -1775, y, "鞋底擦痕")
    mark.voronoi_dimensions = "2D"
    mark.inputs["Scale"].default_value = 1.0
    g.set(mark.inputs["Vector"], vec)
    strength = g.remap(mark.outputs["Color"], 0.74, 0.9, 0, 1, -1435, y - 218)
    edge = g.remap(mark.outputs["Distance"], 0.065, 0.23, 1, 0, -1435, y)
    return g.op("MULTIPLY", strength, edge, -1170, y)


def finish(mat, name):
    """Fine embossing on the vinyl, with paint following the same grain."""
    from lookdev import Graph

    p = mat.node_tree.nodes.get("Principled BSDF")
    if p.inputs["Base Color"].is_linked:
        return
    g = Graph(mat.node_tree)
    xyz = g.node("TexCoord", -1460, 20, "地面米制坐标").outputs["Object"]
    if name == "ramp":
        grain = g.vec("MULTIPLY", xyz, (12.0, 1.45, 1), -1200, 35)
        maple = g.noise(grain, 3.6, 2.8, -959, 35, "场边木纹")
        tint = g.remap(maple, 0.22, 0.79, 0.86, 1.16, -721, 276)
        g.set(p.inputs["Roughness"], g.remap(maple, 0.22, 0.79, 0.39, 0.49, -617, -70))
        g.set(p.inputs["Normal"], g.bump(maple, 0.11, 0.00035, -438, -282, "木纹"))
    else:
        wear = g.noise(xyz, 3.21, 3.1, -1190, 100, "场地磨耗")
        micro = g.noise(xyz, 215.0, 1.8, -1180, -258, "压纹")
        paint = name == "paint"
        tint = g.remap(wear, 0.23, 0.77, 0.943, 1.064, -856, 248)
        gloss = g.remap(wear, 0.21, 0.78, 0.32 if paint else 0.41, 0.43 if paint else 0.51, -646, 40)
        traces = g.op("MAXIMUM", _scuff(g, xyz, 0.72, -650), _scuff(g, xyz, -0.395, -1340), -954, -815)
        broken = g.remap(micro, 0.30, 0.72, 0.07, 0.26, -911, -445)
        abrasion = g.op("MULTIPLY", traces, broken, -697, -635)
        gloss = g.op("ADD", gloss, g.op("MULTIPLY", abrasion, 0.74, -470, -833), -258, -733)
        tint = g.op("MULTIPLY", tint, g.op("SUBTRACT", 1.0, abrasion, -471, -536), -233, -395)
        # Separate the embossed matte body from the thin wear coat so
        # grazing highlights are limited by the amount of finish left.
        normal = g.bump(micro, 0.14, 0.00031, -439, -274, "胶面")
        g.set(p.inputs["Normal"], normal)
        g.set(p.inputs["Specular IOR Level"], 0.0)
        g.set(p.inputs["Coat Weight"], 0.31 if paint else 0.19)
        g.set(p.inputs["Coat Normal"], normal)
        g.set(p.inputs["Coat Roughness"], gloss)
    g.set(p.inputs["Base Color"], g.mix(tuple(mat.diffuse_color), tint, 1.0, -517, 395, "MULTIPLY"))


def _game(b, x, y, mark, half_width=3.58):
    def flat(u, v, w, d, dz, mat):
        a, c = x + u - w / 2, x + u + w / 2
        y0, y1 = y + v - d / 2, y + v + d / 2
        z = FLOOR + dz
        b.face([(a, y0, z), (c, y0, z), (c, y1, z), (a, y1, z)], "s01_" + mat)

    # A 13.40 by 6.10 m doubles rectangle with 40 mm lines inside
    # the perimeter. The numbers refer to the outside of the line.
    if b.lod == 2:
        flat(0, 0, 2 * half_width, 13.78, 0.002, mark)
    else:
        # Slightly bevel the exposed 2 mm edge above the timber floor.
        corners = [
            (x + s * w, y + t * d, FLOOR + dz)
            for w, d, dz in ((half_width, 6.89, 0), (half_width - 0.002, 6.888, 0.002))
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        b.mesh(
            corners,
            [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
            "s01_" + mark,
        )
    for s in (-1, 1):
        for u in (3.03, 2.57):
            flat(s * u, 0, 0.04, 13.4, 0.0032, "paint")
        for v in (6.68, 5.92, 2.0):
            flat(0, s * v, 6.02, 0.04, 0.0034, "paint")
        flat(0, s * 4.34, 0.04, 4.64, 0.0036, "paint")


def _counterweight(b, a, y, s):
    """Y32 shows a low rear weight, a projecting foot and a light brace.
    The wheel recesses, clamps, cable routing and finishes are inferred.
    """
    yellow = "s01_post"
    dark, steel = "s01_rubber", "s01_trim"
    n = 16 if b.lod else 24

    def p(u, v, z):
        return a + s * u, y + v, FLOOR + z

    def casting(u0, u1, width, z0, z1, edge, mat=yellow):
        # Closed corner-clipped extrusion with lips on top and bottom.
        # Keep the long edges parallel to the doubles lines in the two
        # mirrored cases by sorting the end coordinates in local space.
        x0, x1 = sorted((a + s * u0, a + s * u1))
        ring = []
        for z, d in ((z0, edge), (z0 + edge, 0), (z1 - edge, 0), (z1, edge)):
            lft, rgt = x0 + d, x1 - d
            half = width / 2 - d
            r = 2.3 * edge - 0.58 * d
            ring.extend(
                (u, y + v, FLOOR + z)
                for u, v in (
                    (lft + r, -half),
                    (rgt - r, -half),
                    (rgt, r - half),
                    (rgt, half - r),
                    (rgt - r, half),
                    (lft + r, half),
                    (lft, half - r),
                    (lft, r - half),
                )
            )
        faces = [
            (i + j, i + (j + 1) % 8, i + 8 + (j + 1) % 8, i + 8 + j) for i in (0, 8, 16) for j in range(8)
        ]
        b.mesh(ring, [tuple(reversed(range(8))), *faces, tuple(range(24, 32))], mat)

    # Rubber pad starts beyond the 40 mm line, exactly on the 2 mm mat.
    # The low chassis narrows to clear both tyres under the overhang.
    casting(0.006, 0.106, 0.131, 0.002, 0.016, 0.002, dark)
    casting(-0.034, 0.193, 0.139, 0.016, 0.055, 0.004)
    casting(0.303, 0.482, 0.196, 0.022, 0.108, 0.008)
    casting(0.139, 0.326, 0.282, 0.023, 0.108, 0.007)
    casting(0.137, 0.484, 0.286, 0.101, 0.158, 0.006)
    casting(0.143, 0.478, 0.278, 0.158, 0.161, 0.001, "s01_frame")
    casting(0.135, 0.486, 0.290, 0.161, 0.178, 0.004)
    for u in (0.166, 0.455):
        for v in (-0.116, 0.116):
            b.cylinder(p(u, v, 0.179), 0.0065, 0.003, steel, 6)

    axle = 0.411
    b.rod(p(axle, -0.141, 0.048), p(axle, 0.141, 0.048), 0.009, steel, 12)
    for side in (-1, 1):

        def wheel(v):
            return p(axle, side * v, 0.048)

        # A 92 mm solid tyre with chamfered shoulders. Explicit local
        # angles keep the tread on the mat in both the stand-alone hall
        # and the rotated site, regardless of the kit's choice of up axis.
        profile = ((0.100, 0.040), (0.104, 0.046), (0.129, 0.046), (0.133, 0.040))
        tread = [
            p(axle + s * r * cos(tau * i / n), side * v, 0.048 - side * r * sin(tau * i / n))
            for v, r in profile
            for i in range(n)
        ]
        faces = [
            (j + i, j + (i + 1) % n, j + n + (i + 1) % n, j + n + i) for j in (0, n, 2 * n) for i in range(n)
        ]
        b.mesh(tread, [tuple(reversed(range(n))), *faces, tuple(range(3 * n, 4 * n))], dark)
        b.rod(wheel(0.132), wheel(0.136), 0.028, yellow, n, 0.024)
        b.rod(wheel(0.136), wheel(0.138), 0.016, steel, 12)
        b.rod(wheel(0.138), wheel(0.145), 0.011, "s01_frame", 6)

    # Socket, diagonal stay and clamping bolt. The head and foot ties
    # meet the original top cable and the folded lower hem.
    b.cylinder(p(0, 0, 0.100), 0.033, 0.098, yellow, n)
    b.cylinder(p(0, 0, 0.147), 0.035, 0.010, steel, n)
    b.rod(p(0, 0, 0.147), p(0, 0, 1.55), 0.024, yellow, n)
    b.rod(p(0, 0, 0.434), p(0.224, 0, 0.172), 0.0115, yellow, 12)
    b.cylinder(p(0, 0, 0.435), 0.027, 0.048, yellow, n)
    b.rod(p(0, -0.036, 0.438), p(0, 0.036, 0.438), 0.007, steel, 6)
    b.cylinder(p(0, 0, 0.796), 0.026, 0.022, "s01_net", n)
    b.cylinder(p(0, 0, 1.552), 0.026, 0.015, steel, n)
    b.rod(p(0.022, 0, 1.547), p(0.033, -0.006, 1.526), 0.003, "s01_pale")
    b.rod(p(0.033, -0.006, 1.526), p(0.034, -0.003, 1.257), 0.003, "s01_pale")
    b.rod(p(0.021, 0, 1.26), p(0.043, 0, 1.26), 0.005, steel)
    b.rod(p(0.043, 0, 1.239), p(0.043, 0, 1.282), 0.004, steel)
    for i in range(3):
        z = 1.249 + i * 0.006
        b.rod(p(0.022, -0.011, z), p(0.040, 0.011, z + 0.005), 0.003, "s01_pale")
        b.rod(p(0.022, 0.011, z), p(0.040, -0.011, z + 0.005), 0.003, "s01_pale")


def _net(b, x, y):
    def top(u):
        return FLOOR + 1.524 + 0.026 * (u / 3.05) ** 2

    for s in (-1, 1):
        a = x + s * 3.05
        if b.lod == 2:
            b.box((a + 0.236 * s, y, FLOOR + 0.133), (0.512, 0.301, 0.26), "s01_post")
            b.rod((a, y, FLOOR + 0.225), (a, y, FLOOR + 1.55), 0.029, "s01_post", 8)
        else:
            _counterweight(b, a, y, s)

    # A 35 mm folded tape on the head cable. Both edges share the
    # shallow sag of the suspension, 1.55 m at either doubles line.
    count = 4 if b.lod == 2 else 12
    for j in range(count):
        u = 6.1 * (j / count - 0.5)
        v = u + 6.1 / count
        a, c = x + u, x + v
        h, k = top(u), top(v)
        b.face([(a, y, h), (a, y, h - 0.035), (c, y, k - 0.035), (c, y, k)], "s01_pale")
        if b.lod == 2:
            # Keep the simplified silhouette within the original web budget.
            for z in (0.262, 0.502, 0.742):
                b.face(
                    [(a, y, h - z), (a, y, h - z - 0.018), (c, y, k - z - 0.018), (c, y, k - z)],
                    "s01_net",
                )
            continue
        b.rod((a, y, h - 0.004), (c, y, k - 0.004), 0.004, "s01_pale", 6)
        b.rod((a, y, h - 0.754), (c, y, k - 0.754), 0.006, "s01_net", 6)
        # The darker folded hem at the foot is visible against the
        # glazing in Y32, even where the individual strands disappear.
        b.face([(a, y, h - 0.737), (a, y, h - 0.76), (c, y, k - 0.76), (c, y, k - 0.737)], "s01_net")
        for row in range(39):
            z = 0.035 + 0.018 * row
            b.face(
                [(a, y, h - z), (a, y, h - z - 0.0025), (c, y, k - z - 0.0025), (c, y, k - z)],
                "s01_net",
            )

    # 18 mm mesh. Crossed ribbons keep vertical threads visible nearly
    # edge-on. Keep the warp just proud of the horizontal threads.
    columns = 6 if b.lod == 2 else 339
    cross_section = ((0.009, 0),) if b.lod == 2 else ((0.0013, 0), (0, 0.00068))
    for j in range(1, columns):
        u = 6.1 * (j / columns - 0.5)
        z = top(u)
        for dx, dy in cross_section:
            a, c = x + u - dx, x + u + dx
            y0, y1 = y + 0.00071 - dy, y + 0.00071 + dy
            b.face(
                [(a, y0, z - 0.034), (a, y0, z - 0.756), (c, y1, z - 0.756), (c, y1, z - 0.034)],
                "s01_net",
            )


def court(b, *, study_2022=False):
    span = inner(FLOOR)
    left = -33.5 + 0.1814 * (22.6 - FLOOR) + 0.45
    length = WALL + 0.19 - left
    mid = (WALL + 0.19 + left) * 0.5
    b.box((mid, 0, FLOOR - 0.181), (length, span * 2 + 0.18, 0.362), "s01_ramp")
    if study_2022:
        # Only the two surveyed courts. A full 2022 count is unknown.
        for x, y in STUDY_CENTRES:
            _game(b, x, y, "jade", STUDY_HALF_WIDTH)
            _net(b, x, y)
        return STUDY_CENTRES
    # The campus model uses the later court spacing. The net deployment
    # illustrates everyday use inferred from Y32.
    nets = []
    for i in range(4):
        x = WALL - 4.48 - 7.745 * i
        for j in (-1, 0, 1):
            y = j * 13.87
            _game(b, x, y, "sea" if (i, j) == (1, 0) else "jade")
            if (i, j) in ((1, 1), (1, 0), (2, 0), (2, -1), (3, 0)):
                _net(b, x, y)
                nets.append((x, y))
    return nets
