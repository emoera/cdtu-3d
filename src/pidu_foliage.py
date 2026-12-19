"""Pidu cinema trees. Grow individual leaves on a linked woody skeleton."""

from itertools import chain
from math import cos, sin, sqrt, tau

import bpy
import numpy as np
from mathutils import Vector

from pidu_botany import CANOPY_TINT, UP, _axis

# Primary limbs, laterals per limb, forks, shoots, leaves per shoot.
# Last pair is the mean blade length (metres) and aspect ratio (width / length).
HABIT = {
    'camphor':   (22, 9, 5, 4, 11, .163, .58),
    'plane':     (22, 9, 5, 4,  9, .199, .85),
    'osmanthus': (21, 8, 5, 3, 13, .135, .53),
    'ginkgo':    (26, 8, 5, 3, 11, .127, .96),
    'willow':    (18, 8, 5, 4, 15, .180, .25),
    'plum':      (15, 7, 4, 3, 11, .136, .61),
}

# Old and new leaves in sRGB. The age pattern is correlated along each limb.
PIGMENT = {
    'camphor':   ((78, 107, 77), (130, 162, 94)),
    'plane':     ((84, 112, 69), (158, 176, 104)),
    'osmanthus': ((73, 102, 66), (127, 154, 83)),
    'ginkgo':    ((78, 108, 69), (152, 174, 100)),
    'willow':    ((87, 111, 77), (159, 182, 107)),
    'plum':      ((89, 71, 65), (157, 116, 93)),
}


def _material(b):
    """The leaf passes a portion of the incident light to its unlit face."""
    mat = b.define('Botany.Lamina', '#496635', rough=.61)
    graph = mat.node_tree
    if graph.nodes.get(CANOPY_TINT):
        return mat
    new, link = graph.nodes.new, graph.links.new
    shader = next(n for n in graph.nodes if n.type == 'BSDF_PRINCIPLED')
    output = next(n for n in graph.nodes if n.type == 'OUTPUT_MATERIAL')
    shader.inputs['Specular IOR Level'].default_value = .151
    colour = new('ShaderNodeVertexColor')
    colour.name = colour.layer_name = CANOPY_TINT
    colour.location = (-1050, 310)
    info = new('ShaderNodeObjectInfo')
    info.location = (-1320, -70)
    warm = new('ShaderNodeMixRGB')
    warm.location = (-1050, -80)
    warm.inputs[1].default_value = (.74, .86, 1.07, 1.)
    warm.inputs[2].default_value = (1.28, 1.16, .87, 1.)
    link(info.outputs['Random'], warm.inputs[0])
    tint = new('ShaderNodeMixRGB')
    tint.location = (-720, 235)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    link(colour.outputs['Color'], tint.inputs[1])
    link(warm.outputs[0], tint.inputs[2])
    through = new('ShaderNodeBsdfTranslucent')
    through.location = (-360, 550)
    link(tint.outputs[0], through.inputs['Color'])
    link(tint.outputs[0], shader.inputs['Base Color'])
    mix = new('ShaderNodeMixShader')
    mix.location = (100, 360)
    mix.inputs[0].default_value = .34
    link(shader.outputs[0], mix.inputs[1])
    link(through.outputs[0], mix.inputs[2])
    output.location = (370, 360)
    link(mix.outputs[0], output.inputs['Surface'])
    return mat


def _scaffold(tree):
    """Fork the trunk into tapering limbs. Return the outer branch segments."""
    knots, _, turn, girth = tree.trunk()
    u = tree.habit.uniform
    radius, height = tree.radius, tree.h - tree.green
    arms, joints, *_ = HABIT[tree.kind]
    phase = u(0, tau)
    crown = []
    for i in range(arms):
        t = (i+.29)/arms
        f = t*3.96
        j = 3+int(f)
        start = knots[j].lerp(knots[j+1], f % 1)
        az = turn + i*2.39996 + u(-.29, .29)
        out, across = _axis(az), _axis(az+tau*.25)
        spread = sqrt(1.-(1.4*t-.49)**2)
        if tree.upright:
            spread = 1.-.67*t**1.6
        length = radius*spread*u(.53, .83)*(1.+.13*cos(az-phase))
        rise = height*(.174+.69*t+u(-.075, .073))+tree.green-start.z
        if i % 5 == 3 and not tree.clipped:
            rise += .17*height*(1.-t)
            length *= .77
        bow = across*length*u(-.31, .31) + UP*rise*u(-.15, .28)
        limb = [start]
        for n in range(1, 6):
            q = .2*n
            kink = across*length*u(-.055, .055)+UP*rise*u(-.053, .053)
            limb.append(start + (out*length + UP*rise)*q + bow*sin(q*3.14) + kink)
        limb[1:] = map(Vector, _prune(tree, np.asarray(limb[1:], dtype='f')))
        thick = girth*(.51-.34*t)*u(.81, 1.11)
        tree.limb(limb, [thick*w for w in (1., .84, .65, .43, .26, .12)],
                  7 if not tree.lod else 5)
        age = u(.04, .44)+.15*t
        for k in range(joints):
            q = 1.64 + 3.35*(k+u(.1, .98))/joints
            j = int(q)
            p = limb[j].lerp(limb[j+1], q-j)
            a = az + (-1 if k % 2 else 1)*u(.36, 1.56)
            side = _axis(a)
            scale = radius*u(.164, .356)*(1.-.46*t if tree.upright else 1.)
            stem = p + scale*(side*.47+out*.11+UP*u(-.26, .37))
            end = stem + scale*(_axis(a+u(-.51, .51))*.52+UP*u(-.27, .62))
            stem, end = map(Vector, _prune(tree, np.asarray([stem, end], dtype='f')))
            tree.limb([p, stem, end], [thick*.261, .014, .0045], 4 if not tree.lod else 3)
            crown.append((*stem, *end, a, age+u(-.14, .17)))
    return np.asarray(crown, dtype='f')


