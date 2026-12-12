"""Recessed garden at the southwest end of the Y03 activity-centre wing.

All offsets are local metres, X inward, Y towards the gym, Z relative to the
upper walk. Only the 9 m separation is from the architect's description.
The offline plan compiler imports these offsets without loading Blender.
"""

from math import ceil, pi, tau
from random import Random

SIZE = (41, 26, 10)
END = -SIZE[0] / 2
BACK = END + 3.70
WALL = BACK - 9.0
SIDE = 12.20
# Cut through both surfaces within the width of the retaining walls.
CUT = (WALL - 0.19, -SIDE - 0.19, BACK + 0.13, SIDE + 0.19)
TREE = (-31.25, 4.85)
FLOOR = -4.16
DECK = END - 0.10
FLIGHT = 13
GOING = 0.32
MID = 1.46
TOP = 1.15
START = SIDE - TOP - 2 * FLIGHT * GOING - MID
STAIR = WALL + 0.72


def planting():
    """Positions relative to the wing. Keep the open risers clear on the right."""
    rng = Random(31033)
    for x, ya, yb in [(WALL + 0.77, -11.34, START - 2.42), (WALL + 2.15, START + 2.15, SIDE - 0.98)]:
        n = round((yb - ya) / 1.31)
        for j in range(n + 1):
            yield x + rng.uniform(-0.08, 0.08), ya + j * (yb - ya) / n, rng.uniform(0.59, 0.78)


def _rail(b, a, c, *, stair=False, skip_start=False):
    """Dark square posts with open horizontal wires. Endpoints are foot levels."""
    x, y, z = a
    dx, dy, dz = (v - u for u, v in zip(a, c))
    n = ceil((dx * dx + dy * dy) ** 0.5 / 1.23)
    for i in range(int(skip_start), n + 1):
        t = i / n
        foot = z + dz * t
        embed = 0.17 if stair else 0.02
        b.box((x + dx * t, y + dy * t, foot + (1.08 - embed) / 2), (0.037, 0.037, 1.08 + embed), 'frame')
    for h in (0.49, 1.08) if b.lod == 2 else (0.21, 0.39, 0.56, 0.73, 0.90, 1.08):
        b.rod(
            (x, y, z + h),
            (x + dx, y + dy, z + dz + h),
            0.023 if h > 1 else 0.008,
            'frame' if h > 1 else 'steel',
            n=4,
        )


