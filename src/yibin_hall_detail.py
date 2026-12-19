"""Yibin west wing. Y03 plan 002, space 8 and photograph 015.

The model axes follow the existing wing. The screen is at the -Y end.
See docs/yibin/field-notes-1219.md for dimensions and uncertainties.
"""
from random import Random

from yibin_interiors_ext import palette

AXIS = -4.25
FLOOR = .14
FRONT = -11.05
REAR = 9.15
TOP = 7.05
WIDTH = 16.5
OAK = ('ybh_ash', 'ybh_elm', 'ybh_beech')
FRAME = 'ybh_graphite'


def _chair(b, x, y):
    # The back inclines away from the seat. Flat chamfers remain readable
    # at the rear camera even in the lightweight model.
    b.box((x, y, FLOOR+.446), (.49, .442, .048), 'ybh_weave')
    outline = ((-.218, .457), (.218, .457), (.249, .795), (.205, .848),
               (-.205, .848), (-.249, .795))
    verts = [(x+u, y+.208+.225*(z-.457)+dy, FLOOR+z)
             for dy in (0., .033) for u, z in outline]
    faces = [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)]
    faces.extend((i, i+6, (i+1)%6+6, (i+1)%6) for i in range(6))
    b.mesh(verts, faces, 'ybh_weave')
    for s in (-1, 1):
        for direction in (-1, 1):
            b.rod((x+s*.226, y+direction*.253, FLOOR+.008),
                  (x+s*.214, y+direction*.135, FLOOR+.434),
                  .017, FRAME, n=(8, 6, 4)[b.lod])
        if b.lod == 2:
            b.rod((x+s*.213, y+.244, FLOOR+.492),
                  (x+s*.224, y+.311, FLOOR+.791), .012, FRAME, n=4)
        else:
            b.rod((x+s*.211, y+.115, FLOOR+.42),
                  (x+s*.228, y+.301, FLOOR+.79), .021, FRAME, n=6)
            b.rod((x+s*.244, y-.154, FLOOR+.458),
                  (x+s*.244, y-.12, FLOOR+.648), .015, FRAME, n=6)
            b.box((x+s*.244, y+.074, FLOOR+.656), (.044, .41, .035), FRAME)
    if not b.lod:
        for i in range(-4, 5):
            b.rod((x+.043*i, y+.25, FLOOR+.495), (x+.043*i, y+.323, FLOOR+.813),
                  .003, FRAME, n=4)


