"""Seat the linked Yibin aquatics against the actual riprap at the activity centre."""
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

from campuskit import material
from lookdev import Graph
from yibin_bank_grass import BLADES
from yibin_blades import SHOOT, reed_stock
from yibin_shore import ROOT, activity_bank
from yibin_web_reeds import _riprap


def _mineral(source):
    """Weathered stone, with mottled wetting tied to lake level in metres."""
    m = material('湖岸 · '+source.name, source.diffuse_color, .78)
    p = m.node_tree.nodes.get('Principled BSDF')
    if p.inputs['Base Color'].is_linked:
        return m
    g = Graph(m.node_tree)
    geometry = g.node('NewGeometry', -1880, 150, '世界坐标').outputs
    xyz = geometry['Position']
    separate = g.node('SeparateXYZ', -1630, 630)
    g.set(separate.inputs[0], xyz)
    vein = g.vec('MULTIPLY', xyz, (1., 1., 2.85), -1640, 175)
    band = g.noise(vein, 2.7, 4.5, -1410, 170, '沉积岩层')
    grain = g.noise(xyz, 28., 3.7, -1400, -180, '风化砂砾')
    pits = g.noise(xyz, 132., 2.3, -1400, -530, '岩面微孔')
    variation = g.mix(band, grain, .38, -1130, 200)
    stain = g.remap(variation, .27, .70, -.075, .08, -900, 660)
    base = tuple(.053+.86*x for x in source.diffuse_color[:3])+(1.,)
    if source.name == 'sandstone':
        # Each primary stone is a separate mesh island. Darker, more
        # porous pieces retain moisture higher above the same lake level.
        island = geometry['Random Per Island']
        base = g.mix((.10,.11,.09,1.), base, island, -1120, 470, label='岸石矿色')
        offset = g.remap(island, 0., 1., -.10, .045, -1110, 900, '吸水高度')
        stain = g.op('ADD', stain, offset, -885, 900)
    level = g.op('ADD', separate.outputs['Z'], stain, -660, 670)
    wet = g.remap(level, -1.566, -1.423, .92, 0., -437, 650, '水位与苔痕')
    tint = g.remap(variation, .24, .71, .34, 1.38, -890, 270, '矿物浓淡')
    mineral = g.mix(base, tint, 1., -664, 287, 'MULTIPLY')
    soaked = g.mix(mineral, (.19,.25,.17,1.), wet, -430, 283, 'MULTIPLY')
    g.set(p.inputs['Base Color'], soaked)
    g.set(p.inputs['Roughness'], g.remap(wet, 0., 1., .78, .30, -430, -75))
    relief = g.mix(variation, pits, .14, -881, -270)
    g.set(p.inputs['Normal'], g.bump(relief, .62, .014, -435, -305, '露头与蚀坑'))
    return m


def _trim(source, blocked):
    """Discard complete shoots. Preserve the remaining vertex colours and UVs."""
    bm = bmesh.new()
    try:
        bm.from_mesh(source)
        layer = bm.verts.layers.int[SHOOT]
        remove = [v for v in bm.verts if v[layer] in blocked]
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        mesh = source.copy()
        bm.to_mesh(mesh)
        mesh.update()
        return mesh
    finally:
        bm.free()


def _masonry(scene):
    """Use both faces of the coping and the actual cut beside the steps."""
    points, triangles = [], []
    for name in ('滨岸', '博翠湖 · 台阶挡墙'):
        wall = scene.objects.get(name)
        if wall:
            offset = len(points)
            points.extend(wall.matrix_world @ v.co for v in wall.data.vertices)
            triangles.extend(tuple(offset+i for i in f.vertices) for f in wall.data.loop_triangles)
    if triangles:
        return BVHTree.FromPolygons(points, triangles, all_triangles=True)


def _fringe(edge, obstacles):
    """Clear individual sedges in the combined gravel and planting mesh.

    The two half-blades of yibin_life._tuft have coincident, unwelded
    midribs. Follow shared positions so neither half survives on its own.
    """
    mesh = edge.data
    slots = {i for i,m in enumerate(mesh.materials)
             if m.name in BLADES or m.name in BLADES.values()}
    xyz = {}
    neighbours = {}
    faces = []
    for tri in mesh.loop_triangles:
        if tri.material_index not in slots:
            continue
        face = tuple(tri.vertices)
        for i in face:
            if i not in xyz:
                xyz[i] = tuple(edge.matrix_world @ mesh.vertices[i].co)
        faces.append(face)
        for i in face:
            neighbours.setdefault(xyz[i],set()).update(face)
    if not faces:
        return
    indices = {i:j for j,i in enumerate(xyz)}
    hull = BVHTree.FromPolygons(list(xyz.values()),[tuple(indices[i] for i in f) for f in faces],
                                all_triangles=True)
    todo = {faces[i][0] for solid in obstacles for i,_ in hull.overlap(solid)
            if activity_bank(*xyz[faces[i][0]][:2])}
    if not todo:
        return
    remove = set()
    while todo:
        i = todo.pop()
        remove.add(i)
        todo.update(neighbours[xyz[i]]-remove)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in remove], context='VERTS')
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()


def seat(scene):
    """Apply only to detailed linked meshes, preserving every object transform.

    The Web exporter has its own smaller plant stock. Here a leaf, its petiole
    and its wrapped base share one ID. A flower stalk and all of its florets
    also have a single ID, so a collision cannot leave petals suspended in air.
    """
    # Test down to the roots. A blade whose base penetrates submerged rock
    # can still appear to grow out of a bare boulder above the waterline.
    obstacles = [tree for tree in (_riprap(scene, ROOT-.01), _masonry(scene)) if tree]
    checked = trimmed = shoots = 0
    cache = {}
    originals = {}
    reeds = {}
    if obstacles:
        edge = scene.objects.get('校园生活 · 岸石与水草')
        if edge:
            _fringe(edge, obstacles)
        for obj in scene.objects:
            if obj.type != 'MESH' or not obj.name.startswith(('rushes · ', 'lanceleaf · ', 'reed · ')):
                continue
            if not activity_bank(*obj.location.xy):
                continue
            source = obj.data
            if obj.name.startswith('reed · ') and SHOOT not in source.attributes:
                if source not in reeds:
                    reeds[source] = reed_stock(source)
                obj.data = source = reeds[source]
            if SHOOT not in source.attributes:
                continue
            checked += 1
            if source not in originals:
                ids = np.empty(len(source.vertices), np.int32)
                source.attributes[SHOOT].data.foreach_get('value', ids)
                triangles = [tuple(f.vertices) for f in source.loop_triangles]
                originals[source] = [v.co.copy() for v in source.vertices], triangles, ids
            vertices, triangles, ids = originals[source]
            transform = obj.matrix_world
            hull = BVHTree.FromPolygons([transform@v for v in vertices], triangles, all_triangles=True)
            blocked = frozenset(int(ids[triangles[i][0]]) for solid in obstacles
                                for i,_ in hull.overlap(solid))
            if not blocked:
                continue
            key = source, blocked
            if key not in cache:
                cache[key] = _trim(source, blocked)
            obj.data = cache[key]
            shoots += len(blocked)
            trimmed += 1

    # The retaining wall also uses sandstone. Replace only the rock slots.
    for name in ('博翠湖 · 岸石', '校园生活 · 岸石与水草'):
        obj = scene.objects.get(name)
        if obj:
            for slot in obj.material_slots:
                if slot.name in ('sandstone','life_wet','life_lichen','life_river'):
                    slot.material = _mineral(slot.material)
    return dict(checked=checked, trimmed=trimmed, removed_shoots=shoots, variants=len(cache))
