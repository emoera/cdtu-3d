"""Pidu memorial exhibition furniture, based on the Tianfu Pidu gallery photograph.

The paired vitrines and barriers follow the visible construction. The two bays
flanking the open floor are a placement estimate, not a measured plan.
"""
from random import Random


def _boards(b, cx, cy, w, d, z, lod):
    """Flush staggered boards along the length of the gallery."""
    tones = ("#a65b2b", "#a85e2f", "#995128", "#b46b35")
    for k, colour in enumerate(tones):
        b.define(f"pdi_gallery_oak_{k}", colour, 0.21, 0.0)
    rng = Random(895)
    rows = round(d / (0.16, 0.24, 0.46)[lod])
    length = (2.6, 4.1, w)[lod]
    left, right = cx - w / 2, cx + w / 2
    for j in range(rows):
        y = cy - d / 2 + d * j / rows
        t = y + d / rows
        a = left
        end = left + (length if lod == 2 else length * rng.uniform(0.28, 1.0))
        while a < right:
            edge = right if right - end < 0.16 else end
            b.face([(a, y, z), (edge, y, z), (edge, t, z), (a, t, z)],
                   f"pdi_gallery_oak_{rng.randrange(len(tones))}")
            a, end = edge, edge + length


def _case(b, x, y, z, length, lod):
    """Twin narrow glass covers on a shared, dark timber frame."""
    wood = "pdi_mahogany"
    half = length * 0.5
    bays = (4, 3, 2)[lod]
    size = length / bays
    b.box((x, y, z + 0.625), (length, 1.22, 0.105), wood)
    b.box((x, y, z + 0.693), (length - 0.06, 1.14, 0.031), "pdi_gallery_felt")
    b.box((x, y, z + 0.817), (length - 0.045, 1.16, 0.254), "pdi_glass_clear")
    for j in (-1, 0, 1):
        b.box((x, y + 0.59 * j, z + 0.946), (length, 0.035, 0.038), wood)
    for i in range(bays + 1):
        u = x - half + i * size
        b.box((u, y, z + 0.946), (0.032, 1.14, 0.038), wood)
        for side in (-1, 1):
            v = y + side * 0.59
            b.box((u, v, z + 0.803), (0.036, 0.036, 0.25), wood)
            foot = v - side * 0.05
            if lod == 0:
                # The exposed legs bow inwards above the foot and flare at the knee.
                path = [(0.0, 0.0, 0.034), (0.07, -0.04, 0.029), (0.30, -0.065, 0.03),
                        (0.50, 0.005, 0.046), (0.585, 0.0, 0.04)]
                vertices = [(u + r * dx, foot + a * side + r * dy, z + h)
                            for h, a, r in path
                            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                faces = [(k + j, k + (j + 1) % 4, k + (j + 1) % 4 + 4, k + j + 4)
                         for k in range(0, len(vertices) - 4, 4) for j in range(4)]
                b.mesh(vertices, faces, wood)
            else:
                b.box((u, foot, z + 0.29), (0.072, 0.072, 0.58), wood)
            if i == bays:
                continue
            # Unlettered archival materials under glass. No copied photographs.
            px, py = u + size * 0.49, y + side * 0.29
            if lod == 2:
                b.face([(px + dx, py + dy, z + 0.716)
                        for dx, dy in ((-0.23, -0.16), (0.23, -0.16), (0.23, 0.16), (-0.23, 0.16))],
                       "pdi_parchment")
                continue
            b.box((px, py, z + 0.729), (0.46, 0.33, 0.038), "pdi_parchment", side * 0.09)
            if lod == 0:
                b.box((px, py, z + 0.749), (0.014, 0.32, 0.003), "pdi_bronze")
                for k in range(4):
                    b.box((px + 0.11, py - 0.08 + k * 0.046, z + 0.750),
                          (0.14, 0.007, 0.003), "pdi_stone_light")
                b.box((px - 0.32, py, z + 0.713), (0.11, 0.16, 0.009), "pdi_parchment")


def _barrier(b, a, c, y, z, lod):
    """Polished brass stanchions behind the cases, linked by a flat red belt."""
    count = (5, 4, 3)[lod]
    for i in range(count):
        x = a + (c - a) * i / (count - 1)
        if lod == 2:
            b.box((x, y, z + 0.49), (0.056, 0.056, 0.98), "pdi_brass")
        else:
            b.cylinder((x, y, z + 0.022), 0.148, 0.044, "pdi_brass", n=10, r2=0.095)
            b.cylinder((x, y, z + 0.51), 0.031, 0.95, "pdi_brass", n=8)
            b.cylinder((x, y, z + 0.94), 0.041, 0.106, "pdi_brass", n=8)
    b.box(((a + c) * 0.5, y, z + 0.894), (abs(c - a), 0.014, 0.058), "pdi_gallery_belt")


def augment_gallery(b, cx, cy, iw, id_, z0, z_eave, lod):
    """Fit the display cases between the central aisle and the side-wall cabinets."""
    _boards(b, cx, cy, iw - 0.26, id_ - 0.26, z0 + 0.005, lod)
    length = min(6.6, iw * 0.5 - 6.0)
    if length < 2.8:
        return
    b.define("pdi_gallery_felt", "#453c30", 0.93, 0.0)
    b.define("pdi_gallery_belt", "#b51523", 0.75, 0.0)
    for side in (-1, 1):
        x = cx + side * (iw * 0.25 + 0.8)
        _case(b, x, cy, z0 + 0.005, length, lod)
        _barrier(b, cx + side * 3.4, cx + side * (iw * 0.5 - 1.6),
                 cy - id_ * 0.5 + 1.56, z0 + 0.005, lod)
