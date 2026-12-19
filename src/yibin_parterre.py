"""Flower borders of the Yibin seal and gate, in metres. Habits are inferred.

The survey locates nursery patches along arcs. Each patch is a linked mesh
with a mix of single and double daisies, buds, and basal and stem leaves.
A low clipped hedge surrounds the yellow flowers at the name stone.
Film and stills share the same planting, independent of the camera.
"""
from math import cos, hypot, sin, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from yibin_foliage import COLOUR, UP, _dir, _material


# Pigments in sRGB. The existing thin-leaf shader reads the interpolated
# colour and transmits a fraction of diffuse light through the blade.
GOLD = ((249, 193, 44), (253, 211, 72), (255, 223, 117), (255, 236, 158))
PALE = ((244, 238, 206), (255, 249, 227), (239, 224, 230), (227, 216, 232))
SCARLET = ((185, 58, 38), (224, 92, 40), (210, 74, 31), (241, 141, 47))
GREENS = ((69, 102, 43), (83, 116, 45), (94, 126, 53), (108, 133, 51))


class Patch:
    def __init__(self, seed):
        self.rng = Random(13571 + 137 * seed)
        self.points, self.colors, self.faces = [], [], []
        self.leaves = self.open = self.double = self.buds = 0

    def point(self, p, tint, gain=1.):
        self.points.append(tuple(p))
        self.colors.append(tuple(c * gain for c in tint))
        return len(self.points) - 1

    def ring(self, center, u, v, radius, color, sides, previous=None, ripple=0.):
        """Join successively narrower rings on a stem, bud or pollen dome."""
        first = len(self.points)
        for i in range(sides):
            t = tau*i/sides
            w = 1. + ripple * (i % 2)
            a = self.point(center + (u*cos(t) + v*sin(t)) * (radius*w), color, w)
            b = first + (i+1) % sides
            if previous is not None:
                self.faces.append((previous+i, previous+(i+1) % sides, b, a))
        return first

    def leaf(self, p, angle, reach, rise, color, narrow=False):
        """Arched midrib with a curved, twisting margin on either side."""
        u = self.rng.uniform
        d = _dir(angle)
        side = UP.cross(d)
        width = u(.08, .135) if narrow else u(.155, .23)
        bow = u(.22, .58) * reach
        skew = u(-.21, .21) * reach
        twist = u(-.62, .62)
        root = self.point(p, color, .72)
        for i, (t, breadth) in enumerate(((.18, .36), (.41, .86), (.64, 1.), (.85, .61))):
            q = p + d*(reach*t) + side*(skew*t*t) + UP*(t*rise + bow*4*t*(1-t))
            half = reach * width * breadth
            flank = (side + UP * (twist*t)) * half
            a = self.point(q - flank, color, .8 + .2*t)
            self.point(q + UP*(half*.29), color, .96 + .21*t)
            self.point(q + flank, color, .81 + .22*t)
            for j in (a, a+1):
                self.faces.append((j-3, j, j+1, j-2) if i else (root, j, j+1))
        tip = self.point(p + d*reach + side*skew + UP*rise, color, 1.07)
        self.faces.extend(((a, tip, a+1), (a+1, tip, a+2)))
        self.leaves += 1

    def bloom(self, p, angle, radius, color, double, bud):
        """Inclined receptacle, raised pollen disc and spoon-shaped ray florets."""
        u = self.rng.uniform
        normal = (UP + _dir(angle) * u(.13, 1.25 if bud else .91)).normalized()
        x = normal.orthogonal().normalized()
        y = normal.cross(x)
        phase = u(0., tau)
        deep = (211, 115, 19) if double else (139, 72, 12)
        # A flared green calyx encloses each folded bud. On mature heads
        # the yellow rays emerge from the equator of the brown receptacle.
        n = 8 if bud else 12
        base = self.ring(p-normal*(radius*.18), x, y, .085*radius, GREENS[0], n)
        belt = self.ring(p, x, y, .32*radius, GREENS[1], n, base)
        if bud:
            neck = self.ring(p+normal*(radius*.36), x, y, .295*radius, GREENS[2], n, belt, .07)
            crown = self.ring(p+normal*(radius*.57), x, y, .15*radius, color, n, neck, .12)
            self.faces.append(tuple(range(crown, crown+n)))
            self.buds += 1
            return
        shoulder = self.ring(p+normal*(radius*.085), x, y, .31*radius, deep, n, belt, .075)
        cap = self.ring(p+normal*(radius*.215), x, y, .168*radius, (235, 149, 29),
                        n, shoulder, .085)
        self.faces.append(tuple(range(cap, cap+n)))
        self.open += 1
        self.double += int(double)
        rays = self.rng.randint(9, 12) if double else self.rng.randint(8, 10)
        cup = u(.12, .49) if double else u(-.25, .23)
        for tier in range(1 + double):
            for j in range(rays):
                a = phase + (j + .46*tier + u(-.079, .079))*tau/rays
                d = x*cos(a) + y*sin(a)
                flank = normal.cross(d)
                size = radius*u(.89, 1.12) * (1.-.29*tier)
                width = size*u(.19, .29)
                lift = radius*(cup + .34*tier + u(-.13, .15))
                roll = u(-.31, .31)
                tint = tuple(k*u(.96, 1.04) for k in color)
                # Narrow throat under the disc, widening to a rolled lip.
                for i, (t, w, z) in enumerate(((.21, .31, 0.), (.64, .92, .116), (.93, .84, .04))):
                    center = p + d*(size*t) + normal*(radius*z + t*t*lift)
                    offset = (flank + normal*roll) * (width*w)
                    left = self.point(center-offset, tint, .76+.25*t)
                    self.point(center+offset, tint, .73+.31*t)
                    if i:
                        self.faces.append((left-2, left, left+1, left-1))
                tip = self.point(p + d*(size*1.06) + normal*(lift + radius*.015), tint, 1.06)
                self.faces.append((left, tip, left+1))

    def clump(self, p, vigor, accent=False, palette=GOLD):
        u = self.rng.uniform
        angle = u(0., tau)
        double = self.rng.random() < (.53 if accent else .28)
        color = self.rng.choice(palette[:2] if double else palette)
        leaves = GREENS[1:] if double else GREENS[:3]
        for i in range(12 if accent else 7):
            self.leaf(p, angle + i*2.4, u(.09, .175), vigor*u(.059, .162),
                      self.rng.choice(leaves), narrow=double)
        for i in range(5 if accent else self.rng.choice((2, 2, 3))):
            a = angle + i*2.4 + u(-.25, .25)
            h = vigor * u(.207, .302)
            end = p + _dir(a)*u(.048, .127) + UP*h
            mid = p.lerp(end, .54) + _dir(a+.53)*.022
            stem = self.ring(p, _dir(a), _dir(a+tau/4), .0039, GREENS[0], 4)
            stem = self.ring(mid, _dir(a), _dir(a+tau/4), .0032, GREENS[1], 4, stem)
            self.ring(end, _dir(a), _dir(a+tau/4), .0027, GREENS[2], 4, stem)
            self.leaf(mid, a+.91, u(.057, .092), u(-.023, .066), self.rng.choice(leaves), double)
            bud = i > 0 and self.rng.random() < .19
            self.bloom(end, a+u(-1.23, 1.23), u(.031, .048)*vigor**.43, color, double, bud)

    def sprig(self, base, tip, axis, spread):
        """A woody shoot curving up, with successive pairs of opposite leaves."""
        u = self.rng.uniform
        side = UP.cross(axis)
        knee = base.lerp(tip, .34) + axis*(.053*spread)
        stem = self.ring(base, axis, side, .0033, (92, 81, 43), 3)
        stem = self.ring(knee, axis, side, .0021, (81, 83, 41), 3, stem)
        self.ring(tip, axis, side, .0012, GREENS[0], 3, stem)
        mature = ((48, 78, 37), (60, 87, 35), (74, 101, 42))
        angle = u(0., tau)
        for n in range(5):
            node = knee.lerp(tip, n/4)
            a = angle + n*tau/4 + u(-.23, .23)
            palette = GREENS[:3] if n >= 3 else mature
            for sign in (-1, 1):
                d = _dir(a + u(-.15, .15))*sign
                length = u(.044, .07)
                end = node + (d+UP*(u(-.17, .35)+.097*n))*length
                flank = (UP.cross(d)+UP*u(-.6, .6))*(length*u(.28, .44))
                # Two facets meet along the raised midrib.
                mid = node.lerp(end, .6) - UP*(length*.085)
                tint = self.rng.choice(palette)
                b = self.point(node, tint, .79)
                self.point(mid-flank, tint)
                self.point(end, tint, 1.09)
                self.point(mid+flank, tint)
                self.faces.extend(((b, b+1, b+2), (b, b+2, b+3)))
                self.leaves += 1

    def hedge(self):
        """Small-leaved, clipped border around the central name stone."""
        u = self.rng.uniform
        phase = u(0., tau)
        for i in range(8):
            for j in range(3):
                p = Vector(((i-3.5)*.183+u(-.02, .02), (j-1)*.194+u(-.015, .015), 0.))
                height = .192+.019*sin(phase+5*p.x)+u(-.024, .02)
                angle = u(0., tau)
                for k in range(8):
                    d = _dir(angle+k*2.4+u(-.16, .16))
                    spread = ((k+.5)/8)**.5
                    top = p + d*(.134*spread) + UP*(height+u(-.019, .035))
                    self.sprig(p, top, d, spread)

    def mesh(self, name, habit):
        u = self.rng.uniform
        if habit == 'accent':
            self.clump(Vector((0., 0., 0.)), u(1.09, 1.24), True)
        elif habit == 'hedge':
            self.hedge()
        elif habit == 'edge':
            # The lower row has no exposed flower stems. Stagger the
            # crowns so that older leaves drape over the outer kerb.
            phase = u(0., tau)
            for j in range(27):
                x = 1.39*((.754877666*j + .151*phase) % 1 - .5) + u(-.019, .019)
                y = .49*((.569840296*j + .117*phase) % 1 - .5) + u(-.016, .016)
                p = Vector((x, y, 0.))
                a = u(0., tau)
                for i in range(12):
                    self.leaf(p, a + i*2.4, u(.096, .182), u(.061, .231),
                              self.rng.choice(GREENS))
        else:
            # Tangential nursery spacing is ~1.45 m at the outer ring.
            # Keep stems behind the coping even on rotated, scaled trays.
            phase = u(0., tau)
            for j in range(34):
                x = 1.45*((.754877666*j + .135*phase) % 1 - .5) + u(-.024, .024)
                y = .66*((.569840296*j + .065*phase) % 1 - .5) + u(-.017, .017)
                self.clump(Vector((x, y, 0.)), u(.79, 1.13)*(1.+.113*sin(5*x+phase)),
                           palette=SCARLET if habit == 'scarlet' else
                           PALE if j in (3, 14, 19, 31) else GOLD)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces, shade_flat=False)
        mesh.materials.append(_material(True))
        colors = np.ones((len(self.points), 4), 'f')
        colors[:, :3] = np.clip(np.asarray(self.colors, dtype='f') / 255., 0., 1.)
        dye = mesh.color_attributes.new(name=COLOUR, type='BYTE_COLOR', domain='POINT')
        dye.data.foreach_set('color_srgb', colors.ravel())
        mesh['flowers'] = self.open
        mesh['double'] = self.double
        mesh['buds'] = self.buds
        mesh['leaves'] = self.leaves
        mesh.update()
        return mesh


