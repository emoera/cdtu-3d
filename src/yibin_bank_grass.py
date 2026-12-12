"""Dry sedges on the short return south of the activity centre.

Keep the survey shoreline and seeded fans. Leaf habit, worn turf, soil
relief and the distribution of young shoots are inferred, in metres.
"""
from math import ceil, cos, pi, sin, tau
from random import Random

from mathutils import Vector

BLADES = {'life_rush': 'bank_sedge', 'life_rush2': 'bank_spring',
          'life_tip': 'bank_shoot', 'life_reed': 'bank_straw'}
SOIL = 'bank_humus'
STEPS = (13, 9)


def dry_return(x, y):
    return -85.5 < x < -65. and 80. < y < 86.5


def materials(b):
    from campuskit import linear
    from lookdev import Graph

    for name, tone in zip((*BLADES.values(), SOIL),
                          ('#455a31', '#677d40', '#8d9e55', '#a08a58', '#665638')):
        soil = name == SOIL
        m = b.define(name, tone, .89 if soil else .59)
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if p.inputs['Base Color'].is_linked:
            continue
        g = Graph(m.node_tree)
        geo = g.node('NewGeometry', -1620, 490).outputs
        xyz = geo['Position']
        if soil:
            p.inputs['Specular IOR Level'].default_value = .11
            mottling = g.noise(xyz, 2.6, 3., -1340, 600, '露土与苔草')
            grain = g.noise(xyz, 63., 3.5, -1340, 230, '腐殖质')
            cover = g.remap(mottling, .36, .57, 0., 1., -1010, 650)
            tint = g.mix(linear(tone), linear('#617842'), cover, -768, 603)
            level = g.remap(grain, .29, .71, .36, 1.46, -749, 220)
            g.set(p.inputs['Base Color'], g.mix(tint, level, 1., -380, 530, 'MULTIPLY'))
            g.set(p.inputs['Normal'], g.bump(grain, .50, .008, -372, 124))
            continue
        height = g.node('SeparateXYZ', -1250, 760)
        g.set(height.inputs[0], xyz)
        rise = g.remap(height.outputs['Z'], 0., .19, .72, 1.13, -995, 703, '从鞘到叶尖')
        age = g.remap(geo['Random Per Island'], 0., 1., .77, 1.26, -990, 375)
        gain = g.op('MULTIPLY', rise, age, -709, 575)
        colour = g.vec('SCALE', linear(tone)[:3], gain, -404, 485)
        g.set(p.inputs['Base Color'], colour)
        p.inputs['Specular IOR Level'].default_value = .21
        thin = g.node('BsdfTranslucent', -33, -278, '逆光薄叶')
        g.set(thin.inputs[0], colour)
        mix = g.node('MixShader', 309, 247)
        for i, source in enumerate((.23, p.outputs[0], thin.outputs[0])):
            g.set(mix.inputs[i], source)
        output = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
        output.location = (555, 247)
        g.set(output.inputs[0], mix.outputs[0])


def blade(verts, faces, lod, x, y, z, a, h, width, reach, lean, droop):
    """One continuous leaf, with the two margins sharing a keel and tip."""
    u, v = cos(a), sin(a)
    roll = .64*sin(3*a)
    steps = STEPS[lod]
    for j in range(steps):
        t = j/steps
        run = reach*(.12+.11*t+.77*t*t)
        rib = Vector((x+u*run+lean*t, y+v*run, z+h*t-droop*t**3))
        # Turn the cross-section with the actual tangent, even where an
        # older leaf arches down. The sheath opens out towards the light.
        speed = reach*(.11+1.54*t)
        tangent = Vector((u*speed+lean, v*speed, h-3*droop*t*t)).normalized()
        front = tangent.cross(Vector((-v, u, 0.))).normalized()
        lateral = front.cross(tangent)
        bend = roll*t
        side = lateral*cos(bend)+front*sin(bend)
        normal = tangent.cross(side)
        w = width*(.39+.22*sin(pi*t))*(1.-t**4)
        fold = w*(.35-.24*t)
        k = len(verts)
        verts.extend((rib-w*side+fold*normal, rib, rib+w*side+fold*normal))
        if j:
            faces.extend(((k-3, k-2, k+1, k), (k-2, k-1, k+2, k+1)))
    tip = len(verts)
    verts.append((x+u*reach+lean, y+v*reach, z+h-droop))
    faces.extend(((tip-3, tip-2, tip), (tip-2, tip-1, tip)))


def _sprouts(b, rng, x, y, height):
    """Young shoots and a few spent blades between the established fans."""
    phase = rng.random()*tau
    for i in range(rng.randint(4, 8)):
        a = phase+i*2.4+rng.uniform(-.3, .3)
        u, v = cos(a), sin(a)
        h = height*rng.uniform(.66, 1.2)
        reach = h*rng.uniform(.21, 1.04)
        w = rng.uniform(.0017, .0042)
        shade = rng.choice(('life_rush', 'life_rush2', 'life_tip', 'life_tip', 'life_reed'))
        points = [(x+u*(.012+run*reach)-v*side*w, y+v*(.012+run*reach)+u*side*w, z)
                  for run, side, z in ((.06,-1,-.007),(.06,1,-.007),
                                       (.22,-.91,h*.35),(.22,.91,h*.35),
                                       (.52,-.58,h*.66-.064*reach),(.52,.58,h*.66-.064*reach),
                                       (1.,0,h-.30*reach))]
        b.mesh(points, [(0,1,3,2), (2,3,5,4), (4,5,6)], BLADES[shade])


def _sections(ring):
    """Interpolate mitred inward offsets along the straight and both bends."""
    for i, (x, y, u, v, length, nx, ny) in enumerate(ring):
        if not dry_return(x, y):
            continue
        ax, ay = ring[i-1][-2:]
        bx, by = ring[(i+1) % len(ring)][-2:]
        s, t = 1.+nx*ax+ny*ay, 1.+nx*bx+ny*by
        count = ceil(length/.114)
        for j in range(count):
            f = j/count
            a = (1.-f)*(nx+ax)/s + f*(nx+bx)/t
            c = (1.-f)*(ny+ay)/s + f*(ny+by)/t
            px, py = x+u*f*length, y+v*f*length
            if dry_return(px, py):
                yield px, py, a, c


def understorey(b, bank):
    """Bury all four edges of the soil relief under the shared lawn."""
    rng = Random(17264)
    for ring in bank.rings:
        rows = list(_sections(ring))
        points, faces = [], []
        for i, (x, y, nx, ny) in enumerate(rows):
            width = 1.23+.24*cos(.94*x+1.36*y)+.08*sin(2.6*y)
            for j in range(13):
                depth = .308+width*j/12
                a, c = x-nx*depth, y-ny*depth
                vigour = .52+.26*sin(4.1*a+3*c)+.21*cos(6.4*c-2.4*a)
                h = .006+.014*vigour+rng.uniform(-.004, .005)
                if i in (0,len(rows)-1) or j in (0,12):
                    h = -.004
                k = len(points)
                points.append((a, c, h))
                if i and j:
                    faces.append((k-14, k-1, k, k-13))
                if h > 0 and rng.random() < .08+.54*vigour:
                    a += rng.uniform(-.045, .045)
                    c += rng.uniform(-.045, .045)
                    _sprouts(b, rng, a, c, .037+.064*vigour+rng.uniform(-.004,.020))
        if faces:
            b.mesh(points, faces, SOIL)
