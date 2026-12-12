"""Close-up mouldings and metalwork for the Yibin entrance, in metres."""
from math import cos, pi, sin, tau


def _smooth(b, name, colour, roughness, coat=0):
    # Kit.flush reads this flag per material, so none of the sharp-edged
    # masonry, scissor links or other rubber parts share these normals.
    m = b.define(name, colour, roughness)
    if not m.get('soft_fabric'):
        m['soft_fabric'] = True
        if coat:
            p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Coat Weight'].default_value = coat
            p.inputs['Coat Roughness'].default_value = .24
    return name


def _turn(b, point, section, n, mat):
    """Revolve a closed (axial position, radius) section in a right-handed frame."""
    circle = [(cos(tau*i/n), sin(tau*i/n)) for i in range(n)]
    verts = [point(r*u, r*v, z) for z, r in section for u, v in circle]
    faces = []
    for j in range(len(section)):
        lo, hi = j*n, (j+1) % len(section)*n
        for i in range(n):
            k = (i+1) % n
            faces.append((lo+i, lo+k, hi+k, hi+i))
    b.mesh(verts, faces, mat)


def _foot(b, x, y, a, mat):
    # Moulded rubber, with a small relief under the lower arris. The inner
    # sole passes 1 mm into the paving at .134, including on the sloping view.
    corners = []
    for j in range(4):
        u = .177 if j in (0, 3) else -.177
        v = .1775 if j < 2 else -.1775
        for i in range(6):
            theta = (j+i/5)*pi/2
            corners.append((u, v, cos(theta), sin(theta)))
    verts, faces = [], []
    n = len(corners)
    c, s = cos(a), sin(a)
    for z, r in ((.133, .013), (.135, .019), (.141, .025), (.144, .026),
                 (.177, .026), (.181, .025), (.184, .022), (.185, .018), (.185, .012)):
        k = len(verts)
        for i, (u, v, du, dv) in enumerate(corners):
            u, v = u+r*du, v+r*dv
            verts.append((x+u*c-v*s, y+u*s+v*c, z))
            if k:
                j = (i+1) % n
                faces.append((k-n+i, k-n+j, k+j, k+i))
    faces.extend((tuple(reversed(range(n))), tuple(range(k, k+n))))
    b.mesh(verts, faces, mat)


def cone(b, x, y, a):
    from yibin_gate_finish import finish
    _foot(b, x, y, a, finish(b, 'cone_foot'))
    shell = finish(b, 'cone_vinyl')
    tape = finish(b, 'cone_tape')
    n = 48 if not b.lod else 32

    def point(u, v, z):
        return x+u, y+v, z

    def radius(z):
        return .158-(z-.1765)*(.129/.579)

    # The neck rolls back into the open tube. A straight run between the
    # flared collar and neck keeps the barrel normals aligned with both bands.
    profile = ((.181, .168), (.189, .168), (.193, .165), (.196, .158),
               (.201, radius(.201)), (.216, radius(.216)), (.721, radius(.721)),
               (.747, radius(.747)), (.755, .029), (.758, .027), (.7595, .024),
               (.7595, .020), (.758, .018), (.754, .017), (.741, .017),
               (.181, .143))
    _turn(b, point, profile, n, shell)
    for start in (.3685, .5445):
        # Thin rolled edges on the applied white film, with a short return
        # into the vinyl. Keep the broad faces parallel to the cone.
        section = [(start+dz, radius(start+dz)+dr) for dz, dr in (
            (0, -.0004), (0, .0008), (.0006, .0015), (.002, .0015),
            (.079, .0015), (.0804, .0015), (.081, .0008), (.081, -.0004))]
        _turn(b, point, section, n, tape)


def wheel(b, x, y, k, drive=False):
    """Rounded solid tyre, pressed hub, axle cap. The floor top is at .004."""
    from yibin_gate_finish import finish
    tyre = finish(b, 'gate_tyre')
    n = 32 if not b.lod else 24
    h, width = (.118, .085) if drive else (.113, .081)
    r = h-.004

    def point(u, v, t):
        return x+u, y+k*t, h-k*v

    # Recess the sidewall just inside the raised shoulder.
    section = ((0, .053), (0, r-.013), (.004, r-.005), (.011, r-.001),
               (.022, r), (width-.022, r), (width-.011, r-.001),
               (width-.004, r-.005), (width, r-.013), (width, .087),
               (width-.003, .083), (width-.003, .069), (width, .065),
               (width-.002, .058), (width-.006, .053))
    _turn(b, point, section, n, tyre)
    # Pressed dish with a rolled outer lip, contained within the original
    # axle cap. Keep the axle itself flat-shaded, including its end face.
    b.rod(point(0, 0, -.003), point(0, 0, width-.007), .056, 'steel', n)
    rim = ((-.009, .020), (-.009, .054), (-.003, .054),
           (.003, .050), (.004, .047), (.003, .043),
           (-.004, .035), (-.004, .025), (-.002, .020))
    _turn(b, point, [(width+t, radius) for t, radius in rim], n, finish(b, 'gate_hub'))
    b.rod(point(0, 0, width-.008), point(0, 0, width+.008), .022, 'yb_frame', n)


