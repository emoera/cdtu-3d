"""Canteen service fixtures in metres. Compare Y44, image 4.

The low dark shell, blue display, trim and warm lightboxes are visible.
Profiles, counts, decorative plates and contactless icon are illustrative.
The source photograph is neither a texture nor a dependency of this asset.
"""
from math import cos, pi, sin
from pathlib import Path

ATLAS = Path(__file__).resolve().parents[1] / 'assets/stationery/dining-counter.jpg'
COLS = 6
TILE = (224, 192)
LCD = (8, 1160, 288, 160)
SIZE = (1344, 1328)


def _surface(mat, glass):
    """Introduce fine mould grain and patches of polish from handling."""
    if not getattr(mat, 'node_tree', None) or mat.get('dine_surface'):
        return
    from lookdev import Graph

    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coords = g.node('TexCoord', -1540, -190, '机身米制坐标').outputs['Object']
    brushed = g.vec('MULTIPLY', coords, (.74, 2.1, 1.8), -1310, -216)
    marks = g.noise(brushed, 65., 4., -1070, -167, '清洁擦拭与磨光')
    lo, hi = (.10, .163) if glass else (.235, .302)
    g.set(p.inputs['Roughness'], g.remap(marks, .32, .65, lo, hi, -735, -224))
    if not glass:
        grain = g.noise(coords, 442., 2., -1056, -613, '注塑细纹')
        g.set(p.inputs['Normal'], g.bump(grain, .31, .000112, -715, -692))
        g.set(p.inputs['Coat Weight'], .11)
    mat['dine_surface'] = True


def _lit(b, screen):
    key = 'room_dine_' + ('lcd' if screen else 'plates')
    mat = b.define(key, '#407fba' if screen else '#f2c497', .115 if screen else .28)
    if not getattr(mat, 'node_tree', None) or mat.get('dine_lit'):
        return key
    import bpy
    from lookdev import Graph

    g = Graph(mat.node_tree)
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    art = g.node('TexImage', -630, 247, '待机示意' if screen else '食材装饰图')
    art.image = bpy.data.images.load(str(ATLAS), check_existing=True)
    if not art.image.packed_file:
        art.image.pack()
    g.set(shader.inputs['Base Color'], art.outputs['Color'])
    g.set(shader.inputs['Emission Color'], art.outputs['Color'])
    g.set(shader.inputs['Emission Strength'], .27 if screen else .58)
    g.set(shader.inputs['Coat Weight'], .35 if screen else .12)
    if screen:
        _surface(mat, True)
    mat['dine_lit'] = True
    mat['note'] = 'Y44 仅可辨识明暗和配色。装饰图和待机图形均为程序绘制。'
    return key


def _decal(b, face, rect, uv):
    if hasattr(b, 'print_uv'):
        x, y, w, h = rect
        b.print_uv[face] = [((x + 3 + u*(w - 6))/SIZE[0], 1 - (y + 3 + (1-v)*(h - 6))/SIZE[1])
                            for u, v in uv]


def panels(r, index, x, y, span):
    """Three slim aluminium snap frames, mounted against the bulkhead."""
    step = (span - .049) / 3
    width = 3*step
    casing = 'room_dine_frame'
    r.box(x, y - .1325, 2.609, width, .04, .56, casing)
    if not r.lod:
        for side in (-1, 1):
            r.box(x, y - .157, 2.609 + side*.27, width, .009, .02, 'room_dine_trim')
        for k in range(4):
            r.box(x + step*(k-1.5), y - .157, 2.609, .016, .009, .52, casing)
    ink = _lit(r.b, False)
    corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for j in range(3):
        n = index * 3 + j
        rect = ((n % COLS) * TILE[0], (n // COLS) * TILE[1], *TILE)
        _decal(r.b, len(r.b.f), rect, corners)
        r.pane(x + step*(j-1), y - .153, 2.349, step - .016, 2.869, ink)


def _outline(a, b, radius, divisions):
    # Half widths in the counter plane. Trace the mould counterclockwise.
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(divisions + 1):
            angle = (i + j/divisions)*pi/2
            yield (sx*(a - radius) + radius*cos(angle), sy*(b - radius) + radius*sin(angle))


def _case(r, x, y, body, bezel):
    """Close the whole reader with one face on the LCD, no overlapping lids."""
    b = r.b
    vertices, faces, palette = [], [], []
    for offset, layers in ((0., body), (-.022, bezel)):
        for a, d, radius, z, slope, material in layers:
            ring = list(_outline(a, d, radius, 1 if r.lod else 5))
            n, start = len(ring), len(vertices)
            vertices.extend((x + u, y + v + offset, z + slope*(v + offset)) for u, v in ring)
            if start == 0:
                faces.append(tuple(reversed(range(n))))
            else:
                for i in range(n):
                    j = (i + 1) % n
                    faces.append((start - n + i, start - n + j, start + j, start + i))
            palette.extend([material]*(len(faces) - len(palette)))
    faces.append(tuple(range(start, start + n)))
    first = len(b.f)
    r.mesh(vertices, faces, _lit(b, True))
    for i, material in enumerate(palette):
        b.indices[first + i] = b.slots.setdefault(material, len(b.slots))
    _decal(b, len(b.f) - 1, LCD, [(.5 + .5*u/a, .5 + .5*v/d) for u, v in ring])


def terminal(r, x, y):
    """Approximate Y44's low reader on the .954 m sill, open around the slot."""
    rubber, dark = 'room_dine_feet', 'room_dine_case'
    seal = 'room_dine_frame'
    r.b.define(rubber, '#1e1e1d', .67)
    _surface(r.b.define(dark, '#393534', .27, .13), False)
    for s in (-1, 1):
        if r.lod:
            r.box(x+s*.075, y, .956, .017, .15, .004, rubber)
        else:
            for t in (-1, 1):
                u, v = x+s*.081, y+t*.077
                r.rod((u, v, .954), (u, v, .958), .009, rubber, 10)
    # In the close mesh include the mould split, burnished return and a seal.
    body = [(.092, .098, .014, .958, 0., rubber)]
    if not r.lod:
        body += [(.099, .105, .019, .963, 0., rubber),
                 (.102, .108, .021, .974, 0., dark),
                 (.102, .108, .021, .981, .043, dark),
                 (.100, .106, .019, .982, .043, seal),
                 (.100, .106, .019, .984, .043, rubber)]
    body += [(.102, .108, .021, .985, .043, dark),
             (.101, .107, .020, 1.011, .179, dark)]
    if not r.lod:
        body += [(.098, .104, .017, 1.015, .179, dark)]
    body += [(.093, .099, .014, 1.017, .179, dark)]
    bezel = [(.083, .053, .008, 1.017, .179, dark),
             (.080, .050, .006, 1.019, .179, dark),
             (.072, .040, .004, 1.019, .179, seal)]
    _case(r, x, y, body, bezel)
