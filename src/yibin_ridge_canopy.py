"""Shared woody crowns for the wooded slopes of Yibin.

The stem positions and dimensions are ecological approximations in survey
metres. Each crown has a curved leader, lateral forks and folded sprays
anchored along the terminal branches. No alpha or view-dependent geometry.
"""
from math import cos, sqrt, tau

import bpy
import numpy as np

from campuskit import linear
from lookdev import Graph
from yibin_foliage import UP, _dir, _material, _Tree


# Growth habits inferred from the dark stands and brighter spring clumps in
# Y21. First fork, branch reach, leader height, stem radius (m), old/new sRGB.
FORM = {
    'upright': ((1.16, 2.33), (1.83, 2.34), (8.25, 9.71), (.101, .147), (24, 49, 43), (64, 112, 68)),
    'spreading': ((1.61, 2.85), (2.65, 3.29), (6.8, 7.8), (.132, .179), (30, 61, 45), (87, 135, 64)),
    'forked': ((.75, 1.73), (3.06, 3.65), (5.7, 7.24), (.128, .188), (31, 65, 41), (106, 151, 55)),
    'flush': ((.88, 1.77), (2.28, 3.17), (4.83, 6.25), (.089, .131), (52, 83, 38), (143, 179, 52)),
    'scrub': ((.52, .89), (3.15, 3.82), (4.52, 5.14), (.085, .129), (37, 66, 38), (121, 149, 58)),
}


def _finish(leaf):
    """Match the outer-valley scattering of the terrain on leaves and bark."""
    name = '宜宾 · 山林阔叶' if leaf else '宜宾 · 山林树皮'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    # Use the unshifted leaf colours. Tree-by-tree hue randomisation in the
    # avenue material would scatter bright tips across the darker stands.
    mat = _material(leaf).copy()
    mat.name = name
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    g = Graph(tree)
    if leaf:
        bsdf.inputs['Roughness'].default_value = .68
        bsdf.inputs['Specular IOR Level'].default_value = .141
        next(n for n in tree.nodes if n.type == 'MIX_SHADER').inputs[0].default_value = .338
        # Flushes of lighter foliage cross individual trees. Sample
        # in metres so that stands hold their hues as the camera moves.
        pos = g.node('NewGeometry', -1460, 785).outputs['Position']
        local = g.noise(pos, .021, 2.37, -1210, 785, '林地新梢')
        age = g.remap(local, .32, .69, 0., 1., -969, 785)
        shift = g.mix((.64, .76, .96, 1.), (1.29, 1.17, .85, 1.), age, -747, 785)
        source = bsdf.inputs['Base Color'].links[0].from_socket
        tint = g.mix(source, shift, 1., -430, 760, 'MULTIPLY')
        g.set(bsdf.inputs['Base Color'], tint)
        back = next(n for n in tree.nodes if n.type == 'BSDF_TRANSLUCENT')
        g.set(back.inputs[0], tint)
    else:
        # Sheltered bark in a closed stand is darker than a street tree.
        bsdf.inputs['Specular IOR Level'].default_value = .145
        ramp = next(n for n in tree.nodes if n.type == 'VALTORGB').color_ramp
        ramp.elements[0].color = linear('#24231d')
        ramp.elements[1].color = linear('#625d4b')
    distance = g.node('CameraData', -940, -610).outputs['View Distance']
    far = g.remap(distance, 2110., 3860., 0., .69, -694, -610, '远山空气')
    far.node.interpolation_type = 'SMOOTHERSTEP'
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    sky = g.node('Emission', 374, -485, '远山散射')
    g.set(sky.inputs[0], (.137, .228, .349, 1.))
    mix = g.node('MixShader', 678, -122)
    g.set(mix.inputs[0], far)
    g.set(mix.inputs[1], output.inputs[0].links[0].from_socket)
    g.set(mix.inputs[2], sky.outputs[0])
    output.location = (915, 130)
    g.set(output.inputs[0], mix.outputs[0])
    if hasattr(mat, 'cycles'):
        mat.cycles.emission_sampling = 'NONE'
    return mat


