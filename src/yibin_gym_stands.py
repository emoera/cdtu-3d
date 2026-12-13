"""S01, northwest gallery facing local +X, in the stowed configuration.

The activity photos show five shallow arcs below a row of upright backs.
Only their front edges and the upper rail are easy to count. Seat pitches,
fixed tiers, landings and door depths are estimates from the court views.
"""

from math import cos, sin, tau
from random import Random

BAY = 3.63
BANKS = ((-11.92, 20, 0.48), (0, 24, 0.50), (11.92, 20, 0.48))
AISLES = ((-17.36, 1.28), (-6.56, 1.12), (6.56, 1.12), (17.36, 1.28))
DECK = 3.06
RISE = 0.32
REAR = DECK + 3 * RISE
CHAIR = "ys_gym_shell"
TRIM = "ys_gym_trim"
RAIL = "ys_gym_rail"


def _finish(mat):
    """Satin plastic, with slight variation where the moulding is handled."""
    if mat.get("soft_fabric"):
        return
    from lookdev import Graph

    mat["soft_fabric"] = True  # Kit.flush interpolates only the chair normals.
    g = Graph(mat.node_tree)
    p = mat.node_tree.nodes.get("Principled BSDF")
    xyz = g.node("TexCoord", -1280, 130).outputs["Object"]
    wear = g.noise(xyz, 3.8, 3.0, -1050, 190, "座壳光泽")
    g.set(p.inputs["Roughness"], g.remap(wear, 0.23, 0.74, 0.22, 0.41, -490, 37))
    fade = g.remap(wear, 0.24, 0.73, 0.92, 1.03, -786, 458)
    island = g.node("NewGeometry", -1280, 910, "单件塑壳").outputs["Random Per Island"]
    shade = g.remap(island, 0, 1, 0.87, 1.04, -1030, 860, "塑壳色差")
    tint = g.op("MULTIPLY", shade, fade, -650, 730)
    g.set(p.inputs["Base Color"], g.mix(mat.diffuse_color, tint, 1.0, -465, 375, "MULTIPLY"))


def _shell(b, x, y, z, width, profile, tilt=0.0):
    """Loft a closed moulding across the seat. Profiles run CCW in XZ."""
    # Tighter spacing where the rounded edges turn back. The shallow
    # arches are seen in silhouette from under the nets in Y32.
    if profile is _folded:
        half = (0.23, 0.45, 0.64, 0.8, 0.91, 0.974, 1) if b.lod == 0 else (0.32, 0.61, 0.82, 0.95, 1)
    else:
        half = (0.42, 0.74, 0.91, 0.978, 1) if b.lod == 0 else (0.64, 0.94, 1)
    stations = tuple(-s for s in reversed(half)) + (0,) + half
    ct, st = cos(tilt), sin(tilt)
    vertices = []
    for t in stations:
        for u, h in profile(abs(t)):
            if tilt:
                # Rotate about the hinge 17 cm behind the centre of the pan.
                u, h = (u + 0.17) * ct - h * st - 0.17, (u + 0.17) * st + h * ct
            vertices.append((x + u, y + t * width / 2, z + h))
    n = len(vertices) // len(stations)
    end = len(vertices) - n
    faces = [tuple(range(n)), tuple(reversed(range(end, end + n)))]
    for k in range(0, end, n):
        for j in range(n):
            a, c = k + j, k + (j + 1) % n
            faces.append((a, a + n, c + n, c))
    b.mesh(vertices, faces, CHAIR)


def _pan(t):
    lip = 0.012 * t * t
    front = 0.222 - 0.049 * t**10
    edge = 0.007 * t**34
    return [
        (-0.19, -0.049 + edge),
        (0.093, -0.047 + edge),
        (front - 0.018, lip - 0.039 + edge),
        (front - 0.004, lip - 0.034 + edge),
        (front, lip - 0.018),
        (front - 0.008, lip - 0.004 - edge),
        (front - 0.031, lip - edge),
        (-0.18, lip - 0.004 - edge),
    ]


