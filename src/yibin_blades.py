"""Thin emergent leaves, with separate geometry for the stem and lamina.

Morphology references are NC State Extension, Pontederia cordata and Thalia
dealbata. Species are proxies only. Lengths in metres. No camera dependency.
"""
from math import cos, pi, sin, tau
from mathutils import Vector

UP = Vector((0.,0.,1.))
SHOOT = 'Botany.Shoot'


def tag_shoots(mesh, ends):
    """Keep each stalk and its attached leaves or florets together at planting."""
    from itertools import pairwise

    ids = mesh.attributes.new(SHOOT, 'INT', 'POINT')
    ids.data.foreach_set('value', [i for i,(a,b) in enumerate(pairwise([0]+ends))
                                   for _ in range(b-a)])


def reed_stock(source):
    """Recurve the linked L1 reeds, preserving root, bend height, tip and hue.

    botany.grass emits one quad and one triangle per L1 reed. Rebuild this
    stock only for the detailed lake edge, retaining the lighter distant mesh.
    """
    import bpy
    from campuskit import planar_uv

    if len(source.vertices)*2 != len(source.polygons)*5:
        return source
    points, faces, slots, ends = [], [], [], []
    for i in range(0,len(source.vertices),5):
        left,right,a,b,tip = (source.vertices[i+j].co for j in range(5))
        root = (left+right)*.5
        arch = ((a+b)*.5-root.lerp(tip,.46)).z
        side = (b-a)*.38
        slot = source.polygons[2*(i//5)].material_index
        for j in range(6):
            t = j/6
            mid = root.lerp(tip,t*(.42+.58*t))
            mid.z = root.z+(tip.z-root.z)*t+4*arch*t*(1.-t)
            width = side*(.63*(1.-t)+.69*sin(pi*t))
            k = len(points)
            points.extend((mid-width,mid+width))
            if j:
                faces.append((k-2,k-1,k+1,k))
        points.append(tip)
        faces.append((k,k+1,k+2))
        slots.extend([slot]*6)
        ends.append(len(points))
    mesh = bpy.data.meshes.new(source.name+'.Shore')
    mesh.from_pydata(points,[],faces)
    for material in source.materials:
        mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index',slots)
    mesh.shade_smooth()
    planar_uv(mesh)
    tag_shoots(mesh,ends)
    mesh.update()
    return mesh


def venation(tree, bsdf, dye):
    """Blade coordinates follow the keel. The lateral veins fan toward the tip."""
    from lookdev import Graph

    g = Graph(tree)
    dye.location = (-1040, 400)
    uv = g.node('TexCoord', -2290, -105, '叶缘至中脉').outputs['UV']
    xy = g.node('SeparateXYZ', -2090, 0)
    g.set(xy.inputs[0], uv)
    distance = g.op('ABSOLUTE', xy.outputs['X'], 0., -1880, 10)
    keel = g.remap(distance, .013, .092, 1., 0., -1170, 68, '中央主脉')
    # A few broad bundles survive foreshortening. Finer fibres modulate
    # the surface relief and wax without competing with the midrib.
    spread = g.remap(xy.outputs['Y'], 0., 1., .93, 1.23, -1870, -182)
    spread.node.interpolation_type = 'SMOOTHSTEP'
    phase = g.op('MULTIPLY', distance, spread, -1650, -82)
    phase = g.op('MULTIPLY', phase, 3.6*tau, -1435, -82)
    rib = g.op('COSINE', phase, 0., -1235, -175)
    side = g.remap(rib, .49, .98, 0., .29, -1020, -196, '弧形侧脉')
    grain = g.vec('MULTIPLY', uv, (32., 4., 0.), -1680, -515)
    fibre = g.noise(grain, 1., 2., -1460, -508, '纵向纤维')
    wax = g.remap(fibre, .25, .72, .28, .52, -1140, -540)
    g.set(bsdf.inputs['Roughness'], wax)
    relief = g.op('ADD', side, keel, -795, -22)
    bump = g.mix(relief, fibre, .26, -585, -151)
    g.set(bsdf.inputs['Normal'], g.bump(bump, .57, .00085, -284, -85, '叶脉起伏'))
    factor = g.remap(bump, .10, .98, .85, 1.76, -554, 250)
    return g.mix(dye.outputs['Color'], factor, .92, -288, 320, 'MULTIPLY', '薄叶蜡层')


def rosette_leaf(b, start, heading, side, drift, height, reach, bend,
                 half_width, roll, tint, pigment, mat, age, lance, rng):
    # An adult pickerelweed leaf grows on the end of a round petiole.
    # Delineate the blade from the stalk instead of tapering a single spear.
    width = min(.114 if lance else .058, half_width * (.97 if lance else .75))
    length = min(height*.69, rng.uniform(2.9,4.6)*width*(1.35 if lance else 1.62))
    length = max(min(.155,.56*height),length)
    fraction = 1.-length/height
    # The blade continues the petiole tangentially, then arches out and down.
    def point(t):
        x=drift*t+heading*reach*(.36*t+.64*t*t)
        return start+x+UP*height*(t-bend*t**4)
    def slope(t, droop=0.):
        return drift+heading*reach*(.36+1.28*t)+UP*(height*(1-4*bend*t**3)-droop)

    radius=rng.uniform(.0041,.007)
    segments=6
    verts=[]
    faces=[]
    stalk=(0.,fraction*.19,fraction*.43,fraction*.66,fraction*.85,fraction+.009/height)
    for i,t in enumerate(stalk):
        fwd=slope(t).normalized()
        normal=fwd.cross(side).normalized()
        axis=normal.cross(fwd)
        # A pale, wrapped basal sheath narrows rapidly into the petiole.
        scale=radius*(1.03-.20*t+1.38*(1.-t/fraction)**6)
        if i==len(stalk)-1:
            # Tuck the capped end of the petiole into the raised midrib.
            scale*=.19
        centre=point(t)
        for j in range(segments):
            angle=2*pi*j/segments
            p=centre+(axis*cos(angle)+normal*sin(angle))*scale
            verts.append(p)
            sheath=(.23,.126,.046) if age>.65 else (.20,.27,.09)
            mix=.72*(1.-t/fraction)**4
            pigment.extend([*(x*(.82+.36*t)*(1-mix)+mix*s for x,s in zip(tint,sheath)),1.])
            if i:
                back=(i-1)*segments
                left=back+j
                right=back+(j+1)%segments
                faces.append((left,right,right+segments,left+segments))
    faces.append(tuple(range(segments-1,-1,-1)))
    faces.append(tuple(range(len(verts)-segments,len(verts))))
    for j,face in enumerate(faces):
        b.print_uv[len(b.f)+j]=[(.46,-1.)]*len(face)
    b.mesh(verts,faces,mat)
    # A basal sinus, broad shoulders and a fine central vein remain resolved
    # even in profile. The awn and both edges have independent curvature.
    phase=rng.uniform(0.,6.28)
    camber=rng.uniform(.14,.41)
    asym=rng.uniform(-.13,.14)
    curl=rng.uniform(.065,.23)
    dip=age*length*rng.uniform(.06,.24)
    rows=17 if not b.lod else 15
    spans=(-1.,-.78,-.45,-.095,0.,.095,.45,.78,1.)
    # Some newly unfurled blades are still rolled. Old edges bleach and curl.
    tube=(1.-age)**5*rng.uniform(.38,1.22)
    weathered=max(0.,(age-.66)/.34)
    twist=rng.uniform(-.51,.51)
    verts=[]
    faces=[]
    uv=[]
    phase2=phase+1.8
    size=len(spans)
    # Let the shorter pickerelweed blades flex in either direction. The
    # wider Thalia blades keep a convex arch so the margins cannot fold back.
    # The added bend and its slope vanish at both ends of the blade.
    arch=.16+.27*camber if lance else .09-.25*cos(phase)
    bow=slope((1.+fraction)*.5).cross(side).normalized()*arch
    bow=(bow+side*(.21*sin(phase)))*width
    for k in range(rows):
        s=.5-.5*cos(pi*k/rows)
        t=fraction+(1.-fraction)*s
        # Follow the sagging tip with the entire section, keeping the two
        # margins perpendicular to the midrib even on an old, drooping leaf.
        direction=slope(t,3*dip*s*s/(1.-fraction))
        fwd=direction.normalized()
        z=fwd.cross(side).normalized()
        a=z.cross(fwd)
        phi=roll*(.46+.54*s)+.21*sin(phase+s*4.)+twist*s*s
        across=a*cos(phi)+z*sin(phi)
        normal=z*cos(phi)-a*sin(phi)
        c=point(t)-UP*dip*s**3+across*(width*.09*s*sin(phase2+s*3.6))
        c+=bow*sin(pi*s)**2
        axis=(direction*(1.-fraction)+bow*(pi*sin(tau*s))).normalized()
        turn=fwd.rotation_difference(axis)
        transverse=turn@across
        normal=turn@normal
        # Roll the two halves on circular arcs, opening towards the apex.
        # A more tightly rolled leaf keeps its surface area as it narrows.
        arc=2*camber*(1.29-.72*s)+1.74*tube*(1.-.63*s)
        w=width*(.058*(1-s)+sin(pi*s)**(.87 if lance else .63)*(1.38-.81*s))
        for j,q in enumerate(spans):
            u=abs(q)
            ripple=(.081*sin(phase+9*s+q*1.84)+.024*sin(phase2+15*s))*u*u
            up=(1.-cos(arc*q))/arc+.019*(1-min(1.,u*10)) + ripple - curl*s*s*u**3
            delta=.13 if lance else .35
            neck=(1.-s)**7*u*width*delta
            # Both shoulders lie below the petiole junction, not the midrib.
            shift=transverse*w*(sin(arc*q)/arc)*(1.+asym*q+.057*sin(7*s+q+phase))
            verts.append(c+shift+normal*(up*w)-axis*neck)
            uv.append((q,s))
            light=(.95+.17*s-.08*q)*(1.+.093*sin(5*s+phase))
            bleach=weathered*max(s**11, u**8*(.43+.41*sin(16*s+phase+q)))
            # The pale tissue flanking the central bundle tapers with the
            # blade. Interpolate this wider tint separately from its raised rib.
            vein=(1.-u)**8*(1.-.53*s)
            pigment.extend([*((x+v*vein)*light*(1.-bleach)+y*bleach
                              for x,v,y in zip(tint,(.066,.080,.017),(.38,.23,.077))),1.])
            if j and k:
                idx=k*size+j
                faces.append((idx-size-1,idx-size,idx,idx-1))
    apex=point(1.)-UP*dip+across*(width*.09*sin(phase2+3.6))
    tip=len(verts)
    verts.append(apex)
    uv.append((0.,1.))
    pigment.extend([*(x*1.20 for x in tint),1.])
    faces.extend((i,i+1,tip) for i in range(tip-size,tip-1))
    for j,face in enumerate(faces):
        b.print_uv[len(b.f)+j]=[uv[i] for i in face]
    b.mesh(verts,faces,mat)


def inflorescence(b, rng, root, height, stem, violet, lance):
    """Bent flowering shoot with a violet raceme or a spent Thalia panicle."""
    az = rng.uniform(0.,tau)
    direction = Vector((cos(az),sin(az),0.))
    dry = b.define('Botany.Spike.Dry','#a0916d',.79)
    hue = dry if lance else stem
    reach = rng.uniform(.064,.24)
    # In the lake photograph ann-8 only a short stretch of the violet
    # spikes clears the foliage. Keep the tall, spent panicles of Y03/024.
    if not lance:
        height *= .85
    prev = root
    for t in (.18,.36,.54,.72,.87,1.):
        node = root + UP*height*t + direction*reach*(.16*t+1.34*t*t-.5*t**3)
        b.rod(prev,node,.008-.002*t,hue,n=6,r2=.007-.002*t)
        prev = node
    top = prev
    shaft = (UP+direction*rng.uniform(-.16,.37))*rng.uniform(.104,.191)
    if lance:
        # Y03/024 shows slender dry fruiting stalks among the broad leaves.
        b.rod(top,top+shaft,.003,dry,n=4,r2=.0015)
        for k in range(rng.randint(2,5)):
            a = az+2.4*k
            base = top+shaft*(.31+.13*k)
            tip = base + Vector((.032*cos(a),.032*sin(a),rng.uniform(.03,.07)))
            b.rod(base,tip,.0017,dry,n=4,r2=.0009)
            b.sphere(tip,(.004,.004,.008),dry,5,3)
        return

    shaft = shaft*.83 + direction*(.48*reach/height*shaft.z)
    b.rod(top,top+shaft,.006,violet[0],n=6,r2=.0025)
    gold = b.define('Botany.Spike.Nectar','#efcc73',.62)
    count = rng.randint(23,34)
    flowering = rng.uniform(.39,.86)
    for i in range(count):
        t = (i+.37)/count
        node = top+shaft*t
        angle = az+2.40*i+rng.uniform(-.18,.18)
        ray = Vector((cos(angle),sin(angle),0.))
        forward = (ray+UP*(.32+1.63*t*t)).normalized()
        side = UP.cross(ray)
        up = forward.cross(side)
        size = (.94-.47*t*t)*rng.uniform(.011,.016)
        mouth = node+forward*size*1.09
        if t>flowering:
            # Closed buds are tucked tight against the tip.
            b.rod(node,mouth,.0048,violet[2],n=5,r2=.0023)
            continue
        b.rod(node,mouth,.0031,violet[0],n=4,r2=.004)
        hue = violet[1 if rng.random()<.78 else 2]
        # Six fused tepals. A yellow guide sits on the larger upper lip.
        for k in range(6):
            a = k*tau/6
            spread = up*cos(a)+side*sin(a)
            width = (side*cos(a)-up*sin(a))*size*(.51 if k else .65)
            length = size*rng.uniform(.74,1.05)*(1.21 if not k else 1.)
            base = mouth-forward*.0035
            middle = base+forward*size*.57+spread*length*.46
            tip = base+forward*size*.69+spread*length
            b.mesh([base,middle-width,middle+forward*.0017,middle+width,tip],
                   [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],hue)
            if not k:
                p = middle+forward*.0021
                b.face([p-spread*.002,p-width*.34,p+spread*.0037,p+width*.34],gold)
