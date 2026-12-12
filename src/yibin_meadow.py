"""Setback turf, offsite farm tracks and the east bank, in survey metres."""
from collections import Counter

import numpy as np

from yibin_southwest import _sample, _ease

TERRAIN = "宜宾 · 远山与地形 GLO-30"
FIELD = "大学路 · 东岸草甸与田间车辙"


def lawn_rim(plan):
    """Actual perimeter of the flat lawn, including the municipal setback."""
    lawn = next(s for s in plan["surfaces"] if s["mat"] == "grass" and s["z"] == 0)
    edges = Counter(
        tuple(sorted((i, j))) for face in lawn["f"] for i, j in zip(face, face[1:] + face[:1])
    )
    return [(lawn["v"][i], lawn["v"][j]) for (i, j), count in edges.items() if count == 1]


def _feather(mesh, xyz, rim):
    """Allow one full terrain triangle past the lawn before opening the mix
    to WorldCover. The coarse relief mask ends inside the lawn.
    """
    rgba = _cover(mesh)
    near = (abs(xyz[:, 0]) < 720) & (abs(xyz[:, 1]) < 650) & (rgba[:, 3] > 0)
    x, y, _ = xyz[near].T
    d2 = np.full_like(x, np.inf)
    for (a, b), (c, d) in rim:
        u, v = c - a, d - b
        t = np.clip(((x - a) * u + (y - b) * v) / max(0.0001, u * u + v * v), 0.0, 1.0)
        d2 = np.minimum(d2, (x - a - u * t) ** 2 + (y - b - v * t) ** 2)
    width = 31 + 8 * np.sin(0.064 * x + 0.035 * y) + 6 * np.cos(0.11 * y - 0.038 * x)
    t = np.clip((np.sqrt(d2) - 14.2) / width, 0.0, 1.0)
    rgba[near, 3] *= t * t * (3 - 2 * t)
    mesh.color_attributes["YB_cover"].data.foreach_set("color", rgba.ravel())
    mesh.update()


def _cover(mesh):
    rgba = np.empty((len(mesh.vertices), 4), "f")
    mesh.color_attributes["YB_cover"].data.foreach_get("color", rgba.ravel())
    return rgba


