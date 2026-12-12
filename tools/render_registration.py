"""Render the Y21 diagnostic with a temporary Blender camera, without saving the scene.

blender -b --factory-startup --python-exit-code 1 -P tools/render_registration.py -- \
    build/r5/CDTU-Yibin.blend docs/yibin/registration/y21.jpg
"""

import argparse
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yibin_registration as registration


def check_camera(scene, camera):
    """Check Blender's own projection against the NumPy calculation in source pixels."""
    observations = registration.fit + registration.holdout
    actual = []
    for _, point, _ in observations:
        xyz = registration.OFFSET + registration.TO_WORLD @ point
        u, v, z = world_to_camera_view(scene, camera, Vector(xyz))
        if z <= 0:
            raise ValueError("Reference point behind camera")
        actual.append((u * registration.WIDTH, (1. - v) * registration.HEIGHT))
    expected = registration.project(registration.CAMERA, observations)
    error = np.abs(np.array(actual) - expected).max()
    print(f"Blender vs analytical projection, largest component {error:.6f} px", flush=True)
    if error > .01:
        raise ValueError("Camera transform or film gate differs from the fitted view")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.output.suffix.lower() != ".jpg" or args.samples <= 0:
        parser.error("Choose a .jpg output and positive sample count.")
    source = args.blend.resolve()
    if source == args.output.resolve() or source.suffix != ".blend":
        parser.error("Choose an existing .blend and a separate output file.")
    digest = hashlib.sha256(source.read_bytes()).digest()
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(271)
    pose = registration.CAMERA
    lens = bpy.data.cameras.new("Y21 check")
    lens.type = "PERSP"
    lens.sensor_fit = "HORIZONTAL"
    lens.sensor_width = registration.SENSOR
    lens.lens = pose[-1]
    lens.clip_start, lens.clip_end = .2, 10000.
    camera = bpy.data.objects.new("Y21 check", lens)
    scene.collection.objects.link(camera)
    matrix = Matrix(registration.TO_WORLD @ registration.axes(pose)).to_4x4()
    matrix.translation = Vector(registration.OFFSET + registration.TO_WORLD @ pose[:3])
    camera.matrix_world = matrix
    scene.camera = camera
    render = scene.render
    render.engine = "CYCLES"
    render.resolution_x = registration.WIDTH // 2
    render.resolution_y = registration.HEIGHT // 2
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_border = render.use_stamp = False
    render.image_settings.file_format = "JPEG"
    render.image_settings.quality = 95
    render.image_settings.color_mode = "RGB"
    for name in dir(render):
        if name.startswith("use_stamp_") and isinstance(getattr(render, name), bool):
            setattr(render, name, False)
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    bpy.context.view_layer.update()
    check_camera(scene, camera)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    render.filepath = str(args.output.resolve())
    bpy.ops.render.render(write_still=True)
    if hashlib.sha256(source.read_bytes()).digest() != digest:
        raise RuntimeError("Source file changed during rendering")


if __name__ == "__main__":
    main()
