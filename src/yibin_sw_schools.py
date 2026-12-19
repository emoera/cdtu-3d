"""Two outlying campuses on University Road, west of the Lingang precinct.

The footprints and four Xihua courts are OSM features. Secondary courts,
storeys without OSM levels, roof pitches and openings are inferred at
district scale. Sources and survey limits are in docs/yibin/outskirts.md.
"""
from math import atan2, ceil, cos, hypot, radians, sin

# Additional open courts estimated from the SUSE campus guide and the roofs
# visible on Esri World Imagery. Offsets from each polygon's area centroid,
# in metres along the local campus grid. Each ring winds clockwise.
_COURTS = {
    738400633: ((0, 26, 30, 22), (0, -26, 30, 22)),
    738400635: ((0, 0, 25, 15),),
    738400643: ((0, 0, 38, 21),),
    738400645: ((0, 1, 56, 30),),
    738400646: ((-10, 20, 26, 24),),
    738400648: ((0, -13, 13, 14), (0, 15, 13, 14)),
    871558794: ((0, 0, 35, 22),),
    871558796: ((0, 0, 26, 42),),
    871558814: ((0, 0, 25, 12),),
    1280162899: ((0, 0, 36, 26),),
}
# Atelier FCJZ (非常建筑) Xihua University Phase II (Y69/Y70):
# 4 pure-white high-rise dorm towers with chamfered sloped roof crowns along Guandou Mountain,
# GRC + glass-block + dark-grey standing-seam courtyard teaching ring, and Portal Library (巨型门洞).
_FCJZ_TOWERS = {1280162889, 1280162890, 1280162891, 1280162892}
_FCJZ_PORTAL = 1280162888
_FCJZ_RING = {1280162886, 1280162887, 1280162897, 1280162898, 1280162899, 1280162900, 1280162901, 1280162902, 1280162903}

# OSM building:levels resolves 9700404 and all three Yuxiu dormitories.
_FLOORS = {
    9700404: 7, 9700405: 6, 9700406: 5, 9700407: 5,
    698029916: 6, 698029917: 3, 698029918: 6, 723308068: 6,
    723632028: 2, 723632029: 2, 724835630: 1,
    1280162888: 5, 1280162889: 15, 1280162890: 14, 1280162891: 15, 1280162892: 16,
    1280162899: 5, 1280162900: 3, 1280162901: 5, 1280162903: 5,
    738400640: 3, 738400645: 6, 738400648: 4, 738400651: 3,
    738400659: 3, 738400660: 3, 738400666: 3, 871558795: 2,
    946212459: 3, 946212465: 4, 1422212729: 3,
}
_WORKSHOPS = (723632028, 723632029, 738400666, 871558795)
_DORMS = (738400637, 738400639, 738400641, 738400642, 946212454, 946212455, 946212456, 946212457, 946212458, 946212460, 946212461, 946212462, 946212463, 946212486)
_SUSE_LIBRARY = 738400645


def _xihua(ident):
    return ident < 738400000 or 1280162886 <= ident <= 1280162903


def _centre(outline):
    sx = sy = total = 0.
    for i, (x, y) in enumerate(outline):
        u, v = outline[i - 1]
        cross = u*y - x*v
        total += cross
        sx += (x+u)*cross
        sy += (y+v)*cross
    return sx/(3*total), sy/(3*total)


