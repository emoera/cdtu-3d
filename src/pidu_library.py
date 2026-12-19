"""Window construction and roof details specific to the Pidu library.

The gate photograph (dimg04.c-ctrip.com/images/1mc1v12000azyvgqf5FA8.jpg)
and BV1WQ4y1a745 at 34–36 s show the sliding lights, paired slots and roof
profiles. The positions of individual curtains and office fittings are inferred.
"""

from math import cos, pi, sin
from random import Random


def tower_widths(width):
    """Half spans of the whole tower and its central six reading bays."""
    # The six lights occupy about 30% of the high block in the gate photograph.
    span = min(width * .275, 17.)
    return span, span * .565


def palette(b):
    for name, color, rough, metal in (
        ("ashlar", "#b6ada7", .73, 0),
        ("pier", "#bfb8b3", .69, 0),
        ("riser", "#a9a198", .77, 0),
        ("arris", "#f3f2ed", .61, 0),
        ("joint", "#887d72", .76, 0),
        ("rail", "#313b41", .36, .33),
        ("slide", "#586970", .39, .27),
        ("linen", "#ded9c9", .86, 0),
        ("sage", "#a7b3af", .88, 0),
        ("canvas", "#958d80", .87, 0),
        ("blue", "#506792", .46, .31),
        ("zinc", "#35476b", .41, .38),
        ("flashing", "#626e76", .47, .31),
        ("deck", "#b6a78d", .87, 0),
        ("weathered", "#ab9e89", .87, 0),
        ("sand", "#bcae91", .87, 0),
        ("drain", "#7d7463", .87, 0),
        ("dial", "#ecd298", .35, .32),
        ("return", "#8d8980", .80, 0),
        ("oak", "#90705a", .69, 0),
        ("files", "#577687", .72, 0),
    ):
        b.define("pd_lib_" + name, color, rough, metal)

    # One surface per sheet of glass. The same tint families have dielectric
    # reflection and transmission in Cycles and a portable alpha in the GLB.
    for name, color, opacity, tint, reflection, minimum in (
        ("cloud", "#95acb9", .52, (.78, .83, .87), (.54, .62, .74), .43),
        ("cool",  "#738c9d", .44, (.68, .77, .86), (.41, .48, .63), .32),
        ("shade", "#4f626e", .55, (.59, .64, .70), (.25, .32, .44), .24),
        ("vent",  "#33404b", .37, (.69, .77, .79), (.18, .23, .30), .10),
    ):
        mat = b.define("pd_lib_glass_" + name, color, .11, .16)
        if mat.get("library_glazing"):
            continue
        mat["library_glazing"] = True
        if b.lod == 2:
            mat.diffuse_color[3] = opacity
            shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            shader.inputs["Alpha"].default_value = opacity
        else:
            from pidu_look import _clear_architectural_glass
            _clear_architectural_glass(mat, tint + (1.,), reflection + (1.,), minimum)
            # A dusty exterior coating scatters some daylight. This leaves
            # the actual reflections and the unlit furniture visible together.
            tree = mat.node_tree
            output = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
            existing = output.inputs[0].links[0].from_socket
            scatter = tree.nodes.new("ShaderNodeBsdfDiffuse")
            scatter.inputs["Color"].default_value = (*reflection, 1.)
            scatter.location = (-110, -300)
            layer = tree.nodes.new("ShaderNodeMixShader")
            layer.location = (170, 80)
            output.location = (410, 80)
            layer.inputs[0].default_value = {"cloud": .20, "cool": .14, "shade": .08, "vent": .02}[name]
            tree.links.new(existing, layer.inputs[1])
            tree.links.new(scatter.outputs[0], layer.inputs[2])
            tree.links.new(layer.outputs[0], output.inputs[0])


