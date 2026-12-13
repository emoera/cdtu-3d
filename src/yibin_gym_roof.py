"""Suspended ceiling and exposed roof steelwork in Yibin's S01 hall.

Looking from the stands (+X) the orange strips run across the timber wall
and terminate at the two glazed sides. The reverse view at 32.50 s in
BV1wF411V7ZE shows the same free ends. The two upward views from the gallery
show about 32 ends along one window head, open V sections, fine hangers,
white beams, diagonal tubes, ribbed decking and a row of tilted floodlights.
The joint over the centre of the upper window and three more on each side
in the frontal event photograph give eight lengths along Y.

Dimensions are estimated from photographs. For a 39 x 46 m opening the row
pitch is 39 / 32 = 1.22 m. The mouth spans about a quarter pitch. A piece
spans 46 / 8 = 5.75 m less a gap of roughly 3% seen in the frontal view.
Steel sizes and the concealed connections are inferred. All dimensions are
local to the hall. The caller supplies the roof skin, columns and wall lights.
"""

from math import cos, radians, sin


def _palette(b):
    b.define("ys_fold", "#e59842", 0.72)
    b.define("ys_deck", "#a2a7a5", 0.66, 0.19)
    b.define("ys_girder", "#dae0de", 0.52, 0.18)
    b.define("ys_hanger", "#a8b1b2", 0.47, 0.29)
    lamp = b.define("ys_flood", "#f2f7ff", 0.33)
    if getattr(lamp, "node_tree", None):
        shader = next(n for n in lamp.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Emission Color"].default_value = lamp.diffuse_color
        shader.inputs["Emission Strength"].default_value = 1.2


def _deck(b, x0, x1, half, high):
    """Three small folds per nominal 565 mm wide roof strip, parallel to X."""
    if b.lod == 2:
        b.box(((x0 + x1) / 2, 0, high - 0.025), (x1 - x0, 2 * half, 0.04), "ys_deck")
        return
    n = round(2 * half / 0.565) * 3
    step = 2 * half / n
    profile = [
        (step * (i + u) - half, high - depth)
        for i in range(n)
        for u, depth in ((0, 0.012), (0.81, 0.012), (0.86, 0.036), (0.95, 0.036))
    ]
    profile.append((half, high - 0.012))
    # The exterior roof solid is immediately above this folded inner sheet.
    verts = [(x, y, z) for y, z in profile for x in (x0, x1)]
    b.mesh(verts, [(i, i + 2, i + 3, i + 1) for i in range(0, len(verts) - 2, 2)], "ys_deck")


def _steel(b, x0, x1, half, low, high):
    """Four structural bays between the gallery and the timber wall."""
    depth = high - low
    mid = (x0 + x1) / 2
    xs = [x0 + 0.18 + (x1 - x0 - 0.36) * i / 4 for i in range(5)]
    ys = [(half - 0.19) * (2 * i / 5 - 1) for i in range(6)]
    girder = "ys_girder"
    # Deep beams on the window heads. The bottom flanges carry short
    # diagonal struts and round tie rods visible below the rectangular webs.
    for y in ys:
        edge = y in (ys[0], ys[-1])
        foot = high - depth * (0.41 if edge else 0.23)
        b.box((mid, y, (high + foot) / 2), (x1 - x0, 0.327, high - foot), girder)
        if b.lod == 2:
            continue
        b.box((mid, y, foot), (x1 - x0, 0.378, 0.039), girder)
        if edge:
            continue
        for a, c in zip(xs, xs[1:]):
            left, right = a + 0.18 * (c - a), c - 0.18 * (c - a)
            z = high - 0.446 * depth
            b.rod((left, y, z), (right, y, z), 0.058, girder, n=8)
            for end, joint in ((a, left), (c, right)):
                b.rod((end, y, foot), (joint, y, z), 0.089, girder, n=8)
                b.box((joint, y, (z + foot) / 2), (0.145, 0.178, foot - z), girder)
                b.rod((joint - 0.113, y, z), (joint + 0.113, y, z), 0.105, girder, n=8)
    for i, x in enumerate(xs):
        height = depth * (0.36 if i in (0, 4) else 0.30)
        b.box((x, 0, high - height / 2), (0.305, 2 * half, height), girder)
        if b.lod < 2:
            b.box((x, 0, high - height), (0.358, 2 * half, 0.042), girder)
    if b.lod == 2:
        return
    # Overhead plan bracing in the two end bays. Locate the tubes below
    # the purlins, with both ends embedded in the primary beams.
    z = high - 0.157 * depth
    for x, far in ((xs[0], xs[1]), (xs[-1], xs[-2])):
        for a, c in zip(ys, ys[1:]):
            for end in (a, c):
                b.rod((x, end, z), (far, (a + c) / 2, z), 0.082, girder, n=8)


def _purlin(b, x, half, high, rail):
    """The hangers under each row line up with a transverse purlin."""
    if b.lod == 2:
        # Omit only the top and ends tucked behind the beams and roof.
        verts = [
            (x + u, y, z)
            for u, z in ((-0.062, high), (-0.062, rail), (0.062, rail), (0.062, high))
            for y in (-half, half)
        ]
        b.mesh(verts, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], "ys_girder")
    else:
        b.box((x, 0, (rail + high) / 2), (0.124, 2 * half, high - rail), "ys_girder")