def _courts(ident, outline):
    a = radians(47.3 if _xihua(ident) else 25.8)
    cx, cy = _centre(outline)
    holes = []
    for x, y, w, d in _COURTS.get(ident, ()):
        rect = [(x+i*w/2, y+j*d/2) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        holes.append([(cx+u*cos(a)-v*sin(a), cy+v*cos(a)+u*sin(a)) for u, v in rect])
    return holes


def _offset(ring, distance):
    """Mitred eaves, folded to the building side of both outer and inner walls."""
    normals = []
    for i, (x, y) in enumerate(ring):
        u, v = ring[i - 1]
        length = hypot(x-u, y-v)
        normals.append(((v-y)/length, (x-u)/length))
    result = []
    for i, (x, y) in enumerate(ring):
        a, b = normals[i]
        c, d = normals[(i+1) % len(ring)]
        scale = distance/(1+a*c+b*d)
        result.append((x+(a+c)*scale, y+(b+d)*scale))
    return result


def _cap(b, rings, z, mat, triangles=None):
    points = [p for ring in rings for p in ring]
    if triangles is None:
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon
        triangles = tessellate_polygon([[Vector(p) for p in ring] for ring in rings])
    faces = []
    for i, j, k in triangles:
        x, y = points[i]
        u, v = points[j]
        p, q = points[k]
        area = (u-x)*(q-y) - (v-y)*(p-x)
        if abs(area) > 1e-5:
            faces.append((i, j, k) if area > 0 else (i, k, j))
    b.mesh([(x, y, z) for x, y in points], faces, mat)


def _strip(b, lo, bottom, hi, top, mat):
    for i in range(len(lo)):
        b.face([(*lo[i-1], bottom), (*lo[i], bottom),
                (*hi[i], top), (*hi[i-1], top)], mat)


def _fcjz_sloped_crown(b, ring, z, triangles, rise, mat_roof, mat_wall):
    """Build Atelier FCJZ chamfered/monopitch sloped standing-seam roof crown over any polygon."""
    if b.lod == 2:
        _cap(b, [ring], z + rise * 0.45, mat_roof, triangles)
        return
    # Project ring onto longest edge's perpendicular axis to create a clean single-direction sloped crown
    (x0, y0), (x1, y1) = max(_edges(ring), key=lambda p: hypot(p[1][0]-p[0][0], p[1][1]-p[0][1]))
    L = max(1e-4, hypot(x1-x0, y1-y0))
    nx, ny = -(y1-y0)/L, (x1-x0)/L
    projs = [x*nx + y*ny for x, y in ring]
    pmin, pmax = min(projs), max(projs)
    span = max(1.0, pmax - pmin)
    zs = [z + rise * ((x*nx + y*ny - pmin) / span) for x, y in ring]
    # Vertical chamfered gable/fascia walls rising from z to sloped roof line
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        b.face([(*ring[i], z), (*ring[j], z), (*ring[j], zs[j]), (*ring[i], zs[i])], mat_wall)
    # Sloped standing-seam roof surface
    if triangles is None:
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon
        triangles = tessellate_polygon([[Vector(p) for p in ring]])
    faces = []
    for i, j, k in triangles:
        x, y = ring[i]
        u, v = ring[j]
        p, q = ring[k]
        area = (u-x)*(q-y) - (v-y)*(p-x)
        if abs(area) > 1e-5:
            faces.append((i, j, k) if area > 0 else (i, k, j))
    b.mesh([(ring[i][0], ring[i][1], zs[i] + 0.08) for i in range(n)], faces, mat_roof)
    # Standing-seam roof fascia lip
    for i in range(n):
        j = (i + 1) % n
        b.face([(*ring[i], zs[i]), (*ring[j], zs[j]), (*ring[j], zs[j] + 0.32), (*ring[i], zs[i] + 0.32)], mat_roof)


def _roof(b, ident, rings, z, triangles, dorm):
    workshop = ident in _WORKSHOPS
    if ident in _FCJZ_TOWERS:
        # 4 iconic pure-white Guandou Mountain towers with dramatic chamfered sloped roof crowns
        _fcjz_sloped_crown(b, rings[0], z, triangles if len(rings) == 1 else None, 6.2, 'sw_fcjz_seam', 'sw_fcjz_white')
        return
    if ident in _FCJZ_RING:
        # Dark-grey sloped standing-seam metal roofs on Atelier FCJZ courtyard teaching ring
        if len(rings) == 1:
            _fcjz_sloped_crown(b, rings[0], z, triangles, 3.2, 'sw_fcjz_seam', 'sw_fcjz_grc')
        else:
            _cap(b, rings, z, 'sw_fcjz_seam', triangles)
            for ring in rings:
                lip = _offset(ring, .42)
                _strip(b, ring, z, ring, z + 1.15, 'sw_fcjz_seam')
                _strip(b, ring, z + 1.15, lip, z + 1.15, 'sw_fcjz_seam')
                _strip(b, lip, z + 1.15, lip, z, 'sw_fcjz_seam')
        return
    if ident == _FCJZ_PORTAL:
        _fcjz_sloped_crown(b, rings[0], z, triangles if len(rings) == 1 else None, 2.8, 'sw_fcjz_seam', 'sw_fcjz_white')
        return
    pitched = not _xihua(ident) and not workshop
    cover = 'sw_suse_slate' if pitched else ('sw_light' if workshop or ident == 698029917 else 'sw_deck')
    if b.lod == 2:
        _cap(b, rings, z, cover, triangles)
        return
    if pitched:
        # SUSE New-Chinese axial academy (Y74): deep charcoal-slate hipped roofs on ALL academic & dorm wings
        run = {946212460: 4.32, 1422212729: 2.5, 738400659: 4.5, 946212459: 4.5}.get(ident, 5.45 if dorm else 6.17)
        crown = z + .38*run
        inset = []
        for ring in rings:
            lip = _offset(ring, -.75)
            high = _offset(ring, run)
            _strip(b, ring, z, lip, z, 'sw_suse_white')
            _strip(b, lip, z, lip, z+.28, 'sw_suse_white')
            _strip(b, lip, z+.28, high, crown, cover)
            inset.append(high)
        _cap(b, inset, crown, 'sw_suse_slate')
        return

    _cap(b, rings, z, cover, triangles)
    for ring in rings:
        # Fold the parapet back toward the deck, including the light wells.
        lip = _offset(ring, .38)
        _strip(b, ring, z, ring, z+.73, 'sw_ash')
        _strip(b, ring, z+.73, lip, z+.73, 'sw_cream')
        _strip(b, lip, z+.73, lip, z, 'sw_deck')

    # Rows of raised rooflights on the bright long-span halls. Other flat
    # roofs carry stair housings alongside their longest wall.
    ring = rings[0]
    (x, y), (u, v) = max(_edges(ring), key=lambda p: hypot(p[1][0]-p[0][0], p[1][1]-p[0][1]))
    a = atan2(v-y, u-x)
    length = hypot(u-x, v-y)
    count = round(length/10) if workshop else (2 if length > 50 else 1)
    for i in range(count):
        s = length*(i+.5)/count
        width, depth, height = (4.1, 8.3, .86) if workshop else (6.8, 4.3, 2.74)
        t = depth/2+2.4
        px, py = x+s*cos(a)-t*sin(a), y+s*sin(a)+t*cos(a)
        b.box((px, py, z+height/2), (width, depth, height), 'sw_ash', a)
        b.box((px, py, z+height), (width+.5, depth+.5, .23),
              'sw_glass' if workshop else 'sw_light', a)


def _edges(ring):
    for i, p in enumerate(ring):
        yield ring[i-1], p


def _block(b, ident, kind, outline, triangles, hole=None, *, ground, shared):
    rings = [outline]
    if hole:
        rings.append(hole)
    elif ident in _COURTS:
        rings.extend(_courts(ident, outline))
        triangles = None

    # Test every wall along its length. Foundations extend through the
    # sampled terrain, including inside open courts on sloping ground.
    levels = []
    for ring in rings:
        for (x, y), (u, v) in _edges(ring):
            n = ceil(hypot(u-x, v-y) / 4.)
            levels.extend(ground(x+(u-x)*i/n, y+(v-y)*i/n) for i in range(n))
    base = max(levels)+.18
    bottom = min(levels)-.84
    dorm = kind == 'dormitory' or ident in _DORMS
    fcjz_tower = ident in _FCJZ_TOWERS
    fcjz_ring = ident in _FCJZ_RING
    fcjz_portal = ident == _FCJZ_PORTAL
    storeys = _FLOORS.get(ident, 6 if dorm else 5)
    rise = 3.15 if fcjz_tower else (3.28 if dorm else 5.44 if ident in _WORKSHOPS else 3.93)
    top = base+storeys*rise
    xihua = _xihua(ident)
    if fcjz_tower or fcjz_portal:
        tint = 'sw_fcjz_white'
    elif fcjz_ring:
        tint = 'sw_fcjz_grc'
    elif not xihua:
        # SUSE Y74: warm red-brick 6F courtyard dorms + cream-white stone academic halls (A1-A8)
        tint = 'sw_suse_brick' if dorm else 'sw_suse_white'
    else:
        tint = 'sw_ash' if ident % 2 else 'sw_cream'
    for ring in rings:
        for (x, y), (u, v) in _edges(ring):
            w = hypot(u-x, v-y)
            tx, ty = (u-x)/w, (v-y)/w

            def face(l, r, low, high, material, off=.0, *, x=x, y=y, tx=tx, ty=ty):
                b.face([(x+tx*s+ty*off, y+ty*s-tx*off, z) for s, z in
                        ((l, low), (r, low), (r, high), (l, high))], material)

            # Where the fermentation faculty wings share a wall, retain
            # only the taller side and omit windows on the party wall.
            if frozenset(((x, y), (u, v))) in shared:
                if ident == 946212464:
                    face(0, w, bottom, top, tint)
                continue
            shade = 'sw_suse_brick' if (dorm and not xihua) else tint
            face(0, w, bottom, top, shade)
            if b.lod == 2 or w < 5:
                continue
            face(0, w, bottom, base+.46, 'sw_plinth', .045)
            if fcjz_tower:
                # Atelier FCJZ pure-white dorm towers: crisp horizontal recessed balcony bands + white slab fins
                ang_e = atan2(v - y, u - x)
                mx, my = (x + u) * 0.5, (y + v) * 0.5
                for j in range(1, storeys):
                    z = base + rise * j
                    face(0.9, w - 0.9, z + 0.18 * rise, z + 0.80 * rise, 'sw_shadow' if j % 2 else 'sw_glass', .04)
                    if b.lod == 0 or j % 2 == 0:
                        b.box((mx + ty * 0.24, my - tx * 0.24, z + 0.08), (w - 0.4, 0.48, 0.18), 'sw_fcjz_white', ang_e)
                continue
            if fcjz_ring:
                # Light-grey GRC + translucent glass-block clerestory bands + crisp horizontal ribs
                ang_e = atan2(v - y, u - x)
                mx, my = (x + u) * 0.5, (y + v) * 0.5
                for j in range(storeys):
                    z = base + rise * j
                    mat = 'sw_fcjz_gblock' if (j % 2 == 1) else 'sw_glass'
                    face(0.8, w - 0.8, z + 0.22 * rise, z + 0.82 * rise, mat, .04)
                    if b.lod == 0 or j == storeys - 1:
                        b.box((mx + ty * 0.16, my - tx * 0.16, z + 0.92 * rise), (w - 0.3, 0.32, 0.16), 'sw_fcjz_grc', ang_e)
                continue
            bays = max(1, round(w/(6.8 if dorm else 7.8)))
            stride = (w-1.8)/bays
            for i in range(bays):
                l = .9+(i+.14)*stride
                r = .9+(i+.86)*stride
                # On the downhill side the plinth can be two storeys deep.
                # Check both jambs and the midpoint against the final ground.
                if base-bottom > 3.6:
                    sill = max(ground(x+tx*s, y+ty*s) for s in (l, (l+r)/2, r))
                    for low in (base-2.36, base-5.66):
                        if low > sill+.56:
                            face(l, r, low, low+1.42, 'sw_shadow', .09)
                for j in range(storeys):
                    z = base+rise*j
                    mat = 'sw_shadow' if (i+j+ident) % 5 == 0 else 'sw_glass'
                    # Warm lattice panels beneath the glazed upper storey
                    # of the academic court buildings, estimated from A1.
                    if not xihua and ident in _COURTS and 0 < j < storeys-1 and i % 4 < 2:
                        mat = 'sw_screen'
                    face(l, r, z+.22*rise, z+.81*rise, mat, .036)
    _roof(b, ident, rings, top, triangles, dorm)
    # Atelier FCJZ Portal Library (1280162888): monumental 「开门见山」 central portal frame + reflecting pool plaza!
    if b.lod != 2 and fcjz_portal:
        (x0, y0), (x1, y1) = max(_edges(outline), key=lambda p: hypot(p[1][0]-p[0][0], p[1][1]-p[0][1]))
        L = hypot(x1-x0, y1-y0)
        ang = atan2(y1-y0, x1-x0)
        nx, ny = (y1-y0)/L, -(x1-x0)/L
        mx, my = (x0+x1)*.5, (y0+y1)*.5
        # Monumental recessed portal void (24 m wide x 14 m tall) framed by deep pure-white cantilevered portal surround
        pw = min(26.0, L * 0.34)
        ph = min(14.5, (top - base) * 0.72)
        b.box((mx + nx * 0.45, my + ny * 0.45, base + ph * 0.5), (pw, 1.1, ph), 'sw_shadow', ang)
        b.box((mx + nx * 1.45, my + ny * 1.45, base + ph + 1.05), (pw + 4.4, 3.2, 2.1), 'sw_fcjz_white', ang)
        for s in (-1.0, 1.0):
            px = mx + nx * 1.45 + s * (pw * 0.5 + 1.1) * cos(ang)
            py = my + ny * 1.45 + s * (pw * 0.5 + 1.1) * sin(ang)
            b.box((px, py, base + ph * 0.5), (2.2, 3.2, ph), 'sw_fcjz_white', ang)
        # Calm reflecting-pool plaza directly in front of Portal Library entrance
        rx, ry = mx + nx * 11.5, my + ny * 11.5
        rz = ground(rx, ry)
        b.box((rx, ry, rz + 0.08), (pw + 6.0, 11.5, 0.24), 'sw_fcjz_grc', ang)
        b.box((rx, ry, rz + 0.16), (pw + 4.4, 9.8, 0.16), 'sw_reflect_pool', ang)
    # SUSE Central Library (738400645, Y74): monumental palace-style dark-charcoal tiled hipped pavilion
    # with bold warm brick-red colonnaded center facade + climbing monumental grey-stone ceremonial plaza!
    if b.lod != 2 and ident == _SUSE_LIBRARY:
        cx, cy = _centre(outline)
        (x0, y0), (x1, y1) = max(_edges(outline), key=lambda p: hypot(p[1][0]-p[0][0], p[1][1]-p[0][1]))
        L = hypot(x1 - x0, y1 - y0)
        ang = atan2(y1 - y0, x1 - x0)
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        # Central raised double-tier palace pavilion rising above the side wings
        pw, pd = min(38.0, L * 0.44), 22.0
        b.box((cx, cy, top + 3.4), (pw, pd, 6.8), 'sw_suse_red', ang)
        # Grand overhanging dark-charcoal palace hipped roof (stepped double eaves)
        for z_e, ew, ed, eh in ((top + 6.9, pw + 4.2, pd + 4.2, 0.7), (top + 8.4, pw * 0.76, pd * 0.76, 2.4), (top + 10.1, pw * 0.44, pd * 0.36, 1.4)):
            b.box((cx, cy, z_e), (ew, ed, eh), 'sw_suse_slate', ang)
        # Bold warm brick-red monumental colonnade across center front facade
        col_w = min(34.0, L * 0.40)
        h_col = top - base
        b.box((mx + nx * 1.4, my + ny * 1.4, base + h_col - 1.4), (col_w + 1.6, 3.6, 2.8), 'sw_suse_red', ang)
        b.box((mx + nx * 1.6, my + ny * 1.6, base + h_col + 0.35), (col_w + 2.8, 4.4, 0.72), 'sw_suse_slate', ang)
        for k in range(-3, 4):
            u_c = k * (col_w / 6.4)
            px = mx + nx * 2.5 + u_c * cos(ang)
            py = my + ny * 2.5 + u_c * sin(ang)
            b.box((px, py, base + h_col * 0.5), (0.95, 0.95, h_col), 'sw_suse_red', ang)
        # Climbing monumental grey-stone ceremonial steps & terraced plaza descending from Library frontage
        for step_i in range(6):
            dist_s = 5.5 + step_i * 4.2
            sx, sy = mx + nx * dist_s, my + ny * dist_s
            sz = ground(sx, sy)
            sh_s = max(0.35, (base - sz) * (1.0 - step_i / 6.0) + 0.35)
            b.box((sx, sy, sz + sh_s * 0.5 - 0.15), (col_w + 6.0 + step_i * 2.5, 4.6, sh_s + 0.3), 'sw_suse_plaza', ang)
    # Landmark rooftop reading lantern & ceremonial portico for Xihua Teaching Hall 1.
    elif b.lod != 2 and ident == 9700404:
        cx, cy = _centre(outline)
        (x0, y0), (x1, y1) = max(_edges(outline), key=lambda p: hypot(p[1][0]-p[0][0], p[1][1]-p[0][1]))
        ang = atan2(y1-y0, x1-x0)
        b.box((cx, cy, top+1.9), (18., 11., 2.8), 'sw_glass', ang)
        b.box((cx, cy, top+3.45), (19.2, 12.2, .38), 'sw_cream', ang)
        mx, my = (x0+x1)*.5, (y0+y1)*.5
        L = hypot(x1-x0, y1-y0)
        nx, ny = (y1-y0)/L, -(x1-x0)/L
        b.box((mx+nx*2.4, my+ny*2.4, base+4.3), (14., 4.8, .46), 'sw_cream', ang)
        for s in (-1, 1):
            b.box((mx+nx*4.1+s*5.8*cos(ang), my+ny*4.1+s*5.8*sin(ang), base+2.15), (.54, .54, 4.3), 'sw_cream', ang)


def build(col, lod, blocks, ground):
    from campuskit import Kit
    b = Kit('大学路 · 西华与轻化工校舍', col, lod=lod, uv=False)
    for key, tone in (('cream', '#c6bca9'), ('ash', '#afa99f'), ('brick', '#976b53'),
                      ('soffit', '#4d443c'), ('deck', '#79766f'), ('slate', '#49474a'),
                      ('ridge', '#555357'), ('glass', '#43525a'), ('shadow', '#323d48'),
                      ('plinth', '#7d7569'), ('screen', '#745543'),
                      ('light', '#cfcabb'),
                      ('fcjz_white', '#f0f1ee'), ('fcjz_grc', '#cfd1ce'),
                      ('fcjz_gblock', '#9eb4be'), ('fcjz_seam', '#3b4046'),
                      ('reflect_pool', '#2b4a52'),
                      ('suse_white', '#eceae2'), ('suse_slate', '#343a42'),
                      ('suse_red', '#9c4b3b'), ('suse_brick', '#8f4a3b'),
                      ('suse_plaza', '#9e9b93')):
        rough = .18 if key == 'reflect_pool' else (.30 if key in ('glass', 'fcjz_gblock') else .84)
        metal = .10 if key == 'reflect_pool' else (.35 if key in ('fcjz_seam', 'suse_slate') else 0.0)
        b.define('sw_'+key, tone, rough, metal)
    shared = set()
    first = set()
    for ident, _, outline, *_ in blocks:
        if ident in (946212464, 946212465):
            edges = {frozenset((tuple(p), tuple(q))) for p, q in _edges(outline)}
            shared.update(first & edges)
            first.update(edges)
    for block in blocks:
        _block(b, *block, ground=ground, shared=shared)
    obj = b.flush()
    if obj:
        obj['source'] = '© OpenStreetMap contributors, ODbL 1.0. Inferred massing and roof forms.'
        obj['school_blocks'] = len(blocks)
