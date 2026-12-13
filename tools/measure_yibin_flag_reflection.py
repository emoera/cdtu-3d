"""Track one cloth vertex and its specular image using the actual animated camera.

Blender 5.2. Run with -- /path/to/CDTU-Yibin.blend. Uses the frame-799
pane as a tangent mirror. Does not include mullion occlusion, other pane
orientations, the final optical distortion, roughness or panel thickness.
No images, user configuration or output directories required.
"""

from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import yibin_camera

FLAG = "升旗台 · 旗面"
CAMERA = "YB · 宜宾校园漫游"
LIBRARY = "图书馆"
RES = (3840, 2160)


def load_subset(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = RES
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [FLAG, CAMERA, LIBRARY, "1280204336 · 图书馆"]
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    scene.camera = bpy.data.objects[CAMERA]
    return scene, bpy.data.objects[FLAG]


def pane(scene):
    """Ray from the sensor through a flat, unobstructed part of the glazing."""
    camera = scene.camera
    a, b, c, d = camera.data.view_frame(scene=scene)
    old = yibin_camera.library_cuts(scene) is yibin_camera.FRONTAL_SHOTS
    x, y = (1975, 1355) if old else (1913, 1351)
    u, v = x / RES[0], y / RES[1]
    target = camera.matrix_world @ d.lerp(a, u).lerp(c.lerp(b, u), v)
    origin = camera.matrix_world.translation
    hit, loc, normal, i, obj, _ = scene.ray_cast(
        bpy.context.evaluated_depsgraph_get(), origin, target - origin, distance=200.0
    )
    assert hit and obj.name == LIBRARY
    mat = obj.data.materials[obj.data.polygons[i].material_index].name
    assert mat.startswith("glass_room"), mat
    return loc, normal


def project(matrix, xyz):
    xyzw = matrix @ xyz.to_4d()
    assert xyzw.w > 0
    return Vector((1920 * (1 + xyzw.x / xyzw.w), 1080 * (1 - xyzw.y / xyzw.w)))


def main(path):
    scene, flag = load_subset(path)
    camera = scene.camera
    scene.frame_set(799)
    loc, normal = pane(scene)

    def mirror(p):
        return p - 2 * normal.dot(p - loc) * normal

    def detail(model, graph):
        return camera.calc_matrix_camera(graph, x=3840, y=2160) @ model.inverted()

    def world(o, i):
        return o.matrix_world @ o.data.vertices[i].co

    # Use an independent camera four metres along its right axis.
    # Aim it at the same centre of the shared glass plane.
    side = camera.matrix_world.copy()
    side.translation += side.to_3x3() @ Vector((4.0, 0, 0))
    side_aim = (loc - side.translation).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    side_aim.translation = side.translation
    second = detail(side_aim, bpy.context.evaluated_depsgraph_get())
    result = []
    for frame in range(799, 823):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        ob = flag.evaluated_get(graph)
        mat = detail(camera.matrix_world, graph)
        if frame == 799:
            # Lowest vertex at the start of the shot sample. Keep its original
            # index as the silhouette changes. No matching of moving outlines.
            index = max(
                range(len(ob.data.vertices)), key=lambda i: project(mat, world(ob, i)).y
            )
            original = world(ob, index)
        tip = world(ob, index)
        reflected = mirror(tip)
        assert (mirror(reflected) - tip).length < 0.0001
        assert abs(normal.dot((tip + reflected) * 0.5 - loc)) < 0.0001
        distance = (camera.matrix_world.translation - tip).length
        y = [
            project(m, x).y
            for m, x in (
                (mat, tip),
                (mat, reflected),
                (mat, mirror(original)),
                (second, tip),
                (second, reflected),
            )
        ]
        result.append((frame, *tip, distance, *y))
    print(
        "frame,world_x,world_y,world_z,distance,direct_y,glass_y,static_glass_y,side_y,side_glass_y"
    )
    for row in result:
        print(str(row[0]) + "," + ",".join(f"{x:.3f}" for x in row[1:]))
    assert result[0][5] - result[-1][5] > 60
    assert abs(result[-1][6] - result[-1][7]) < 5


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True))
