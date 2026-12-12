"""S01, northwest gallery facing local +X, in the stowed configuration.

The activity photos show five shallow arcs below a row of upright backs.
Only their front edges and the upper rail are easy to count. Seat pitches,
fixed tiers, landings and door depths are estimates from the court views.
"""

BAY = 3.63
BANKS = ((-11.92, 20, 0.48), (0, 24, 0.50), (11.92, 20, 0.48))
AISLES = ((-17.36, 1.28), (-6.56, 1.12), (6.56, 1.12), (17.36, 1.28))
DECK = 3.06
RISE = 0.32
REAR = DECK + 3 * RISE
CHAIR = "ys_gym_shell"
TRIM = "ys_gym_trim"
RAIL = "ys_gym_rail"


def _shell(b, x, y, z, width, profile):
    """Loft the moulding across the seat. Profiles run CCW in XZ."""
    stations = (-1, -0.93, -0.69, 0, 0.69, 0.93, 1) if b.lod == 0 else (-1, -0.8, 0, 0.8, 1)
    vertices = [(x + u, y + t * width / 2, z + h) for t in stations for u, h in profile(abs(t))]
    n = len(vertices) // len(stations)
    end = len(vertices) - n
    faces = [tuple(range(n)), tuple(reversed(range(end, end + n)))]
    for k in range(0, end, n):
        for j in range(n):
            a, c = k + j, k + (j + 1) % n
            faces.append((a, a + n, c + n, c))
    b.mesh(vertices, faces, CHAIR)


def _pan(t):
    lip = 0.016 * t * t
    front = 0.222 - 0.038 * t**8
    return [
        (-0.19, -0.051),
        (front - 0.031, -0.047),
        (front, -0.028),
        (front - 0.01, lip),
        (0.132, lip + 0.005),
        (-0.18, lip - 0.005),
    ]


def _folded(t):
    # A folded back makes the shallow arch above the horizontal seat lip.
    crest = 0.173 - 0.07 * t * t - 0.034 * t**8
    nose = 0.179 - 0.039 * t**8
    return [
        (-0.174, -0.012),
        (nose, crest - 0.046),
        (nose + 0.012, crest - 0.023),
        (nose - 0.03, crest),
        (-0.19, 0.09 - 0.022 * t * t),
        (-0.22, 0.043),
    ]


def _upright(t):
    height = 0.404 - 0.014 * t * t - 0.042 * t**9
    bow = 0.052 * t * t
    return [
        (-0.212, -0.028),
        (-0.163, -0.028),
        (-0.18 + bow, height * 0.53),
        (-0.227 + bow, height - 0.019),
        (-0.245 + bow, height),
        (-0.284 + bow, height - 0.006),
        (-0.286 + bow, height - 0.045),
    ]


def _chairs(b, x, z, folded=False):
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
            _shell(b, x, yc, z, pitch - 0.026, _pan)
            _shell(b, x, yc, z, pitch - 0.026, _folded if folded else _upright)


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
        for i in range(bars):
            yc = y + width * i / bars
            d = 0.048 if i % bars_per_bay == 0 else 0.018
            b.box((4.775, yc, (bottom + top) / 2), (d, d, top - bottom), RAIL)
    b.box((4.775, 18, (2.68 + top) / 2), (0.048, 0.048, top - 2.68), RAIL)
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
            b.box((-0.034, y, head - 0.237), (0.036, 0.472, 0.143), "ys_gym_exit")
            for d in (-1, 0, 1):
                b.box((1.245, y + d * BAY / 3, head + 0.401), (0.018, 0.019, 0.794), RAIL)
    for side in (-1, 1):
        b.box((0.16, side * (span / 2 + 21.8) / 2, head + 0.295), (0.676, 21.8 - span / 2, 0.59), "white")
        for j in (1.5, 4.5):
            y = j * BAY * side
            b.cylinder((0.139, y, (REAR + soffit) / 2), 0.519, soffit - REAR, "white", n=(32, 20, 8)[b.lod])


def build(b, x0, floor, soffit=14.5):
    """x0 is the back of the lower stand. Heights are relative to the court."""
    from yibin_sports import _Frame

    f = _Frame(b, x0, 0, floor)
    f.define(CHAIR, "#eeefeb", 0.418)
    f.define(TRIM, "#343941", 0.494, 0.28)
    f.define(RAIL, "#20252c", 0.405, 0.39)
    f.define("ys_gym_exit", "#5aa385", 0.35)
    _telescopic(f)
    _front(f)
    _tiers(f)
    _ends(f)
    _doors(f, soffit)