def _platform(b):
    # A flush white screen, no stage or theatre risers. Split the veneer
    # into boards, with only a few millimetres of backing exposed.
    b.box((AXIS, FRONT-.086, (TOP+FLOOR)/2), (WIDTH, .15, TOP-FLOOR), 'ybi_walnut')
    for i in range(15):
        x = AXIS+(i-7)*1.1
        b.box((x, FRONT, (TOP+FLOOR)/2), (1.096, .022, TOP-FLOOR), OAK[(i*i+i//3)%3])
    for side in (-1, 1):
        x = AXIS+side*7.25
        b.box((x, FRONT+.024, 1.29), (1.242, .024, 2.30), 'ybi_walnut')
        b.box((x, FRONT+.048, 1.28), (1.216, .024, 2.28), OAK[1])
        b.box((x-side*.449, FRONT+.09, 1.16), (.175, .058, .033), 'silver')
    b.box((AXIS, FRONT+.064, 2.74), (6.38, .099, 2.36), FRAME)
    b.box((AXIS, FRONT+.12, 2.74), (6.21, .018, 2.20), 'ybh_screen')
    for side in (-1, 1):
        x = AXIS + side*5.83
        b.box((x, FRONT+.142, 3.32), (.32, .27, .624), FRAME)
        b.box((x, FRONT+.284, 3.32), (.286, .022, .56), 'ybh_weave')
        for h in (3.22, 3.47):
            b.rod((x, FRONT+.29, h), (x, FRONT+.299, h), .11, 'black', n=12)
        x = AXIS+side*1.58
        b.cylinder((x, -4.55, (TOP+4.16)/2), .035, TOP-4.16, 'silver')
        b.box((x, -4.55, 4.06), (.59, .476, .209), 'ybi_whiteboard')
        b.rod((x, -4.798, 4.05), (x, -4.831, 4.05), .082, FRAME, n=12)
        for j in range(6):
            b.box((x-.186+j*.045, -4.307, 4.06), (.021, .011, .085), 'steel')
    for i in range(-2, 3):
        x = AXIS+i*1.47
        b.box((x, FRONT+1.32, .911), (1.44, .591, .048), 'ybi_table_oak')
        b.box((x, FRONT+1.57, .65), (1.34, .039, .42), 'ybi_wall_warm')
        for dx in (-.61, .61):
            b.box((x+dx, FRONT+1.32, .52), (.044, .50, .76), 'ybi_steel')


def _walls(b):
    # +X is the exhibit-hall side. Keep two real openings in the glazed
    # partition at the ends of the movable divider shown on plan 002.
    mid = (FRONT+REAR)/2
    depth = REAR-FRONT
    left, right = AXIS+WIDTH/2, AXIS-WIDTH/2
    b.box((AXIS, REAR+.09, (TOP+FLOOR)/2), (WIDTH, .18, TOP-FLOOR), OAK[0])
    b.box((left+.058, mid, (TOP+2.65)/2), (.132, depth, TOP-2.65), OAK[2])
    for i in range(9):
        y = mid+(i-4)*1.85
        b.box((left, y, 1.39), (.025, 1.842, 2.5), 'ybi_vitrine_glass')
    for i in range(10):
        b.box((left, mid+(i-4.5)*1.85, 1.39), (.091, .054, 2.5), FRAME)
    b.box((left, mid, 2.65), (.153, depth, .089), FRAME)
    # Beyond the glass the exhibit foyer continues under the same roof.
    b.box((11.5, mid, TOP+.075), (14.8, depth, .15), 'ybi_wall_warm')
    for y in (-7., -1., 5.):
        b.box((11.5, y, TOP-.01), (12., .12, .06), 'ybi_warm_led')
    # -X faces the outer gallery and its low bilingual lettering slot.
    for k in range(11):
        y = FRONT+k*depth/10
        b.box((right, y, (TOP+FLOOR)/2), (.135, .083, TOP-FLOOR), FRAME)
        if k < 10:
            lower = 1.396+.065*(k%3)
            b.box((right-.145, y+depth/20, (TOP+lower)/2),
                  (.016, depth/10-.025, TOP-lower), 'ybh_blind')
            b.box((right-.145, y+depth/20, lower), (.04, depth/10-.025, .038), 'silver')
    for k in range(7):
        b.box((right, mid, FLOOR+.037+k*(TOP-FLOOR-.074)/6), (.128, depth, .074), FRAME)
    b.box((right, mid, (TOP+FLOOR)/2), (.017, depth, TOP-FLOOR), 'ybi_vitrine_glass')


def _ceiling(b):
    mid = (FRONT+REAR)/2
    depth = REAR-FRONT
    b.box((AXIS, mid, TOP+.161), (WIDTH, depth, .16), FRAME)
    for i in range(8):
        y = FRONT+(i+.5)*depth/8
        for j in range(10):
            x = AXIS+(j-4.5)*WIDTH/10
            b.box((x, y, TOP+.04), (WIDTH/10-.006, depth/8-.204, .084), OAK[(i+2*j)%3])
        if i == 7:
            continue
        y += depth/16
        for k in range(-3, 4):
            x = AXIS+k*2.19
            for dx in (-.057, .057):
                for dy in (-.051, .051):
                    if b.lod == 2:
                        b.box((x+dx, y+dy, TOP+.032), (.064, .064, .092), 'ybi_warm_led')
                    else:
                        b.cylinder((x+dx, y+dy, TOP+.032), .042, .097, FRAME, n=10)
                        b.cylinder((x+dx, y+dy, TOP-.018), .037, .006, 'ybi_warm_led', n=10)


def build(b):
    palette(b)
    for name, colour in zip(OAK, ('#cda278', '#c99c72', '#c59a71')):
        b.define(name, colour, .57)
    b.define(FRAME, '#25282d', .39, .32)
    b.define('ybh_weave', '#35383e', .81)
    b.define('ybh_screen', '#eceae6', .86)
    b.define('ybh_blind', '#94b4c5', .61)
    b.box((0, 0, FLOOR-.07), (37.78, 22.8, .14), 'ybi_terrazzo_light')
    _platform(b)
    _walls(b)
    _ceiling(b)
    rng = Random(15002)
    # Use one seating layout in every export, with a continuous centre aisle.
    for row in range(12):
        for side in (-1, 1):
            for col in range(7):
                x = AXIS + side*(1.11+col*.742) + rng.uniform(-.019, .019)
                y = -6.1 + row*1.045 + rng.uniform(-.024, .024)
                _chair(b, x, y)
