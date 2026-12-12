"""Y52a · Standalone study of the teaching bench in item 3, part II.

Work in mm, with +X to the observer's right, +Y to the rear and Z up.
Only the procurement constraints cited in docs/yibin/auto-bench.md are
evidence. The cabinet, controls layout and finishes are one possible fit.
No campus location, wiring, pinout or as-installed appearance is implied.
"""

from math import cos, hypot, radians, sin, tau

import bpy

from campuskit import Kit, material

SIZE = (1300, 800, 1200)
SCREEN = (508, 48, 306)
DIAGONAL = 21.5 * 25.4
ACTIVE = DIAGONAL * 16 / hypot(16, 9), DIAGONAL * 9 / hypot(16, 9)
RIM_RADIUS = 127
GRIP = 16
WHEEL_X = -288
USB = (119, 168, 217)
PLUGS = (460, 538)

# Display and all LEDs unpowered. No manufacturer colours are known.
PALETTE = {
    "enamel": ("d1d4d0", 0.36, 0.14),
    "lid": ("e5e7e0", 0.38, 0.08),
    "edge": ("444a50", 0.41, 0.11),
    "slate": ("293039", 0.35, 0.24),
    "charcoal": ("161b20", 0.42, 0.07),
    "tyre": ("222427", 0.62, 0),
    "key": ("32373a", 0.46, 0),
    "inlay": ("0e1317", 0.78, 0),
    "screen": ("101820", 0.134, 0.31),
    "metal": ("aeb4ba", 0.26, 0.86),
    "nickel": ("dcdbd4", 0.225, 0.93),
    "blue": ("0b6486", 0.36, 0.24),
    "insulator": ("16638a", 0.34, 0),
    "brass": ("cfa564", 0.30, 0.88),
    "red": ("a52920", 0.34, 0.02),
    "orange": ("dd6f24", 0.30, 0.12),
    "fuse": ("bb8364", 0.32, 0.05),
    "indicator": ("2b5646", 0.29, 0.03),
    "chalk": ("bfc6c3", 0.46, 0),
}


def mm(v):
    return tuple(d * 0.001 for d in v)


class Part(Kit):
    """One subassembly. Local axes are also the edit axes in the .blend."""

    def __init__(self, bench, name, origin=(0, 0, 0), tilt=0, yaw=0):
        super().__init__(name, bench.users_collection[0], parent=bench, uv=False)
        self.origin = mm(origin)
        self.angles = (radians(tilt), 0.0, radians(yaw))

    def slab(self, pos, size, finish, rot=0):
        self.box(mm(pos), mm(size), "y52_" + finish, radians(rot))

    def tube(self, start, end, radius, finish, sides=20):
        self.rod(mm(start), mm(end), radius * 0.001, "y52_" + finish, sides)

    def disc(self, x, y, z, r, depth, finish, n=24):
        # Front surface at y. All material lies behind the surface.
        self.tube((x, y, z), (x, y + depth, z), r, finish, n)

    def screw(self, x, y, z, r=3.5):
        self.disc(x, y - 1, z, r, 1.1, "metal", 16)
        self.disc(x, y - 1.1, z, r * 0.46, 0.2, "edge", 6)

    def band(self, centre, radius, section, width, finish, n=64, m=12):
        """Swept closed oval section in the plane of the steering wheel."""
        x, y, z = centre
        vs, fs = [], []
        for i in range(n):
            ang = i * tau / n
            for j in range(m):
                a = j * tau / m
                r = radius + section * cos(a)
                vs.append(mm((x + r * cos(ang), y - width * sin(a), z + r * sin(ang))))
                p, q = i * m, (i + 1) % n * m
                b = (j + 1) % m
                fs.append((p + j, q + j, q + b, p + b))
        self.mesh(vs, fs, "y52_" + finish)

    def done(self, bevel=0):
        obj = self.flush()
        obj.location = self.origin
        obj.rotation_euler = self.angles
        for face in obj.data.polygons:
            face.use_smooth = True
        obj.data.set_sharp_from_angle(angle=radians(42))
        if bevel:
            mod = obj.modifiers.new("折边", "BEVEL")
            mod.width = bevel * 0.001
            mod.segments = 3
            mod.limit_method = "ANGLE"
            mod.angle_limit = radians(42)
            mod.harden_normals = True
        return obj


