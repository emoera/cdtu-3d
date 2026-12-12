"""Site details built as physical 3D elements. All lengths in metres."""
from math import sin,cos,pi,tau,atan2,hypot,radians
from random import Random
from campuskit import material,Kit

def _group_planting(plan):
    """Vary the existing survey placements without losing path clearances.

    Swap the uniform shoreline hedge for patches of shrubs, grasses and breaks.
    Use local triangles already available in site.json so the same build runs
    in Blender on laptops without Shapely. The new anchors avoid paving,
    bridges, water and traffic. Existing tree pits and formal beds stay fixed.
    """
    from math import floor
    from collections import defaultdict
    from botany import TREES

    blocked = defaultdict(list)
    for surface in plan["surfaces"]:
        if surface["mat"] not in (
            "asphalt",
            "kerb",
            "stone",
            "paving",
            "water",
            "concrete",
            "sandstone",
        ):
            continue
        vertices = surface["v"]
        for tri in surface["f"]:
            a, b, c = [vertices[q] for q in tri]
            xx, yy = zip(a, b, c)
            for i in range(floor(min(xx) / 8), floor(max(xx) / 8) + 1):
                for j in range(floor(min(yy) / 8), floor(max(yy) / 8) + 1):
                    blocked[i, j].append((a, b, c))

    def paved(x, y):
        for a, b, c in blocked.get((floor(x / 8), floor(y / 8)), ()):
            s = [(x - u) * (w - v) - (y - v) * (t - u) for (u, v), (t, w) in ((a, b), (b, c), (c, a))]
            if min(s) >= 0 or max(s) <= 0:
                return True
        return False

    def clear(x, y, radius):
        if paved(x, y):
            return False
        for bridge in plan["bridges"]:
            for (u, v), (p, q) in zip(bridge, bridge[1:]):
                dx, dy = p - u, q - v
                t = max(0, min(1, ((x - u) * dx + (y - v) * dy) / max(0.001, dx * dx + dy * dy)))
                if hypot(x - u - dx * t, y - v - dy * t) < 4.66 + radius:
                    return False
        return not any(
            paved(x + dx * radius, y + dy * radius) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )

    rng = Random(23156)
    res = []
    for item in plan["props"]:
        k, x, y, z, a, s, l, v = item
        if z > 0.24:
            res.append(item)
            continue
        # Multi-scale gaps in bank vegetation. Seeds are identical for all
        # quality levels, so no clumps jump between the web and film editions.
        vigour = (
            0.43 * sin(0.141 * x + 0.182 * y)
            + 0.3 * cos(0.36 * y - 0.11 * x)
            + 0.24 * cos(0.56 * x + 0.31 * y)
        )
        if k == "shrub" and z < 0:
            if rng.random() > 0.47 + 0.54 * vigour:
                continue
            bearing = radians(a)
            for j in range(rng.choice((1, 2, 2, 3, 4))):
                bush = j == 0 or rng.random() < 0.53
                along = rng.choice((-1, 1)) * (0.36 + 0.31 * j) * rng.uniform(0.8, 1.24) if j else 0
                across = rng.uniform(-0.83, 0.83) if j else 0
                u = x + along * cos(bearing) - across * sin(bearing)
                w = y + along * sin(bearing) + across * cos(bearing)
                size = (
                    min(1.03, s * rng.uniform(0.62, 1.14) * (1.0 + 0.22 * vigour))
                    if bush
                    else rng.uniform(0.73, 1.85)
                )
                if j and not clear(u, w, 0.48 * size if bush else 0.24 * size):
                    continue
                res.append(
                    [
                        "shrub" if bush else "grass",
                        u,
                        w,
                        -0.04 if bush else -0.012,
                        rng.uniform(0, 360),
                        size,
                        l,
                        rng.randrange(2),
                    ]
                )
            continue
        if k == "reed":
            if rng.random() > (0.69 + 0.57 * vigour):
                continue
            s *= rng.uniform(0.73, 1.14) * (1 + 0.16 * vigour)
            a = rng.uniform(0, 360)
        elif k in TREES:
            # Keep supported stems in their existing wells. Distant groves
            # alternate between sheltered saplings and taller canopy trees.
            scale = 0.07 if z >= 0.03 else 0.23
            s *= rng.uniform(1.0 - scale, 1.0 + scale) * (1 + scale * 0.31 * vigour)
            a += rng.uniform(-74, 74)
            if k == "willow":
                s *= rng.uniform(0.82, 1.08)
            elif k == "sapling" and z == 0 and vigour < -0.56:
                k = "camphor"
                s *= 0.69
        elif k in ("hedge", "purplehedge", "goldbed"):
            # A formal clipped line with a slightly wandering edge. Adjacent
            # nursery trays are often reversed when set into a curved bed.
            a += rng.choice((0.0, 180.0)) + rng.uniform(-2.45, 2.45)
            s *= rng.uniform(0.953, 1.037)
        elif k == "shrub":
            s *= rng.uniform(0.78, 1.17)
            a += rng.uniform(-90.0, 90.0)
        res.append([k, x, y, z, a, s, l, v])
    return res


