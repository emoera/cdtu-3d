"""Build and verify a standalone Y52a reference bench. No site placement."""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import campuskit  # noqa: E402
import yibin_auto_bench as bench  # noqa: E402


def features(mesh, finish):
    """Return connected islands of the supplied finish in the editable base mesh."""
    indices = {f.index for f in mesh.polygons if mesh.materials[f.material_index].name == "y52_" + finish}
    groups = {}
    for i in indices:
        face = mesh.polygons[i]
        merged = set(face.vertices)
        for v in face.vertices:
            merged.update(groups.get(v, ()))
        for v in merged:
            groups[v] = merged
    return [g for i, g in groups.items() if i == min(g)]


def check_controls(root):
    def parts(prefix):
        return [o.data for o in root.children if o.name.startswith(prefix + " · ")]

    plugs = parts("13")
    assert len(plugs) == 2
    assert all(len(features(m, "brass")) == 35 for m in plugs)
    assert len(features(parts("12")[0], "insulator")) == 3
    assert len(features(parts("11")[0], "fuse")) == 12
    assert len(features(parts("11")[0], "charcoal")) == 5
    assert len(features(parts("18")[0], "chalk")) == 16
    assert len(parts("20")) == 3
    assert len(features(parts("19")[0], "tyre")) == 5
    screen = parts("08")[0]
    (face,) = features(screen, "screen")
    pixels = [screen.vertices[i].co for i in face]
    width, height = [1000 * (max(p[i] for p in pixels) - min(p[i] for p in pixels)) for i in (0, 2)]
    assert abs(width / height - 16 / 9) < 0.0001
    assert abs((width**2 + height**2) ** 0.5 - 21.5 * 25.4) < 0.01
    rim = parts("16")[0]
    diameter = 2000 * max(v.co.x for v in rim.vertices)
    assert diameter >= 11 * 25.4
    print("Y52a display", round(width, 3), round(height, 3), "rim", round(diameter, 3), "mm")


def inspect(root):
    """Measure evaluated surfaces, including beveled edges, in the asset frame."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bounds = []
    faces = 0
    ground = []
    for obj in root.children:
        if obj.type == "MESH":
            assert not obj.data.validate(), obj.name
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            assert all(e.is_manifold and e.is_contiguous for e in mesh.edges), obj.name
            assert all(f.calc_area() > 1.0e-12 for f in mesh.faces), obj.name
            mesh.free()
        o = obj.evaluated_get(dg)
        data = o.to_mesh()
        points = [o.matrix_world @ v.co for v in data.vertices]
        assert points and min(p.z for p in points) >= -1.0e-6
        if any(abs(p.z) < 1.0e-6 for p in points):
            ground.append(obj.name[:2])
        bounds.extend(points)
        faces += len(data.loop_triangles)
        o.to_mesh_clear()
    lo = [min(p[i] for p in bounds) * 1000 for i in range(3)]
    hi = [max(p[i] for p in bounds) * 1000 for i in range(3)]
    size = tuple(round(y - x, 3) for x, y in zip(lo, hi))
    assert all(abs(s - v) < 0.05 for s, v in zip(size, bench.SIZE)), size
    assert sorted(ground) == ["01", "19"]
    check_controls(root)
    assert all(v <= maxv for v, maxv in zip(bench.SCREEN, (538, 56, 332)))
    print("Y52a", len(root.children), "parts", faces, "triangles", size, "mm", flush=True)


def studio(sc, width, samples):
    """Neutral photographic sweep. Keep it separate from the asset."""
    col = bpy.data.collections.new("00 · 摄影棚与相机")
    sc.collection.children.link(col)
    wall = campuskit.Kit("无缝背景", col, uv=False)
    wall.define("studio", "#919597", 0.68)
    profile = [(-9, 0)]
    for i in range(25):
        a = i * pi / 48
        profile.append((2.3 + 1.35 * sin(a), 1.35 - 1.35 * cos(a)))
    profile.append((3.65, 9))
    points = [(x, y, z) for y, z in profile for x in (-10, 10)]
    wall.mesh(points, [(i, i + 1, i + 3, i + 2) for i in range(0, len(points) - 2, 2)], "studio")
    back = wall.flush()
    for f in back.data.polygons:
        f.use_smooth = True

    def aim(o, eye, target):
        o.location = eye
        o.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(o)

    sc.world = bpy.data.worlds.new("柔光棚")
    sc.world.color = (0.28, 0.31, 0.35)
    for name, pos, w, h, energy, colour in (
        ("主光", (-2.0, -1.7, 3.3), 2.1, 1.95, 215, (1, 0.94, 0.865)),
        ("补光", (2.45, -1.35, 1.65), 1.35, 2.15, 92, (0.825, 0.90, 1.0)),
        ("轮廓", (1.05, 1.55, 2.65), 1.6, 1.2, 198, (0.925, 0.968, 1)),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.shape = "RECTANGLE"
        light.size = w
        light.size_y = h
        light.energy = energy
        light.color = colour
        aim(bpy.data.objects.new(name, light), pos, (0, 0, 0.66))
    for name, eye, target, lens in (
        ("bench", (1.38, -3.05, 1.922), (0, 0, 0.63), 59),
        ("detail", (-0.935, -1.70, 1.38), (-0.03, -0.08, 0.931), 64),
        ("pedals", (0.01, -1.38, 0.435), (-0.273, 0.07, 0.129), 65),
        ("rear", (-1.89, 2.91, 1.635), (0, 0, 0.633), 57),
    ):
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        cam.clip_start = 0.02
        aim(bpy.data.objects.new(name, cam), eye, target)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 6
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    sc.render.resolution_x = width
    sc.render.resolution_y = round(0.8 * width)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.29
    sc.camera = bpy.data.objects["bench"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.overlay.show_overlays = False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "build" / "auto-bench")
    p.add_argument("--width", type=int, default=1600)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--glb", action="store_true")
    p.add_argument("--save", action="store_true")
    p.add_argument("--render", nargs="+", choices=("bench", "detail", "rear", "pedals"))
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "Y52a · 台架尺寸研究"
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"
    sc["attribution"] = "CDTU Yibin · Y52a · inferred cabinet study only"
    group = bpy.data.collections.new("Y52a · 线控综合实训台")
    sc.collection.children.link(group)
    root = bench.build(group)
    inspect(root)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.glb:
        import web_export

        web_export.export(out / "CDTU-Yibin-Y52a.glb")
    if args.save or args.render:
        bench.finishes()
        studio(sc, args.width, args.samples)
    if args.save:
        for font in bpy.data.fonts:
            if font.filepath and font.filepath != "<builtin>" and not font.packed_file:
                font.pack()
        sc.render.filepath = "//bench.png"
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "CDTU-Yibin-Y52a.blend"), compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(out / "CDTU-Yibin-Y52a.blend"))
        sc = bpy.context.scene
        inspect(next(o for o in sc.objects if "procurement" in o))
        assert all(o.data.font.packed_file for o in sc.objects if o.type == "FONT")
    for name in args.render or []:
        sc.camera = bpy.data.objects[name]
        sc.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