def _drop(path):
    """Round a folded nib imprint, retaining its measured width and position."""
    from mathutils.geometry import convex_hull_2d

    hull = [path[i] for i in convex_hull_2d(path)]
    run = [0.]
    for p, q in zip(hull, hull[1:]+hull[:1]):
        run.append(run[-1]+(p-q).length)
    # Space control points by arc length so paired samples on the inside
    # of a sharp turn cannot leave a crease on the crest of a dot.
    points = []
    j = 0
    for i in range(16):
        t = run[-1]*i/16
        while run[j+1] < t:
            j += 1
        points.append(hull[j].lerp(hull[(j+1)%len(hull)], (t-run[j])/(run[j+1]-run[j])))
    for _ in range(3):
        points = [(points[i-1]+2*p+points[(i+1)%len(points)])*.25 for i, p in enumerate(points)]
    for axis in (0, 1):
        x = [p[axis] for p in points]
        y = [p[axis] for p in hull]
        scale = (max(y)-min(y))/(max(x)-min(x))
        for p in points:
            p[axis] = min(y)+scale*(p[axis]-min(x))
    return points


def _outline(edges):
    """Round the perimeter of the measured brush stroke, including both ends."""
    from mathutils import Vector
    from mathutils.geometry import intersect_line_line_2d

    left, right = zip(*edges)
    path = [Vector(p) for p in (*left, *reversed(right))]
    n = len(left)
    length = ((path[0]+path[-1])-(path[n-1]+path[n])).length/2
    width = max((path[i]-path[-i-1]).length for i in range(n))
    if width > length*.55:
        # Compact ink drops (成, 業 and 院) turn more sharply than the nib
        # radius. Use the outer contact points, with no fold through the neck.
        path = _drop(path)
    else:
        # Remove the small loops an offset curve makes where a brush hooks
        # back over itself. Keep the uninterrupted outer run at each bend.
        i = 0
        while i < len(path)-2:
            for j in range(i+2, len(path)):
                if not i and j == len(path)-1:
                    continue
                hit = intersect_line_line_2d(path[i], path[i+1], path[j], path[(j+1)%len(path)])
                if hit is not None:
                    path = path[:i+1] + [hit] + path[j+1:]
                    break
            else:
                i += 1
    # Subdivide the closed outline so the cap meets the side tangentially.
    for _ in range(3):
        path = [p.lerp(q, t) for p, q in zip(path, path[1:]+path[:1]) for t in (.25, .75)]
    # Retain sub-pixel curvature but omit repeated and collinear samples,
    # particularly on the straight strokes where the front is triangulated.
    result = []
    for i, p in enumerate(path):
        u, v = p-(result[-1] if result else path[-1]), path[(i+1)%len(path)]-p
        if u.length > .0018 and abs(u.cross(v)) > .00018*(u+v).length:
            result.append(p)
    return result


def letter(b, point, edges, depth):
    """A raised brass stroke, with a small rolled lip on its exposed face."""
    from mathutils import Vector

    path = _outline(edges)
    n = len(path)
    verts, faces = [], []
    profile = ((1, 0), (.5, .134), (.134, .5), (0, 1))
    for i, p in enumerate(path):
        u, v = p-path[i-1], path[(i+1)%n]-p
        # Limit inset at the tighter hooks, keeping the metal return behind
        # the cut edge even when a terminal is narrower than the bevel.
        a, c = u.normalized(), v.normalized()
        radius = min(.0055, .37*min(u.length, v.length)/max(.001, (a-c).length))
        tangent = (a+c).normalized()
        inset = Vector((-tangent.y, tangent.x))*radius
        for offset, dz in profile:
            q = p + inset*offset
            verts.append(point(q.x, depth+dz*radius, q.y))
        verts.append(point(p.x, .008, p.y))
    m = len(profile)+1
    faces.extend((tuple(range(0, n*m, m)), tuple(reversed(range(m-1, n*m, m)))))
    for i in range(n):
        for j in range(m-1):
            a, c = m*i+j, m*((i+1)%n)+j
            faces.append((a, a+1, c+1, c))
    b.mesh(verts, faces, 'yb_brass')
