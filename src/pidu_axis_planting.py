"""The two planted borders along Pidu's ceremonial fountain channels (P18, P19).

The section of a clipped hedge changes along each bed. The dark interior
supplies mass and occlusion. Woody shoots are rooted in that surface and
bear young shoots and rolled leaves around the crown and its shoulders.
"""
from math import ceil, cos, pi, radians, sin, sqrt, tau
from random import Random

import numpy as np

from pidu_ground_detail import DRY, STEM, Mesh, install, rgb

NAME = '郫都 · 喷泉渠畔红花檵木与金叶女贞'
# P18 shows a wine-red inner row and lower yellow-green outer row.
OLD = (tuple(map(rgb, ('67283c', '713342', '592233', '72313b', '562d39'))),
       tuple(map(rgb, ('687e28', '788a3b', '6d8527', '667b31', '828d32'))))
LEAF = (tuple(map(rgb, ('973947', '863147', '80304b', '78323f', '9d414d'))),
        tuple(map(rgb, ('b4b539', 'a1ac37', '90aa3b', '89ac42', 'bdc144'))))
BUD = (tuple(map(rgb, ('b04e55', 'a9364c', 'bc5264'))),
       tuple(map(rgb, ('d3c53c', 'c4ce56', 'c7d26a'))))
SOIL = .23


def crossings(start, end):
    return tuple(start+(end-start)*i/5 for i in range(1, 5))


def fixtures(start, end):
    """Move only the lamps and water jets that would pass through a slab."""
    breaks = crossings(start, end)
    length = end-start

    def row(count, margin):
        for i in range(count):
            pos = start+margin+(length-2*margin)*i/(count-1)
            nearest = min(breaks, key=lambda v: abs(pos-v))
            if abs(pos-nearest) < 1.8:
                pos = nearest+(-1.8 if pos < nearest else 1.8)
            yield pos

    lamps = tuple(row(max(6, int(length/14)), 4.))
    jets = tuple(row(max(10, int(length/6.5)), 3.))
    return lamps, jets


def beds(start, end):
    """Keep both stepping slabs accessible, including space beyond the ends."""
    cuts = (start, *crossings(start, end), end)
    for i, (left, right) in enumerate(zip(cuts, cuts[1:])):
        # The L-shaped head basin ends 1.93 metres from the start.
        low = left + (1.55 if i else 2.01)
        high = right - (1.55 if i < 4 else .78)
        if high-low > 1.:
            yield low, high


