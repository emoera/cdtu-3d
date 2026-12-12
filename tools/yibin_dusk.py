"""CDTU Yibin • a blue-hour lighting rig and long-lens view for Blender 5.2.

Open a fresh copy of the released campus in memory. Write one PNG, never save
the input file. See docs/yibin/dusk.md for calibration and command examples.
"""

import sys
from argparse import ArgumentParser
from math import cos, radians, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
# The same local east/north map as the release camera, in metres.
YAW = radians(69.4)

AMBER = (1.0, 0.433, 0.062)
WARM = (1.0, 0.716, 0.414)
COOL = (0.72, 0.86, 1.0)


def options():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=Path("build/release/Yibin-dusk.png"))
    parser.add_argument("--width", type=int, default=3840)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--threads", type=int, default=0)
    parser.add_argument("--no-glow", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
    if args.width < 196 or args.samples < 1 or args.threads < 0:
        parser.error("width >= 196, samples >= 1, threads >= 0 required")

    def path(p):
        return p.resolve() if p.is_absolute() else (ROOT / p).resolve()

    if args.blend:
        source = path(args.blend)
    else:
        source = ROOT / "build/release/CDTU-Yibin.blend"
        if not source.is_file():
            source = Path("/workspace/shared/downloads/CDTU/Yibin/CDTU-Yibin.blend")
    if not source.is_file():
        parser.error(f"Missing campus at {source}. Pass --blend /path/to/CDTU-Yibin.blend")
    args.blend = source
    args.out = path(args.out)
    if args.out.suffix.lower() != ".png":
        args.out = args.out / "Yibin-dusk.png"
    if args.out == source:
        parser.error("Output cannot overwrite the source")
    return args


def place(xyz):
    x, y, z = xyz
    return Vector((111.0 + x * cos(YAW) - y * sin(YAW), 1.7 + x * sin(YAW) + y * cos(YAW), z))


def luminous(m, colour, level):
    p = next(node for node in m.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    if colour:
        p.inputs["Emission Color"].default_value = (*colour, 1.0)
    p.inputs["Emission Strength"].default_value = level
    # Path-traced area lights illuminate surrounding surfaces. Do not make
    # thousands of tiny window faces compete with them for light samples.
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    return m


def finish(name, colour, level):
    m = bpy.data.materials.new("夜景 · " + name)
    if not m.node_tree:
        m.use_nodes = True
    p = next(node for node in m.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = tuple(c * 0.14 for c in colour) + (1.0,)
    p.inputs["Roughness"].default_value = 0.25
    return luminous(m, colour, level)


def area(collection, name, origin, target, watts, width, colour=WARM, height=None, local=True):
    """Rectangular diffuser, long axis parallel to local X when aimed along Y."""
    pos = place(origin) if local else Vector(origin)
    aim = place(target) if local else Vector(target)
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = width
    data.size_y = height or width
    data.energy = watts
    data.color = colour
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (aim - pos).to_track_quat("-Z", "Y").to_euler()
    return obj


def evening(s):
    for obj in s.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    w = bpy.data.worlds.new("宜宾 · 日落后")
    s.world = w
    if not w.node_tree:
        w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    def node(kind, x):
        n = nt.nodes.new("ShaderNode" + kind)
        n.location = (x, 0)
        return n

    out = node("OutputWorld", 700)
    bg = node("Background", 460)
    colour = node("ValToRGB", 120)
    sep = node("SeparateXYZ", -120)
    tex = node("TexCoord", -365)
    ramp = colour.color_ramp
    ramp.elements.remove(ramp.elements[-1])
    ramp.elements[0].color = (0.0001, 0.118, 0.515, 1.0)
    for z, c in (
        (0.18, (0.00015, 0.153, 0.728, 1)),
        (0.39, (0.001, 0.038, 0.14, 1)),
        (1.0, (0.001, 0.008, 0.026, 1)),
    ):
        ramp.elements.new(z).color = c
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], colour.inputs["Fac"])
    nt.links.new(colour.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.08
    luminous(bpy.data.materials["light"], WARM, 4.6)
    # Match the distant treetops to the same air column as the ridgeline.
    # Preserve the leaf opacity mask and its near-field transmission colour.
    for name in ("Botany.sprigs", "Botany.bark"):
        foliage = bpy.data.materials[name]
        nodes = foliage.node_tree
        leaf = name.endswith("sprigs")
        luminous(foliage, None, 1.0)
        p = next(n for n in nodes.nodes if n.type == "BSDF_PRINCIPLED")
        eye = nodes.nodes.new("ShaderNodeCameraData")
        eye.location = (-1080, -450)
        haze = nodes.nodes.new("ShaderNodeMapRange")
        haze.location = (-845, -450)
        haze.clamp = True
        haze.inputs["From Min"].default_value = 210.0
        haze.inputs["From Max"].default_value = 460.0
        haze.inputs["To Max"].default_value = 0.97
        mix = nodes.nodes.new("ShaderNodeMixRGB")
        mix.location = (-270, -455)
        mix.inputs[2].default_value = (0.0009, 0.0435, 0.130, 1)
        tint = nodes.nodes.new("ShaderNodeVectorMath")
        tint.operation = "SCALE"
        tint.location = (-610, -675)
        tint.inputs["Scale"].default_value = 0.115 if leaf else 0.035
        nodes.links.new(eye.outputs["View Distance"], haze.inputs[0])
        nodes.links.new(haze.outputs[0], mix.inputs[0])
        nodes.links.new(nodes.nodes["sprigs" if leaf else "bark"].outputs["Color"], tint.inputs[0])
        nodes.links.new(tint.outputs[0], mix.inputs[1])
        nodes.links.new(mix.outputs[0], p.inputs["Emission Color"])
    # Replace the daylight component of the distant atmospheric scattering.
    terrain = bpy.data.materials["mountain"]
    shader = next(n for n in terrain.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for k in ("Emission Color", "Emission Strength"):
        for link in list(shader.inputs[k].links):
            terrain.node_tree.links.remove(link)
    luminous(terrain, (0.0008, 0.046, 0.137), 1.0)


def architecture(col):
    verts, faces, slots, indices = [], [], {}, []
    unit = 40.2 / 60.5
    offset = 0.134

    def box(x, y, z, w, d, h, material):
        start = len(verts)
        verts.extend(
            (x + u * w / 2, y + v * d / 2, z + offset + t * h / 2)
            for t in (-1, 1)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        )
        for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(start + j for j in face))
        indices.extend([slots.setdefault(material, len(slots))] * 6)

    amber = finish("内檐琥珀", AMBER, 6.0)
    crown = finish("檐口灯", WARM, 10.0)
    floor = finish("室内柔光", AMBER, 0.21)
    panel = finish("照明隔断", COOL, 2.8)
    amber_panel = finish("室内灯", AMBER, 1.65)
    rng = Random(1913)
    # Two real recesses in the west-to-east stepped courses. The emitters
    # sit inside the returns, in front of the glazed curtain wall at +2.04m.
    for x0, x1, z0, z1 in (
        (-27.0, 15.15, 17.5 * unit, 21 * unit),
        (-15.15, 27.0, 38 * unit, 41.5 * unit),
    ):
        x = (x0 + x1) / 2
        w = x1 - x0
        box(x, -28.812, z1 - 0.171, w - 0.23, 0.12, 0.084, amber)
        box(x, -28.91, z0 + 0.162, w - 0.23, 0.122, 0.061, amber)
        area(
            col,
            "内檐 · 下洗",
            (x, -28.48, z1 - 0.09),
            (x, -27.68, z0 + 0.35),
            w * 9.0,
            w - 0.42,
            AMBER,
            0.32,
        )
        area(
            col,
            "凹廊 · 天花反光",
            (x, -28.78, z0 + 0.34),
            (x, -27.9, z1),
            w * 5.6,
            w - 0.33,
            AMBER,
            0.23,
        )
        count = round(w / 1.33)
        for i in range(count):
            mid = x0 + w * (i + 0.5) / count
            glow = panel if i > count * 0.51 and x > 0 else amber_panel if i % 7 == 0 else floor
            box(mid, -27.002, (z0 + z1) / 2, w / count - 0.105, 0.016, z1 - z0 - 0.26, glow)
    # Top grazing light, staggered illuminated rooms behind the perforated
    # limestone cladding, and small downlights recessed in the soffit joints.
    box(0, -29.15, 40.15, 53.9, 0.185, 0.15, crown)
    area(col, "压顶 · 暖白下照", (0, -29.57, 40.44), (0, -29.0, 37.58), 520, 53, WARM, 0.22)
    warm = finish("阅读区", WARM, 4.2)
    dim = finish("台灯", AMBER, 0.55)
    cool = finish("工作室", COOL, 2.8)
    exit_light = finish("走廊指示", (0.134, 1.0, 0.55), 0.94)
    reflected = finish("玻璃 · 暮色", (0.037, 0.27, 0.66), 0.145)
    modules = [
        (-50.20, 27.0, 7.5 * unit, 16.9 * unit, 9, 0, 2.2),
        (-27.0, 27.0, 22 * unit, 37 * unit, 15, 1, 4.65),
        (-27.0, 27.0, 43 * unit, 40.2 - 2 * unit, 15, 0, 4.65),
    ]
    pitch = 54 / 29
    for left, right, z0, z1, rows, phase, margin in modules:
        area(
            col,
            "幕墙 · 隐蔽洗墙灯",
            ((left + right) / 2, -34.0, (z0 + z1) * 0.5),
            ((left + right) / 2, -29.0, (z0 + z1) * 0.5),
            16.0 * (right - left),
            right - left,
            WARM,
            (z1 - z0) * 0.78,
        )
        for j in range(rows):
            zb = z0 + (z1 - z0) * j / rows
            zt = zb + (z1 - z0) / rows
            u = left + margin - ((j + phase) % 2) * pitch
            while u < right - margin:
                lo = max(left + margin, u + pitch * 1.15)
                hi = min(u + 2 * pitch, right - margin)
                u += 2 * pitch
                if hi - lo < 0.10:
                    continue
                t = rng.random()
                mat = (
                    exit_light
                    if t < 0.024
                    else cool
                    if t < 0.049
                    else warm
                    if t < 0.129
                    else dim
                    if t < 0.162
                    else reflected
                )
                box(
                    (lo + hi) * 0.5,
                    -28.778,
                    (zb + zt) * 0.5,
                    hi - lo - 0.048,
                    0.014,
                    zt - zb - 0.042,
                    mat,
                )
                if j % 3 == 0 and rng.random() < 0.83:
                    box((lo + hi) * 0.5, -28.862, zt - 0.041, hi - lo - 0.049, 0.11, 0.054, crown)
    # Diffused upright fixtures along the parterre edges.
    garden_lamp = finish("步道灯柱", COOL, 4.6)
    for sign in (-1, 1):
        for y in (-207.0, -179.0, -155.0):
            x = 1.8 + sign * 11.65
            box(x, y, 1.68, 0.144, 0.128, 3.26, garden_lamp)
            box(x, y, 0.38, 0.183, 0.178, 0.76, bpy.data.materials["steel"])
            area(
                col, "步道 · 柔光", (x, y, 2.61), (x - sign * 2.6, y - 1.6, 0.18), 64.0, 0.18, COOL, 2.64
            )
    # Bronze seal and covered ground floor.
    area(col, "方印 · 泛光", (0, -34.0, 18.2), (0, -29.0, 19.7), 262, 5.6, WARM, 4.0)
    area(col, "前厅 · 门楣", (6.26, -31.0, 4.82), (6.26, -29.0, 1.2), 210.0, 38.0, AMBER, 0.29)
    box(6.26, -31.74, 5.01, 41.2, 0.09, 0.086, amber)
    area(col, "旗杆 · 上照", (1.0, -50.0, 14.2), (1.0, -46.0, 17.6), 76.0, 2.6, WARM)
    area(col, "西翼 · 门廊灯", (-40.0, -31.0, 6.3), (-40.0, -29.0, 3.7), 176.0, 16.0, WARM, 0.38)
    mesh = bpy.data.meshes.new("入夜 · 窗灯与檐灯")
    mesh.from_pydata(verts, [], faces)
    for m in slots:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", indices)
    mesh.update()
    o = bpy.data.objects.new(mesh.name, mesh)
    col.objects.link(o)
    o.location = place((0, 0, 0))
    o.rotation_euler.z = YAW


def garden(s, col):
    # Low ground wash plus bounced light on the inclined bronze lettering.
    area(col, "校徽 · 草坪灯", (1.8, -228.0, 0.72), (1.8, -221.0, 1.4), 176.0, 6.3, WARM, 0.19)
    area(col, "校徽 · 柔光", (1.8, -226.35, 4.75), (1.8, -221.0, 1.15), 272.0, 5.8, WARM, 2.27)
    area(col, "校徽 · 花台灯", (1.8, -232.0, 1.50), (1.8, -230.0, 0.41), 200.0, 10.3, WARM, 0.40)
    area(col, "花园 · 入口漫射", (1.8, -218.0, 10.2), (1.8, -218.5, 0.24), 1880.0, 25.0, COOL, 16.0)
    for sign in (-1, 1):
        x = 1.8 + sign * 3.55
        area(col, "校徽 · 铜字投光", (x, -225.15, 0.94), (1.8, -221.0, 1.56), 100.0, 1.45, WARM, 0.68)
        for j in range(4):
            x = 1.8 + sign * 8.6
            y = -207 + j * 12.7
            area(col, "树池 · 上照", (x, -1.5 + y, 0.23), (x, y, 2.3), 72.0, 0.54, WARM)
            area(col, "园路 · 洗光", (x, y - 5.0, 5.25), (x, y, 1.63), 388.0, 7.2, COOL, 3.95)
    # Place the pole lamps at the positions of their actual lamp heads.
    for o in list(s.objects):
        if not o.name.startswith("lamp ·"):
            continue
        p = o.matrix_world @ Vector((0, -1.258, 6.46))
        area(col, "校园路灯", p, p + Vector((0, 0, -6)), 46.0, 0.48, COOL, 0.31, local=False)


def lens(s, col):
    cam = bpy.data.objects.new("宜宾 · 蓝调校徽长焦", bpy.data.cameras.new("蓝调 83 mm"))
    col.objects.link(cam)
    cam.location = place((2.225, -266.25, 2.39))
    cam.rotation_euler = (place((0, -29, 17.44)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 82.7
    cam.data.sensor_width = 36
    cam.data.clip_end = 6500.0
    s.camera = cam


def glow(s):
    g = bpy.data.node_groups.new("蓝调 · 轻微灯晕", "CompositorNodeTree")
    g.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    s.compositing_node_group = g
    layer = g.nodes.new("CompositorNodeRLayers")
    layer.location = (-460, 0)
    node = g.nodes.new("CompositorNodeGlare")
    node.location = (-190, 0)
    node.inputs["Type"].default_value = "Fog Glow"
    node.inputs["Quality"].default_value = "High"
    node.inputs["Threshold"].default_value = 0.87
    node.inputs["Size"].default_value = 0.31
    node.inputs["Strength"].default_value = 0.28
    out = g.nodes.new("NodeGroupOutput")
    out.location = (170, 0)
    g.links.new(layer.outputs["Image"], node.inputs["Image"])
    g.links.new(node.outputs["Image"], out.inputs["Image"])
    s.render.use_compositing = True
    s.render.compositor_device = "CPU"


def run(args):
    bpy.ops.wm.open_mainfile(filepath=str(args.blend), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    col = bpy.data.collections.new("蓝调时刻 · 照明实验")
    s.collection.children.link(col)
    s.frame_set(631)
    evening(s)
    architecture(col)
    garden(s, col)
    lens(s, col)
    if not args.no_glow:
        glow(s)
    s.render.engine = "CYCLES"
    s.cycles.samples = args.samples
    s.cycles.use_denoising = True
    s.cycles.sample_clamp_indirect = 4.0
    s.cycles.device = "CPU"
    if args.metal:
        pref = bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type = "METAL"
        pref.refresh_devices()
        for dev in pref.devices:
            dev.use = dev.type == "METAL"
        if not any(dev.use for dev in pref.devices):
            raise RuntimeError("No Metal GPU found")
        s.cycles.device = "GPU"
    if args.threads:
        s.render.threads_mode = "FIXED"
        s.render.threads = args.threads
    s.render.resolution_percentage = 100
    s.render.resolution_x = args.width
    s.render.resolution_y = round(args.width * 9 / 16)
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(args.out)
    print("Dusk", s.camera.name, "lights", len(col.objects), "output", s.render.filepath, flush=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    run(options())
