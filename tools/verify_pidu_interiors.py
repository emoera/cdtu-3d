"""Verify all 7 Pidu building interior modules across LOD 0/1/2 and render 6 Cycles audit stills.

Usage:
    blender -b --factory-startup -t 0 --python-exit-code 1 -P tools/verify_pidu_interiors.py
    blender -b --factory-startup -t 0 --python-exit-code 1 -P tools/verify_pidu_interiors.py -- --skip-render
"""

import argparse
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import campuskit as kit
import pidu_interiors as pi_mod
import pidu_sports

OUT_DIR = ROOT / "outputs" / "pidu" / "audit_interiors"


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    kit.base_palette()
    return sc


def _mesh_stats(obj):
    """Validate mesh integrity, check NaN/Inf, verify pdi_* materials, return triangle count & bbox."""
    mesh = obj.data
    had_errors = mesh.validate(verbose=False)
    assert not had_errors, f"{obj.name}: mesh.validate() reported geometry errors!"
    assert len(mesh.vertices) > 0 and len(mesh.polygons) > 0, f"{obj.name}: empty mesh!"

    xs, ys, zs = [], [], []
    for v in mesh.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        assert math.isfinite(x) and math.isfinite(y) and math.isfinite(z), f"{obj.name}: non-finite vertex {v.co}"
        xs.append(x)
        ys.append(y)
        zs.append(z)

    for mat in mesh.materials:
        assert mat is not None and mat.name.startswith("pdi_"), (
            f"{obj.name}: non-pdi_* material found: {mat.name if mat else None}"
        )

    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    assert tris > 0, f"{obj.name}: zero triangles!"
    bbox = ((min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
    return tris, bbox


def _run_lod_matrix():
    """Verify all 7 entry points (+ classroom/lab kinds & _Frame compat) across LOD 0, 1, 2."""
    cases = [
        ("library", lambda b: pi_mod.build_library_interior(b, 62.0, 44.0, 46.0, 11), (62.0, 44.0, 46.0)),
        ("changhong", lambda b: pi_mod.build_changhong_interior(b, 96.0, 38.0, 17.5, 3), (96.0, 38.0, 17.5)),
        ("canteen", lambda b: pi_mod.build_canteen_interior(b, 80.0, 46.0, 14.2, 3), (80.0, 46.0, 14.2)),
        ("memorial", lambda b: pi_mod.build_memorial_interior(b, 36.0, 28.0, 8.8), (36.0, 28.0, 11.0)),
        ("class_dewu", lambda b: pi_mod.build_classroom_lab_interior(b, "dewu", 60.0, 29.0, 20.6, 5, seed=11), (60.0, 29.0, 20.6)),
        ("class_teaching", lambda b: pi_mod.build_classroom_lab_interior(b, "teaching", 76.0, 21.0, 21.0, 5, seed=12), (76.0, 21.0, 21.0)),
        ("class_curved", lambda b: pi_mod.build_classroom_lab_interior(b, "curved_teaching", 62.0, 34.0, 20.6, 5, seed=13), (62.0, 34.0, 20.6)),
        ("lab_jiagong", lambda b: pi_mod.build_classroom_lab_interior(b, "jiagong", 86.0, 30.0, 22.0, 5, seed=14), (86.0, 30.0, 22.0)),
        ("lab_training", lambda b: pi_mod.build_classroom_lab_interior(b, "training", 135.0, 49.0, 16.5, 3, seed=15), (135.0, 49.0, 16.5)),
        ("lab_tiangong", lambda b: pi_mod.build_classroom_lab_interior(b, "lab", 154.0, 22.0, 17.6, 4, seed=16), (154.0, 22.0, 17.6)),
        ("airdome", lambda b: pi_mod.build_airdome_interior(b, 72.0, 38.0, 11.6), (72.0, 38.0, 11.6)),
        ("airdome_frame", lambda b: pi_mod.build_airdome_interior(pidu_sports._Frame(b, 0.0, 0.0, 0.0, 0.0), 72.0, 38.0, 11.6), (72.0, 38.0, 11.6)),
        ("dorm", lambda b: pi_mod.build_dorm_room_interior(b, 54.0, 17.5, 20.4, 6, seed=101), (54.0, 17.5, 20.4)),
    ]

    summary = {}
    for label, fn, (bw, bd, bh) in cases:
        counts = []
        for lod in (0, 1, 2):
            _clear_scene()
            k = kit.Kit(f"pdi_{label}_L{lod}", lod=lod, uv=(lod < 2))
            fn(k)
            obj = k.flush()
            assert obj is not None, f"{label} LOD {lod}: flush() returned None!"
            tris, bbox = _mesh_stats(obj)
            # Envelope containment check (prevents wall poke-through / z-fighting)
            (x0, x1), (y0, y1), (z0, z1) = bbox
            assert x0 >= -bw * 0.5 - 0.05 and x1 <= bw * 0.5 + 0.05, f"{label} LOD {lod} X out of bounds: {(x0, x1)} vs +/-{bw*0.5}"
            assert y0 >= -bd * 0.5 - 0.05 and y1 <= bd * 0.5 + 0.05, f"{label} LOD {lod} Y out of bounds: {(y0, y1)} vs +/-{bd*0.5}"
            assert z0 >= -0.05 and z1 <= bh + 0.05, f"{label} LOD {lod} Z out of bounds: {(z0, z1)} vs [0, {bh}]"
            counts.append(tris)
        assert counts[0] > counts[1] > counts[2] > 0, (
            f"{label}: expected strict LOD0 > LOD1 > LOD2 > 0, got {counts}"
        )
        summary[label] = counts
        print(f"PASS | {label:16s} | LOD0={counts[0]:7d} > LOD1={counts[1]:6d} > LOD2={counts[2]:6d} tris", flush=True)
    return summary


def _configure_cycles(sc, width=1280, height=720, samples=36):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except (TypeError, ValueError):
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except (TypeError, ValueError):
        pass
    sc.view_settings.exposure = 0.0


def _set_world(sc, color=(0.55, 0.68, 0.85, 1.0), strength=0.6):
    world = bpy.data.worlds.new("AuditWorld")
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = color
        bg.inputs["Strength"].default_value = strength
    sc.world = world


def _add_camera(sc, loc, target, lens=24.0):
    cam_data = bpy.data.cameras.new("AuditCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("AuditCam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    return cam


def _add_area_light(sc, name, loc, target, size_x, size_y, energy, color=(1.0, 0.96, 0.90)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo


def _add_sun(sc, direction, energy=4.5, color=(1.0, 0.93, 0.82)):
    ld = bpy.data.lights.new("Sun", type="SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(1.5)
    lo = bpy.data.objects.new("Sun", ld)
    sc.collection.objects.link(lo)
    lo.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return lo


def _render_stills(width=1280, height=720, samples=36, only=""):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    renders = [
        {
            "file": "01_library_atrium.png",
            "build": lambda b: pi_mod.build_library_interior(b, 62.0, 44.0, 46.0, 11),
            # Inside the 3-story sunlit atrium void looking across desk, grand stairs, 2F-3F balconies & skylight
            "cam": ((-10.2, -9.2, 3.8), (1.8, 5.5, 6.8), 18.0),
            "world": ((0.68, 0.80, 0.96, 1.0), 0.75),
            "sun": ((0.38, 0.42, -0.82), 3.6, (1.0, 0.93, 0.82)),
            "lights": [
                ((0.0, 0.0, 11.75), (0.0, 0.0, 1.2), 22.0, 14.0, 4200.0, (1.0, 0.96, 0.90)),
                ((-18.0, 0.0, 4.2), (-18.0, 0.0, 1.2), 6.0, 22.0, 900.0, (1.0, 0.90, 0.76)),
                ((18.0, 0.0, 4.2), (18.0, 0.0, 1.2), 6.0, 22.0, 900.0, (1.0, 0.90, 0.76)),
            ],
            "exposure": -0.25,
        },
        {
            "file": "02_changhong_auditorium.png",
            "build": lambda b: pi_mod.build_changhong_interior(b, 96.0, 38.0, 17.5, 3),
            "cam": ((-11.5, -10.2, 6.4), (1.5, 11.5, 4.4), 21.0),
            "world": ((0.06, 0.06, 0.08, 1.0), 0.10),
            "sun": None,
            "lights": [
                ((0.0, 4.0, 10.6), (0.0, 11.5, 3.0), 14.0, 3.0, 4600.0, (1.0, 0.92, 0.80)),
                ((0.0, 10.0, 9.6), (0.0, 11.5, 2.2), 16.0, 4.0, 3800.0, (1.0, 0.95, 0.86)),
                ((0.0, -3.5, 10.8), (0.0, -3.5, 2.0), 28.0, 12.0, 2200.0, (1.0, 0.86, 0.74)),
            ],
            "exposure": -0.10,
        },
        {
            "file": "03_dongsi_canteen.png",
            "build": lambda b: pi_mod.build_canteen_interior(b, 80.0, 46.0, 14.2, 3),
            # Unobstructed diagonal vista showing colorful chairs/tables, central stair, columns & serving hatches
            "cam": ((-12.8, -5.8, 2.65), (5.5, 14.5, 2.05), 21.0),
            "world": ((0.76, 0.84, 0.92, 1.0), 0.45),
            "sun": None,
            "lights": [
                ((0.0, -4.0, 4.1), (0.0, -4.0, 0.5), 42.0, 18.0, 3600.0, (0.98, 0.99, 1.0)),
                ((0.0, 14.0, 4.0), (0.0, 18.0, 1.2), 46.0, 6.0, 2800.0, (1.0, 0.95, 0.86)),
                ((0.0, -2.0, 8.6), (0.0, -2.0, 2.0), 10.0, 8.0, 1600.0, (1.0, 0.97, 0.92)),
            ],
            "exposure": -0.35,
        },
        {
            "file": "04_chenyi_exhibition.png",
            "build": lambda b: pi_mod.build_memorial_interior(b, 36.0, 28.0, 8.8),
            # Main Hall center is at (cx=3.36, cy=-8.60)
            "cam": ((-4.8, -5.8, 2.45), (3.8, -9.8, 2.45), 22.0),
            "world": ((0.18, 0.22, 0.28, 1.0), 0.15),
            "sun": None,
            "lights": [
                ((3.36, -6.2, 4.2), (3.36, -9.4, 2.2), 3.6, 1.8, 1200.0, (1.0, 0.88, 0.72)),
                ((-4.5, -6.8, 4.2), (-4.5, -10.5, 1.6), 7.5, 2.2, 900.0, (1.0, 0.90, 0.76)),
                ((11.0, -6.8, 4.2), (11.0, -10.5, 1.6), 7.5, 2.2, 900.0, (1.0, 0.90, 0.76)),
                ((3.36, -8.6, 3.6), (3.36, -8.6, 6.8), 16.0, 4.0, 750.0, (1.0, 0.86, 0.70)),
            ],
            "exposure": -0.25,
        },
        {
            "file": "05_jiagong_lab_classroom.png",
            "build": lambda b: pi_mod.build_classroom_lab_interior(b, "jiagong", 86.0, 30.0, 22.0, 5, seed=14),
            "cam": ((-22.0, -8.5, 2.85), (14.0, 3.5, 1.85), 22.0),
            "world": ((0.65, 0.75, 0.85, 1.0), 0.35),
            "sun": None,
            "lights": [
                ((-10.0, 0.0, 3.95), (-10.0, 0.0, 0.5), 34.0, 18.0, 3600.0, (0.96, 0.98, 1.0)),
                ((18.0, 0.0, 3.95), (18.0, 0.0, 0.5), 26.0, 18.0, 2800.0, (0.96, 0.98, 1.0)),
                ((36.0, 0.0, 3.95), (36.0, 0.0, 0.5), 8.0, 10.0, 1400.0, (1.0, 0.97, 0.90)),
            ],
            "exposure": -0.30,
        },
        {
            "file": "06_airdome_courts.png",
            "build": lambda b: pi_mod.build_airdome_interior(b, 72.0, 38.0, 11.6),
            "cam": ((-28.5, -11.5, 3.6), (12.0, 2.0, 2.2), 20.0),
            "world": ((0.76, 0.82, 0.88, 1.0), 0.55),
            "sun": None,
            "lights": [
                ((0.0, 0.0, 9.2), (0.0, 0.0, 0.5), 48.0, 16.0, 6800.0, (0.98, 0.99, 1.0)),
                ((-12.0, -14.0, 3.0), (-12.0, -6.0, 9.0), 18.0, 3.0, 2200.0, (1.0, 0.97, 0.92)),
                ((12.0, 14.0, 3.0), (12.0, 6.0, 9.0), 18.0, 3.0, 2200.0, (1.0, 0.97, 0.92)),
            ],
            "exposure": -0.35,
        },
    ]

    for idx, cfg in enumerate(renders, 1):
        if only and only not in cfg["file"]:
            continue
        t0 = time.monotonic()
        sc = _clear_scene()
        _configure_cycles(sc, width=width, height=height, samples=samples)
        sc.view_settings.exposure = cfg["exposure"]
        _set_world(sc, *cfg["world"])

        k = kit.Kit(f"audit_{idx:02d}", lod=0, uv=True)
        cfg["build"](k)
        obj = k.flush()
        assert obj is not None

        if cfg["sun"]:
            _add_sun(sc, *cfg["sun"])
        for li, (loc, tgt, sx, sy, energy, col) in enumerate(cfg["lights"]):
            _add_area_light(sc, f"Fill_{li}", loc, tgt, sx, sy, energy, col)

        _add_camera(sc, *cfg["cam"])
        out_path = OUT_DIR / cfg["file"]
        sc.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        assert out_path.is_file() and out_path.stat().st_size > 10_000, f"Render failed: {out_path}"
        print(f"RENDER {idx}/6 | {out_path.name} ({out_path.stat().st_size // 1024} KiB, {time.monotonic() - t0:.1f}s)", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--only", default="", help="Optional substring filter for rendering specific audit stills")
    args = ap.parse_args(argv)

    t0 = time.monotonic()
    print("=== Pidu Interiors LOD 0/1/2 Geometry Verification ===", flush=True)
    _run_lod_matrix()
    if not args.skip_render:
        print("=== Rendering Cycles Interior Audit Stills ===", flush=True)
        _render_stills(width=args.width, height=args.height, samples=args.samples, only=args.only)
    print(f"ALL VERIFICATION CHECKS PASSED in {time.monotonic() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