class Row:
    def __init__(self, side, outer, low, high, seed):
        rng = Random(seed)
        self.side, self.outer = side, outer
        self.x = side * (7.912 if outer else 7.075)
        self.low, self.high = low+.16, high-.16
        self.height = .411 if outer else .539
        self.phase = rng.uniform(0., tau)
        self.seed = seed

    def shape(self, y, angle):
        """Rounded shoulders, asymmetrical crowns, young growth and end taper."""
        t = self.phase
        d = min(y-self.low, self.high-y)
        taper = .22+.78*sqrt(1-max(0., 1-d/.41)**2)
        a, b = cos(angle), max(0., sin(angle))**.73
        # The aerial view at 01:40 in BV1ZD4y1i71g shows the colour boundary
        # curving gently across the bed. The granite edges remain straight.
        bend = .075*sin(.56*y+self.side) + .036*sin(1.12*y+.3)
        x = self.x + self.side*bend*.5 + .018*sin(1.4*y+t) + .012*sin(6.8*y-2*t)
        spread = .341+(.5-self.outer)*bend
        x += taper*a*(spread+.019*sin(5.2*y+t)+.013*sin(11*y+t+angle))
        wave = .044*sin(2.3*y+t) + .021*sin(6.4*y-t) + .017*sin(13*y+t+angle)
        z = SOIL-.012 + taper*b*(self.height+wave+.018*sin(3*angle+t+y*2.6))
        return x, z

    def core(self, m, lod):
        rng = Random(self.seed+41)
        n = ceil((self.high-self.low)/(.075, .119, .4)[lod])
        k = (16, 11, 6)[lod]
        width = k+1
        for i in range(n+1):
            y = self.low+(self.high-self.low)*i/n
            for j in range(width):
                angle = pi*j/k
                x, z = self.shape(y, angle)
                light = (.47+.65*sin(angle))*rng.uniform(.69, 1.24)
                if lod == 2:
                    z += sin(angle)*.065
                    x += cos(angle)*.046
                    light *= 1.22
                elif j not in (0, k):
                    x += rng.uniform(-.019, .019)
                    z += rng.uniform(-.026, .026)
                v = m.vertex(x, y, z, rng.choice(OLD[self.outer]), light)
                if i and j:
                    a = v-width-1
                    m.faces.extend((a, v-1, v, a, v, v-width))
            if i == 0 or i == n:
                start = v-k
                root = m.vertex(self.x, y, SOIL-.013, OLD[self.outer][0], .39)
                for j in range(start, v):
                    m.faces.extend((j, j+1, root) if not i else (j+1, j, root))
        m.counts['beds'] += 1

    def spray(self, m, y, angle, rng, lod):
        x, z = self.shape(y, angle)
        u = rng.uniform
        a, b = cos(angle), sin(angle)
        # The buried part remains inside the core even where sections recede.
        dx = a*u(.03, .069)
        dy = u(-.063, .063)
        dz = u(.055, .113)*(.58+.55*b)
        if rng.random() < .08:
            dz += u(.046, .089)
        base_x = x-a*.058
        base_z = max(SOIL+.002, z-.067)
        tx, ty, tz = x+dx, y+dy, z+dz
        if lod == 2:
            tz += .052
        r = u(.002, .005)
        i = m.vertex(base_x-r, y-r, base_z, STEM, .38)
        m.vertex(base_x+r, y+r, base_z, STEM, .43)
        m.vertex(tx+r*.38, ty+r*.38, tz, STEM, .86)
        m.vertex(tx-r*.38, ty-r*.38, tz, STEM, .92)
        m.faces.extend((i, i+1, i+2, i, i+2, i+3))
        # Opposite leaves on privet, alternate leaves on Loropetalum.
        turns = (4, 3, 1)[lod]
        azimuth = u(0., tau)
        for j in range(turns):
            for side in (0, 1):
                t = .62+.38*(j+(.46*side if not self.outer else .22))/(turns-.5)
                ax, ay, az = base_x+(tx-base_x)*t, y+(ty-y)*t, base_z+(tz-base_z)*t
                fresh = (j == turns-1 and rng.random() < .53)
                colour = rng.choice((BUD if fresh else LEAF)[self.outer])
                light = u(.79, 1.12)*(.60+.42*b)
                length = u(.061, .112)*(.84 if fresh else 1.)
                theta = azimuth+side*pi+j*1.57+u(-.47, .47)
                width = length*u(.17, .248) if self.outer else length*u(.22, .31)
                rise = length*(u(.21, .73) if fresh else u(-.4, .53))
                m.leaflet(ax, ay, az, theta, length, rise, width, colour,
                          lod == 0 or (lod == 1 and j == turns-1), light)
            m.counts['leaves'] += 2
        m.counts['shoots'] += 1

    def grow(self, m, lod):
        rng = Random(self.seed+98)
        self.core(m, lod)
        # More structure where the 60 s camera passes the inner row.
        dy = self.high-self.low
        density = (94., 51., 2.6)[lod]
        if not self.outer and self.low < -123. and lod < 2:
            density *= 1.78
        count = ceil(dy*density)
        for i in range(count):
            y = self.low+dy*(i+rng.random())/count
            turn = rng.uniform(.13, pi-.13)
            if i % 4 == 0:
                turn = rng.uniform(.79, 2.36)
            self.spray(m, y, turn, rng, lod)
        if lod < 2:
            for _ in range(ceil(dy*.93)):
                x = self.side*(8.268 if self.outer else 6.735)
                y = rng.uniform(self.low, self.high)
                length = rng.uniform(.043, .073)
                m.leaflet(x, y, SOIL+.001, rng.uniform(0., tau),
                          length, rng.uniform(.001, .008), length*.23,
                          rng.choice(DRY), True, .68)


def geometry(start, end, lod):
    m = Mesh()
    for i, (low, high) in enumerate(beds(start, end)):
        for side in (-1, 1):
            for outer in (0, 1):
                row = Row(side, outer, low, high, 1913+131*i+7*side+37*outer)
                row.grow(m, lod)
    # Bend the outermost leaves inwards at the stone edging and bollards.
    # A soft limit preserves the irregular silhouette of the trimmed shrubs.
    coords, _, _ = m.arrays()
    x = coords[:, 0]
    u = np.abs(x)
    edge = np.clip(u, 6.742, 8.26)
    x[:] = np.sign(x)*(edge+.08*np.tanh((u-edge)/.08))
    return m


def build(plan, col, lod, start, end):
    m = geometry(start, end, lod)
    if not m.faces:
        return
    coords, _, _ = m.arrays()
    theta = radians(plan['yaw'])
    c, s = cos(theta), sin(theta)
    coords[:, :2] = coords[:, :2] @ ((c, s), (-s, c)) + plan['origin']
    return install(m, col, lod, NAME)