def surfaces(plan,col,level):
    plan["props"] = _group_planting(plan)
    for k,c in [('kerb','#bbb6ac'),('mountain','#425d39'),('sandstone','#a69b80'),('slate','#787d7e'),('roadpaint','#e1ded4'),('yellowline','#ebbb57')]:
        material(k,c,.86,0)
    for item in plan['surfaces']:
        b=Kit(item['label'],col,lod=level)
        z=item['z'];d=item['bottom']
        v=[(x,y,z) for x,y in item['v']]
        b.mesh(v,item['f'],item['mat'])
        for ring in item['rings']:
            for i,j in zip(ring,ring[1:]):
                x,y,_=v[i];xx,yy,_=v[j]
                if i!=j:b.face([(x,y,d),(xx,yy,d),v[j],v[i]],item['mat'])
        b.flush()
    b=Kit('交通标线与拼缝',col,lod=level)
    for x,y,w,h,a,m,z in plan['markings']:b.box((x,y,z),(w,h,.005),m,radians(a))
    b.flush()
    # Preserve the 30 m GLO-30 samples. Intermediate relief and tree positions
    # are inferred. The WorldCover grid and the terrain share their AEQD origin.
    import bpy
    import json
    import numpy as np
    from pathlib import Path

    grid = np.asarray(plan['relief']['z'], dtype='f')
    mask = np.asarray([[v=='1' for v in row] for row in plan['relief']['mask']])
    source = Path(__file__).resolve().parents[1]/'data/yibin/survey/landcover.json'
    cover = json.loads(source.read_text(encoding='utf8'))
    land = np.asarray([list(row) for row in cover['rows']])
    if land.shape != (601,601) or grid.shape != (201,201):
        raise ValueError("Pidu and Yibin surveys cannot be interchanged")
    res = 1 if level == 2 else 3
    n = (len(grid)-1)*res+1
    step = 30/res
    indices = np.arange(n)/res
    q = np.arange(len(grid))
    def upsample(src):
        first = np.array([np.interp(indices, q, row) for row in src])
        return np.array([np.interp(indices, q, row) for row in first.T]).T
    def blur(a):
        # Separable binomial kernel, no SciPy dependency inside Blender.
        for axis in (0,1):
            a = (.25*np.roll(a,1,axis) + .5*a + .25*np.roll(a,-1,axis))
        return a
    def sample(a,x,y):
        xx = np.clip((x+3000.)/step,0,n-1.001)
        yy = np.clip((y+3000.)/step,0,n-1.001)
        ix,iy = xx.astype('i'),yy.astype('i')
        sx,sy = xx-ix,yy-iy
        return (a[iy,ix]*(1-sx)+a[iy,ix+1]*sx)*(1-sy)+(a[iy+1,ix]*(1-sx)+a[iy+1,ix+1]*sx)*sy
    def terrain_object(label,vertices,faces,attributes):
        mesh = bpy.data.meshes.new(label)
        # Bulk writes keep memory bounded when the canopy exceeds 1M corners.
        vertices = np.ascontiguousarray(vertices,dtype='f').reshape(-1,3)
        faces = np.ascontiguousarray(faces,dtype='i').reshape(-1,3)
        mesh.vertices.add(len(vertices))
        mesh.vertices.foreach_set('co',vertices.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set('vertex_index',faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        mesh.materials.append(bpy.data.materials['mountain'])
        mesh.update(calc_edges=True)
        if level != 2:
            atlas = mesh.color_attributes.new(name='YB_cover',type='BYTE_COLOR',domain='POINT')
            atlas.data.foreach_set('color',np.ascontiguousarray(attributes,dtype='f').ravel())
        obj = bpy.data.objects.new(label,mesh)
        col.objects.link(obj)
        obj['source'] = 'Copernicus GLO-30 + ESA WorldCover 2021 v200, CC BY 4.0'
        return obj

    # R fractional tree cover, G open land class, B local exposure, A transition
    # from the clipped campus meadow. WorldCover class 10 is the forest prior.
    forest = blur(np.where(land=='1',1.,np.where(land=='2',.56,0.)))
    soil = blur(np.select([land=='4',land=='6',land=='5',land=='8'],
                          [.035,.69,.96,.31],default=.34))
    if level == 2:
        forest,soil = forest[::3,::3],soil[::3,::3]
    heights = upsample(grid)
    j,i = np.mgrid[:n,:n]
    edge = np.clip(1.-blur(upsample(mask)),0.,1.)
    # University views YB-44 and pic-12 show broken, cultivated benches
    # below the tree line. The dates and the minimum mapping unit differ
    # from WorldCover. Infer small openings on these contours only. This
    # changes cover, never the measured altitude or the campus boundary.
    x,y = i*step-3111.,j*step-3001.7
    ca,sa = cos(radians(69.4)),sin(radians(69.4))
    cross,uphill = x*ca+y*sa,y*ca-x*sa
    dy,dx = np.gradient(heights,step)
    grade = np.hypot(dx,dy)
    parcel = np.sin(.042*cross+.018*uphill) + .52*np.sin(.037*uphill-.021*cross)
    parcel += .43*np.sin(.137*cross-.109*uphill) + .24*np.cos(.18*uphill+.093*cross)
    shoulder = np.clip((uphill-363.)/80.,0.,1.) * np.clip((1000-uphill)/96.,0.,1.)
    shoulder *= np.clip((835.-abs(cross))/175.,0.,1.)
    shoulder *= np.clip((.97-grade)/.55,0.,1.) * np.clip((178-heights)/82.,0.,1.)
    # Higher, denser stands stay on the steepest slopes. Irregular fern
    # and earth bands follow the contours of the saddle and the eastern toe.
    bands = np.cos((heights+parcel*2.6)*.204 + .011*cross)
    priority = np.maximum(0., 1 - ((cross+269)/139.)**2 - ((uphill-764)/108.)**2)
    priority += np.maximum(0.,1 - ((cross-302)/157.)**2 - ((uphill-570)/74.)**2)
    open_ground = shoulder * np.clip(.26 + .55*bands + .44*parcel + .72*priority,0.,1.)
    forest *= 1 - .96*open_ground
    exposed = np.clip((priority*1.32+.18*bands+.31*parcel),0.,1.)
    soil = soil*(1-open_ground)+open_ground*(.25+.48*exposed)
    # Keep the apron unbroken, including a narrow subsurface overlap on the
    # inside edge. Do not cut water or terrestrial geometry to fit a shot.
    core = mask.copy()
    for axis in (0,1):
        core = core & np.roll(core,1,axis) & np.roll(core,-1,axis)
    inside = upsample(core) > .5
    cut = inside[1:,1:] & inside[:-1,:-1] & inside[1:,:-1] & inside[:-1,1:]
    if level != 2:
        rng = np.random.default_rng(1937)
        grain = rng.normal(0,1.,(n,n))
        amplitude = np.clip((heights-3)/18,0.,1.) * (.52 + 1.48*forest)
        delta = (.76*grain + .65*blur(grain))*amplitude
        delta[::res,::res] = 0.
        heights += delta
    heights -= .112
    v = np.stack((i*step-3000,j*step-3000,heights),axis=-1)
    a = (i+j*n)[1:,1:][~cut]
    f = np.vstack((np.stack((a-n-1,a-n,a),axis=-1),np.stack((a-n-1,a,a-1),axis=-1)))
    attributes = np.stack((forest,soil,np.full_like(soil,.52),edge),axis=-1)
    terrain_object('宜宾 · 远山与地形 GLO-30',v,f,attributes)
    if level != 2:
        from yibin_outskirts import exclude
        # Stratified, continuous-area scatter. A probability falloff replaces
        # the old hard altitude threshold and keeps the horizon inexpensive.
        r = np.random.default_rng(71809)
        g = np.arange(-2650,2650,8.8)
        cx,cy = np.meshgrid(g,g)
        cx = cx.ravel() + r.uniform(-4.16,4.16,cx.size)
        cy = cy.ravel() + r.uniform(-4.16,4.16,cy.size)
        dist = np.hypot(cx,cy)
        density = sample(forest,cx,cy)
        dry = sample(soil,cx,cy)
        fade = sample(edge,cx,cy)
        weight = .86/(1.+(dist/1150.)**3.8)
        keep = (fade>.97) & (r.random(len(cx)) < weight*(.022 + density**1.25))
        keep &= (dry<.84)
        cx,cy,density,dist = (p[keep] for p in (cx,cy,density,dist))
        outside = np.array([d>1540. or not exclude(float(x),float(y))
                            for x,y,d in zip(cx,cy,dist)],dtype=bool)
        cx,cy,density,dist = (p[outside] for p in (cx,cy,density,dist))
        cz = sample(heights,cx,cy)
        # True branching trees in the nearest fringe. Keep the same linked
        # mesh per seed and species. The outer stands use a cheaper crown mesh.
        near = (dist<610.) & (r.random(len(cx)) < .37)
        import botany
        prototypes = {}
        for no in np.flatnonzero(near):
            seed = int(r.integers(3))
            k = 'ginkgo' if r.random()<.23 else 'camphor'
            if (k,seed) not in prototypes:
                buf = Kit('郊林 · '+k+'.'+str(seed),col,lod=2,uv=False)
                proto = botany.build(buf,k,seed)
                prototypes[k,seed] = proto.data
                bpy.data.objects.remove(proto,do_unlink=True)
            tree = bpy.data.objects.new('林缘 · '+k, prototypes[k,seed])
            tree.location=(cx[no],cy[no],cz[no]-.49)
            tree.rotation_euler.z=r.uniform(0.,tau)
            size=r.uniform(.76,1.42)
            tree.scale=(size,size,size*r.uniform(.88,1.13))
            col.objects.link(tree)
        # Variable-width irregular shoulders, multi-peaked crowns and deeply
        # embedded skirts. The upper tips catch light, the understory stays
        # cool. The relief shader supplies much finer foliage between stands.
        cx,cy,cz,density,dist = (p[~near] for p in (cx,cy,cz,density,dist))
        count = len(cx)
        base = np.stack((cx,cy,cz),axis=1)
        sides = 8 if level==0 else 7
        step_angle = tau/sides
        theta = np.arange(sides)*step_angle + r.uniform(0,tau,(count,1))
        theta += r.uniform(-.27,.27,(count,sides))*step_angle
        broad = r.beta(2.,2.,count)
        radius = (.43 + .58*density) * (2.31 + broad*3.43)
        height = (radius*(1.92-.94*broad)+.31)*r.uniform(.81,1.34,count)
        skew = r.uniform(-.24,.24,(count,2))*radius[:,None]
        stretch = r.uniform(.71,1.09,count)
        def ring(radius_scale, low, high, twist):
            length = radius[:,None]*radius_scale*r.uniform(.75,1.18,theta.shape)
            up = height[:,None]*r.uniform(low,high,theta.shape)
            local = np.stack((length*np.cos(theta+twist),length*np.sin(theta+twist)*stretch[:,None],up),axis=2)
            local[:,:,:2] += skew[:,None,:]*radius_scale
            return base[:,None,:]+local
        lower = ring(.96,-.42,.025,.14)
        shoulder = ring(1.,.28,.71,0.)
        tips = ring(.52,.63,1.12,.17)
        # Anchor the skirts below the true slope on every side of a crown.
        lower[:,:,2] = np.minimum(lower[:,:,2],sample(heights,lower[:,:,0],lower[:,:,1])-.62)
        top = base.copy()
        top[:,:2] += 1.45*skew
        top[:,2] += height*r.uniform(.78,1.13,count)
        canopies = np.concatenate([lower,shoulder,tips,top[:,None,:]],axis=1)
        tris = []
        for i in range(sides):
            j = (i+1)%sides
            for off in (0,sides):
                tris.extend([(off+i,off+j,off+j+sides),(off+i,off+j+sides,off+i+sides)])
            tris.append((2*sides+i,2*sides+j,3*sides))
        indices = np.array(tris)[None,:,:]+np.arange(count)[:,None,None]*(sides*3+1)
        leaf = np.ones((*canopies.shape[:2],4),dtype='f')
        leaf[:,:,0] = .96
        leaf[:,:,1] = r.uniform(.1,.86,(count,1))
        light = np.clip((canopies[:,:,2]-cz[:,None])/height[:,None],0.,1.)
        leaf[:,:,2] = np.clip((.17+.53*light)*r.uniform(.77,1.24,(count,1)),0.,1.)
        terrain_object('山林 · 混交林冠 WorldCover',canopies,indices,leaf)
    for p in plan['bridges']:stone_bridge(p,col,level)

def stone_bridge(p,col,level):
    b=Kit('博翠湖 · 双池拱桥',col,lod=level)
    (x,y),(u,v)=p[0],p[-1];length=hypot(u-x,v-y)+2
    a=atan2(v-y,u-x);span=length*.5
    def z(r):return .074+.61*(1-(r/span)**2)
    def arch(r):return min(z(r)-.26,-1.94+2.12*max(0,1-abs(r/(span*.62))**2)**.54)
    count=48
    for i in range(count):
        x0=span*(2*i/count-1);x1=x0+length/count
        x=(x0+x1)/2;d=x1-x0
        deck=[(u,v,z(u)+dz) for dz in (-.196,0.) for u,v in [(x0,-4.5),(x1,-4.5),(x1,4.5),(x0,4.5)]]
        b.mesh(deck,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'paving')
        for s in (-1,1):
            b.face([(x0,4.45*s,arch(x0)),(x1,4.45*s,arch(x1)),(x1,4.45*s,z(x1)),(x0,4.45*s,z(x0))][::(-s)],'stone')
            b.box((x,4.3*s,z(x)+.085),(d+.005,.42,.17),'stone')
            b.rod((x0,4.3*s,z(x0)+1.05),(x1,4.3*s,z(x1)+1.05),.074,'stone',8)
            b.rod((x0,4.3*s,z(x0)+.38),(x1,4.3*s,z(x1)+.38),.052,'stone',8)
            b.rod((x,4.3*s,z(x)+.2),(x,4.3*s,z(x)+1.05),.055,'stone',8)
            if i%4==0:
                b.box((x0,4.3*s,z(x0)+.56),(.28,.31,1.12),'stone')
                b.sphere((x0,4.3*s,z(x0)+1.18),.165,'stone')
        b.face([(x0,-4.45,arch(x0)),(x0,4.45,arch(x0)),(x1,4.45,arch(x1)),(x1,-4.45,arch(x1))],'concrete')
    o=b.flush();o.location=((p[0][0]+u)/2,(p[0][1]+v)/2,0);o.rotation_euler.z=a

def axis(plan,col,level):
    b=Kit('旗台与广场地景',col,lod=level)
    for i in range(4):b.box((0,-46,.19+.105*i),(15.2-i*.67,5.55-i*.61,.106),'stone')
    for x in [0]:
        b.cylinder((x,-46,9.6),.125,18,'silver',20,.068)
        b.cylinder((x,-46,.95),.27,.85,'steel',16,.16)
        b.sphere((x,-46,18.69),.12,'gold')
        b.rod((x+.13,-46,.85),(x+.08,-46,18.54),.009,'silver')
    # Raised stone planters and linear drains sit on the paved square.
    c=Kit('入口花箱与排水',col,lod=level)
    for side in (-1,1):
        for j in range(10):
            x=side*(29+3.5*j)
            c.box((x,-47.3,.36),(2.44,2.35,.445),'stone')
            c.box((x,-47.3,.59),(2.24,2.15,.04),'soil')
        c.box((side*19,-41,.141),(34,.134,.016),'slate')
        for j in range(52):
            c.box((side*(2.08+.65*j),-41,.152),(.48,.06,.008),'black')
    obj=c.flush();obj.location=(*plan['origin'],0);obj.rotation_euler.z=radians(plan['yaw'])
    # Flag is a double-curved mesh with a procedural flutter shape key.
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    b=Kit('升旗台 · 旗面',col,lod=level)
    material('carmine','#c21820',.73,0)
    def flagpt(t,q,dz=0):
        return (.1+t*2.88,-46+sin(10*t+1.1*q)*(.075+.18*t)+dz,18.55-q*1.92-.35*t*t+.064*sin(12*t)*t)
    for i in range(36):
        for j in range(24):
            b.face([flagpt((i+u)/36,(j+v)/24) for u,v in [(0,0),(0,1),(1,1),(1,0)]],'carmine')
    for x,y,r,ang in [(5,5,3,0),(10,2,1,3.68),(12,4,1,4.57),(12,7,1,4.99),(10,9,1,5.35)]:
        for i in range(10):
            def point(k):
                a=k*pi/5+ang
                return flagpt((x+r*sin(a)*(1 if k%2==0 else .382))/30,(y-r*cos(a)*(1 if k%2==0 else .382))/20,-.025)
            b.face([flagpt(x/30,y/20,-.025),point(i+1),point(i)],'yellowline')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    if level!=2:
        o.shape_key_add(name='Basis')
        key=o.shape_key_add(name='微风')
        for p in key.data:
            t=p.co.x/3
            p.co.y+=.27*t*sin(t*11+p.co.z*.45)
            p.co.z+=.14*t*cos(t*9)
        key.driver_add('value').driver.expression='0.5+0.45*sin(frame*0.115)'
    # Circular quay and sheltered seating steps, backed by a curved retaining
    # wall. The opening faces the lake, and a central gap connects to the path.
    b=Kit('仲弘楼 · 亲水圆台与弧形座阶',col,lod=level)
    def arc(r0,r1,z0,z1,a,c,mat):
        m=max(3,round(42*(c-a)/pi))
        for i in range(m):
            t=a+(c-a)*i/m;u=a+(c-a)*(i+1)/m
            def pt(r,angle,h):return (12+r*cos(angle),146+r*sin(angle),h)
            v=[pt(r,angle,z) for z in (z0,z1) for r,angle in ((r0,t),(r1,t),(r1,u),(r0,u))]
            b.mesh(v,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    for j in range(6):
        arc(3.48+j*.42,3.92+j*.42,-.78,-.58+j*.143,pi*.5,pi*1.5,'stone')
    for j in range(3):
        for a,c in [(pi*.58,pi*.92),(pi*1.08,pi*1.4)]:
            arc(6.1+j*.97,7.1+j*.97,-.2,.42+.31*j,a,c,'stone')
            arc(6.1+j*.97,6.9+j*.97,.417+.31*j,.48+.31*j,a,c,'wood')
    arc(5.62,6.04,-2.4,-.67,-pi/2,pi/2,'stone')
    o=b.flush();o.location=(*plan['origin'],0);o.rotation_euler.z=radians(plan['yaw'])
    # Layered rock and sedge shelves break up the vertical edge of the pond.
    b=Kit('博翠湖 · 岸石',col,lod=level)
    rng=Random(710)
    for ring in plan['shore']:
        for one,two in zip(ring,ring[1:]):
            length=hypot(one[0]-two[0],one[1]-two[1])
            n=round(length/.97)
            for j in range(n):
                u=(j+rng.random())/n
                x,y=[a0+(a1-a0)*u for a0,a1 in zip(one,two)]
                if (abs(x+88.91)<10.5 and abs(y-108.38)<16.5) or hypot(x+21.44,y-64.30)<8.5:continue
                rr=rng.uniform(.38,1.06)
                b.sphere((x,y,-1.22+(.16*sin(x*.48)+rng.uniform(-.21,.19))),(rr,rr*.78,rr*.6),'sandstone',8,4)
    b.v=[(x+rng.uniform(-.11,.11),y+rng.uniform(-.1,.1),z+rng.uniform(-.12,.12)) for x,y,z in b.v]
    b.flush()
    import yibin_fountain
    yibin_fountain.build(plan,col,level)
