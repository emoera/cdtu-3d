"""Check Y56 linked seat materials in a disposable 100 × 150 Cycles chart.

Run in a fresh Blender process or with bpy. No lecture hall render required.
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yibin_lecture_study import assemble, hall, Kit
from lookdev import Graph


def probe(material):
    """Output angle, scale and Object Info random as linear RGB."""
    g = Graph(material.node_tree)
    nodes = list(g.tree.nodes)
    out, = (n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    info, = (n for n in nodes if n.type == 'OBJECT_INFO')
    turn, = (n for n in nodes if n.type == 'VECTOR_ROTATE')
    transform, = (link.to_node for link in turn.outputs[0].links)
    assert transform.operation == 'SCALE'
    pack = g.node('CombineXYZ', 0, 0)
    g.set(pack.inputs[0], turn.inputs['Angle'].links[0].from_socket)
    g.set(pack.inputs[1], transform.inputs['Scale'].links[0].from_socket)
    g.set(pack.inputs[2], info.outputs['Random'])
    emit = g.node('Emission', 0, 0)
    g.set(emit.inputs['Color'], pack.outputs[0])
    g.set(out.inputs['Surface'], emit.outputs[0])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    room = assemble(bpy.context.scene)
    seats = sorted(o.name for o in room.all_objects if hall.tags.INDEX in o)
    assert len(seats) == 200

    # Preserve the object names used by Cycles. All swatches share one mesh
    # with three strips, one for each of the actual materials under test.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    hall.finishes(Kit())
    mesh = bpy.data.meshes.new('Y56 swatch')
    mesh.from_pydata([(x, k, 0) for k in range(4) for x in (0, 1)], [],
                     [(i, i+1, i+3, i+2) for i in (0, 2, 4)])
    for j, key in enumerate((hall.RED, hall.BEECH, hall.EDGE)):
        material = bpy.data.materials[key]
        mesh.materials.append(material)
        mesh.polygons[j].material_index = j
        probe(material)
    for j, name in enumerate(seats):
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.location = (j % 20, 3*(j//20), 0)
    camera = bpy.data.objects.new('chart', bpy.data.cameras.new('chart'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = (10, 15, 10)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 30
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 100, 150, 100
    r.threads_mode, r.threads = 'FIXED', 1
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '32'
    scene.cycles.samples = 1
    scene.cycles.max_bounces = 0
    scene.cycles.use_denoising = False
    with TemporaryDirectory() as folder:
        r.filepath = str(Path(folder)/'chart.exr')
        bpy.ops.render.render(write_still=True)
        chart = np.array(bpy.data.images.load(r.filepath).pixels).reshape(150, 100, 4)
    # Use only the centre pixel of each 5 × 5 patch, away from the borders.
    pile, face, lip = (chart[2+i*5::15, 2::5, :3].reshape(200, 3) for i in range(3))
    for sample in (pile, face):
        assert len(np.unique(sample[:, :2], axis=0)) == len(seats)
        assert sample[:, 0].min() < 0. < sample[:, 0].max()
        assert 0. < sample[:, 1].min() < 1. < sample[:, 1].max()
    assert np.array_equal(face, lip)
    assert np.array_equal(pile[:, 2], face[:, 2])
    assert not np.array_equal(pile[:, :2], face[:, :2])
    print('Y56 · 200 distinct pile and veneer settings · matched wood face and edge')


if __name__ == '__main__':
    main()