def _folded(t):
    # A rolled nose, with daylight under the wings of the folded back.
    crest = 0.158 - 0.060 * t * t - 0.013 * t**8
    nose = 0.191 - 0.056 * t**8
    edge = 0.008 * t**28
    hinge = 0.012 * t * t
    return [
        (-0.174, hinge - 0.020 + edge),
        (-0.134, hinge + 0.011 + edge),
        (nose - 0.048, crest - 0.055 + edge),
        (nose - 0.011, crest - 0.038 + edge),
        (nose, crest - 0.021),
        (nose - 0.005, crest - 0.007 - edge),
        (nose - 0.028, crest - edge),
        (-0.157, 0.063 - edge),
        (-0.21, 0.037),
    ]


def _upright(t):
    height = 0.404 - 0.014 * t * t - 0.042 * t**10
    bow = 0.052 * t * t
    edge = 0.012 * t**34
    return [
        (-0.212, -0.028),
        (-0.163, -0.028),
        (-0.16 + bow - edge, height * 0.30),
        (-0.191 + bow - edge, height * 0.69),
        (-0.227 + bow - edge, height - 0.019),
        (-0.243 + bow, height),
        (-0.272 + bow, height - 0.002),
        (-0.286 + bow + edge, height - 0.019),
        (-0.233 + bow + edge, height * 0.39),
    ]


def _brackets(b, x, y, z, width):
    """Inferred steel webs under the 184 mm overhang beyond the seat rail."""
    # The heel seats into the transverse rail, the top into the pan.
    outline = ((0.029, -0.112), (0.15, -0.06), (0.15, -0.037), (0.029, -0.037))
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    for centre in (y - 0.3 * width, y + 0.3 * width):
        verts = [(x + u, centre + v, z + h) for v in (-0.017, 0.017) for u, h in outline]
        b.mesh(verts, faces, TRIM)


def _chairs(b, x, z, folded=False):
    # Estimated stop tolerance of ±0.8°, repeatable across both detailed models.
    stops = Random(z)
    fit = Random(x)
    for y, count, pitch in BANKS:
        span = count * pitch
        if b.lod == 2:
            # One continuous section per bank in the web model.
            if folded:
                b.box((x, y, z + 0.055), (0.4, span - 0.05, 0.126), CHAIR)
            else:
                b.box((x, y, z), (0.41, span - 0.05, 0.065), CHAIR)
                b.box((x - 0.19, y, z + 0.18), (0.063, span - 0.05, 0.39), CHAIR)
            continue
        b.box((x - 0.057, y, z - 0.085), (0.19, span - 0.13, 0.09), RAIL)
        for i in range(count):
            yc = y + (i - (count - 1) / 2) * pitch
            # Estimate ±4 mm play on the cross rail. Keep pan and back
            # together, leaving 18 mm minimum clear between shells.
            if folded:
                yc += fit.uniform(-0.004, 0.004)
                _brackets(b, x, yc, z, pitch - 0.026)
            _shell(b, x, yc, z, pitch - 0.026, _pan)
            if folded:
                _shell(b, x, yc, z, pitch - 0.026, _folded, stops.uniform(-0.014, 0.014))
            else:
                _shell(b, x, yc, z, pitch - 0.026, _upright)


def _telescopic(b):
    """Overlapping black fascias with the nested stair noses still visible."""
    b.box((2.22, 0, 1.1), (4.44, 36, 2.2), "concrete")
    b.box((4.519, 0, 1.1), (0.158, 36, 2.2), RAIL)
    for row in range(6):
        z = 0.341 + row * 0.286
        x = 4.977 - row * 0.016
        if b.lod == 2:
            b.box(((x + 4.56) / 2, 0, z - 0.056), (x - 4.56, 35.99, 0.119), TRIM)
        else:
            b.box(((x + 4.54) / 2, 0, z - 0.108), (x - 4.54, 35.99, 0.065), TRIM)
        _chairs(b, x, z, folded=row < 5)
        for y, width in AISLES:
            b.box((x - 0.033, y, z - 0.024), (0.474, width - 0.032, 0.275), TRIM)
            if b.lod < 2:
                b.box((x + 0.201, y, z + 0.105), (0.035, width - 0.061, 0.028), "silver")
                b.box((x + 0.192, y, z - 0.048), (0.058, width - 0.093, 0.109), "frame")
                b.box((x + 0.211, y, z + 0.003), (0.028, width - 0.093, 0.015), "silver")


