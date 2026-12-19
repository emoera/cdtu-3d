"""Lake-facing elevations of two Zhixing residence wings, viewed from the street.

Y22 gives the bay and screen counts. The 2020 street photographs show the
awning section, opening lights and door leaves. Depths and joint spacing
are estimates. The Kit and all materials are supplied by yibin_facades.
"""

from random import Random

# Number of bays, two-storey screens on 3F/4F and on 5F/6F, counted from one.
FRONTS = {
    (76, 25.8): (18, (3, 5), (12, 14, 16)),
    (58.4, 21.51): (17, (13, 15), (3, 5)),
}


def levels(h):
    """Bases and pitches below the white head wall. At 24.8 m it is 2.4 m high."""
    base = 5 * h / 24.8
    pitch = 3.48 * h / 24.8
    return [(0, base)] + [(base + i * pitch, pitch) for i in range(5)]


def _bedroom(f, x, sill, w, h, rng, screened):
    """Recessed fixed lights and a small top-hung vent in the coloured panel."""
    left = x - w / 2
    panel = 0.31 * w
    trim = rng.choice(('cdtuf_screen', 'cdtuf_louver', 'cdtuf_louver'))
    f.box(left + panel / 2, -0.209, sill + h / 2, panel, 0.387, h, trim)
    glass = rng.choice(('glass', 'glass_dark', 'glass', 'glass_dark', 'glass_light'))
    gx, gw = x + panel / 2, w - panel
    f.sheet(gx, -0.33, sill + h / 2, gw, h, glass)
    if f.lod < 2:
        for u in (gx - gw / 2, gx - gw * 0.12, gx + gw * 0.49):
            f.box(u, -0.30, sill + h / 2, 0.052, 0.075, h, 'frame')
        for z in (sill + h * 0.795, sill + h - 0.036):
            f.box(gx, -0.298, z, gw, 0.078, 0.062, 'frame')
        # Diversified recessed curtains and indoor drying silhouettes behind
        # the glazing (never crossing the mullion or using cdtuf_cloth).
        if rng.random() < 0.36:
            from yibin_buildings_detail import dorm_drape
            dorm_drape(f, gx, -0.345, sill + h * 0.56, gw * 0.90, h * 0.62, rng, allow_rack=True)
    if not screened:
        u = left + panel / 2
        z = sill + h * 0.71
        ww, wh = panel * 0.66, 0.366 * h
        f.sheet(u, 0.003, z, ww + 0.09, wh + 0.09, 'cdtuf_gasket')
        lean = rng.choice((0.0, 0.19, 0.31, 0.34)) if f.lod < 2 else 0.0
        z += wh * 0.08
        wh *= 0.84
        f.sheet(u, 0.025, z, ww, wh, 'glass', lean)
        if f.lod == 0:
            f.box(u, 0.025 + lean, z - wh / 2, ww, 0.045, 0.045, 'frame')
            for dx in (-ww / 2, ww / 2):
                f.line((u + dx, 0.025, z + wh / 2), (u + dx, 0.025 + lean, z - wh / 2),
                       0.024, 'frame', 4)
    # Horizontal louvres in three short panels, low enough to leave glazing above.
    rail = 0.302 * h
    if f.lod == 2:
        f.sheet(x, -0.007, sill + rail / 2, w, rail, 'cdtuf_louver')
        return
    f.sheet(x, -0.013, sill + rail / 2, w, rail, 'cdtuf_bronze')
    bars = 7 if f.lod == 0 else 4
    for k in range(bars):
        z = sill + (k + 0.5) * rail / bars
        if f.lod == 0:
            f.box(x, 0.027, z, w, 0.084, 0.059, 'cdtuf_copper')
        else:
            f.sheet(x, 0.054, z, w, 0.098, 'cdtuf_copper')
    for dx in (-w / 6, w / 6):
        f.box(x + dx, 0.041, sill + rail / 2, 0.052, 0.09, rail, 'cdtuf_copper')


def _screen(f, left, sill, w, h):
    """A projecting white frame and continuous vertical fins over two levels."""
    mid = sill + h / 2
    for u in (left, left + w):
        f.box(u, 0.206, mid, 0.128, 0.44, h, 'cdtuf_panel')
    for z in (sill, sill + h):
        f.box(left + w / 2, 0.207, z, w + 0.128, 0.45, 0.134, 'cdtuf_panel')
    fins = 0.39 * w
    if f.lod == 2:
        f.box(left + fins / 2, 0.29, mid, fins, 0.16, h, 'cdtuf_bronze')
    else:
        n = 10 if f.lod == 0 else 7
        for k in range(n):
            f.box(left + fins * (k + 0.5) / n, 0.338, mid, 0.064, 0.16, h, 'cdtuf_copper')


