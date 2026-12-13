"""Canteen plants. Y44/5 shows broad leaves around a dark upright beside
the near pier. Its use as a stake, the climbing habit, pot and dimensions
are estimates. The plant species cannot be identified from this view.
"""

from math import cos, pi, sin, tanh, tau
from random import Random

STEM = "room_dine_stem"
LEAF = "room_dine_leaf"
HERB = "room_dine_herb"


def _finishes(b):
    b.define("room_dine_stake", "#393328", 0.84)
    stem = b.define(STEM, "#67803e", 0.46)
    if getattr(stem, "node_tree", None):
        stem["soft_fabric"] = True
    for name, colour, rough in ((LEAF, "#336933", 0.391), (HERB, "#528039", 0.54)):
        mat = b.define(name, colour, rough)
        if not getattr(mat, "node_tree", None) or mat.get("soft_fabric"):
            continue
        from lookdev import Graph

        mat["soft_fabric"] = True
        g = Graph(mat.node_tree)
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        output = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
        uv = g.node("TexCoord", -1420, 45).outputs["UV"]
        across = g.vec("DOT_PRODUCT", uv, (1, 0, 0), -1170, 253)
        width = g.op("ABSOLUTE", across, 0, -954, 315)
        rib = g.remap(width, 0, 0.034, 0.34, 0, -719, 351, "主叶脉")
        mottling = g.noise(uv, 4.5, 2.5, -1120, -65, "叶面蜡质")
        island = g.node("NewGeometry", -1185, 687).outputs["Random Per Island"]
        shade = g.remap(island, 0, 1, 1.01, 1.76, -884, 690, "叶龄")
        base = g.mix(mat.diffuse_color, shade, 1, -639, 687, "MULTIPLY")
        green = g.mix(base, (0.217, 0.36, 0.052, 1), rib, -389, 457)
        g.set(shader.inputs["Base Color"], green)
        g.set(
            shader.inputs["Roughness"], g.remap(mottling, 0.2, 0.8, rough - 0.09, rough + 0.07, -638, 0)
        )
        thin = g.node("BsdfTranslucent", 0, -488, "叶背透光")
        g.set(thin.inputs["Color"], green)
        mix = g.node("MixShader", 363, 170, "薄叶")
        g.set(mix.inputs[0], 0.24)
        g.set(mix.inputs[1], shader.outputs[0])
        g.set(mix.inputs[2], thin.outputs[0])
        g.set(output.inputs["Surface"], mix.outputs[0])
        output.location = (561, 170)


def _tube(r, points, start, end, sides):
    """Continuous tapered rings for upright stems and arched petioles."""
    from mathutils import Vector
    from yibin_dining_steel import strip

    path = [Vector(p) for p in points]
    last = len(path) - 1
    verts = []
    for i, p in enumerate(path):
        tangent = (path[min(i + 1, last)] - path[max(0, i - 1)]).normalized()
        if not i:
            u = tangent.orthogonal().normalized()
        v = tangent.cross(u).normalized()
        u = v.cross(tangent)
        radius = start + (end - start) * i / last
        for j in range(sides):
            a = tau * j / sides
            verts.append(p + radius * (cos(a) * u + sin(a) * v))
    r.mesh(verts, strip(sides, len(points)), STEM)


