"""Coppices and free-standing trees at the edge of the Yibin uplands.

Stand locations are inferred from a coarse 2021 land-use survey, then clipped
against the prepared urban and highway occupation mask in survey metres.
"""
from functools import lru_cache
from math import hypot, tau

import bpy
import numpy as np

from yibin_grove import Grove
from yibin_ridge import _smooth, stand
from yibin_southwest import _sample


# Five shared trees per habit, in order from evergreen to fresh regrowth.
HABITS = ('upright', 'spreading', 'forked', 'flush')
VARIANTS = 5
FIRST_SCRUB = len(HABITS) * VARIANTS


def lowland(x, y, z):
    # Spread the transition over the whole lower slope and all azimuths.
    d = np.hypot(x, y)
    return _smooth((905. - d) / 205.) * _smooth((52. - z) / 31.)


class Coppice(Grove):
    """Retain the full scaffold, grouping blades into folded leaf sprays."""

    def leaves(self):
        # These 21–36 cm sprays represent several leaves on a short stalk.
        rng = np.random.default_rng(self.seed + 9548)
        count = 4
        t = np.asarray(self.twigs, 'f')
        b = np.repeat(t, count, axis=0)
        n = len(b)

        def u(a, z):
            return rng.uniform(a, z, (n, 1)).astype('f')

        step = np.tile(np.arange(count, dtype='f'), len(t))[:, None]
        q = (step + u(.15, .96)) / count
        anchor = b[:, :3] + (b[:, 3:6] - b[:, :3]) * q
        a = np.repeat(rng.uniform(0, tau, (len(t), 1)), count, axis=0)
        a += 2.39996 * step + u(-.33, .33)
        lift = u(-.87, .87)
        length = u(.21, .36)
        axis = np.hstack((np.cos(a), np.sin(a), lift)) * length
        wing = np.hstack((-np.sin(a), np.cos(a), u(-.71, .71))) * length * u(.264, .429)
        mid = anchor + axis * .59
        tip = anchor + axis
        tip[:, 2] -= u(.01, .16).ravel()
        points = np.stack((anchor, mid - wing, mid + wing, tip), axis=1)
        faces = np.array([(0, 1, 2), (1, 3, 2)])[None, :, :] + 4 * np.arange(n)[:, None, None]
        pigment = np.clip(.73 * b[:, 6:7] + .29 * q + u(-.21, .27), .02, .98)
        mature = np.array([32, 60, 42])
        green = np.array([96, 126, 48]) if self.habit == 'camphor' else np.array([137, 147, 57])
        dye = (mature + (green - mature) * pigment) * u(.64, 1.16)
        colors = np.repeat(dye[:, None, :], 4, axis=1)
        colors[:, 3, :] *= (1.16, 1.07, .94)
        return points.reshape(-1, 3), faces.reshape(-1, 3), colors.reshape(-1, 3) / 255.


@lru_cache(maxsize=20000)
def _path_cell(i, j):
    """Coarse cells suffice only for understory scrub, never trunks."""
    from yibin_precinct import _paved

    return _paved(4. * i, 4. * j)


def excluded(x, y, understory=False):
    """Check the detailed inferred yards in addition to the city occupation."""
    from yibin_outskirts import exclude
    from yibin_precinct import _paved

    if exclude(x, y):
        return True
    if y < -1636. and x < -890.:
        from yibin_east_bank import EXTENSIONS
        from yibin_precinct import _too_close
        if any(_too_close(x, y, p, 13.) for p in EXTENSIONS):
            return True
    # Leave the two neighbouring academic courtyards to their explicitly
    # seeded avenue trees. Keep free-standing stems off even minor links.
    east = 479. < x < 784. and -164. < y < 289.
    south = -944. < x < -342. and -1080. < y < -542.
    if east or south:
        paved = _path_cell(round(x / 4.), round(y / 4.)) if understory else _paved(x, y)
        if paved:
            return True
    if -1100. < y < -485. and -477. < x < 65.:
        # Additional staging plots and narrow vehicle throats, in the same
        # rotated frame as the two offsite plots and arrival forecourt.
        for a, b, w, h, entry, back in (
            (-251, -856, 39., 24., 0., -37.),
            (-62, -615, 49., 33., -29., -71.),
            (-402, -1007, 37., 41., 0., -41.),
        ):
            u = (x - a + y - b) * .70710678
            v = (y - b - x + a) * .70710678
            if abs(u) < w and abs(v) < h:
                return True
            if abs(u - entry) < 6. and back < v < 0.:
                return True
    return x > 475. and hypot(x - 520., y + 346.) < 36.