def _strap(b, x, y, bottom, top):
    """Merge the fine wire hangers into one narrow strap for the web model."""
    b.face(
        [(x, y - 0.016, bottom), (x, y - 0.016, top), (x, y + 0.016, top), (x, y + 0.016, bottom)],
        "ys_hanger",
    )


def _fold(b, x, a, c, low, r, h, rail):
    """Extrude one folded element. Its ridge points down towards the court."""
    section = [(0, 0), (r, h), (0.74 * r, h), (0, 0.26 * h), (-0.74 * r, h), (-r, h)]
    if b.lod == 2:
        # Preserve both outside faces and all the breaks between lengths.
        verts = [(x + u, y, low + v) for y in (a, c) for u, v in (section[0], section[1], section[5])]
        b.mesh(verts, [(0, 3, 4, 1), (2, 5, 3, 0)], "ys_fold")
        _strap(b, x, (a + c) / 2, low, rail)
        return
    verts = [(x + u, y, low + v) for y in (a, c) for u, v in section]
    faces = [(0, 1, 2, 3), (0, 3, 4, 5), (9, 8, 7, 6), (11, 10, 9, 6)]
    faces.extend((i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6))
    b.mesh(verts, faces, "ys_fold")
    for f in (0.065, 0.5, 0.935):
        y = a + f * (c - a)
        b.box((x, y, low + 0.9 * h), (r * 1.69, 0.04, 0.019), "ys_hanger")
        b.rod((x, y, low + 0.9 * h), (x, y, rail), 0.011, "ys_hanger", n=4 if b.lod else 6)
        if not b.lod:
            b.cylinder((x, y, rail - 0.04), 0.027, 0.10, "frame", n=6)


def _lights(b, x, half, low, high):
    """One gallery-side line of rectangular reflectors aimed down and +X."""
    s, c = sin(radians(31)), cos(radians(31))
    rail = high - 0.19
    b.box((x, 0, high - 0.1), (0.117, 2 * half, 0.2), "ys_girder")
    for j in range(16):
        y = (j - 7.5) * half / 8

        def ring(w, length, d):
            return [
                (x + c * u - s * d, y + v, low - 0.117 + s * u + c * d)
                for u, v in ((-w, -length), (w, -length), (w, length), (-w, length))
            ]

        b.face(ring(0.186, 0.308, -0.003)[::-1], "ys_flood")
        if b.lod == 2:
            _strap(b, x, y, low - 0.12, rail)
            continue
        verts = ring(0.211, 0.332, 0) + ring(0.12, 0.248, 0.167)
        b.mesh(
            verts,
            [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
            "frame",
        )
        for side in (-1, 1):
            v = y + side * 0.204
            b.rod((x, v, low + 0.018), (x, v, rail), 0.016, "ys_hanger", n=6)


def build(b, x0, x1, half, low, high):
    """Append to a yibin_sports._Frame. Low is the bottom of the V folds."""
    _palette(b)
    _deck(b, x0, x1, half, high)
    _steel(b, x0, x1, half, low, high)
    pitch, length = (x1 - x0) / 32, half / 4
    rail = high - 0.081 * (high - low)
    for i in range(32):
        x = x0 + (i + 0.5) * pitch
        _purlin(b, x, half, high, rail)
        # The end columns step in from the corner. Their inclined axes
        # run about 0.38 m inside the roof edge at fold height. Allow
        # 0.45 m radius plus clearance, moving the end hangers as well.
        limit = half - 0.90 if b.lod < 2 and i in (0, 31) else half
        for j in range(-4, 4):
            a = max(-limit, (j + 0.015) * length)
            c = min(limit, (j + 0.985) * length)
            _fold(b, x, a, c, low, 0.12 * pitch, 0.23 * pitch, rail)
    _lights(b, x0 + 6 * pitch, half, low, high)
