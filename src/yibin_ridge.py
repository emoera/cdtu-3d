"""Small scale relief between the Yibin DSM points, in survey metres.

The benchmarks of the campus axis and the controls in tools/yibin_registration
relate the Y21 oblique view to the surveyed grid. The extents below represent
inferred cultivation zones, not cadastral boundaries or satellite pixels.
"""
from math import cos, radians, sin

import numpy as np

from yibin_southwest import _sample


# Axis easting/right, into campus, half-lengths, local bearing, earth fraction.
# Y21 and the satellite disagree on the extent of the left-hand clearing.
# Anchor the open soil there to Y21, retaining only the narrow high bench.
PATCHES = (
    (-422, 664, 76, 39, 33, .34),
    (-340, 690, 48, 59, 3, .92),
    (-257, 771, 117, 16, 13, .49),
    (-45, 748, 57, 79, 5, .43),
    (-25, 669, 23, 46, 12, .66),
    (21, 910, 50, 32, -14, .32),
    (128, 703, 55, 20, -56, .31),
    (142, 982, 52, 35, -9, .42),
    (298, 605, 96, 43, 1, .24),
    (433, 789, 77, 52, -49, .66),
    (332, 983, 71, 39, -62, .33),
    (515, 490, 67, 42, -27, .62),
    (358, 307, 61, 76, 12, .88),
)
CA, SA = cos(radians(69.4)), sin(radians(69.4))


def _smooth(q):
    q = np.clip(q, 0., 1.)
    return q * q * (3 - 2 * q)


def _weight(u, v, zone):
    x, y, w, h, heading, bare = zone
    c, s = cos(radians(heading)), sin(radians(heading))
    along = (u - x) * c + (v - y) * s
    across = (v - y) * c - (u - x) * s
    # The lobed boundary leaves room for patches of uncut forest.
    bend = 5.4 * np.sin(.061 * along + .038 * v) + 1.81 * np.sin(.22 * v - .1 * u)
    # Uncut channels and coppices cross abandoned benches. Keep even
    # neighbouring shelves from reading as a single continuous parcel.
    finger = np.sin(.11 * u + .074 * v) + np.cos(.071 * u - .072 * v + .48 * bend)
    finger += .75 * np.cos(.031 * u + .057 * v + 1.2) + .39 * np.sin(.23 * u - .214 * v)
    radius = ((along + .95 * bend) / w)**2 + ((across - 1.31 * bend) / h)**2
    q = _smooth((1.13 - radius + .33 * finger) * 1.71)
    return q * (.75 + .239 * np.sin(.142 * u - .103 * v + .18 * bend))


def openings(u, v, forest, soil, edge):
    """Introduce cultivated shoulders before sampling the physical tree line."""
    mask = np.zeros_like(forest)
    for zone in PATCHES:
        x, y, w, h, heading, bare = zone
        r = max(w, h) * 1.22 + 10
        q = (abs(u-x) < r) & (abs(v-y) < r) & (edge > .98)
        influence = _weight(u[q], v[q], zone)
        mask[q] = np.maximum(mask[q], influence)
        forest[q] *= 1 - .99 * influence
        soil[q] += (.169 + .46 * bare - soil[q]) * influence
    return mask


def _height(u, v, terrain):
    """Match both triangles of each 10 m substrate square exactly."""
    x = 111. + CA * u - SA * v
    y = 1.7 + SA * u + CA * v
    return x, y, _sample(terrain, x, y)


def fringe(colour, x, y, depth, ground, width):
    """Blend cover at a shell contact to match the soil triangle below."""
    rim = depth < width
    t = _smooth(depth[rim] / width)
    for i in range(3):
        base = _sample(ground[..., i], x[rim], y[rim])
        colour[rim, i] = (1 - t)*base + t*colour[rim, i]


