"""Shared woody crowns for the wooded slopes of Yibin.

The stem positions and dimensions are ecological approximations in survey
metres. Each crown has a curved leader, lateral forks and folded sprays
anchored along the terminal branches. No alpha or view-dependent geometry.
"""
from math import cos, sqrt, tau

import bpy
import numpy as np

from lookdev import Graph
from yibin_foliage import UP, _dir, _material, _Tree
from yibin_grove import lamina


def _finish(leaf):
    """Match the outer-valley scattering of the terrain on leaves and bark."""
    name = '宜宾 · 山林阔叶' if leaf else '宜宾 · 山林树皮'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = (lamina() if leaf else _material(False)).copy()
    mat.name = name
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    g = Graph(tree)
    if leaf:
        bsdf.inputs['Roughness'].default_value = .68
        bsdf.inputs['Specular IOR Level'].default_value = .141
        # Flushes of lighter foliage cross individual trees. Sample
        # in metres so that stands hold their hues as the camera moves.
        pos = g.node('NewGeometry', -1460, 785).outputs['Position']
        local = g.noise(pos, .036, 2.37, -1210, 785, '林地新梢')
        age = g.remap(local, .32, .69, 0., 1., -969, 785)
        shift = g.mix((.57, .735, .876, 1.), (1.48, 1.22, .92, 1.), age, -747, 785)
        source = bsdf.inputs['Base Color'].links[0].from_socket
        tint = g.mix(source, shift, 1., -430, 760, 'MULTIPLY')
        g.set(bsdf.inputs['Base Color'], tint)
        back = next(n for n in tree.nodes if n.type == 'BSDF_TRANSLUCENT')
        g.set(back.inputs[0], tint)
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
        forks = self.r.randint(14, 18)
        clear = u(1.6, 2.8)
        extent = u(2.14, 2.68) if pointed else u(2.62, 3.21)
        if self.habit == 'scrub':
            clear = u(.52, .89)
            extent = u(3.15, 3.82)
        # Several leaders finish at similar heights in a rounded canopy.
        top = u(7.3, 8.6) if pointed else u(6.8, 7.8)
        if self.habit == 'scrub':
            top = u(4.52, 5.14)
        lean = u(0, tau)
        drift = _dir(lean) * u(.14, 1.32)
        phase = u(0, tau)
        trunk = [-.1*UP, .34*UP]
        radii = [.274, .192]
        for i in range(forks):
            q = i/(forks-1)
            trunk.append(UP * (clear + q*(top-clear)) + drift*q
                         + _dir(phase + 2.4*i) * u(.015, .09))
            radii.append(.153 - .127*q)
        self.limb(trunk, radii, 6)

        for i in range(forks):
            q = i/(forks-1)
            a = phase + 2.39996*i + u(-.44, .44)
            direction, side = _dir(a), _dir(a + .25*tau)
            profile = 1 - .84*q**1.32 if pointed else sqrt(1 - (.97*q)**3)
            length = extent * profile * u(.64, 1.06) * (1 + .171*cos(a-lean))
            lift = u(.48, 1.76) + .36*q
            if i % 5 == 1:
                length *= .72
                lift += 1.59*(1-q)
            start = trunk[i+2]
            elbow = start + direction*(.54*length) + UP*(.39*lift)
            tip = start + direction*length + UP*lift + side*u(-.42, .42)
            self.limb([start, elbow, tip], [.061-.038*q, .027-.012*q, .008], 4)
            fresh = u(.045, .58) + .23*q
            # Split off on alternating sides of the bough. A final shoot
            # continues its axis and carries the most exposed sprays.
            for j in range(6):
                t = (j + u(.59, .98))/6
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
        old = np.array([30., 61., 45.])
        young = (np.array([87., 135., 64.]) if self.habit == 'spreading'
                 else np.array([112., 143., 58.]))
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
