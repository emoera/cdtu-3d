"""Reconstruct the S01 hall as a separate editable building and inspect Y32/Y50."""

import argparse
import sys
from math import ceil, radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import campuskit
import yibin_gym as gym
import yibin_sports as sports


def check_supports(mesh, centres, nets):
    # Probe only rubber so that a missing tyre cannot pass by hitting
    # the mat itself. Each net has two posts with two wheels and a foot.
    slot = mesh.materials.find("s01_tyre")
    assert slot >= 0
    rubber = BVHTree.FromPolygons(
        [v.co for v in mesh.vertices],
        [p.vertices[:] for p in mesh.polygons if p.material_index == slot],
    )
    contacts = 0
    for x, y in centres:
        hits = []
        for side in (-1, 1):
            post = x + side * 3.05
            for u, v in ((0.056, 0), (0.411, -0.116), (0.411, 0.116)):
                origin = (post + side * u, y + v, gym.FLOOR - 0.01)
                hit, normal, _, _ = rubber.ray_cast(origin, (0, 0, 1), 0.04)
                if hit is not None:
                    assert (
                        abs(hit.z - gym.FLOOR - 0.002) < 0.00005 and normal.z < -0.98
                    ), (
                        origin,
                        hit,
                        normal,
                    )
                    hits.append(hit)
            # At 20 mm radius the tyre bore should expose the wheel dish.
            through = (post + side * 0.411, y - 0.16, gym.FLOOR + 0.068)
            assert rubber.ray_cast(through, (0, 1, 0), 0.32)[0] is None, through
        assert len(hits) in (0, 6), (x, y, hits)
        contacts += len(hits)
    assert contacts == 6 * nets, contacts
    print("S01", contacts, "rubber contacts", flush=True)


def check_fold_clearance(mesh):
    """Measure from the actual inclined axes to both ceiling parts."""
    pale = mesh.materials.find("s01_pale")
    caps = [
        p
        for p in mesh.polygons
        if p.material_index == pale and len(p.vertices) > 16 and abs(p.center.y) > 20.5
    ]

    def ends(sign):
        return sorted(
            (p for p in caps if sign * p.normal.z > 0.95),
            key=lambda p: (p.center.y > 0, p.center.x),
        )

    bottoms, tops = ends(-1), ends(1)
    assert len(bottoms) == len(tops) == 10
    slots = {mesh.materials.find(name) for name in ("ys_fold", "ys_hanger")}
    assert -1 not in slots
    ceiling = BVHTree.FromPolygons(
        [v.co for v in mesh.vertices],
        [p.vertices[:] for p in mesh.polygons if p.material_index in slots],
    )
    gaps = []
    for bottom, top in zip(bottoms, tops):
        a, b = bottom.center, top.center
        radius = (mesh.vertices[top.vertices[0]].co - b).length
        steps = ceil((b - a).length / 0.002)
        # The true minimum may fall halfway between two samples, at
        # most 1 mm away. Subtract that allowance and the full radius.
        nearest = 0.70
        for i in range(steps + 1):
            distance = ceiling.find_nearest(a.lerp(b, i / steps), nearest)[3]
            if distance is not None:
                nearest = distance
        gap = nearest - radius - 0.001
        assert gap > 0, (a, b, gap)
        gaps.append(round(1000 * gap, 1))
    print("S01", gaps, "fold clearance lower bounds (mm)", flush=True)


def check_glazing(mesh, surf, lod):
    """Measure the built glass, openings, external fins and inner caps in both side walls."""
    from yibin_gym_skin import HALF_WIDTH, FRONT, TRANSOMS, axis

    glass = "s01_unit" if lod < 2 else "glass_ys_hall"
    count = 0

    def cast(x, side, z, outside=False):
        nonlocal count
        count += 1
        start = (x, side * (25.72 if outside else 24.32), z)
        hit, _, face, _ = surf.ray_cast(start, (0, -side if outside else side, 0), 1.4)
        assert hit, (start, outside)
        return mesh.materials[mesh.polygons[face].material_index].name, abs(hit.y)

    for side in (-1, 1):
        for j in range(-12, 3):
            # Clear of the two ends, sample between each pair of transoms.
            for h in (1.5, 4.7, 8.0, 11.1, 14.3):
                z = gym.FLOOR + h
                centre = axis(j, z)
                for offset in (-0.38, 0.0, 0.38):
                    mat, y = cast(centre + offset, side, z)
                    assert (
                        mat == "s01_frame" and abs(y - HALF_WIDTH + 0.108) < 0.0002
                    ), (side, mat, y)
                for offset in (-0.6, 0.6):
                    mat, y = cast(centre + offset, side, z)
                    assert mat == glass and abs(y - HALF_WIDTH) < 0.0002, (side, mat, y)
                mat, y = cast(centre, side, z, True)
                assert mat == ("silver" if lod < 2 else "frame"), (side, mat, y)
                mat, y = cast(centre + 0.76, side, z, True)
                assert mat == glass and abs(y - (25.5 - FRONT)) < 0.0002, (side, mat, y)
            for transom in TRANSOMS:
                z = gym.FLOOR + transom
                mat, y = cast(axis(j, z) + 0.8, side, z)
                assert mat == "s01_frame" and abs(y - HALF_WIDTH + 0.114) < 0.0002
        # No glass or oblique extrusion across the original entrance doors.
        for x in (-3.95, -1.8, 0.72, 2.96, 4.14):
            hit, _, face, _ = surf.ray_cast((x, side * 25.61, 1.71), (0, -side, 0), 4.5)
            assert (
                hit
                and mesh.materials[mesh.polygons[face].material_index].name
                == "glass_dark"
            )
            count += 1
    print("S01", count, "side-window and entrance probes", flush=True)


