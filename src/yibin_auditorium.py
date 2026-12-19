"""Student centre roof, in local metres above the main roof slab.

The fly tower and the visible metal screen are distinct in Y03 009 and
012. See docs/yibin/lake-photo.md for the plan and elevation estimates.
"""


def profile(w, d):
    """Front, rear and the screen outline looking across the lake."""
    return (-.247*d, .46*d,
            ((-.353*w, 3.60), (.059*w, 3.60), (.165*w, 6.65), (.429*w, 6.65)))


def decks(w, d):
    """Exposed slab extents shared with the standing seams in yibin_roofs."""
    front, rear, line = profile(w, d)
    # Y03 005: high slab ends at v=618, screen at v=606. Take H=20.2
    # from the lake sill for the slab, 5.2 m above the 15 m perimeter.
    return ((line[0][0]+.35, line[2][0], front+.35, rear-.35, 2.50),
            (line[2][0], .394*w, front+.35, rear-.35, 5.20))


def _rail(b, start, end, y, roof):
    """Continuous folded coping with vertical joints at both changes of pitch."""
    verts = [(x, y+dy, roof+z+dz) for dz in (-.135, 0.)
             for (x, z), dy in ((start, -.09), (end, -.09), (end, .09), (start, .09))]
    b.mesh(verts, [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5),
                   (2,3,7,6), (3,0,4,7)], 'frame')


def _screen(b, line, y, roof, side):
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        _rail(b, (x0, z0), (x1, z1), y, roof)
        if b.lod == 2:
            panel = [(x0, y, roof), (x1, y, roof),
                     (x1, y, roof+z1-.1), (x0, y, roof+z0-.1)]
            b.face(panel if side < 0 else panel[::-1], 'cdtuf_gasket')
            continue
        n = max(1, round((x1-x0)/1.35))
        for j in range(n):
            x = x0+(x1-x0)*j/n
            rise = z0+(z1-z0)*j/n-.125
            b.box((x, y, roof+rise/2), (.08, .15, rise), 'frame')
            # Semi-transparent dark-charcoal perforated steel mesh sub-frames &
            # diagonal structural wind bracing on the north/roadside screen (Y03 figs 009/011).
            if side > 0 and j + 1 <= n:
                x_next = x0 + (x1 - x0) * (j + 1) / n
                r_next = z0 + (z1 - z0) * (j + 1) / n - .135
                xm = (x + x_next) * .5
                rm = min(rise, r_next)
                if not b.lod and rm > 1.2:
                    b.box((xm, y + .035, roof + rm * .5), (.024, .035, rm - .08), 'cdtuf_stage_screen')
                    if j % 3 == 0:
                        b.rod((x, y - .04, roof + .14), (x_next, y - .04, roof + rm - .14), .024, 'frame', n=5)
                        b.rod((x_next, y - .04, roof + .14), (x, y - .04, roof + rm - .14), .024, 'frame', n=5)
        # Dramatic sloping diagonal step-down top-chord return flange on north/roadside screen.
        if side > 0 and abs(z1 - z0) > .5:
            b.rod((x0, y + .11, roof + z0 - .07), (x1, y + .11, roof + z1 - .07), .068, 'frame', n=6)
            b.rod((x0, y + .11, roof + z0 - .42), (x1, y + .11, roof + z1 - .42), .036, 'cdtuf_stage_screen', n=6)
    right, high = line[-1]
    b.box((right, y, roof+(high-.125)/2), (.08, .15, high-.125), 'frame')
    if b.lod == 2:
        return
    # The blades run continuously across the low field. Above its coping
    # each starts at the rake. The gaps reveal the stepped roof behind.
    (left, low), (foot, _), (head, _), _ = line
    for a, c, raked in ((.07, low-.13, False), (low-.13, high-.13, True)):
        n = round((c-a)/.14)
        pitch = (c-a)/n
        for j in range(n):
            z = a+pitch*(j+.5)
            x = foot+(head-foot)*(z+.13-low)/(high-low) if raked else left
            b.box(((x+right)/2, y-side*.117, roof+z),
                  (right-x, .108, pitch*.80), 'cdtuf_stage_screen')


def build(b, w, d, roof):
    """Keep the open terrace, air intakes and perimeter copings clear."""
    if b.lod < 2:
        b.define('cdtuf_stage_screen', '#444247', .52, .32)
    for left, right, near, far, rise in decks(w, d):
        x, y = (left+right)/2, (near+far)/2
        b.box((x, y, roof+(rise-.11)/2),
              (right-left, far-near, rise-.11), 'cdtuf_gasket')
        b.box((x, y, roof+rise-.055), (right-left, far-near, .11), 'frame')
    front, rear, line = profile(w, d)
    for side, y in ((-1, front), (1, rear)):
        _screen(b, line, y, roof, side)
    # The end bays read as open frames against the sky in Y03 011/012.
    run = rear-front
    for x, rise in (line[0], line[-1]):
        b.box((x, (front+rear)/2, roof+rise-.0675), (.143, run-.18, .135), 'frame')
        n = max(2, round(run/(3. if b.lod == 2 else 1.38)))
        for j in range(1, n):
            y = front+run*j/n
            b.box((x, y, roof+(rise-.125)/2), (.106, .09, rise-.125), 'frame')
            if not b.lod and x > 0 and j % 3 == 1:
                b.rod((x, y, roof+rise-.17), (.394*w, y, roof+3.97), .043, 'frame', n=6)
        # Fine perforated horizontal mesh transoms on both open end bays (strictly inside rise).
        if b.lod < 2:
            rows = 9 if b.lod == 0 else 5
            for r_i in range(1, rows):
                rz = roof + (rise - .18) * r_i / rows
                b.box((x, (front + rear) * .5, rz), (.035, run - .18, .032), 'cdtuf_stage_screen')