def _positions(heights, forest, soil, edge, shelves, sample):
    rng = np.random.default_rng(71542)
    # Give dense stands a real understorey. Aperiodic jitter softens both
    # the WorldCover cells and the transition to individual valley trees.
    line = np.arange(-1020., 1020., 5.22)
    x, y = np.meshgrid(line, line)
    x = x.ravel() + rng.uniform(-2.48, 2.48, x.size)
    y = y.ravel() + rng.uniform(-2.48, 2.48, y.size)
    d = np.hypot(x, y)
    z = sample(heights, x, y)
    f = sample(forest, x, y)
    dry = sample(soil, x, y)
    shelf = sample(shelves, x, y)
    near = lowland(x, y, z)
    vigor = .50 + .16 * np.sin(.16*x + .19*y) + .24 * np.cos(.062*x - .057*y)
    patch = np.clip(.12 + f * .94 + .25 * (vigor - .5), .08, 1.)
    # Sparse trees and small border clumps in the open. Tall trees are
    # concentrated on the wooded portion of the lowland.
    rate = near * (.035 + .912 * f**.84 + .22 * (patch - f))
    rate += _smooth((1120 - d) / 430.) * (1 - near) * (.052 + .27 * f * (1 - f))
    rate *= np.clip(1.22 - .54 * dry - .91 * shelf, .03, 1.)
    keep = ((sample(edge, x, y) > .979) & (rng.random(len(x)) < rate)
            & (dry < .85) & (d < 1050.))
    x, y, f, vigor = [v[keep] for v in (x, y, f, vigor)]
    outside = np.fromiter((not excluded(a, b) for a, b in zip(x, y)), bool, len(x))
    x, y, f, vigor = [v[outside] for v in (x, y, f, vigor)]
    # Use exactly the substrate triangle beneath each trunk. Bilinear
    # interpolation can miss the ground by metres at the top of a ridge.
    z = _sample(heights, x, y)
    n = len(z)
    variant = rng.integers(0, 9, n)
    h = (.81 + .51 * f + .16 * vigor) * rng.uniform(.66, 1.31, n)
    sapling = rng.random(n) < .19 + .18 * (1 - f)
    h[sapling] *= rng.uniform(.34, .68, sapling.sum())
    width = h * rng.uniform(.84, 1.21, n)
    size = np.column_stack((width, width * rng.uniform(.81, 1.22, n), h))
    rot = np.column_stack((rng.uniform(-.08, .08, (n, 2)), rng.uniform(0, tau, n)))
    # The three narrow, light specimens occur in groups along the lower
    # slopes. Keep an occasional isolated tree at either side of a stand.
    young = stand(x, y) + rng.normal(0, .52, n) > .68
    ids = np.where(young, 9 + variant % 3, variant)
    return np.column_stack((x, y, z - np.minimum(.32, h * .28))), size, rot, ids


def _clear(x, y, occupied, separation):
    """Check the final stem coordinates against buildings, paths and older trees."""
    from mathutils.kdtree import KDTree

    trunks = KDTree(len(occupied))
    for i, (a, b, _) in enumerate(occupied):
        trunks.insert((a, b, 0.), i)
    trunks.balance()
    return np.fromiter((not excluded(a, b) and trunks.find((a, b, 0.))[2] > separation
                        for a, b in zip(x.tolist(), y.tolist())), bool, len(x))


