"""Pidu Campus daylight, Poly Haven CC0 sky & 2K PBR scans, and procedural metric shading.

Call apply(scene, quality='final', hour=10.1) after geometry assembly.
Web GLB exports run before lookdev.apply() and keep the plain portable palette.
"""

from math import atan2, cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

PREFIX = "Pidu · "
SUN = PREFIX + "日光"
WORLD = PREFIX + "蓉城晴空"
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "realism"
_SKY_AZIMUTH = radians(-34.2334)


class _Graph:
    """Labeled shader-node builder for readable node trees in Blender."""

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

    def noise(self, vec, scale, detail, x, y, label="", velocity=0.0):
        n = self.node("TexNoise", x, y, label)
        if velocity:
            n.noise_dimensions = "4D"
            n.inputs["W"].driver_add("default_value").driver.expression = f"frame*{velocity:.7f}"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.60
        self.set(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def bump(self, value, strength, metres, x, y, label="", normal=None):
        n = self.node("Bump", x, y, label)
        self.set(n.inputs["Height"], value)
        n.inputs["Distance"].default_value = metres
        n.inputs["Strength"].default_value = strength
        if normal is not None:
            self.set(n.inputs["Normal"], normal)
        return n.outputs["Normal"]


def _load_image(filename, non_color=False):
    path = ASSETS / filename
    if not path.is_file():
        return None
    im = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    return im


def _sun_dir(hour):
    """Solar direction in AEQD (+X east, +Y north, +Z zenith) for Pidu, Chengdu."""
    lat = radians(30.7902409)
    decl = radians(11.5)
    h = radians((hour - 12.0) * 15.0 + 103.8842376 - 120.0)
    return Vector(
        (
            -cos(decl) * sin(h),
            cos(lat) * sin(decl) - sin(lat) * cos(decl) * cos(h),
            sin(lat) * sin(decl) + cos(lat) * cos(decl) * cos(h),
        )
    ).normalized()


def _daylight(scene, hour, quality):
    direction = _sun_dir(hour)
    elevation = max(0.08, direction.z)
    obj = scene.objects.get(SUN)
    if not obj:
        obj = bpy.data.objects.new(SUN, bpy.data.lights.new(SUN, "SUN"))
        scene.collection.objects.link(obj)
    obj.location = direction * 280.0
    obj.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    obj.data.angle = radians(1.15)
    obj.data.energy = 4.65 * min(1.0, elevation / 0.65) ** 0.55
    obj.data.color = (1.0, 0.80 + 0.16 * elevation, 0.62 + 0.28 * elevation)

    world = bpy.data.worlds.get(WORLD) or bpy.data.worlds.new(WORLD)
    world.use_nodes = True
    scene.world = world
    if hasattr(world, "cycles") and hasattr(world.cycles, "sample_map_resolution"):
        world.cycles.sampling_method = "MANUAL"
        world.cycles.sample_map_resolution = 512 if quality == "final" else 256
    world.node_tree.nodes.clear()
    g = _Graph(world.node_tree)

    hdri = _load_image("kloofendal_48d_partly_cloudy_puresky_4k.hdr") if quality != "preview" else None
    if hdri is not None:
        tc = g.node("TexCoord", -1400, 260, "天球方向")
        rot = g.node("VectorRotate", -1150, 240, "郫都日照方位")
        rot.rotation_type = "Z_AXIS"
        rot.inputs["Angle"].default_value = _SKY_AZIMUTH - atan2(direction.y, direction.x)
        g.set(rot.inputs[0], tc.outputs["Generated"])
        sky = g.node("TexEnvironment", -860, 240, "Poly Haven CC0 晴空")
        sky.image = hdri
        sky.interpolation = "Linear"
        g.set(sky.inputs["Vector"], rot.outputs[0])
        # Cap solar disc luminance so SUN lamp provides clean sharp shadows
        cap = g.node("VectorMath", -520, 280, "天光上限")
        cap.operation = "MINIMUM"
        g.set(cap.inputs[0], sky.outputs[0])
        g.set(cap.inputs[1], (5.5, 5.5, 5.5))
        lp = g.node("LightPath", -820, -80)
        glint = g.op("MULTIPLY", lp.outputs["Is Glossy Ray"], 0.22, -560, -140)
        cam = g.op("MULTIPLY", lp.outputs["Is Camera Ray"], 0.78, -560, 0)
        power = g.op("ADD", 0.68, g.op("ADD", cam, glint, -340, -60), -140, -60)
        bg = g.node("Background", 120, 220, "盆地晴空漫射")
        g.set(bg.inputs["Color"], cap.outputs[0])
        g.set(bg.inputs["Strength"], power)
        out = g.node("OutputWorld", 400, 220)
        g.set(out.inputs["Surface"], bg.outputs[0])
    else:
        out = g.node("OutputWorld", 860, 0)
        bg = g.node("Background", 600, 0, "盆地漫射天光")
        g.set(out.inputs["Surface"], bg.outputs[0])
        bg.inputs["Strength"].default_value = 0.14 + min(1.0, elevation * 2.4) * 1.15
        ray = g.node("TexCoord", -2080, 300).outputs["Generated"]
        sep = g.node("SeparateXYZ", -1860, 360)
        g.set(sep.inputs[0], ray)
        z = sep.outputs["Z"]
        rise = g.remap(z, -0.02, 0.82, 0.0, 1.0, -1630, 600)
        up = g.op("POWER", rise, 0.38, -1420, 600)
        sky = g.mix((0.84, 1.08, 1.32, 1.0), (0.055, 0.31, 0.74, 1.0), up, -980, 620, label="成都盆地薄雾")
        dot = g.vec("DOT_PRODUCT", ray, direction, -1640, 20)
        forward = g.remap(dot, 0.16, 1.0, 0.0, 1.0, -1410, 50)
        halo = g.op("MULTIPLY", g.op("POWER", forward, 7.5, -1170, 40), 0.60, -980, 50)
        sky = g.mix(sky, (1.0, 0.78, 0.54, 1.0), halo, -720, 540, "ADD", "日晕散射")
        ground = g.remap(z, -0.32, -0.01, 0.0, 1.0, 10, -240)
        sky = g.mix((0.18, 0.20, 0.19, 1.0), sky, ground, 290, 120, label="城市地平反射")
        g.set(bg.inputs["Color"], sky)

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except (TypeError, ValueError):
        pass
    scene.view_settings.exposure = 0.22
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = 32


def _shade(c, k):
    return tuple(v * k for v in tuple(c)[:3]) + (1.0,)


def _water(g, p, uv, quality, turquoise=False, narrow=False):
    drift = g.vec("MULTIPLY", uv, (0.72, 2.55, 1.0), -1420, 540)
    waves = g.noise(drift, 0.85 if turquoise else 0.68, 2.8, -1120, 540, "水面波纹", 0.0029)
    if quality != "preview":
        offset = g.vec("MULTIPLY", uv, (2.95, 1.75, 1.0), -1420, 110)
        chop = g.noise(offset, 1.85 if turquoise else 1.62, 2.4, -1120, 100, "交叉微浪", -0.0048)
        waves = g.mix(waves, chop, 0.24, -840, 360)
    depth = .019 if narrow else .056 if turquoise else .081
    g.set(p.inputs["Normal"], g.bump(waves, .40, depth, -420, 130, "水面法线"))
    tint = g.noise(uv, 0.14 if turquoise else 0.095, 3.0, -1110, -340, "水体深浅")
    if narrow:
        # Tile under still water is visible near normal incidence only.
        colour = g.mix((.032,.147,.143,1.), (.078,.241,.217,1.),tint,-760,-320)
    elif turquoise:
        colour = g.mix((0.06, 0.30, 0.29, 1.0), (0.14, 0.46, 0.44, 1.0), tint, -760, -320)
    else:
        # Natural Sichuan emerald-jade Jiuzhou Lake water (P12/P14)
        colour = g.mix((0.020, 0.068, 0.048, 1.0), (0.056, 0.162, 0.115, 1.0), tint, -760, -320)
    g.set(p.inputs["Base Color"], colour)
    for key, value in [
        ("IOR", 1.333),
        ("Metallic", 0.02),
        ("Roughness", 0.052),
        ("Coat Weight", 0.52),
        ("Coat IOR", 1.333),
        ("Coat Roughness", 0.060),
        ("Transmission Weight", 0.16),
    ]:
        g.set(p.inputs[key], value)
    if p.inputs.get("Coat Normal"):
        g.set(p.inputs["Coat Normal"], p.inputs["Normal"].links[0].from_socket)


def _glass(g, p, uv):
    for key, value in [
        ("IOR", 1.52),
        ("Metallic", 0.36),
        ("Coat Weight", 0.68),
        ("Coat Roughness", 0.055),
        ("Transmission Weight", 0.14),
    ]:
        g.set(p.inputs[key], value)
    panel = g.noise(uv, 0.52, 1.6, -1020, 360, "幕墙玻璃起伏")
    g.set(p.inputs["Normal"], g.bump(panel, 0.24, 0.018, -500, 350))
    g.set(p.inputs["Roughness"], g.remap(panel, 0.20, 0.78, 0.048, 0.125, -500, 0))


def _clear_architectural_glass(m, tint=(0.74, 0.88, 0.90, 1.0), refl=(0.30, 0.46, 0.54, 1.0), min_refl=0.22):
    """Physical Fresnel semi-transparent architectural glazing so walk-in & behind-glass interiors read cleanly."""
    tr = m.node_tree
    tr.nodes.clear()
    g = _Graph(tr)
    coords = g.node("NewGeometry", -1450, 120, "玻璃位置").outputs["Position"]
    bow = g.noise(coords, 0.42, 1.8, -1200, 120, "玻璃微曲")
    normal = g.bump(bow, 0.22, 0.020, -920, 120, "微扰法线")
    fres = g.node("Fresnel", -680, 280, "菲涅尔反射")
    fres.inputs["IOR"].default_value = 1.52
    g.set(fres.inputs["Normal"], normal)
    fac = g.remap(fres.outputs[0], 0.04, 1.0, min_refl, 0.92, -440, 280)
    trans = g.node("BsdfTransparent", -420, 20, "室内透射")
    trans.inputs[0].default_value = tint
    gloss = g.node("BsdfGlossy", -420, -180, "镀膜反射")
    gloss.inputs["Color"].default_value = refl
    gloss.inputs["Roughness"].default_value = 0.048
    g.set(gloss.inputs["Normal"], normal)
    mix = g.node("MixShader", -140, 80, "通透建筑幕墙")
    g.set(mix.inputs[0], fac)
    g.set(mix.inputs[1], trans.outputs[0])
    g.set(mix.inputs[2], gloss.outputs[0])
    out = g.node("OutputMaterial", 140, 80)
    g.set(out.inputs[0], mix.outputs[0])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "DITHERED"


def _dome_skylight(m):
    """Translucent ClearStrong® daylight ridge membrane on Broadwell Gen-5 Air-Dome."""
    tr = m.node_tree
    tr.nodes.clear()
    g = _Graph(tr)
    diff = g.node("BsdfTranslucent", -360, 120, "采光膜漫透射")
    diff.inputs[0].default_value = (0.86, 0.92, 0.95, 1.0)
    princ = g.node("BsdfPrincipled", -360, -140, "膜面反光")
    princ.inputs["Base Color"].default_value = (0.88, 0.93, 0.96, 1.0)
    princ.inputs["Roughness"].default_value = 0.34
    mix = g.node("MixShader", -80, 40, "ClearStrong 采光带")
    mix.inputs[0].default_value = 0.52
    g.set(mix.inputs[1], diff.outputs[0])
    g.set(mix.inputs[2], princ.outputs[0])
    out = g.node("OutputMaterial", 180, 40)
    g.set(out.inputs[0], mix.outputs[0])


# Poly Haven 2K PBR scan specifications: (texture_stem, tile_metres, diff_boost, diff_mix, normal_strength, rough_range)
_SCANS = {
    "grass": ("grass_ground", 2.51, 1.38, 0.76, 0.82, (0.68, 0.95)),
    "pd_urban_green": ("grass_ground", 3.40, 1.25, 0.72, 0.68, (0.72, 0.96)),
    "asphalt": ("asphalt_04", 4.04, 0.68, 0.76, 0.68, (0.42, 0.88)),
    "pd_city_road": ("asphalt_04", 5.20, 0.72, 0.72, 0.58, (0.48, 0.90)),
    "paving": ("concrete_tiles_02", 2.72, 2.35, 0.62, 0.85, (0.36, 0.80)),
    "tile": ("concrete_tiles_02", 2.20, 1.80, 0.55, 0.76, (0.38, 0.78)),
    "pd_urban_pave": ("concrete_tiles_02", 4.20, 1.85, 0.58, 0.62, (0.48, 0.86)),
    "stone": ("concrete_wall_009", 1.805, 1.28, 0.34, 0.50, (0.48, 0.84)),
    "concrete": ("concrete_wall_009", 1.805, 1.30, 0.44, 0.56, (0.52, 0.88)),
    "plaster": ("concrete_wall_009", 1.805, 2.25, 0.20, 0.30, (0.58, 0.86)),
    "kerb": ("concrete_wall_009", 1.60, 1.45, 0.42, 0.54, (0.56, 0.88)),
    "sandstone": ("concrete_wall_009", 1.75, 1.35, 0.46, 0.62, (0.56, 0.90)),
    "pd_stone": ("concrete_wall_009", 1.805, 1.75, 0.28, 0.42, (0.46, 0.80)),
    "pd_granite_beige": ("concrete_wall_009", 1.85, 1.85, 0.24, 0.36, (0.48, 0.80)),
    "pd_granite_rough": ("concrete_wall_009", 1.45, 1.05, 0.50, 0.78, (0.64, 0.94)),
    "pd_terracotta_granite": ("concrete_wall_009", 1.55, 1.25, 0.30, 0.42, (0.28, 0.54)),
    "pd_porphyry": ("concrete_wall_009", 1.40, 1.15, 0.44, 0.68, (0.56, 0.86)),
    "pd_taupe_stone": ("concrete_wall_009", 1.80, 1.65, 0.26, 0.40, (0.48, 0.78)),
    "pd_champagne_stone": ("concrete_wall_009", 1.80, 1.75, 0.22, 0.34, (0.46, 0.76)),
    "pd_pink_plaque": ("concrete_wall_009", 1.60, 1.60, 0.24, 0.32, (0.42, 0.68)),
    "pd_ochre_stone": ("concrete_wall_009", 1.65, 1.60, 0.32, 0.54, (0.56, 0.86)),
    "pd_dewu_red": ("concrete_wall_009", 1.75, 1.30, 0.26, 0.42, (0.58, 0.86)),
    "pd_changhong_orange": ("concrete_wall_009", 2.10, 1.55, 0.18, 0.30, (0.48, 0.76)),
    "pd_dorm_accent": ("concrete_wall_009", 1.90, 1.50, 0.20, 0.32, (0.54, 0.82)),
    "pd_ivory": ("concrete_wall_009", 1.805, 2.35, 0.18, 0.28, (0.48, 0.78)),
    "pd_cream": ("concrete_wall_009", 1.805, 2.30, 0.19, 0.30, (0.54, 0.82)),
    "pd_plaster": ("concrete_wall_009", 1.805, 2.15, 0.22, 0.32, (0.56, 0.84)),
    "pd_plinth": ("concrete_wall_009", 1.805, 1.15, 0.42, 0.56, (0.54, 0.88)),
    "pd_roof": ("concrete_wall_009", 2.80, 1.15, 0.48, 0.54, (0.64, 0.92)),
    "pd_plain": ("concrete_wall_009", 8.50, 1.12, 0.52, 0.42, (0.72, 0.95)),
    "pd_city_0": ("concrete_wall_009", 3.60, 1.75, 0.26, 0.34, (0.62, 0.88)),
    "pd_city_1": ("concrete_wall_009", 3.60, 1.60, 0.28, 0.36, (0.64, 0.90)),
    "pd_city_2": ("concrete_wall_009", 3.60, 1.85, 0.26, 0.34, (0.60, 0.88)),
    "pd_city_3": ("concrete_wall_009", 3.60, 1.55, 0.28, 0.36, (0.62, 0.88)),
    "pd_city_4": ("concrete_wall_009", 3.60, 1.65, 0.28, 0.36, (0.64, 0.90)),
    "pd_city_5": ("concrete_wall_009", 3.60, 1.80, 0.26, 0.34, (0.62, 0.88)),
    "pd_city_roof": ("concrete_wall_009", 4.00, 1.05, 0.48, 0.48, (0.68, 0.94)),
    "pd_city_parapet": ("concrete_wall_009", 2.40, 1.35, 0.36, 0.44, (0.62, 0.90)),
    "pd_city_base": ("concrete_wall_009", 2.20, 1.10, 0.44, 0.52, (0.64, 0.90)),
    "pd_riprap_0": ("concrete_wall_009", 1.25, 0.95, 0.52, 0.78, (0.62, 0.94)),
    "pd_riprap_1": ("concrete_wall_009", 1.25, 1.15, 0.52, 0.78, (0.60, 0.92)),
    "pd_riprap_2": ("concrete_wall_009", 1.25, 0.82, 0.52, 0.78, (0.64, 0.95)),
    "pd_greybrick": ("concrete_wall_009", 1.65, 0.92, 0.34, 0.52, (0.62, 0.90)),
    "pd_redbrick": ("concrete_wall_009", 1.65, 1.25, 0.30, 0.48, (0.60, 0.88)),
    "pd_roof_tile": ("concrete_wall_009", 1.80, 0.65, 0.32, 0.50, (0.52, 0.84)),
    "brick": ("concrete_wall_009", 1.65, 1.18, 0.32, 0.48, (0.60, 0.88)),
    "darkbrick": ("concrete_wall_009", 1.65, 0.85, 0.34, 0.52, (0.62, 0.90)),
}


def _lawn_warp(g, uv, coord, amplitude=0.68):
    """Domain-warp lawn scan UVs smoothly in metres so large grass expanses never show tiling."""
    pos = g.vec("ADD", uv, (0.0, 0.0, 19.71), -2800, -1700)
    patch = g.node("TexNoise", -2580, -1700, "草皮疏密缓变")
    patch.inputs["Scale"].default_value = 0.29
    patch.inputs["Detail"].default_value = 0.0
    g.set(patch.inputs["Vector"], pos)
    shift = g.vec("SUBTRACT", patch.outputs["Color"], (0.5, 0.5, 0.5), -2340, -1750)
    shift = g.vec("MULTIPLY", shift, (amplitude, amplitude, 0.0), -2120, -1750)
    return g.vec("ADD", coord, shift, -1900, -1600)


def _apply_wood_scan(g, p, uv, base):
    diff_im = _load_image("white_oak_veneer_diff_1k.jpg")
    rough_im = _load_image("white_oak_veneer_rough_1k.jpg", non_color=True)
    if not diff_im:
        return False
    coord = g.vec("SCALE", uv, 0.95, -1800, 300)
    td = g.node("TexImage", -1500, 420, "Poly Haven · white_oak diff")
    td.image = diff_im
    g.set(td.inputs[0], coord)
    colour = g.mix(tuple(base), td.outputs[0], 0.55, -900, 420, "MULTIPLY")
    g.set(p.inputs["Base Color"], colour)
    if rough_im:
        tr = g.node("TexImage", -1500, 120, "Poly Haven · white_oak rough")
        tr.image = rough_im
        g.set(tr.inputs[0], coord)
        g.set(p.inputs["Roughness"], g.remap(tr.outputs[0], 0.0, 1.0, 0.42, 0.78, -1100, 120))
    g.set(p.inputs["Normal"], g.bump(td.outputs[0], 0.22, 0.004, -700, 0))
    return True


def _apply_pbr_scan(g, p, uv, name, base, quality):
    """Wire Poly Haven 2K PBR diffuse + roughness + GL normal map with macro weathering & AO."""
    spec = _SCANS.get(name)
    if not spec:
        return False
    key, metres, boost, strength, bump_str, (r_lo, r_hi) = spec
    diff_im = _load_image(f"{key}_diff_2k.jpg")
    rough_im = _load_image(f"{key}_rough_2k.jpg", non_color=True)
    nor_im = _load_image(f"{key}_nor_gl_2k.jpg", non_color=True)
    if not (diff_im and rough_im and nor_im):
        return False

    coord = g.vec("SCALE", uv, 1.0 / metres, -2100, -1100)
    if key == "grass_ground":
        coord = _lawn_warp(g, uv, coord)

    td = g.node("TexImage", -1700, -820, f"Poly Haven · {key} diff")
    td.image = diff_im
    g.set(td.inputs[0], coord)

    tr = g.node("TexImage", -1700, -1180, f"Poly Haven · {key} rough")
    tr.image = rough_im
    g.set(tr.inputs[0], coord)

    tn = g.node("TexImage", -1700, -1540, f"Poly Haven · {key} nor_gl")
    tn.image = nor_im
    g.set(tn.inputs[0], coord)

    tint = g.vec("SCALE", td.outputs[0], boost, -1340, -780)
    if key == "grass_ground":
        # Rich Chengdu spring-summer lawn hue (not neon plastic green!)
        tint = g.vec("MULTIPLY", tint, (0.64, 1.24, 0.72), -1100, -780)

    colour = g.mix(tuple(base), tint, strength, -820, -680, label="扫描肌理混合")

    # Macro non-repeating breakup so broad lawns, roads, plazas & roofs look photographic
    if key in ("grass_ground", "asphalt_04", "concrete_tiles_02") or name == "pd_plain":
        macro = g.noise(uv, 0.068 if key == "grass_ground" else 0.085, 5.0, -1300, -1950, "宏观干湿色差")
        field = g.remap(macro, 0.24, 0.76, 0.0, 1.0, -1040, -1950)
        if key == "grass_ground":
            tones = g.mix((0.44, 0.62, 0.42, 1.0), (1.36, 1.14, 0.88, 1.0), field, -780, -1950)
        else:
            tones = g.mix((0.64, 0.65, 0.67, 1.0), (1.18, 1.16, 1.12, 1.0), field, -780, -1950)
        colour = g.mix(colour, tones, 0.66, -540, -720, "MULTIPLY")

    # Coursed stone ashlar / brick / tile masonry overlay on brick, roof tiles, and Jiuzhou Lake embankment (sandstone)
    masonry_bump = None
    if name in ("sandstone", "pd_greybrick", "pd_redbrick", "pd_roof_tile", "brick", "darkbrick"):
        is_embank = name == "sandstone"
        is_tile = name == "pd_roof_tile"
        bricks = g.node("TexBrick", -1360, -240, "砌体灰缝")
        g.set(bricks.inputs["Vector"], uv)
        bricks.inputs["Scale"].default_value = 1.0
        bricks.inputs["Brick Width"].default_value = 0.62 if is_embank else (0.34 if is_tile else 0.26)
        bricks.inputs["Row Height"].default_value = 0.28 if is_embank else (0.24 if is_tile else 0.082)
        bricks.inputs["Mortar Size"].default_value = 0.012 if is_embank else 0.006
        bricks.inputs["Mortar Smooth"].default_value = 0.005
        bricks.inputs["Color1"].default_value = (0.76, 0.74, 0.70, 1.0)
        bricks.inputs["Color2"].default_value = (1.0, 0.98, 0.95, 1.0)
        bricks.inputs["Mortar"].default_value = (0.32, 0.30, 0.28, 1.0)
        bricks.offset = 0.5 if not is_tile else 0.0
        colour = g.mix(colour, bricks.outputs["Color"], 0.72, -520, -420, "MULTIPLY")
        masonry_bump = bricks.outputs["Color"]

    # Waterline dampness & mossy weathering on lake embankment (sandstone) & riprap stones
    if name == "sandstone" or name.startswith("pd_riprap_"):
        pos = g.node("NewGeometry", -1650, -2380).outputs["Position"]
        xyz = g.node("SeparateXYZ", -1420, -2380)
        g.set(xyz.inputs[0], pos)
        wet_h = g.remap(xyz.outputs["Z"], -1.42, -0.35, 0.68, 0.0, -1160, -2380, "水际湿痕")
        colour = g.mix(colour, (0.24, 0.28, 0.20, 1.0), wet_h, -320, -720, "MULTIPLY")

    # Ambient Occlusion contact darkening along plinths, window reveals & road curbs
    if quality != "preview":
        ao = g.node("AmbientOcclusion", -740, -2320, "接触遮蔽")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 1.15 if key in ("grass_ground", "asphalt_04", "concrete_tiles_02") else 0.62
        contact = g.remap(ao.outputs["AO"], 0.16, 1.0, 0.48 if key == "grass_ground" else 0.34, 1.0, -480, -2320)
        colour = g.mix(colour, contact, 0.76, -180, -720, "MULTIPLY")

    g.set(p.inputs["Base Color"], colour)
    g.set(p.inputs["Roughness"], g.remap(tr.outputs[0], 0.35, 1.0, r_lo, r_hi, -1160, -1180))

    nmap = g.node("NormalMap", -1160, -1540, "扫描法线")
    nmap.space = "TANGENT"
    g.set(nmap.inputs["Strength"], bump_str)
    g.set(nmap.inputs["Color"], tn.outputs[0])
    out_normal = nmap.outputs["Normal"]
    if masonry_bump is not None:
        out_normal = g.bump(masonry_bump, 0.36, 0.008, -760, -1540, "砖石凹缝法线", normal=out_normal)
    g.set(p.inputs["Normal"], out_normal)
    return True


def _surface(g, p, uv, name, base, quality):
    metal = p.inputs["Metallic"].default_value > 0.24
    turf = name.startswith("ps_turf")
    if turf:
        source = g.vec("MULTIPLY", uv, (2.0, 0.68, 1.0), -1670, 490)
    elif metal:
        source = g.vec("MULTIPLY", uv, (0.38, 5.8, 1.0), -1670, 490)
    else:
        source = g.vec("MULTIPLY", uv, (1.8, 0.38, 1.0), -1670, 490)

    wear = g.noise(source, 0.40 if not metal else 2.5, 3.0, -1440, 550, "色差风化")
    wear = g.remap(wear, 0.22, 0.77, 0.0, 1.0, -1180, 530)
    amount = 0.14 if metal else 0.09
    colour = g.mix(_shade(base, 1.0 - amount), _shade(base, 1.0 + amount * 0.68), wear, -935, 590)
    rough = float(p.inputs["Roughness"].default_value)
    rough = 0.30 if metal and rough > 0.43 else rough
    g.set(p.inputs["Roughness"], g.remap(wear, 0.0, 1.0, max(0.08, rough - 0.09), min(0.95, rough + 0.10), -640, -500))

    if quality != "preview":
        grain = g.noise(source, 42.0, 2.3, -1030, -30, "表面微粒")
        freckles = g.remap(grain, 0.28, 0.73, 0.94, 1.06, -830, -40)
        colour = g.mix(colour, freckles, 1.0, -425, 600, "MULTIPLY")
        if quality == "final":
            g.set(p.inputs["Normal"], g.bump(grain, 0.18, 0.005 if turf else 0.0012, -365, 20))
    g.set(p.inputs["Base Color"], colour)


_BASE_SHADES = {
    "grass", "water", "stone", "asphalt", "concrete", "plaster", "paving", "tile",
    "soil", "brick", "darkbrick", "silver", "steel", "frame", "gold", "wood",
    "kerb", "sandstone", "slate", "roadpaint", "yellowline", "sign",
}


def apply(scene, quality="final", hour=10.1):
    """Apply Chengdu Pidu daylight, Poly Haven CC0 sky & 2K PBR scans, and procedural shading."""
    if quality not in ("preview", "movie", "final"):
        raise ValueError("quality must be preview, movie or final")
    _daylight(scene, hour, quality)
    for m in bpy.data.materials:
        name = m.name
        eligible = name in _BASE_SHADES or name.startswith(("glass", "pd_", "ps_"))
        if not eligible or not m.node_tree:
            continue
        if name == "pd_lib_glass":
            _clear_architectural_glass(m, tint=(0.58, 0.76, 0.80, 1.0), refl=(0.28, 0.44, 0.52, 1.0), min_refl=0.32)
            continue
        if name == "pd_clear_glass":
            _clear_architectural_glass(m, tint=(0.80, 0.91, 0.93, 1.0), refl=(0.34, 0.48, 0.54, 1.0), min_refl=0.18)
            continue
        if name == "pd_changhong_glass":
            _clear_architectural_glass(m, tint=(0.50, 0.74, 0.80, 1.0), refl=(0.22, 0.48, 0.56, 1.0), min_refl=0.30)
            continue
        if name == "pd_teal_glass":
            _clear_architectural_glass(m, tint=(0.36, 0.62, 0.72, 1.0), refl=(0.14, 0.42, 0.54, 1.0), min_refl=0.44)
            continue
        if name == "ps_dome_skylight":
            _dome_skylight(m)
            continue
        tree = m.node_tree
        p = next((x for x in tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not p:
            continue
        for n in list(tree.nodes):
            if n.name.startswith(PREFIX):
                tree.nodes.remove(n)
        if p.inputs["Base Color"].is_linked:
            continue
        g = _Graph(tree)
        uv = g.node("TexCoord", -2400, 300, "米制 UV").outputs["UV"]
        if name in ("water", "pd_canal"):
            _water(g, p, uv, quality, turquoise=False)
        elif name in ("pd_canal_tile", "ps_pool_water"):
            _water(g, p, uv, quality, turquoise=True, narrow=name=="pd_canal_tile")
        elif name.startswith("glass") or name in ("pd_glass", "pd_glass_dark", "pd_city_win", "pd_changhong_glass", "pd_silver_glass"):
            _glass(g, p, uv)
        elif name in ("wood", "pd_wood", "pd_wood_dark") and _apply_wood_scan(g, p, uv, m.diffuse_color):
            pass
        elif name in _SCANS and _apply_pbr_scan(g, p, uv, name, m.diffuse_color, quality):
            pass
        else:
            _surface(g, p, uv, name, m.diffuse_color, quality)
    if quality != 'preview':
        from photography import optics
        optics(scene)
    scene["Pidu daylight hour CST"] = hour
    scene["Pidu look profile"] = quality
