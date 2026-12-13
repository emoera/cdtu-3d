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


def stand(x, y):
    """Shared growth variation over roughly 75 m and 25 m in survey XY."""
    # Trees, exposed thickets and the field margins must agree across LODs.
    # Keep these grids independent of the number and order of accepted stems.
    rng = np.random.default_rng(47692)
    broad = _sample(rng.standard_normal((81, 81)), x, y)
    return broad + .57 * _sample(rng.standard_normal((243, 243)), x, y)


def distant_forest(terrain, ground):
    """Carry the understorey colours onto the 10 m grid as the mesh thins.

    In closed forest the shader's second channel describes leaf age, not
    soil. Use the same 25–75 m stands as the trees, with lighter, exposed
    crowns in between. Leave the forest fraction and meadow mask intact.
    """
    y, x = np.mgrid[-3000.:3001.:10., -3000.:3001.:10.]
    weight = _smooth((np.hypot(x, y) - 1480.) / 495.)
    weight *= _smooth((terrain - 22.) / 48.) * _smooth((ground[..., 0] - .46) / .39)
    keep = weight > 0.
    broad = stand(x[keep], y[keep])
    tips = np.random.default_rng(29248872).standard_normal(terrain.shape)[keep]
    age = np.clip(.475 + .104*broad + .093*tips, .146, .73)
    light = np.clip(.235 + .697*ground[keep, 2] + .094*broad + .227*tips, .12, .91)
    for channel, value in ((1, age), (2, light)):
        ground[keep, channel] += weight[keep] * (value - ground[keep, channel])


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