def _desk(root):
    # Freestanding casework, sitting on adjustable feet. Leave the left
    # bay clear for the driver's legs and the pedal assembly.
    b = Part(root, "01 · 地脚与调平螺柱")
    for x in (-601, 128, 582):
        for y in (-288, 291):
            for low, high, r, m in (
                (0, 14, 23, "tyre"),
                (14, 18, 21, "metal"),
                (18, 53, 6, "metal"),
                (31, 39, 13, "edge"),
            ):
                b.tube((x, y, low), (x, y, high), r, m, 28 if r > 14 else 12)
    b.done(1.1)
    b = Part(root, "02 · 侧脚和背板")
    b.slab((-601, 0, 375), (50, 701, 672), "enamel")
    b.slab((-601, 0, 54), (54, 703, 30), "edge")
    b.slab((-242, 305, 389), (668, 29, 542), "enamel")
    b.slab((-242, -287, 685), (668, 38, 52), "edge")
    b.slab((-242, 322, 685), (668, 52, 52), "edge")
    b.done(3)
    b = Part(root, "03 · 设备柜")
    b.slab((357, 2, 66), (526, 659, 54), "edge")
    b.slab((357, 10, 402), (530, 678, 618), "enamel")
    b.slab((357, -331, 402), (499, 4, 578), "inlay")
    b.slab((357, -343, 402), (493, 20, 571), "enamel")
    b.done(2.7)
    b = Part(root, "04 · 合页、拉手与散热百叶")
    for z in (202, 600):
        b.tube((598, -353, z - 30), (598, -353, z + 30), 5, "edge")
        for h in (z - 17, z + 17):
            b.slab((595, -354, h), (23, 2, 14), "edge")
            b.screw(589, -355, h, 2.2)
    for z in (447, 562):
        b.tube((161, -354, z), (161, -380, z), 6, "metal")
    b.tube((161, -380, 441), (161, -380, 568), 6, "metal")
    b.disc(161, -355, 598, 10, 3, "metal")
    b.slab((161, -355.3, 598), (2, 0.7, 9), "inlay")
    for i in range(11):
        z = 163 + i * 10
        b.slab((357, -353.3, z), (258, 0.8, 4), "charcoal")
        b.slab((357, -355, z + 2), (259, 5, 2.8), "enamel")
        for y in (-145, 95):
            b.slab((622.2, y, z + 304), (0.8, 190, 4), "charcoal")
            b.slab((623.8, y, z + 306), (4, 191, 2.3), "enamel")
    b.done(0.52)
    b = Part(root, "05 · 台面")
    b.slab((0, 0, 726), (1300, 800, 30), "edge")
    b.slab((0, 0, 742.5), (1298, 798, 3), "lid")
    b.done(1.35)
    b = Part(root, "06 · 后部罩壳")
    b.slab((0, 264, 972), (1258, 248, 456), "enamel")
    b.slab((0, 137, 971), (1235, 7, 431), "slate")
    b.slab((0, 131, 1167), (1226, 6, 32), "blue")
    b.slab((0, 127.4, 1157), (1220, 1.3, 1.3), "chalk")
    b.done(2.4)
    b = Part(root, "07 · 后部检修盖")
    for x in (-306, 306):
        b.slab((x, 389, 967), (586, 2, 397), "edge")
        b.slab((x, 391, 967), (582, 2, 393), "enamel")
        for z in (794, 1139):
            for side in (-271, 271):
                b.disc(x + side, 392, z, 4.3, 1.8, "metal")
        for i in range(11):
            b.slab((x, 392.3, 1036 + 7 * i), (336, 1.1, 3.3), "slate")
    b.done(0.43)


