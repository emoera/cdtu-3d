"""Library entrance print and light boxes. Shared layout for tools/library_signs.py."""
from pathlib import Path

# Pixel rectangles measured from the top left. The gutter around each panel
# also carries its background colour to avoid edge bleed under minification.
SIZE = (1152, 1024)
DIRECTORY = (16, 16, 544, 605)
SCREEN = (16, 657, 432, 326)
STACKS = (584, 16, 264, 406)
SERVICES = (872, 16, 264, 406)
READING = (584, 446, 264, 406)
LOANS = (872, 446, 264, 406)
ARROWS = {direction: (475+224*i, 890, 208, 92)
          for i, direction in enumerate((-1, 0, 1))}


def _material(b, lit):
    import bpy

    from lookdev import Graph

    key = 'yb_library_display' if lit else 'yb_library_directory'
    mat = b.define(key, '#72c5ba' if lit else '#deddd6', .24 if lit else .55)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if not bsdf.inputs['Base Color'].is_linked:
        path = Path(__file__).resolve().parents[1]/'assets/stationery/library_signs.png'
        g = Graph(mat.node_tree)
        art = g.node('TexImage', -630, 280, '图书馆 · 入口导览与借还终端')
        art.image = bpy.data.images.load(str(path), check_existing=True)
        g.set(bsdf.inputs['Base Color'], art.outputs[0])
        if lit:
            g.set(bsdf.inputs['Emission Color'], art.outputs[0])
            g.set(bsdf.inputs['Emission Strength'], .43)
    return key


def panel(f, x, y, z, width, height, rect, lit=False):
    """Place the printed surface just in front of the backing, facing local −Y."""
    left, top, w, h = rect
    corners = ((0, 0), (1, 0), (1, 1), (0, 1))
    f.b.print_uv[len(f.b.f)] = [((left+u*w)/SIZE[0], 1-(top+(1-v)*h)/SIZE[1])
                                for u, v in corners]
    f.b.face([f.pt(x+(u-.5)*width, y-.001, z+(v-.5)*height) for u, v in corners],
             _material(f.b, lit))


def lightbox(f, x, recess, base, entry):
    # Sit on the silver lintel, proud of the central glazing bar.
    z = base+2.944
    f.box(x, recess-.209, z, .546, .074, .276, 'yb_frame')
    direction = (entry > x) - (entry < x)
    panel(f, x, recess-.246, z, .494, .217, ARROWS[direction], lit=True)