def _path_grid(paths, divisions):
    """Nearest OSM track segment on a sparse subdivision of the 10 m DSM."""
    step = 10. / divisions
    stride = 600 * divisions + 1
    # Work on short segments (maximum 3 m in the survey). Accumulating their
    # minimum distance gives a single surface even on the inside of hairpins.
    rows = [np.asarray(path) for path in paths]
    x, y = np.vstack([row[:-1] for row in rows]).T[..., None]
    dx, dy = np.vstack([np.diff(row, axis=0) for row in rows]).T[..., None]
    radius = int(np.ceil((2.25 + .5 * max(abs(dx).max(), abs(dy).max())) / step))
    offsets = np.arange(-radius, radius + 1, dtype="i")
    i = np.rint((x + .5 * dx) / step).astype('i') + np.tile(offsets, len(offsets))
    j = np.rint((y + .5 * dy) / step).astype('i') + np.repeat(offsets, len(offsets))
    u, v = i * step - x, j * step - y
    t = np.clip((u * dx + v * dy) / (dx * dx + dy * dy), 0., 1.)
    d = np.hypot(u - t * dx, v - t * dy)
    inside = d < 2.25
    code = (j[inside] + stride // 2) * stride + (i[inside] + stride // 2)
    keys, index = np.unique(code, return_inverse=True)
    distance = np.full(len(keys), np.inf)
    np.minimum.at(distance, index, d[inside])

    # The SW–NE diagonal in every subcell coincides with the parent
    # triangle at every crease. Include all cells touching the verge to
    # close the buried skirt on both sides of each bend.
    mid = keys[distance < 2.25 - np.sqrt(2.) * step]
    a = np.unique(np.concatenate((mid, mid - 1, mid - stride, mid - stride - 1)))
    b, c = a + 1, a + stride
    faces = np.vstack((np.column_stack((a, b, c + 1)), np.column_stack((a, c + 1, c))))
    vertices, ids = np.unique(faces.ravel(), return_inverse=True)
    j, i = np.divmod(vertices, stride)
    return ((i - stride // 2) * step, (j - stride // 2) * step,
            distance[np.searchsorted(keys, vertices)], ids.reshape(-1, 3))


def _footpaths(terrain, ground, terrain_object, lod):
    """Model worn earth and broken grassy lips over the final slope triangles."""
    from yibin_outskirts import _model

    x, y, distance, faces = _path_grid(_model()['paths'], 25 if lod == 0 else 20)
    rng = np.random.default_rng(1139)
    grain = rng.uniform(-1., 1., len(x))
    tuft = np.sin(1.53*x - .87*y) * np.cos(.66*x + 1.44*y)
    wet = np.sin(.32*x + .62*y) * np.cos(.28*x - .16*y)
    width = .59 + .12 * wet + .14 * tuft + .11 * grain
    bank = _smooth((distance - width + .37) / .82)
    # Keep the worn centre just above the soil, let short vegetation and
    # litter rise at either side and sink the outermost ring below ground.
    growth = np.clip(.13 + .13*tuft + .105*grain + .04*wet, .01, .29)
    depth = .032 + .013*grain + bank*growth
    falloff = _smooth((distance - .84) / .76)
    depth = depth * (1. - falloff) - .086 * falloff
    from yibin_north_spur import meet_trail
    meet_trail(x, y, depth)
    z = _sample(terrain, x, y)
    # Use the same world-space texture as the mountain, fading to the
    # underlying WorldCover attributes where the two surfaces meet.
    green = .18 + .29*bank + .095*grain + .072*tuft
    clay = .79 - .46*bank + .065*wet + .071*grain
    exposure = .18 + .064*wet + .054*grain + .15*bank
    colour = np.column_stack((green, clay, exposure, np.ones_like(x)))
    fringe(colour, x, y, 1 - falloff, ground, .89)
    obj = terrain_object("山麓 · 林间山径", np.column_stack((x, y, z + depth)), faces, colour)
    obj["source"] = "OSM paths over GLO-30. Tread width, verge cover and wear inferred."


def ledges(terrain, edge, terrain_object, lod, ground):
    """Relief strips. Anchor to the final ground after all 30 m samples are set.

    A slowly varying contour interval generates a gently sloping tread and
    a short steeper riser. Edge vertices extend into the existing substrate.
    """
    from yibin_outskirts import exclude

    _footpaths(terrain, ground, terrain_object, lod)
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
        # Let cover break across a contour as well as between benches. The
        # warmer flushes visible above a field also deepen the green below.
        seasonal = .59 * np.sin(2.75 * np.floor(phase + .07) + .025 * u) + .32 * ripple
        seasonal -= .78 * np.clip(stand(x, y), -1.8, 1.8)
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
    # Carry the same stands down into the understorey. Keep geometry and
    # the per-crown detail, bounding temporary arrays on the full valley.
    for start in range(0, len(tint), 65536):
        k = slice(start, start + 65536)
        tint[k] = np.clip(.77*tint[k] + .21*stand(q*u[k], q*v[k]), -.57, .71)
    relief[mask], variation[mask] = dome, tint
    return relief, variation


def eastern_groves(terrain, ground, terrain_object):
    """Extend forest and scattered field-edge scrub over the eastern foothills.

    The main stands thin out at low elevations and at the outer DSM boundary.
    Here the valley floor itself is below the campus datum. Use WorldCover,
    independent of absolute height, and stay east of all mapped street works.
    """
    rng = np.random.default_rng(180633)
    pitch = 4.55
    x, y = np.meshgrid(np.arange(1560., 2999., pitch), np.arange(-820., 2250., pitch))
    for axis in (x, y):
        axis += rng.uniform(-.19, .19, axis.shape) * pitch
    edge = _smooth((x - 1565.) / 211.) * _smooth((y + 800.) / 236.)
    edge *= _smooth((2230. - y) / 308.) * _smooth((2996. - x) / 17.)
    z = _sample(terrain, x, y)
    trees = _sample(ground[..., 0], x, y)
    soil = _sample(ground[..., 1], x, y)
    # Retain cropland openings. Cluster shorter growth along contours and
    # at wooded margins, leaving the separate water and built classes clear.
    field = _smooth((.20 - soil) / .15)
    group = _sample(rng.normal(size=(217, 217)), x, y)
    contour = np.sin(.72 * z + .017 * x + .032 * y + .83 * group)
    grove = _smooth((trees - .05 + .11 * group) / .73) * _smooth(trees / .16)
    scrub = field * _smooth(.43 + .42 * group + .31 * contour)
    dome, tint = crowns(x, y, edge * (grove + scrub) > .01)
    growth = np.clip(3.3 + .84 * dome + .91 * group + rng.normal(0., .74, x.shape), 1., 11.)
    depth = edge * growth * (grove + .52 * scrub * (1. - grove)) - 1.28
    # An edge between two buried vertices can still bridge a concave DSM
    # crease. Sink the hidden skirt a further 2 m to clear these crossings.
    visible = depth > 0.
    high = z + np.where(visible, depth, depth - 2.)
    active = visible[:-1, :-1] | visible[1:, :-1] | visible[:-1, 1:] | visible[1:, 1:]
    j, i = np.nonzero(active)
    a = j * x.shape[1] + i
    b, c = a + 1, a + x.shape[1]
    diagonal = rng.random(len(a)) < .5
    faces = np.vstack((np.stack((a, b, np.where(diagonal, c + 1, c)), axis=1),
                       np.stack((np.where(diagonal, a, b), c + 1, c), axis=1)))
    keep, ids = np.unique(faces, return_inverse=True)
    vertices = np.column_stack([a.ravel()[keep] for a in (x, y, high)])
    cover = np.clip(.21 + .68 * grove + .29 * scrub, .0, .98)
    # This channel controls leaf age in the forest, exposed soil elsewhere.
    pigment = np.clip(.17 + .24 * grove + .28 * tint + .076 * group + .052 * contour, .07, .72)
    light = np.clip(.29 + .043 * depth + .064 * group + .16 * tint, .12, .92)
    color = np.column_stack([a.ravel()[keep] for a in (cover, pigment, light, np.ones_like(z))])
    fringe(color, vertices[:, 0], vertices[:, 1], depth.ravel()[keep], ground, 1.14)
    terrain_object("东部山林 · 林冠与田边灌丛", vertices, ids.reshape(-1, 3), color)