class Crown(_Tree):
    """Interleaved spreading branches with occasional competing leaders."""

    def grow(self):
        u = self.r.uniform
        pointed = self.habit == 'upright'
        divided = self.habit in ('forked', 'scrub')
        forks = self.r.randint(14, 18)
        clear, extent, top, radius = (u(*limits) for limits in FORM[self.habit][:4])
        lean = u(0, tau)
        drift = _dir(lean) * u(.11, .62 if pointed else 1.46)
        bend = _dir(lean + .25*tau) * clear * u(-.17, .17)
        phase = u(0, tau)
        trunk = [-.1*UP, .34*UP]
        radii = [radius*1.72, radius*1.21]
        for i in range(forks):
            q = i/(forks-1)
            trunk.append(UP * (clear + q*(top-clear)) + drift*q + bend*(1-q*q)
                         + _dir(phase + 2.4*i) * u(.009, .053))
            radii.append(radius * (1 - .84*q))
        self.limb(trunk, radii, 6)

        for i in range(forks):
            q = i/(forks-1)
            a = phase + 2.39996*i + u(-.44, .44)
            direction, side = _dir(a), _dir(a + .25*tau)
            profile = 1 - .84*q**1.32 if pointed else sqrt(1 - (.97*q)**3)
            length = extent * profile * u(.64, 1.06) * (1 + .171*cos(a-lean))
            lift = u(.48, 1.76) + .36*q
            # Two existing low scaffolds become co-dominant leaders. Keep
            # the same rings, shoots and triangle count on the joined bole.
            leader = divided and i in (0, 4)
            if leader:
                lift = (top - clear)*(1-q)*u(.79, 1.02)
            elif i % 5 == 1:
                length *= .72
                lift += 1.59*(1-q)
            start = trunk[i+2]
            elbow = start + direction*(.54*length) + UP*((.64 if leader else .39)*lift)
            tip = start + direction*length + UP*lift + side*u(-.42, .42)
            base = radii[i+2] * (.74 if leader else .41)
            self.limb([start, elbow, tip], [base, .46*base, .19*base], 4)
            fresh = u(.045, .58) + .23*q
            # Split off on alternating sides of the bough. A final shoot
            # continues its axis and carries the most exposed sprays.
            for j in range(6):
                t = (j + u(.59, .98))/6
                if leader:
                    t = .28 + .72*t
                root = start.lerp(elbow, 2*t) if t < .5 else elbow.lerp(tip, 2*t-1)
                angle = a + (1 if j % 2 else -1)*u(.57, 1.77) if j < 5 else a
                spread = u(.55, 1.24)*(.64 + .46*profile)
                end = root + _dir(angle)*spread + UP*u(-.47, 1.27)
                self.limb([root, end], [.017, .004], 3)
                self.twigs.append((*root, *end, fresh + u(-.16, .17)))
        self.wood = np.asarray(self.wood, 'f')

    def leaves(self):
        # A spray represents a short leafy shoot. An offset keel and unequal
        # wings give each one thickness in profile and an open, ragged tip.
        rng = np.random.default_rng(self.seed + 2741)
        count = 14
        branch = np.repeat(np.asarray(self.twigs, 'f'), count, axis=0)
        n = len(branch)

        def u(low, high):
            return rng.uniform(low, high, (n, 1))

        step = np.tile(np.arange(count), len(self.twigs))[:, None]
        q = (step + u(.06, .99)) / count
        anchor = branch[:, :3] + (branch[:, 3:6] - branch[:, :3])*q
        angle = np.repeat(rng.uniform(0, tau, (len(self.twigs), 1)), count, axis=0)
        angle += step*2.39996 + u(-.31, .31)
        pitch = u(-1.12, 1.17)
        direction = np.hstack((np.cos(angle)*np.cos(pitch), np.sin(angle)*np.cos(pitch), np.sin(pitch)))
        side = np.hstack((-np.sin(angle), np.cos(angle), np.zeros_like(q)))
        normal = np.cross(direction, side)
        length = u(.39, .86)
        mid = anchor + direction*length*u(.43, .65)
        half = side*length*u(.26, .46)
        left = mid - half + normal*length*u(-.26, .19)
        right = mid + half*u(.7, 1.16) + normal*length*u(-.28, .16)
        keel = mid + normal*length*u(.125, .25)
        tip = anchor + direction*length - normal*length*u(.03, .26)
        points = np.stack((anchor, left, right, keel, tip), axis=1)
        tri = np.array([(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2)])
        faces = tri[None] + 5*np.arange(n)[:, None, None]
        old, young = np.asarray(FORM[self.habit][4:])
        age = np.clip(branch[:, 6:7] + .15*q + u(-.23, .22), 0., 1.)
        pigment = (old + (young-old)*age)*u(.71, 1.12)
        colors = pigment[:, None, :] * np.array([.69, .91, .99, 1.04, 1.11])[None, :, None]
        return points.reshape(-1, 3), faces.reshape(-1, 3), colors.reshape(-1, 3)/255.

    def build(self, label):
        mesh = super().build(label)
        mesh.materials[0] = _finish(False)
        mesh.materials[1] = _finish(True)
        del mesh['blade_count']
        mesh['sprays'] = (len(mesh.vertices) - len(self.wood)) // 5
        return mesh
