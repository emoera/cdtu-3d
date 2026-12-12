"""Coppices and free-standing trees at the edge of the Yibin uplands.

Stand locations are inferred from a coarse 2021 land-use survey, then clipped
against the prepared urban and highway occupation mask in survey metres.
"""
from functools import lru_cache
from math import hypot, tau

import bpy
import numpy as np

from yibin_grove import Grove
from yibin_ridge import _smooth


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
    u, v = (x + 3000) / 10, (y + 3000) / 10
    i, j = u.astype('i'), v.astype('i')
    a, b = u-i, v-j
    z = (heights[j, i] * (1 - np.maximum(a, b)) +
         heights[j+1, i+1] * np.minimum(a, b) +
         heights[j, i+1] * np.maximum(a-b, 0.) +
         heights[j+1, i] * np.maximum(b-a, 0.))
    n = len(z)
    ids = rng.integers(0, 12, n)
    h = (.81 + .51 * f + .16 * vigor) * rng.uniform(.66, 1.31, n)
    sapling = rng.random(n) < .19 + .18 * (1 - f)
    h[sapling] *= rng.uniform(.34, .68, sapling.sum())
    width = h * rng.uniform(.84, 1.21, n)
    size = np.column_stack((width, width * rng.uniform(.81, 1.22, n), h))
    rot = np.column_stack((rng.uniform(-.08, .08, (n, 2)), rng.uniform(0, tau, n)))
    return np.column_stack((x, y, z - np.minimum(.32, h * .28))), size, rot, ids


def plant(col, heights, forest, soil, edge, shelves, sample):
    xyz, scale, rot, ids = _positions(heights, forest, soil, edge, shelves, sample)
    library = bpy.data.collections.new('宜宾 · 山地树种')
    seeds = []
    for i in range(12):
        kind = 'camphor' if i < 9 else 'ginkgo'
        name = '山麓 · 树形 %02d' % i
        plant = Coppice(kind, 12843 + 193*i)
        mesh = plant.build(name)
        mesh['sprays'] = len(plant.twigs) * 4
        del mesh['blade_count']
        seed = bpy.data.objects.new(name, mesh)
        library.objects.link(seed)
        seeds.append(seed)

    # A point domain preserves editable positions without creating thousands
    # of independent Blender objects or baking full copies of each branch.
    title = '山麓 · 乔木与林缘幼树'
    points = bpy.data.pointclouds.new(title)
    if not hasattr(points, 'resize'):
        # Older Blender builds have no writable point clouds.
        bpy.data.pointclouds.remove(points)
        for pos, sz, angles, idx in zip(xyz, scale, rot, ids):
            item = bpy.data.objects.new(title, seeds[idx].data)
            item.location, item.scale, item.rotation_euler = pos, sz, angles
            col.objects.link(item)
        for seed in seeds:
            bpy.data.objects.remove(seed, do_unlink=True)
        bpy.data.collections.remove(library)
        return
    points.resize(len(xyz))
    points.attributes['position'].data.foreach_set('vector', xyz.astype('f').ravel())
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
    print("YIBIN • editable forest instances", len(xyz), flush=True)
