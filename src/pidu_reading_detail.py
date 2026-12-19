"""A reading bay based on the 2018 library photograph. Placement is inferred."""

from math import cos, sin, pi
from random import Random


def book_row(b, point, length, depth, rise, seed, faces=(-1, 1)):
    """Make one shelf of spines. Web LOD groups adjacent volumes and omits page edges."""
    rng = Random(seed)
    colors = ("pdi_book_0", "pdi_book_1", "pdi_book_3", "pdi_book_4",
              "pdi_book_5", "pdi_book_5", "pdi_parchment", "pdi_stone_light",
              "pdi_cnc_body", "pdi_steel_dark", "pdi_read_oak")
    for side in faces:
        u = -length / 2
        end = -u
        while u < end - .025:
            # Adjacent volumes in a series usually have similar jackets and heights.
            jacket = rng.choice(colors)
            high = min(rise - .022, rng.uniform(.201, .306))
            for _ in range(rng.randint(1, 4 if b.lod < 2 else 2)):
                width = min(end-u, rng.uniform(*((.018, .047), (.028, .052), (.048, .082))[b.lod]))
                if width < .013:
                    break
                height = high + rng.uniform(-.011, .011)
                d = side * (depth / 2 - rng.uniform(.012, .035))
                left, right = u+.001, u+width-.001

                def rect(a, c, low, top, offset, material):
                    pts = [point(x, d+side*offset, h) for x,h in
                           ((a, low), (c, low), (c, top), (a, top))]
                    b.face(pts if side < 0 else pts[::-1], material)

                rect(left, right, 0, height, 0, jacket)
                if b.lod < 2:
                    # Return covers and warm page edges give the jackets real depth.
                    far = side*.023
                    for x in (left, right):
                        pts = [point(x, v, h) for v,h in ((d,0), (far,0), (far,height), (d,height))]
                        b.face(pts if (side < 0) == (x == right) else pts[::-1], jacket)
                    pts = [point(x, v, height) for x,v in ((left,d), (right,d), (right,far), (left,far))]
                    b.face(pts if side < 0 else pts[::-1], "pdi_parchment")
                if b.lod < 2 or rng.random() < .28:
                    at = rng.uniform(.035, .054)
                    rect(left+.002, right-.002, at, at+.032, .0014, "pdi_plaster_white")
                    if not b.lod:
                        rect(left+.004, right-.004, at+.012, at+.017, .002, "pdi_stone_plinth")
                        if rng.random() < .62:
                            rect(left+.002, right-.002, height-.044, height-.036, .0013, "pdi_birch")
                u += width
            if rng.random() < .065:
                u += rng.uniform(.028, .096)