def _stock(habit, index):
    title, count, seed = {
        'gold': ('金黄花带', 7, 0),
        'accent': ('外缘花丛', 7, 7),
        'edge': ('压边地被', 3, 14),
        'scarlet': ('朱红花带', 3, 17),
        # One distinct tray per section along the front, reused on the returns.
        'hedge': ('校名石矮篱', 10, 20),
    }[habit]
    variant = index % count
    name = f'花境 · {title} {variant+1}'
    return bpy.data.meshes.get(name) or Patch(seed + variant).mesh(name, habit)


def gate(b, x, y, width, depth, side):
    """Linked trays in the entry sign's local frame, inside the stone rim."""
    rng = Random(4101 + side)
    index = 0
    border = 'edge' if side else 'hedge'

    def row(habit, cx, cy, span, across, height, turn=False):
        nonlocal index
        n = max(1, round(span/1.48))
        facing = {}
        for j in range(n):
            index += 1
            mesh = _stock(habit, index)
            obj = b.link(bpy.data.objects.new('校门 · 花境', mesh))
            step = span*((j+.5)/n-.5)
            obj.location = (cx if turn else cx+step, cy+step if turn else cy, .096)
            # The yellow row is two trays longer than the nursery stock.
            # Turn repeated clumps so the same flower heads never face out twice.
            angle = rng.choice((0., tau/2))
            if habit == 'gold':
                if mesh in facing:
                    angle = tau/2 - facing[mesh]
                facing[mesh] = angle
            obj.rotation_euler.z = (tau/4 if turn else 0.) + angle
            # Neighboring root balls share irrigation. Keep the clipped
            # outside rim low while allowing gaps in the flowering crown.
            vigor=rng.uniform(.945,1.063)
            if habit in ('gold','scarlet'):
                vigor *= .953 + .109*sin(.96*j+cy) + .063*cos(2.77*j+.54*cy)
            obj.scale = (span/n/1.48, across/(.60 if habit == border else .74),
                         height*vigor)

    # Recess the taller flowers on the lamp side of the central bed.
    front, back = (.63, .99) if not side else (.73, .73)
    w, d = width-1.36, depth-front-back
    cy = y + (front-back)/2
    count = max(1, round(d/.79))
    for i in range(count):
        row('scarlet' if side else 'gold', x, cy+d*((i+.5)/count-.5), w, d/count, 1.34)
    row(border, x, y+(.12+front-depth)/2, width-.29, front-.12, 1.03 if side else 1.24)
    row(border, x, y+(depth-.12-back)/2, width-.29, back-.12, 1.09 if side else 1.18)
    for sign in (-1, 1):
        row(border, x+sign*(width/2-.40), cy, d, .55, 1.04 if side else 1.19, True)