def _upland(heights, forest, soil, edge, shelves, existing):
    """Sample successive cohorts across the hills without a camera query.

    WorldCover fixes the forest prior. Vary tree recruitment, maturation
    and crown spread separately, leaving occasional sun gaps in mature
    stands and clusters of short pioneers along the cultivated margins.
    """
    rng = np.random.default_rng(2181981)
    line = np.arange(-2980., 2980., 5.47, dtype='f')
    x, y = np.meshgrid(line, line)
    for grid in (x, y):
        grid += (rng.random(grid.shape, dtype='f') - .5) * 4.46
    d = np.hypot(x, y)
    # Thin over hundreds of metres, keeping the outermost foothills
    # irregular even where a diagonal view reaches the map limit.
    rate = .071 + .929 * _smooth((2080. - d) / 925.)
    rate *= _smooth((3180. - d) / 716.)
    rate *= _smooth((2990. - np.maximum(abs(x), abs(y))) / 323.)
    keep = rng.random(x.shape, dtype='f') < rate
    x, y = x[keep].astype(float), y[keep].astype(float)
    del rate, d, keep

    f = _sample(forest, x, y)
    z = _sample(heights, x, y)
    dry = _sample(soil, x, y)
    shelf = _sample(shelves, x, y)
    # Leave valley roads, both graded university districts and low-lying
    # fields to their own planting schemes and the existing valley trees.
    upland = (1 - lowland(x, y, z)) * _smooth((z - 12.) / 27.)
    cover = _smooth((f - .084) / .78)
    grove = _sample(rng.normal(size=forest.shape), x, y)
    vigor = _sample(rng.normal(size=(129, 129)), x, y)
    rate = (.075 + .83*cover + .171*grove + .12*vigor) * upland
    rate *= np.clip(1.36 - 1.56*dry - .48*shelf, .04, 1.)
    keep = ((_sample(edge, x, y) > .98) & (f > .062) & (dry < .81)
            & (rng.random(len(x)) < rate))
    x, y, z, cover, vigor, grove = [a[keep] for a in (x, y, z, cover, vigor, grove)]

    # Keep new trunks away from the existing valley trees as the two
    # distributions meet. The jitter above leaves at least 1 m between
    # new stems.
    keep = _clear(x, y, existing, 2.17)
    x, y, z, cover, vigor, grove = [a[keep] for a in (x, y, z, cover, vigor, grove)]
    n = len(z)
    # Young cohorts have shorter stems and disproportionately broad crowns.
    # Narrow the reach across the ground on steep slopes.
    h = np.clip(.97 + .083*vigor + .054*grove + rng.normal(0, .131, n), .63, 1.42)
    h *= .29 + .71*cover
    gap = rng.random(n) < .096 + .31*(1 - cover)
    h[gap] *= rng.uniform(.54, .84, gap.sum())
    dy, dx = np.gradient(heights, 10.)
    sx, sy = _sample(dx, x, y), _sample(dy, x, y)
    width = h**.69 * rng.uniform(.94, 1.28, n)
    # More mature emergent trees above the low canopy on distant slopes.
    # Keep their roots on the same triangles when changing their stature.
    cohort = stand(x, y)
    mature = cover * _smooth((np.hypot(x, y) - 1450.) / 565.)
    mature *= np.clip(.54 + .29*cohort, .1, .95)
    width *= 1. + .74*mature
    h *= 1. + .44*mature
    across = width * rng.uniform(.78, 1.11, n) / np.sqrt(1 + .48*(sx*sx + sy*sy))
    size = np.column_stack((across, width, h))
    yaw = np.arctan2(sy, sx) + rng.uniform(-.53, .53, n) + np.pi*rng.integers(0, 2, n)
    rot = np.column_stack((rng.uniform(-.084, .084, (n, 2)), yaw))
    xyz = np.column_stack((x, y, z - .24*h))
    # Vary the visible canopy even where WorldCover is uniformly class 10.
    # The understory remains visible between short, light pioneer crowns.
    flush = cohort + .32*(1-cover) + rng.normal(0, .35, n)
    habit = np.searchsorted((-.66, .12, .89), flush)
    ids = habit * VARIANTS + rng.integers(0, VARIANTS, n)
    return xyz, size, rot, ids


