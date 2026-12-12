"""Site details built as physical 3D elements. All lengths in metres."""
from math import sin,cos,pi,tau,atan2,hypot,radians
from random import Random
from campuskit import material,Kit
from yibin_shore import Bank, ROOT, boulder, stair_returns

def _group_planting(plan, *, detailed=False):
    """Vary the existing survey placements without losing path clearances.

    Swap the uniform shoreline hedge for patches of shrubs, grasses and breaks.
    Use local triangles already available in site.json so the same build runs
    in Blender on laptops without Shapely. The new anchors avoid paving,
    bridges, water and traffic. Existing tree pits and formal beds stay fixed.
    """
    from math import floor
    from collections import defaultdict
    from botany import TREES

    blocked = defaultdict(list)
    pond_surface = defaultdict(list)
    footprints = []
    for building in plan["buildings"]:
        x, y, yaw = building["pose"]
        w, d, _ = building["size"]
        footprints.append((x, y, cos(radians(yaw)), sin(radians(yaw)), w / 2, d / 2))
    for surface in plan["surfaces"]:
        if surface["mat"] not in (
            "asphalt",
            "kerb",
            "stone",
            "paving",
            "water",
            "concrete",
            "sandstone",
        ):
            continue
        vertices = surface["v"]
        for tri in surface["f"]:
            a, b, c = [vertices[q] for q in tri]
            xx, yy = zip(a, b, c)
            for i in range(floor(min(xx) / 8), floor(max(xx) / 8) + 1):
                for j in range(floor(min(yy) / 8), floor(max(yy) / 8) + 1):
                    blocked[i, j].append((a, b, c))
                    if surface["mat"] == "water":
                        pond_surface[i, j].append((a, b, c))

    def contains(x, y, layer=blocked):
        for a, b, c in layer.get((floor(x / 8), floor(y / 8)), ()):
            s = [(x - u) * (w - v) - (y - v) * (t - u) for (u, v), (t, w) in ((a, b), (b, c), (c, a))]
            if min(s) >= 0 or max(s) <= 0:
                return True
        return False

    def clear(x, y, radius):
        if contains(x, y):
            return False
        for u, v, c, t, w, d in footprints:
            ax, ay = x - u, y - v
            if abs(ax * c + ay * t) < w + radius and abs(ay * c - ax * t) < d + radius:
                return False
        for bridge in plan["bridges"]:
            for (u, v), (p, q) in zip(bridge, bridge[1:]):
                dx, dy = p - u, q - v
                t = max(0, min(1, ((x - u) * dx + (y - v) * dy) / max(0.001, dx * dx + dy * dy)))
                if hypot(x - u - dx * t, y - v - dy * t) < 4.66 + radius:
                    return False
        return not any(
            contains(x + dx * radius, y + dy * radius) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )

    rng = Random(23156)
    res = []
    for item in plan["props"]:
        k, x, y, z, a, s, l, v = item
        if z > 0.24:
            res.append(item)
            continue
        # Multi-scale gaps in bank vegetation. Seeds are identical for all
        # quality levels, so no clumps jump between the web and film editions.
        vigour = (
            0.43 * sin(0.141 * x + 0.182 * y)
            + 0.3 * cos(0.36 * y - 0.11 * x)
            + 0.24 * cos(0.56 * x + 0.31 * y)
        )
        if k == "shrub" and z < 0:
            if rng.random() > 0.47 + 0.54 * vigour:
                continue
            bearing = radians(a)
            for j in range(rng.choice((1, 2, 2, 3, 4))):
                bush = j == 0 or rng.random() < 0.53
                along = rng.choice((-1, 1)) * (0.36 + 0.31 * j) * rng.uniform(0.8, 1.24) if j else 0
                across = rng.uniform(-0.83, 0.83) if j else 0
                u = x + along * cos(bearing) - across * sin(bearing)
                w = y + along * sin(bearing) + across * cos(bearing)
                size = (
                    min(1.03, s * rng.uniform(0.62, 1.14) * (1.0 + 0.22 * vigour))
                    if bush
                    else rng.uniform(0.73, 1.85)
                )
                if j and not clear(u, w, 0.48 * size if bush else 0.24 * size):
                    continue
                res.append(
                    [
                        "shrub" if bush else "grass",
                        u,
                        w,
                        -0.04 if bush else -0.012,
                        rng.uniform(0, 360),
                        size,
                        l,
                        rng.randrange(2),
                    ]
                )
            continue
        if k == "reed":
            if rng.random() > (0.69 + 0.57 * vigour):
                continue
            s *= rng.uniform(0.73, 1.14) * (1 + 0.16 * vigour)
            a = rng.uniform(0, 360)
        elif k in TREES:
            # Keep supported stems in their existing wells. Distant groves
            # alternate between sheltered saplings and taller canopy trees.
            scale = 0.07 if z >= 0.03 else 0.23
            s *= rng.uniform(1.0 - scale, 1.0 + scale) * (1 + scale * 0.31 * vigour)
            a += rng.uniform(-74, 74)
            if k == "willow":
                s *= rng.uniform(0.82, 1.08)
            elif k == "sapling" and z == 0 and vigour < -0.56:
                k = "camphor"
                s *= 0.69
        elif k in ("hedge", "purplehedge", "goldbed"):
            # A formal clipped line with a slightly wandering edge. Adjacent
            # nursery trays are often reversed when set into a curved bed.
            a += rng.choice((0.0, 180.0)) + rng.uniform(-2.45, 2.45)
            s *= rng.uniform(0.953, 1.037)
        elif k == "shrub":
            s *= rng.uniform(0.78, 1.17)
            a += rng.uniform(-90.0, 90.0)
        res.append([k, x, y, z, a, s, l, v])
    # Y20 has supported young trees, clipped evergreens and marginal aquatic
    # plants at the pond by Zhonghong Hall. No row of mature willow crowns.
    # Preserve all surveyed anchors. Sizes, groups and plant taxa are inferred.
    extra = []
    r = Random(410613)
    yaw = radians(plan["yaw"])
    c, t = cos(yaw), sin(yaw)
    ox, oy = plan["origin"]
    for row in res:
        k, x, y, z, a, s, l, v = row
        u = (x - ox) * c + (y - oy) * t
        w = (y - oy) * c - (x - ox) * t
        hall = -7 < u < 65 and 74 < w < 222
        pond = -138 < u < 103 and 53 < w < 285
        if not pond:
            continue
        if k == "reed" and z < -1.0:
            # Existing underwater samples are already clear of bridge decks.
            # Clusters of pickerelweed reach above the boulder line.
            if r.random() < (0.95 if hall else 0.51):
                row[0] = "rushes"
                row[5] = r.uniform(0.95, 1.63)
                row[3] = -1.77
                if hall and r.random() < 0.84:
                    size = r.uniform(0.99, 1.52)
                    for angle in (a, a + 90.0, a + 180.0, a - 90.0):
                        ax, ay = x + 0.81 * cos(radians(angle)), y + 0.81 * sin(radians(angle))
                        if contains(ax, ay, pond_surface) and hypot(ax + 21.44, ay - 64.30) > 9.5:
                            extra.append(["rushes", ax, ay, -1.80, a + 67, size, 1, 0])
                            break
        if k not in TREES:
            continue
        if hall and k == "willow":
            row[0] = "shore_tree" if r.random() < 0.74 else "topiary"
            row[5] = r.uniform(0.88, 1.21)
        elif k == "willow" and r.random() < 0.52:
            row[0] = "shore_tree"
        elif hall and k == "camphor":
            row[5] *= r.uniform(0.66, 0.91)
        # Ground vegetation loosely follows the outer edge of the canopy.
        # Keep the walking surface and masonry apron clear. A second age class
        # of clipped trees is interleaved only on the photographed bank.
        if hall and r.random() < 0.82:
            for _ in range(6):
                az = r.random() * tau
                separation = r.uniform(2.36, 3.81)
                ax, ay = x + cos(az) * separation, y + sin(az) * separation
                if clear(ax, ay, 1.04):
                    extra.append(
                        [
                            r.choice(["shore_tree", "topiary", "topiary"]),
                            ax,
                            ay,
                            0,
                            r.uniform(0, 360),
                            r.uniform(0.63, 1.11),
                            1,
                            0,
                        ]
                    )
                    break
        if hall or k == "willow":
            for j in range(r.randint(12, 24) if hall else 6):
                az = r.random() * tau
                radius = 0.55 + 4.2 * r.random() ** 0.68
                ax, ay = x + radius * cos(az), y + radius * sin(az)
                size = r.uniform(0.51, 1.72)
                if not clear(ax, ay, 0.65 * size):
                    continue
                kind = "sward" if r.random() < 0.88 else r.choice(("grass", "shrub"))
                extra.append(
                    [
                        kind,
                        ax,
                        ay,
                        -0.009,
                        r.uniform(0, 360),
                        size if kind == "sward" else size * 0.51,
                        1,
                        0,
                    ]
                )

    # Supplemental lower emergent leaves around outer bank stones.
    # Keep the central arc of the steps and the open bank at the bridge bare.
    for k, x, y, z, a, s, l, v in plan["props"]:
        if k != "reed" or z > -1.0 or not contains(x, y, pond_surface):
            continue
        u = (x - ox) * c + (y - oy) * t
        w = (y - oy) * c - (x - ox) * t
        if 0.5 < u < 53 and 80 < w < 210 and hypot(u - 12, w - 146) > 10.4 and r.random() < 0.79:
            # The source bearing follows the bank. Offset each clump along
            # the tangent so its roots never coincide with an existing stem.
            dx, dy = .57*cos(radians(a)), .57*sin(radians(a))
            for sign in (-1,1):
                ax, ay = x+sign*dx, y+sign*dy
                if contains(ax, ay, pond_surface):
                    extra.append(["rushes", ax, ay, -1.78, a + 24, r.uniform(.72, 1.28), 1, 0])
                    break
    # Earlier samples lie on the retaining wall at -0.23 m. Seat both
    # generations after the seeded layout pass so other groves stay fixed.
    bank = Bank(plan)
    for row in res + extra:
        k, x, y, z, a, s, l, v = row
        if k in ("reed", "rushes"):
            # Include the outermost offset shoot of the detailed prototypes.
            radius = (.42 if k == "reed" else .78)*s
            setback = radius + (.62+.26*sin(1.7*x+.92*y) if z > -1 else .14)
            row[1], row[2] = bank.seat(x, y, setback)
            row[3] = ROOT
        elif k == "sward":
            # Offset clover shoots may cross a diagonal quay edge even if
            # the original four clearance probes all hit dry ground.
            for _ in range(4):
                radius = 1.075*row[5]
                if not any(contains(x+radius*cos(j*tau/16), y+radius*sin(j*tau/16))
                           for j in range(16)):
                    break
                row[5] *= .81
    if detailed:
        from yibin_littoral import stands
        rocks=[(x,y,r) for x,y,r,h in _shore_positions(bank)]
        extra.extend(stands(plan, res+extra, rocks))
    return res + extra


