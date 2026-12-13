"""Shot 5 mirror diagnostic. Run in a fresh, background Blender process.

blender -b --factory-startup --python-exit-code 1 -P tools/trace_yibin_reflection.py -- CDTU-Yibin-Walk.blend
Each camera has three UHD probes (pixel origin at top left).
Only the camera, library shell and flag are loaded. This isolates geometric
reflection and intentionally ignores mullion trim on separate objects, pane
roughness, pixel filtering, motion blur and grading.
"""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import yibin_camera
import yibin_flag

FLAG = "升旗台 · 旗面"
LIBRARY = "图书馆"
FRONTAL_SIGHTS = {799: (1999, 1347), 811: (1995, 1350), 822: (1980, 1360)}
SIGHTS = {799: (1913, 1351), 811: (1909, 1356), 822: (1892, 1348)}


def project(camera, graph, xyz):
    clip = (
        camera.calc_matrix_camera(graph, x=3840, y=2160)
        @ camera.matrix_world.inverted()
    )
    xyzw = np.asarray(clip) @ np.c_[xyz, np.ones(len(xyz))].T
    assert np.all(xyzw[3] > 0)
    return (xyzw[:2] / xyzw[3]).T * [1920, -1080] + [1920, 1080]


def corners(mesh):
    for level in (0, 1):
        points, _, _ = yibin_flag._pattern(level)
        if len(points) == len(mesh.vertices):
            return [
                int(np.argmin(np.linalg.norm(np.asarray(points) - p, axis=1)))
                for p in [(0, 20), (30, 20)]
            ]
    raise ValueError(
        "Use the matching revision of yibin_flag.py and a full animated mesh"
    )


def trace(sc, frame, x, y, edge):
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    camera = sc.camera
    origin = camera.matrix_world.translation.copy()
    tr, _, bl, tl = camera.data.view_frame(scene=sc)
    image = tl + (tr - tl) * (x / 3840) + (bl - tl) * (y / 2160)
    direction = (camera.matrix_world @ image - origin).normalized()
    found, point, normal, index, obj, _ = sc.ray_cast(graph, origin, direction)
    assert found and obj.name == LIBRARY
    material = obj.material_slots[obj.data.polygons[index].material_index].name
    assert "glass" in material
    bounce = direction.reflect(normal)
    found, hit, _, _, target, _ = sc.ray_cast(graph, point + bounce * 0.001, bounce)
    assert found and target.name == FLAG, (frame, x, y, target)
    # Reflect the very same two hem vertices in the tangent plane. Also
    # project the bounce point as an independent, sub-pixel closure check.
    sheet = target.evaluated_get(graph)
    xyz = np.array(
        [sheet.matrix_world @ sheet.data.vertices[i].co for i in edge] + [hit]
    )
    p, n = np.asarray(point), np.asarray(normal)
    mirrored = xyz - 2 * ((xyz - p) @ n)[:, None] * n
    uv = project(camera, graph, xyz)
    reflected = project(camera, graph, mirrored)
    error = np.linalg.norm(reflected[2] - [x, y])
    assert error < 0.05, error
    print(f"{frame} ({x},{y}) {material} → {target.name}, closure {error:.4f} px")
    for label, xy in [("direct", uv), ("mirror", reflected)]:
        print(
            f"{label} hoist {xy[0].round(2)}, fly {xy[1].round(2)}, drop {xy[1, 1] - xy[0, 1]:.2f} px"
        )


def main(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2160
    with bpy.data.libraries.load(str(path), link=False) as (_, dest):
        dest.objects = [FLAG, LIBRARY, yibin_camera.CAMERA]
    for ob in dest.objects:
        scene.collection.objects.link(ob)
    scene.camera = scene.objects[yibin_camera.CAMERA]
    edge = corners(scene.objects[FLAG].data)
    cuts = yibin_camera.library_cuts(scene)
    probes = FRONTAL_SIGHTS if cuts is yibin_camera.FRONTAL_SHOTS else SIGHTS
    for frame, xy in probes.items():
        trace(scene, frame, *xy, edge)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