def _crests(heights, forest, occupied):
    """Fill wooded shoulders left bare by the radial thinning in _upland.

    Positive local relief at 30 and 60 m picks convex ridges across the
    whole survey. Reuse the existing tree library and leave the dense
    interior stands and field-edge scrub in place.
    """
    rng = np.random.default_rng(612375)
    y, x = np.mgrid[-3000.:3001.:10., -3000.:3001.:10.]
    d = np.hypot(x, y)
    rate = _smooth((d - 1570.) / 450.) * _smooth((3160. - d) / 570.)
    rate *= _smooth((heights - 83.) / 111.) * _smooth((forest - .32) / .49)
    rate *= _smooth((2998. - np.maximum(abs(x), abs(y))) / 96.)

    def relief(step):
        neighbours = sum(np.roll(heights, sign*step, axis)
                         for sign in (-1, 1) for axis in (0, 1))
        return heights - .25 * neighbours

    convex = relief(6) + .63 * relief(3)
    rate *= .014 + .82 * _smooth((convex - 3.) / 19.)
    # Discard the border where the 60 m stencil crosses the map edge.
    rate[:6] = rate[-6:] = rate[:, :6] = rate[:, -6:] = 0.
    cells = rate[:-1, :-1] + rate[1:, 1:] + rate[1:, :-1] + rate[:-1, 1:]
    j, i = np.nonzero(cells > .00004)
    # Four independent sites per eligible 10 m cell, at least 1.42 m apart.
    u, v = np.array([(a, b) for a in (.25, .75) for b in (.25, .75)]).T[:, :, None]
    x = -3000. + 10. * (i + u + rng.uniform(-.179, .179, (4, len(i)))).ravel()
    y = -3000. + 10. * (j + v + rng.uniform(-.179, .179, (4, len(j)))).ravel()
    keep = (rng.random(len(x)) < _sample(rate, x, y)) & (_sample(forest, x, y) > .52)
    # Match the stored point coordinates before testing clearance and
    # sampling the steepest triangles, where sub-mm XY rounding matters.
    x, y = (axis[keep].astype('f').astype(float) for axis in (x, y))
    clear = _clear(x, y, occupied, 2.41)
    x, y = x[clear], y[clear]
    n = len(x)
    cohort = stand(x, y)
    h = np.clip(1.12 + .065*cohort + rng.normal(0., .174, n), .74, 1.51)
    w = h**.62 * rng.uniform(1.19, 1.54, n)
    size = np.column_stack((w*rng.uniform(.76, 1.22, n), w, h))
    rot = np.column_stack((rng.uniform(-.095, .095, (n, 2)), rng.uniform(0., tau, n)))
    habit = np.searchsorted((-.66, .12, .89), cohort + rng.normal(0., .35, n))
    ids = habit * VARIANTS + rng.integers(0, VARIANTS, n)
    xyz = np.column_stack((x, y, _sample(heights, x, y) - .24*h))
    return xyz, size, rot, ids


def _scrub(heights, forest, soil, edge, shelves, occupied):
    """Thickets alternate with bare patches on the cultivated shoulders."""
    rng = np.random.default_rng(90342)
    line = np.arange(-1150., 1150., 1.93, dtype='f')
    x, y = np.meshgrid(line, line)
    for grid in (x, y):
        grid += (rng.random(grid.shape, dtype='f') - .5) * 1.37
    # Discard the densely wooded slopes before sampling local patches.
    ground = _sample(heights, x, y)
    keep = (ground > 20.) & (ground < 187.) & (_sample(edge, x, y) > .985)
    x, y = x[keep].astype(float), y[keep].astype(float)
    del ground, keep
    shelf = _sample(shelves, x, y)
    f = _sample(forest, x, y)
    dry = _sample(soil, x, y)
    # Young trees and scrub colonise field edges. Reduce density inside
    # the open benches and under a closed stand of mature trees.
    patch = _sample(rng.normal(size=forest.shape), x, y)
    influence = f + .11*patch
    margin = _smooth((influence - .06) / .34) * _smooth((.84 - f) / .31)
    rate = margin * np.clip(.53 + .48*patch - .31*shelf, .035, .93)
    rate *= np.maximum(_smooth(shelf*3.), _smooth((dry - .31) / .16))
    # Ground cover returns to the cut banks beyond the path setback.
    # Use the same forest prior and clearance checks as the field margins.
    from yibin_outskirts import _model
    trail = np.zeros_like(heights)
    for path in _model()['paths']:
        i, j = np.rint((np.asarray(path).T + 3000.) / 10.).astype(int)
        trail[j, i] = 1.
    verge = _sample(trail, x, y)
    verge = margin * _smooth(verge * 2.1) * np.clip(.83 + .27*patch, .06, .94)
    region = _smooth((1150. - np.hypot(x, y)) / 185.)
    draw = rng.random(len(x))
    field = (dry < .725) & (draw < rate * region)
    keep = field | ((dry < .725) & (draw < verge * region))
    x, y, f, patch, field = [a[keep] for a in (x, y, f, patch, field)]
    clear = _clear(x, y, occupied, 1.18)
    # Draw the original cohort first so its shapes and bearings stay fixed.
    cohorts = [_thicket(heights, rng, x[k], y[k], f[k], patch[k])
               for k in (clear & field, clear & ~field)]
    return tuple(np.concatenate(pair) for pair in zip(*cohorts))


def _thicket(heights, rng, x, y, f, patch):
    n = len(x)
    height = np.clip(.105 + .213*f + .038*patch + rng.normal(0., .087, n), .082, .465)
    width = height**.784 * rng.uniform(.68, 1.21, n)
    size = np.column_stack((width, width*rng.uniform(.75, 1.19, n), height))
    rot = np.column_stack((rng.uniform(-.22, .22, (n, 2)), rng.uniform(0., tau, n)))
    xyz = np.column_stack((x, y, _sample(heights, x, y) - height*.28))
    return xyz, size, rot, rng.integers(FIRST_SCRUB, FIRST_SCRUB + 4, n)