def _display(root):
    b = Part(root, "08 · 嵌入式工业显示器", (WHEEL_X, 134, 970))
    b.slab((0, 7, 0), SCREEN, "charcoal")
    b.slab((0, -17.45, 0), (ACTIVE[0], 0.9, ACTIVE[1]), "screen")
    b.slab((0, -17.97, -144), (19, 0.24, 1.2), "edge")
    b.disc(225, -18, -144, 1.6, 1, "indicator")
    for x in (-246, 246):
        for z in (-145, 145):
            b.screw(x, -17, z)
    b.done(0.45)


def _panel(root):
    b = Part(root, "09 · 检测面板")
    b.slab((302, 130, 958), (588, 8, 369), "lid")
    for x in (18, 586):
        for z in (784, 1132):
            b.screw(x, 126, z)
    for z in (1118, 977, 864):
        b.slab((301, 125.65, z), (538, 0.8, 3.4), "blue")
    for x in (230, 392):
        b.slab((x, 125.85, 1048), (0.8, 0.4, 111), "edge")
    b.done(0.35)
    b = Part(root, "10 · 检测插座")
    # The visible contacts are illustrative, not a schematic or pin map.
    for x0, n, pitch in ((59, 4, 46), (265, 3, 46), (431, 3, 52)):
        for row in range(3):
            for i in range(n):
                x = x0 + i * pitch
                z = 1093 - 38 * row
                for j, colour in [(-1, "charcoal"), (1, "red" if x < 230 else "blue")]:
                    a = x + j * 9
                    b.disc(a, 120, z, 6.7, 6, colour, 16)
                    b.disc(a, 119.8, z, 3.7, 0.4, "metal", 16)
                    b.disc(a, 119.7, z, 2.4, 0.2, "inlay", 12)
                b.slab((x, 125.8, z - 12), (16, 0.36, 1.2), "edge")
    b.done()
    b = Part(root, "11 · 五只继电器和十二只保险丝")
    b.slab((149, 119, 923), (231, 15, 76), "edge")
    for j in range(5):
        x = 63 + 43 * j
        b.slab((x, 104, 923), (37, 22, 47), "charcoal")
        b.slab((x, 92.5, 930), (21, 1.2, 10), "chalk")
        b.slab((x, 91.8, 930), (12, 0.4, 2), "slate")
    b.slab((431, 119, 923), (274, 15, 76), "slate")
    for j in range(12):
        x = 315 + 21 * j
        b.slab((x, 106, 923), (18, 12, 11), "fuse")
        for dx in (-6, 6):
            b.slab((x + dx, 99.7, 923), (3, 1, 4), "metal")
    b.done(0.5)
    b = Part(root, "12 · USB × 3")
    for x in USB:
        b.slab((x, 122, 822), (32, 9, 26), "charcoal")
        b.slab((x, 117, 822), (16, 1.2, 9), "metal")
        b.slab((x, 116.25, 822), (14, 0.5, 7), "inlay")
        b.slab((x, 115.95, 824), (12, 0.4, 2.2), "insulator")
    b.done(0.34)
    for i, x in enumerate(PLUGS):
        b = Part(root, "13 · 35 芯航空插件 " + str(i + 1))
        b.slab((x, 124, 822), (54, 5, 54), "metal")
        for dx in (-22, 22):
            for dz in (-22, 22):
                b.screw(x + dx, 121.5, 822 + dz, 2.4)
        b.disc(x, 100, 822, 21, 22, "nickel", 36)
        b.disc(x, 99.8, 822, 18.5, 0.5, "inlay", 32)
        for j in range(3):
            b.disc(x, 103 + 4 * j, 822, 22, 1.4, "metal", 36)
        for r, count in ((0, 1), (5.3, 6), (10, 11), (15, 17)):
            for k in range(count):
                phi = k * tau / count
                b.disc(x + r * cos(phi), 98, 822 + r * sin(phi), 0.85, 2, "brass", 8)
        b.done()