def _repeat(rng, parents, count):
    """Stagger attachments and turn successive buds around the parent shoot."""
    rows = np.repeat(parents, count, axis=0)
    step = np.tile(np.arange(count, dtype='f'), len(parents))[:, None]
    def u(low, high):
        return rng.uniform(low, high, (len(rows), 1)).astype('f')

    q = (step+u(.11, .95))/count
    p = rows[:, :3]+(rows[:, 3:6]-rows[:, :3])*q
    phase = np.repeat(rng.uniform(0, tau, (len(parents), 1)), count, axis=0)
    az = phase+step*2.39996+u(-.36, .36)
    return p, rows, q, az, u


def _shoots(tree, rng, parents, count, terminal):
    p, rows, q, az, u = _repeat(rng, parents, count)
    length = tree.radius * (u(.061, .129) if terminal else u(.088, .191))
    x = np.cos(az) + .35*np.cos(rows[:, 6:7])
    y = np.sin(az) + .35*np.sin(rows[:, 6:7])
    z = u(-.82, 1.03)+.24*q
    if tree.willow and terminal:
        # Short ascending shoots carry leaves above the pendulous twigs.
        hanging = u(0., 1.) > .19
        x *= np.where(hanging, .48, .89)
        y *= np.where(hanging, .48, .89)
        z = np.where(hanging, u(-4.4, -1.24), z)
    end = _prune(tree, p + length*np.hstack((x, y, z)))
    return np.hstack((p, end, az, rows[:, 7:8]+u(-.13, .14))).astype('f')


def _copies(verts, faces):
    """Vectorise repeated geometry while keeping one mesh for the whole tree."""
    faces = np.asarray(faces, dtype='i')[None, :, :] + (
        len(verts)*np.arange(len(verts[0]), dtype='i')[:, None, None])
    return np.stack(verts, axis=1).reshape(-1, 3), faces.reshape(-1, 3)


def _twigs(rows, width, taper=False):
    """Give the small woody twigs a taper and three sides."""
    p, end = rows[:, :3], rows[:, 3:6]
    axis = end-p
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    up = np.zeros_like(axis)
    up[:, 2] = 1.
    up[np.abs(axis[:, 2]) > .99999] = (1., 0., 0.)
    side = np.cross(axis, up)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    cross = np.cross(axis, side)
    ring = [width*(c*side+s*cross) for c, s in ((1, 0), (-.5, .866), (-.5, -.866))]
    if taper:
        return _copies([p+r for r in ring]+[end], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])
    verts = [p+r for r in ring] + [end+.39*r for r in ring]
    faces = [(0, 1, 4), (4, 3, 0), (1, 2, 5), (5, 4, 1), (2, 0, 3), (3, 5, 2)]
    return _copies(verts, faces)


