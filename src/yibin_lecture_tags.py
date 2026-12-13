"""Seat labels in Y56. Model-only indices on linked chairs, never room data."""
from pathlib import Path

import bpy

from lookdev import Graph

TAG = 'Y56 · 座牌 · 模型排号'
INDEX = 'Y56_model_index'
ATLAS = Path(__file__).resolve().parents[1]/'assets/stationery/lecture-index.png'


def identify(obj, row, block, seat):
    """Keep one-based position codes on objects, not on the linked meshes."""
    col = {'左': 0, '中': 3, '右': 14}[block] + seat
    obj[INDEX] = row*17 + col + 1
    obj.id_properties_ui(INDEX).update(
        description='模型内排位，左至右每排预留 17 个位置，非现场座号', min=1, max=221)


def finish(metal):
    if bpy.data.materials.get(TAG):
        return
    mat = metal.copy()
    mat.name = TAG
    mat['note'] = '可编辑示意标记。图像不足以读出实际座号。'
    g = Graph(mat.node_tree)
    p = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    ink = g.node('Attribute', -1960, -772, '座位对象 · 示意序号')
    ink.attribute_type = 'OBJECT'
    ink.attribute_name = INDEX
    index = g.op('SUBTRACT', ink.outputs['Fac'], 1., -1750, -810)
    col = g.op('MODULO', index, 17., -1530, -670)
    row = g.op('DIVIDE', index, 17., -1530, -890)
    offset = g.node('CombineXYZ', -1120, -812, '列与排')
    g.set(offset.inputs['X'], col)
    g.set(offset.inputs['Y'], g.op('FLOOR', row, 0., -1330, -900))
    uv = g.node('TexCoord', -1100, -1090).outputs['UV']
    local = g.vec('ADD', offset.outputs[0], uv, -910, -802)
    atlas = g.vec('MULTIPLY', local, (1/17., 1/13., 0.), -705, -824)
    text = g.node('TexImage', -486, -872, '排位为模型编号')
    text.image = bpy.data.images.load(str(ATLAS), check_existing=True)
    text.image.colorspace_settings.name = 'Non-Color'
    if not text.image.packed_file:
        text.image.pack()
    text.extension = 'CLIP'
    g.set(text.inputs['Vector'], atlas)
    mark = text.outputs['Color']
    old = p.inputs['Base Color'].links[0].from_socket
    colour = g.mix(old, (.032, .022, .013, 1.), mark, -155, -596, label='黑色印字')
    g.set(p.inputs['Base Color'], colour)
    g.set(p.inputs['Metallic'], g.op('SUBTRACT', p.inputs['Metallic'].default_value,
                                    g.op('MULTIPLY', mark, .65, -115, -910), 92, -810))


def stamp(b, face, ring):
    """Map the rounded front of the plate independently of each screw head."""
    b.indices[face] = b.slots.setdefault(TAG, len(b.slots))
    b.print_uv[face] = [(x/.057+.5, z/.020+.5) for x, z in ring]
