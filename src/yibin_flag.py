"""A single connected sheet with the colour boundaries cut into the weave."""
from campuskit import Kit
from math import atan2, cos, pi, radians, sin

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def _pattern(level):
    # Use the 30 x 20 construction grid. Each small star points at the
    # centre of the larger one. The constrained triangulation keeps a shared
    # seam as the cloth twists, including on the reverse of the flag.
    scale = (4, 3, 1)[level]
    vertices = [Vector((i/scale,j/scale)) for i in range(30*scale+1)
                for j in range(20*scale+1)]
    stars = []
    for x,y,r in ((5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)):
        points = []
        angle = atan2(5-x, y-5) if r==1 else 0.
        for i in range(10):
            a = angle+pi*i/5
            radius = r*(sin(radians(18))/sin(radians(54)) if i%2 else 1.)
            points.append(len(vertices))
            vertices.append(Vector((x+radius*sin(a),y-radius*cos(a))))
        stars.append(points)
    pts, _, faces, _, _, groups = delaunay_2d_cdt(vertices, [], stars, 0, .00005)
    return pts, faces, groups


def cloth(kit, position):
    for name, colour in (('carmine', '#c21820'), ('yb_printed_yellow', '#ffda36')):
        mat = kit.define(name, colour, .67)
        mat['soft_fabric'] = True
        if kit.lod == 2 or not getattr(mat,'node_tree',None):
            continue
        nt=mat.node_tree
        p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Sheen Weight'].default_value=.17
        p.inputs['Sheen Roughness'].default_value=.56
        p.inputs['Specular IOR Level'].default_value=.28
        # Fibres scatter some incident sunlight to the opposite face.
        through=nt.nodes.new('ShaderNodeBsdfTranslucent')
        through.location=(-98,-642)
        through.inputs['Color'].default_value=mat.diffuse_color
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.location=(208,-60)
        mix.inputs[0].default_value=.19
        nt.links.new(p.outputs[0],mix.inputs[1])
        nt.links.new(through.outputs[0],mix.inputs[2])
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        out.location=(442,-20)
        nt.links.new(mix.outputs[0],out.inputs['Surface'])
    pts, faces, groups = _pattern(kit.lod)
    vertices=[position(x/30, y/20) for x,y in pts]
    # The image ordinate points down, opposite the mesh's Z coordinate.
    kit.mesh(vertices, [tuple(reversed(face)) for face in faces], 'carmine')
    kit.slots['yb_printed_yellow']=1
    kit.indices[:]=[int(bool(ids)) for ids in groups]
    return kit.flush()


def build(plan,col,level):
    b=Kit('升旗台 · 旗面',col,lod=level)

    def flagpt(t,q):
        return (.1+t*2.88,-46+sin(10*t+1.1*q)*(.075+.18*t),18.55-q*1.92-.35*t*t+.064*sin(12*t)*t)
    o=cloth(b,flagpt);o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    if level!=2:
        o.shape_key_add(name='Basis')
        key=o.shape_key_add(name='微风')
        for p in key.data:
            t=p.co.x/3
            p.co.y+=.27*t*sin(t*11+p.co.z*.45)
            p.co.z+=.14*t*cos(t*9)
        key.driver_add('value').driver.expression='0.5+0.45*sin(frame*0.115)'
    return o
