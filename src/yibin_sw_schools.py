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
# OSM building:levels resolves 9700404 and all three Yuxiu dormitories.
_FLOORS = {
    9700404: 7, 9700405: 6, 9700406: 5, 9700407: 5,
    698029916: 6, 698029917: 3, 698029918: 6, 723308068: 6,
    723632028: 2, 723632029: 2, 724835630: 1,
    1280162888: 4, 1280162899: 6, 1280162900: 3, 1280162901: 6,
    738400640: 3, 738400645: 6, 738400648: 4, 738400651: 3,
    738400659: 3, 738400660: 3, 738400666: 3, 871558795: 2,
    946212459: 3, 946212465: 4, 1422212729: 3,
}
_WORKSHOPS = (723632028, 723632029, 738400666, 871558795)
_DORMS = (738400637, 738400639, 738400641, 738400642, 946212486)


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


def _roof(b, ident, rings, z, triangles, dorm):
    workshop = ident in _WORKSHOPS
    pitched = not _xihua(ident) and not workshop and ident not in (738400659, 946212459)
    cover = 'sw_slate' if pitched else 'sw_light' if workshop or ident == 698029917 else 'sw_deck'
    if b.lod == 2:
        _cap(b, rings, z, cover, triangles)
        return
    if pitched:
        # Shallow four-sided hips around the wings and open courts. A narrow
        # upper deck joins intersecting roof planes on the broader blocks.
        # Narrow returns on B14 and Lizhi Lou need shorter hips.
        run = {946212460: 4.32, 1422212729: 2.5}.get(ident, 5.45 if dorm else 6.17)
        crown = z + .38*run
        inset = []
        for ring in rings:
            lip = _offset(ring, -.61)
            high = _offset(ring, run)
            _strip(b, ring, z, lip, z, 'sw_soffit')
            _strip(b, lip, z, lip, z+.22, 'sw_cream')
            _strip(b, lip, z+.22, high, crown, cover)
            inset.append(high)
        _cap(b, inset, crown, 'sw_ridge')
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
    storeys = _FLOORS.get(ident, 6 if dorm else 5)
    rise = 3.28 if dorm else 5.44 if ident in _WORKSHOPS else 3.93
    top = base+storeys*rise
    xihua = _xihua(ident)
    tint = 'sw_ash' if xihua and ident % 2 else 'sw_cream'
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
            shade = 'sw_brick' if dorm and not xihua and w > 26 else tint
            face(0, w, bottom, top, shade)
            if b.lod == 2 or w < 5:
                continue
            face(0, w, bottom, base+.46, 'sw_plinth', .045)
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


def build(col, lod, blocks, ground):
    from campuskit import Kit
    b = Kit('大学路 · 西华与轻化工校舍', col, lod=lod, uv=False)
    for key, tone in (('cream', '#c6bca9'), ('ash', '#afa99f'), ('brick', '#976b53'),
                      ('soffit', '#4d443c'), ('deck', '#79766f'), ('slate', '#49474a'),
                      ('ridge', '#555357'), ('glass', '#43525a'), ('shadow', '#323d48'),
                      ('plinth', '#7d7569'), ('screen', '#745543'),
                      ('light', '#cfcabb')):
        b.define('sw_'+key, tone, .37 if key == 'glass' else .87)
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
