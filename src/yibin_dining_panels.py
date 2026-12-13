"""Original educational prints in the Y44 dining hall, not transcriptions."""

from pathlib import Path
from random import Random

PAPER = "room_dine_paper"
IMAGE = Path(__file__).resolve().parents[1] / "assets/stationery/dining-print.png"


def _prepare(b):
    mat = b.define(PAPER, "#e8e3d8", 0.36)
    if not getattr(mat, "node_tree", None):
        return
    import bpy
    from lookdev import Graph

    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if shader.inputs["Base Color"].is_linked:
        return
    g = Graph(mat.node_tree)
    print_art = g.node("TexImage", -600, 300, "柱面与桌角 · 示意版画")
    print_art.image = bpy.data.images.load(str(IMAGE), check_existing=True)
    if not print_art.image.packed_file:
        print_art.image.pack()
    g.set(shader.inputs["Base Color"], print_art.outputs[0])
    g.set(shader.inputs["Coat Weight"], 0.14)
    g.set(shader.inputs["Coat Roughness"], 0.19)


def _print(r, centre, right, up, row, col):
    # Looking towards each face in turn, positive U must always be screen right.
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    if hasattr(r.b, "print_uv"):
        bx, by = 256 + col * 512, (340, 1020, 1448)[row]
        h = 314 if row < 2 else 71
        r.b.print_uv[len(r.b.f)] = [
            ((bx + u * 222) / 1024, 1 - (by - v * h) / 1536) for u, v in corners
        ]
    r.b.face(
        [
            r.pt(*(c + (u * a + v * b) / 2 for c, a, b in zip(centre, right, up)))
            for u, v in corners
        ],
        PAPER,
    )


def posters(r, x, y, i, j):
    """Y44/5. Alternate the illustrated and vertical prints on adjacent faces."""
    _prepare(r.b)
    casement = "room_dine_trim"
    for s in (-1, 1):
        idx = (i + 3) // 2 + 4 * j + (8 if s > 0 else 0)
        rng = Random(44050 + idx)
        z = 1.725 + rng.uniform(-0.011, 0.011)
        offset = rng.uniform(-0.009, 0.009)
        for row in (0, 1):
            # 10 mm aluminium edging. The axially aligned card projects
            # 1 mm beyond its carrier but remains behind the folded edge.
            if row:
                a, b, dx, dy = 0, s, -s, 0
            else:
                a, b, dx, dy = s, 0, 0, s
            px, py = x + offset * dx, y + offset * dy

            def backing(dist, width, thickness, height, mat):
                r.box(
                    px + dist * a,
                    py + dist * b,
                    z,
                    width if b else thickness,
                    thickness if b else width,
                    height,
                    mat,
                )

            backing(0.351, 0.445, 0.010, 0.625, casement)
            backing(0.358, 0.426, 0.004, 0.605, "room_dine_porcelain")
            variant = (
                int(idx in (2, 5, 6, 9, 12, 15)) if row else ((idx ^ (idx // 4)) % 2)
            )
            _print(
                r,
                (px + 0.361 * a, py + 0.361 * b, z),
                (0.423 * dx, 0.423 * dy, 0),
                (0, 0, 0.601),
                row,
                variant,
            )


def decal(r, x, y):
    # Y44/5 shows a rusty red strip at one front corner. Its text is illegible.
    row = round((y - 1.225) / 2.5)
    if row == 4 and abs(x) > 12:
        return
    p = Random(round(44_000 + x * 100 + y * 17))
    u = x + 0.551 + p.uniform(-0.016, 0.016)
    v = y - 0.239 + p.uniform(-0.009, 0.009)
    _print(
        r,
        (u, v, 0.75655),
        (0.203, 0.001, 0),
        (-0.00037, 0.076, 0),
        2,
        (row + (x < 0)) % 2,
    )


def grille(r, u, y):
    """Two violet tubes and a metal guard. Type inferred from Y23/682."""
    dark, edge = "room_dine_frame", "room_dine_trim"
    r.box(u, y, 2.622, 0.560, 0.023, 0.218, dark)
    r.box(u, y, 2.735, 0.598, 0.111, 0.017, edge)
    r.box(u, y, 2.510, 0.600, 0.113, 0.028, dark)
    for s in (-1, 1):
        r.box(u + s * 0.283, y, 2.622, 0.028, 0.104, 0.216, dark)
        for z in (2.574, 2.662):
            r.rod(
                (u - 0.255, y + s * 0.029, z),
                (u + 0.255, y + s * 0.029, z),
                0.012,
                "room_dine_violet",
                10,
            )
            for side in (-1, 1):
                r.box(u + side * 0.259, y + s * 0.028, z, 0.021, 0.032, 0.038, edge)
        for k in range(-12, 13):
            r.rod(
                (u + k * 0.021, y + s * 0.049, 2.521),
                (u + k * 0.021, y + s * 0.049, 2.728),
                0.00165,
                dark,
                4,
            )
        for z in (2.545, 2.602, 2.644, 2.702):
            r.rod(
                (u - 0.271, y + s * 0.046, z),
                (u + 0.271, y + s * 0.046, z),
                0.002,
                dark,
                4,
            )