def _stair(b):
    rise = -FLOOR / (2 * FLIGHT)
    length = FLIGHT * GOING
    foot = START
    # Pair steel stringers with the open risers. Each flight joins
    # the next landing at the same level as its final tread.
    for z, landing in ((FLOOR, MID), (FLOOR / 2, TOP)):
        end = foot + length
        level = z + rise * FLIGHT
        for j in range(FLIGHT):
            b.box(
                (STAIR, foot + (j + 0.5) * GOING, z + (j + 1) * rise - 0.036),
                (1.32, GOING - 0.008, 0.072),
                'steel',
            )
        b.box((STAIR, end + landing / 2, level - 0.066), (1.32, landing, 0.132), 'frame')
        for x in (STAIR - 0.60, STAIR + 0.60):
            edge = end + landing
            if level == 0 and x > STAIR:
                edge += 0.17
            pair = [(x, foot, z), (x, end, level), (x, edge, level)]
            # Offset the top of the web to meet the underside of each tread.
            verts = [
                (x + offset, y, h + dh)
                for offset in (-0.036, 0.036)
                for y, h, dh in (
                    (foot, z, -0.26),
                    (end, level, -0.26),
                    (end, level, -0.048),
                    (foot, z, -0.048),
                )
            ]
            b.mesh(
                verts,
                [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
                'frame',
            )
            _rail(b, pair[0], pair[1], stair=True, skip_start=z != FLOOR)
            _rail(b, pair[1], pair[2], skip_start=True)
            b.box(
                (x, end + landing - 0.085, (FLOOR + level - 0.12) / 2),
                (0.097, 0.097, level - FLOOR - 0.12),
                'frame',
            )
        foot = end + landing


def _walls(b):
    mid = (WALL + BACK) / 2
    height = -FLOOR + 0.13
    z = -0.075 - height / 2
    b.box((WALL - 0.17, 0, z), (0.34, 2 * SIDE, height), 'concrete')
    b.box((WALL - 0.17, 0, -0.034), (0.39, 2 * SIDE - 0.04, 0.086), 'stone')
    _rail(b, (WALL - 0.17, -SIDE - 0.17, 0), (WALL - 0.17, SIDE + 0.17, 0))
    for sign in (-1, 1):
        y = sign * (SIDE + 0.17)
        b.box((mid - 0.075, y, z), (9.53, 0.34, height), 'concrete')
        b.box((mid - 0.075, y, -0.042), (9.53, 0.38, 0.086), 'stone')
        start = WALL - 0.17 if sign < 0 else STAIR + 0.60
        _rail(b, (start, y, 0), (END, y, 0), skip_start=True)
    if b.lod == 2:
        return
    # The masonry has seven courses in the head-on photograph 031.
    for i in range(1, 7):
        h = FLOOR + (-0.075 - FLOOR) * i / 7
        b.box((WALL, 0, h), (0.006, 2 * SIDE, 0.012), 'steel')
        for sign in (-1, 1):
            b.box((mid, sign * SIDE, h), (9.0, 0.006, 0.012), 'steel')
    for i in range(1, 20):
        b.box((WALL, (i / 10 - 1) * SIDE, FLOOR / 2), (0.005, 0.011, -FLOOR), 'steel')
    for i in range(1, 8):
        for sign in (-1, 1):
            b.box((WALL + i * 9 / 8, sign * SIDE, FLOOR / 2), (0.011, 0.005, -FLOOR), 'steel')


def _gravel(b):
    m = b.define('court_gravel', '#777578', 0.88)
    if b.lod == 2:
        return
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return

    def node(name, x, y):
        n = nt.nodes.new('ShaderNode' + name)
        n.location = (x, y)
        return n

    coord = node('TexCoord', -990, 200)
    pebbles = node('TexVoronoi', -770, 200)
    pebbles.inputs['Scale'].default_value = 39.0
    ramp = node('ValToRGB', -515, 320)
    ramp.color_ramp.elements[0].color = (0.049, 0.043, 0.05, 1.0)
    ramp.color_ramp.elements[1].color = (0.42, 0.417, 0.39, 1.0)
    bump = node('Bump', -220, -70)
    bump.invert = True
    bump.inputs['Distance'].default_value = 0.017
    bump.inputs['Strength'].default_value = 0.67
    link = nt.links.new
    link(coord.outputs['Object'], pebbles.inputs['Vector'])
    link(pebbles.outputs['Color'], ramp.inputs['Fac'])
    link(ramp.outputs['Color'], p.inputs['Base Color'])
    link(pebbles.outputs['Distance'], bump.inputs['Height'])
    link(bump.outputs['Normal'], p.inputs['Normal'])


def _floor(b):
    _gravel(b)
    b.box(((WALL + BACK) / 2, 0, FLOOR - 0.144), (9.12, 2 * SIDE + 0.04, 0.22), 'court_gravel')
    n = 1 if b.lod == 2 else 164
    for i in range(n):
        b.box(
            ((DECK + BACK) / 2, (2 * (i + 0.5) / n - 1) * SIDE, FLOOR - 0.035),
            (BACK - DECK, 2 * SIDE / n - 0.005, 0.07),
            'wood',
        )
    # An L of staggered paving slabs runs down the loose gravel, then
    # turns towards the foot of the stair at its northwest end.
    b.box((STAIR, START - 0.60, FLOOR - 0.052), (1.46, 1.20, 0.105), 'paving')
    for i in range(12):
        y = START - 0.17 - i * 0.97
        for j in range(4):
            b.box((WALL + 2.32 + 0.32 * j, y - 0.32 * (j % 2), FLOOR - 0.034), (0.263, 0.86, 0.067), 'paving')
    for i in range(3):
        b.box((WALL + 1.811, START - 0.22 - 0.348 * i, FLOOR - 0.035), (0.655, 0.26, 0.071), 'paving')
    for i in range(4):
        b.box((WALL + 4.32, START - 10.71 - i * 0.32, FLOOR - 0.036), (1.65, 0.264, 0.072), 'paving')
    for x, w, ya, yb in ((WALL + 0.80, 1.60, -SIDE, START - 1.43), (WALL + 2.14, 1.38, START + 1.4, SIDE)):
        b.box((x, (ya + yb) / 2, FLOOR), (w, yb - ya, 0.16), 'grass')
        if b.lod == 2:
            continue
        rng = Random(318)
        for _ in range(round((72 if b.lod else 147) * (yb - ya))):
            u, v = x + rng.uniform(-w * 0.44, w * 0.44), rng.uniform(ya, yb)
            for _ in range(3):
                d, e = rng.uniform(-0.19, 0.19), rng.uniform(-0.18, 0.18)
                b.face(
                    [
                        (u - e * 0.14, v + d * 0.14, FLOOR + 0.071),
                        (u + e * 0.14, v - d * 0.14, FLOOR + 0.071),
                        (u + d, v + e, FLOOR + rng.uniform(0.17, 0.38)),
                    ],
                    'grass',
                )


def _end_wall(b, f):
    # A stone end screen stands in front of the hall. Recess the dark letter
    # slot into the screen, and carry the upper floor over the timber deck.
    h = SIZE[2]
    f.box(0, -0.893, (h + 1.40) / 2, 26, 1.82, h - 1.40, 'cdtuf_panel')
    f.box(0, -0.91, -0.327, 26, 1.82, 0.825, 'cdtuf_panel')
    f.box(0, -2.7, -0.485, 2 * SIDE, 2.1, 0.51, 'cdtuf_ceiling')
    f.box(0, -0.70, 0.72, 25.6, 0.16, 1.41, 'glass_dark')
    for sign in (-1, 1):
        f.box(sign * 12.27, -0.91, 0.74, 1.46, 1.82, 1.325, 'cdtuf_panel')
        f.box(sign * 12.59, -2.76, -0.31, 0.81, 1.96, 0.615, 'cdtuf_ceiling')
    for i in range(-8, 9):
        f.box(1.35 * i, -0.59, 0.74, 0.048, 0.12, 1.34, 'frame')
    f.box(0, -0.034, 0.106, 23.10, 0.238, 0.052, 'steel')
    b.text('STUDENT ACTIVITY CENTER', (END + 0.045, 0, 0.84), 1.99, 'silver', rot=-pi / 2, depth=0.16)
    if b.lod < 2:
        for i in range(1, 14):
            f.box(0, 0.018, 1.40 + (h - 1.4) * i / 14, 26, 0.005, 0.009, 'stone')
        for i in range(-10, 11):
            f.box(i * 1.22, 0.018, (h + 1.4) / 2, 0.009, 0.005, h - 1.4, 'stone')
    # The Y03 lower facade is set back from the upper storey. Only the
    # raised apron of this wing is lowered. The lake shore remains separate.
    depth = END - BACK
    height = -FLOOR - 0.73
    center = FLOOR + height / 2
    f.box(0, depth - 0.39, FLOOR / 2, 2 * SIDE + 0.20, 0.35, -FLOOR + 0.26, 'cdtuf_shadow')
    for i in range(16):
        u = (i - 7.5) * SIDE / 8
        f.sheet(u, depth, center, SIDE / 8, height, 'glass_dark' if i % 3 else 'glass')
        if b.lod < 2 and i in (5, 6, 11, 12):
            handle = u + (0.69 if i in (5, 11) else -0.69)
            f.box(handle, depth + 0.092, FLOOR + 1.11, 0.031, 0.074, 0.65, 'silver')
            for h in (0.87, 1.35):
                f.box(handle, depth + 0.045, FLOOR + h, 0.033, 0.105, 0.032, 'silver')
    for i in range(17):
        f.box((i - 8) * SIDE / 8, depth + 0.018, center, 0.062, 0.092, height, 'frame')
    for z in (FLOOR + 0.046, FLOOR + 2.49, -0.76):
        f.box(0, depth + 0.011, z, 2 * SIDE, 0.11, 0.075, 'frame')


def _fig(b):
    """Retained fig in Y03 006, 032, 033 and 035. Keep the original crown."""
    from math import cos, exp, sin

    from mathutils.geometry import interpolate_bezier

    from botany import Plant, UP, axis
    from campuskit import Kit

    class Fig(Plant):
        # Fractions of full height, basal radii and outward bend of the low leaders.
        # In 006 and the April 2021 construction views the first heavy lateral
        # fork starts at roughly a sixth of the height of the tree.
        leaders = (
            (0.205, 0.172, 0.15), (0.167, 0.224, 0.39), (0.191, 0.213, 0.21),
            (0.287, 0.131, 0.13), (0.233, 0.172, 0.19),
        )

        def _stem(self, knots, radii):
            # One undulating bark surface from below ground to the top leader.
            # Vary each buttress's direction, reach, breadth, height and sweep.
            rng = Random(332)
            ribs = [
                (
                    (i + rng.uniform(-0.28, 0.28)) * tau / 12,
                    rng.uniform(0.22, 0.41),
                    rng.uniform(0.075, 0.153),
                    rng.uniform(1.32, 2.36),
                    rng.uniform(-0.37, 0.37),
                )
                for i in range(12)
            ]
            core = [
                (0.0, 0.397), (0.07, 0.37), (0.18, 0.344), (0.36, 0.32), (0.59, 0.304),
                (0.84, 0.292), (1.13, 0.31), (1.36, 0.324), (1.58, 0.35), (1.83, 0.357), (2.1, 0.298),
            ]
            rings = [(knots[2] * (h / knots[2].z), r) for h, r in core]
            rings.extend(zip(knots[2:], radii[2:]))
            sides = (96, 60, 32)[self.lod]
            verts, faces, uv = [], [], []
            prev = 0.347
            for j, (center, radius) in enumerate(rings):
                h = center.z
                advance = 0.347 + 0.61 * h / knots[-1].z  # unpainted part of the bark atlas
                for i in range(sides):
                    a = i * tau / sides
                    r = radius * (1 + 0.055 * cos(3 * a + 1.14 * h) + 0.031 * sin(5 * a - 0.76 * h))
                    for angle, length, width, top, sweep in ribs:
                        t = h / top
                        if t >= 1:
                            continue
                        # Folds spread into the grass, wind up the stem and
                        # fade at different levels beneath the branch collars.
                        offset = a - angle - sweep * t - 0.072 * sin(4 * h + 2 * angle)
                        flank = exp((cos(offset) - 1) / (width * width))
                        r += length * flank * (0.24 * exp(-5 * h) + 0.76 * (1 - t * t)**2)
                    verts.append(center + axis(a) * r)
                    if j:
                        k, n = (j - 1) * sides + i, (j - 1) * sides + (i + 1) % sides
                        faces.append((k, n, n + sides, k + sides))
                        u, v = i / sides, (i + 1) / sides
                        uv.extend(((u, prev), (v, prev), (v, advance), (u, advance)))
                prev = advance
            faces.extend((tuple(reversed(range(sides))), tuple(range(len(verts) - sides, len(verts)))))
            uv.extend([(0.5, 0.5)] * (2 * sides))
            self.mesh(verts, faces, uv, self.wood)

        def _center(self, h):
            for a, b in zip(self.trunk, self.trunk[1:]):
                if h <= b.z:
                    return a.lerp(b, (h - a.z) / (b.z - a.z))
            return self.trunk[-1]

        def limb(self, knots, radii, sides, main=False):
            if main:
                self._stem(knots, radii)
                self.trunk = [knots[0], *knots[2:]]
                self.forks = []
                return
            origin = knots[0]
            if origin.z < 0.5:
                return  # surface roots are part of the fluted stem
            if len(knots) == 3 and len(self.forks) < len(self.leaders):
                if (origin - self._center(origin.z)).length < 1e-5:
                    self.forks.append((knots[1], knots[2], radii[-1]))
                    return
            super().limb(knots, radii, sides)

        def finish(self):
            # Plant normalises each LOD to the same height. Set the forks once
            # its leaf extent is known, preserving every elbow and twig anchor.
            top = max(v[2] for v in self.b.v)
            for (height, width, bend), (elbow, tip, end) in zip(self.leaders, self.forks):
                foot = self._center(height * top)
                outward = (elbow - foot).xy.to_3d().normalized()
                turn = UP.cross(outward)
                # One broad, low-reaching arm and a steeper opposite fork.
                p = foot.lerp(elbow, 0.36) + outward * bend + turn * 0.17
                q = foot.lerp(elbow, 0.72) + outward * 0.09 - turn * 0.12
                p.z = foot.z + (elbow.z - foot.z) * (0.41 - bend)
                q.z = foot.z + (elbow.z - foot.z) * 0.49
                count = (9, 6, 4)[self.lod]
                arm = interpolate_bezier(foot, p, q, elbow, count)
                taper = [width * (1 - 0.48 * (i / (count - 1))**1.4) for i in range(count)]
                super().limb([*arm, tip], [*taper, end], (15, 10, 6)[self.lod])
            return super().finish()

    # Keep the shared botany atlas UVs and smooth limb normals on a separate mesh.
    kit = Kit('西翼 · 保留黄桷树', b.collection, lod=b.lod, parent=b.parent, uv=False)
    tree = Fig(kit, 'camphor', 330)
    tree.tree()
    obj = tree.finish()
    obj.location = (*TREE, -0.017)
    obj.scale = (1.72, 1.92, 1.43)
    b.cylinder((*TREE, -0.083), 2.07, 0.21, 'stone', n=48)
    b.cylinder((*TREE, 0.001), 1.89, 0.055, 'grass', n=48)


def build(b, f):
    """Construct the whole court in the coordinate system of the west wing."""
    _end_wall(b, f)
    _walls(b)
    _stair(b)
    _floor(b)
    _fig(b)
