"""Canteen seating. Y44/5 and Y23/682 show black bent sections, round amber
backs and a slim silver board rim. Tube radius, powder coat and cap shape
are estimates. Preserve Y05 datums and the original floor-contact points.
"""

from math import cos, hypot, pi, sin, tau

BRACE = "room_dine_brace"
BEND = "room_dine_bend"
MAPLE = "room_dine_maple"
COLLAR = "room_dine_collar"


def finishes(b):
    """Painted supports are dielectric. Keep the cabinet frames unchanged."""
    for key, shade, rough in (
        (BRACE, "#5f666b", 0.358),
        (BEND, "#5f666b", 0.358),
        (COLLAR, "#5e6368", 0.304),
    ):
        mat = b.define(key, shade, rough, 0.058)
        if not getattr(mat, "node_tree", None) or mat.get("powder"):
            continue
        from lookdev import Graph

        mat["powder"] = True
        mat["soft_fabric"] = key != BRACE
        g = Graph(mat.node_tree)
        p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        xyz = g.node("TexCoord", -1260, 185).outputs["Object"]
        island = g.node("NewGeometry", -1240, 462).outputs["Random Per Island"]
        base = g.remap(island, 0.05, 0.95, 0.84, 1.16, -827, 600, "喷粉批次")
        g.set(p.inputs["Base Color"], g.mix(mat.diffuse_color, base, 1.0, -413, 511, "MULTIPLY"))
        scuffs = g.noise(xyz, 18.0, 2.0, -885, 183, "擦痕")
        g.set(p.inputs["Roughness"], g.remap(scuffs, 0.18, 0.82, rough - 0.095, rough + 0.104, -485, 132))
        g.set(p.inputs["Coat Weight"], 0.17)
        g.set(p.inputs["Coat Roughness"], 0.252)
        stipple = g.noise(xyz, 410.0, 2.0, -868, -93, "喷粉细纹")
        g.set(p.inputs["Normal"], g.bump(stipple, 0.154, 0.000077, -499, -238))

    maple = b.define(MAPLE, "#efbd70", 0.221)
    if not getattr(maple, "node_tree", None) or maple.get("dining_clear"):
        return
    p = next(n for n in maple.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    # Reduce the needle-like default clear coat reflection without muting
    # the ceiling lights or putting artificial marks on the tabletops.
    p.inputs["Coat Weight"].default_value = 0.16
    p.inputs["Coat Roughness"].default_value = 0.108
    links = p.inputs["Roughness"].links
    if links and links[0].from_node.type == "MAP_RANGE":
        ramp = links[0].from_node
        ramp.inputs["To Min"].default_value = 0.255
        ramp.inputs["To Max"].default_value = 0.385
    maple["dining_clear"] = True
    # The seat rail must share the same finish as the tabletop. The
    # latter has a coplanar support loop, keeping its broad face planar.
    maple["soft_fabric"] = True


def strip(n, count):
    faces = [tuple(reversed(range(n)))]
    for start in range(0, n * (count - 1), n):
        for j in range(n):
            a, b = start + j, start + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(n * (count - 1), n * count)))
    return faces


def tube(r, x, y, sign, back_y, back_z):
    """Parallel faces follow the normal of the elliptic return."""
    turns = 5 if r.lod else 12
    # 36x44 mm section with rounded mill edges.
    shape = ((-15, -22), (15, -22), (18, -19), (18, 19), (15, 22), (-15, 22), (-18, 19), (-18, -19))
    points = []
    rise = back_z - 0.517
    for k in range(-2, turns + 1):
        a = max(0, k) * pi / (2 * turns)
        u, v = cos(a), sin(a)
        ny, nz = rise * u, 0.165 * v
        den = hypot(ny, nz)
        for across, out in shape:
            z = 0.517 + rise * v + 0.001 * out * nz / den
            if k < 0:
                z = 0.008 if k == -2 else 0.034
            points.append((x + across * 0.001, y + sign * (back_y + 0.165 * u + 0.001 * out * ny / den), z))
    faces = strip(len(shape), turns + 3)
    if sign < 0:
        faces = [q[::-1] for q in faces]
    r.mesh(points, faces, BEND)


def rail(r, x, y, z):
    """A continuous turned rail. Black end sockets seat over the outer bends."""
    n = 10 if r.lod else 22
    # Axial coordinate, outer radius (mm). Both end caps and centre
    # ferrule use the same closed surface as the wood, with no coplanar rims.
    edge = (
        ((674, 43), (672, 47), (632, 47), (632, 44), (620, 44))
        if r.lod
        else (
            (672, 5),
            (674, 6),
            (674, 42),
            (673.4, 45),
            (671, 47),
            (634, 47),
            (632, 45),
            (632, 44),
            (626, 44),
        )
    )
    neck = () if r.lod else ((-26, 44), (-21, 44), (-19, 47), (19, 47), (21, 44), (26, 44))
    profile = [(-u, v) for u, v in edge] + list(neck) + list(reversed(edge))
    circle = [(cos(tau * j / n), sin(tau * j / n)) for j in range(n)]
    points = [
        (x + u * 0.001, y + 0.001 * radius * c, z + 0.001 * radius * s)
        for u, radius in profile
        for c, s in circle
    ]
    faces = strip(n, len(profile))
    r.mesh(points, faces, COLLAR)
    if not hasattr(r.b, "slots"):
        return
    wood = r.b.slots.setdefault(MAPLE, len(r.b.slots))
    first = len(r.b.indices) - len(faces) + 1
    for i, ((_, a), (_, b)) in enumerate(zip(profile, profile[1:])):
        if a == b == 44:
            r.b.indices[first + i * n : first + (i + 1) * n] = [wood] * n


def board(r, x, y, z, w, d, radius):
    """Form a silver edge and honey laminate from a single closed slab."""
    # Keep the old overall dimensions. A second coplanar ring at the top
    # isolates the planar normals from the small sloping perimeter lip.
    if r.lod:
        outline = [(a * w / 2, b * d / 2, a, b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        profile = ((0, -0.038), (0, 0), (0.002, 0))
    else:
        steps = 5 if w > 1 else 2
        outline = []
        for k, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(steps + 1):
                angle = pi * 0.5 * (k + j / steps)
                u, v = cos(angle), sin(angle)
                outline.append(
                    (a * (w * 0.5 - radius) + radius * u, b * (d * 0.5 - radius) + radius * v, u, v)
                )
        profile = ((0, -0.034), (0, -0.003), (0.002, 0), (0.003, 0))
    points = [(x + a - i * u, y + b - i * v, z + h) for i, h in profile for a, b, u, v in outline]
    n = len(outline)
    faces = strip(n, len(profile))
    r.mesh(points, faces, "room_dine_trim")
    if hasattr(r.b, "slots"):
        wood = r.b.slots.setdefault(MAPLE, len(r.b.slots))
        first = len(r.b.indices) - len(faces) + 1 + n
        r.b.indices[first:] = [wood] * (len(faces) - 1 - n)
