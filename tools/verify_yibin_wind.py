"""Exercise native playback without script auto-execution.

blender -b --factory-startup -t 1 --python-exit-code 1 -P tools/verify_yibin_wind.py
Append -- /path/to/CDTU-Yibin.blend for the assembled movie or detail model.
"""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import yibin_wind as wind
from yibin_camera import END, FPS, YAW, world


def fixture(path):
    """Sample both blade layouts and a second user of every source mesh."""
    from yibin_foliage import _CourtTree, _shade_tree
    from yibin_lakeside import Lakeside

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.render.fps = 1, END, FPS
    root = bpy.data.objects.new("Library", None)
    scene.collection.objects.link(root)
    root.location = world((0.0, 0.0, 0.0))
    root.rotation_euler.z = YAW
    for i, (name, mesh) in enumerate(
        (
            ("中轴 · 造型树", _CourtTree(-1).build("pruned")),
            ("中轴 · 庭荫树", _shade_tree(1, "shade")),
            ("topiary · 1998", Lakeside("topiary", 1).build("bank")),
            ("plum · 1992", Lakeside("plum", 0).build("plum")),
        )
    ):
        still = bpy.data.objects.new(name + " static", mesh)
        scene.collection.objects.link(still)
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        if i < 2:
            obj.parent = root
            obj["court_shade" if i else "court_topiary"] = 1 if i else -1
        obj.location = (
            (-10.58, -45.36, 0.117),
            (31.5, -26.8, -0.125),
            (-91.49, 127.99, 0.0),
            (-94.07, 92.91, 0.0),
        )[i]
        obj.rotation_euler.z = 1.46 * i
        obj.scale = (1.32, 1.27, 1.37)
    assert wind.install(scene)["trees"] == 4
    assert wind.install(scene)["trees"] == 0
    for o in scene.objects:
        if o.name.endswith(" static"):
            assert not o.data.shape_keys and o.data.users == 1
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def _read(data):
    result = np.empty((len(data), 3), dtype="f")
    data.foreach_get("co", result.ravel())
    return result


def check_mesh(obj):
    mesh = obj.data
    keys = mesh.shape_keys
    assert mesh.users == 1 and keys and keys.use_relative
    assert not keys.animation_data.drivers and keys.animation_data.action
    assert len(keys.key_blocks) == 3
    action = keys.animation_data.action
    curves = (
        action.layers[0].strips[0].channelbags[0].fcurves
        if hasattr(action, "fcurve_ensure_for_datablock")
        else action.fcurves
    )
    assert len(curves) == 2
    motion = np.empty((2, END, 2), dtype="f")
    for dst, curve in zip(motion, curves):
        assert len(curve.keyframe_points) == END
        curve.keyframe_points.foreach_get("co", dst.ravel())
        assert np.array_equal(dst[:, 0], np.arange(1, END + 1))
    amp = np.linalg.norm(motion[:, :, 1], axis=0)
    assert 0.3 < amp.min() and amp.max() < 1.03
    # No abrupt jumps or stopped waves, including shot boundaries.
    steps = np.linalg.norm(np.diff(motion[:, :, 1], axis=1), axis=0)
    assert 0.02 < steps.min() and steps.max() < 0.45
    rest = _read(mesh.vertices)
    assert np.array_equal(_read(keys.reference_key.data), rest)
    n = mesh["blade_count"]
    stride, fixed = (7, 3) if obj.get("court_topiary") else (5, 1)
    first = len(rest) - n * stride
    # Validate the split independently, using the actual triangle indices.
    assert first > 0
    polygons = np.empty(len(mesh.polygons), "i")
    mesh.polygons.foreach_get("material_index", polygons)
    faces = np.empty((len(polygons), 3), dtype="i")
    mesh.loops.foreach_get("vertex_index", faces.ravel())
    assert np.max(faces[polygons == 0]) < first == np.min(faces[polygons == 1])
    offsets = []
    for key in list(keys.key_blocks)[1:]:
        delta = _read(key.data) - rest
        assert not delta[:first].any(), obj.name
        leaf = delta[first:].reshape(n, stride, 3)
        assert not leaf[:, :fixed].any(), obj.name
        offsets.append(leaf @ np.asarray(obj.matrix_world)[:3, :3].T)
    bound = np.sqrt(sum(np.sum(d * d, axis=2) for d in offsets))
    assert np.isfinite(bound).all() and 0.005 < bound.max() < 0.08, obj.name
    return n, np.count_nonzero(bound.max(axis=1) > 1.0e-6), bound.max() * amp.max()


def check(path, full):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    trees = list(wind._selected(scene))
    assert len(trees) == (26 if full else 4), len(trees)
    if full:
        assert sum(bool(o.get("court_topiary")) for o in trees) == 6
        assert sum(bool(o.get("court_shade")) for o in trees) == 3
    totals = np.array([check_mesh(o) for o in trees])
    # Nonsequential playback across cuts, plus actual deformation in the
    # evaluated mesh. A key block with no action would pass static checks.
    samples = []
    for frame in (1, 810, 811, 812, 1171, 1172, END, 811):
        scene.frame_set(frame)
        deps = bpy.context.evaluated_depsgraph_get()
        row = []
        for o in trees:
            mesh = o.evaluated_get(deps).data
            keys = list(o.data.shape_keys.key_blocks)
            a, b = keys[1].value, keys[2].value
            assert 0.3 < np.hypot(a, b) < 1.03
            row.extend((a, b))
            # Spot-check that evaluated vertices follow the two channels.
            i = len(mesh.vertices) - 2
            p, q, r = (key.data[i].co for key in keys)
            assert (
                mesh.vertices[i].co - (p + a * (q - p) + b * (r - p))
            ).length < 5.0e-6
        samples.append(row)
    assert np.array_equal(samples[2], samples[-1])
    assert np.min(np.ptp(samples, axis=0)) > 0.025
    assert np.unique(np.round(samples[2], 4).reshape(-1, 2), axis=0).shape[0] == len(
        trees
    )
    print(
        f"Wind {len(trees)} trees, {int(totals[:, 1].sum())} of "
        f"{int(totals[:, 0].sum())} blades respond, "
        f"tip bound {totals[:, 2].max() * 1000:.1f} mm"
    )


args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if args:
    check(Path(args[0]).resolve(), True)
else:
    with TemporaryDirectory() as folder:
        sample = Path(folder) / "wind.blend"
        fixture(sample)
        check(sample, False)