def _upper(f, rows, layout, seed, h):
    count, lower, upper = layout
    span = f.length / count
    pier = span * 0.087
    width = span - pier
    for i, (base, pitch) in enumerate(rows[1:], 1):
        # Same sill and lintel levels as _residence along the two returns.
        sill = base + 0.1645 * pitch
        opening = 0.737 * pitch
        head = sill + opening
        for bottom, top in ((base, sill), (head, base + pitch)):
            f.box(0, -0.19, (top + bottom) / 2, f.length, 0.43, top - bottom, 'cdtuf_panel')
        for j in range(count + 1):
            edge = j in (0, count)
            u = (j - count / 2) * span
            if edge:
                u += pier / 4 if j == 0 else -pier / 4
            f.box(u, -0.193, sill + opening / 2, pier / 2 if edge else pier,
                  0.42, opening, 'cdtuf_panel')
        for j in range(1, count + 1):
            x = (j - 0.5 - count / 2) * span
            screened = (i in (2, 3) and j in lower) or (i in (4, 5) and j in upper)
            rng = Random(f'{seed}/street/{i}/{j}')
            _bedroom(f, x, sill, width, opening, rng, screened)
            if screened and i in (2, 4):
                _screen(f, x - width / 2, sill, width, pitch + opening)
    start = sum(rows[-1])
    f.box(0, -0.198, (start + h) / 2, f.length, 0.426, h - start, 'cdtuf_panel')


def _level_eave(f, n, height):
    """Simpler ground-floor window line partly obscured by the trees in Y22."""
    w = f.length
    left = -w / 2
    span = w / n
    head = height * 0.75
    f.box(0, -0.19, (height + head) / 2, w, 0.425, height - head, 'cdtuf_panel')
    f.box(0, 0.089, head, w, 0.44, 0.278, 'cdtuf_bronze')
    f.box(0, -0.193, 0.171, w, 0.412, 0.342, 'stone')
    for j in range(n):
        u = left + (j + 0.5) * span
        f.sheet(u, -0.315, (head + 0.32) / 2, span, head - 0.32,
                'glass_dark' if j % 4 != 1 else 'glass')
        if f.lod < 2:
            f.box(u, -0.259, head / 2, 0.077, 0.11, head, 'frame')
            f.box(u, -0.248, head - 0.88, span, 0.09, 0.076, 'frame')
    for j in range(n + 1):
        u = left + j * span
        if j in (0, n):
            u += 0.079 if j == 0 else -0.079
        f.box(u, -0.18, head / 2, 0.158 if j in (0, n) else 0.316, 0.43, head, 'cdtuf_panel')


def _door_pair(f, u, width, bottom, top):
    """Two outward-open leaves in the photographed entrance near the east end."""
    for sign in (-1, 1):
        jamb = u + sign * width
        free = u + sign * width * 0.61
        depth = width * 0.92
        # Order both faces toward the pavement when the doors swing open.
        corners = [(jamb, 0), (free, depth)]
        if sign == 1:
            corners.reverse()
        f.b.face([f.pt(*xy, bottom) for xy in corners] +
                 [f.pt(*xy, top) for xy in reversed(corners)], 'glass_dark')
        for x, y in corners:
            f.box(x, y, (top + bottom) / 2, 0.06, 0.06, top - bottom, 'frame')
        for z in (bottom, top):
            f.line((jamb, 0, z), (free, depth, z), 0.045, 'frame', 4)
        f.box(free - sign * 0.067, depth - 0.06, (top + bottom) / 2,
              0.033, 0.034, (top - bottom) * 0.79, 'silver')
        if f.lod == 0:
            for z in (bottom + 0.42, top - 0.42):
                f.box(free - sign * 0.022, depth - 0.06, z, 0.111, 0.023, 0.024, 'steel')


def _shop(f, left, right, head, opened):
    """Glazed sidelights, centre doors and a horizontal timber header."""
    u, width = (left + right) / 2, right - left
    bottom, top = 0.091, head - 0.53
    mid = (bottom + top) / 2
    n = max(4, 2 * round(width / 2.09))
    leaf = width / n
    opened = opened and f.lod < 2
    if opened:
        f.sheet(u, -0.31, mid, 2 * leaf + 0.09, top - bottom, 'cdtuf_gasket')
        for sign in (-1, 1):
            f.sheet(u + sign * (width / 4 + leaf / 2), -0.054, mid,
                    width / 2 - leaf, top - bottom, 'glass_dark')
        _door_pair(f, u, leaf, bottom + 0.022, top - 0.018)
        f.box(u, 0.56, bottom + 0.003, 2.17 * leaf, 1.1, 0.012, 'red')
    else:
        f.sheet(u, -0.054, mid, width, top - bottom, 'glass_dark')
    f.box(u, -0.113, (top + head) / 2, width, 0.391, head - top, 'cdtuf_louver')
    for z in (bottom, top):
        f.box(u, -0.021, z, width, 0.14, 0.076, 'cdtuf_gasket')
    for i in range(n + 1):
        if opened and i == n // 2:
            continue
        x = left + leaf * i
        if f.lod == 2:
            f.sheet(x, 0.012, mid, 0.098, top - bottom, 'frame')
        else:
            f.box(x, -0.022, mid, 0.079, 0.15, top - bottom, 'cdtuf_gasket')
    if f.lod < 2 and not opened:
        for sign in (-1, 1):
            x = u + sign * 0.11
            f.box(x, 0.078, mid, 0.033, 0.037, (top - bottom) * 0.79, 'silver')
            if f.lod == 0:
                for z in (mid - 0.71, mid + 0.71):
                    f.box(x, 0.017, z, 0.027, 0.132, 0.027, 'steel')
    if f.lod == 0:
        for i in range(1, 6):
            f.sheet(u, 0.086, top + (head - top) * i / 6, width, 0.013, 'cdtuf_bronze')


