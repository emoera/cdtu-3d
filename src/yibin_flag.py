"""A single connected sheet with the colour boundaries cut into the weave."""
from math import atan2, cos, pi, radians, sin, tau

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from campuskit import Kit


_WIDTH, _HEIGHT = 2.88, 1.92  # metres of cloth before draping


def _satin(kit, name, colour, rough):
    """Object-space polishing avoids the old repeated planar-UV seam."""
    mat = kit.define(name, colour, rough, .86)
    mat["soft_fabric"] = True  # kit flag for interpolated vertex normals
    shader = mat.node_tree.nodes.get("Principled BSDF")
    if kit.lod < 2 and not shader.inputs["Roughness"].is_linked:
        from lookdev import Graph
        g = Graph(mat.node_tree)
        pos = g.node("TexCoord", -1600, 40, "局部米制坐标").outputs["Object"]
        pull = g.vec("MULTIPLY", pos, (8., 8., .47), -1330, 94)
        grain = g.noise(pull, 6.1, 2.6, -1080, 60, "轴向拉丝")
        age = g.noise(pos, 1.86, 3.3, -1050, 411, "氧化色差")
        tint = g.remap(age, .24, .78, .92, 1.045, -785, 514)
        g.set(shader.inputs["Base Color"], g.mix(tuple(mat.diffuse_color), tint, 1., -490, 482, "MULTIPLY"))
        g.set(shader.inputs["Roughness"], g.remap(grain, .24, .76, rough-.046, rough+.066, -610, 166))
        g.set(shader.inputs["Normal"], g.bump(grain, .08, .000086, -527, -188, "细磨痕"))
    return name


def mast(kit):
    """Retain the observed taper and assumed height. Collar details are inferred."""
    count = (64, 40, 16)[kit.lod]
    ring = [(cos(i*tau/count), sin(i*tau/count)) for i in range(count)]

    def turn(profile, mat):
        vertices = [(r*u, -46+r*v, z) for r, z in profile for u, v in ring]
        quads = []
        for k in range(0, len(vertices)-count, count):
            for i in range(count):
                a, b = k+i, k+(i+1)%count
                quads.append((a, b, b+count, a+count))
        quads += [tuple(reversed(range(count))), tuple(range(len(vertices)-count, len(vertices)))]
        kit.mesh(vertices, quads, mat)

    shell = _satin(kit, "yb_mast_shell", "#b7babc", .264)
    skirt = _satin(kit, "yb_mast_collar", "#919798", .329)
    turn([(.125, .60), (.12494, .62), (.06807, 18.58), (.068, 18.60)], shell)
    if kit.lod < 2:
        # Four terrace tops end at z=.558. Keep the shoe seated in the stone.
        turn([(.267,.548),(.267,.579),(.264,.586),(.256,.590),(.231,.590)], skirt)
        turn([(.249,.587),(.249,.603),(.246,.608),(.237,.614),(.157,1.339),
              (.155,1.348),(.148,1.355),(.133,1.357)], skirt)
        turn([(.139,1.351),(.139,1.37),(.135,1.375),(.121,1.377)], shell)
    else:
        turn([(.267,.548),(.16,1.375)], skirt)
    kit.sphere((0,-46,18.69),.12,"gold", 24 if kit.lod < 2 else 12, 12 if kit.lod < 2 else 6)
    kit.rod((.13,-46,.85),(.08,-46,18.54),.009,shell)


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
            points.append(Vector((x+radius*sin(a),y-radius*cos(a))))
        # Subdivide along each straight edge at the weave spacing. A single
        # chord on the large star would bridge up to 21 cm of folded cloth.
        seam=[]
        for v,w in zip(points,points[1:]+points[:1]):
            n=round((w-v).length*scale)
            for j in range(n):
                seam.append(len(vertices))
                vertices.append(v.lerp(w,j/n))
        stars.append(seam)
    pts, _, faces, _, _, groups = delaunay_2d_cdt(vertices, [], stars, 0, .00005)
    return pts, faces, groups


def _cloth(kit, vertices, faces, groups):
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
    # The image ordinate points down, opposite the mesh's Z coordinate.
    kit.mesh(vertices, [tuple(reversed(face)) for face in faces], 'carmine')
    kit.slots['yb_printed_yellow']=1
    kit.indices[:]=[int(bool(ids)) for ids in groups]
    return kit.flush()


def _bend(arc, turn, angle):
    """Bend radial strips, preserving the arc length between them.

    The direction of each strip traces a unit-speed curve on a unit sphere.
    turn steers that curve out of the starting plane. Integrate both angles
    together so folding into depth also takes up width in the cloth.
    """
    def integrate(rate):
        return np.r_[0., np.cumsum((rate[1:]+rate[:-1]) * (.5*arc[1]))]

    tilt=integrate(np.sin(turn))
    sweep=integrate(np.cos(turn)/np.cos(tilt))
    return np.interp(angle,arc,tilt), np.interp(angle,arc,sweep)


