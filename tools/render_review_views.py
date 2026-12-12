"""Four audit views outside the movie path. Run headless inside Blender.

blender -b scene.blend --python-exit-code 1 -P tools/render_review_views.py -- build/audit
Changes only the temporary scene in memory. It never saves over the .blend.
"""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Eye and aim in metres in the common +X east, +Y north, +Z up frame.
VIEWS = [
    ("north", (-85, 115, 89), (52, 228, 12), 30),
    ("sports", (-41, 99, 122), (-172, 264, 1), 27),
    ("west", (-94, -129, 37), (-235, -13, 13), 29),
    ("teaching", (308, -77, 7.2), (239, -115, 10), 31),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--denoise", action="store_true")
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    opts.out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    camera = scene.camera
    if not camera:
        raise RuntimeError("The campus scene must have an active camera.")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.resolution_x = opts.width
    scene.render.resolution_y = round(opts.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.use_denoising = opts.denoise
    scene.cycles.samples = opts.samples
    scene.render.use_persistent_data = True
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    scene.frame_set(271)
    for label, source, target, lens in VIEWS:
        camera.location = source
        camera.rotation_euler = (
            (Vector(target) - Vector(source)).to_track_quat("-Z", "Y").to_euler()
        )
        camera.data.lens = lens
        bpy.context.view_layer.update()
        scene.render.filepath = str((opts.out / f"{label}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