def _simulator(root):
    b = Part(root, "14 · 模拟器机座", (WHEEL_X, -132, 744))
    b.slab((0, 0, 7), (278, 219, 14), "tyre")
    b.slab((0, 0, 66), (263, 212, 110), "slate")
    b.slab((0, 0, 122), (256, 205, 10), "key")
    b.slab((0, -107, 63), (251, 8, 91), "charcoal")
    for s in (-1, 1):
        for j in range(10):
            b.slab((132 * s, 25, 30 + j * 7), (1.4, 122, 3.8), "inlay")
    b.done(1)
    b = Part(root, "15 · 转向轴与拨片", (WHEEL_X, -301, 907), -19)
    b.disc(0, 21, 0, 28, 151, "metal", 48)
    b.disc(0, 35, 0, 43, 94, "charcoal", 48)
    for i in range(5):
        b.disc(0, 46 + i * 9, 0, 46, 4, "key", 48)
    for s in (-1, 1):
        b.slab((s * 57, 42, 0), (74, 6, 23), "edge")
        b.slab((s * 86, 42, 0), (21, 5, 102), "metal")
        b.slab((s * 86, 39.2, 36), (11, 0.9, 2), "edge")
        if s > 0:
            b.slab((s * 86, 39.2, 36), (2, 0.9, 9), "edge")
    b.done(1.6)
    b = Part(root, "16 · 方向盘", (WHEEL_X, -301, 907), -19)
    b.band((0, 0, 0), RIM_RADIUS, GRIP, 17, "tyre", 96, 20)
    b.band((0, 1.5, 0), 111.6, 0.8, 1.3, "edge", 96, 8)
    b.done()
    b = Part(root, "17 · 辐条和轮毂", (WHEEL_X, -301, 907), -19)
    b.disc(0, -15, 0, 48, 46, "charcoal", 48)
    b.disc(0, -18, 0, 37, 5, "metal", 48)
    b.disc(0, -21, 0, 33, 5, "slate", 48)
    b.slab((0, -0.5, -78), (37, 15, 87), "metal")
    b.slab((0, -9, -76), (18, 4, 57), "tyre")
    b.slab((0, -14, 48), (78, 21, 15), "slate")
    for side in (-1, 1):
        b.slab((side * 75, -4, 0), (97, 19, 52), "metal")
        b.slab((side * 73, -15, -1), (68, 11, 64), "charcoal")
        for k in range(3):
            t = tau * (k + (0 if side < 0 else 0.5)) / 3
            b.screw(26 * cos(t), -21, 26 * sin(t), 2.6)
    b.done(1.8)
    b = Part(root, "18 · 十六键、方向键与提示灯", (WHEEL_X, -301, 907), -19)
    for i in range(12):
        m = "indicator" if i < 6 else "orange" if i < 9 else "red"
        b.disc(-29.7 + 5.4 * i, -25, 48, 1.9, 2, m, 12)
    for side in (-1, 1):
        for j in range(8):
            x = side * (49 + 15 * (j % 4))
            z = 13 if j < 4 else -14
            b.disc(x, -22, z, 6.6, 3, "edge", 16)
            cap = "key"
            if j == 3:
                cap = "red" if side > 0 else "blue"
            b.disc(x, -24, z, 5.3, 3, cap, 16)
            b.disc(x, -24.3, z, 1, 0.4, "chalk", 8)
    b.disc(0, -23, 0, 14.5, 3, "inlay")
    b.slab((0, -24.7, 0), (23, 4.6, 7), "key")
    b.slab((0, -24.7, 0), (7, 4.5, 23), "key")
    b.done(0.21)