def _pose(x, h, t, *, animated=True):
    """Kinematic drape in material coordinates, t in radians per wind cycle."""
    # Gravity gathers the slack below the top attachment into unequal folds.
    # The first radial strip is the stationary hoist. The last lies back in
    # its starting plane and carries the wind-loaded part of the sheet.
    a=np.linspace(0,1,513)
    # A crosswind tugs the broad folds taut, then lets the slack settle.
    # The fold depth starts to change a little before the gathered region
    # opens. These are estimated gusts, not measured wind at the mast.
    crosswind=3*t-pi/2
    gather=.69+.084*sin(crosswind)+.024*sin(2*t-.3)
    depth=1.31+.19*sin(crosswind+.16)+.038*sin(2*t)
    turn=depth*np.sin(tau*(2*a+.08*np.sin(tau*a)))
    tilt,sweep=_bend(a*gather,turn,np.arctan2(x,h))

    # A more distant centre gives the travelling crests a much broader fan.
    # Measure distance from the last hanging fold, then propagate a gust and
    # two shorter waves along the fabric. Wind speed varies over the cycle.
    across=x*cos(gather)-h*sin(gather)
    along=x*sin(gather)+h*cos(gather)
    span=3.5+.58*sin(2*t+.35)
    radius=np.hypot(across,along+span)
    angle=np.arctan2(across,along+span)
    arc=np.linspace(0,.81,513)
    b=span*arc
    phase=6*t+.68*sin(2*t)
    wave=.74*np.sin(6.4*b-phase+.23*np.sin(3*b+t))
    wave+=.29*np.sin(15.4*b-9*t+.3)
    wave+=.191*np.sin(31*b-13*t+.57*np.sin(5*b+2*t))
    wind=(.11+.22*sin(3*t+.3)+(.47+.55*b)*wave)*(1.-np.exp(-6*b))
    curl,bearing=_bend(arc,wind,angle)

    # Small crosswise ripples grow towards the free edges. Perturb along
    # the local normal so these millimetres follow the larger rolling folds.
    fly=x/_WIDTH
    hem=(h/_HEIGHT)**5 + (1.-h/_HEIGHT)**5
    crest=5.4*h+3*x-4*t
    flutter=(.002+.003*fly+.005*hem)*np.sin(20*x+6*h-13*t+1.1*np.sin(crest))
    flutter+=.006*fly**3*np.sin(17*h+11*x-10*t+.65*np.sin(4*x))
    flutter+=.013*fly**2*np.sin(6*h+8*x-7*t+.65*np.sin(5*h+4*x-4*t))
    if animated:
        # Tension damps transverse flutter in the loaded interior. Let it
        # arrive in bursts at the hems and fly so the crossing waves do
        # not emboss a regular diamond pattern across the whole sheet.
        flutter*=(.055+.38*hem+.46*fly**6)*(.72+.28*np.sin(crest))
    twist=flutter*(1.-np.exp(-3*np.maximum(0,across)))**2/radius
    tangent=np.interp(angle,arc,wind)
    bearing-=twist*np.sin(tangent)/np.cos(curl)
    curl+=twist*np.cos(tangent)

    # The two fans meet along across=0 with a common position and tangent.
    u=radius*np.cos(curl)*np.sin(bearing)
    v=radius*np.sin(curl)
    length=np.where(across>0.,radius*np.cos(curl)*np.cos(bearing)-span,np.hypot(x,h))
    dx=length*np.cos(tilt)*np.sin(sweep)+u*np.cos(sweep)
    dy=length*np.sin(tilt)+v
    dz=length*np.cos(tilt)*np.cos(sweep)-u*np.sin(sweep)
    # Directional drift and a shorter gust ride on the same crosswind.
    # Turning about the pinned edge leaves every point of the hoist fixed.
    yaw=-.21+.21*sin(2*t+pi/4)+.22*sin(crosswind)-.09*sin(5*t)
    return np.column_stack((.1+dx*cos(yaw)-dy*sin(yaw),
                            -46+dy*cos(yaw)+dx*sin(yaw),18.55-dz)).astype('f')


def build(plan,col,level):
    b=Kit('升旗台 · 旗面',col,lod=level)
    pts,faces,groups=_pattern(level)
    x,h=np.asarray(pts).T*(_WIDTH/30)
    count,step=64,3
    obj=_cloth(b,_pose(x,h,-tau/count,animated=(level!=2)),faces,groups)
    obj.location=(*plan['origin'],0)
    obj.rotation_euler.z=radians(plan['yaw'])
    obj['yb_draped']=True  # yibin_landscape must not drape this sheet twice.
    if level!=2:
        # Absolute Blender keys are spaced 10 evaluation units apart. Pad
        # the eight-second loop by one pose at both ends for equal position
        # and velocity across the wrap, including motion-blur subframes.
        basis=obj.shape_key_add(name='Basis')
        keys=obj.data.shape_keys
        keys.use_relative=False
        basis.interpolation='KEY_CATMULL_ROM'
        for k in range(count+2):
            key=obj.shape_key_add(name='风纹 %d'%k,from_mix=False)
            key.data.foreach_set('co',_pose(x,h,k*tau/count).ravel())
            key.interpolation='KEY_CATMULL_ROM'
        driver=keys.driver_add('eval_time').driver
        driver.expression=f'10+10*(frame/{step}-{count}*floor(frame/{count*step}))'
    return obj