def _blade(r, point, base, angle, length, tilt, rng, finish, canopy):
    """Lay out both margins in a rotating frame normal to the curved midrib."""
    u, v = cos(angle), sin(angle)
    bend = rng.uniform(0.78, 1.43)
    width = length * rng.uniform(0.28, 0.39)
    roll, twist = rng.uniform(-0.51, 0.51), rng.uniform(-0.58, 0.58)
    cup, skew = rng.uniform(-0.21, 0.11), rng.uniform(-0.17, 0.17)
    stations = ((0.07, 0.72), (0.19, 1), (0.38, 0.96), (0.60, 0.72), (0.78, 0.42), (0.92, 0.15))
    if r.lod:
        stations = ((0.14, 0.93), (0.43, 0.92), (0.77, 0.42))
    vertices = [point(*base)]
    uv = [(0, 0)]
    faces = [(0, 1, 2), (0, 2, 3)]
    for t, span in (*stations, (1, 0)):
        slope = tilt - bend * t
        run = length * (sin(tilt) - sin(slope)) / bend
        rise = length * (cos(slope) - cos(tilt)) / bend
        k = len(vertices)
        if k > 1 and span:
            faces.extend(((j - 3, j, j + 1, j - 2) for j in (k, k + 1)))
        elif not span:
            faces.extend(((k - 3, k, k - 2), (k - 2, k, k - 1)))
        for side in (-1, 0, 1) if span else (0,):
            offset = span * side * (1 + side * skew)
            bank = roll + twist * t + side * cup
            across = width * offset * cos(bank)
            lift = width * offset * sin(bank)
            d = run - sin(slope) * lift
            vertices.append(
                point(
                    base[0] + u * d - v * across,
                    base[1] + v * d + u * across,
                    base[2] + rise + cos(slope) * lift,
                )
            )
            uv.append((offset, t))
    # Lift or drop the petiole a little where neighbouring blades would cut
    # through one another. The outline and the attached vein stay together.
    from mathutils.bvhtree import BVHTree

    for shift in (0, 0.016, -0.016, 0.032, -0.032, 0.048, -0.048, 0.064, 0.080):
        adjusted = [(x, y, z + shift) for x, y, z in vertices]
        hull = BVHTree.FromPolygons(adjusted, faces)
        if not any(hull.overlap(other) for other in canopy):
            break
    canopy.append(hull)
    if hasattr(r.b, "print_uv"):
        for i, face in enumerate(faces, len(r.b.f)):
            r.b.print_uv[i] = [uv[k] for k in face]
    r.mesh(adjusted, faces, finish)
    return shift


def grow(r, x, y, rng):
    _finishes(r.b)
    # The 30 detailed leaves retain two uniform draws and one choice each.
    # Extra variation and the lighter film model use their own local streams.
    shape = Random(f"{x:.3f},{y:.3f}")
    if r.lod:
        rng = Random(f"film:{x:.3f},{y:.3f}")

    def point(dx, dy, z):
        # Ease the outermost tips away from the pier and the nearest table.
        limit = 0.265 if x * dx < 0 else 0.410
        if abs(dx) > limit - 0.09:
            dx = (1 if dx > 0 else -1) * (limit - 0.09 + 0.09 * tanh((abs(dx) - limit + 0.09) / 0.09))
        return x + dx, y + dy, z

    canopy = []
    phase = shape.uniform(0, tau)
    top = shape.uniform(1.005, 1.135)
    r.rod((x, y, 0.41), (x, y, top), 0.022, "room_dine_stake", 6 if r.lod else 10)
    winding = shape.uniform(-1.23, 1.23)
    for j, count in enumerate((5, 4, 4, 3) if r.lod else (9, 8, 7, 6)):
        azimuth = phase + pi * j / 2 + shape.uniform(-0.19, 0.19)
        height = top - shape.uniform(0.055, 0.12) - j * shape.uniform(0.044, 0.099)
        spread = shape.uniform(0.058, 0.117)
        path = []
        for i in range(count + 1):
            t = i / count
            a = azimuth + winding * t
            radius = 0.026 + spread * (1 - t) ** 2
            dx, dy = radius * cos(a), radius * sin(a)
            z = 0.411 + t * (height - 0.411)
            path.append(point(dx, dy, z))
            if i == 0:
                continue
            bearing = a + (-1) ** i * shape.uniform(0.38, 0.97)
            reach = rng.uniform(0.077, 0.164)
            length = rng.uniform(0.165, 0.258)
            colour = rng.choice((HERB, LEAF))
            dz = shape.uniform(0.044, 0.116)
            tip = dx + reach * cos(bearing), dy + reach * sin(bearing), z + dz
            tilt = shape.uniform(-0.22, 0.36) + 0.44 * t
            angle = bearing + shape.uniform(-0.46, 0.46)
            dz += _blade(r, point, tip, angle, length, tilt, shape, colour, canopy)
            # Quadratic rise. Petioles leave their nodes upright and ease
            # into the flatter base of the leaf without a sharp elbow.
            arc = [path[-1]]
            if not r.lod:
                for s in (1 / 3, 2 / 3):
                    d = reach * s * (0.50 + 0.50 * s)
                    h = dz * s * (1.72 - 0.72 * s)
                    arc.append(point(dx + d * cos(bearing), dy + d * sin(bearing), z + h))
            arc.append(point(tip[0], tip[1], z + dz))
            _tube(r, arc, 0.004, 0.002, 3)
        _tube(r, path, 0.007, 0.004, 3 if r.lod else 5)