def ledges(terrain, edge, terrain_object, lod, ground):
    """Relief strips. Anchor to the final ground after all 30 m samples are set.

    A slowly varying contour interval generates a gently sloping tread and
    a short steeper riser. Edge vertices extend into the existing substrate.
    """
    from yibin_outskirts import exclude

    vertices, triangles, cover = [], [], []
    resolution = 1.17 if lod == 0 else 1.51
    offset = 0
    for zone in PATCHES:
        u0, v0, w, h, heading, bare = zone
        r = max(w, h) * 1.22 + 11
        line = np.arange(-r, r, resolution)
        u, v = np.meshgrid(u0 + line, v0 + line)
        amount = _weight(u, v, zone)
        x, y, z = _height(u, v, terrain)
        amount *= _smooth((_height(u, v, edge)[2] - .97) * 50)
        test = amount > .0
        amount[test] *= np.fromiter(
            (not exclude(a, b) for a, b in zip(x[test].tolist(), y[test].tolist())),
            dtype=bool, count=int(test.sum()),
        )
        # Erosion varies the width and height of terraces, with a narrow
        # grass lip retained on the steeper face. Shorter steps on flats.
        ripple = np.sin(.062 * u - .027 * v) + .36 * np.sin(.21 * v + .13 * u)
        fall = np.hypot(*np.gradient(z, resolution))
        rise = 2.95 + .57 * np.sin(.03 * u0 + .016 * v0)
        phase = (z / rise + .008 * u + .006 * v + .221 * ripple)
        cycle = phase % 1.
        bench = .5 - cycle + _smooth((cycle - .72) / .28)
        # The toe and upper cut of each step taper into natural soil.
        height = (.21 + (.41 + bench) * np.clip(fall * 2.6, .05, 1.) * rise * .49)
        shell = amount * (height + .36) - .36
        bank = _smooth((cycle - .63) / .28) * _smooth((1.1 - cycle) / .18)
        # Distinguish fallow shelves from broadleaf crops. This is a
        # distribution over contours, not an identification of crop species.
        seasonal = np.sin(2.75 * np.floor(phase + .07) + .025 * u) + .52 * ripple
        trail = np.abs(u - u0 + 8.3 * ripple + 12.1 * np.sin(.061 * v))
        path = _smooth((2.35 - trail) / 1.97)
        dry = np.clip(.143 + .477 * bare + .101 * seasonal - .18 * bank + .31 * path, .06, .74)
        shade = .44 - .123 * bank + .049 * ripple + .071 * seasonal + .15 * path
        rgb = np.stack((.03 + .17 * bank, dry, shade, np.ones_like(z)), axis=-1)
        inside = shell > .0
        active = inside[:-1, :-1] | inside[:-1, 1:] | inside[1:, :-1] | inside[1:, 1:]
        j, i = np.nonzero(active)
        a = j * len(line) + i
        b, c = a + 1, a + len(line)
        faces = np.vstack((np.stack((a, b, c+1), axis=1), np.stack((a, c+1, c), axis=1)))
        keep, ids = np.unique(faces.ravel(), return_inverse=True)
        vertices.append(np.stack((x, y, z + shell), axis=-1).reshape(-1, 3)[keep])
        triangles.append(offset + ids.reshape(-1, 3))
        colour = rgb.reshape(-1, 4)[keep]
        fringe(colour, x.ravel()[keep], y.ravel()[keep], shell.ravel()[keep], ground, .39)
        cover.append(colour)
        offset += len(keep)
    obj = terrain_object("山麓 · 顺坡台地与田埂", np.vstack(vertices), np.vstack(triangles), np.vstack(cover))
    obj["source"] = "Y21 estimated bands over Copernicus GLO-30; inferred terrace widths and vegetation"


def crowns(x, y, mask):
    """Union of curved, unequal tree crowns. Work only on active points."""
    rng = np.random.default_rng(93443)
    q = 8.75
    u, v = x[mask] / q, y[mask] / q
    i, j = np.floor(u).astype('i'), np.floor(v).astype('i')
    # A deterministic stand over the physical map, independent of mesh LOD.
    spread = rng.uniform(.055, .945, size=(5, 768, 768)).astype('f')
    dome = np.zeros_like(u)
    tint = np.zeros_like(u)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = i + di, j + dj
            du, dv, radius, height, colour = spread[:, b+384, a+384]
            eu = (u - a - du) / (.36 + .51 * radius)
            ev = (v - b - dv) / (.32 + .40 * radius + .117 * colour)
            z = (1.45 + 5.75 * height) * np.sqrt(np.maximum(1 - eu**2 - ev**2, 0.))
            higher = z > dome
            dome[higher], tint[higher] = z[higher], colour[higher] - .43
    relief = np.zeros_like(x)
    variation = np.zeros_like(x)
    relief[mask], variation[mask] = dome, tint
    return relief, variation
