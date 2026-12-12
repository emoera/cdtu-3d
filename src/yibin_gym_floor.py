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


def _net_finishes(b):
    """Separate powder coating, solid rubber and spun metal from the hall finishes."""
    from lookdev import Graph

    b.define("s01_hem", "#862537", 0.73)
    b.define("s01_bearing", "#bdc0bd", 0.28, 0.81)["soft_fabric"] = True
    for tyre in (False, True):
        mat = b.define("s01_tyre", "#29292b", 0.69) if tyre else b.b.mat("s01_post")
        if mat.get("soft_fabric"):
            continue
        mat["soft_fabric"] = True  # Kit interpolates normals only on these parts.
        p = mat.node_tree.nodes.get("Principled BSDF")
        g = Graph(mat.node_tree)
        xyz = g.node("TexCoord", -1400, 112, "网架米制坐标").outputs["Object"]
        rub = g.noise(xyz, 22.0, 3.2, -1150, 320, "搬动擦痕")
        grain = g.noise(xyz, 285.0, 1.8, -1150, -197, "橡胶颗粒" if tyre else "粉末涂层")
        if tyre:
            tint = g.remap(rub, 0.26, 0.76, 0.72, 1.48, -860, 359)
            gloss = g.remap(rub, 0.26, 0.76, 0.54, 0.82, -695, 69)
        else:
            # The metal lies under the paint. Grazing highlights come
            # from a thin finish over the slightly textured yellow coat.
            g.set(p.inputs["Metallic"], 0.0)
            g.set(p.inputs["Coat Weight"], 0.24)
            g.set(p.inputs["Coat Roughness"], 0.23)
            tint = g.remap(rub, 0.26, 0.76, 0.94, 1.09, -860, 359)
            gloss = g.remap(rub, 0.26, 0.76, 0.27, 0.48, -695, 69)
        g.set(p.inputs["Base Color"], g.mix(tuple(mat.diffuse_color), tint, 1.0, -487, 360, "MULTIPLY"))
        g.set(p.inputs["Roughness"], gloss)
        g.set(p.inputs["Normal"], g.bump(grain, 0.23 if tyre else 0.09, 0.00026, -531, -225))