def wall(f, u, width, bottom, top, front, material, back=-.78, jamb=False):
    """Stone between two levels, set to the outer face at front."""
    if f.lod == 2 and jamb:
        # The adjacent lintel and sill already close the ends of every jamb.
        a, b = u-width/2, u+width/2
        pts = [f.pt(x, y, z) for z in (bottom, top)
               for x, y in ((a, front), (b, front), (b, back), (a, back))]
        f.b.mesh(pts, [(0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], material)
    else:
        f.box(u, (front + back) / 2, (top + bottom) / 2,
              width, front - back, top - bottom, material)


def strip(f, x, out, z, w, h, material, thickness=.064):
    if f.lod == 2:
        f.sheet(x, out, z, w, h, material)
    else:
        f.box(x, out - thickness / 2, z, w, thickness, h, material)


def _curtain(f, x, depth, bottom, top, width, color):
    # Give the hem the same folds as the leading edge of the curtain.
    n = max(2, round(width / (.25 if f.lod == 2 else .063)))
    verts = []
    for j in range(n + 1):
        u = x + (j / n - .5) * width
        y = depth - .057 * (j % 2)
        verts.extend((f.pt(u, y, bottom + .014 * (j % 2)), f.pt(u, y, top)))
    f.b.mesh(verts, [(j, j+2, j+3, j+1) for j in range(0, 2*n, 2)], color)


def _window(f, u, out, bottom, top, width, rng, kind):
    """A top light and separately tracked sliding sashes in a deep reveal."""
    h, z = top - bottom, (top + bottom) / 2
    lo = u - width / 2
    n = 1 if kind == "slot" else max(2, min(5, round(width / .72)))
    pane = width / n
    rail = "pd_lib_rail"
    glass = rng.choices(("cloud", "cool", "shade"), (3, 6, 2))[0]
    if kind == "slot":
        glass = "shade"
    clear = kind == "lobby"
    tone = "pd_clear_glass" if clear else "pd_lib_glass_" + glass
    sliding = kind in ("reading", "office") and rng.random() < .30
    split = bottom + h * (.66 if kind != "gallery" else .73)
    if sliding:
        # A partially withdrawn sash leaves the darker insect screen behind
        # it. The return rail overlaps the neighbouring light.
        index = rng.randrange(1, n)
        shift = rng.uniform(.33, .86) * pane
        x = lo + index * pane
        f.sheet(u, out, (split + top) / 2, width, top - split, tone)
        f.sheet((x + lo) / 2, out, (bottom + split) / 2, x - lo, split - bottom, tone)
        if index + 1 < n:
            end = lo + width
            f.sheet((end + x + pane) / 2, out, (bottom + split) / 2,
                    end - x - pane, split - bottom, tone)
        f.sheet(x + pane / 2, out - .075, (bottom + split) / 2,
                pane, split - bottom, "pd_lib_glass_vent")
        f.sheet(x + pane / 2 - shift, out + .044, (bottom + split) / 2,
                pane, split - bottom, tone)
        for edge in (x-shift, x+pane-shift):
            strip(f, edge, out + .102, (bottom + split) / 2,
                  .049, split - bottom, "pd_lib_slide")
    else:
        f.sheet(u, out, z, width, h, tone)
    for i in range(n + 1):
        strip(f, lo + i*pane, out + .052, z, .048, h, rail)
    strip(f, u, out + .062, split, width, .057, rail)
    if f.lod < 2 or kind == "attic":
        for zz in (bottom, top):
            strip(f, u, out + .066, zz, width + .04, .066, rail)
        if kind == "attic":
            strip(f, u, out + .069, bottom + h * .25, width, .052, rail)
    if clear or kind in ("slot", "stair", "attic", "gallery"):
        return

    state = rng.random()
    color = rng.choice(("pd_lib_linen", "pd_lib_sage", "pd_lib_canvas"))
    if state < .17:
        count = rng.randint(1, min(n, 3))
        drop = h * rng.uniform(.38, .85)
        x = lo + (rng.randint(0, n-count) + count/2) * pane
        f.sheet(x, out - .16, top - drop/2, count*pane-.03, drop, color)
        strip(f, x, out - .14, top - drop, count*pane-.02, .035, "pd_lib_slide")
    elif state < (.82 if kind == "office" else .67):
        side = rng.choice((-1, 1))
        for sign in ((side, -side) if state < .43 else (side,)):
            span = width * rng.uniform(.08, .39)
            _curtain(f, u + sign*(width-span)/2, out-.19, bottom-.03, top+.025, span, color)


def row(f, u, width, bays, opening, bottom, top, front, rng,
        kind="reading", stone="pd_lib_ashlar"):
    """Close all space outside the lights, including the reveals at both ends."""
    rise = top - bottom
    sill, head = {
        "reading": (.29, .80), "office": (.27, .83), "slot": (.28, .81),
        "attic": (.18, .83), "lobby": (.22, .90), "gallery": (.11, .94),
        "stair": (.03, .97),
    }[kind]
    z0, z1 = bottom + rise*sill, bottom + rise*head
    pitch = width / bays
    pier = pitch - opening
    wall(f, u, width, bottom, z0, front, stone)
    wall(f, u, width, z1, top, front, stone)
    for i in range(bays+1):
        x = u + (i - bays/2)*pitch
        edge = i in (0, bays)
        if edge:
            x += (.25 if i == 0 else -.25) * pier
        wall(f, x, pier/2 if edge else pier, z0, z1, front, stone, jamb=True)
    if kind in ("reading", "office", "slot"):
        strip(f, u, front+.016, z1+.19, width, .064, "pd_lib_joint", .029)
    for i in range(bays):
        x = u + (i+.5 - bays/2)*pitch
        _window(f, x, front-.24, z0, z1, opening, rng, kind)
        if f.lod < 2 and kind not in ("stair", "gallery"):
            f.box(x, front-.058, z0-.031, opening+.15, .42, .071, "pd_lib_pier")
            f.box(x, front-.096, z1+.069, opening+.15, .30, .115, stone)
            if f.lod == 0:
                f.box(x, front+.134, z0-.059, opening+.14, .024, .035, "pd_lib_joint")


def roof(b, cx, cy, z, w, d, rise, inset, crown=False):
    """Folded blue sheet metal on the slopes, warm flat deck inside the coping."""
    def point(side, x, y, h):
        ca, sa = cos(side*pi/2), sin(side*pi/2)
        return (cx + ca*x + sa*y, cy + sa*x - ca*y, z+h)

    # Roof hips turn the standing seams parallel to the real fall line.
    for side in range(4):
        a, r = ((w, d) if side % 2 == 0 else (d, w))
        a, r = a/2, r/2
        levels = [(0., 0.), (rise, inset)]
        if crown:
            levels.insert(1, (rise*.46, inset*.17))
        for (h0, k0), (h1, k1) in zip(levels, levels[1:]):
            b.face([point(side, s*(a-k), r-k, hh)
                    for s,k,hh in ((-1,k0,h0), (1,k0,h0), (1,k1,h1), (-1,k1,h1))], "pd_lib_blue")
            b.rod(point(side, a-k0, r-k0, h0), point(side, a-k1, r-k1, h1), .071, "pd_lib_zinc", n=5)
            # Keep seams vertical in elevation, trimming the outside ones
            # against the hips instead of fanning them towards the corners.
            spacing = .78 if b.lod == 2 else .39
            count = int((a-k0-.09)/spacing)
            for i in range(-count, count+1):
                x = i*spacing
                end = min(k1, a-abs(x)-.06)
                high = h0+(h1-h0)*(end-k0)/(k1-k0)
                if b.lod == 2:
                    b.face([point(side, x+dx, r-k+.016, hh) for dx,k,hh in
                            ((-.042,k0,h0),(.042,k0,h0),(.042,end,high),(-.042,end,high))], "pd_lib_zinc")
                else:
                    fold = ((-.058,0.), (-.022,.047), (.022,.047), (.058,0.))
                    pts = [point(side,x+dx,r-k+dr,hh) for hh,k in ((h0,k0),(high,end))
                           for dx,dr in fold]
                    b.mesh(pts, [(0,1,5,4), (1,2,6,5), (2,3,7,6)], "pd_lib_zinc")
            if h0 > 0:
                b.box(point(side, 0, r-k0, h0), (2*(a-k0), .13, .093), "pd_lib_zinc", side*pi/2)

        # Light parapet with taller end blocks and folded metal coping.
        half, edge = a - inset, r - inset
        height = .76 if crown else .53
        step = .56 if crown else .30
        cap = min(half*.38, 2.5 if crown else 1.5)
        for x, length, h in ((0, 2*(half-cap), height),
                             (-half+cap/2, cap, height+step), (half-cap/2, cap, height+step)):
            b.box(point(side, x, edge-.11, rise+h/2), (length, .24, h), "pd_lib_arris", side*pi/2)
            b.box(point(side, x, edge-.11, rise+h), (length+.028, .36, .09),
                  "pd_lib_flashing", side*pi/2)
        b.box(point(side, 0, r-.08, -.01), (a*2+.08, .28, .13), "pd_lib_zinc", side*pi/2)

    # The mineral deck and drainage strips catch the light in the high
    # rear view of BV1ZD4y1i71g at 31 s.
    width, depth = w-2*inset, d-2*inset
    if crown:
        # Retain the daylight well above the reading galleries. Its small
        # rooflight and glazing-bar spacing are inferred from the inner shaft.
        from pidu_facades import _ring
        _ring(b, width, depth, (9., 10.), z+rise-.14, z+rise, "pd_lib_deck")
        b.face([(x,y,z+rise+.12) for x,y in ((-4.5,-5.),(4.5,-5.),(4.5,5.),(-4.5,5.))],
               "pd_lib_glass_cool")
        for i in range(-3, 4):
            border = abs(i) == 3
            dim = .24 if border else .08
            m = "pd_lib_pier" if border else "pd_lib_flashing"
            b.box((1.5*i, 0, z+rise+.13), (dim, 10.22, dim+.06), m)
            b.box((0, 5*i/3, z+rise+.115), (9., dim, dim+.07), m)
    else:
        b.box((cx, cy, z + rise - .07), (width, depth, .14), "pd_lib_deck")
    # Large membrane patches have slightly different weathering. The deck
    # under them remains continuous, also at the glazing curb and in the web LOD.
    if b.lod < 2:
        rng = Random(round((cx+100)*10+z))
        nx, ny = max(2, round(width/3.6)), max(2, round(depth/3.6))
        for j in range(ny):
            y0, y1 = [(k/ny-.5)*(depth-1.05) for k in (j,j+1)]
            for i in range(nx):
                x0, x1 = [(k/nx-.5)*(width-1.05) for k in (i,i+1)]
                if crown and x1 > -4.7 and x0 < 4.7 and y1 > -5.2 and y0 < 5.2:
                    continue
                mat = rng.choice(("pd_lib_weathered", "pd_lib_deck", "pd_lib_sand"))
                if mat != "pd_lib_deck":
                    b.face([(cx+x, cy+y, z+rise+.003) for x,y in
                            ((x0,y0),(x1,y0),(x1,y1),(x0,y1))], mat)
    for axis, (length, span) in enumerate(((width, depth), (depth, width))):
        n = max(2, round(span/3.6))
        for j in range(n+1):
            offset = (j/n-.5)*(span-1.05)
            if crown and abs(offset) < 5.2:
                continue
            t = .21 if j in (0,n) else .048
            b.box((cx+axis*offset, cy+(1-axis)*offset, z+rise+.009+axis*.007),
                  (length-.76, t, .012), "pd_lib_drain", axis*pi/2)
