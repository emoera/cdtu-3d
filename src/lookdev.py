"""Yibin daylight, procedural metric PBR detail and ripples for Blender 4.3+.
Call apply() after assembly. Keep Web exports on the plain source palette.
"""

from math import cos, radians, sin

import bpy
from mathutils import Vector

PREFIX = "Yibin • "
SUN = PREFIX + "日光"
WORLD = PREFIX + "春日薄云"


class Graph:
    """Small labeled shader-node builder. Positions are for hand editing in Blender."""

    def __init__(self, tree):
        self.tree = tree
        self.index = 0

    def node(self, kind, x, y, label=""):
        node = self.tree.nodes.new("ShaderNode" + kind)
        node.location = (x, y)
        node.label = label
        node.name = f"{PREFIX}{self.index:02d} {label or kind}"
        self.index += 1
        return node

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def op(self, op, a, b, x, y):
        n = self.node("Math", x, y)
        n.operation = op
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def vec(self, op, a, b, x, y):
        n = self.node("VectorMath", x, y)
        n.operation = op
        self.set(n.inputs[0], a)
        self.set(n.inputs["Scale"] if op == "SCALE" else n.inputs[1], b)
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def remap(self, a, lo, hi, f, t, x, y, label=""):
        n = self.node("MapRange", x, y, label)
        n.clamp = True
        for i, v in enumerate((a, lo, hi, f, t)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, a, b, fac, x, y, mode="MIX", label=""):
        n = self.node("MixRGB", x, y, label)
        n.blend_type = mode
        for i, v in enumerate((fac, a, b)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def noise(self, vec, scale, detail, x, y, label="", velocity=0):
        n = self.node("TexNoise", x, y, label)
        if velocity:
            n.noise_dimensions = "4D"
            # Simple frame expressions evaluate without external scripted drivers.
            n.inputs["W"].driver_add("default_value").driver.expression = f"frame*{velocity:.7f}"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.61
        self.set(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def bump(self, value, strength, metres, x, y, label=""):
        n = self.node("Bump", x, y, label)
        self.set(n.inputs["Height"], value)
        n.inputs["Distance"].default_value = metres
        n.inputs["Strength"].default_value = strength
        return n.outputs["Normal"]


def _sun(hour):
    # Approximate mid-April declination, CST central meridian at 120 degrees E.
    # The source AEQD grid has east, north and zenith as its X, Y and Z axes.
    lat, decl = radians(28.8), radians(9.5)
    h = radians((hour - 12) * 15 + 104.7 - 120.0)
    return Vector(
        (
            -cos(decl) * sin(h),
            cos(lat) * sin(decl) - sin(lat) * cos(decl) * cos(h),
            sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(h),
        )
    ).normalized()


def _daylight(scene, hour, quality):
    direction = _sun(hour)
    elevation = max(0.0, direction.z)
    obj = scene.objects.get(SUN)
    if not obj:
        obj = bpy.data.objects.new(SUN, bpy.data.lights.new(SUN, "SUN"))
        scene.collection.objects.link(obj)
    obj.location = direction * 250
    obj.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    obj.data.angle = radians(1.66)
    obj.data.energy = 3.95 * min(1.0, elevation / 0.68) ** 0.62
    obj.data.color = (1.0, 0.71 + 0.262 * elevation, 0.46 + 0.451 * elevation)
    world = bpy.data.worlds.get(WORLD) or bpy.data.worlds.new(WORLD)
    world.use_nodes = True
    scene.world = world
    # The soft sky has no solar disk. A compact importance map is sufficient.
    # This does not alter the camera sample count or the render engine.
    if hasattr(world, "cycles") and hasattr(world.cycles, "sample_map_resolution"):
        world.cycles.sampling_method = "MANUAL"
        world.cycles.sample_map_resolution = 512 if quality == "final" else 256
    world.node_tree.nodes.clear()
    g = Graph(world.node_tree)
    out = g.node("OutputWorld", 860, 0)
    bg = g.node("Background", 600, 0, "散射天光")
    g.set(out.inputs["Surface"], bg.outputs[0])
    bg.inputs["Strength"].default_value = 0.10 + min(1.0, elevation * 2.55) * 1.12
    # Procedural direction-space sky is shared by Cycles and EEVEE. Rays are
    # mapped onto a high cloud deck independently of the active camera.
    ray = g.node("TexCoord", -2080, 300).outputs["Generated"]
    sep = g.node("SeparateXYZ", -1860, 360)
    g.set(sep.inputs[0], ray)
    z = sep.outputs["Z"]
    rise = g.remap(z, -0.02, 0.80, 0.0, 1.0, -1630, 600)
    up = g.op("POWER", rise, 0.36, -1420, 600)
    sky = g.mix((0.818, 1.112, 1.404, 1), (0.035, 0.296, 0.755, 1), up, -980, 620, label="天际薄霾")
    dot = g.vec("DOT_PRODUCT", ray, direction, -1640, 20)
    forward = g.remap(dot, 0.18, 1.0, 0.0, 1.0, -1410, 50)
    halo = g.op("POWER", forward, 8.0, -1170, 40)
    halo = g.op("MULTIPLY", halo, 0.65, -980, 50)
    sky = g.mix(sky, (1.0, 0.76, 0.5, 1), halo, -720, 540, "ADD", "逆光散射")
    # No bright delta here. The sun lamp supplies the direct component.
    floor = g.op("MAXIMUM", z, 0.085, -1630, -250)
    factor = g.op("DIVIDE", 1.0, floor, -1410, -250)
    proj = g.vec("SCALE", ray, factor, -1200, -280)
    wind = g.vec("MULTIPLY", proj, (0.83, 1.24, 0.85), -975, -250)
    cloud = g.noise(wind, 1.60, 3.0 if quality == "preview" else 6.0, -730, -240, "卷层云")
    density = g.remap(cloud, 0.49, 0.624, 0.0, 0.84, -500, -230)
    height = g.remap(z, 0.014, 0.21, 0.0, 1.0, -490, -490)
    mask = g.op("MULTIPLY", density, height, -255, -280)
    scatter = g.mix(
        (1.074, 1.134, 1.235, 1), (1.75, 1.55, 1.31, 1), forward, -190, 100, label="云层受光"
    )
    sky = g.mix(sky, scatter, mask, 20, 440, label="高云")
    ground = g.remap(z, -0.34, -0.012, 0.0, 1.0, 10, -240)
    sky = g.mix((0.145, 0.166, 0.157, 1), sky, ground, 290, 120, label="地平线下反射")
    g.set(bg.inputs["Color"], sky)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except (TypeError, ValueError):
        pass
    scene.view_settings.exposure = 0.16
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = 32


def _shade(c, k):
    return tuple(v * k for v in tuple(c)[:3]) + (1.0,)


def _water(g, p, uv, quality):
    # Crosswind, travelling capillary waves. UV distance is in metres.
    drift = g.vec("MULTIPLY", uv, (0.77, 2.75, 1), -1420, 540)
    waves = g.noise(drift, 0.71, 2.7, -1120, 540, "横风波纹", 0.00321)
    if quality != "preview":
        offset = g.vec("MULTIPLY", uv, (3.11, 1.84, 1), -1420, 110)
        chop = g.noise(offset, 1.68, 2.45, -1120, 100, "交叉小波", -0.00536)
        waves = g.mix(waves, chop, 0.19, -840, 360)
    g.set(p.inputs["Normal"], g.bump(waves, 0.50, 0.122, -420, 130, "水波法线"))
    tint = g.noise(uv, 0.103, 3.0, -1110, -340, "藻色变化")
    colour = g.mix((0.015, 0.05, 0.052, 1), (0.061, 0.168, 0.153, 1), tint, -760, -320)
    g.set(p.inputs["Base Color"], colour)
    for key, value in [
        ("IOR", 1.333),
        ("Metallic", 0.028),
        ("Roughness", 0.066),
        ("Coat Weight", 0.44),
        ("Coat IOR", 1.333),
        ("Coat Roughness", 0.075),
        ("Transmission Weight", 0.16),
    ]:
        g.set(p.inputs[key], value)
    if p.inputs.get("Coat Normal"):
        g.set(p.inputs["Coat Normal"], p.inputs["Normal"].links[0].from_socket)


def _glass(g, p, uv):
    for key, value in [
        ("IOR", 1.51),
        ("Metallic", 0.33),
        ("Coat Weight", 0.61),
        ("Coat Roughness", 0.073),
        ("Transmission Weight", 0.115),
    ]:
        g.set(p.inputs[key], value)
    panel = g.noise(uv, 0.53, 1.4, -1020, 360, "玻璃板材微起伏")
    g.set(p.inputs["Normal"], g.bump(panel, 0.23, 0.015, -500, 350))
    rough = g.remap(panel, 0.21, 0.78, 0.059, 0.138, -500, 0)
    g.set(p.inputs["Roughness"], rough)


def _ridge(g, p, quality):
    # World-space 3D noise keeps the forest continuous across steep slopes,
    # including the point at which a planar-UV projection changes its axis.
    xyz = g.node("NewGeometry", -2370, 490, "山体世界坐标").outputs["Position"]
    sep = g.node("SeparateXYZ", -2190, 840)
    g.set(sep.inputs[0], xyz)
    low = g.remap(sep.outputs["Z"], -6.0, 120.0, 1.0, 0.0, -1910, 860, "坡脚低地")
    zone = g.noise(xyz, 0.0085, 4.0, -2140, 450, "林班")
    extent = g.op("MULTIPLY", low, 0.106, -1670, 890)
    zone = g.op("ADD", zone, extent, -1430, 760)
    canopy = g.remap(zone, 0.31, 0.69, 0.0, 1.0, -1200, 730, "山地常绿林")
    colour = g.mix((0.0054, 0.019, 0.009, 1), (0.044, 0.104, 0.028, 1), canopy, -950, 720)
    edge = g.remap(zone, 0.61, 0.745, 0.0, 1.0, -1200, 474, "林缘嫩叶")
    colour = g.mix(colour, (0.117, 0.182, 0.036, 1), edge, -740, 650)
    cell = g.node("TexVoronoi", -2120, -70, "约 7 米林冠")
    cell.voronoi_dimensions = "3D"
    cell.feature = "F1"
    cell.inputs["Scale"].default_value = 0.139
    g.set(cell.inputs["Vector"], xyz)
    lobes = g.remap(cell.outputs["Distance"], 0.035, 0.74, 1.28, 0.4, -1760, -30)
    shoots = g.noise(xyz, 0.26, 2.0 if quality == "preview" else 3.6, -1770, 380, "枝叶与灌木")
    shoots = g.remap(shoots, 0.28, 0.68, 0.38, 1.68, -1520, 310)
    crowns = g.op("MULTIPLY", shoots, lobes, -1270, 205)
    colour = g.mix(colour, crowns, 0.83, -500, 570, "MULTIPLY", "林冠亮暗")
    forest_normal = g.bump(crowns, 0.54, 1.24, -660, 140, "坡面林冠凹凸")
    # Attenuate reflected light once, add a cool scattering term once. A
    # second, paler layer only appears beyond the nearest hills.
    distance = g.node("CameraData", -1660, -480).outputs["View Distance"]
    extinction = g.op("MULTIPLY", distance, -0.000245, -1440, -480)
    trans = g.op("POWER", 2.71828183, extinction, -1230, -460)
    fog = g.op("SUBTRACT", 1.0, trans, -1000, -440)
    blue = g.remap(distance, 980.0, 3600.0, 0.0, 1.0, -1280, -720, "叠山远雾")
    air = g.mix((0.027, 0.07, 0.115, 1), (0.228, 0.364, 0.512, 1), blue, -780, -680, label="林区空气层")
    # The campus is a flat cutout at Z=0 with world XY as its metric UV.
    # Match all material channels at the edge, then blend into the hillside.
    # Below datum, bring in a weaker woodland mix on low-lying terrain.
    height = sep.outputs["Z"]
    high = g.remap(height, 3.0, 18.0, 0.0, 1.0, -1660, 1480, "坡脚到林地 3 至 18 米")
    valley = g.remap(height, -16.0, -3.0, 0.65, 0.0, -1660, 1180, "低洼绿地")
    high.node.interpolation_type = "SMOOTHERSTEP"
    valley.node.interpolation_type = "SMOOTHERSTEP"
    weight = g.op("MAXIMUM", high, valley, -1300, 1360)
    xy = g.vec("MULTIPLY", xyz, (1.0, 1.0, 0.0), -1900, -1230)
    low_colour, blades = _meadow(g, xy, quality, -1740)
    low_normal = xyz.node.outputs["Normal"]
    if quality == "final":
        low_normal = g.bump(blades, 0.22, 0.007, -540, -1720)
    delta = g.vec("SUBTRACT", forest_normal, low_normal, -690, -900)
    delta = g.vec("SCALE", delta, weight, -465, -780)
    normal = g.vec("ADD", low_normal, delta, -250, -505)
    unit = g.node("VectorMath", -72, -505, "坡脚连续法线")
    unit.operation = "NORMALIZE"
    g.set(unit.inputs[0], normal)
    g.set(p.inputs["Normal"], unit.outputs[0])
    colour = g.mix(colour, (0.0, 0.0, 0.0, 1.0), fog, -270, 540)
    g.set(p.inputs["Base Color"], g.mix(low_colour, colour, weight, -70, 840, label="草地与林区"))
    g.set(p.inputs["Roughness"], g.remap(weight, 0.0, 1.0, 0.90, 0.96, -470, 1420))
    g.set(p.inputs["Specular IOR Level"], g.remap(weight, 0.0, 1.0, 0.5, 0.085, -240, 1420))
    g.set(p.inputs["Emission Color"], air)
    g.set(p.inputs["Emission Strength"], g.op("MULTIPLY", fog, weight, -310, -1020))


def _shore(g, p, quality):
    # The lake surface is Z = -1.58 m in plan_yibin.py. Tie moisture to the
    # horizontal datum, independent of each boulder's local rotation and UV.
    xyz = g.node("NewGeometry", -1890, 440, "博翠湖岸石").outputs["Position"]
    sep = g.node("SeparateXYZ", -1610, 780)
    g.set(sep.inputs[0], xyz)
    veins = g.noise(xyz, 1.41, 4.0, -1590, 420, "砂岩色差")
    stain = g.remap(veins, 0.24, 0.74, -0.21, 0.22, -1330, 670)
    level = g.op("ADD", sep.outputs["Z"], stain, -1080, 740)
    band = g.remap(level, -1.56, -1.09, 0.92, 0.0, -870, 740, "水线湿痕")
    mix = g.remap(veins, 0.19, 0.74, 0.0, 1.0, -1340, 340)
    dry = g.mix((0.123, 0.119, 0.093, 1), (0.387, 0.325, 0.224, 1), mix, -1100, 340)
    grain = g.noise(xyz, 19.0, 2.6, -1330, -140, "砂石颗粒")
    relief = g.remap(grain, 0.28, 0.76, 0.56, 1.21, -1090, -140)
    colour = g.mix(dry, relief, 0.74, -855, 335, "MULTIPLY")
    colour = g.mix(colour, (0.035, 0.047, 0.032, 1), band, -588, 535, label="近水岩面")
    g.set(p.inputs["Base Color"], colour)
    g.set(p.inputs["Roughness"], g.remap(band, 0.0, 1.0, 0.84, 0.43, -600, -285))
    if quality != "preview":
        surface = g.mix(veins, grain, 0.29, -852, 6)
        g.set(p.inputs["Normal"], g.bump(surface, 0.36, 0.052, -486, 12, "砂岩表层"))


def _meadow(g, uv, quality, dy=0):
    # Used by both the campus and the lower slopes, in the same metric XY.
    coarse = g.noise(uv, 0.18, 5.0, -1450, 600 + dy, "草色斑块")
    coarse = g.remap(coarse, 0.28, 0.74, 0.0, 1.0, -1190, 620 + dy)
    colour = g.mix((0.069, 0.126, 0.024, 1), (0.234, 0.321, 0.069, 1), coarse, -960, 620 + dy)
    grain = g.noise(uv, 18.0, 2.0 if quality == "preview" else 4.0, -1430, 100 + dy, "草茎微纹")
    grain = g.remap(grain, 0.31, 0.68, 0.55, 1.18, -1150, 120 + dy)
    return g.mix(colour, grain, 0.54, -730, 520 + dy, "MULTIPLY"), grain


def _ground(g, p, uv, quality):
    colour, grain = _meadow(g, uv, quality)
    if quality == "final":
        g.set(p.inputs["Normal"], g.bump(grain, 0.22, 0.007, -540, 60))
    g.set(p.inputs["Roughness"], 0.90)
    g.set(p.inputs["Base Color"], colour)


def _surface(g, p, uv, name, base, quality):
    metal = p.inputs["Metallic"].default_value > 0.24
    asphalt = name == "asphalt"
    paving = name in ("paving", "tile", "brick", "darkbrick")
    stone = name in ("stone", "concrete", "yb_marble", "soil") or name in _COURT
    turf = name.startswith("ys_turf")
    if turf:
        source = g.vec("MULTIPLY", uv, (2.1, 0.68, 1), -1670, 490)
    elif metal:
        source = g.vec("MULTIPLY", uv, (0.37, 6.12, 1), -1670, 490)
    elif not stone and not (asphalt or paving):
        source = g.vec("MULTIPLY", uv, (1.84, 0.37, 1), -1670, 490)
    else:
        source = uv
    wear = g.noise(source, 0.42 if not metal else 2.6, 3.0, -1440, 550, "色差与风化")
    wear = g.remap(wear, 0.21, 0.77, 0.0, 1.0, -1180, 530)
    amount = 0.36 if asphalt else 0.19 if stone else 0.11 if metal else 0.075
    colour = g.mix(_shade(base, 1 - amount), _shade(base, 1 + amount * 0.7), wear, -935, 590)
    rough = float(p.inputs["Roughness"].default_value)
    rough = 0.316 if metal and rough > 0.43 else rough
    g.set(
        p.inputs["Roughness"],
        g.remap(wear, 0.0, 1.0, max(0.08, rough - 0.09), min(0.94, rough + 0.10), -640, -500),
    )
    if paving:
        masonry = name in ("brick", "darkbrick")
        tiles = g.node("TexBrick", -1420, -20, "错缝铺块")
        g.set(tiles.inputs["Vector"], uv)
        tiles.inputs["Scale"].default_value = 1.0
        tiles.inputs["Brick Width"].default_value = 0.24 if masonry else 0.89
        tiles.inputs["Row Height"].default_value = 0.072 if masonry else 0.45
        tiles.inputs["Mortar Size"].default_value = 0.004 if masonry else 0.0032
        tiles.inputs["Mortar Smooth"].default_value = 0.003
        tiles.inputs["Color1"].default_value = (0.83, 0.83, 0.81, 1)
        tiles.inputs["Color2"].default_value = (1.0, 0.98, 0.962, 1)
        tiles.inputs["Mortar"].default_value = (0.38, 0.36, 0.35, 1)
        tiles.offset = 0.5 if masonry else 0.0
        colour = g.mix(colour, tiles.outputs["Color"], 0.82, -680, 600, "MULTIPLY")
    if quality != "preview" or asphalt:
        grain = g.noise(
            source,
            76.0 if asphalt or name in _COURT else 55.0 if stone else 38.0,
            2.3,
            -1030,
            -30,
            "细骨料" if asphalt else "微表面",
        )
        amount = 0.30 if asphalt else 0.17 if stone else 0.047
        freckles = g.remap(grain, 0.28, 0.73, 1.0 - amount, 1.0 + amount, -830, -40)
        colour = g.mix(colour, freckles, 1.0, -425, 600, "MULTIPLY")
        if quality == "final" or asphalt or paving:
            bump_value = grain
            if paving:
                bump_value = g.mix(grain, tiles.outputs["Color"], 0.69, -610, 40)
            height = 0.007 if turf else 0.005 if asphalt else 0.003 if paving or stone else 0.00046
            g.set(p.inputs["Normal"], g.bump(bump_value, 0.23, height, -365, 20))
    if quality == "final" and name in {
        "plaster", "concrete", "stone", "cdtuf_panel", "yb_lime", "yb_ivory",
        "yb_sand", "yb_marble", "brick", "darkbrick", "paving", "tile",
    }:
        # World-space rain traces stay continuous between adjacent prefabs.
        geometry = g.node("NewGeometry", -2060, -830)
        pos = geometry.outputs["Position"]
        xyz = g.node("SeparateXYZ", -1780, -1170)
        g.set(xyz.inputs[0], pos)
        streaks = g.vec("MULTIPLY", pos, (2.27, 2.27, 0.185), -1810, -830)
        mark = g.noise(streaks, 1.75, 4.2, -1500, -830, "雨水流痕")
        patch = g.remap(mark, .44, .72, 0, 1, -1200, -870)
        foot = g.remap(xyz.outputs["Z"], .16, 1.37, .29, 0., -1190, -1270, "墙脚水迹")
        factor = g.op("ADD", foot, .095, -975, -1010)
        amount = g.op("MULTIPLY", patch, factor, -745, -1010)
        colour = g.mix(colour, (.25, .196, .124, 1), amount, -258, -764, "MULTIPLY", "积尘")
    if quality == "final" and name in ("paving", "asphalt", "stone"):
        ao = g.node("AmbientOcclusion", -740, -1420, "接缝积灰")
        ao.samples = 3
        ao.inputs["Distance"].default_value = .39
        colour = g.mix(colour, ao.outputs["Color"], .32, -45, -920, "MULTIPLY")
    g.set(p.inputs["Base Color"], colour)


_COURT = {
    "ys_sprint",
    "ys_sprintborder",
    "ys_apron",
    "ys_east",
    "ys_west",
    "ys_netball",
    "ys_key",
    "ys_turf1",
    "ys_turf2",
    "ys_surround",
}
_SHADES = {
    *_COURT,
    "ys_roof",
    "kerb",
    "sandstone",
    "slate",
    "roadpaint",
    "yellowline",
    "ys_membrane",
    "ys_fence",
    "mountain",
    "yb_sedge",
    "grass",
    "water",
    "stone",
    "asphalt",
    "concrete",
    "plaster",
    "paving",
    "tile",
    "soil",
    "brick",
    "darkbrick",
    "silver",
    "steel",
    "frame",
    "gold",
    "wood",
    "yb_lime",
    "yb_ivory",
    "yb_sand",
    "yb_marble",
    "yb_copper",
    "yb_brass",
    "yb_frame",
    "yb_glasscap",
    "cdtuf_bronze",
    "cdtuf_copper",
    "cdtuf_panel",
    "cdtuf_roof",
    "cdtuf_zinc",
    "cdtuf_sunshade",
}


def apply(scene, quality="final", hour=16.0):
    """Set a reusable daylight look. Leaves engine selection and sample counts alone."""
    if quality not in ("preview", "movie", "final"):
        raise ValueError("quality must be preview, movie or final")
    _daylight(scene, hour, quality)
    for m in bpy.data.materials:
        name = m.name
        if not (name in _SHADES or name.startswith("glass")):
            continue
        if not m.node_tree:
            continue
        tree = m.node_tree
        p = next((x for x in tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not p:
            continue
        # Only remove nodes created here. Imported textures and custom assets
        # already wired to a Principled base colour are left intact.
        for n in list(tree.nodes):
            if n.name.startswith(PREFIX):
                tree.nodes.remove(n)
        if p.inputs["Base Color"].is_linked:
            continue
        g = Graph(tree)
        if name == "mountain":
            _ridge(g, p, quality)
            continue
        if name == "sandstone":
            _shore(g, p, quality)
            continue
        uv = g.node("TexCoord", -1900, 400, "米制 UV").outputs["UV"]
        if name == "water":
            _water(g, p, uv, quality)
        elif name.startswith("glass") or name == "yb_glasscap":
            _glass(g, p, uv)
        elif name in ("grass", "yb_sedge"):
            _ground(g, p, uv, quality)
        else:
            _surface(g, p, uv, name, m.diffuse_color, quality)
    scene["Yibin daylight hour CST"] = hour
    scene["Yibin look profile"] = quality