def check(lod, *, study_2022=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    group = bpy.data.collections.new("S01 · 体育训练中心")
    sc.collection.children.link(group)
    campuskit.base_palette()
    kit = campuskit.Kit("S01 · 体育训练中心", group, lod, uv=lod < 2)
    sports._paint(kit)
    sc["court_layout"] = (
        "Y32 · 仅两块有影像依据的地垫" if study_2022 else "Y50 · 四排布置推演"
    )
    sports._hall(sports._Frame(kit), study_2022=study_2022)
    obj = kit.flush()
    mesh = obj.data
    assert not mesh.validate(verbose=True)
    assert min(poly.area for poly in mesh.polygons) > 1.0e-11
    surf = BVHTree.FromPolygons(
        [v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons]
    )
    check_glazing(mesh, surf, lod)
    probes = 0
    # Ray cast down through the nominal players' headroom and test all
    # intersections at the two singles and both doubles lines.
    if study_2022:
        centres = gym.STUDY_CENTRES
        gap = abs(centres[0][0] - centres[1][0]) - 2 * gym.STUDY_HALF_WIDTH
        assert 1.58 <= gap <= 1.67, gap
        # Check the actual timber strip at its centre and both boundaries.
        left = centres[0][0] + gym.STUDY_HALF_WIDTH
        right = centres[1][0] - gym.STUDY_HALF_WIDTH
        for x in (left + 0.01, (left + right) * 0.5, right - 0.01):
            hit = surf.ray_cast((x, -4.41, gym.FLOOR + 1), (0.0, 0.0, -1.0), 1.5)
            assert hit[0] and abs(hit[0].z - gym.FLOOR) < 0.0001
            assert (
                mesh.materials[mesh.polygons[hit[2]].material_index].name == "s01_ramp"
            )
    else:
        centres = [
            (gym.WALL - 4.48 - 7.745 * i, 13.87 * j)
            for i in range(4)
            for j in (-1, 0, 1)
        ]
    if lod < 2:
        check_supports(mesh, centres, 2 if study_2022 else 5)
        check_fold_clearance(mesh)
    for cx, cy in centres:
        for u in (-3.03, -2.57, -1.3, 1.3, 2.57, 3.03):
            for v in (-6.68, -5.92, -2.0, 2.0, 5.92, 6.68):
                x, y = cx + u, cy + v
                pos, n, k, t = surf.ray_cast(
                    (x, y, gym.FLOOR + 5.0), (0.0, 0.0, -1.0), 5.1
                )
                assert pos and abs(pos.z - gym.FLOOR - 0.0034) < 0.001, (
                    cx,
                    cy,
                    x,
                    y,
                    pos,
                )
                probes += 1
    print(
        "S01",
        lod,
        len(mesh.loop_triangles),
        "triangles",
        probes,
        "floor probes",
        flush=True,
    )
    return sc


def study(sc, args):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 9
    sc.cycles.diffuse_bounces = 5
    sc.cycles.transmission_bounces = 6
    sc.render.threads_mode = "FIXED"
    sc.render.threads = args.threads
    sc.render.resolution_x = args.width
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = args.exposure
    pose = Matrix.Identity(4)
    if args.assembled:
        root = sc.objects["体育设施 S01"]
        assert root.type == "EMPTY" and root.children
        pose = root.matrix_world @ Matrix.Rotation(
            radians(sports.ANGLES["S01"]), 4, "Z"
        )
        # Keep the real surroundings and sun. Do not inherit moving camera
        # optics, motion vectors or timeline cuts into the fixed study.
        sc.render.use_compositing = False
        sc.render.use_motion_blur = False
        sc.render.use_border = False
        sc.render.use_sequencer = False
        for marker in sc.timeline_markers:
            marker.camera = None
    else:
        sc.world = bpy.data.worlds.new("S01 · 门窗日光")
        if not sc.world.node_tree:
            sc.world.use_nodes = True
        tree = sc.world.node_tree
        bg = tree.nodes.get("Background")
        env = tree.nodes.new("ShaderNodeTexEnvironment")
        env.location = (-580, 0)
        env.image = bpy.data.images.load(
            str(ROOT / "assets/realism/kloofendal_48d_partly_cloudy_puresky_4k.hdr")
        )
        env.image.pack()
        tree.links.new(env.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 2.13
    f = gym.FLOOR
    for name, eye, target, lens, ratio in (
        ("Y50", (gym.WALL - 34.58, -2.78824, f + 5.38082), None, 18.92527, 0.75),
        (
            "Y32",
            (*gym.Y32_EYE[:2], f + gym.Y32_EYE[2]),
            (*gym.Y32_AIM[:2], f + gym.Y32_AIM[2]),
            gym.Y32_LENS,
            9 / 16,
        ),
        ("stands", (5.1, -7.4, f + 1.61), (-26.5, 0.2, f + 4.1), 21.0, 9 / 16),
        ("roof", (-19.7, 0.0, f + 2.1), (-11.8, 22.0, f + 17.64), 15.5, 0.75),
    ):
        cam = bpy.data.cameras.new(name)
        cam.lens = lens
        o = bpy.data.objects.new(name, cam)
        sc.collection.objects.link(o)
        o.location = eye
        if name == "Y50":
            # Rotation from the court-line calibration, Blender camera
            # axes (right, up, back) in the S01 local coordinate system.
            o.rotation_euler = Matrix(
                (
                    (-0.00001226, -0.21024697, -0.97764831),
                    (-0.99921875, -0.03863486, 0.00832111),
                    (-0.03952080, 0.97688462, -0.21008224),
                )
            ).to_euler()
        else:
            o.rotation_euler = (
                (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
            )
        if args.assembled:
            cam.clip_end = 6000
            o.matrix_world = pose @ Matrix.LocRotScale(
                o.location, o.rotation_euler, o.scale
            )
            print("S01", name, tuple(o.location), flush=True)
        if args.angle and args.angle != name:
            continue
        sc.camera = o
        sc.render.resolution_y = round(args.width * ratio)
        if args.render:
            sc.render.filepath = str(args.out / (name + ".png"))
            bpy.ops.render.render(write_still=True)
    if args.save:
        sc.camera = bpy.data.objects[args.angle or "Y50"]
        sc.render.resolution_y = round(
            args.width * (0.75 if sc.camera.name in ("Y50", "roof") else 9 / 16)
        )
        for font in bpy.data.fonts:
            if font.filepath and not font.packed_file and font.filepath != "<builtin>":
                font.pack()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(args.out / "CDTU-Yibin-S01.blend"), compress=True
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "build/gym")
    p.add_argument("--width", type=int, default=1024)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--exposure", type=float, default=1.06)
    p.add_argument("--lod", type=int, choices=[0, 1, 2])
    p.add_argument("--angle", choices=["Y50", "Y32", "roof", "stands"])
    p.add_argument(
        "--study-2022",
        action="store_true",
        help="separate two-court Y32 evidence study",
    )
    p.add_argument(
        "--assembled", type=Path, help="render with the whole campus in place"
    )
    p.add_argument("--render", action="store_true")
    p.add_argument("--save", action="store_true")
    args = p.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    args.out = args.out.resolve()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.study_2022:
        if args.assembled:
            p.error(
                "--study-2022 constructs a separate hall, incompatible with --assembled"
            )
        args.angle = args.angle or "Y32"
        args.out = args.out / "Y32-study"
        args.out.mkdir(exist_ok=True, parents=True)
    if args.assembled:
        if args.lod is not None or args.save or not args.render:
            p.error("--assembled requires --render and excludes --save and --lod")
        bpy.ops.wm.open_mainfile(filepath=str(args.assembled.resolve()))
        sc = bpy.context.scene
    else:
        for lod in [2, 1, 0] if args.lod is None else [args.lod]:
            sc = check(lod, study_2022=args.study_2022)
    if args.save or args.render:
        study(sc, args)