def reading_bay(b, cx, z, ceiling):
    """Keep the balcony edge clear and put low shelving against the outer wall."""
    for name, rgb, rough, metal in (
        ("pdi_read_tile", "#999e96", .17, .04),
        ("pdi_read_column", "#d4d6d1", .28, .46),
        ("pdi_read_green", "#9ab347", .74, 0),
        ("pdi_read_mesh", "#44582f", .81, 0),
        ("pdi_read_shell", "#eaece5", .34, .08),
        ("pdi_read_oak", "#deb07c", .34, 0),
    ):
        b.define(name, rgb, rough, metal)

    # Six bays of dark fins between white beams, with inset longitudinal strips.
    b.box((cx, 0, z + .009), (11.9, 19.1, .018), "pdi_read_tile")
    if b.lod < 2:
        for i in range(-4, 5):
            b.box((cx + i * 1.2, 0, z + .019), (.009, 19.08, .002), "pdi_stone_light")
        for i in range(-7, 8):
            b.box((cx, i * 1.2, z + .021), (11.88, .009, .002), "pdi_stone_light")
    b.box((cx, 0, ceiling - .04), (11.9, 19.1, .08), "pdi_plenum_charcoal")
    b.box((cx, 0, ceiling - .145), (.98, 19.1, .13), "pdi_plaster_white")
    for y in (-9.3, -3.1, 3.1, 9.3):
        b.box((cx, y, ceiling - .15), (11.9, .48, .14), "pdi_plaster_white")
    for side in (-1, 1):
        x = cx + side * 3.22
        for i in range(22 if b.lod < 2 else 11):
            dx = (i + .5) * (5.45 / (22 if b.lod < 2 else 11)) - 2.725
            b.box((x + dx, 0, ceiling - .13), (.047, 18.92, .102), "pdi_steel_dark")
        for y in (-6.2, 0, 6.2):
            for dx in (-1.23, 1.23):
                b.box((x + dx, y, ceiling - .18), (.155, 3.8, .05), "pdi_led_white")

    # Low stacks behind the seats. Shallow grouped spines even at web LOD,
    # so the aisle reads as shelving rather than a blank wall.
    for x in (cx-3.1, cx+.24, cx+3.58):
        y = 8.14
        b.box((x, y, z+.68), (3.3, .035, 1.27), "pdi_mahogany")
        for dx in (-1.617, 0, 1.617):
            b.box((x+dx, y, z+.68), (.066, .53, 1.32), "pdi_read_oak")
        for tier in range(4):
            base = z + .09 + tier*.408
            b.box((x, y, base), (3.30, .525, .048), "pdi_mahogany")
            if tier == 3:
                continue
            for side in (-1, 1):
                def point(u, v, h):
                    return x + side*.81 + u, y + v, base + .025 + h

                book_row(b, point, 1.528, .52, .35, round(x*1000)+tier*45+side)

    # Two islands with breaks between the opposed arcs for access.
    floor = z + .018
    for y in (-3.1, 3.1):
        height = ceiling - floor - .18
        n = (32, 20, 14)[b.lod]
        b.cylinder((cx, y, floor + height / 2), .50, height, "pdi_read_column", n=n)
        for dz in (.06, 1.1, 2.14):
            b.cylinder((cx, y, floor + dz), .506, .018, "pdi_stone_plinth", n=n)
        for side in (-1, 1):
            # Wedge-shaped leaves share radial edges, preventing overlapping tops.
            a0 = 0 if side == 1 else pi
            for i in range(5):
                angle = a0 + (i - 2) * .478
                vs = [(cx + r*cos(a), y + r*sin(a), floor + h)
                      for h in (.685, .765)
                      for r, a in ((.995, angle - .238), (1.79, angle - .238),
                                   (1.79, angle + .238), (.995, angle + .238))]
                b.mesh(vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "pdi_read_oak")
                c, s = cos(angle), sin(angle)

                def part(u, v, h, size, material):
                    b.box((cx + u*c - v*s, y + u*s + v*c, floor + h), size, material, angle)

                for radius in (1.12, 1.61):
                    part(radius, -.26, .342, (.065, .065, .685), "pdi_oak_warm")
                    if i == 4:
                        part(radius, .26, .342, (.065, .065, .685), "pdi_oak_warm")
                # White cantilever frame, green mesh back and lime cushion.
                # Small differences in pull-out and yaw, within the same chair bay.
                angle += .037*sin(i*9 + y + side)
                c, s = cos(angle), sin(angle)
                pull = .066*cos(5*i - y + side)
                part(2.06+pull, 0, .46, (.42, .47, .08), "pdi_read_green")
                part(2.275+pull, 0, .73, (.045, .485, .35), "pdi_read_shell")
                part(2.275+pull, 0, .73, (.056, .429, .29), "pdi_read_mesh")
                for dy in (-.212, .212):
                    part(2.046+pull, dy, .025, (.432, .026, .036), "pdi_read_shell")
                    part(1.84+pull, dy, .236, (.028, .026, .42), "pdi_read_shell")
                    part(2.25+pull, dy, .52, (.03, .026, .19), "pdi_read_shell")
                    if b.lod < 2:
                        part(2.05+pull, dy, .415, (.44, .032, .025), "pdi_read_shell")
                if (i + side) % 3 == 0:
                    part(1.40, .055, .778, (.235, .323, .026), "pdi_book_1")
                    for dv in (-.076, .076):
                        part(1.40, .055 + dv, .795, (.226, .145, .016), "pdi_parchment")
