"""Y38 floor. Large straight joints surround shorter runs of printed timber.

Tile pitch, edge pieces and colours are estimates from the inset at 00:22.5.
The short transverse marks are in the print, not gaps through to the screed.
"""

from random import Random

import bpy
import numpy as np


def _sheet(size=384):
    """Create sixteen different square cuts with longitudinal split staves."""
    rng = np.random.default_rng(38)
    atlas = np.ones((size * 4, size * 4, 4), dtype=np.float32)
    y, x = np.mgrid[:size, :size].astype("f") / size
    for k in range(16):
        tile = atlas[
            (k // 4) * size : (k // 4 + 1) * size,
            (k % 4) * size : (k % 4 + 1) * size,
            :3,
        ]
        # A small amount of variation between dye lots, with independent
        # register, heart lines and cut lengths inside each tile.
        tone = np.array([0.584, 0.519, 0.453], dtype="f") + rng.normal(0, 0.014)
        for i in range(4):
            xx = x[:, : size // 4] * 4
            yy = y[:, : size // 4]
            cut = rng.uniform(0.20, 0.85)
            if rng.random() < 0.21:
                cut = 2
            for start, end in ((0, cut), (cut, 1)):
                if start > 1:
                    continue
                r = xx + rng.normal(0, 0.047) * yy
                r += rng.uniform(0.005, 0.019) * np.sin(
                    yy * rng.uniform(4, 10) + rng.uniform(0, 6)
                )
                # Concentric elliptical figure along a cut occasionally
                # exposes a small eye. Vary its angle and eccentricity.
                centre = rng.uniform(-0.7, 1.7)
                knot = np.hypot(
                    (r - centre) * rng.uniform(0.45, 1.05),
                    (yy - rng.uniform(-0.25, 1.25)) * rng.uniform(1.25, 2.6),
                )
                figure = 0.022 + 0.115 * np.exp(-9 * knot * knot)
                curve = r + figure * knot
                streak = rng.normal(0, 0.034) + rng.normal(0, 0.023) * r
                for width, amp in ((8, 0.033), (29, 0.021), (116, 0.015), (190, 0.009)):
                    a = np.linspace(-1, 3, width * 4)
                    streak += amp * np.interp(curve, a, rng.standard_normal(len(a)))
                streak -= 0.085 * np.exp(-90 * knot * knot)
                streak += rng.normal(0, 0.012, xx.shape)
                streak -= 0.052 * np.maximum(0, 1 - abs(yy - start) * size * 0.60)
                streak -= 0.040 * np.maximum(0, 1 - xx * size * 0.19)
                selected = (yy >= start) & (yy < end)
                block = tile[:, i * size // 4 : (i + 1) * size // 4, :]
                block[selected] = tone + streak[selected, None] * np.array(
                    [1, 0.99, 0.93]
                )
    return np.clip(atlas, 0, 1)


def finish(kit, name):
    mat = kit.define(name + "ceramic", "#a38f7b", 0.39)
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    if bsdf.inputs["Base Color"].is_linked:
        return
    atlas = _sheet()
    image = bpy.data.images.new(
        "Y38 · 地砖木纹拼花", atlas.shape[1], atlas.shape[0], alpha=False
    )
    image.pixels.foreach_set(atlas.ravel())
    image.update()
    image.pack()
    source = tree.nodes.new("ShaderNodeTexImage")
    source.image = image
    source.location = (-620, 225)
    tree.links.new(source.outputs["Color"], bsdf.inputs["Base Color"])
    # A ceramic glaze has no relief at the printed wood joints. Keep the
    # variation in the clear finish discontinuous from the wood pattern.
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-640, -157)
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4
    tex = tree.nodes.new("ShaderNodeTexCoord")
    tex.location = (-880, -147)
    tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    rough = tree.nodes.new("ShaderNodeMapRange")
    rough.location = (-400, -168)
    rough.inputs["To Min"].default_value = 0.28
    rough.inputs["To Max"].default_value = 0.51
    tree.links.new(noise.outputs[0], rough.inputs["Value"])
    tree.links.new(rough.outputs[0], bsdf.inputs["Roughness"])


def lay(kit, name):
    # Across the 3.6 m room a whole square straddles the centre line.
    # Trim two side pieces against the existing 80 mm skirting.
    rng = Random(2241)
    cuts = list(range(16))
    rng.shuffle(cuts)
    for j in range(7):
        for col in range(-2, 3):
            left = max(-1.8, 0.80 * col - 0.40)
            right = min(1.8, 0.80 * col + 0.40)
            width = right - left
            kit.box(
                ((left + right) / 2, -2.4 + j * 0.8, -0.010),
                (width - 0.0024, 0.7976, 0.02),
                name + "ceramic",
            )
            # Avoid a repeated cut in the middle 3 x 5 area. Rotate prints
            # end-for-end without ever mirroring their wood figure.
            n = cuts[(j * 3 + col + 1) % 16] if abs(col) < 2 else rng.randrange(16)
            u = (n % 4 + 0.004) / 4
            v = (n // 4 + 0.004) / 4
            du = 0.248 * width / 0.8
            dv = 0.248
            coords = [(u, v), (u + du, v), (u + du, v + dv), (u, v + dv)]
            if rng.random() < 0.5:
                coords = coords[2:] + coords[:2]
            kit.print_uv[len(kit.f) - 5] = coords