def _blades(tree, rng, shoots):
    """Individual blades with varied roll, pitch, venation and age."""
    count, length, aspect = HABIT[tree.kind][-3:]
    p, rows, q, az, u = _repeat(rng, shoots, count)
    pitch = u(-1.13, .68)+q*.31
    if tree.willow:
        pitch = u(-1.38, -.25)
    fwd = np.hstack((np.cos(az)*np.cos(pitch), np.sin(az)*np.cos(pitch), np.sin(pitch)))
    side = np.hstack((-np.sin(az), np.cos(az), np.zeros_like(az)))
    roll = u(-1.12, 1.12)
    side = side*np.cos(roll) + np.cross(fwd, side)*np.sin(roll)
    normal = np.cross(fwd, side)
    size = length*u(.74, 1.24)
    half = side*aspect*size*u(.40, .60)
    chord = fwd*size
    arch = normal*size*u(.025, .127)
    tip = p + chord - normal*size*u(.02, .19)
    if tree.upright:
        # Flared ginkgo blade. Larger detail includes the split tip.
        edge = p + chord*.71 + arch
        if tree.lod:
            verts = [p, edge-half, tip-half*.41, tip+half*.41, edge+half]
            faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]
        else:
            verts = [p, edge-half, tip-half*.47, tip-chord*.139, tip+half*.47, edge+half]
            faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
    elif tree.kind == 'plane' and not tree.lod:
        shoulder = p + chord*.47 + arch
        verts = [p, shoulder-half, shoulder-half*.56, tip-half*.59-chord*.18,
                 tip-chord*.31-half*.15, tip, tip-chord*.31+half*.15,
                 tip+half*.59-chord*.18, shoulder+half*.56, shoulder+half]
        faces = [(0, j, j+1) for j in range(1, 9)]
    else:
        mid = p + chord*u(.409, .58)
        if tree.lod:
            verts = [p, mid-half+arch, tip, mid+half+arch]
            faces = [(0, 1, 2), (2, 3, 0)]
        else:
            verts = [p, mid-half, tip, mid+half, mid+arch]
            faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    dark, light = PIGMENT[tree.kind]
    if tree.tapered:
        dark, light = (72, 104, 73), (122, 157, 89)
    fresh = np.clip(rows[:, 7:8]+.16*q+u(-.22, .18), 0., 1.)
    pigment = (dark+(np.subtract(light, dark)*fresh))*u(.84, 1.16)
    colours = np.repeat(pigment[:, None, :], len(verts), axis=1)
    colours[:, 0] *= (1.12, 1.04, .86)
    colours[:, 1] *= .91
    colours[:, -1] *= 1.08
    return (*_copies(verts, faces), colours.reshape(-1, 3)/255.)


def _prune(tree, points):
    """Keep one leaf of headroom on each woody tip. Never squash a blade."""
    margin = 1.35*HABIT[tree.kind][-2]
    low = tree.green - (.92 if tree.willow else .12) + margin
    high = tree.h - margin
    center = (low+high)*.5
    x, y, z = points.T
    t = (z-center)/(.5*(high-low))
    r = np.hypot(x, y)/(tree.radius-margin)
    if tree.tapered:
        r /= 1.-.75*np.clip(.5*t+.5, 0., 1.)**1.66
    power = 2. if tree.clipped else 2.37
    dist = (r**power + np.abs(t)**power)**(1./power)
    excess = np.maximum(0., dist-.87)
    factor = 1.-excess**2/((.13+excess)*np.maximum(.01, dist))
    x *= factor
    y *= factor
    z[:] = center+(z-center)*factor
    return points


def build(tree):
    """Write all fine geometry in bulk. Branch UVs retain the limewash band."""
    rng = np.random.default_rng(317003 + tree.seed)
    outer = _scaffold(tree)
    forks = _shoots(tree, rng, outer, HABIT[tree.kind][2], False)
    shoots = _shoots(tree, rng, forks, HABIT[tree.kind][3], True)
    leaf, tris, rgb = _blades(tree, rng, shoots)
    b = tree.b
    vertices = [np.asarray(b.v, dtype='f')]
    indices = [np.fromiter(chain.from_iterable(b.f), dtype='i')]
    lengths = [np.fromiter(map(len, b.f), dtype='i')]
    for v, f in (_twigs(forks, .0081), _twigs(shoots, .0042, True), (leaf, tris)):
        indices.append(f.ravel()+sum(map(len, vertices)))
        lengths.append(np.full(len(f), 3, dtype='i'))
        vertices.append(v)
    xyz = np.asarray(np.vstack(vertices), dtype='f')
    xyz[:tree.branches, 2] = np.maximum(0., xyz[:tree.branches, 2])
    loops = np.concatenate(indices)
    offsets = np.cumsum(np.concatenate(lengths), dtype='i')
    mesh = bpy.data.meshes.new(b.name)
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set('co', xyz.ravel())
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set('vertex_index', loops)
    mesh.polygons.add(len(offsets))
    mesh.polygons.foreach_set('loop_start', np.r_[np.int32(0), offsets[:-1]])
    mesh.materials.append(tree.wood)
    mesh.materials.append(_material(b))
    green = np.arange(len(offsets)) >= len(offsets)-len(tris)
    mesh.polygons.foreach_set('material_index', green.astype('i'))
    mesh.polygons.foreach_set('use_smooth', ~green)
    mesh.update(calc_edges=True)
    uv = np.zeros((len(loops), 2), dtype='f')
    uv[:len(tree.uv)] = tree.uv
    uv[len(tree.uv):-tris.size] = (.35, .71)
    mesh.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel())
    rgba = np.ones((len(xyz), 4), dtype='f')
    rgba[-len(leaf):, :3] = rgb
    color = mesh.color_attributes.new(name=CANOPY_TINT, type='BYTE_COLOR', domain='POINT')
    color.data.foreach_set('color_srgb', rgba.ravel())
    mesh.color_attributes.active_color = color
    mesh['blade_count'] = len(shoots)*HABIT[tree.kind][4]
    mesh['shoot_count'] = len(shoots)
    b._clear()
    return b.link(bpy.data.objects.new(b.name, mesh))
