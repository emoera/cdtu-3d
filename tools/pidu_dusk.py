"""CDTU Pidu Campus • Blue-Hour / Dusk Architectural Lighting Pipeline for Blender 5.2 LTS.

Opens outputs/pidu/CDTU-Pidu.blend in memory (never overwrites the input .blend), switches
the sky to serene Chengdu Plain blue-hour twilight, activates warm architectural facade &
interior lighting across all 10 floors of the Library, Main Gate magnolia streetlamps,
twin fountain canals, Changhong Hall, Dongsi Canteen, Chen Yi Memorial heritage lanterns &
Jiu Zhou Lake reflections, and renders showcase blue-hour stills.

Usage:
  blender --background --factory-startup --python-exit-code 1 --python tools/pidu_dusk.py -- \
    --blend outputs/pidu/CDTU-Pidu.blend --out-dir outputs/pidu/dusk --width 1280 --samples 12
"""

import json
import sys
from argparse import ArgumentParser
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SITE_PATH = ROOT / "data" / "pidu" / "site.json"

AMBER = (1.0, 0.56, 0.18)
GOLD = (1.0, 0.74, 0.34)
WARM = (1.0, 0.78, 0.48)
SOFT_WHITE = (1.0, 0.90, 0.76)
TEAL_GLOW = (0.18, 0.88, 0.86)
MOON_COOL = (0.58, 0.76, 1.0)

SHOTS = (
    (271, "Pidu-Dusk-0271_Gate.png"),
    (631, "Pidu-Dusk-0631_Library.png"),
    (811, "Pidu-Dusk-0811_MemorialLake.png"),
)


def parse_args():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=Path("outputs/pidu/CDTU-Pidu.blend"))
    parser.add_argument("--out-dir", type=Path, default=Path("outputs/pidu/dusk"))
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--threads", type=int, default=0)
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    def resolve(p):
        return p.resolve() if p.is_absolute() else (ROOT / p).resolve()

    args.blend = resolve(args.blend)
    args.out_dir = resolve(args.out_dir)
    if not args.blend.is_file():
        parser.error(f"Missing Pidu blend at {args.blend}")
    return args


def _pose_pt(pose, lx, ly, lz):
    px, py, rot_deg = pose
    r = radians(rot_deg)
    c, s = cos(r), sin(r)
    return Vector((px + lx * c - ly * s, py + lx * s + ly * c, lz))


def _axis_pt(origin, yaw_deg, u, v, z):
    r = radians(yaw_deg)
    c, s = cos(r), sin(r)
    return Vector((origin[0] + u * c - v * s, origin[1] + u * s + v * c, z))


def _set_emission(mat, colour, strength):
    if not mat or not mat.node_tree:
        return
    p = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not p:
        return
    if colour is not None:
        for link in list(p.inputs["Emission Color"].links):
            mat.node_tree.links.remove(link)
        p.inputs["Emission Color"].default_value = (*colour, 1.0)
    for link in list(p.inputs["Emission Strength"].links):
        mat.node_tree.links.remove(link)
    p.inputs["Emission Strength"].default_value = strength
    if hasattr(mat.cycles, "emission_sampling"):
        mat.cycles.emission_sampling = "NONE"


def _make_emissive_mat(name, colour, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*colour, 1.0)
    p.inputs["Roughness"].default_value = 0.22
    _set_emission(m, colour, strength)
    return m