def _counterweight(b, a, y, s):
    """Y32 shows a low rear weight, a projecting foot and a light brace.
    The wheel recesses, clamps, cable routing and finishes are inferred.
    """
    yellow, dark, steel = "s01_post", "s01_tyre", "s01_trim"

    def ring(n):
        return [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]

    n = 24 if b.lod else 32
    circle = ring(n)
    rim = ring(n - 4)
    cap = ring(n - 8)

    def p(u, v, z):
        return a + s * u, y + v, FLOOR + z

    def loft(verts, count, mat):
        """Join successive CCW rings, then close both ends."""
        end = len(verts) - count
        faces = [tuple(reversed(range(count))), tuple(range(end, end + count))]
        for start in range(0, end, count):
            for j in range(count):
                i, k = start + j, start + (j + 1) % count
                faces.append((i, k, k + count, i + count))
        b.mesh(verts, faces, mat)

    def casting(u0, u1, width, z0, z1, edge, mat=yellow):
        # Round in plan as well as across the rolled top and bottom
        # lips. Narrow support rings keep the central faces planar.
        x0, x1 = sorted((a + s * u0, a + s * u1))
        r, half = 2.3 * edge, width / 2
        corners = ((x1 - r, -half + r), (x1 - r, half - r), (x0 + r, half - r), (x0 + r, -half + r))
        arc = (0, 0.08, 0.5, 0.92, 1)
        lip = (0, 0.125, 0.875, 1) if b.lod else arc
        if b.lod and edge <= 0.004:
            arc = lip
        outline = []
        for i, (x, v) in enumerate(corners):
            for t in arc:
                angle = (i - 1 + t) * tau / 4
                outline.append((x, v, cos(angle), sin(angle)))
        bottom = [(edge * (1 - cos(t * tau / 4)), edge * (1 - sin(t * tau / 4))) for t in lip]
        layers = [(z0 + h, d) for h, d in bottom] + [(z1 - h, d) for h, d in reversed(bottom)]
        verts = [
            (x + (r - d) * c, y + v + (r - d) * t, FLOOR + z) for z, d in layers for x, v, c, t in outline
        ]
        loft(verts, len(outline), mat)

    # Rubber pad starts beyond the 40 mm line, exactly on the 2 mm mat.
    # The low chassis narrows to clear both tyres under the overhang.
    casting(0.006, 0.106, 0.131, 0.002, 0.016, 0.002, dark)
    casting(-0.034, 0.193, 0.139, 0.016, 0.055, 0.004)
    casting(0.303, 0.482, 0.196, 0.022, 0.105, 0.008)
    casting(0.139, 0.326, 0.282, 0.023, 0.105, 0.007)
    casting(0.137, 0.484, 0.286, 0.102, 0.158, 0.006)
    b.box(p(0.3105, 0, 0.1595), (0.334, 0.275, 0.004), "s01_frame")
    casting(0.135, 0.486, 0.290, 0.161, 0.178, 0.004)
    for u in (0.166, 0.455):
        for v in (-0.116, 0.116):
            b.cylinder(p(u, v, 0.1786), 0.009, 0.0016, "s01_frame", 12)
            b.cylinder(p(u, v, 0.181), 0.0065, 0.0035, steel, 6)

    axle = 0.411
    b.rod(p(axle, -0.141, 0.048), p(axle, 0.141, 0.048), 0.009, steel, 12)
    for side in (-1, 1):

        def turn(profile, mat, section):
            # Profiles run outwards from the chassis. Explicit angles
            # preserve winding on both sides and the 2 mm mat contact.
            verts = [
                (a + s * axle + r * c, y + side * v, FLOOR + 0.048 - side * r * t)
                for v, r in profile
                for c, t in section
            ]
            loft(verts, len(section), mat)

        # Rounded shoulders on a 92 mm solid tyre, a dished wheel with
        # a rolled lip, then a recessed bearing and domed axle cap.
        turn(
            (
                (0.100, 0.034),
                (0.100, 0.040),
                (0.102, 0.044),
                (0.106, 0.046),
                (0.127, 0.046),
                (0.131, 0.0445),
                (0.133, 0.041),
                (0.1336, 0.037),
                (0.1334, 0.032),
                (0.132, 0.029),
                (0.131, 0.027),
            ),
            dark,
            circle,
        )
        turn(
            (
                (0.130, 0.029),
                (0.134, 0.029),
                (0.135, 0.028),
                (0.135, 0.026),
                (0.132, 0.023),
                (0.132, 0.020),
                (0.136, 0.016),
                (0.136, 0.014),
            ),
            yellow,
            rim,
        )
        turn(((0.135, 0.014), (0.137, 0.014), (0.138, 0.013), (0.138, 0.011)), "s01_bearing", cap)
        turn(((0.137, 0.010), (0.140, 0.010), (0.143, 0.008), (0.145, 0.004)), dark, cap)

    # The end caps are separated from the cylinder sides by two
    # supporting rings. This keeps highlights parallel on the long post.
    def tube(start, end, r, section, mat=yellow):
        from mathutils import Vector

        base = Vector(start)
        axis = Vector(end) - base
        length = axis.length
        axis.normalize()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        profile = (
            (0, r - 0.001),
            (0.001, r),
            (0.002, r),
            (length - 0.002, r),
            (length - 0.001, r),
            (length, r - 0.001),
        )
        verts = [base + h * axis + radius * (u * c + v * t) for h, radius in profile for c, t in section]
        loft(verts, len(section), mat)

    tube(p(0, 0, 0.052), p(0, 0, 0.145), 0.033, rim)
    tube(p(0, 0, 0.142), p(0, 0, 0.152), 0.035, circle, "s01_bearing")
    tube(p(0, 0, 0.147), p(0, 0, 1.55), 0.024, rim)
    b.rod(p(0, -0.038, 0.118), p(0, 0.038, 0.118), 0.006, steel, 6)
    tube(p(0, 0, 0.434), p(0.224, 0, 0.172), 0.0115, cap)
    tube(p(0, 0, 0.411), p(0, 0, 0.459), 0.027, rim)
    b.rod(p(0, -0.036, 0.438), p(0, 0.036, 0.438), 0.007, steel, 6)
    b.cylinder(p(0, 0, 0.796), 0.026, 0.022, "s01_hem", n)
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

    if b.lod < 2:
        _net_finishes(b)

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
        b.rod((a, y, h - 0.754), (c, y, k - 0.754), 0.006, "s01_hem", 6)
        # In both Y32 frames (32.5 and 33 s) the burgundy hem remains
        # legible against the windows even when the strands disappear.
        b.face([(a, y, h - 0.737), (a, y, h - 0.76), (c, y, k - 0.76), (c, y, k - 0.737)], "s01_hem")
        for row in range(39):
            z = 0.035 + 0.018 * row
            b.face(
                [(a, y, h - z), (a, y, h - z - 0.00115), (c, y, k - z - 0.00115), (c, y, k - z)],
                "s01_net",
            )

    # The Y32 glazing stays visible through the 18 mm mesh. Approximate
    # 1.15 mm thread with crossed ribbons to retain edge-on visibility.
    columns = 6 if b.lod == 2 else 339
    cross_section = ((0.009, 0),) if b.lod == 2 else ((0.000575, 0), (0, 0.00047))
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
