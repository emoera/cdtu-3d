"""Portable daylight and surface detail for the static S01 mesh.

These are local, metric projections shared by the splayed wall panels and
all the courses of the playing floor. The falloffs approximate broad daylight
and contact, including when a mobile renderer has no shadow map.
"""

from tempfile import TemporaryDirectory

import bpy
import numpy as np

from yibin_gym import FLOOR, HIGH, LOW, REAR, SCREEN, WALL, inner


def _map(b, name, tone, materials, project):
    """One embedded luminance map per surface, tinted by the existing PBR paints."""
    kit = b.b
    height, width = tone.shape
    image = bpy.data.images.new(name, width=width, height=height, alpha=False)
    pixels = np.ones((height, width, 4), dtype="f")
    pixels[:, :, :3] = np.clip(tone, 0, 1)[:, :, None]
    image.pixels.foreach_set(pixels.ravel())
    # Blender's AUTO exporter keeps the packed JPEG. A generated image
    # without a source file would expand to PNG in the portable mesh.
    with TemporaryDirectory() as directory:
        image.file_format = "JPEG"
        image.filepath_raw = f"{directory}/{name}.jpg"
        image.save(quality=87)
        image.pack()
        image.filepath_raw = f"//{name}.jpg"
    slots = set()
    for key in materials:
        if key not in kit.slots:
            continue
        slots.add(kit.slots[key])
        mat = kit.mat(key)
        nodes = mat.node_tree.nodes
        bsdf = nodes.get("Principled BSDF")
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-650, 260)
        tint = nodes.new("ShaderNodeMix")
        tint.data_type = "RGBA"
        tint.location = (-290, 260)
        tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1.0
        tint.inputs[7].default_value = mat.diffuse_color
        mat.node_tree.links.new(tex.outputs["Color"], tint.inputs[6])
        mat.node_tree.links.new(tint.outputs[2], bsdf.inputs["Base Color"])

    # The same Kit serves the standalone, axis-aligned export and S01 in
    # the rotated campus. Undo only the local _Frame transform for the UVs.
    def uv(p):
        x, y, z = p[0] - b.x, p[1] - b.y, p[2] - b.z
        return project(x * b.c + y * b.s, y * b.c - x * b.s, z)

    for k, slot in enumerate(kit.indices):
        if slot in slots:
            kit.print_uv[k] = [uv(kit.v[i]) for i in kit.f[k]]


def wall(b, windows, doors):
    # Each 175 mm course spans five texels. Stagger the 2.36 m boards as
    # in _oak, integrating the thin horizontal joint into the first texel.
    z = (np.arange(512, dtype="f")[:, None] + 0.5) * 18 / 512 - 0.5
    y = (np.arange(1024, dtype="f") + 0.5) * 50 / 1024 - 25
    rng = np.random.default_rng(501)
    row = np.floor(z / 0.175).astype(int)
    col = np.floor(y / 2.36 + 0.5 * (row % 2)).astype(int)
    boards = rng.uniform(0.93, 1.0, (110, 24))[row + 3, col + 11]
    fibre = rng.uniform(-0.032, 0.032, (512, 129))
    knots = np.linspace(-25, 25, fibre.shape[1])
    grain = np.array([np.interp(y, knots, line) for line in fibre])
    tone = boards + grain - 0.061 * (z % 0.175 < 0.035)
    tone *= 1 - 0.45 * np.exp((np.abs(y) - inner(FLOOR + z)) / 2.2)
    tone *= 1 - 0.32 * np.exp(np.minimum(z - (LOW - FLOOR), 0) / 1.5)
    tone *= 1 - 0.42 * np.exp(-np.maximum(z, 0) / 0.21)
    tone *= 1 - 0.17 * np.exp(-np.abs(z - 11.81) / 0.21)

    # Shade the returns and the projecting screen separately. The interior
    # window fills sit behind real frames, with a little variation by pane.
    for opening in windows + doors + [SCREEN]:
        u, v, w, h = opening
        a, c = y - u, z - v
        edge = np.maximum(np.abs(a) - w / 2, np.abs(c) - h / 2)
        radius = 0.27 if opening == SCREEN else 0.14
        tone *= 1 - 0.41 * np.exp(-np.maximum(edge, 0) / radius)
        if opening in windows:
            count = round(w / 1.4)
            pane = (a / w + 0.5) * count
            light = rng.uniform(0.78, 0.94, count)[np.clip(pane.astype(int), 0, count - 1)]
            light = light + 0.10 * (pane % 1) - 0.22 * (c / h + 0.5) ** 3
            tone = np.where(edge < 0, light, tone)
        elif opening == SCREEN:
            tone = np.where(edge < 0, 0.56 + 0.35 * np.exp(-((a / 3) ** 2 + (c / 1.8) ** 2)), tone)
    _map(
        b,
        "S01.veneer",
        tone,
        ("s01_wall", "s01_inset", "s01_display"),
        lambda x, y, z: (0.5 + y / 50, (z - FLOOR + 0.5) / 18),
    )


def floor(b, nets):
    span = inner(FLOOR)
    y = (np.arange(512, dtype="f")[:, None] + 0.5) * 46 / 512 - 23
    x = (np.arange(512, dtype="f") + 0.5) * 46 / 512 - 33
    # Side daylight fades towards the centre and under the stands.
    tone = (0.81 + 0.19 * (y / span) ** 2) * (1 - 0.46 * np.exp(-np.abs(x + 24.3) / 1.6))
    tone *= 1 - 0.55 * np.exp(-np.abs(x - (WALL + 0.18)) / 1.3)
    tone *= 1 - 0.37 * np.exp(-np.abs(np.abs(y) - span) / 0.62)
    for u, v in nets:
        for s in (-1, 1):
            # Match the LOD 2 counterweight footprint in _net.
            dx = np.maximum(np.abs(x - (u + (3.05 + 0.236) * s)) - 0.512 / 2, 0)
            dy = np.maximum(np.abs(y - v) - 0.301 / 2, 0)
            tone *= 1 - 0.49 * np.exp(-np.hypot(dx, dy) / 0.098)
    _map(
        b,
        "S01.court",
        tone,
        ("s01_ramp", "s01_jade", "s01_sea", "s01_paint"),
        lambda x, y, z: ((x + 33) / 46, 0.5 + y / 46),
    )


def roof(b):
    # Sky enters from the glazed sides. Each V tapers into shadow near
    # the opaque end walls, with the strongest shade at the media wall.
    x = (np.arange(128, dtype="f") + 0.5) * 46 / 128 - 33
    y = (np.arange(128, dtype="f")[:, None] + 0.5) * 50 / 128 - 25
    tone = (0.85 + 0.15 * (y / inner(HIGH)) ** 2) * (1 - 0.28 * np.exp(-np.abs(x - REAR) / 1.8))
    tone *= 1 - 0.38 * np.exp(-np.abs(x - WALL) / 2.2)
    _map(
        b,
        "S01.ceiling",
        tone,
        ("ys_deck", "ys_girder", "ys_fold"),
        lambda x, y, z: ((x + 33) / 46, 0.5 + y / 50),
    )