def _pedals(root):
    b = Part(root, "19 · 踏板框与防滑底垫", (WHEEL_X, 41, 0))
    for x in (-178, 178):
        for y in (-147, 147):
            b.tube((x, y, 0), (x, y, 9), 16, "tyre")
    b.slab((0, 0, 26), (419, 349, 34), "charcoal")
    b.slab((0, -115, 46), (389, 104, 6), "tyre")
    for i in range(12):
        b.slab((0, -156 + i * 7.2, 50), (317, 3.3, 2), "edge")
    b.slab((0, 124, 64), (373, 63, 42), "key")
    b.tube((-191, 111, 75), (191, 111, 75), 9, "metal")
    b.done(0.82)
    for label, x in (("离合", -113), ("刹车", 0), ("油门", 113)):
        b = Part(root, "20 · " + label, (WHEEL_X + x, 152, 75), -25)
        b.slab((0, -45, 65), (21, 22, 128), "edge")
        b.slab((0, -18, 6), (21, 53, 18), "edge")
        high = 113 if x > 0 else 92
        b.slab((0, -59, 102), (61, 8, high), "metal")
        for z in (-29, -10, 10, 29):
            for dx in (-17, 0, 17):
                b.disc(dx, -64, 102 + z, 4.7, 2, "tyre", 14)
        b.done(1.8)


def _accessories(root):
    b = Part(root, "21 · 无线键盘", (252, -134, 744), yaw=-4)
    b.slab((0, 0, 7), (355, 134, 14), "charcoal")
    for j in range(6):
        n = 18 if j else 12
        for i in range(n):
            w = 17
            x = (i - 8.5) * 19
            if not j:
                if i == 3:
                    w = 131
                    x += 57
                elif i > 3:
                    x += 114
            b.slab((x, -49 + j * 19, 16), (w, 16, 5), "key")
            if w < 25:
                b.slab((x - 3, -46 + j * 19, 18.51), (3, 1.55, 0.18), "chalk")
    b.done(0.085)
    b = Part(root, "22 · 无线鼠标", (523, -154, 744), yaw=7)
    # Crown the shell toward the palm rather than centring it over the keys.
    profile = (
        (0, 28, 48, -1),
        (3, 30, 50, -1),
        (6, 30.3, 50.3, -1),
        (11, 31, 51, -1),
        (17, 30, 50, -2),
        (23, 28, 45, -5),
        (29, 23, 34, -10),
        (33, 16, 24, -13),
        (35, 8, 13, -14),
        (35.5, 2, 3, -14),
    )
    verts, faces = [], []
    n = 32
    for i, (z, rx, ry, offset) in enumerate(profile):
        for j in range(n):
            t = j * tau / n
            verts.append(mm((rx * cos(t) * (1 - 0.065 * sin(t)), offset + ry * sin(t), z)))
            if i:
                v, w = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((v, w, w + n, v + n))
    faces.extend((tuple(range(n - 1, -1, -1)), tuple(range(len(verts) - n, len(verts)))))
    b.mesh(verts, faces, "y52_key")
    b.sphere(mm((0, 21, 27)), (0.0035, 0.010, 0.005), "y52_tyre", 20, 8)
    b.slab((0, 16, 28.1), (1, 20, 0.9), "inlay")
    b.done()


def _lead(root):
    """One visible flexible lead from the wheel case to a worktop grommet."""
    from mathutils import Vector
    from mathutils.geometry import interpolate_bezier

    b = Part(root, "24 · 模拟器外接线与线孔")
    b.disc(-212, -31, 789, 7, 11, "tyre")
    b.tube((-212, -22, 789), (-212, -12, 789), 4.9, "charcoal")
    b.tube((-67, 81, 744), (-67, 81, 746), 16, "edge")
    b.tube((-67, 81, 745.8), (-67, 81, 746.2), 10, "inlay")
    points = []
    segments = [
        ((-212, -15, 789), (-212, 13, 789), (-211, 43, 747), (-185, 43, 747)),
        ((-185, 43, 747), (-130, 43, 747), (-114, 16, 747), (-71, 16, 747)),
        ((-71, 16, 747), (-41, 16, 747), (-33, 28, 747), (-33, 47, 747)),
        ((-33, 47, 747), (-33, 67, 747), (-43, 81, 759), (-54, 81, 759)),
        ((-54, 81, 759), (-61, 81, 759), (-67, 81, 755), (-67, 81, 745)),
    ]
    for control in segments:
        path = interpolate_bezier(*(Vector(p) for p in control), 12)
        points.extend(path[1:] if points else path)
    verts, faces = [], []
    axis = Vector((1, 0, 0))
    for i, p in enumerate(points):
        direction = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        side = direction.cross(axis).normalized()
        axis = side.cross(direction).normalized()
        for j in range(10):
            a = j * tau / 10
            verts.append(mm(p + 3 * (cos(a) * axis + sin(a) * side)))
            if i:
                v, w = (i - 1) * 10 + j, (i - 1) * 10 + (j + 1) % 10
                faces.append((v, w, w + 10, v + 10))
    faces.extend((tuple(range(9, -1, -1)), tuple(range(len(verts) - 10, len(verts)))))
    b.mesh(verts, faces, "y52_tyre")
    b.done()