def _awning(f, left, right, depth, height, entrance):
    """The brown soffit rises from the door heads to the stone-clad drip edge."""
    u, w = (left + right) / 2, right - left
    head, lip = 0.66 * height, height - 0.33
    back = 0.075
    f.box(u, (depth - 0.4) / 2, (height + lip) / 2, w, depth + 0.4, height - lip, 'stone')
    f.sheet(u, depth, (head + lip) / 2, w, lip - head, 'cdtuf_bronze', back - depth)
    if f.lod < 2:
        n = round(w / 1.07)
        for i in range(1, n):
            x = left + i * w / n
            f.sheet(x, depth + 0.005, (head + lip) / 2, 0.024, lip - head,
                    'cdtuf_cloth', back - depth)
            f.sheet(x, depth + 0.006, (height + lip) / 2, 0.016, height - lip, 'steel')
    vent = w / 8
    f.box(left + vent / 2, -0.199, head / 2, vent, 0.398, head, 'cdtuf_shadow')
    slats = (23, 12, 5)[f.lod]
    for i in range(slats):
        z = (i + 0.5) * head / slats
        if f.lod == 0:
            f.box(left + vent / 2, 0.052, z, vent, 0.101, 0.091, 'cdtuf_louver')
        else:
            f.sheet(left + vent / 2, 0.055, z, vent, 0.62 * head / slats, 'cdtuf_louver')
    divider = u + vent / 2
    f.box(left + vent, -0.127, head / 2, 0.111, 0.515, head, 'cdtuf_copper')
    f.box(divider, -0.12, head / 2, 0.481, 0.549, head, 'cdtuf_copper')
    _shop(f, left + vent, divider - 0.23, head, entrance)
    _shop(f, divider + 0.23, right, head, False)


def _pier(f, left, right, depth, height):
    """Stone facing, with joints returning along the recesses on either side."""
    u, w = (left + right) / 2, right - left
    f.box(u, (depth - 0.4) / 2, height / 2, w, depth + 0.4, height, 'concrete')
    if f.lod == 2:
        return
    courses = 5
    for i in range(1, courses):
        z = i * height / courses
        f.sheet(u, depth + 0.005, z, w, 0.012, 'cdtuf_ceiling')
        if f.lod == 0:
            f.box(u, depth / 2, z, w + 0.009, depth, 0.01, 'cdtuf_ceiling')
    n = max(1, round(w / 0.93))
    for i in range(1, n):
        f.sheet(left + i * w / n, depth + 0.006, height / 2, 0.014, height, 'cdtuf_ceiling')


def _stores(f, count, height):
    """Four awnings of about four bays each. The last two bays return to grey stone."""
    span = f.length / count
    start = -f.length / 2
    depth = 2.16
    f.box(0, (depth - 0.31) / 2, 0.045, f.length, depth + 0.52, 0.09, 'stone')
    _pier(f, start, start + 0.55, depth, height)
    for j in range(4):
        left = start + 4 * j * span
        right = left + 4 * span
        _awning(f, left + 0.55, right - 0.55, depth, height, j == 3)
        _pier(f, right - 0.55, right + 0.55, depth, height)
    _pier(f, right + 0.55, f.length / 2, 0.11, height)


def build(f, depth, pitch, n, seed):
    """Replace only side 2 of the two six-storey wings with photo coverage."""
    # Inventory dimensions are in centimetre increments (189 is 58.397 m
    # in site.json). Round only the lookup key, never the wall or bay size.
    layout = FRONTS.get((round(f.length, 2), round(depth, 2)))
    if not layout or n != 6:
        return False
    h = pitch * n
    rows = levels(h)
    _upper(f, rows, layout, seed, h)
    if f.length == 76:
        _stores(f, layout[0], rows[0][1])
    else:
        _level_eave(f, layout[0], rows[0][1])
    return True