def surfaces(plan,col,level):
    plan["props"] = _group_planting(plan, detailed=level<2)
    for k,c in [('kerb','#bbb6ac'),('mountain','#425d39'),('sandstone','#a69b80'),('slate','#787d7e'),('roadpaint','#e1ded4'),('yellowline','#ebbb57')]:
        material(k,c,.86,0)
    for item in plan['surfaces']:
        b=Kit(item['label'],col,lod=level)
        z=item['z'];d=item['bottom']
        v=[(x,y,z) for x,y in item['v']]
        b.mesh(v,item['f'],item['mat'])
        for ring in item['rings']:
            for i,j in zip(ring,ring[1:]):
                x,y,_=v[i];xx,yy,_=v[j]
                if i!=j:b.face([(x,y,d),(xx,yy,d),v[j],v[i]],item['mat'])
        b.flush()
    b=Kit('交通标线与拼缝',col,lod=level)
    for x,y,w,h,a,m,z in plan['markings']:b.box((x,y,z),(w,h,.005),m,radians(a))
    b.flush()
    # Preserve the 30 m GLO-30 samples. Intermediate relief and tree positions
    # are inferred. The WorldCover grid and the terrain share their AEQD origin.
    import bpy
    import json
    import numpy as np
    from pathlib import Path

    grid = np.asarray(plan["relief"]["z"], dtype="f")
    mask = np.asarray([[v == "1" for v in row] for row in plan["relief"]["mask"]])
    source = Path(__file__).resolve().parents[1] / "data/yibin/survey/landcover.json"
    cover = json.loads(source.read_text(encoding="utf8"))
    land = np.asarray([list(row) for row in cover["rows"]])
    if land.shape != (601, 601) or grid.shape != (201, 201):
        raise ValueError("Pidu and Yibin surveys cannot be interchanged")
    res = 1 if level == 2 else 3
    n = (len(grid) - 1) * res + 1
    step = 30 / res
    indices = np.arange(n) / res
    q = np.arange(len(grid))

    def upsample(src):
        first = np.array([np.interp(indices, q, row) for row in src])
        return np.array([np.interp(indices, q, row) for row in first.T]).T

    def blur(a):
        # Separable binomial kernel, no SciPy dependency inside Blender.
        for axis in (0, 1):
            a = 0.25 * np.roll(a, 1, axis) + 0.5 * a + 0.25 * np.roll(a, -1, axis)
        return a

    def sample(a, x, y):
        xx = np.clip((x + 3000.0) / step, 0, n - 1.001)
        yy = np.clip((y + 3000.0) / step, 0, n - 1.001)
        ix, iy = xx.astype("i"), yy.astype("i")
        sx, sy = xx - ix, yy - iy
        return (a[iy, ix] * (1 - sx) + a[iy, ix + 1] * sx) * (1 - sy) + (
            a[iy + 1, ix] * (1 - sx) + a[iy + 1, ix + 1] * sx
        ) * sy

    def terrain_object(label, vertices, faces, attributes):
        mesh = bpy.data.meshes.new(label)
        # Bulk writes keep memory bounded when the canopy exceeds 1M corners.
        vertices = np.ascontiguousarray(vertices, dtype="f").reshape(-1, 3)
        faces = np.ascontiguousarray(faces, dtype="i").reshape(-1, 3)
        mesh.vertices.add(len(vertices))
        mesh.vertices.foreach_set("co", vertices.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype="i"))
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.materials.append(bpy.data.materials["mountain"])
        mesh.update(calc_edges=True)
        if attributes is not None and level != 2:
            atlas = mesh.color_attributes.new(name="YB_cover", type="BYTE_COLOR", domain="POINT")
            atlas.data.foreach_set("color", np.ascontiguousarray(attributes, dtype="f").ravel())
        obj = bpy.data.objects.new(label, mesh)
        col.objects.link(obj)
        obj["source"] = "Copernicus GLO-30 + ESA WorldCover 2021 v200, CC BY 4.0"
        return obj

    # R fractional tree cover, G open land class, B local exposure, A transition
    # from the clipped campus meadow. WorldCover class 10 is the forest prior.
    forest = blur(np.where(land == "1", 1.0, np.where(land == "2", 0.56, 0.0)))
    soil = blur(
        np.select(
            [land == "4", land == "6", land == "5", land == "8"],
            [0.035, 0.69, 0.96, 0.31],
            default=0.34,
        )
    )
    if level == 2:
        forest, soil = forest[::3, ::3], soil[::3, ::3]
    heights = upsample(grid)
    j, i = np.mgrid[:n, :n]
    edge = np.clip(1.0 - blur(upsample(mask)), 0.0, 1.0)
    # University views YB-44 and pic-12 show broken, cultivated benches
    # below the tree line. The dates and the minimum mapping unit differ
    # from WorldCover. Infer small openings on these contours only. This
    # changes cover, never the measured altitude or the campus boundary.
    x, y = i * step - 3111.0, j * step - 3001.7
    ca, sa = cos(radians(69.4)), sin(radians(69.4))
    cross, uphill = x * ca + y * sa, y * ca - x * sa
    dy, dx = np.gradient(heights, step)
    grade = np.hypot(dx, dy)
    parcel = np.sin(0.042 * cross + 0.018 * uphill) + 0.52 * np.sin(0.037 * uphill - 0.021 * cross)
    parcel += 0.43 * np.sin(0.137 * cross - 0.109 * uphill) + 0.24 * np.cos(
        0.18 * uphill + 0.093 * cross
    )
    shoulder = np.clip((uphill - 363.0) / 80.0, 0.0, 1.0) * np.clip((1000 - uphill) / 96.0, 0.0, 1.0)
    shoulder *= np.clip((835.0 - abs(cross)) / 175.0, 0.0, 1.0)
    shoulder *= np.clip((0.97 - grade) / 0.55, 0.0, 1.0) * np.clip((178 - heights) / 82.0, 0.0, 1.0)
    # Higher, denser stands stay on the steepest slopes. Irregular fern
    # and earth bands follow the contours of the saddle and the eastern toe.
    bands = np.cos((heights + parcel * 2.6) * 0.204 + 0.011 * cross)
    priority = np.maximum(0.0, 1 - ((cross + 269) / 139.0) ** 2 - ((uphill - 764) / 108.0) ** 2)
    priority += np.maximum(0.0, 1 - ((cross - 302) / 157.0) ** 2 - ((uphill - 570) / 74.0) ** 2)
    open_ground = shoulder * np.clip(0.26 + 0.55 * bands + 0.44 * parcel + 0.72 * priority, 0.0, 1.0)
    forest *= 1 - 0.91 * open_ground
    exposed = np.clip((priority * 1.32 + 0.18 * bands + 0.31 * parcel), 0.0, 1.0)
    soil = soil * (1 - open_ground) + open_ground * (0.25 + 0.48 * exposed)
    # Narrow contour bands break up old clearings. Small gullies remain
    # noticeably cooler/darker than convex crests when sun is overcast.
    benches = np.cos(heights * 0.702 + 0.024 * cross + 0.64 * parcel)
    forest = np.clip(forest + open_ground * (0.127 + 0.19 * benches), 0.0, 1.0)
    soil = np.clip(soil - 0.046 * open_ground * benches, 0.0, 1.0)
    if level != 2:
        import yibin_ridge

        shelves = yibin_ridge.openings(cross, uphill, forest, soil, edge)
    relief = heights - blur(blur(blur(heights)))
    slope = np.clip(0.47 + 0.17 * dx - 0.09 * dy + 0.043 * relief, 0.17, 0.86)
    slope += 0.11 * benches * open_ground
    # Keep the apron unbroken, including a narrow subsurface overlap on the
    # inside edge. Do not cut water or terrestrial geometry to fit a shot.
    core = mask.copy()
    for axis in (0, 1):
        core = core & np.roll(core, 1, axis) & np.roll(core, -1, axis)
    inside = upsample(core) > 0.5
    cut = inside[1:, 1:] & inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:]
    if level != 2:
        rng = np.random.default_rng(1937)
        grain = rng.normal(0, 1.0, (n, n))
        amplitude = np.clip((heights - 3) / 18, 0.0, 1.0) * (0.52 + 1.48 * forest)
        delta = (0.76 * grain + 0.65 * blur(grain)) * amplitude
        # Keep field contours coherent. All original DSM heights stay fixed.
        delta *= 1. - .87 * shelves
        delta[::res, ::res] = 0.0
        heights += delta
    import yibin_southwest

    yibin_southwest.terrace(heights, forest, soil, slope)
    heights -= 0.112
    v = np.stack((i * step - 3000, j * step - 3000, heights), axis=-1)
    a = (i + j * n)[1:, 1:][~cut]
    f = np.vstack((np.stack((a - n - 1, a - n, a), axis=-1), np.stack((a - n - 1, a, a - 1), axis=-1)))
    if level != 2:
        import yibin_ridge_wood as wood
        # Distinguish exposed litter and grasses under the stands from
        # actual tree crowns. Do not paint a dark canopy on the bare ground.
        apron = wood.lowland(v[:, :, 0], v[:, :, 1], heights)
        litter = forest * (1.0 - .77 * apron)
        clearing = soil * (1 - .67 * apron * forest) + .22 * apron * forest
        attributes = np.stack((litter, clearing, slope, edge), axis=-1)
    else:
        attributes = np.stack((forest, soil, slope, edge), axis=-1)
    terrain_object("宜宾 · 远山与地形 GLO-30", v, f, attributes)
    yibin_southwest.build(col, level, heights, forest, terrain_object)
    if level != 2:

        yibin_ridge.ledges(heights, edge, terrain_object, level)

        import botany

        wood.plant(col, heights, forest, soil, edge, shelves, sample)
        # The forest is modelled as a continuous upper canopy. A moderately
        # nonuniform grid covers the whole campus surround, independent of any
        # shot. At the foot of a slope the spacing is about 1.8 m; it grows
        # smoothly toward 5 m on the far side of the outer ridge.
        r = np.random.default_rng(392451)
        spacing = 1.54 if level == 0 else 1.72
        line = np.arange(-1050, 1050, spacing, dtype="f")
        X, Y = np.meshgrid(line, line)

        def random_field():
            return r.random(X.shape, dtype="f") - 0.5

        X += random_field() * (0.4 * spacing)
        Y += random_field() * (0.4 * spacing)
        radial = np.hypot(X, Y) / 1040.0
        # Widen the coarse outer crowns gradually before they meet the
        # low-resolution far slopes on the other side of the valley.
        warp = 1.0 + 0.76 * radial**3 + 1.08 * np.maximum(radial - .75, 0.)**1.15
        X *= warp
        Y *= warp
        del warp

        # Sample the identical planar triangles as the terrain and access
        # roads. Preserve the GLO-30 ground; only the canopy rises above it.
        def metric(a):
            u = np.clip((X + 3000) / 10, 0, n - 1.001)
            v = np.clip((Y + 3000) / 10, 0, n - 1.001)
            u0, v0 = u.astype("i"), v.astype("i")
            s, t = u - u0.astype("f"), v - v0.astype("f")
            common = np.minimum(s, t)
            a = a.astype("f", copy=False)
            return (
                a[v0, u0] * (1.0 - np.maximum(s, t))
                + a[v0 + 1, u0 + 1] * common
                + a[v0, u0 + 1] * (s - common)
                + a[v0 + 1, u0] * (t - common)
            )

        def ease(a):
            a = np.clip(a, 0.0, 1.0)
            return a * a * (3.0 - 2.0 * a)

        def octave(width):
            # Isotropic fBm evaluated in metric world coordinates. Independent
            # lattice rotations keep fine branch tips off the DEM axes.
            t = r.uniform(0.0, tau)
            u = (cos(t) * X + sin(t) * Y) / width
            v = (cos(t) * Y - sin(t) * X) / width
            a, u0 = np.modf(u + 1500.0)
            b, v0 = np.modf(v + 1500.0)
            a, b = ease(a), ease(b)
            i0, j0 = u0.astype("i") % 16384, v0.astype("i") % 16384

            def noise(i, j):
                key = ((i * 19990303) ^ (j * 83369077)) % 65521
                return lut[key]

            lut = r.standard_normal(65521, dtype="f")
            return (noise(i0, j0) * (1 - a) + noise(i0 + 1, j0) * a) * (1 - b) + (
                noise(i0, j0 + 1) * (1 - a) + noise(i0 + 1, j0 + 1) * a
            ) * b

        altitude = metric(heights)
        cover = metric(forest)
        fringe = ease((metric(edge) - 0.76) * 5.0) * ease((1.0 - radial) * 9.0)
        # Roads, building footprints and pylon corridors retain their clearings.
        # Only test points near the mapped apron to limit Python work.
        tests = ((cover > .045) & (fringe > .01) &
                 ((radial < .955) | ((Y < -1550.) & (X < -700.))))
        fringe[tests] *= np.fromiter(
            (not wood.excluded(x, y, understory=True) for x, y in zip(X[tests].tolist(), Y[tests].tolist())),
            dtype=bool,
            count=int(tests.sum()),
        )
        del tests
        # Large wind-exposed stands, mid-scale clusters and young shoots.
        # Concave valleys are darker than windward crests. The 10 m land-use
        # source constrains the merged crowns; small gaps are not surveyed.
        stand = octave(61.0) + 0.46 * octave(29.0)
        grove = octave(10.5) + 0.62 * octave(6.2)
        shoots = octave(3.73) + 1.37 * random_field()
        fraction = ease((cover - 0.14 + 0.061 * grove + 0.032 * shoots) * 1.68) * fringe
        dome, tint = yibin_ridge.crowns(X, Y, fraction > .01)
        vigor = np.clip(.461 + .149 * stand + .109 * grove + .371 * tint, .04, .97)
        # Pockets of taller crowns above a lower, darker understory.
        shape = 4.4 + .89 * stand + .78 * grove + 1.09 * shoots + .81 * dome
        # The low hills have a three-dimensional understorey beneath
        # real freestanding trees. Tall continuous canopy is retained only
        # in the steep, dense parts of the catchment.
        apron = wood.lowland(X, Y, altitude)
        above = np.clip(shape, 1.82, 14.8)
        brush = ease((cover - .41) * 1.72) * np.clip(.22 * above + .35 * grove, 0., 3.24)
        brush *= ease((metric(edge) - .944) * 18.)
        depth = fraction * ((1 - apron) * above + apron * brush)
        del dome, tint
        # Sink the underside of every open boundary into the surveyed
        # substrate. No triangles bridge to a clearing or a street below.
        D = depth - 1.14
        visible = D > 0.0
        active = visible[:-1, :-1] | visible[:-1, 1:] | visible[1:, :-1] | visible[1:, 1:]
        slope_light = metric(slope)
        detail = depth - blur(blur(depth))
        shade = np.clip(
            -.068 + .802 * slope_light + .028 * depth + .112 * detail + .024 * grove, 0.055, 0.97
        )
        cells = np.flatnonzero(active.ravel()).astype("i")
        row = cells // active.shape[1]
        a = cells + row
        b, c, d = a + 1, a + len(line), a + len(line) + 1
        # Prefer the shorter diagonal and retain a little random variation.
        z = altitude + D

        def score(a, b):
            return sum((k.ravel()[a] - k.ravel()[b]) ** 2 for k in (X, Y, z))

        diag = score(a, d) < score(c, b) * (r.random(a.shape, dtype="f") * 0.35 + 0.825)
        # Counterclockwise triangles, no isolated vertices in the completed mesh.
        faces = np.vstack(
            (
                np.stack((a, b, np.where(diag, d, c)), axis=1),
                np.stack((np.where(diag, a, b), d, c), axis=1),
            )
        )
        used = np.zeros(X.size, dtype=bool)
        used[faces] = True
        ids = np.cumsum(used, dtype="i") - 1
        faces = ids[faces]

        def compress(a):
            return a.ravel()[used]

        verts = np.stack([compress(field) for field in (X, Y, z)], axis=1)
        color = np.ones((len(verts), 4), dtype="f")
        color[:, 0] = np.clip(0.78 + 0.19 * compress(fraction), 0.78, 0.97)
        color[:, 1] = compress(vigor)
        color[:, 2] = compress(shade)
        terrain_object("山林 · 连续冠层 WorldCover", verts, faces, color)

        # Open sprays at the top of exposed stands. These use the same
        # authored alpha-tested broadleaf texture as the near camphor trees,
        # on three nonparallel, oblique branches per apex. They do not turn
        # toward the camera. The shoots are buried into the crown at their base.
        sprouts = np.clip(.084 + .096 * vigor + .041 * grove, .04, .29)
        tips = (depth > 3.11) & (detail > -.22) & (r.random(X.shape, dtype="f") < sprouts)
        count = int(tips.sum())
        stems = np.stack([f[tips] for f in (X, Y, z)], axis=1)
        stems[:, 2] -= .61
        mat = botany.texture(Kit("芽", col, lod=level), True)
        # One mesh covers all mapped stands, including open ridge lines.
        scale = r.uniform(1.26, 3.09, (count, 1)).astype("f")
        az = (
            r.uniform(0, tau, (count, 1))
            + np.arange(3)[None, :] * tau / 3
            + r.uniform(-0.39, 0.39, (count, 3))
        )
        width = scale * r.uniform(0.73, 1.29, az.shape)
        bend = r.uniform(0.21, 0.73, az.shape)
        w = np.stack([np.cos(az), np.sin(az), 0.24 * bend], axis=2) * width[:, :, None]
        h = (
            np.stack([-np.sin(az) * bend, np.cos(az) * bend, r.uniform(0.64, 1.19, az.shape)], axis=2)
            * scale[:, :, None]
        )
        st = stems[:, None, :]
        canopy = np.stack([st - 0.36 * w, st + 0.36 * w, st + h + 0.54 * w, st + h - 0.54 * w], axis=2)
        faces = (
            np.arange(count * 3, dtype="i")[:, None, None] * 4
            + np.array([(0, 1, 2), (0, 2, 3)], dtype="i")[None, :, :]
        )
        tuft = terrain_object("山林 · 林冠嫩梢", canopy, faces, None)
        mesh = tuft.data
        mesh.materials[0] = mat
        tiles = r.choice([0, 0, 0, 1, 1, 2, 7], (count * 3, 1))
        coord = np.array([(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)], dtype="f")
        uv = (np.stack([tiles % 4, 3 - tiles // 4], axis=-1) + coord[None, :, :]) * 0.25
        mesh.uv_layers.new(name="UVMap").data.foreach_set(
            "uv", np.ascontiguousarray(uv, dtype="f").ravel()
        )
    for p in plan["bridges"]:
        stone_bridge(p, col, level)


def stone_bridge(p,col,level):
    b=Kit('博翠湖 · 双池拱桥',col,lod=level)
    (x,y),(u,v)=p[0],p[-1];length=hypot(u-x,v-y)+2
    a=atan2(v-y,u-x);span=length*.5
    def z(r):return .074+.61*(1-(r/span)**2)
    def arch(r):return min(z(r)-.26,-1.94+2.12*max(0,1-abs(r/(span*.62))**2)**.54)
    count=48
    for i in range(count):
        x0=span*(2*i/count-1);x1=x0+length/count
        x=(x0+x1)/2;d=x1-x0
        deck=[(u,v,z(u)+dz) for dz in (-.196,0.) for u,v in [(x0,-4.5),(x1,-4.5),(x1,4.5),(x0,4.5)]]
        b.mesh(deck,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'paving')
        for s in (-1,1):
            b.face([(x0,4.45*s,arch(x0)),(x1,4.45*s,arch(x1)),(x1,4.45*s,z(x1)),(x0,4.45*s,z(x0))][::(-s)],'stone')
            b.box((x,4.3*s,z(x)+.085),(d+.005,.42,.17),'stone')
            b.rod((x0,4.3*s,z(x0)+1.05),(x1,4.3*s,z(x1)+1.05),.074,'stone',8)
            b.rod((x0,4.3*s,z(x0)+.38),(x1,4.3*s,z(x1)+.38),.052,'stone',8)
            b.rod((x,4.3*s,z(x)+.2),(x,4.3*s,z(x)+1.05),.055,'stone',8)
            if i%4==0:
                b.box((x0,4.3*s,z(x0)+.56),(.28,.31,1.12),'stone')
                b.sphere((x0,4.3*s,z(x0)+1.18),.165,'stone')
        b.face([(x0,-4.45,arch(x0)),(x0,4.45,arch(x0)),(x1,4.45,arch(x1)),(x1,-4.45,arch(x1))],'concrete')
    o=b.flush();o.location=((p[0][0]+u)/2,(p[0][1]+v)/2,0);o.rotation_euler.z=a

def axis(plan,col,level):
    b=Kit('旗台与广场地景',col,lod=level)
    for i in range(4):b.box((0,-46,.19+.105*i),(15.2-i*.67,5.55-i*.61,.106),'stone')
    for x in [0]:
        b.cylinder((x,-46,9.6),.125,18,'silver',20,.068)
        b.cylinder((x,-46,.95),.27,.85,'steel',16,.16)
        b.sphere((x,-46,18.69),.12,'gold')
        b.rod((x+.13,-46,.85),(x+.08,-46,18.54),.009,'silver')
    # Raised stone planters and linear drains sit on the paved square.
    c=Kit('入口花箱与排水',col,lod=level)
    for side in (-1,1):
        for j in range(10):
            x=side*(29+3.5*j)
            c.box((x,-47.3,.36),(2.44,2.35,.445),'stone')
            c.box((x,-47.3,.59),(2.24,2.15,.04),'soil')
        c.box((side*19,-41,.141),(34,.134,.016),'slate')
        for j in range(52):
            c.box((side*(2.08+.65*j),-41,.152),(.48,.06,.008),'black')
    obj=c.flush();obj.location=(*plan['origin'],0);obj.rotation_euler.z=radians(plan['yaw'])
    # Flag is a double-curved mesh with a procedural flutter shape key.
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    b=Kit('升旗台 · 旗面',col,lod=level)
    material('carmine','#c21820',.73,0)
    def flagpt(t,q,dz=0):
        return (.1+t*2.88,-46+sin(10*t+1.1*q)*(.075+.18*t)+dz,18.55-q*1.92-.35*t*t+.064*sin(12*t)*t)
    for i in range(36):
        for j in range(24):
            b.face([flagpt((i+u)/36,(j+v)/24) for u,v in [(0,0),(0,1),(1,1),(1,0)]],'carmine')
    for x,y,r,ang in [(5,5,3,0),(10,2,1,3.68),(12,4,1,4.57),(12,7,1,4.99),(10,9,1,5.35)]:
        for i in range(10):
            def point(k):
                a=k*pi/5+ang
                return flagpt((x+r*sin(a)*(1 if k%2==0 else .382))/30,(y-r*cos(a)*(1 if k%2==0 else .382))/20,-.025)
            b.face([flagpt(x/30,y/20,-.025),point(i+1),point(i)],'yellowline')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    if level!=2:
        o.shape_key_add(name='Basis')
        key=o.shape_key_add(name='微风')
        for p in key.data:
            t=p.co.x/3
            p.co.y+=.27*t*sin(t*11+p.co.z*.45)
            p.co.z+=.14*t*cos(t*9)
        key.driver_add('value').driver.expression='0.5+0.45*sin(frame*0.115)'
    # Circular quay and sheltered seating steps, backed by a curved retaining
    # wall. The opening faces the lake, and a central gap connects to the path.
    b=Kit('仲弘楼 · 亲水圆台与弧形座阶',col,lod=level)
    def arc(r0,r1,z0,z1,a,c,mat):
        m=max(3,round(42*(c-a)/pi))
        for i in range(m):
            t=a+(c-a)*i/m;u=a+(c-a)*(i+1)/m
            def pt(r,angle,h):return (12+r*cos(angle),146+r*sin(angle),h)
            v=[pt(r,angle,z) for z in (z0,z1) for r,angle in ((r0,t),(r1,t),(r1,u),(r0,u))]
            b.mesh(v,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    for j in range(6):
        arc(3.48+j*.42,3.92+j*.42,-.78,-.58+j*.143,pi*.5,pi*1.5,'stone')
    for j in range(3):
        for a,c in [(pi*.58,pi*.92),(pi*1.08,pi*1.4)]:
            arc(6.1+j*.97,7.1+j*.97,-.2,.42+.31*j,a,c,'stone')
            arc(6.1+j*.97,6.9+j*.97,.417+.31*j,.48+.31*j,a,c,'wood')
    arc(5.62,6.04,-2.4,-.67,-pi/2,pi/2,'stone')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    b = Kit('博翠湖 · 台阶挡墙',col,lod=level)
    stair_returns(b,plan)
    b.flush()
    # A submerged soil ledge supports the marginal plants and riprap.
    bank = Bank(plan)
    b = Kit('博翠湖 · 种植浅滩',col,lod=level)
    bank.shelf(b)
    b.flush()
    b = Kit('博翠湖 · 岸石',col,lod=level)
    _shore_stones(b, bank)
    stones = b.flush()
    if stones:
        for face in stones.data.polygons:
            face.use_smooth = True
    import yibin_fountain
    yibin_fountain.build(plan,col,level)


def _shore_stones(b, bank):
    for px,py,radius,height in _shore_positions(bank):
        boulder(b,px,py,radius,height,'sandstone')


def _shore_positions(bank):
    rng = Random(710)
    for ring in bank.rings:
        for x,y,u,v,length,nx,ny in ring:
            n = round(length/.97)
            for j in range(n):
                t = length*(j+rng.random())/n
                a,c = x+u*t, y+v*t
                if (abs(a+88.91)<10.5 and abs(c-108.38)<16.5) or hypot(a+21.44,c-64.30)<8.5:
                    continue
                radius = rng.uniform(.38,1.06)
                height = .23+radius*rng.uniform(.50,1.02)+.13*sin(a*.48)
                # Vary submergence and move the centre out of the wall.
                offset = radius*(.49+.28*cos(c*1.7+a*.7))
                # The long straight bank beyond the activity-centre stairs
                # has isolated outcrops with lower rubble and open intervals.
                if -90<a<-86 and 121.2<c<159.6:
                    gaps = ((123.7,1.2),(129.4,2.1),(135.6,1.37),
                            (139.1,.84),(144.9,1.65),(153.7,2.53),(158.6,.85))
                    fringe = min(abs(c-centre)/width for centre,width in gaps)
                    if fringe > 1.39:
                        continue
                    variation = Random(round(c*21904))
                    radius *= max(.52,1.39-.61*fringe)
                    height = .215+radius*variation.uniform(.36,1.04)
                    offset = variation.uniform(.13,1.25)
                px,py = bank.seat(a+nx*offset,c+ny*offset,.09)
                yield px,py,radius,height
