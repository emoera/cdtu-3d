"""S01 side glazing. All rake is measured along the court hall's X axis.

The two local wall frames face opposite ways. Rib tops on both walls
lead their feet towards the display wall, so mirror their local X values.
The curtain-wall estimates do not constrain the load-bearing columns.
"""

PITCH = 2.00
RAKE = 0.275
HALF_WIDTH = 24.60
HEAD = 21.16
SILL = 4.95
Z0 = 5.10
TRANSOMS = tuple(3.18 * j for j in range(1, 5))
BACK = 25.5 - HALF_WIDTH
FRONT = BACK - 0.042


def clip(poly, distance):
    """Keep the nonnegative half-plane; remove repeated end vertices."""
    new = []
    for a, b in zip(poly[-1:] + poly[:-1], poly):
        p, q = distance(*a), distance(*b)
        if p * q < 0:
            new.append(tuple(u + (v - u) * p / (p - q) for u, v in zip(a, b)))
        if q >= 0:
            new.append(b)
    return new


def prism(wall, poly, offset, depth, material):
    # Local XZ is counter-clockwise when looking from the street.
    count = len(poly)
    if count < 3:
        return
    points = [(x, t, z) for t in (offset, offset + depth) for x, z in poly]
    faces = [tuple(range(count)), tuple(reversed(range(count, count * 2)))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, i + count, j + count, j))
    wall.mesh(points, faces, material)


def axis(j, z):
    return PITCH * j + RAKE * (z - Z0)


def blades(wall, side, span, ground):
    outer = [
        (-span(ground), ground),
        (span(ground), ground),
        (span(HEAD), HEAD),
        (-span(HEAD), HEAD),
    ]
    # One casing for both the exterior blade and the interior pressure plate.
    # Clip individual rims against the two splayed end returns, never through
    # the roof. The meeting faces are in the extrusion rather than on the glass.
    for j in range(-19, 20):

        def body(half, inset, depth, material):
            poly = outer[:]
            for s in (-1, 1):
                poly = clip(poly, lambda x, z: half + s * (x - side * axis(j, z)))
            # Leave the entrance and its canopy clear. Carry the other ribs
            # down into the ground storey as seen to the left of the court.
            if min(abs(axis(j, ground)), abs(axis(j, SILL))) < 6.03:
                poly = clip(poly, lambda x, z: z - 4.22)
            prism(wall, poly, inset, depth, material)

        body(0.395, FRONT - 0.144, 0.150, "frame")
        body(0.393, BACK - 0.011, 0.119, "s01_frame")
        if wall.lod < 2:
            body(0.023, FRONT - 0.160, 0.029, "silver")


def skin(wall, side, span, ground, glass):
    def panel(low, high, inset, depth, material):
        prism(
            wall,
            [
                (-span(low), low),
                (span(low), low),
                (span(high), high),
                (-span(high), high),
            ],
            inset,
            depth,
            material,
        )

    # Thin architectural glazing, with the same dimensions inside and out.
    panel(SILL, HEAD, FRONT, BACK - FRONT, glass)
    blades(wall, side, span, ground)
    for height in TRANSOMS:
        z = Z0 + height - 0.0575
        panel(z, z + 0.115, FRONT - 0.14, 0.154, "frame")
        panel(z + 0.005, z + 0.109, BACK - 0.009, 0.123, "s01_frame")
    # A spandrel covers the edge of the occupied slab. The lower level
    # remains an estimate. Keep the original recessed centre doors visible
    # through a real opening rather than covering them with continuous glass.
    lower = 4.18
    panel(lower, SILL + 0.012, FRONT - 0.088, 0.357, "frame")
    for s in (-1, 1):
        opening = 4.64
        shell = [
            (s * opening, ground),
            (s * span(ground), ground),
            (s * span(lower), lower),
            (s * opening, lower),
        ]
        if s < 0:
            shell.reverse()
        prism(wall, shell, FRONT, BACK - FRONT, "glass_dark")
        wall.box(
            (s * (opening + 0.055), 2.073, (ground + lower) * 0.5),
            (0.115, 2.531, lower - ground),
            "frame",
        )
        for z in (0.27, 3.23):
            w = span(z) - opening
            wall.box(
                (s * (opening + w / 2), FRONT - 0.05, z), (w, 0.124, 0.104), "frame"
            )