def _front(b):
    """White balcony edge with lower pockets for the aisle railings."""
    b.box((2.285, 0, (DECK + 2.2) / 2), (4.57, 36, DECK - 2.2), "white")
    for y, count, pitch in BANKS:
        b.box((4.745, y, (DECK + 2.2) / 2), (0.35, count * pitch, DECK - 2.2), "white")
    for y, width in AISLES:
        b.box((4.735, y, 2.44), (0.33, width, 0.48), "white")
    top = DECK + 0.976
    bars_per_bay = (10, 6, 1)[b.lod]
    panels = [(y, n * p, DECK) for y, n, p in BANKS]
    panels.extend((y, w, 2.68) for y, w in AISLES)
    for y, width, bottom in panels:
        b.box((4.775, y, bottom + 0.072), (0.061, width, 0.056), RAIL)
        # Wide anchor posts divide each module. Closely spaced pickets
        # continue down into the four notches above the folded stairs.
        bays = round(width / 1.22)
        bars = bars_per_bay * bays
        # The lower panels carry both shared end posts down to the sill.
        # Start each run at its left edge, half a span from the panel centre.
        indices = range(1, bars) if bottom == DECK else range(bars + 1)
        for i in indices:
            yc = y + width * (i / bars - 0.5)
            d = 0.048 if i % bars_per_bay == 0 else 0.018
            b.box((4.775, yc, (bottom + top) / 2), (d, d, top - bottom), RAIL)
    b.box((4.775, 0, top), (0.064, 36, 0.064), RAIL)