def finishes():
    """Object-scale finish variations for the .blend. Export core PBR to GLB first."""
    from lookdev import Graph

    for name in ("lid", "enamel", "edge", "tyre", "charcoal", "metal", "screen", "key", "slate"):
        mat = bpy.data.materials["y52_" + name]
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if shader.inputs["Roughness"].is_linked:
            continue
        g = Graph(mat.node_tree)
        xyz = g.node("TexCoord", -1510, 0, "局部米制坐标").outputs["Object"]
        scale = {"metal": (17, 17, 1), "screen": (1, 1, 2.2)}.get(name, (1, 1, 1))
        grain = g.vec("MULTIPLY", xyz, scale, -1240, 40)
        cloud = g.noise(grain, 9.8, 3.5, -1000, 285, "擦拭痕")
        rough = shader.inputs["Roughness"].default_value
        strength = 0.084 if name in ("screen", "tyre") else 0.047
        g.set(
            shader.inputs["Roughness"],
            g.remap(cloud, 0.26, 0.74, rough - strength, rough + strength, -610, 257),
        )
        if name == "screen":
            continue
        amount = 0.00023 if name == "tyre" else 0.000058
        grain = g.noise(grain, 342.0, 2.0, -985, -115, "注塑与涂层纹理")
        g.set(shader.inputs["Normal"], g.bump(grain, 0.23, amount, -545, -163, "表面微起伏"))
        tint = g.remap(cloud, 0.24, 0.76, 0.973, 1.027, -699, 510)
        g.set(
            shader.inputs["Base Color"], g.mix(tuple(mat.diffuse_color), tint, 1.0, -354, 481, "MULTIPLY")
        )


def _legends(root):
    b = Part(root, "23 · 面板丝印")
    # Generic printed legends, not nameplates or a reconstruction of a manual.
    for text, x, y, z, size, ink in (
        ("CAN", 495, 125.8, 1107, 8, "slate"),
        ("12 V", 119, 125.8, 1107, 8, "slate"),
        ("VCU", 307, 125.8, 1107, 8, "slate"),
        ("USB", 64, 125.8, 822, 10, "slate"),
        ("35P", 401, 125.8, 822, 10, "slate"),
        ("I / O", 301, 125.8, 822, 10, "slate"),
        ("FUSE    5A", 429, 111.35, 945, 9, "chalk"),
        ("EPS     /     EHB     /     VCU", 444, 127.8, 1171, 11, "lid"),
    ):
        obj = b.text(text, mm((x, y, z)), size * 0.001, "y52_" + ink, depth=0.0001)
        obj.name = "23 · 丝印 " + text
        obj.data.resolution_u = 3


def build(collection):
    """Create an isolated, movable asset parented to its floor centre."""
    root = bpy.data.objects.new("Y52a · 线控综合实训台 · 布局推定", None)
    root.empty_display_size = 0.095
    collection.objects.link(root)
    root["procurement"] = "N5100012024002525 · 项目一 · 序号3 · 二 · 线控综合实训台"
    root["assumptions"] = "采购指标建模。未确认实物样式、摆位与房间。"
    root["specified_dimensions_mm"] = list(SIZE)
    root["tolerance_mm"] = 2
    for key, (rgb, rough, metal) in PALETTE.items():
        material("y52_" + key, "#" + rgb, rough, metal)
    _desk(root)
    _display(root)
    _panel(root)
    _simulator(root)
    _pedals(root)
    _accessories(root)
    _legends(root)
    _lead(root)
    return root
