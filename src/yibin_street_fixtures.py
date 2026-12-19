"""Street fire hydrants and the speed bump in front of the gymnasium.

The model follows a December 2026 photo of the hydrant beside the road in
front of the gymnasium. Positions are rule-based, not surveyed: hydrants
sit on the verge beside a street lamp that stands within 9 m of a yellow
centre line, 2.2 m along the road from the lamp. The 110 m separation between chosen lamps
only thins repeated geometry. It cannot establish code compliance.

Call place(plan) once, before the props are instanced. It only appends rows,
so the order and seeds of existing props do not change.

bumps(plan, col, lod) adds the rubber speed bump that the same photo shows
across the road at the gymnasium's street end. Its module size (0.5 m long,
0.35 m wide, 50 mm high) is the common rubber unit, an estimate rather than
a measurement.
"""
from math import atan2, cos, hypot, radians, sin

from campuskit import Kit

SPACING = 110.0
ALONG = 2.2
CLEAR = 0.9


def _clear(x, y, taken, r=CLEAR):
    return all(hypot(x - u, y - v) >= r for u, v in taken)


def hydrants(plan):
    props = plan['props']
    lines = [m for m in plan['markings'] if m[5] == 'yellowline']
    taken = [(p[1], p[2]) for p in props]
    chosen, rows = [], []
    for kind, x, y, z, a, s, level, seed in list(props):
        if kind != 'lamp' or not lines:
            continue
        near = min(lines, key=lambda m: (m[0] - x) ** 2 + (m[1] - y) ** 2)
        gap = hypot(near[0] - x, near[1] - y)
        if gap < 1e-6 or gap > 9.0:
            continue
        t = radians(a)
        # Lamp arms point along local -Y, towards the carriageway.
        fwd = (sin(t), -cos(t))
        if (fwd[0] * (near[0] - x) + fwd[1] * (near[1] - y)) / gap < 0.7:
            continue
        if any(hypot(x - u, y - v) < SPACING for u, v in chosen):
            continue
        for sign in (1, -1):
            hx, hy = x + sign * ALONG * cos(t), y + sign * ALONG * sin(t)
            if _clear(hx, hy, taken):
                rows.append(['hydrant', round(hx, 3), round(hy, 3), z, a, 1, 1, 0])
                taken.append((hx, hy))
                chosen.append((x, y))
                break
    return rows


def place(plan):
    rows = hydrants(plan)
    plan['props'].extend(rows)
    return len(rows)


# Centre line dashes either side of the gymnasium's street end (S01), the
# carriageway half width there, and the road deck height, all read from
# data/yibin/site.json and the built scene.
GYM_ROAD = ((-201.943, 113.379), (-197.161, 119.792))
GYM_END = (-209.7, 122.9)
HALF_WIDTH = 3.92
DECK = 0.074
UNIT, WIDE, HIGH = 0.5, 0.35, 0.05
# Half profile across the bump, from the edge to the crown.
PROFILE = ((WIDE / 2, 0.0), (0.11, 0.034), (0.045, HIGH))


def _bump_line():
    (x0, y0), (x1, y1) = GYM_ROAD
    length = hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    t = (GYM_END[0] - x0) * ux + (GYM_END[1] - y0) * uy
    return (x0 + ux * t, y0 + uy * t), (ux, uy), (-uy, ux)


def bumps(plan, col, lod):
    """One crossing of alternating yellow and black modules, kerb to kerb."""
    b = Kit("宜宾 · 体育馆门前减速带", col, lod=lod)
    b.define("ys_bump_yellow", "#d6a226", .52)
    b.define("ys_bump_black", "#1c1c1b", .83)
    (cx, cy), (ux, uy), (nx, ny) = _bump_line()
    count = round(2 * HALF_WIDTH / UNIT)
    step = 2 * HALF_WIDTH / count
    half = [(-a, h) for a, h in PROFILE] + [(a, h) for a, h in reversed(PROFILE)]
    for k in range(count):
        lo = -HALF_WIDTH + k * step + 0.006
        hi = lo + step - 0.012
        verts = []
        for s in (lo, hi):
            for a, h in half:
                verts.append((cx + nx * s + ux * a, cy + ny * s + uy * a, DECK + h))
        m = len(half)
        faces = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
        faces += [tuple(reversed(range(m))), tuple(range(m, 2 * m))]
        b.mesh(verts, faces, "ys_bump_yellow" if k % 2 else "ys_bump_black")
        if lod < 2 and k % 2:
            # Two reflector beads on each yellow module.
            for a in (-0.06, 0.06):
                q = (lo + hi) / 2
                b.box((cx + nx * q + ux * a, cy + ny * q + uy * a, DECK + HIGH),
                      (.05, .03, .012), "white", atan2(ny, nx))
    b.flush()
    return count