def apply(scene):
    """Dress the seal and its two approach borders. Keep linked instances."""
    rim = scene.objects.get('校园生活 · 校徽花池')
    if not rim:
        return {}

    from campuskit import Kit
    from yibin_landscape import _bed

    local = rim.matrix_world.inverted()
    wells = Kit('校徽 · 两翼树池与花槽', rim.users_collection[0], parent=rim, lod=1)
    borders = set()
    stock = set()
    count = 0
    for obj in scene.objects:
        if not obj.name.startswith(('goldbed · ', 'topiary · ')):
            continue
        x, y, _ = local @ obj.location
        if obj.name.startswith('topiary'):
            # Pavement along the transverse approaches. Give the pruned
            # trees small individual soil wells and leave passage between.
            if (abs(y+207.) < .01 and abs(abs(x-1.8)-8.6) < .01) or (
                    abs(y+223.) < .01 and 11.99 < abs(x) < 28.01):
                # The first eastern trunk would graze the circular kerb.
                x = max(x, 12.67) if x > 0 and y < -222. else x
                _bed(wells, x, y, 1.03, 1.03, .223)
                obj.location = rim.matrix_world @ Vector((x, y, .208))
            continue

        r = hypot(x-1.8, y+221.)
        if r < 10.2:
            obj.location.z = .336 if r < 6.74 else .209
        elif abs(y+209.75) < .01:
            # Beyond the fourth tray on each side the grass is at datum.
            # Bridge the paving edge with soil beneath the first four.
            if 'flowers' not in obj.data:
                scale = obj.scale.y*1.21
                # Allow room for the stone return between the fourth
                # and fifth trays, without compressing the whole row.
                obj.scale = (scale*(.85 if 17. < r < 18. else 1.), scale, scale)
            if r < 17.:
                borders.add(1 if x > 1.8 else -1)
                obj.location.z = .213
            else:
                obj.location.z = -.006
        else:
            continue
        obj.data = _stock('gold', count*5)
        stock.add(obj.data)
        count += 1
    for sign in sorted(borders):
        _bed(wells, 1.8+sign*10.14, -209.75, 6.07, 1.17, .223)
    if wells.f and not scene.objects.get(wells.name):
        wells.flush()

    # Taller crowns in the original 62 outlying clumps. Keep clear of
    # the 100 coping stones even at the outermost stem of each crown.
    rng = Random(15973)
    for i in range(62):
        name = f'校徽 · 花丛 {i+1:02d}'
        obj = scene.objects.get(name)
        if not obj:
            obj = bpy.data.objects.new(name, _stock('accent', i))
            rim.users_collection[0].objects.link(obj)
            obj.parent = rim
        stock.add(obj.data)
        a = (i + rng.uniform(-.39, .39)) * tau/62
        d = rng.uniform(9.93, 10.017)
        obj.location = (1.8+d*cos(a), -221.+d*sin(a), .209)
        obj.rotation_euler.z = rng.uniform(0., tau)
        obj.scale = (rng.uniform(.84, 1.13),)*3
    return dict(patches=count, prototypes=len(stock),
                triangles=sum(len(m.loop_triangles) for m in stock))
