"""Small, legible vector markings for moving cars. Distances in metres.

Strokes use an 8 by 10 em grid. They are geometry in the linked mesh, so
identical in Blender and glTF without loading or embedding any font.
"""
from math import cos, hypot, sin, tau


_ZERO = ((2, 0), (0, 1.5), (0, 8.5), (2, 10), (6, 10), (8, 8.5), (8, 1.5), (6, 0), (2, 0))
_STROKES = {
    '川': (((1.2, 10), (1.2, 4.6), (.9, 2), (0, .1)),
          ((4, 9.3), (4, .9)), ((7.8, 10), (7.8, 0))),
    'Q': (_ZERO, ((4.4, 3.1), (8.9, -.6))),
    'A': (((0, 0), (3.4, 10), (4.6, 10), (8, 0)), ((1, 3.4), (7, 3.4))),
    'S': (((8, 8.1), (6.6, 10), (1.6, 10), (0, 8.6), (0, 6.4), (1.7, 5.2),
           (6.3, 4.8), (8, 3.5), (8, 1.6), (6.3, 0), (1.6, 0), (0, 1.7)),),
    'I': (((.7, 10), (7.3, 10)), ((4, 10), (4, 0)), ((.7, 0), (7.3, 0))),
    'M': (((0, 0), (0, 10.45)), ((8, 0), (8, 10.45)),
          ((0, 10), (3.7, 5.7), (4.3, 5.7), (8, 10))),
    'R': (((0, 0), (0, 10), (6.1, 10), (8, 8.6), (8, 6.4),
           (6.1, 5.1), (0, 5.1)), ((3.1, 5.1), (8, 0))),
    'D': (((0, 0), (0, 10), (5.7, 10), (8, 8), (8, 2), (5.7, 0), (0, 0)),),
    'L': (((0, 10), (0, 0), (8, 0)),),
    '/': (((0, -.4), (8, 10.4)),),
    '0': (_ZERO,),
    '1': (((.6, 7.3), (4.4, 10), (4.4, 0)), ((.4, 0), (8, 0))),
    '2': (((0, 7.6), (0, 8.5), (1.6, 10), (6.4, 10), (8, 8.5), (8, 6.7),
           (0, 1.2), (0, 0), (8, 0)),),
    '3': (((0, 9), (1.6, 10), (6.3, 10), (8, 8.4), (8, 6.5), (6, 5),
           (8, 3.7), (8, 1.6), (6.4, 0), (1.6, 0), (0, 1.5)), ((2, 5), (6, 5))),
    '4': (((6.4, 0), (6.4, 10), (0, 3.1), (8.8, 3.1)),),
    '5': (((8, 10), (.3, 10), (.3, 5.6), (6.3, 5.6), (8, 4.1), (8, 1.6),
           (6.4, 0), (1.6, 0), (0, 1.6)),),
    '6': (((7, 10), (4.7, 10), (0, 6.2), (0, 1.6), (1.6, 0), (6.4, 0),
           (8, 1.6), (8, 4.1), (6.3, 5.6), (0, 5.6)),),
    '7': (((0, 10), (8, 10), (2.6, 0)),),
    '8': (_ZERO, ((0, 5), (8, 5))),
    '9': (((1.2, 0), (4.4, 0), (8, 3.6), (8, 8.4), (6.4, 10), (1.6, 10),
           (0, 8.4), (0, 6), (1.6, 4.6), (8, 4.6)),),
}


def lettering(b, text, point, ink, width, height, weight, pitch, gap=0.):
    """Apply mitred pen strokes to a flat or curved face. X is viewer right."""
    for i, char in enumerate(text):
        if char == ' ':
            continue
        cx = (i-.5*(len(text)-1))*pitch + (-.5 if i < 2 else .5)*gap
        for k, path in enumerate(_STROKES[char]):
            pts = [(cx+(x-4)*width/8., (y-5)*height/10.) for x, y in path]
            norm = []
            for (x, y), (u, v) in zip(pts, pts[1:]):
                length = hypot(x-u, y-v)
                norm.append(((y-v)/length, (u-x)/length))
            closed = pts[0] == pts[-1]
            if closed:
                pts.pop()
            verts, faces = [], []
            for j, (x, y) in enumerate(pts):
                nx, ny = norm[j-1 if j or closed else 0]
                mx, my = norm[min(j, len(norm)-1)]
                half = .5*weight/max(.46, 1.+nx*mx+ny*my)
                for scale in (-half, half):
                    verts.append(point(x+scale*(nx+mx), y+scale*(ny+my), k*.00011))
            for j in range(len(norm)):
                a = 2*j
                c = (a+2) % len(verts)
                faces.append((a, c, c+1, a+1))
            b.mesh(verts, faces, ink)


def plate(b, end, d, h, electric, label, trim):
    """A 480 or 440 mm sample plate, stamped border and recessed carrier."""
    near = b.lod < 2
    base = (b.define('auto_plate_mint', '#93d998', .38) if electric else
            b.define('auto_plate_blue', '#164d9e', .33))
    ink = b.define('auto_plate_ink', '#111719', .54) if electric else 'white'
    w = .24 if electric else .22

    def project(x, y, lift=0.):
        # A driver behind the car sees decreasing world X towards their right.
        return -end*x, end*(d+.027+lift), h+y

    def outline(offset, lift):
        corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        count = 4 if near else 2
        for i, (sx, sy) in enumerate(corners):
            for j in range(count):
                a = .25*tau*(i+j/(count-1))
                yield project(sx*(w-.012)+(.012+offset)*cos(a),
                              sy*.058+(.012+offset)*sin(a), lift)

    rings = [(.009, -.056, trim), (.009, -.008, trim), (.005, -.003, trim),
             (0., -.003, base), (0., 0., base), (-.003, 0., ink),
             (-.0052, 0., base), (-.006, 0., base)]
    previous = None
    for offset, lift, mat in rings:
        row = list(outline(offset, lift))
        n = len(row)
        if previous:
            b.mesh(previous+row, [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)], last)
        previous, last = row, mat
    b.face(previous, base)
    step = .054 if electric else .057
    lettering(b, label, lambda x, y, v: project(x, y, .0012+v), ink,
              .033 if electric else .035, .081, .0081, step, .019)
    dot = (2-len(label)/2)*step
    b.rod(project(dot, 0.), project(dot, 0., .0015), .008, ink, n=10)
    if near:
        for x in (-.155, .155):
            for y in (-.054, .054):
                b.rod(project(x, y), project(x, y, .002), .0056, trim, n=10)
                b.rod(project(x, y, .002), project(x, y, .0035), .0044, 'steel', n=6)