def finish_apron():
    """On the transition triangles, match the finished lawn down to its UVs."""
    import bpy
    from lookdev import Graph, _ridge

    obj = bpy.data.objects.get(TERRAIN)
    if not obj or "YB_cover" not in obj.data.color_attributes:
        return
    turf = bpy.data.materials["grass"].copy()
    turf.name = "市政退界 · 草皮至荒草地"
    g = Graph(turf.node_tree)
    # The lawn is unfolded in metres on XY. Project the same maps on the
    # relief, which has no UV atlas. Its normal map points up on the flat.
    xyz = g.node("NewGeometry", -3270, -1350, "草地世界坐标").outputs["Position"]
    xy = g.vec("MULTIPLY", xyz, (1., 1., 0.), -3000, -1350)
    for node in turf.node_tree.nodes:
        if node.type == "TEX_COORD":
            for link in list(node.outputs["UV"].links):
                g.set(link.to_socket, xy)
        elif node.type == "NORMAL_MAP":
            node.space = "WORLD"
    p = next(n for n in turf.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _ridge(g, p, "final", lawn=True)
    for name in (TERRAIN, FIELD):
        obj = bpy.data.objects.get(name)
        if not obj:
            continue
        mesh = obj.data
        triangles = np.empty(len(mesh.loops), "i")
        mesh.loops.foreach_get("vertex_index", triangles)
        active = (_cover(mesh)[:, 3][triangles.reshape(-1, 3)] < 1.).any(axis=1)
        if active.any():
            mesh.materials.append(turf)
            mesh.polygons.foreach_set("material_index", active.astype("i"))
            mesh.update()


def _rounded(line, radius):
    """Quadratic fillets for the wear and growth inside tight bends."""
    xy = np.asarray(line, float)
    direction = np.diff(xy, axis=0)
    length = np.linalg.norm(direction, axis=1)
    direction /= length[:, None]
    run = np.minimum(radius, .43 * np.minimum(length[:-1], length[1:]))[:, None]
    t = np.linspace(0., 1., 6)[:, None, None]
    offset = run * (t**2 * direction[1:] - (1.-t)**2 * direction[:-1])
    turns = (xy[1:-1] + offset).transpose(1, 0, 2).reshape(-1, 2)
    return np.vstack((xy[0], turns, xy[-1]))


def _bands(paths, bank, step):
    """Union of narrow strips on a subdivision of the 10 m DSM triangles."""
    points = np.vstack((*paths, *bank))
    x0, y0 = np.floor((points.min(axis=0) - 11.) / step).astype(int)
    x1, y1 = np.ceil((points.max(axis=0) + 11.) / step).astype(int)
    x = np.arange(x0, x1) * step
    y = np.arange(y0, y1) * step

    def distance(lines):
        field = np.full((len(y), len(x)), 10., "f")
        for line in lines:
            for (a, b), (c, d) in zip(line, line[1:]):
                left, right = np.searchsorted(x, (min(a, c) - 10., max(a, c) + 10.))
                low, high = np.searchsorted(y, (min(b, d) - 10., max(b, d) + 10.))
                u, v = x[left:right] - a, y[low:high, None] - b
                dx, dy = c - a, d - b
                q = np.clip((u * dx + v * dy) / (dx * dx + dy * dy), 0., 1.)
                tile = field[low:high, left:right]
                np.minimum(tile, np.hypot(u - q * dx, v - q * dy), out=tile)
        return field

    track = distance(_rounded(path, 5.) for path in paths[:-1])
    scar = distance(paths[-1:])
    # Let the deposited soil round the inner bend, keeping the original
    # water polygon covered between the two successively shorter curves.
    toes = [_rounded((a, b, c), radius)[1:-1]
            for (a, b), (other, c) in zip(bank, bank[1:]) if b == other
            for radius in (7., 14.)]
    water = distance([*bank, *toes])
    active = (track < 2.8) | (scar < 7.) | (water < 6.3)
    j, i = np.nonzero(active[:-1, :-1] | active[:-1, 1:] | active[1:, :-1] | active[1:, 1:])
    a = j * len(x) + i
    b, c = a + 1, a + len(x)
    faces = np.vstack((np.column_stack((a, b, c+1)), np.column_stack((a, c+1, c))))
    used, index = np.unique(faces.ravel(), return_inverse=True)
    j, i = np.divmod(used, len(x))
    return x[i], y[j], index.reshape(-1, 3), track[j, i], scar[j, i], water[j, i]


def build(plan, col, lod, waterlines):
    """Blend inferred earthworks onto the final, unmodified ground and water."""
    import bpy
    from yibin_east_bank import TRACKS, DISTURBANCE, meadow_bank

    mesh = bpy.data.objects[TERRAIN].data
    xyz = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", xyz.ravel())
    _feather(mesh, xyz, lawn_rim(plan))
    cover = _cover(mesh).reshape(601, 601, 4)
    edges = [(a, b) for line in waterlines for a, b in zip(line, line[1:]) if meadow_bank(a, b)]
    x, y, faces, track, scar, water = _bands((*TRACKS, DISTURBANCE), edges, .4 if not lod else .5)
    z = _sample(xyz[:, 2].reshape(601, 601), x, y)
    color = np.column_stack([_sample(channel, x, y) for channel in cover.transpose(2, 0, 1)])

    grain = np.random.default_rng(685190062).uniform(-1., 1., len(x))
    patch = np.sin(.31*x - .22*y) * np.cos(.16*x + .36*y)
    tussock = np.sin(1.86*y + .9*x) * np.cos(1.51*x - .54*y)
    wet = np.sin(.149*y - .066*x) * np.cos(.074*y + .119*x)
    # The field lane goes to grass short of the pavement. Keep its full
    # gauge while wear dies away, including the broad disturbed shoulder.
    a, b = DISTURBANCE[0]
    wear = _ease((np.hypot(x-a, y-b) + 1.8*patch + 1.6*tussock + grain - 5.) / 26.)
    for a, b in (TRACKS[0][-1], TRACKS[1][-1], TRACKS[2][0], TRACKS[2][-1]):
        wear *= _ease(np.hypot(x - a, y - b) / 13.)
    a, b = DISTURBANCE[-1]
    width = 4.3 + .86*wet + .81*patch + .44*tussock + .29*grain
    clearing = wear * _ease((width + 1.1 - scar) / 2.7) * _ease(np.hypot(x-a, y-b) / 16.)
    lane = wear * _ease((2.33 + .21*patch + .13*tussock + .14*grain - track) / 1.08)
    rut = _ease((.67 - abs(track - .83 - .09*patch)) / .55)
    exposed = np.maximum(clearing * (.47 + .17*wet + .19*patch), lane * (.55 + .41*rut))
    grass = .20 + .095*grain + .09*tussock + .13*patch - .105*rut
    earth = .318 + .53*exposed + .043*grain + .041*tussock - .088*patch
    light = .278 + .058*grain + .085*wet + .107*rut
    strength = np.maximum(clearing, lane)
    rise = .059 + .024*grain + .035*(1. - rut)

    # The original triangulated water stays at its mapped level, 69 mm
    # above the substrate. A lobed earthen toe hides the polygon edge.
    clumps = _ease(.45 + .36*wet + .53*patch + .31*tussock + .24*grain)
    spread = 1.24 + 1.47*clumps + .68*wet + .64*patch + .26*grain
    spread = np.maximum(.84, spread)
    shore = _ease((spread + 1.34 - water) / 1.85)
    bank = shore > strength
    strength = np.maximum(strength, shore)
    rise[bank] = (.174 + .36*clumps**2 + .048*grain)[bank]
    grass[bank] = (.094 + .40*clumps**2 + .076*grain)[bank]
    earth[bank] = (.44 - .17*clumps + .074*wet + .086*grain)[bank]
    light[bank] = (.24 + .29*clumps + .13*grain)[bank]

    # Bury every outer edge and pick up all four underlying material
    # channels there, including the fraction of scanned setback lawn.
    depth = strength * (rise + .062) - .062
    blend = _ease(depth / .058) * strength
    pigment = np.column_stack((grass, earth, light, np.ones_like(x)))
    color += blend[:, None] * (np.clip(pigment, 0., 1.) - color)
    mesh = bpy.data.meshes.new(FIELD)
    mesh.from_pydata(np.column_stack((x, y, z+depth)).tolist(), [], faces.tolist())
    mesh.materials.append(bpy.data.materials["mountain"])
    obj = bpy.data.objects.new(FIELD, mesh)
    col.objects.link(obj)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    atlas = mesh.color_attributes.new(name="YB_cover", type="BYTE_COLOR", domain="POINT")
    atlas.data.foreach_set("color", np.ascontiguousarray(color, dtype="f").ravel())
    mesh.update()
    obj["source"] = "OSM water polygon. Bank profile, wetland vegetation and track wear inferred."
