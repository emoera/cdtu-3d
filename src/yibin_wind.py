"""Small wind-driven blade rotations at the library and the activity quay.

Bake after yibin_foliage and the final object transforms, before saving a
movie or detail scene. The wind and the response are visual estimates. Two
relative keys per tree describe a wave travelling through the canopy. Only
the blade vertices move. No run-time Python or camera-dependent evaluation.
"""

from math import cos, sin, tau

import bpy
import numpy as np

from yibin_camera import YAW, world

# Mean heading of the cloth in yibin_flag._pose, in site coordinates.
_WIND = np.array([cos(YAW - 0.21), sin(YAW - 0.21), 0.0])
_ACROSS = np.array([-_WIND[1], _WIND[0], 0.0])
_POLE = np.array(world((0.0, -46.0, 0.0)))
_KEYS = ("叶面 · 正弦", "叶面 · 余弦")


def _selected(scene):
    """Isolate only the two planters and the trees along the landing and return."""
    for obj in scene.objects:
        if obj.type != "MESH" or not obj.data.get("blade_count"):
            continue
        if obj.get("court_topiary") or obj.get("court_shade"):
            yield obj
        elif obj.name.startswith(("topiary · ", "camphor · ", "plum · ")):
            x, y, _ = obj.matrix_world.translation
            if (-85 < x < -61 and 79 < y < 84) or (
                -100 < x < -90 and (87 < y < 95 or 126 < y < 156)
            ):
                yield obj


def _wave(obj, xyz):
    """Two quadratures of a small-angle rotation around each petiole.

    The foliage builders append a contiguous block of folded leaves after
    the wood. The pruned library tree has an explicit triangular stalk.
    Trees grown with Grove have a single pinned vertex. Rotating the whole
    folded blade together keeps the ridge in place to first order.
    """
    count = obj.data["blade_count"]
    stalk = bool(obj.get("court_topiary"))
    stride, pivot, tip = (7, 2, 6) if stalk else (5, 0, 3)
    leaf = xyz[-count * stride :].reshape(count, stride, 3)
    axes = np.asarray(obj.matrix_world)[:3, :3].T
    root = leaf[:, pivot, :]
    local = root @ axes
    along, across = local @ _WIND, local @ _ACROSS
    height = root[:, 2]
    low = 4.2 if obj.data["habit"] == "camphor" else 2.6 if stalk else 1.55
    rise = max(0.1, 0.65 * (height.max() - low))
    light = np.clip((height - low) / rise, 0.0, 1.0)
    light = light * light * (3.0 - 2.0 * light)
    # A gust crossing a crown meets patches of sheltered foliage. Leaves
    # on the same short shoot respond together, with small differences
    # from their orientation, without synchronising opposite branches.
    # These modes mix as sin(clock-phase). Distance measured downwind
    # must increase the local delay, just as it does between trees.
    phase = 2.17 * along + 0.52 * across + 0.89 * local[:, 2]
    phase += 0.56 * np.sin(4.1 * across - 1.25 * along) + 0.28 * np.cos(
        9.3 * local[:, 2]
    )
    strength = light * (0.203 + 0.036 * np.sin(1.9 * along + 3.31 * across))
    chord = (leaf[:, tip] - root) @ axes
    chord /= np.linalg.norm(chord, axis=1, keepdims=True)
    # Lift into the mean flow, with a slight roll about the midrib.
    lift = np.cross(chord, _WIND)
    twist = 0.31 * chord * np.sin(2.9 * across + 1.18 * along)[:, None]
    free = leaf[:, pivot + 1 :, :]
    radius = (free - root[:, None, :]) @ axes
    inverse = np.linalg.inv(axes)
    for a, b in ((np.cos(phase), np.sin(phase)), (-np.sin(phase), np.cos(phase))):
        omega = (a * strength)[:, None] * lift + (b * strength)[:, None] * twist
        shape = xyz.copy()
        blades = shape[-count * stride :].reshape(leaf.shape)
        blades[:, pivot + 1 :, :] += np.cross(omega[:, None, :], radius) @ inverse
        yield shape


def _coefficients(scene, obj):
    frames = np.arange(scene.frame_start, scene.frame_end + 1)
    dt = scene.render.fps_base / scene.render.fps
    # The flag's motion repeats every 8 s. Share the slower pressure changes,
    # accounting for travel from the pole, plus a non-looping local eddy.
    delta = np.array(obj.matrix_world.translation) - _POLE
    t = frames * dt - (delta @ _WIND) / 3.26
    clock = t * tau / 8.0
    eddy = 0.39 * (delta @ _ACROSS) + 1.073 * t
    envelope = 0.70 + 0.15 * np.sin(2 * clock + 0.7) + 0.11 * np.cos(eddy)
    phase = 9 * clock + 0.48 * np.sin(2 * clock) + 0.19 * np.sin(3.72 * t + eddy)
    for f, g in ((np.sin, np.cos), (np.cos, np.sin)):
        yield np.column_stack(
            (frames, envelope * f(phase) + 0.04 * g(12.31 * t + eddy))
        ).astype("f")


def _bake(scene, obj):
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    mesh = obj.data
    xyz = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", xyz.ravel())
    obj.shape_key_add(name="Basis", from_mix=False)
    keys = mesh.shape_keys
    action = bpy.data.actions.new("宜宾 · 微风 · " + obj.name)
    keys.animation_data_create().action = action
    linear = (
        bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    )
    for name, shape, samples in zip(_KEYS, _wave(obj, xyz), _coefficients(scene, obj)):
        key = obj.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1.0
        key.data.foreach_set("co", shape.ravel())
        path = key.path_from_id("value")
        if hasattr(action, "fcurve_ensure_for_datablock"):
            curve = action.fcurve_ensure_for_datablock(keys, path)
        else:
            curve = action.fcurves.new(path)
        points = curve.keyframe_points
        points.add(len(samples))
        points.foreach_set("co", samples.ravel())
        points.foreach_set("interpolation", np.full(len(samples), linear, "i"))
        curve.update()
    mesh.update()


def install(scene):
    """Preserve existing animation and all linked trees away from the two sites."""
    bpy.context.view_layer.update()
    trees = [obj for obj in _selected(scene) if not obj.data.shape_keys]
    for obj in trees:
        _bake(scene, obj)
    return {"trees": len(trees), "blades": sum(o.data["blade_count"] for o in trees)}