def _procedural_window_glow(mat, scale=0.14, warm_col=WARM, strength=2.6, threshold=0.46):
    """Give secondary/skyline glazed facades varied warm/cool twilight room glows."""
    if not mat or not mat.node_tree:
        return
    nt = mat.node_tree
    p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not p:
        return
    for k in ("Emission Color", "Emission Strength"):
        for link in list(p.inputs[k].links):
            nt.links.remove(link)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, -420)
    # Quantize position into ~3.5 m room cells so individual rooms light on/off cleanly
    snap = nt.nodes.new("ShaderNodeVectorMath")
    snap.operation = "SNAP"
    snap.location = (-720, -420)
    snap.inputs[1].default_value = (4.2, 4.2, 3.4)
    nt.links.new(geom.outputs["Position"], snap.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, -420)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 0.0
    nt.links.new(snap.outputs[0], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, -420)
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = threshold
    ramp.color_ramp.elements[1].color = (*warm_col, 1.0)
    e2 = ramp.color_ramp.elements.new(min(0.92, threshold + 0.28))
    e2.color = (*SOFT_WHITE, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = strength
    if hasattr(mat.cycles, "emission_sampling"):
        mat.cycles.emission_sampling = "NONE"


def _add_area(col, name, pos, target, energy, sx, sy=None, colour=WARM):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = sx
    data.size_y = sy or sx
    data.energy = energy
    data.color = colour
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = Vector(pos)
    obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return obj


def _add_point(col, name, pos, energy, radius=0.35, colour=WARM):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.shadow_soft_size = radius
    data.color = colour
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = Vector(pos)
    return obj


def _add_lantern(col, name, pos, mat_glow, energy=140.0, radius=0.20):
    """Sculpted glowing Sichuan heritage lantern orb + warm Cycles point emitter."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=radius, location=pos)
    orb = bpy.context.active_object
    orb.name = name + "_orb"
    orb.scale = (1.0, 1.0, 1.28)
    orb.data.materials.append(mat_glow)
    for c in list(orb.users_collection):
        c.objects.unlink(orb)
    col.objects.link(orb)
    _add_point(col, name + "_pt", pos, energy=energy, radius=0.28, colour=AMBER)


def setup_blue_hour_world(scene):
    """Configure serene Chengdu Plain blue-hour twilight sky & soft moonlight rim."""
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True

    w = bpy.data.worlds.new("郫都 · 蓝调暮色")
    w.use_nodes = True
    scene.world = w
    nt = w.node_tree
    nt.nodes.clear()

    tex = nt.nodes.new("ShaderNodeTexCoord")
    tex.location = (-780, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-560, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 0)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.015, 0.045, 0.145, 1.0)
    cr.elements[1].position = 0.07
    cr.elements[1].color = (0.042, 0.112, 0.310, 1.0)
    for zpos, rgba in (
        (0.18, (0.016, 0.068, 0.235, 1.0)),
        (0.42, (0.004, 0.022, 0.095, 1.0)),
        (1.00, (0.001, 0.006, 0.024, 1.0)),
    ):
        cr.elements.new(zpos).color = rgba

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (60, 0)
    bg.inputs["Strength"].default_value = 1.45
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (300, 0)
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])

    # Gentle cool twilight fill sun so silhouettes, stone pilasters & foliage retain crisp depth
    sun_d = bpy.data.lights.new("蓝调微光", "SUN")
    sun_d.energy = 0.42
    sun_d.color = MOON_COOL
    sun_d.angle = radians(6.5)
    sun_o = bpy.data.objects.new("蓝调微光", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (radians(68.0), radians(12.0), radians(-38.0))

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except (TypeError, ValueError):
        pass
    scene.view_settings.exposure = 0.45


def tune_emissive_materials():
    """Amplify all interior lamps, streetlamps, bollards, and skyline windows for dusk."""
    boosts = {
        "light": (GOLD, 16.0),
        "pdi_lamp_warm": (AMBER, 38.0),
        "pdi_cove_warm": (WARM, 20.0),
        "pdi_led_white": (SOFT_WHITE, 14.0),
        "pdi_menu_glow": (SOFT_WHITE, 14.0),
        "pdi_spot_beam": (WARM, 36.0),
        "pdi_stage_led": ((0.22, 0.56, 1.0), 8.0),
        "pdi_smart_screen": ((0.76, 0.90, 1.0), 5.0),
        "pdi_exit_green": ((0.18, 1.0, 0.48), 8.0),
        "pdi_dome_uplight": (SOFT_WHITE, 26.0),
    }
    for name, (col, strength) in boosts.items():
        if name in bpy.data.materials:
            _set_emission(bpy.data.materials[name], col, strength)

    # Subtle lived-in window glows on secondary campus wings & surrounding Pidu urban skyline
    for name, scale, strength, thresh in (
        ("pd_city_win", 0.16, 2.2, 0.56),
        ("pd_glass", 0.22, 1.8, 0.50),
        ("pd_glass_dark", 0.22, 1.6, 0.52),
    ):
        if name in bpy.data.materials:
            _procedural_window_glow(bpy.data.materials[name], scale=scale, strength=strength, threshold=thresh)


def add_pidu_architectural_lights(scene, site):
    """Place precision blue-hour architectural washes, magnolia lamps, canal uplights & lanterns."""
    col = bpy.data.collections.new("11 · 蓝调夜景灯光")
    scene.collection.children.link(col)
    lantern_mat = _make_emissive_mat("夜景 · 川西暖灯笼", AMBER, 24.0)

    by_id = {str(b["id"]): b for b in site.get("buildings", ())}
    origin = site["origin"]
    yaw = site["yaw"]
    ax = site.get("axis", {})

    # 1. LIBRARY (515578724): Tower clock & pediment uplight, 7-pilaster wash, portico & 1F-10F warm interior!
    lib = next((b for b in site["buildings"] if b["kind"] == "library"), None)
    if lib:
        lp = lib["pose"]
        # Champagne-gold circular tower clock & white arched pediment hero uplight
        _add_area(col, "图书馆 · 钟楼山花洗光", _pose_pt(lp, 0.0, -24.5, 36.2), _pose_pt(lp, 0.0, -15.8, 42.2), 18000, 8.0, 2.2, GOLD)
        # Warm golden architectural wash grazing the 7 Neoclassical pilasters & Mansard crown
        _add_area(col, "图书馆 · 正立面壁柱洗光", _pose_pt(lp, 0.0, -34.0, 14.0), _pose_pt(lp, 0.0, -22.0, 26.0), 42000, 32.0, 8.0, WARM)
        # Warm ochre sandstone triumphal portico & 「圖 書 館」 plaque graze
        _add_area(col, "图书馆 · 砂岩门廊洗光", _pose_pt(lp, 0.0, -31.5, 3.8), _pose_pt(lp, 0.0, -25.0, 9.8), 16000, 18.0, 2.6, GOLD)
        # Warm 3000K interior bounce across 1F–3F sunlit atrium & 4F–9F upper reading galleries + 10F attic
        for z_fl, energy in ((5.5, 32000), (16.5, 22000), (24.0, 22000), (31.0, 20000), (36.5, 16000)):
            for ux in (-11.0, 0.0, 11.0):
                _add_point(col, f"图书馆室内_{int(z_fl)}_{int(ux)}", _pose_pt(lp, ux, -15.5, z_fl), energy=energy, radius=2.6, colour=WARM)
        # Rear apse warm lakeside glow
        _add_point(col, "图书馆后厅暖光", _pose_pt(lp, 0.0, 22.0, 12.0), energy=26000, radius=3.5, colour=WARM)

    # 2. MAIN GATE (G): Charcoal 「成都工業學院」 wall uplights, 4 blue-Mansard pavilions & 6 magnolia streetlamps!
    gate = by_id.get("G")
    if gate:
        gp = gate["pose"]
        _add_area(col, "校门 · 校名墙洗光", _pose_pt(gp, 0.0, -5.8, 0.55), _pose_pt(gp, 0.0, -2.1, 2.45), 9500, 11.0, 1.0, GOLD)
        for sx in (-1, 1):
            _add_area(col, f"校门 · 内亭洗光_{sx}", _pose_pt(gp, sx * 15.2, -5.8, 1.2), _pose_pt(gp, sx * 15.2, -1.8, 5.2), 7500, 5.8, 1.8, WARM)
            _add_area(col, f"校门 · 外亭洗光_{sx}", _pose_pt(gp, sx * 26.0, -5.0, 1.0), _pose_pt(gp, sx * 26.0, -1.2, 4.0), 5500, 5.2, 1.5, WARM)
        # Warm golden point lights inside all 6 Zhongxin Ave 5-head magnolia (玉兰灯) streetlamps
        for mx in (-32.0, -19.5, -9.2, 9.2, 19.5, 32.0):
            _add_point(col, f"玉兰灯_{int(mx)}", _pose_pt(gp, mx, -6.2, 7.6), energy=4800, radius=0.65, colour=GOLD)

    # 3. CHEN YI MONUMENT (E) & CENTRAL AXIS TWIN FOUNTAIN CANALS (teal/warm underwater uplights + promenade!)
    emb = by_id.get("E")
    if emb:
        ep = emb["pose"]
        _add_area(col, "主轴景墙 · 暖光洗墙", _pose_pt(ep, -1.0, -5.5, 0.9), _pose_pt(ep, -1.0, 0.8, 2.6), 9000, 9.0, 1.4, GOLD)

    canal_y0 = ax.get("canal_start", -174.0)
    canal_y1 = ax.get("canal_end", -70.0)
    turn_y = ax.get("turnaround_y", -202.0)
    # Warm spotlight on 「弘毅」 granite boulder inside oval turnaround island
    _add_point(col, "弘毅景石暖光", _axis_pt(origin, yaw, 0.0, turn_y - 2.6, 1.4), energy=2600, radius=0.45, colour=GOLD)
    # Twin turquoise fountain canals underwater teal + warm alternating uplights & L-turn wings
    n_c = 6
    for k in range(n_c):
        vy = canal_y0 + 6.0 + (canal_y1 - canal_y0 - 12.0) * k / max(1, n_c - 1)
        col_c = TEAL_GLOW if k % 2 == 0 else WARM
        for s in (-1, 1):
            _add_point(col, f"喷泉渠灯_{s}_{k}", _axis_pt(origin, yaw, s * 5.55, vy, 0.85), energy=2200, radius=0.55, colour=col_c)
    for s in (-1, 1):
        _add_point(col, f"喷泉拐角灯_{s}", _axis_pt(origin, yaw, s * 11.5, canal_y0 + 0.95, 0.85), energy=2200, radius=0.55, colour=TEAL_GLOW)

    # 4. CHEN YI MEMORIAL PARK (M) & JIU ZHOU LAKE: Hanging Sichuan warm heritage lanterns + bridge reflections!
    mem = by_id.get("M")
    if mem:
        mp = mem["pose"]
        main_w = 36.0 * 0.78
        main_cx = 36.0 * 0.5 - main_w * 0.5 - 0.6
        main_cy = -28.0 * 0.5 + 9.2 * 0.5 + 0.8
        # 5 glowing Sichuan heritage lanterns hanging under 2F veranda eaves facing Jiuzhou Lake (+Y)
        for lx in (-10.0, -5.0, 0.0, 5.0, 10.0):
            _add_lantern(col, f"纪念园二层灯笼_{int(lx)}", _pose_pt(mp, main_cx + lx, main_cy + 4.35, 6.75), lantern_mat, energy=1600)
        # Twin glowing heritage lanterns flanking the North Baroque-Sichuan Gatehouse portal (「陳毅紀念園」)
        gate_cx = main_cx + 1.5
        gate_cy = 28.0 * 0.5 - 1.4
        for sgn in (-1, 1):
            _add_lantern(col, f"纪念园门楼灯笼_{sgn}", _pose_pt(mp, gate_cx + sgn * 2.55, gate_cy + 1.05, 3.85), lantern_mat, energy=1900)
        _add_area(col, "纪念园 · 门楼洗光", _pose_pt(mp, gate_cx, gate_cy + 5.8, 1.4), _pose_pt(mp, gate_cx, gate_cy + 0.8, 5.2), 7500, 7.2, 2.0, GOLD)
        # Warm interior glow spilling out through the semicircular arched windows & ajar walnut doors
        _add_point(col, "纪念园展厅暖光", _pose_pt(mp, main_cx, main_cy, 3.4), energy=14000, radius=1.8, colour=AMBER)

    # Huxin Pavilion & Yudai Bridge warm twilight lake reflections
    pav = site.get("lake_features", {}).get("pavilion")
    if pav:
        _add_lantern(col, "湖心亭挂灯", (pav[0], pav[1], 3.35), lantern_mat, energy=2600, radius=0.26)
    if site.get("bridges"):
        br0 = site["bridges"][0]
        if len(br0) >= 2:
            mid = br0[len(br0) // 2]
            _add_point(col, "玉带桥暖光", (mid[0], mid[1], 3.2), energy=5200, radius=1.5, colour=GOLD)

    # 5. CHANGHONG HALL (770603785), DONGSI CANTEEN (770603817) & DEWU BUILDING (770603783)
    ch = by_id.get("770603785")
    if ch:
        cp = ch["pose"]
        _add_area(col, "长虹会堂 · 正门洗光", _pose_pt(cp, 0.0, -58.0, 5.7), _pose_pt(cp, 0.0, -48.5, 11.12), 19200, 22.0, 4.0, GOLD)
        for ux in (-9.0, 0.0, 9.0):
            _add_point(col, f"长虹前厅暖光_{int(ux)}", _pose_pt(cp, ux, -44.5, 9.2), energy=16000, radius=2.4, colour=WARM)

    cant = by_id.get("770603817")
    if cant:
        ctp = cant["pose"]
        for ux in (-24.0, 0.0, 24.0):
            _add_point(col, f"东肆餐厅暖光_{int(ux)}", _pose_pt(ctp, ux, -12.0, 4.5), energy=18000, radius=2.8, colour=WARM)

    for idx_d, dw in enumerate(b for b in site["buildings"] if b["kind"] == "dewu"):
        dp = dw["pose"]
        _add_point(col, f"德五楼暖光_{idx_d}", _pose_pt(dp, 0.0, 0.0, 10.5), energy=18000, radius=3.5, colour=WARM)


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend))
    scene = bpy.context.scene
    site = json.loads(SITE_PATH.read_text(encoding="utf-8"))

    setup_blue_hour_world(scene)
    tune_emissive_materials()
    add_pidu_architectural_lights(scene, site)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 24
    if args.threads > 0:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = args.threads
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    scene.render.resolution_x = args.width
    scene.render.resolution_y = int(round(args.width * 9 / 16))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for frame, filename in SHOTS:
        scene.frame_set(frame)
        out_path = (args.out_dir / filename).resolve()
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"PIDU_DUSK_SAVED {out_path}")


if __name__ == "__main__":
    main()