def _tiers(b):
    for row in range(3):
        z = DECK + row * RISE
        x = 3.08 - row * 0.8
        # Each slab covers the tiers still to come, up to the rear passage.
        edge = x - 0.4
        b.box((edge / 2, 0, z + RISE / 2), (edge, 36, RISE), "concrete")
        if b.lod == 2:
            for y, count, pitch in BANKS:
                b.box((x - 0.057, y, z + 0.215), (0.18, count * pitch - 0.16, 0.43), RAIL)
        else:
            for y, width in AISLES:
                b.box((edge + 0.2, y, z + RISE / 4), (0.4, width, RISE / 2), "stone")
                for step in range(2):
                    b.box(
                        (edge + 0.373 - step * 0.4, y, z + (step + 1) * RISE / 2 + 0.004),
                        (0.054, width, 0.008),
                        "steel",
                    )
            for y, count, pitch in BANKS:
                for i in range(count // 2):
                    yc = y + (2 * i + 1 - count / 2) * pitch
                    b.box((x - 0.057, yc, z + 0.17), (0.103, 0.071, 0.34), RAIL)
                    b.box((x - 0.057, yc, z + 0.022), (0.311, 0.112, 0.044), "frame")
        _chairs(b, x, z + 0.456)
    b.box((-0.223, 0, REAR - RISE / 2), (0.446, 36, RISE), "concrete")


def _cheek(b, p, q):
    """Solid white stair edge capped by a narrow handrail."""
    x, y, z = p
    u, v, h = q
    # Both flights run along coordinate axes.
    dx = 0.067 if v > y else -0.067 if v < y else 0
    dy = -0.067 if u > x else 0
    side = [(x, y, 0), (u, v, 0), (u, v, h), (x, y, z)]
    vertices = [(a + d * dx, c + d * dy, r) for d in (-1, 1) for a, c, r in side]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    b.mesh(vertices, faces, "white")
    if b.lod < 2:
        b.rod(p, q, 0.031, "silver")


def _ends(b):
    # The glazing sill starts at |Y| = 21.56. Fit the last four treads
    # around the landing, turning onto the court clear of the glazing.
    for sign in (-1, 1):
        turn = 20.36 * sign
        outer = 21.48 * sign
        for i in range(11):
            h = DECK * (16 - i) / 17
            b.box((3.535, sign * (18 + (i + 0.5) * 0.22), h / 2), (1.31, 0.22, h), "stone")
        b.box((3.535, sign * 20.95, 0.45), (1.31, 1.06, 0.9), "stone")
        for i in range(4):
            h = DECK * (4 - i) / 17
            b.box((4.31 + i * 0.24, sign * 20.95, h / 2), (0.24, 1.06, h), "stone")
        for x in (2.813, 4.257):
            _cheek(b, (x, sign * 18, DECK + 0.89), (x, turn, 1.92))
        b.box((2.813, sign * 20.92, 0.96), (0.134, 1.12, 1.92), "white")
        b.box((3.535, outer, 0.96), (1.31, 0.134, 1.92), "white")
        b.box((4.519, sign * 18.067, 3.314), (0.533, 0.134, 1.268), "white")
        for y in (turn, outer):
            _cheek(b, (4.19, y, 1.92), (5.15, y, 1.07))
        if b.lod < 2:
            for i in range(12):
                x = -0.33 + i * 0.277
                z = REAR - RISE * sum(x > t for t in (1.08, 1.88, 2.68))
                top = REAR + 1.04 - max(0, x - 1.08) * 0.4
                b.box((x, sign * 17.94, (z + top) / 2), (0.034, 0.034, top - z), RAIL)
            b.rod((-0.33, sign * 17.94, REAR + 1.04), (1.08, sign * 17.94, REAR + 1.04), 0.028, RAIL)
            b.rod((1.08, sign * 17.94, REAR + 1.04), (2.81, sign * 17.94, REAR + 0.348), 0.028, RAIL)


def _plate(b, y, z):
    """A small illuminated plate above the gallery doors in Y32."""
    from pathlib import Path

    import bpy

    case = "ys_gym_exit"
    name = "ys_gym_legend"
    mat = b.define(name, "#008954", 0.32)
    if not mat.get("printed"):
        tree = mat.node_tree
        ink = tree.nodes.new("ShaderNodeTexImage")
        ink.location = (-450, 330)
        path = Path(__file__).resolve().parents[1] / "assets" / "stationery" / "hall-exit.png"
        ink.image = bpy.data.images.load(str(path), check_existing=True)
        if not ink.image.packed_file:
            ink.image.pack()
        ink.extension = "EXTEND"
        shader = tree.nodes.get("Principled BSDF")
        for channel in ("Base Color", "Emission Color"):
            tree.links.new(ink.outputs["Color"], shader.inputs[channel])
        shader.inputs["Emission Strength"].default_value = 1.6
        mat["printed"] = True
    b.box((-0.034, y, z), (0.036, 0.472, 0.143), case)
    b.b.print_uv[len(b.b.f)] = [(0,0),(1,0),(1,1),(0,1)]
    b.face([(-0.0155, y+dy, z+dz) for dy,dz in
            ((-.232,-.069),(.232,-.069),(.232,.069),(-.232,.069))], name)


def _column(b, y, soffit):
    """Y50 side views show a flared white head above the gallery doors."""
    if b.lod == 2:
        b.cylinder((0.139, y, (REAR + soffit) / 2), 0.519, soffit - REAR, "white", n=8)
        return

    from yibin_gym import FLOOR, HIGH

    # Retain the shaft axis and diameter. The shoulder and narrow lip
    # are inferred from both upward views. Leave the first V fold clear.
    top = soffit - 0.055
    profile = (
        (REAR, 0.503), (REAR, 0.519), (REAR + 0.016, 0.519),
        (top - 0.530, 0.519), (top - 0.437, 0.523), (top - 0.353, 0.537),
        (top - 0.281, 0.566), (top - 0.224, 0.604), (top - 0.202, 0.620),
        (top - 0.185, 0.625), (top - 0.066, 0.625), (top - 0.055, 0.628),
        (top - 0.046, 0.642), (top - 0.038, 0.645), (top - 0.009, 0.645),
        (top, 0.638), (top, 0.610),
    )
    n = 32 if b.lod else 48
    ring = [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    verts = [(0.139 + r * c, y + r * s, z) for z, r in profile for c, s in ring]
    end = len(verts) - n
    faces = [tuple(reversed(range(n))), tuple(range(end, end + n))]
    for start in range(0, end, n):
        for i in range(n):
            a, c = start + i, start + (i + 1) % n
            faces.append((a, c, c + n, a + n))
    paint = "ys_gym_column"
    b.define(paint, "#eeede4", 0.63)["soft_fabric"] = True
    b.mesh(verts, faces, paint)

    # The narrower bearing reaches the underside of the rear girder
    # (yibin_gym_roof._steel) behind the folded ceiling.
    high = HIGH - FLOOR
    flange = high - 0.36 * (high - soffit) - 0.021
    b.box((0.18, y, (top + flange) / 2), (0.292, 0.718, flange - top), "white")


def _doors(b, soffit):
    # The paired windows belong to the raked exterior wall. Leave a clear
    # opening behind each set of doors, including the two side lights.
    # With Y32's low camera, the head projects in front of the
    # upper lights. Keep 2.90 m clear above the rear circulation deck.
    head = 6.92
    span = 7 * BAY
    b.box((0.408, 0, head + 0.401), (1.66, span, 0.802), TRIM)
    b.box((0.417, 0, head - 0.062), (1.672, span, 0.124), RAIL)
    for j in range(-3, 4):
        y = j * BAY
        for side in (-1, 1):
            b.box(
                (-0.214, y + side * (BAY / 2 - 0.273), (head + REAR) / 2), (0.38, 0.546, head - REAR), TRIM
            )
            if b.lod < 2:
                for d in (0.031, 0.879, 1.25):
                    b.box((-0.182, y + side * d, (head + REAR) / 2), (0.12, 0.058, head - REAR), RAIL)
                b.box((-0.051, y + side * 0.112, REAR + 1.086), (0.036, 0.034, 0.526), "silver")
                for h in (0.874, 1.298):
                    b.box((-0.088, y + side * 0.112, REAR + h), (0.089, 0.032, 0.032), "silver")
                    b.box((-0.122, y + side * 0.074, REAR + h), (0.032, 0.096, 0.032), "silver")
        if b.lod < 2:
            for h in (0.046, 2.534):
                b.box((-0.175, y, REAR + h), (0.133, 2.54, 0.088), RAIL)
            b.box((-0.165, y, head - 0.218), (0.24, 2.54, 0.242), TRIM)
            _plate(b, y, head - 0.237)
            for d in (-1, 0, 1):
                b.box((1.245, y + d * BAY / 3, head + 0.401), (0.018, 0.019, 0.794), RAIL)
    for side in (-1, 1):
        b.box((0.16, side * (span / 2 + 21.8) / 2, head + 0.295), (0.676, 21.8 - span / 2, 0.59), "white")
        for j in (1.5, 4.5):
            _column(b, j * BAY * side, soffit)


def build(b, x0, floor, soffit=14.5):
    """x0 is the back of the lower stand. Heights are relative to the court."""
    from yibin_sports import _Frame

    f = _Frame(b, x0, 0, floor)
    shell = f.define(CHAIR, "#eeefeb", 0.418)
    if b.lod < 2:
        _finish(shell)
    f.define(TRIM, "#343941", 0.494, 0.28)
    f.define(RAIL, "#20252c", 0.405, 0.39)
    f.define("ys_gym_exit", "#5aa385", 0.35)
    _telescopic(f)
    _front(f)
    _tiers(f)
    _ends(f)
    _doors(f, soffit)