def plant(col, heights, forest, soil, edge, shelves, sample):
    from yibin_ridge_canopy import Crown, _finish

    valley = _positions(heights, forest, soil, edge, shelves, sample)
    hills = _upland(heights, forest, soil, edge, shelves, valley[0])
    pioneers = _scrub(heights, forest, soil, edge, shelves, np.vstack((valley[0], hills[0])))
    crests = _crests(heights, forest, np.vstack((valley[0], hills[0], pioneers[0])))
    library = bpy.data.collections.new('宜宾 · 山地树种')
    for i in range(12):
        kind = 'camphor' if i < 9 else 'ginkgo'
        name = '山麓 · 树形 %02d' % i
        plant = Coppice(kind, 12843 + 193*i)
        mesh = plant.build(name)
        mesh.materials[0] = _finish(False)
        mesh['sprays'] = len(plant.twigs) * 4
        del mesh['blade_count']
        seed = bpy.data.objects.new(name, mesh)
        library.objects.link(seed)
    _instances(col, '山麓 · 乔木与林缘幼树', library, valley)

    library = bpy.data.collections.new('宜宾 · 山林树种')
    for i in range(FIRST_SCRUB + 4):
        habit = HABITS[i // VARIANTS] if i < FIRST_SCRUB else 'scrub'
        name = '山林 · 树形 %02d' % i
        mesh = Crown(habit, 7106 + 239*i).build(name)
        library.objects.link(bpy.data.objects.new(name, mesh))
    sites = [np.concatenate(rows) for rows in zip(hills, pioneers, crests)]
    _instances(col, '山林 · 林冠与林缘灌丛', library, sites)


def _instances(col, title, library, positions):
    xyz, scale, rot, ids = positions
    # A point domain preserves editable positions without creating thousands
    # of independent Blender objects or baking full copies of each branch.
    points = bpy.data.pointclouds.new(title)
    if hasattr(points, 'resize'):
        points.resize(len(xyz))
        points.attributes['position'].data.foreach_set('vector', xyz.astype('f').ravel())
    else:
        # A vertex-only mesh supplies the same point domain on older Blender.
        bpy.data.pointclouds.remove(points)
        points = bpy.data.meshes.new(title)
        points.vertices.add(len(xyz))
        points.vertices.foreach_set('co', xyz.astype('f').ravel())
        points.update()
    obj = bpy.data.objects.new(title, points)
    col.objects.link(obj)
    obj["stand_count"] = len(xyz)
    obj["source"] = "Inferred from ESA WorldCover 2021 v200; cultivated, urban and highway clearances"
    tree = bpy.data.node_groups.new(title, 'GeometryNodeTree')
    for way in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=way, socket_type='NodeSocketGeometry')
    tree.is_modifier = True
    place = tree.nodes.new('GeometryNodeInstanceOnPoints')
    place.location = (80, 110)
    place.inputs['Pick Instance'].default_value = True
    stock = tree.nodes.new('GeometryNodeCollectionInfo')
    stock.location = (-320, 110)
    stock.inputs['Collection'].default_value = library
    stock.inputs['Separate Children'].default_value = True
    start, end = tree.nodes.new('NodeGroupInput'), tree.nodes.new('NodeGroupOutput')
    start.location, end.location = (-320, 244), (370, 110)
    connect = tree.links.new
    connect(start.outputs[0], place.inputs['Points'])
    connect(stock.outputs[0], place.inputs['Instance'])
    connect(place.outputs[0], end.inputs[0])
    for index, (socket, tag, array) in enumerate((
        ('Instance Index', 'YB_species', ids), ('Rotation', 'YB_bearing', rot),
        ('Scale', 'YB_stature', scale),
    )):
        dtype = 'INT' if array.ndim == 1 else 'FLOAT_VECTOR'
        data = points.attributes.new(tag, type=dtype, domain='POINT').data
        data.foreach_set('value' if index == 0 else 'vector',
                         array.astype('i' if index == 0 else 'f').ravel())
        node = tree.nodes.new('GeometryNodeInputNamedAttribute')
        node.location = (-320, -112 - 160 * index)
        node.data_type = dtype
        node.inputs['Name'].default_value = tag
        connect(node.outputs[0], place.inputs[socket])
    obj.modifiers.new('林缘乔木 · 共享树形', 'NODES').node_group = tree
    print("YIBIN • editable forest instances", title, len(xyz), flush=True)
